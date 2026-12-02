"""Zestawienie pomiarów retrievalu (off / pin / only) obok siebie.

Użycie (z folderu repo):
  py -m uv run python summ.py                    # wszystkie pomiary dev z eval/results
  py -m uv run python summ.py plik1.json plik2.json
Tryb (filtr scen/wyszukiwanie) czytany jest z bloku "config" zapisanego w wyniku.
"""

import glob
import json
import statistics as st
import sys

files = sys.argv[1:] or sorted(glob.glob("eval/results/*_dev_*.json"))
runs = []
for path in files:
    d = json.load(open(path, encoding="utf-8"))
    cfg = d.get("config", {})
    mode = f"{cfg.get('scene_filter') or '?'}/{(cfg.get('retrieval') or 'vector')[:4]}"  # np. pin/vect, pin/hybr
    runs.append((path.split("\\")[-1].split("/")[-1][:15], mode, d["rows"]))


def mean(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return round(st.mean(vals), 3) if vals else None


print(f"{'pomiar':16}{'tryb':11}{'n':>5}{'R@1':>7}{'R@3':>7}{'R@5':>7}{'MRR':>7}")
for name, mode, rows in runs:
    print(f"{name:16}{mode:11}{len(rows):>5}" + "".join(f"{mean(rows, k) if mean(rows, k) is not None else '-':>7}" for k in ("recall@1", "recall@3", "recall@5", "mrr")))

cats = sorted({r["category"] for _, _, rows in runs for r in rows if r.get("category")})
print("\nR@5 per kategoria")
print(f"{'kategoria':22}" + "".join(f"{mode:>11}" for _, mode, _ in runs))
for c in cats:
    cells = []
    for _, _, rows in runs:
        v = mean([r for r in rows if r.get("category") == c], "recall@5")
        cells.append("-" if v is None else str(v))
    print(f"{c:22}" + "".join(f"{x:>11}" for x in cells))

if len(runs) >= 2:
    base = {r["id"]: r for r in runs[0][2]}
    for name, mode, rows in runs[1:]:
        better = worse = 0
        for r in rows:
            b = base.get(r["id"])
            if b and r.get("recall@5") is not None and b.get("recall@5") is not None:
                better += r["recall@5"] > b["recall@5"]
                worse += r["recall@5"] < b["recall@5"]
        print(f"\n{mode} vs {runs[0][1]}: lepiej w {better} pytaniach, gorzej w {worse} (wg recall@5)")
