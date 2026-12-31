"""Zestawienie pomiarów retrievalu obok siebie (np. vector/off, vector/pin, hybrid/pin).

Użycie (z katalogu repo):
  uv run python scripts/summ.py                    # wszystkie pomiary dev z eval/results/
  uv run python scripts/summ.py plik1.json plik2.json

Tryb pomiaru (`RETRIEVAL` / `SCENE_FILTER` / `RERANK`) czytany jest z bloku `experiment` wyniku, a dla
starszych wyników – z bloku `config`. Pierwszy plik jest punktem odniesienia w porównaniu
„lepiej / gorzej” na końcu.
"""

from __future__ import annotations

import glob
import json
import statistics
import sys
from pathlib import Path
from typing import Any

METRICS = ("recall@1", "recall@3", "recall@5", "mrr")


def load_run(path: str) -> tuple[str, str, list[dict[str, Any]]]:
    """Nazwa pomiaru, tryb `scene_filter/retrieval[+rr][+rewr|+hyde]` (stare wyniki: off/vector) i wiersze."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    settings = {**data.get("config", {}), **data.get("experiment", {})}
    retrieval = settings.get("retrieval") or "vector"
    mode = f"{settings.get('scene_filter') or 'off'}/{retrieval[:4]}"  # np. pin/vect, pin/hybr
    if (settings.get("rerank") or "off") != "off":
        mode += "+rr"  # reranking cross-encoderem, np. pin/hybr+rr
    if (settings.get("query_rewrite") or "off") != "off":
        mode += "+" + settings["query_rewrite"][:4]  # query rewriting, np. pin/hybr+rewr, +hyde
    return Path(path).name[:15], mode, data["rows"]


def mean(rows: list[dict[str, Any]], key: str) -> float | None:
    """Średnia metryki po wierszach, które ją mają (pytania bez źródeł jej nie mają)."""
    values = [r[key] for r in rows if r.get(key) is not None]
    return round(statistics.mean(values), 3) if values else None


def cell(value: float | None) -> str:
    """Wartość do tabeli; brak danych jako „-”."""
    return "-" if value is None else str(value)


def main(paths: list[str]) -> None:
    """Drukuje metryki ogółem, R@5 per kategoria i porównanie z pierwszym pomiarem."""
    files = paths or sorted(glob.glob("eval/results/*_dev_*.json"))
    if not files:
        sys.exit("Brak pomiarów w eval/results/ – uruchom najpierw: make eval ARGS='--split dev'")
    runs = [load_run(p) for p in files]

    print(f"{'pomiar':16}{'tryb':18}{'n':>5}" + "".join(f"{m.upper():>9}" for m in METRICS))
    for name, mode, rows in runs:
        values = "".join(f"{cell(mean(rows, m)):>9}" for m in METRICS)
        print(f"{name:16}{mode:18}{len(rows):>5}{values}")

    categories = sorted({r["category"] for _, _, rows in runs for r in rows if r.get("category")})
    print("\nR@5 per kategoria")
    print(f"{'kategoria':22}" + "".join(f"{mode:>18}" for _, mode, _ in runs))
    for category in categories:
        cells = [
            cell(mean([r for r in rows if r.get("category") == category], "recall@5"))
            for _, _, rows in runs
        ]
        print(f"{category:22}" + "".join(f"{c:>18}" for c in cells))

    base_mode, base = runs[0][1], {r["id"]: r for r in runs[0][2]}
    for _, mode, rows in runs[1:]:
        better = worse = 0
        for r in rows:
            b = base.get(r["id"])
            if b and r.get("recall@5") is not None and b.get("recall@5") is not None:
                better += r["recall@5"] > b["recall@5"]
                worse += r["recall@5"] < b["recall@5"]
        print(f"\n{mode} vs {base_mode}: lepiej w {better} pytaniach, gorzej w {worse} (recall@5)")


if __name__ == "__main__":
    main(sys.argv[1:])
