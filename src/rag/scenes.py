"""Filtr po numerze sceny (metadata filtering) – TODO(metadata-filtering) z `retrieve.py`.

Tryby (`SCENE_FILTER` w `.env`):
- `off`  – bez zmian (domyślnie),
- `pin`  – chunki scen wspomnianych w pytaniu idą na początek wyników, resztę `k` dopełnia
           zwykłe wyszukiwanie dense po całej kolekcji,
- `only` – tylko chunki scen wspomnianych w pytaniu (jeśli pytanie ma numer sceny z indeksu).
Jeśli pytanie nie zawiera numeru sceny (albo numeru nie ma w indeksie) – zachowanie jak `off`.
Wynik nigdy nie przekracza `k`.
"""

from __future__ import annotations

from collections.abc import Iterable

from qdrant_client import QdrantClient, models

from rag.hybrid import hybrid_search
from rag.query_parse import expand_scenes, extract_scenes
from rag.store import search

SCENE_FIELD = "scena"


def known_scenes(client: QdrantClient, collection: str) -> set[str]:
    """Id scen (pole `scena` w payloadzie) istniejące w kolekcji; pusty zbiór bez takiego pola."""
    if not client.collection_exists(collection):
        return set()  # czytelny błąd rzuci `search`
    scenes: set[str] = set()
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=256,
            offset=offset,
            with_payload=[SCENE_FIELD],
            with_vectors=False,
        )
        scenes.update(
            str(p.payload[SCENE_FIELD]) for p in points if p.payload and SCENE_FIELD in p.payload
        )
        if offset is None:
            return scenes


def _as_list(conditions) -> list:
    if conditions is None:
        return []
    return list(conditions) if isinstance(conditions, list) else [conditions]


def _combine(
    base: models.Filter | None,
    must: Iterable[models.Condition] = (),
    must_not: Iterable[models.Condition] = (),
) -> models.Filter:
    """Dokłada warunki do filtra podanego przez użytkownika (np. `--filter source=…`)."""
    return models.Filter(
        must=[*_as_list(base.must if base else None), *must] or None,
        should=base.should if base else None,
        must_not=[*_as_list(base.must_not if base else None), *must_not] or None,
    )


def _in_scenes(scenes: Iterable[str]) -> models.FieldCondition:
    return models.FieldCondition(key=SCENE_FIELD, match=models.MatchAny(any=list(scenes)))


def _rank(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query: str,
    base_filter: models.Filter | None,
    retrieval: str,
    include: Iterable[str] | None = None,
    exclude: Iterable[str] | None = None,
) -> list[models.ScoredPoint]:
    """Ranking dense albo hybrydowy (RETRIEVAL) z opcjonalnym ograniczeniem do / wykluczeniem scen.

    `query` to tu tekst do BM25 (przy `QUERY_REWRITE` może być przepisanym pytaniem).
    """
    include, exclude = list(include or []), list(exclude or [])
    query_filter = base_filter
    if include:
        query_filter = _combine(query_filter, must=[_in_scenes(include)])
    if exclude:
        query_filter = _combine(query_filter, must_not=[_in_scenes(exclude)])
    if retrieval == "hybrid":
        return hybrid_search(client, collection, vector, k, query, query_filter)
    return search(client, collection, vector, k=k, query_filter=query_filter)


def pinned_scene_ids(client: QdrantClient, collection: str, query: str, mode: str) -> list[str]:
    """Id scen z pytania, które istnieją w kolekcji (puste przy `off` albo bez numeru sceny)."""
    requested = extract_scenes(query) if mode != "off" else []
    return expand_scenes(requested, known_scenes(client, collection)) if requested else []


def search_with_scenes(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query: str,
    mode: str,
    base_filter: models.Filter | None = None,
    retrieval: str = "vector",
    sparse_query: str | None = None,
) -> list[models.ScoredPoint]:
    """Wyszukiwanie (dense albo hybrydowe) z opcjonalnym przypięciem scen wspomnianych w pytaniu.

    Numery scen bierzemy z oryginalnego pytania (`query`), BM25 liczymy z `sparse_query`
    (domyślnie to samo pytanie; inne przy `QUERY_REWRITE`, rag/query_rewrite.py).
    """
    pinned_ids = pinned_scene_ids(client, collection, query, mode)
    query = sparse_query or query
    if not pinned_ids:
        return _rank(client, collection, vector, k, query, base_filter, retrieval)

    pinned = _rank(client, collection, vector, k, query, base_filter, retrieval, include=pinned_ids)
    if mode == "only" or len(pinned) >= k:
        return pinned[:k]
    rest = _rank(
        client,
        collection,
        vector,
        k - len(pinned),
        query,
        base_filter,
        retrieval,
        exclude=pinned_ids,
    )
    return pinned + rest
