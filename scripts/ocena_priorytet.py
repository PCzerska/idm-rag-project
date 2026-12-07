"""Skrócony arkusz oceny ręcznej: odpowiedzi, od których zależą wnioski o odmowach.

Pełne arkusze (`eval/baseline/*_ocena.csv`) mają 200 wierszy dla E5, E5_test i E1_test.
Ten skrypt wybiera z nich odpowiedzi z listy `PRIORITY` (odmowy oznaczone automatycznie jako
błędne, sprostowania fałszywej przesłanki, cytowanie innych scen) i dokleja do każdej
fragment oczekiwanej sceny – żeby ocenić odpowiedź bez otwierania scenariusza.

    uv run python scripts/ocena_priorytet.py build   # → eval/baseline/ocena_priorytet.csv
    uv run python scripts/ocena_priorytet.py merge   # oceny → eval/baseline/<pomiar>_ocena.csv

`merge` przepisuje wypełnione `ocena` / `przyczyna_bledu` / `uwagi` do pełnych arkuszy
(po `pomiar` + `id`), nie nadpisując ocen już tam wpisanych (chyba że `--force`). Potem:
`uv run rag grade eval/baseline/E5_test_ocena.csv --use-auto`.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "eval" / "baseline"
QUESTIONS = ROOT / "eval" / "pytania_ministranci.jsonl"
CHUNKS = ROOT / "data" / "processed" / "chunks.jsonl"
OUT = BASELINE / "ocena_priorytet.csv"

GRADE_FIELDS = ("ocena", "przyczyna_bledu", "uwagi")
CONTEXT_CHARS = 350  # znaków fragmentu sceny po obu stronach frazy ze złotego zbioru

TEST_REFUSAL = "test: odmowa – E1 i E5 różnią się, od tego zależy wniosek dev ↔ test"
TEST_BOTH = "test: odmowa w obu wersjach – czy odpowiedź była w kontekście?"
PREMISE = "dev: fałszywa przesłanka – sprostowanie po formule odmowy liczone jako odmowa?"
DEV_REFUSAL = "dev: odmowa oznaczona automatycznie jako błędna – potwierdzić"
CITATION = "cytuje inne sceny niż oczekiwane – czy odpowiedź mimo to poprawna?"
RETRIEVAL = "oczekiwanej sceny nie ma w kontekście – odpowiedź z innej sceny?"

# (priorytet, pomiar, id pytania, dlaczego sprawdzić)
PRIORITY: list[tuple[int, str, str, str]] = [
    *[
        (1, m, q, TEST_REFUSAL)
        for q in ("q125", "q128", "q136", "q142", "q148", "q154")
        for m in ("E5_test", "E1_test")
    ],
    *[
        (1, m, q, TEST_BOTH)
        for q in ("q134", "q139", "q150", "q156")
        for m in ("E5_test", "E1_test")
    ],
    *[(1, m, "q130", CITATION) for m in ("E5_test", "E1_test")],
    *[(2, "E5", q, PREMISE) for q in ("q117", "q118", "q119", "q120")],
    *[(2, "E5", q, DEV_REFUSAL) for q in ("q033", "q036", "q038", "q039", "q064", "q094")],
    (3, "E5", "q053", RETRIEVAL),
    *[(3, "E5", q, CITATION) for q in ("q002", "q027", "q055", "q092", "q100")],
]

COLUMNS = [
    "priorytet", "pomiar", "id", "kategoria", "dlaczego_sprawdzic", "pytanie", "oczekiwane",
    "odpowiedz_systemu", "ocena_auto", "przyczyna_auto", "oczekiwane_sceny", "znalezione_sceny",
    "cytowane_sceny", "fragment_sceny", *GRADE_FIELDS,
]  # fmt: skip


def read_sheet(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Arkusz oceny (średnik, UTF-8 z BOM) → (nagłówek, wiersze)."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        return list(reader.fieldnames or []), list(reader)


def write_sheet(path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
    """Zapis w tym samym formacie co `rag eval` (średnik, UTF-8 z BOM – Excel)."""
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)


def scene_texts(chunks_path: Path) -> dict[str, str]:
    """Numer sceny → pełny tekst (części długiej sceny sklejone)."""
    scenes: dict[str, str] = {}
    for line in chunks_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            scena = str(rec["meta"]["scena"])
            scenes[scena] = (scenes.get(scena, "") + "\n" + rec["tekst"]).strip()
    return scenes


def excerpt(text: str, phrase: str | None, chars: int = CONTEXT_CHARS) -> str:
    """Fragment tekstu wokół frazy (bez względu na wielkość liter); bez frazy – początek sceny."""
    flat = re.sub(r"\s+", " ", text)
    pos = flat.lower().find(phrase.lower()) if phrase else -1
    if pos < 0:
        return flat[: 2 * chars] + ("…" if len(flat) > 2 * chars else "")
    start, end = max(0, pos - chars), min(len(flat), pos + len(phrase) + chars)
    return ("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else "")


def fragments(question: dict, scenes: dict[str, str]) -> str:
    """Fragmenty wszystkich oczekiwanych scen pytania, każdy z numerem sceny."""
    parts = []
    for src in question.get("zrodla", []):
        scena = str(src.get("scena", ""))
        if scena in scenes:
            parts.append(f"[s{scena}] {excerpt(scenes[scena], src.get('fraza'))}")
    return "\n\n".join(parts) or "(pytanie bez oczekiwanych scen)"


def build(out: Path = OUT) -> int:
    """Tworzy skrócony arkusz; zwraca liczbę wierszy. Nie nadpisuje arkusza z ocenami."""
    if out.exists() and any(r.get("ocena", "").strip() for r in read_sheet(out)[1]):
        raise SystemExit(
            f"{out} ma już oceny – najpierw `merge`, potem usuń plik i zbuduj ponownie"
        )
    questions = {
        q["id"]: q for q in map(json.loads, QUESTIONS.read_text(encoding="utf-8").splitlines()) if q
    }
    scenes = scene_texts(CHUNKS)
    sheets = {m: {r["id"]: r for r in read_sheet(BASELINE / f"{m}_ocena.csv")[1]}
              for m in {m for _, m, _, _ in PRIORITY}}  # fmt: skip
    rows = []
    for prio, measurement, qid, why in PRIORITY:
        src = sheets[measurement][qid]
        rows.append(
            {
                **{c: src.get(c, "") for c in COLUMNS if c in src},
                "priorytet": str(prio),
                "pomiar": measurement,
                "dlaczego_sprawdzic": why,
                "fragment_sceny": fragments(questions[qid], scenes),
            }
        )
    write_sheet(out, COLUMNS, rows)
    return len(rows)


def merge(sheet: Path = OUT, baseline: Path = BASELINE, force: bool = False) -> dict[str, int]:
    """Przepisuje oceny ze skróconego arkusza do pełnych; zwraca liczbę przepisanych per pomiar."""
    _, graded = read_sheet(sheet)
    graded = [r for r in graded if r.get("ocena", "").strip()]
    counts: dict[str, int] = {}
    for measurement in sorted({r["pomiar"] for r in graded}):
        path = baseline / f"{measurement}_ocena.csv"
        header, rows = read_sheet(path)
        by_id = {r["id"]: r for r in rows}
        for g in (r for r in graded if r["pomiar"] == measurement):
            target = by_id[g["id"]]
            if target.get("ocena", "").strip() and not force:
                if target["ocena"].strip() != g["ocena"].strip():
                    print(f"pomijam {measurement} {g['id']}: już ocenione jako {target['ocena']!r}")
                continue
            for field in GRADE_FIELDS:
                target[field] = g.get(field, "")
            counts[measurement] = counts.get(measurement, 0) + 1
        write_sheet(path, header, rows)
    return counts


def main() -> None:
    """CLI: `build` albo `merge [--force]`."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("action", choices=["build", "merge"])
    ap.add_argument("--force", action="store_true", help="merge: nadpisz oceny w pełnych arkuszach")
    args = ap.parse_args()
    if args.action == "build":
        print(f"Zapisano {OUT.relative_to(ROOT)}: {build()} odpowiedzi do oceny")
    else:
        counts = merge(force=args.force)
        for measurement, n in counts.items():
            print(f"{measurement}_ocena.csv: przepisano {n} ocen")
        if not counts:
            print("Brak nowych ocen do przepisania (kolumna `ocena` pusta).")


if __name__ == "__main__":
    main()
