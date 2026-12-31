"""Ingest: chunki scen (`chunks.jsonl` z `prepare_data.py`) → embedding → Qdrant.

Podział scenariusza na sceny robi wcześniej `prepare_data.py`; tutaj każdy rekord JSONL to gotowy
chunk (`prepared.py`).
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

from langchain_core.documents import Document

from rag.config import Settings
from rag.embeddings import embed_documents
from rag.prepared import load_prepared
from rag.store import ensure_collection, get_client, upsert_chunks

log = logging.getLogger(__name__)


def discover_files(paths: list[Path]) -> list[Path]:
    """Rozwija katalogi do listy plików `.jsonl` (rekurencyjnie, posortowane)."""
    files: list[Path] = []
    for p in paths:
        if p.is_dir():
            files += sorted(p.rglob("*.jsonl"))
        elif not p.exists():
            log.warning("Pomijam brakujący plik: %s", p)
        elif p.suffix.lower() != ".jsonl":
            raise ValueError(
                f"{p}: ingest wczytuje tylko pliki .jsonl z chunkami. "
                "Z PDF-a scenariusza zbuduj je: uv run python prepare_data.py --in data/raw --out data/processed"
            )
        else:
            files.append(p)
    return files


def build_chunks(paths: list[Path]) -> list[Document]:
    """Wczytuje pliki i zwraca chunki gotowe do embeddingu (bez wywołań sieciowych)."""
    chunks: list[Document] = []
    for path in discover_files(paths):
        prepared = load_prepared(path)
        log.info("%s: %d chunków", path.name, len(prepared))
        chunks += prepared
    return chunks


def ingest(
    paths: list[Path],
    settings: Settings,
    collection: str | None = None,
    recreate: bool = False,
) -> dict[str, Any]:
    """Pełny ingest. Zwraca statystyki (liczba chunków, czasy etapów)."""
    collection = collection or settings.collection
    t0 = time.perf_counter()
    chunks = build_chunks(paths)
    if not chunks:
        raise RuntimeError(
            f"Brak chunków do zaindeksowania w: {[str(p) for p in paths]}. "
            "Najpierw zbuduj chunks.jsonl: uv run python prepare_data.py --in data/raw --out data/processed"
        )
    t1 = time.perf_counter()
    vectors = embed_documents([c.page_content for c in chunks], settings)
    t2 = time.perf_counter()
    client = get_client(settings.qdrant_url)
    ensure_collection(client, collection, dim=len(vectors[0]), recreate=recreate)
    upsert_chunks(client, collection, chunks, vectors, embed_model=settings.embed_model)
    t3 = time.perf_counter()
    return {
        "collection": collection,
        "chunks": len(chunks),
        "files": len({c.metadata["source"] for c in chunks}),
        "embed_s": round(t2 - t1, 2),
        "total_s": round(t3 - t0, 2),
    }
