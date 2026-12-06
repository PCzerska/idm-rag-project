"""Retrieval: zapytanie → embedding → top-k chunków z Qdranta.

Kroki: embedding pytania → wyszukiwanie w Qdrancie (dense albo hybrid, `RETRIEVAL`; filtr scen,
`SCENE_FILTER`) → opcjonalnie reranking cross-encoderem (`RERANK`, `rerank.py`).

Tu są też miejsca do rozbudowy (TODO) – kolejne techniki poprawy retrievalu omawiane na kursie.
Każde TODO jest opisane: co zrobić, gdzie, jak sprawdzić efekt (`make eval`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qdrant_client import models

from rag.config import Settings
from rag.embeddings import embed_query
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
        """Czytelna etykieta źródła, np. `regulamin.pdf, s. 3` albo `notatki.md › Chunking`."""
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

    # TODO(query-rewriting): query = rewrite_query(query, settings)
    vector = embed_query(query, settings)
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
    )

    hits = []
    for p in points:
        payload = dict(p.payload or {})
        hits.append(Hit(text=payload.pop("text", ""), score=p.score, metadata=payload))
    _check_embed_model(hits, settings)
    if settings.rerank != "off":
        pinned = pinned_scene_ids(client, collection, query, settings.scene_filter)
        hits = rerank(query, hits, k, settings.rerank_model, pinned)
    return hits


def _check_embed_model(hits: list[Hit], settings: Settings) -> None:
    """Wektory w kolekcji muszą pochodzić z TEGO SAMEGO modelu co embedding zapytania."""
    indexed_with = hits[0].metadata.get("embed_model") if hits else None
    if indexed_with and indexed_with != settings.embed_model:
        raise RuntimeError(
            f"Kolekcja zindeksowana modelem {indexed_with!r}, a EMBED_MODEL={settings.embed_model!r}. "
            "Embeddingi z różnych modeli są nieporównywalne – uruchom: make ingest ARGS=--recreate"
        )


# =============================================================================== TODO
# Poniższe funkcje są szkieletami do samodzielnej implementacji. Po każdej zmianie
# uruchom `make eval` i porównaj recall@k / MRR z wersją bazową (eval/results/).


def build_filter(filters: dict[str, Any] | None) -> models.Filter | None:
    """Zamienia słownik `{pole: wartość}` na filtr Qdranta (metadata filtering).

    Zaimplementowany jest tylko najprostszy przypadek: równość dla pól tekstowych.

    TODO(metadata-filtering):
    - listy wartości → `models.MatchAny(any=[...])`;
    - zakresy (np. strony, daty) → `models.FieldCondition(key=..., range=models.Range(gte=...))`;
    - flaga `--filter pole=wartość` w `cli.py` (komenda `ask`) przekazywana do `retrieve()`;
    - indeks payloadu dla nowych pól w `store.ensure_collection` (szybsze filtrowanie).
    Jak sprawdzić: `make ask Q="..." ARGS="--filter source=rag_wprowadzenie.md"` – wszystkie
    źródła w odpowiedzi muszą pochodzić z wybranego pliku.
    """
    if not filters:
        return None
    return models.Filter(
        must=[
            models.FieldCondition(key=key, match=models.MatchValue(value=value))
            for key, value in filters.items()
        ]
    )


# Hybrid search (dense + BM25, fuzja RRF) jest zrobiony: `RETRIEVAL=hybrid`, kod w `hybrid.py`,
# wektory sparse BM25 w `sparse.py`, zapis i zapytanie w `store.py`.


# Reranking (cross-encoder, `RERANK=cross`) jest zrobiony: kod w `rerank.py`, wywołanie wyżej
# w `retrieve()` (więcej kandydatów → cross-encoder → top-k).


def rewrite_query(query: str, settings: Settings) -> str:
    """TODO(query-rewriting): przepisz pytanie użytkownika na lepsze zapytanie do retrievalu.

    Dlaczego: pytania bywają potoczne, wieloczęściowe lub zależne od kontekstu rozmowy
    („a jak to wygląda na studiach II stopnia?”). Embedding takiego pytania słabo trafia.

    Co zrobić (wybierz wariant):
    - rewrite: poproś LLM (`llm.llm_client`, temperature=0) o jedno zwięzłe zapytanie
      w języku dokumentów, bez grzeczności i dygresji;
    - multi-query: wygeneruj 3 warianty, zrób retrieval dla każdego i połącz wyniki (RRF);
    - HyDE: wygeneruj hipotetyczną odpowiedź i zrób embedding JEJ zamiast pytania.
    Jak sprawdzić: `make eval`; zwróć uwagę na pytania wymagające połączenia kilku źródeł.
    """
    raise NotImplementedError("TODO(query-rewriting): zobacz docstring rewrite_query()")
