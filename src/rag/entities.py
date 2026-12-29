"""Postacie i przedmioty scen z adnotacji (GraphRAG, etap 2): wczytanie i kontrola spójności.

Graf z metadanych (`graph.py`, etap 1) zna tylko postacie, które mówią – 48 ze 140 scen nie ma
żadnej kwestii – i nie zna przedmiotów (kominiarka, koperta, kamerka), o które pyta wiele pytań
o liczbę i ciągłość. Etap 2 dokłada te informacje z adnotacji scen w pliku `ENTITIES_PATH`
(1 linia = 1 scena):

    {"scena": "43", "obecne": ["KURCZAK", "PARAFIANKA 1"], "wspomniane": [],
     "przedmioty": ["kominiarka", "koperta"]}

- `obecne` – postacie, które są w scenie (działają, mówią, są widziane albo słychać je z nagrania
  czy zza drzwi), także bez kwestii i bez imienia, jeśli da się je wskazać (`OJCIEC BŁAŻEJKA`,
  pies `PIMPEK`); bez zbiorowości („ministranci z Lublina”, „tłum”);
- `wspomniane` – ktoś o postaci mówi albo myśli, ale jej w scenie nie ma (wzmianka to nie obecność);
- `przedmioty` – przedmioty ważne dla akcji, w mianowniku, małymi literami.

**Pochodzenie adnotacji.** Plik przygotował Claude (model Anthropic, Opus 5.5) 2026-12-29,
czytając po kolei tekst wszystkich 140 scen z `chunks.jsonl` – na prośbę autora projektu, zamiast
ekstrakcji przez lokalny model. To ręczna adnotacja, nie wynik skryptu: kodu, który ją odtwarza,
nie ma. Nazwy postaci są kanoniczne (`characters.py`). Plik nie zawiera cytatów ze scenariusza,
tylko nazwy, więc może leżeć w gicie (sam scenariusz – `data/raw/` – w nim nie leży).

Kontrola (`check_entities`, `rag graph --sprawdz`) jest automatyczna, bez oceny ręcznej:

- **błędy** – brak sceny albo scena spoza chunków, postać mówiąca w scenie (etykieta kwestii)
  nie jest w `obecne`, ta sama postać obecna i wspomniana, nazwa niekanoniczna;
- **do przejrzenia** – nazwa postaci spoza etykiet kwestii albo przedmiotu, której rdzenia nie ma
  w tekście sceny (wzmianka zaimkiem, „pies” zamiast „Pimpek”, nietypowa odmiana).

Adnotacja nazywa przedmiot tak jak tekst sceny („czapka”, „maska”). Synonimy scala dopiero
`canonical_item` (jawna tabela, jak imiona w `characters.py`), więc kontrola porównuje z tekstem
nazwę z adnotacji, a graf dostaje nazwę wspólną.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rag.characters import canonical_name

# Poza `DATA_DIR`: ingest wczytuje rekurencyjnie wszystkie pliki .jsonl z `data/` jako chunki.
ENTITIES_PATH = Path("graph/encje_sceny.jsonl")
FIELDS = ("obecne", "wspomniane", "przedmioty")

# Synonimy przedmiotów → nazwa wspólna (wszędzie). Uzasadnienie każdego wpisu (sprawdzone w scenach):
ITEM_ALIASES = {
    "komórka": "telefon",  # s36, s108: telefon Gucciego (w innych scenach „telefon”)
    "obuwie": "buty",  # s51: buty Dominiki, o które chodzi w s52, s66, s77
    "pismo święte": "biblia",  # s78A: Filip „kartkuje pismo święte”; w s24 „Biblia opada”
    "banknot": "pieniądze",  # s21A, s33, s58, s91: banknoty z tacy i sejfu
    # s42: białe czapki z otworami, „mogą zasłonić całą twarz jak kominiarki”; w s13A jest inna
    # czapka – adnotacja nazywa ją „czapka z daszkiem” (Brolin zbiera do niej pieniądze)
    "czapka": "kominiarka",
}
# Wyjątki zależne od sceny: (numer sceny, nazwa) → nazwa wspólna (na razie żadnych).
# Celowo bez „maska”: w s47 to tylko wzmianka o wcześniejszej akcji („w tej masce”), a w s102
# („w maskach i kapturach”) tekst nie mówi, że to te same kominiarki.
SCENE_ITEM_ALIASES: dict[tuple[str, str], str] = {}


def canonical_item(name: str, scene: str = "") -> str:
    """Nazwa wspólna przedmiotu (małe litery, synonimy scalone)."""
    name = " ".join(name.lower().split())
    return SCENE_ITEM_ALIASES.get((scene, name)) or ITEM_ALIASES.get(name, name)


def load_entities(
    path: Path = ENTITIES_PATH, merge_items: bool = True
) -> dict[str, dict[str, list[str]]]:
    """Adnotacja scen: numer sceny → `obecne`, `wspomniane`, `przedmioty` (pusty słownik bez pliku).

    Nazwy postaci przechodzą przez `canonical_name` (wariant → nazwa kanoniczna), przedmioty przez
    `canonical_item` (synonimy); `merge_items=False` zostawia nazwy przedmiotów z adnotacji
    (do kontroli z tekstem sceny).
    """
    if not path.exists():
        return {}
    result: dict[str, dict[str, list[str]]] = {}
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            number = str(row["scena"])
            fields = {f: [str(x) for x in row.get(f, [])] for f in FIELDS}
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            raise ValueError(
                f"{path}:{n}: zły wiersz adnotacji ({e}). Oczekiwany format: "
                '{"scena": "12", "obecne": [...], "wspomniane": [...], "przedmioty": [...]}.'
            ) from e
        if number in result:
            raise ValueError(f"{path}:{n}: scena {number} drugi raz. Zostaw jeden wiersz na scenę.")
        result[number] = {
            "obecne": _unique(canonical_name(x, number) for x in fields["obecne"]),
            "wspomniane": _unique(canonical_name(x, number) for x in fields["wspomniane"]),
            "przedmioty": _unique(
                canonical_item(x, number) if merge_items else " ".join(x.lower().split())
                for x in fields["przedmioty"]
            ),
        }
    return result


def _unique(items) -> list[str]:
    return list(dict.fromkeys(items))


def stem(word: str) -> str:
    """Rdzeń słowa do grubego dopasowania polskiej odmiany: 3–5 pierwszych liter.

    Ucinamy co najmniej 2 ostatnie litery krótkich słów, bo w odmianie zmienia się końcówka
    i spółgłoska przed nią: „maska” → „w masce”, „kasa” → „w kasie”.
    """
    word = word.lower()
    return word[: max(3, min(5, len(word) - 2))]


def name_in_text(name: str, text: str) -> bool:
    """Czy rdzeń każdego słowa nazwy występuje w tekście (bez wielkości liter)."""
    low = text.lower()
    return all(stem(w) in low for w in name.split())


def check_entities(
    scenes: list[dict[str, Any]],
    entities: dict[str, dict[str, list[str]]],
    speakers: dict[str, list[str]],
) -> dict[str, list[str]]:
    """Kontrola adnotacji względem chunków: `{"bledy": [...], "do_przejrzenia": [...]}`.

    `scenes` – sceny z `graph.load_scenes` (`scena`, `tekst`); `speakers` – numer sceny → postacie
    mówiące (z etykiet kwestii, po scaleniu wariantów, `graph.scene_characters`).
    """
    errors: list[str] = []
    review: list[str] = []
    numbers = [s["scena"] for s in scenes]
    errors += [f"s{n}: brak wiersza adnotacji" for n in numbers if n not in entities]
    errors += [f"s{n}: scena spoza chunków" for n in entities if n not in set(numbers)]
    all_speakers = {name for names in speakers.values() for name in names}
    for s in scenes:
        number = s["scena"]
        row = entities.get(number)
        if row is None:
            continue
        for name in speakers.get(number, []):
            if name not in row["obecne"]:
                errors.append(f"s{number}: {name} mówi w scenie, a nie ma go w `obecne`")
        for name in set(row["obecne"]) & set(row["wspomniane"]):
            errors.append(f"s{number}: {name} jednocześnie w `obecne` i `wspomniane`")
        for name in row["obecne"] + row["wspomniane"]:
            if name != name.upper() or name != canonical_name(name, number):
                errors.append(f"s{number}: niekanoniczna nazwa {name!r}")
            elif name not in all_speakers and not name_in_text(name, s["tekst"]):
                review.append(f"s{number}: postaci {name} nie ma w tekście sceny")
        for item in row["przedmioty"]:
            if not name_in_text(item, s["tekst"]):
                review.append(f"s{number}: przedmiotu {item!r} nie ma w tekście sceny")
    return {"bledy": errors, "do_przejrzenia": review}
