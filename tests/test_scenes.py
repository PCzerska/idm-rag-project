"""Testy filtra po numerze sceny (scenes.py) na Qdrancie w pamięci – bez sieci i bez Ollamy."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document

from rag import retrieve as retrieve_module
from rag.config import load_settings
from rag.retrieve import retrieve
from rag.store import ensure_collection, get_client, upsert_chunks

# wektory wymyślone tak, by dla zapytania [1, 0, 0, 0] kolejność dense była: 1, 2, 3, 4, 117A, 117**, 117*, 117, 63
VECTORS = {
    "1": [1.0, 0.0, 0.0, 0.0],
    "2": [0.9, 0.1, 0.0, 0.0],
    "3": [0.8, 0.2, 0.0, 0.0],
    "4": [0.7, 0.3, 0.0, 0.0],
    "117A": [0.4, 0.6, 0.0, 0.0],
    "117**": [0.3, 0.7, 0.0, 0.0],
    "117*": [0.2, 0.8, 0.0, 0.0],
    "117": [0.1, 0.9, 0.0, 0.0],
    "63": [0.0, 1.0, 0.0, 0.0],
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
    return cfg


def scenes_of(hits):
    return [h.metadata["scena"] for h in hits]


def test_off_is_plain_dense(settings):
    assert scenes_of(retrieve("Jakie rekwizyty w scenie 63?", settings)) == ["1", "2", "3"]


def test_pin_puts_requested_scene_first_and_fills_with_dense(settings):
    hits = retrieve("Jakie rekwizyty w scenie 63?", replace(settings, scene_filter="pin"))
    assert scenes_of(hits) == ["63", "1", "2"]


def test_only_returns_just_requested_scenes(settings):
    hits = retrieve("Jakie rekwizyty w scenie 63?", replace(settings, scene_filter="only"))
    assert scenes_of(hits) == ["63"]


def test_star_variants_included_but_not_letter_variants(settings):
    hits = retrieve("Co dzieje się w scenie 117?", replace(settings, scene_filter="pin"))
    assert sorted(scenes_of(hits)) == ["117", "117*", "117**"]  # nie 117A


def test_unknown_scene_or_no_number_falls_back_to_dense(settings):
    pin = replace(settings, scene_filter="pin")
    assert scenes_of(retrieve("Co jest w scenie 150?", pin)) == ["1", "2", "3"]
    assert scenes_of(retrieve("Kto ma kominiarkę?", pin)) == ["1", "2", "3"]


def test_many_requested_scenes_are_capped_at_k(settings):
    hits = retrieve("sceny 1, 2, 3 i 4", replace(settings, scene_filter="only"))
    assert scenes_of(hits) == ["1", "2", "3"]  # najbliższe z przypiętych, razem k=3


def test_invalid_mode_is_rejected():
    with pytest.raises(ValueError, match="SCENE_FILTER"):
        replace(load_settings(env_file=None), scene_filter="wszystko").validate()
