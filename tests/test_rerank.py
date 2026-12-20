"""Testy rerankingu (rerank.py) z atrapą cross-encodera – bez sieci, bez pobierania modelu."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document

from rag import rerank as rerank_module
from rag import retrieve as retrieve_module
from rag.config import load_settings
from rag.rerank import rerank
from rag.retrieve import Hit, retrieve
from rag.store import ensure_collection, get_client, upsert_chunks

# dense dla zapytania [1, 0, 0, 0]: 1, 2, 3, 4, 5, 6 (malejąco)
VECTORS = {str(i): [1.0 - 0.1 * i, 0.1 * i, 0.0, 0.0] for i in range(1, 7)}


def fake_scores(query, texts, model_name):
    """Atrapa cross-encodera: najwyższy score dostaje chunk z najwyższym numerem sceny."""
    return [float(t.split()[-1]) for t in texts]


def hit(scena: str, score: float = 0.5) -> Hit:
    return Hit(text=f"Scena {scena}", score=score, metadata={"scena": scena})


def scenes_of(hits):
    return [h.metadata["scena"] for h in hits]


def test_rerank_sorts_by_cross_encoder_and_cuts_to_k(monkeypatch):
    monkeypatch.setattr(rerank_module, "score_pairs", fake_scores)
    out = rerank("pytanie", [hit("1"), hit("3"), hit("2")], k=2, model_name="atrapa")
    assert scenes_of(out) == ["3", "2"]
    assert [h.score for h in out] == [3.0, 2.0]  # score z cross-encodera, nie z retrievalu


def test_rerank_keeps_pinned_scenes_first(monkeypatch):
    monkeypatch.setattr(rerank_module, "score_pairs", fake_scores)
    hits = [hit("1"), hit("2"), hit("5"), hit("9")]
    out = rerank("scena 1 i 2", hits, k=3, model_name="atrapa", pinned_scenes=["1", "2"])
    assert scenes_of(out) == ["2", "1", "9"]  # przypięte (posortowane między sobą), potem reszta


def test_rerank_empty_hits_does_not_load_model(monkeypatch):
    monkeypatch.setattr(rerank_module, "_cross_encoder", lambda name: pytest.fail("ładuje model"))
    assert rerank("pytanie", [], k=5, model_name="atrapa") == []


@pytest.fixture
def settings(monkeypatch):
    name = f"test_{uuid.uuid4().hex[:8]}"
    cfg = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=name,
        top_k=2,
        embed_model="test-model",
        rerank="cross",
        rerank_candidates=4,
    )
    client = get_client(cfg.qdrant_url)
    ensure_collection(client, name, dim=4)
    chunks = [
        Document(
            page_content=f"Scena {scena}",
            metadata={
                "source": "scenariusz",
                "chunking": "prepared",
                "chunk_index": f"scenariusz-{scena}",
                "scena": scena,
                "source_ids": [f"scenariusz#s{scena}"],
            },
        )
        for scena in VECTORS
    ]
    upsert_chunks(client, name, chunks, list(VECTORS.values()), "test-model")
    monkeypatch.setattr(retrieve_module, "embed_query", lambda q, s: [1.0, 0.0, 0.0, 0.0])
    monkeypatch.setattr(rerank_module, "score_pairs", fake_scores)
    return cfg


def test_retrieve_reranks_candidates_not_whole_collection(settings):
    # dense top-4 = 1..4; reranking wybiera z nich 4 i 3 – scen 5 i 6 nie ma wśród kandydatów
    assert scenes_of(retrieve("pytanie", settings)) == ["4", "3"]


def test_retrieve_without_rerank_unchanged(settings):
    assert scenes_of(retrieve("pytanie", replace(settings, rerank="off"))) == ["1", "2"]


def test_retrieve_rerank_keeps_pin(settings):
    cfg = replace(settings, scene_filter="pin")
    assert scenes_of(retrieve("co jest w scenie 1?", cfg)) == ["1", "4"]


def test_config_rejects_unknown_rerank():
    with pytest.raises(ValueError, match="RERANK"):
        replace(load_settings(env_file=None), rerank="tak").validate()
