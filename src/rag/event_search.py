"""Retrieval po zdarzeniach z grafu (`GRAPH_EVENTS=fuse`, GraphRAG etap 6).

Zdarzenia (`events.py`) to krótkie opisy akcji fabuły – „Mały Kurczak wyjmuje klucze z kurtki
Proboszcza…” – pisane innymi słowami niż sam scenariusz (dialog, potoczny język). Pytanie
„Jak ministranci dostają się do sejfu?” bywa bliżej opisu zdarzenia niż tekstu sceny, więc
wyszukiwanie po zdarzeniach może znaleźć sceny, które retrieval po chunkach pomija.

Przepływ (`fuse_event_scenes`, woła go `retrieve.py` przed rerankingiem):

1. embedding pytania (ten sam co w retrievalu) → podobieństwo cosinusowe z embeddingami opisów
   zdarzeń (`event_text`: opis + powód), liczonymi raz na proces (`_INDEX`);
2. `EVENT_TOP` najlepszych zdarzeń → ich sceny (`W_SCENIE`); w pytaniach „dlaczego / czemu /
   po co” także sceny bezpośrednich przyczyn (`POWODUJE`) – powód często jest scenę wcześniej;
3. chunki tych scen (z Qdranta, `scene_count.all_scenes`) dołączamy do puli kandydatów:
   z rerankingiem (`RERANK=cross`) cross-encoder wybiera top-k z połączonej puli, bez rerankingu
   łączymy oba rankingi przez RRF (jak w `hybrid.py`);
4. każdy kandydat ze sceną dopasowanego zdarzenia dostaje w metadanych `zdarzenia` (id); przy
   `EVENT_RERANK=prefix` cross-encoder czyta `rerank_text`: opisy tych zdarzeń przed tekstem
   sceny. Na początku, bo para pytanie + tekst jest obcinana do 512 tokenów (`rerank.py`).
   Model generujący odpowiedź dalej dostaje sam tekst sceny.

Graf i zdarzenia nie zmieniają chunków ani kolekcji – dokładają tylko kandydatów.
Opis: docs/przeplyw_danych.md.
"""

from __future__ import annotations

import math
import re
from typing import TYPE_CHECKING

from rag.config import Settings

if TYPE_CHECKING:
    from rag.retrieve import Hit

RRF_K = 60  # stała RRF, jak w fuzji dense + BM25 (Qdrant)
WHY_RE = re.compile(r"\b(dlaczego|czemu|po co|z jakiego powodu|z jakiej przyczyny)\b", re.I)

# Indeks zdarzeń na proces: klucz (model embeddingów, czas zmiany plików grafu) → (id, wektor).
_INDEX: dict[tuple[str, float], list[tuple[str, list[float]]]] = {}
_SCENE_CHUNKS: dict[str, list[Hit]] = {}


def event_text(data: dict[str, str]) -> str:
    """Tekst zdarzenia do embeddingu: opis i powód (jeśli jest)."""
    why = data.get("dlaczego")
    return f"{data['opis']} Powód: {why}" if why else data["opis"]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def event_index(settings: Settings) -> list[tuple[str, list[float]]]:
    """Węzły zdarzeń z embeddingami opisów (liczone raz, potem z pamięci)."""
    from rag.embeddings import embed_documents
    from rag.events import EVENTS_PATH
    from rag.graph_answers import graph_for

    g = graph_for(settings)
    mtime = EVENTS_PATH.stat().st_mtime if EVENTS_PATH.exists() else 0.0
    key = (settings.embed_model, mtime)
    if key not in _INDEX:
        nodes = [n for n, d in g.nodes(data=True) if d["typ"] == "zdarzenie"]
        if not nodes:
            raise RuntimeError(
                "GRAPH_EVENTS=fuse, ale graf nie ma zdarzeń (brak graph/zdarzenia_sceny.jsonl). "
                "Uruchom z katalogu repo albo ustaw GRAPH_EVENTS=off."
            )
        vectors = embed_documents([event_text(g.nodes[n]) for n in nodes], settings)
        _INDEX[key] = list(zip(nodes, vectors, strict=True))
    return _INDEX[key]


def top_events(question: str, query_vector: list[float], settings: Settings) -> list[str]:
    """Węzły `EVENT_TOP` zdarzeń najbliższych pytaniu (w „dlaczego…” z przyczynami), od najlepszego."""
    from rag.events import POWODUJE
    from rag.graph_answers import graph_for

    g = graph_for(settings)
    ranked = sorted(event_index(settings), key=lambda nv: -_cosine(query_vector, nv[1]))
    top = [node for node, _ in ranked[: settings.event_top]]
    if WHY_RE.search(question):  # „dlaczego…” – przyczyny zaraz po zdarzeniu, które wyjaśniają
        with_causes = []
        for node in top:
            with_causes.append(node)
            with_causes += [u for u, _, k in g.in_edges(node, keys=True) if k == POWODUJE]
        top = with_causes
    return top


def event_scenes(
    question: str, query_vector: list[float], settings: Settings
) -> list[tuple[str, str]]:
    """Sceny z najlepszych zdarzeń: `(numer sceny, id zdarzenia)` bez powtórzeń, od najlepszej."""
    from rag.graph_answers import graph_for

    g = graph_for(settings)
    scenes: dict[str, str] = {}
    for node in top_events(question, query_vector, settings):
        scenes.setdefault(g.nodes[node]["scena"], node.split(":", 1)[1])
    return list(scenes.items())


def scene_chunks(settings: Settings, collection: str) -> list[Hit]:
    """Wszystkie chunki scen z kolekcji (raz na proces)."""
    from rag.scene_count import all_scenes
    from rag.store import get_client

    if collection not in _SCENE_CHUNKS:
        _SCENE_CHUNKS[collection] = all_scenes(get_client(settings.qdrant_url), collection)
    return _SCENE_CHUNKS[collection]


def _with_events(hit: Hit, matched: dict[str, list[str]]) -> Hit:
    """Hit z listą id dopasowanych zdarzeń swojej sceny w metadanych `zdarzenia` (jeśli są)."""
    from dataclasses import replace

    ids = matched.get(str(hit.metadata.get("scena")))
    return replace(hit, metadata={**hit.metadata, "zdarzenia": ids}) if ids else hit


def rerank_text(hit: Hit, settings: Settings) -> str:
    """Tekst dla cross-encodera: opisy dopasowanych zdarzeń sceny, potem tekst sceny."""
    from rag.graph_answers import graph_for

    ids = hit.metadata.get("zdarzenia") or []
    if not ids:
        return hit.text
    g = graph_for(settings)
    events = " ".join(f"Zdarzenie: {event_text(g.nodes[f'zdarzenie:{i}'])}" for i in ids)
    return f"{events}\n\n{hit.text}"


def fuse_event_scenes(
    question: str,
    query_vector: list[float],
    hits: list[Hit],
    settings: Settings,
    collection: str,
    rerank_follows: bool,
) -> list[Hit]:
    """Kandydaci z Qdranta + chunki scen ze zdarzeń.

    Z rerankingiem: sceny ze zdarzeń dopisane na końcu puli (kolejność ustali cross-encoder).
    Bez rerankingu: RRF obu rankingów; `Hit.score` to wtedy score RRF, długość listy bez zmian.
    """
    from dataclasses import replace

    from rag.graph_answers import graph_for

    g = graph_for(settings)
    matched: dict[str, list[str]] = {}  # scena → id dopasowanych zdarzeń (bez powtórzeń)
    for node in top_events(question, query_vector, settings):
        ids = matched.setdefault(g.nodes[node]["scena"], [])
        if node.split(":", 1)[1] not in ids:
            ids.append(node.split(":", 1)[1])
    found = [(scene, ids[0]) for scene, ids in matched.items()]
    hits = [_with_events(h, matched) for h in hits]
    by_scene: dict[str, list[Hit]] = {}
    for chunk in scene_chunks(settings, collection):
        by_scene.setdefault(str(chunk.metadata.get("scena")), []).append(chunk)
    have = {tuple(h.source_ids) for h in hits}
    extra: list[tuple[Hit, int]] = []
    for rank, (scene, event_id) in enumerate(found):
        for chunk in by_scene.get(scene, []):
            if tuple(chunk.source_ids) not in have:
                have.add(tuple(chunk.source_ids))
                chunk = replace(chunk, metadata={**chunk.metadata, "zdarzenie": event_id})
                extra.append((_with_events(chunk, matched), rank))
    if rerank_follows:
        return hits + [h for h, _ in extra]

    event_rank = {scene: r for r, (scene, _) in enumerate(found)}
    scores: list[tuple[float, Hit]] = []
    for r, h in enumerate(hits):
        score = 1 / (RRF_K + r + 1)
        er = event_rank.get(str(h.metadata.get("scena")))
        if er is not None:
            score += 1 / (RRF_K + er + 1)
        scores.append((score, h))
    scores += [(1 / (RRF_K + r + 1), h) for h, r in extra]
    fused = [replace(h, score=s) for s, h in sorted(scores, key=lambda sh: -sh[0])]
    return fused[: len(hits)]
