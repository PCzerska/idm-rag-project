"""Zestawia dwa wyniki ewaluacji (eval/baseline/*.json) obok siebie, np. E5 vs agent.

Tylko odczyt: nic nie zapisuje, nie uruchamia modelu. Wynik to tabele markdown na stdout.

Użycie (z katalogu repo):
    py -X utf8 scripts/porownaj.py eval/baseline/E5_test.json eval/baseline/<wynik_agenta>.json
Przekierowanie do pliku (opcjonalnie): ... > porownanie.md
"""

import json
import sys
from pathlib import Path

METRYKI = [
    "recall@5",
    "mrr",
    "refusal_ok",
    "false_refusal",
    "correct_refusal",
    "citation_hit",
    "cited_recall",
    "inline_cited",
    "count_ok",
    "list_f1",
    "gen_error",
    "latency_s",
]
NIZSZE_LEPSZE = {"false_refusal", "gen_error", "latency_s"}
METRYKI_KATEGORII = ["refusal_ok", "citation_hit", "count_ok", "list_f1", "latency_s"]


def wczytaj(sciezka):
    return json.loads(Path(sciezka).read_text(encoding="utf-8"))


def fmt(v):
    return "–" if v is None else f"{v:.3f}"


def roznica(a, b):
    if a is None or b is None:
        return "–"
    return f"{b - a:+.3f}"


def tabela_ogolem(sa, sb, nazwa_a, nazwa_b):
    print(f"| metryka | {nazwa_a} | {nazwa_b} | różnica |")
    print("|---|---|---|---|")
    for m in METRYKI:
        a, b = sa.get(m), sb.get(m)
        uwaga = " (niżej = lepiej)" if m in NIZSZE_LEPSZE else ""
        print(f"| {m}{uwaga} | {fmt(a)} | {fmt(b)} | {roznica(a, b)} |")


def tabela_kategorie(ka, kb, nazwa_a, nazwa_b):
    kolumny = " | ".join(f"{m} ({nazwa_a} / {nazwa_b})" for m in METRYKI_KATEGORII)
    print(f"| kategoria | pytań | {kolumny} |")
    print("|---|---|" + "---|" * len(METRYKI_KATEGORII))
    for kat in sorted(set(ka) | set(kb)):
        a, b = ka.get(kat, {}), kb.get(kat, {})
        komorki = " | ".join(f"{fmt(a.get(m))} / {fmt(b.get(m))}" for m in METRYKI_KATEGORII)
        print(f"| {kat} | {b.get('questions', a.get('questions', '–'))} | {komorki} |")


def srednia(rows, klucz):
    wartosci = [r[klucz] for r in rows if r.get(klucz) is not None]
    return sum(wartosci) / len(wartosci) if wartosci else None


def sprawdz_porownywalnosc(da, db):
    ida = {r["id"] for r in da["rows"]}
    idb = {r["id"] for r in db["rows"]}
    if ida != idb:
        print(
            f"**UWAGA: różne zbiory pytań** (tylko w A: {len(ida - idb)}, tylko w B: {len(idb - ida)}). "
            "Porównanie jest wtedy niemiarodajne.\n"
        )
    splity = {r.get("split") for r in da["rows"]} | {r.get("split") for r in db["rows"]}
    if len(splity) > 1:
        print(f"**UWAGA: różne części zbioru (split): {sorted(map(str, splity))}**\n")


def main():
    if len(sys.argv) != 3:
        sys.exit("Użycie: py -X utf8 scripts/porownaj.py A.json B.json")
    pa, pb = sys.argv[1], sys.argv[2]
    nazwa_a, nazwa_b = Path(pa).stem, Path(pb).stem
    da, db = wczytaj(pa), wczytaj(pb)

    print(f"# Porównanie: {nazwa_a} vs {nazwa_b}\n")
    sprawdz_porownywalnosc(da, db)
    print(
        f"Pytań: {nazwa_a} = {da['summary'].get('questions')}, {nazwa_b} = {db['summary'].get('questions')}\n"
    )
    print("## Ogółem\n")
    tabela_ogolem(da["summary"], db["summary"], nazwa_a, nazwa_b)
    print("\n## Per kategoria\n")
    tabela_kategorie(da["by_category"], db["by_category"], nazwa_a, nazwa_b)

    for nazwa, d in ((nazwa_a, da), (nazwa_b, db)):
        kroki = srednia(d["rows"], "agent_steps")
        if kroki is not None:
            print(f"\n## Agent ({nazwa})\n")
            print(f"- średnia liczba wywołań narzędzi na pytanie: {kroki:.2f}")
            print(
                f"- średni agent_recall (część oczekiwanych scen zwróconych przez narzędzia): "
                f"{fmt(srednia(d['rows'], 'agent_recall'))}"
            )


if __name__ == "__main__":
    main()
