"""Testy hybrydy BM25 + dense (sparse.py, hybrid.py, store.py) – Qdrant w pamięci, bez sieci."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document
from qdrant_client import models

from rag import retrieve as retrieve_module
from rag.config import load_settings
from rag.retrieve import retrieve
from rag.sparse import document_vectors, query_vector, term_index, tokenize
from rag.store import DENSE, SPARSE, ensure_collection, get_client, upsert_chunks


def test_tokenize_folds_diacritics_and_stems_polish_inflection():
    assert tokenize("Kominiarka") == tokenize("kominiarce") == tokenize("KOMINIARKĘ")
    assert tokenize("Lwów") == ["lwow"]
    assert tokenize("Ile scen dzieje się w nocy?") == [
        "dziej",
        "nocy",
    ]  # stoplista: ile, scen, się, w
    assert tokenize("scena 117* i 13A") == ["scn117", "scn13a"]


def test_tokenize_separates_scene_numbers_from_page_numbers():
    header = "Scena 54 | WN. DOM GUCCIEGO | scenariusz, s. 63-64\nFilip ma 15 lat."
    tokens = tokenize(header)
    assert tokens[0] == "scn54" and "15" in tokens
    assert not {"54", "63", "64"} & set(tokens)  # ani numer sceny, ani strony jako zwykła liczba
    assert tokenize("Co się dzieje w scenach 43–45?") == ["scn43", "scn44", "scn45", "dziej"]


def test_term_index_is_stable_across_processes():
    assert term_index("lwow") == 755923589  # CRC32, nie hash() losowany per proces


def test_document_vector_saturates_tf_and_penalizes_long_chunks():
    short, repeated, long = document_vectors(["Lwów", "Lwów Lwów Lwów", "Lwów " + "Filip " * 9])
    assert short.indices == [term_index("lwow")]
    assert repeated.values[0] > short.values[0]  # więcej wystąpień = więcej punktów…
    assert repeated.values[0] < 3 * short.values[0]  # …ale z nasyceniem
    lwow = long.indices.index(term_index("lwow"))
    assert long.values[lwow] < short.values[0]  # długi chunk: to samo słowo waży mniej


def test_query_vector_has_unit_weights_and_none_for_stopwords():
    q = query_vector("Lwów Lwów kominiarka")
    assert sorted(q.indices) == sorted({term_index("lwow"), term_index("komin")})
    assert q.values == [1.0, 1.0]
    assert query_vector("Gdzie jest?") is None


def test_qdrant_bm25_prefers_rarer_matching_word():
    """idf liczy Qdrant (Modifier.IDF): rzadkie „Lwów” waży więcej niż częsty „Filip”."""
    client = get_client(":memory:")
    name = f"test_{uuid.uuid4().hex[:8]}"
    ensure_collection(client, name, dim=2)
    texts = ["Filip i Lwów", "Filip idzie do domu", "Filip i Gucci idą do szkoły"]
    chunks = [
        Document(page_content=t, metadata={"source": "x", "chunk_index": i})
        for i, t in enumerate(texts)
    ]
    upsert_chunks(client, name, chunks, [[1.0, 0.0]] * 3, "test-model")
    points = client.query_points(name, query=query_vector("Filip Lwów"), using=SPARSE).points
    assert points[0].payload["text"] == "Filip i Lwów"
    assert points[0].score > 2 * points[1].score


# wektory tak dobrane, że dla zapytania [1, 0, 0, 0] dense daje kolejność: 1, 2, 3, 4, 63, 10 (scena 10 – najdalej)
SCENES = {
    "1": ("Filip przepytywany przy tablicy.", [1.0, 0.0, 0.0, 0.0]),
    "2": ("Gucci wchodzi do szkoły.", [0.9, 0.1, 0.0, 0.0]),
    "3": ("Kurczak otwiera plecak.", [0.8, 0.2, 0.0, 0.0]),
    "4": ("Mały Kurczak odpala głośnik.", [0.7, 0.3, 0.0, 0.0]),
    "63": ("Pod śmietnikiem stoi lodówka.", [0.3, 0.7, 0.0, 0.0]),
    "10": (
        "Rekolekcjonista pyta, ile kilometrów jest do Lwowa. Lwów daleko.",
        [0.0, 1.0, 0.0, 0.0],
    ),
}


@pytest.fixture
def settings(monkeypatch):
    name = f"test_{uuid.uuid4().hex[:8]}"
    cfg = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=name,
        top_k=3,
        embed_model="test-model",
    )
    client = get_client(cfg.qdrant_url)
    ensure_collection(client, name, dim=4)
    chunks = [
        Document(
            page_content=text,
            metadata={
                "source": "scenariusz",
                "chunking": "prepared",
                "chunk_index": f"scenariusz-{scena}",
                "scena": scena,
                "source_ids": [f"scenariusz#s{scena}"],
            },
        )
        for scena, (text, _) in SCENES.items()
    ]
    upsert_chunks(client, name, chunks, [v for _, v in SCENES.values()], "test-model")
    monkeypatch.setattr(retrieve_module, "embed_query", lambda q, s: [1.0, 0.0, 0.0, 0.0])
    return cfg


def scenes_of(hits):
    return [h.metadata["scena"] for h in hits]


def test_vector_misses_the_keyword_scene_but_hybrid_finds_it(settings):
    assert "10" not in scenes_of(retrieve("Lwów", settings))
    hits = retrieve("Lwów", replace(settings, retrieval="hybrid"))
    assert scenes_of(hits)[0] == "10"
    assert len(hits) == 3 and len({h.metadata["scena"] for h in hits}) == 3


def test_hybrid_without_lexical_match_keeps_dense_order(settings):
    plain = scenes_of(retrieve("zzz", settings))
    assert (
        scenes_of(retrieve("zzz", replace(settings, retrieval="hybrid")))
        == plain
        == ["1", "2", "3"]
    )


def test_hybrid_works_together_with_scene_pin(settings):
    cfg = replace(settings, retrieval="hybrid", scene_filter="pin")
    hits = scenes_of(retrieve("W scenie 63 Lwów", cfg))
    assert hits[0] == "63" and "10" in hits and len(hits) == 3


def test_hybrid_respects_user_filter(settings):
    hits = retrieve("Lwów", replace(settings, retrieval="hybrid"), filters={"scena": "2"})
    assert scenes_of(hits) == ["2"]


def test_hybrid_on_collection_without_bm25_asks_for_recreate(settings):
    client = get_client(settings.qdrant_url)
    old = f"old_{uuid.uuid4().hex[:8]}"
    client.create_collection(
        old, vectors_config={DENSE: models.VectorParams(size=4, distance=models.Distance.COSINE)}
    )
    cfg = replace(settings, retrieval="hybrid", collection=old)
    with pytest.raises(RuntimeError, match="--recreate"):
        retrieve("Lwów", cfg)
    with pytest.raises(RuntimeError, match="--recreate"):
        ensure_collection(client, old, dim=4)


def test_invalid_retrieval_mode_is_rejected():
    with pytest.raises(ValueError, match="RETRIEVAL"):
        replace(load_settings(env_file=None), retrieval="sparse").validate()
