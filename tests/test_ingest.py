"""Testy ingestu: chunki scen z plików `.jsonl` trafiają do Qdranta bez zmian w tekście.

Bez sieci: embeddingi to atrapa, Qdrant w trybie `:memory:`.
"""

import json
import uuid
from dataclasses import replace

import pytest

from rag import ingest as ingest_module
from rag.config import load_settings
from rag.ingest import build_chunks, discover_files, ingest
from rag.store import get_client

# Podwójne spacje i dywiz na końcu linii zostają: ingest nie normalizuje ani nie dzieli tekstu.
SCENE_TEXT = "Scena 12 | SZKOŁA | DZIEŃ\nFILIP  wchodzi do kształ-\ncenia. " + "Długi opis. " * 40
SCENE = {
    "id": "scenariusz-12",
    "dokument": "scenariusz",
    "zrodlo": "s.pdf",
    "tekst": SCENE_TEXT,
    "meta": {"scena": "12", "strona": 14, "obiekt": "SZKOŁA", "postacie": ["FILIP"]},
}


@pytest.fixture
def settings():
    return replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=f"test_{uuid.uuid4().hex[:8]}",
        embed_model="test-model",
    )


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "chunks.jsonl").write_text(json.dumps(SCENE, ensure_ascii=False) + "\n", "utf-8")
    (tmp_path / "raport.txt").write_text("Raport z prepare_data.py", "utf-8")
    return tmp_path


def test_directory_yields_only_jsonl(data_dir):
    """`raport.txt` leży obok `chunks.jsonl`, ale nie jest źródłem wiedzy."""
    assert [p.name for p in discover_files([data_dir])] == ["chunks.jsonl"]


def test_other_file_types_are_rejected(data_dir):
    with pytest.raises(ValueError, match="prepare_data.py"):
        discover_files([data_dir / "raport.txt"])


def test_one_scene_is_one_unchanged_chunk(data_dir):
    (scene,) = build_chunks([data_dir])
    assert scene.page_content == SCENE_TEXT
    assert scene.metadata["chunking"] == "prepared"
    assert scene.metadata["source_ids"] == ["scenariusz#s12"]
    assert scene.metadata["postacie"] == ["FILIP"]


def test_ingest_jsonl_into_qdrant(tmp_path, settings, monkeypatch):
    path = tmp_path / "chunks.jsonl"
    path.write_text(json.dumps(SCENE, ensure_ascii=False) + "\n", "utf-8")
    seen: list[str] = []

    def fake_embed(texts, s):
        seen.extend(texts)
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    monkeypatch.setattr(ingest_module, "embed_documents", fake_embed)
    stats = ingest([path], settings)

    assert stats["chunks"] == 1 and stats["files"] == 1
    assert seen == [SCENE_TEXT]  # embedding z oryginalnego tekstu sceny
    points, _ = get_client(":memory:").scroll(settings.collection, with_payload=True)
    payload = points[0].payload
    assert payload["text"] == SCENE_TEXT
    assert payload["scena"] == "12" and payload["chunking"] == "prepared"
    assert payload["embed_model"] == "test-model"


def test_ingest_twice_overwrites_points(tmp_path, settings, monkeypatch):
    path = tmp_path / "chunks.jsonl"
    path.write_text(json.dumps(SCENE, ensure_ascii=False) + "\n", "utf-8")
    monkeypatch.setattr(
        ingest_module, "embed_documents", lambda texts, s: [[1.0, 0.0, 0.0, 0.0] for _ in texts]
    )
    ingest([path], settings)
    ingest([path], settings)  # stabilne id → ten sam punkt, bez duplikatów
    assert get_client(":memory:").count(settings.collection).count == 1


def test_ingest_without_files_explains(tmp_path, settings):
    with pytest.raises(RuntimeError, match="Brak chunków"):
        ingest([tmp_path], settings)
