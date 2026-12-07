"""Testy ingestu: pliki `.jsonl` (gotowe chunki scen) omijają normalizację i chunking startera.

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

# Tekst, który normalizacja startera by zmieniła (dywiz na końcu linii, podwójne spacje),
# i dłuższy niż `chunk_size` – chunking startera by go podzielił.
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
        chunking="recursive",
        chunk_size=200,
        chunk_overlap=20,
        embed_model="test-model",
    )


@pytest.fixture
def data_dir(tmp_path):
    (tmp_path / "chunks.jsonl").write_text(json.dumps(SCENE, ensure_ascii=False) + "\n", "utf-8")
    (tmp_path / "notatki.md").write_text("# Sekcja\n\n" + "Zdanie notatki. " * 30, "utf-8")
    (tmp_path / "arkusz.csv").write_text("a,b\n", "utf-8")  # nieobsługiwane rozszerzenie
    return tmp_path


def test_discover_files_includes_jsonl(data_dir):
    names = [p.name for p in discover_files([data_dir])]
    assert names == ["chunks.jsonl", "notatki.md"]


def test_jsonl_skips_normalization_and_chunking(data_dir, settings):
    chunks = build_chunks([data_dir], settings)
    scenes = [c for c in chunks if c.metadata["source"] == "scenariusz"]
    notes = [c for c in chunks if c.metadata["source"] == "notatki.md"]

    (scene,) = scenes  # 1 scena = 1 chunk, mimo że tekst jest dłuższy niż chunk_size
    assert scene.text == SCENE_TEXT  # bez basic_clean / join_split_words
    assert scene.metadata["chunking"] == "prepared"
    assert scene.metadata["source_ids"] == ["scenariusz#s12"]
    assert scene.metadata["postacie"] == ["FILIP"]

    assert len(notes) > 1  # pozostałe pliki nadal idą przez chunking startera
    assert {c.metadata["chunking"] for c in notes} == {"recursive"}
    assert notes[0].metadata["source_ids"] == ["notatki.md#Sekcja"]


def test_jsonl_ignores_chunking_strategy(data_dir, settings):
    chunks = build_chunks([data_dir], settings, strategy="fixed")
    (scene,) = [c for c in chunks if c.metadata["source"] == "scenariusz"]
    assert scene.metadata["chunking"] == "prepared"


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
    with pytest.raises(RuntimeError, match="Brak dokumentów"):
        ingest([tmp_path], settings)
