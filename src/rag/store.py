"""Vector store: Qdrant (serwer z docker-compose albo tryb lokalny bez Dockera).

`QDRANT_URL` może mieć postać:
- `http://localhost:6333` – serwer Qdrant (docker compose up),
- `local:./.qdrant`       – tryb embedded: dane w katalogu, bez Dockera (wolniejszy, jeden proces),
- `:memory:`              – w pamięci (testy).
"""

from __future__ import annotations

import atexit
import uuid
from typing import Any

from langchain_core.documents import Document
from qdrant_client import QdrantClient, models

from rag.sparse import document_vectors

DENSE = "dense"  # embeddingi
SPARSE = "bm25"  # wektory sparse BM25 (sparse.py), idf liczy Qdrant
RRF_K = 60


_clients: dict[str, QdrantClient] = {}


def get_client(url: str) -> QdrantClient:
    """Klient Qdranta dla `QDRANT_URL` (jeden na proces – tryb lokalny blokuje katalog z danymi)."""
    if url not in _clients:
        if url == ":memory:":
            _clients[url] = QdrantClient(location=":memory:")
        elif url.startswith("local:"):
            _clients[url] = QdrantClient(path=url.removeprefix("local:"))
        else:
            _clients[url] = QdrantClient(url=url, timeout=10)
    return _clients[url]


@atexit.register
def close_clients() -> None:
    """Zamyka klientów przy wyjściu (tryb lokalny zapisuje wtedy dane i zwalnia blokadę)."""
    for client in _clients.values():
        client.close()
    _clients.clear()


_NO_SPARSE = (
    "Kolekcja {name!r} nie ma wektora sparse 'bm25' (powstała przed hybrid search). "
    "Zbuduj ją od nowa: make ingest ARGS=--recreate"
)


def has_sparse(client: QdrantClient, collection: str) -> bool:
    """Czy kolekcja ma wektor sparse `bm25` (potrzebny do RETRIEVAL=hybrid)."""
    sparse = client.get_collection(collection).config.params.sparse_vectors or {}
    return SPARSE in sparse


def ensure_collection(client: QdrantClient, name: str, dim: int, recreate: bool = False) -> None:
    """Tworzy kolekcję: wektor `dense` (cosinus) i sparse `bm25` z idf liczonym przez Qdranta.

    Przy niezgodnym wymiarze albo braku wektora `bm25` (stara kolekcja) rzuca czytelny błąd.
    """
    if recreate and client.collection_exists(name):
        client.delete_collection(name)
    if client.collection_exists(name):
        existing = client.get_collection(name).config.params.vectors
        size = existing[DENSE].size if isinstance(existing, dict) else None
        if size != dim:
            raise RuntimeError(
                f"Kolekcja {name!r} ma wektory o wymiarze {size}, a model embeddingów zwraca {dim}. "
                "Zmieniono EMBED_MODEL? Uruchom ingest z --recreate."
            )
        if not has_sparse(client, name):
            raise RuntimeError(_NO_SPARSE.format(name=name))
        ensure_payload_indexes(client, name)
        return
    client.create_collection(
        collection_name=name,
        vectors_config={DENSE: models.VectorParams(size=dim, distance=models.Distance.COSINE)},
        sparse_vectors_config={SPARSE: models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )
    ensure_payload_indexes(client, name)


# Indeksy payloadu (metadata filtering, rag/filters.py): pochodzenie chunka i metadane scen.
PAYLOAD_INDEXES: dict[str, models.PayloadSchemaType] = {
    "source": models.PayloadSchemaType.KEYWORD,
    "chunking": models.PayloadSchemaType.KEYWORD,
    "scena": models.PayloadSchemaType.KEYWORD,
    "obiekt": models.PayloadSchemaType.KEYWORD,
    "postacie": models.PayloadSchemaType.KEYWORD,  # lista – indeks obejmuje każdy element
    "pora": models.PayloadSchemaType.KEYWORD,
    "wn_pl": models.PayloadSchemaType.KEYWORD,
    "strona": models.PayloadSchemaType.INTEGER,
    "page": models.PayloadSchemaType.INTEGER,
}


def ensure_payload_indexes(client: QdrantClient, name: str) -> None:
    """Zakłada indeksy payloadu (ponowne założenie istniejącego indeksu nic nie zmienia).

    Wołane także dla istniejącej kolekcji, więc zwykły `make ingest` dokłada nowe indeksy bez
    `--recreate`. Tryb lokalny Qdranta ich nie obsługuje (filtruje bez indeksu) – pomijamy.
    """
    if client.init_options.get("path") or client.init_options.get("location") == ":memory:":
        return
    for field_name, schema in PAYLOAD_INDEXES.items():
        client.create_payload_index(name, field_name, schema)


def point_id(metadata: dict[str, Any]) -> str:
    """Deterministyczne id punktu (uuid5) → ponowny ingest nadpisuje punkty zamiast je dublować."""
    key = f"{metadata.get('source')}|{metadata.get('chunking')}|{metadata.get('chunk_index')}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def upsert_chunks(
    client: QdrantClient,
    collection: str,
    chunks: list[Document],
    vectors: list[list[float]],
    embed_model: str,
) -> None:
    """Zapisuje chunki z wektorami dense i sparse BM25; tekst i metadane lądują w payloadzie."""
    sparse = document_vectors([chunk.page_content for chunk in chunks])
    points = [
        models.PointStruct(
            id=point_id(chunk.metadata),
            vector={DENSE: vector, SPARSE: bm25},
            payload={"text": chunk.page_content, "embed_model": embed_model, **chunk.metadata},
        )
        for chunk, vector, bm25 in zip(chunks, vectors, sparse, strict=True)
    ]
    for i in range(0, len(points), 256):
        client.upsert(collection_name=collection, points=points[i : i + 256])


def describe_collection(client: QdrantClient, collection: str) -> dict:
    """Co faktycznie jest w kolekcji: liczba chunków oraz wartości `chunking` i `embed_model`.

    Czytamy payload, a nie `.env` – kolekcja mogła powstać przy innych ustawieniach.
    """
    if not client.collection_exists(collection):
        raise RuntimeError(f"Kolekcja {collection!r} nie istnieje. Uruchom najpierw: make ingest")
    chunking: dict[str, int] = {}
    embed_models: dict[str, int] = {}
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=256,
            offset=offset,
            with_payload=["chunking", "embed_model"],
            with_vectors=False,
        )
        for p in points:
            payload = p.payload or {}
            name = str(payload.get("chunking", "?"))
            chunking[name] = chunking.get(name, 0) + 1
            model = str(payload.get("embed_model", "?"))
            embed_models[model] = embed_models.get(model, 0) + 1
        if offset is None:
            break
    return {
        "points": sum(chunking.values()),
        "chunking": chunking,
        "embed_model": embed_models,
    }


def search(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query_filter: models.Filter | None = None,
) -> list[models.ScoredPoint]:
    """Wyszukiwanie dense (najbliżsi sąsiedzi w przestrzeni embeddingów)."""
    if not client.collection_exists(collection):
        raise RuntimeError(f"Kolekcja {collection!r} nie istnieje. Uruchom najpierw: make ingest")
    response = client.query_points(
        collection_name=collection,
        query=vector,
        using=DENSE,
        limit=k,
        query_filter=query_filter,
        with_payload=True,
    )
    return response.points


def hybrid_query(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    sparse: models.SparseVector,
    k: int,
    candidates: int,
    query_filter: models.Filter | None = None,
) -> list[models.ScoredPoint]:
    """Hybrid search w Qdrancie: `candidates` z dense i z bm25, fuzja RRF, top-k.

    Filtr trafia do obu `prefetch`, więc ograniczenia (sceny, `--filter`) działają w obu rankingach.
    """
    if not client.collection_exists(collection):
        raise RuntimeError(f"Kolekcja {collection!r} nie istnieje. Uruchom najpierw: make ingest")
    if not has_sparse(client, collection):
        raise RuntimeError(_NO_SPARSE.format(name=collection))
    response = client.query_points(
        collection_name=collection,
        prefetch=[
            models.Prefetch(query=vector, using=DENSE, limit=candidates, filter=query_filter),
            models.Prefetch(query=sparse, using=SPARSE, limit=candidates, filter=query_filter),
        ],
        query=models.RrfQuery(rrf=models.Rrf(k=RRF_K)),
        limit=k,
        with_payload=True,
    )
    return response.points
