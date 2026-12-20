"""Analiza błędów agenta z wyniku `rag eval --agent` (eval/baseline/*.json).

Tylko odczyt: nic nie zapisuje, nie uruchamia modelu. Wynik to tabele markdown na stdout.
Hipotezy przyczyn są liczone prostymi regułami z metryk automatycznych i wymagają potwierdzenia
ręcznego (nie oceniają poprawności odpowiedzi; od tego jest ocena ręczna i `rag grade`).

Użycie (z katalogu repo):
    py -X utf8 scripts/bledy_agenta.py wynik_agenta.json
    py -X utf8 scripts/bledy_agenta.py wynik_agenta.json eval/baseline/E5.json   # z porównaniem
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

PREFIKS = "scenariusz#s"


def wczytaj(sciezka):
    return json.loads(Path(sciezka).read_text(encoding="utf-8"))


def sceny(lista):
    return [str(s).removeprefix(PREFIKS) for s in (lista or [])]


def narzedzia(wiersz):
    nazwy = Counter(
        c.get("name", "?") if isinstance(c, dict) else "?" for c in wiersz.get("tool_calls") or []
    )
    return ", ".join(f"{n}×{k}" if k > 1 else n for n, k in nazwy.items()) or "brak"


def hipoteza(w):
    """Pierwsza pasująca reguła; None = brak błędu według metryk automatycznych."""
    oczekiwane = w.get("expected_sources") or []
    if w.get("gen_error"):
        return "błąd wywołania (brak śladu)"
    if w.get("agent_finished") is False:
        return "limit kroków (agent nie skończył)"
    recall = w.get("agent_recall")
    if oczekiwane and recall is not None and recall < 1:
        return f"narzędzia nie dotarły do wszystkich oczekiwanych scen (recall {recall:.2f})"
    ma_slad = "agent_recall" in w  # bez tego pola nie wiadomo, czy narzędzia dotarły do scen
    if w.get("false_refusal"):
        return (
            "dotarł do oczekiwanych scen, ale odmówił"
            if ma_slad
            else "odmówił (plik bez agent_recall: nie wiadomo, czy dotarł do scen)"
        )
    if oczekiwane and w.get("citation_hit") is False:
        return (
            "dotarł do scen, odpowiedział, ale nie zacytował oczekiwanej sceny"
            if ma_slad
            else "brak oczekiwanej sceny w cytatach (plik bez agent_recall: nie wiadomo, czy dotarł)"
        )
    if not oczekiwane and w.get("correct_refusal") is False:
        return "odpowiedział na pytanie bez odpowiedzi w dokumentach"
    if w.get("count_ok") is False:
        return "błędna liczba scen w odpowiedzi"
    return None


def poprawny(w):
    """Automatycznie: żadna z metryk nie jest jawnie fałszywa. To nie jest ocena poprawności."""
    return not any(
        w.get(k) is False for k in ("refusal_ok", "citation_hit", "count_ok")
    ) and not w.get("gen_error")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("Użycie: py -X utf8 scripts/bledy_agenta.py wynik_agenta.json [E5.json]")
    agent = wczytaj(sys.argv[1])
    wiersze = agent["rows"]
    if not any("agent_steps" in w or w.get("structured_mode") == "agent" for w in wiersze):
        print("**UWAGA: ten plik nie wygląda na wynik trybu `--agent` (brak pól agent_*).**\n")

    print(f"# Błędy agenta: {Path(sys.argv[1]).stem}\n")
    bledy = [(w, hipoteza(w)) for w in wiersze]
    bledy = [(w, h) for w, h in bledy if h]
    print(f"Pytań: {len(wiersze)}, z błędem według metryk automatycznych: {len(bledy)}\n")

    print("## Hipotezy przyczyn (do potwierdzenia ręcznie)\n")
    print("| hipoteza | liczba pytań |\n|---|---|")
    ogolne = Counter(h.split(" (")[0] for _, h in bledy)
    for h, k in ogolne.most_common():
        print(f"| {h} | {k} |")

    print("\n## Pytania z błędem\n")
    print(
        "| id | kategoria | hipoteza | narzędzia | kroki | oczekiwane sceny | dotarł do | zacytował |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for w, h in bledy:
        print(
            f"| {w['id']} | {w.get('category', '–')} | {h} | {narzedzia(w)} | {w.get('agent_steps', '–')} | "
            f"{', '.join(sceny(w.get('expected_sources'))) or '–'} | {', '.join(sceny(w.get('agent_scenes'))) or '–'} | "
            f"{', '.join(sceny(w.get('cited_sources'))) or '–'} |"
        )

    if len(sys.argv) == 3:
        baza = {w["id"]: w for w in wczytaj(sys.argv[2])["rows"]}
        wspolne = [w for w in wiersze if w["id"] in baza]
        if len(wspolne) != len(wiersze) or len(baza) != len(wiersze):
            print(
                f"\n**UWAGA: różne zbiory pytań (wspólnych {len(wspolne)} z {len(wiersze)} vs {len(baza)}). "
                "Porównanie dotyczy tylko wspólnych.**"
            )
        per_kat = defaultdict(lambda: {"lepiej": [], "gorzej": [], "bez zmian": 0})
        for w in wspolne:
            a, b = poprawny(w), poprawny(baza[w["id"]])
            kat = w.get("category", "–")
            if a and not b:
                per_kat[kat]["lepiej"].append(w["id"])
            elif b and not a:
                per_kat[kat]["gorzej"].append(w["id"])
            else:
                per_kat[kat]["bez zmian"] += 1
        print(
            f"\n## Agent vs {Path(sys.argv[2]).stem}: gdzie pomaga, gdzie szkodzi (metryki automatyczne)\n"
        )
        print("| kategoria | agent lepszy | agent gorszy | bez zmian |\n|---|---|---|---|")
        for kat in sorted(per_kat):
            d = per_kat[kat]
            print(f"| {kat} | {len(d['lepiej'])} | {len(d['gorzej'])} | {d['bez zmian']} |")
        print(
            "\nPytania, w których agent jest lepszy: "
            + (", ".join(i for d in per_kat.values() for i in d["lepiej"]) or "brak")
        )
        print(
            "Pytania, w których agent jest gorszy: "
            + (", ".join(i for d in per_kat.values() for i in d["gorzej"]) or "brak")
        )
        print(
            "\n(Lepszy/gorszy = ma/nie ma jawnie fałszywej metryki refusal_ok, citation_hit, count_ok. "
            "Metryki list i jakość odpowiedzi trzeba ocenić ręcznie.)"
        )


if __name__ == "__main__":
    main()
