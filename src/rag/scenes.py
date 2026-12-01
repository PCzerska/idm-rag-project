"""Filtr po numerze sceny (metadata filtering) – TODO(metadata-filtering) z `retrieve.py`.

Tryby (`SCENE_FILTER` w `.env`):
- `off`  – bez zmian (domyślnie),
- `pin`  – chunki scen wspomnianych w pytaniu idą na początek wyników, resztę `k` dopełnia
           zwykłe wyszukiwanie dense po całej kolekcji,
- `only` – tylko chunki scen wspomnianych w pytaniu (jeśli pytanie ma numer sceny z indeksu).
Jeśli pytanie nie zawiera numeru sceny (albo numeru nie ma w indeksie) – zachowanie jak `off`.
Wynik nigdy nie przekracza `k`.
"""

from __future__ import annotations

from collections.abc import Iterable

from qdrant_client import QdrantClient, models

from rag.query_parse import expand_scenes, extract_scenes
from rag.store import search

SCENE_FIELD = "scena"


def known_scenes(client: QdrantClient, collection: str) -> set[str]:
    """Id scen (pole `scena` w payloadzie) istniejące w kolekcji; pusty zbiór bez takiego pola."""
    if not client.collection_exists(collection):
        return set()  # czytelny błąd rzuci `search`
    scenes: set[str] = set()
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            limit=256,
            offset=offset,
            with_payload=[SCENE_FIELD],
            with_vectors=False,
        )
        scenes.update(
            str(p.payload[SCENE_FIELD]) for p in points if p.payload and SCENE_FIELD in p.payload
        )
        if offset is None:
            return scenes


def _as_list(conditions) -> list:
    if conditions is None:
        return []
    return list(conditions) if isinstance(conditions, list) else [conditions]


def _combine(
    base: models.Filter | None,
    must: Iterable[models.Condition] = (),
    must_not: Iterable[models.Condition] = (),
) -> models.Filter:
    """Dokłada warunki do filtra podanego przez użytkownika (np. `--filter source=…`)."""
    return models.Filter(
        must=[*_as_list(base.must if base else None), *must] or None,
        should=base.should if base else None,
        must_not=[*_as_list(base.must_not if base else None), *must_not] or None,
    )


def _in_scenes(scenes: Iterable[str]) -> models.FieldCondition:
    return models.FieldCondition(key=SCENE_FIELD, match=models.MatchAny(any=list(scenes)))


def search_with_scenes(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query: str,
    mode: str,
    base_filter: models.Filter | None = None,
) -> list[models.ScoredPoint]:
    """Wyszukiwanie dense z opcjonalnym przypięciem scen wspomnianych w pytaniu."""
    if mode == "off":
        return search(client, collection, vector, k=k, query_filter=base_filter)
    requested = extract_scenes(query)
    pinned_ids = expand_scenes(requested, known_scenes(client, collection)) if requested else []
    if not pinned_ids:
        return search(client, collection, vector, k=k, query_filter=base_filter)

    pinned = search(
        client,
        collection,
        vector,
        k=k,
        query_filter=_combine(base_filter, must=[_in_scenes(pinned_ids)]),
    )
    if mode == "only" or len(pinned) >= k:
        return pinned[:k]
    rest = search(
        client,
        collection,
        vector,
        k=k - len(pinned),
        query_filter=_combine(base_filter, must_not=[_in_scenes(pinned_ids)]),
    )
    return pinned + rest
