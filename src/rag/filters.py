"""Metadata filtering: warunki na payload chunków (`rag ask --filter pole=wartość`).

Składnia jednego warunku (kilka `--filter` = wszystkie muszą być spełnione):
- `pole=wartość`      – równość, np. `source=scenariusz`, `scena=54`, `pora=NOC`;
- `pole=a,b,c`        – jedna z wartości (`MatchAny`), np. `scena=43,44,45`;
- `pole=od..do`       – zakres liczb (obie granice włącznie, jedna może być pusta),
                        np. `strona=40..60`, `strona=..20`.

Dla pól-list (np. `postacie`) Qdrant dopasowuje dowolny element listy: `postacie=FILIP` znajdzie
sceny, w których FILIP jest jedną z postaci. Pola z wartościami WIELKIMI LITERAMI w scenariuszu
(`UPPERCASE_FIELDS`) zamieniamy na wielkie litery, więc działa też `postacie=Filip`.
Liczby: tylko pola z `INTEGER_FIELDS` porównujemy jako liczby – `scena` to tekst („13A”, „117*”).

Filtr działa PRZED rankingiem (Qdrant przeszukuje tylko pasujące chunki) i łączy się z filtrem
scen (`SCENE_FILTER`). Indeksy payloadu (`store.PAYLOAD_INDEXES`) przyspieszają filtrowanie.
"""

from __future__ import annotations

from typing import Any

from qdrant_client import models

INTEGER_FIELDS = ("page", "strona", "strona_do")
UPPERCASE_FIELDS = ("postacie", "obiekt", "pora", "wn_pl")


def _value(field: str, raw: str) -> str | int:
    raw = raw.strip()
    if field in INTEGER_FIELDS:
        try:
            return int(raw)
        except ValueError as e:
            raise ValueError(f"--filter {field}={raw!r}: pole {field} jest liczbą") from e
    return raw.upper() if field in UPPERCASE_FIELDS else raw


def parse_filters(items: list[str] | None) -> dict[str, Any] | None:
    """`["scena=54", "strona=40..60"]` → `{"scena": "54", "strona": (40, 60)}`.

    Wartości: tekst/liczba (równość), lista (jedna z), krotka `(od, do)` (zakres, `None` = bez
    granicy). Błędny zapis → ValueError z przykładem poprawnego.
    """
    if not items:
        return None
    filters: dict[str, Any] = {}
    for item in items:
        field, sep, raw = item.partition("=")
        field = field.strip()
        if not sep or not field or not raw.strip():
            raise ValueError(
                f"--filter {item!r}: oczekiwano pole=wartość, np. --filter scena=54, "
                "--filter postacie=FILIP, --filter strona=40..60"
            )
        if ".." in raw:
            low, _, high = raw.partition("..")
            if field not in INTEGER_FIELDS:
                raise ValueError(
                    f"--filter {item!r}: zakres działa tylko dla pól liczbowych {INTEGER_FIELDS}"
                )
            filters[field] = (
                _value(field, low) if low.strip() else None,
                _value(field, high) if high.strip() else None,
            )
        elif "," in raw:
            filters[field] = [_value(field, v) for v in raw.split(",") if v.strip()]
        else:
            filters[field] = _value(field, raw)
    return filters


def _condition(field: str, value: Any) -> models.FieldCondition:
    if isinstance(value, tuple):
        low, high = value
        return models.FieldCondition(key=field, range=models.Range(gte=low, lte=high))
    if isinstance(value, list):
        return models.FieldCondition(key=field, match=models.MatchAny(any=value))
    return models.FieldCondition(key=field, match=models.MatchValue(value=value))


def build_filter(filters: dict[str, Any] | None) -> models.Filter | None:
    """Zamienia słownik `{pole: wartość | [wartości] | (od, do)}` na filtr Qdranta (AND warunków)."""
    if not filters:
        return None
    return models.Filter(must=[_condition(field, value) for field, value in filters.items()])
