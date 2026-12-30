"""Retrieval: zapytanie → embedding → top-k chunków z Qdranta.

Kroki: opcjonalnie przepisanie pytania przez LLM (`QUERY_REWRITE`, `query_rewrite.py`) →
embedding pytania → wyszukiwanie w Qdrancie (dense albo hybrid, `RETRIEVAL`; filtr scen,
`SCENE_FILTER`) → opcjonalnie sceny ze zdarzeń grafu (`GRAPH_EVENTS`, `event_search.py`) →
opcjonalnie reranking cross-encoderem (`RERANK`, `rerank.py`; z `EVENT_RERANK=prefix` widzi
też opisy dopasowanych zdarzeń).
`filters` to dodatkowe warunki na metadane (`rag ask --filter`, `filters.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rag.config import Settings
from rag.embeddings import embed_documents, embed_query
from rag.filters import build_filter
from rag.query_rewrite import search_query
from rag.rerank import rerank
from rag.scenes import pinned_scene_ids, search_with_scenes
from rag.store import get_client


@dataclass
class Hit:
    """Wynik retrievalu: chunk z metadanymi i score.

    Score zależy od trybu: cosinus (`vector`), RRF (`hybrid`) albo wynik cross-encodera (`RERANK`).
    """

    text: str
    score: float
    metadata: dict[str, Any]

    @property
    def source_ids(self) -> list[str]:
        return list(self.metadata.get("source_ids", []))

    def label(self) -> str:
        """Czytelna etykieta źródła, np. `scenariusz, s. 14 › scena 12`."""
        m = self.metadata
        label = str(m.get("source", "?"))
        if m.get("page"):
            label += f", s. {m['page']}"
        if m.get("section"):
            label += f" › {m['section']}"
        return label


def retrieve(
    query: str,
    settings: Settings,
    k: int | None = None,
    collection: str | None = None,
    filters: dict[str, Any] | None = None,
) -> list[Hit]:
    """Zwraca top-k chunków najbardziej podobnych do zapytania."""
    k = k or settings.top_k
    collection = collection or settings.collection
    client = get_client(settings.qdrant_url)

    # Query rewriting (QUERY_REWRITE=off|rewrite|hyde, rag/query_rewrite.py): tekst do embeddingu
    # i BM25 może pochodzić od LLM; filtr scen, reranking i generacja dostają oryginalne pytanie.
    sq = search_query(query, settings)
    if sq.is_passage:  # HyDE: hipotetyczny fragment scenariusza = embedding jak dla dokumentu
        vector = embed_documents([sq.dense], settings)[0]
    else:
        vector = embed_query(sq.dense, settings)
    # Reranking: pobieramy więcej kandydatów, cross-encoder wybierze z nich top-k (rag/rerank.py)
    n = max(k, settings.rerank_candidates) if settings.rerank != "off" else k
    # metadata filtering po numerze sceny (SCENE_FILTER=off|pin|only), zob. rag/scenes.py
    points = search_with_scenes(
        client,
        collection,
        vector,
        n,
        query,
        settings.scene_filter,
        build_filter(filters),
        settings.retrieval,  # vector | hybrid (rag/hybrid.py)
        sq.sparse,  # tekst do BM25
    )

    hits = []
    for p in points:
        payload = dict(p.payload or {})
        hits.append(Hit(text=payload.pop("text", ""), score=p.score, metadata=payload))
    _check_embed_model(hits, settings)
    if settings.graph_events != "off" and not sq.is_passage:
        # GraphRAG: sceny zdarzeń podobnych do pytania jako dodatkowi kandydaci (event_search.py)
        from rag.event_search import fuse_event_scenes

        hits = fuse_event_scenes(
            query, vector, hits, settings, collection, rerank_follows=settings.rerank != "off"
        )
    if settings.rerank != "off":
        pinned = pinned_scene_ids(client, collection, query, settings.scene_filter)
        texts = None
        if settings.event_rerank != "off" and settings.graph_events != "off":
            # cross-encoder czyta też opisy dopasowanych zdarzeń (EVENT_RERANK=prefix)
            from rag.event_search import rerank_text

            texts = [rerank_text(h, settings) for h in hits]
        hits = rerank(query, hits, k, settings.rerank_model, pinned, texts)
    return hits


def _check_embed_model(hits: list[Hit], settings: Settings) -> None:
    """Wektory w kolekcji muszą pochodzić z TEGO SAMEGO modelu co embedding zapytania."""
    indexed_with = hits[0].metadata.get("embed_model") if hits else None
    if indexed_with and indexed_with != settings.embed_model:
        raise RuntimeError(
            f"Kolekcja zindeksowana modelem {indexed_with!r}, a EMBED_MODEL={settings.embed_model!r}. "
            "Embeddingi z różnych modeli są nieporównywalne – uruchom: make ingest ARGS=--recreate"
        )
