"""Hybrid search: dense (embeddingi) + BM25 (wektory sparse), oba w Qdrancie, fuzja RRF.

BM25 łapie dokładne słowa i nazwy („Lwów”, „kominiarka”, imię psa), z którymi embeddingi radzą sobie
słabo. Oba rankingi liczy Qdrant w jednym zapytaniu (`store.hybrid_query`): `prefetch` dense
i `prefetch` bm25, potem RRF: score = Σ 1 / (60 + pozycja). `Hit.score` w trybie hybrydowym
to więc score RRF (kilka setnych), a nie podobieństwo kosinusowe.

Wektory `bm25` powstają przy ingeście (`sparse.py`, `store.upsert_chunks`). Kolekcja zbudowana
przed ich wprowadzeniem wymaga `make ingest ARGS=--recreate`.
"""

from __future__ import annotations

from qdrant_client import QdrantClient, models

from rag.sparse import query_vector
from rag.store import hybrid_query, search

CANDIDATES = 20  # ilu kandydatów bierzemy z każdego rankingu przed fuzją (min.; przy dużym k 4·k)


def hybrid_search(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query: str,
    query_filter: models.Filter | None = None,
) -> list[models.ScoredPoint]:
    """Top-k po fuzji RRF rankingu dense i BM25; filtr (np. sceny) obowiązuje w obu rankingach."""
    sparse = query_vector(query)
    if sparse is None:  # pytanie z samych stop-słów: BM25 nic nie wniesie
        return search(client, collection, vector, k=k, query_filter=query_filter)
    return hybrid_query(
        client,
        collection,
        vector,
        sparse,
        k=k,
        candidates=max(CANDIDATES, 4 * k),
        query_filter=query_filter,
    )
