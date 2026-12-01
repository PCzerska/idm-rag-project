"""Testy hybrydy BM25 + dense (hybrid.py) – bez sieci i bez Ollamy (Qdrant w pamięci)."""

import uuid
from dataclasses import replace

import pytest

from rag import retrieve as retrieve_module
from rag.chunking import Chunk
from rag.config import load_settings
from rag.hybrid import BM25, tokenize
from rag.retrieve import retrieve
from rag.store import ensure_collection, get_client, upsert_chunks


def test_tokenize_folds_diacritics_and_stems_polish_inflection():
    assert tokenize("Kominiarka") == tokenize("kominiarce") == tokenize("KOMINIARKĘ")
    assert tokenize("Lwów") == ["lwow"]
    assert tokenize("Ile scen dzieje się w nocy?") == [
        "dziej",
        "nocy",
    ]  # stoplista: ile, scen, się, w
    assert tokenize("scena 117* i 13A") == ["117", "13a"]


def test_bm25_prefers_rarer_matching_word():
    docs = [
        tokenize(t)
        for t in ["Lwów jest daleko", "Filip idzie do domu", "Filip i Gucci idą do szkoły"]
    ]
    scores = BM25(docs).scores(tokenize("Ile kilometrów do Lwów"))
    assert scores.index(max(scores)) == 0
    assert scores[1] == scores[2] == 0.0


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
        Chunk(
            text,
            {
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


def test_invalid_retrieval_mode_is_rejected():
    with pytest.raises(ValueError, match="RETRIEVAL"):
        replace(load_settings(env_file=None), retrieval="sparse").validate()
