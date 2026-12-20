"""Liczenie scen w kodzie po nagłówkach (`SCENE_COUNT=meta`) zamiast przez model.

„Ile scen ma w nagłówku NOC?” ma 13 trafień, a model widzi top-k (5) scen, więc nie może ich
policzyć. Nagłówek każdej sceny jest w payloadzie (`wn_pl`, `obiekt`, `pora`), więc liczymy
w kodzie, po WSZYSTKICH scenach kolekcji, bez embeddingów i bez LLM.

Kroki: `parse_count_question` (pytanie → warunki), `select` (warunki → sceny), `count_scenes`
(odpowiedź z listą scen i cytatami).

Zasada: lepiej nie policzyć, niż policzyć co innego. Każde słowo pytania musi być zrozumiane
(warunek albo słowo z `_FILLER`) i każdy warunek musi pasować do jakiegoś nagłówka. Inaczej zwracamy
`None` i pytanie idzie zwykłą ścieżką RAG – np. „w ilu scenach pojawia się kominiarka” (to treść
sceny, nie nagłówek) albo „ile scen dzieje się poza kościołem”.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from qdrant_client import QdrantClient, models

from rag.config import Settings
from rag.filters import build_filter
from rag.retrieve import Hit
from rag.store import get_client

MAX_LISTED = 30  # dłuższych list (np. 84 wnętrza) nie wypisujemy w całości, tylko przykłady
EXAMPLES = 5

_FOLD = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")

# Wszystkie wzorce działają na tekście bez polskich znaków (`_fold`).
_COUNT = re.compile(
    r"\b(?:w\s+)?(?:ile|ilu)\s+(?:(?:jest|mamy)\s+)?(?:scen(?:ach)?|naglowk(?:ow|ach)(?:\s+scen)?)\b",
    re.IGNORECASE,
)
_PARENS = re.compile(r"\(([^)]*)\)")
_EXAMPLE = re.compile(r"\s*(?:np\b|takze\b|rowniez\b|lacznie z|w tym\b)", re.IGNORECASE)
_UPPER = re.compile(r"\b[A-Z]{3,}(?:\s+[A-Z]{2,})*\b")  # dosłowna fraza z nagłówka: POD KOSCIOLEM
_LETTER = re.compile(r"\bz liter\w+(?: w numer\w+)?", re.IGNORECASE)  # sceny typu 13A
_WN_PL = re.compile(r"\b(?:wnetrz\w*|plener\w*|WN|PL)\b", re.IGNORECASE)
_WN_PL_EXTRA = re.compile(r"\b(?:czyst\w+|mieszan\w+)\b", re.IGNORECASE)
_TIMES = {
    "noc": re.compile(r"\bnoc(?:a|y|n\w+)?\b", re.IGNORECASE),
    "dzien": re.compile(r"\b(?:dzien(?:n\w+)?|dnia)\b", re.IGNORECASE),
    "wieczor": re.compile(r"\bwiecz[oe]r\w*", re.IGNORECASE),
    "swit": re.compile(r"\bswi(?:t\w*|cie)\b", re.IGNORECASE),
}

# Słowa bez znaczenia dla warunku. Celowo NIE ma tu „z”, „bez”, „poza”, „nie”, „i”, „pojawia”:
# zmieniają sens pytania, więc takie pytanie zostawiamy modelowi.
_FILLER = frozenset(
    "ile ilu a to w we na sie scen scena sceny scenach scenariusz scenariusza scenariuszu jest sa "
    "ma maja toczy dzieje rozgrywa odbywa miejsce akcja slowo slowem ze naglowek naglowku "
    "naglowki naglowkach naglowkow zawiera zawieraja oznaczenie oznaczona oznaczonych".split()
)
# „W ilu nagłówkach występuje…” to pytanie o nagłówek, „w ilu scenach występuje…” – o treść sceny.
_HEADING_ONLY = frozenset({"wystepuje", "pojawia"})

# „POD KOŚCIOŁEM” to inne miejsce niż „KOŚCIÓŁ”, więc przyimek jest częścią nazwy miejsca.
_OUTSIDE = frozenset({"pod", "przed", "za", "przy", "nad", "obok"})
_INSIDE = frozenset({"w", "we", "na"})
# Końcówki odmiany; słowa pasują, gdy mają wspólny początek, a reszta to tylko końcówki.
_ENDINGS = frozenset(
    "a e i o u y ie iu ii em om ow ach ami ego ej emu im ym iem ia ol ele".split() + [""]
)

Place = tuple[str, str]  # (przyimek albo "", słowo), np. ("pod", "kosciolem")


@dataclass
class CountQuery:
    """Warunki z pytania. Wszystkie muszą być spełnione; wewnątrz `phrases` i `places` – dowolny."""

    phrases: list[str] = field(default_factory=list)  # dosłowne frazy: „MIESZKANIE FILIPA”
    places: list[list[Place]] = field(default_factory=list)  # miejsca w dowolnej odmianie
    time: str | None = None  # noc | dzien | wieczor | swit
    letter: bool = False  # tylko sceny z literą w numerze
    wn_pl: bool = False  # podział na wnętrza i plenery
    context: list[str] = field(default_factory=list)  # słowa, które musi potwierdzić nagłówek


def _fold(text: str) -> str:
    return text.translate(_FOLD)


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _fold(text).lower())


def same_word(a: str, b: str) -> bool:
    """Czy to odmiany jednego słowa: „dachu” ~ „dach”, ale „parku” ≠ „parking”."""
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a == b or (n >= 3 and a[n:] in _ENDINGS and b[n:] in _ENDINGS)


def _places(words: list[str]) -> list[Place]:
    """Słowa z przyimkiem, który je poprzedza: „ulica pod kościołem” → ("", ulica), (pod, …)."""
    out: list[Place] = []
    prep = ""
    for word in words:
        if word in _OUTSIDE:
            prep = word
        elif word in _INSIDE:
            prep = ""
        else:
            out.append((prep, word))
    return out


def parse_count_question(question: str) -> CountQuery | None:
    """Warunki z pytania „ile scen…” albo `None`, gdy to nie jest pytanie o liczbę nagłówków."""
    text = _fold(question)
    if not _COUNT.search(text):
        return None
    query = CountQuery()

    # Nawias: przykład („np. 24A”) pomijamy, dosłowny nagłówek („nagłówek zawiera ZAKRYSTIA”)
    # zastępuje opis miejsca przed nawiasem, a reszta to kolejne możliwości („market, sklep”).
    definition = ""
    for inside in _PARENS.findall(text):
        if not _EXAMPLE.match(inside) and _UPPER.search(inside):
            definition = inside
    text = _PARENS.sub(
        lambda m: " " if m[1] == definition or _EXAMPLE.match(m[1]) else f", {m[1]} ", text
    )

    heading = re.search(r"\bnaglow", text, re.IGNORECASE) is not None
    filler = _FILLER | _HEADING_ONLY if heading else _FILLER

    text = re.sub(r"\bpor\w+ dnia\b", " ", text, flags=re.IGNORECASE)
    if _LETTER.search(text):
        query.letter, text = True, _LETTER.sub(" ", text)
    if _WN_PL.search(text):
        query.wn_pl, text = True, _WN_PL_EXTRA.sub(" ", _WN_PL.sub(" ", text))
    times = [name for name, pattern in _TIMES.items() if pattern.search(text)]
    if len(times) > 1:
        return None  # „w dzień i w nocy” – niejednoznaczne
    if times:
        query.time, text = times[0], _TIMES[times[0]].sub(" ", text)

    if definition:
        query.phrases = [" ".join(_words(p)) for p in _UPPER.findall(definition)]
        left = [w for w in _words(_UPPER.sub(" ", definition)) if w not in {"lub", "albo"}]
        if any(w not in _FILLER for w in left):
            return None
        query.context = [w for w in _words(text) if w not in filler | _OUTSIDE | {"lub", "albo"}]
    else:
        query.phrases = [" ".join(_words(p)) for p in _UPPER.findall(text)]
        query.places = _alternatives(_UPPER.sub(" , ", text), filler)

    has_condition = query.phrases or query.places or query.time or query.letter or query.wn_pl
    return query if has_condition else None


def _alternatives(text: str, filler: frozenset[str]) -> list[list[Place]]:
    """„w mieszkaniu lub pokoju Filipa” → [mieszkaniu Filipa], [pokoju Filipa]."""
    parts = re.split(r"[,;:?]|\blub\b|\balbo\b", text, flags=re.IGNORECASE)
    keep = _INSIDE  # przyimki „w”, „na” kończą zasięg „pod”, `_places` je potem usuwa
    words = [[w for w in _words(p) if w in keep or w not in filler] for p in parts]
    places = [p for p in map(_places, words) if p]
    if len(places) > 1 and re.search(r"\b(?:lub|albo)\b", text, re.IGNORECASE):
        owner = places[-1][1:]
        places = [p + owner if len(p) == 1 else p for p in places[:-1]] + places[-1:]
    return places


def _heading(meta: dict[str, Any]) -> str:
    """Nagłówek sceny bez WN/PL, np. „KOŚCIÓŁ. ZAKRYSTIA. DZIEŃ”."""
    return ". ".join(str(meta[key]) for key in ("obiekt", "pora") if meta.get(key))


def _has_phrase(meta: dict[str, Any], phrase: str) -> bool:
    return f" {phrase} " in f" {' '.join(_words(_heading(meta)))} "


def _has_place(meta: dict[str, Any], place: list[Place]) -> bool:
    segments = re.split(r"[./]", _heading(meta))
    found = [p for segment in segments for p in _places(_words(segment))]
    return all(any(prep == fp and same_word(word, fw) for fp, fw in found) for prep, word in place)


def select(query: CountQuery, hits: list[Hit]) -> list[Hit] | None:
    """Sceny spełniające warunki; `None`, gdy któregoś warunku nie potwierdza żaden nagłówek."""
    selected = hits
    for options, test in ((query.phrases, _has_phrase), (query.places, _has_place)):
        if not options:
            continue
        if not all(any(test(h.metadata, o) for h in hits) for o in options):
            return None  # np. „kominiarka” – tego słowa nie ma w nagłówkach
        selected = [h for h in selected if any(test(h.metadata, o) for o in options)]
    if query.time:
        selected = [h for h in selected if _has_phrase(h.metadata, query.time)]
    if query.letter:
        selected = [h for h in selected if re.search(r"[A-Z]", str(h.metadata["scena"]))]
    vocabulary = {w for h in selected for w in _words(_heading(h.metadata))}
    if not all(any(same_word(w, v) for v in vocabulary) for w in query.context):
        return None
    return selected or None


def _scene_order(hit: Hit) -> tuple[int, str]:
    scene = str(hit.metadata["scena"])
    return int(re.match(r"\d*", scene)[0] or 0), scene


def all_scenes(
    client: QdrantClient, collection: str, query_filter: models.Filter | None = None
) -> list[Hit]:
    """Wszystkie chunki scen z kolekcji w kolejności numerów (bez wyszukiwania, `score` = 1)."""
    if not client.collection_exists(collection):
        return []  # czytelny błąd rzuci `retrieve`
    hits: list[Hit] = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection, scroll_filter=query_filter, limit=256, offset=offset, with_vectors=False
        )
        for point in points:
            payload = dict(point.payload or {})
            if "scena" in payload:
                hits.append(Hit(payload.pop("text", ""), 1.0, payload))
        if offset is None:
            return sorted(hits, key=_scene_order)


def _wn_pl_group(hit: Hit) -> str:
    value = hit.metadata.get("wn_pl")
    if not value:
        return "bez oznaczenia"
    return {"WN": "wnętrza (WN)", "PL": "plenery (PL)"}.get(value, "mieszane (WN/PL)")


def count_scenes(
    question: str,
    settings: Settings,
    collection: str | None = None,
    filters: dict[str, Any] | None = None,
) -> tuple[str, list[Hit]] | None:
    """Odpowiedź na „ile scen…” ze znacznikami [n] i cytowane sceny albo `None` (zwykły RAG)."""
    query = parse_count_question(question)
    if query is None:
        return None
    client = get_client(settings.qdrant_url)
    hits = all_scenes(client, collection or settings.collection, build_filter(filters))
    selected = select(query, hits)
    if selected is None:
        return None

    if query.wn_pl:
        names = ("wnętrza (WN)", "plenery (PL)", "mieszane (WN/PL)", "bez oznaczenia")
        groups = {name: [h for h in selected if _wn_pl_group(h) == name] for name in names}
        groups = {name: group for name, group in groups.items() if group}
    else:
        groups = {"": selected}

    cited: list[Hit] = []
    if query.wn_pl:  # bez sumy: „ile scen w plenerze” to nie liczba wszystkich scen
        lines = ["Policzone po nagłówkach scen."]
    else:
        lines = [f"Liczba scen (policzone po nagłówkach): {len(selected)}."]
    for name, group in groups.items():
        shown = group if len(group) <= MAX_LISTED else group[:EXAMPLES]
        scenes = ", ".join(
            f"{h.metadata['scena']} [{n}]" for n, h in enumerate(shown, start=len(cited) + 1)
        )
        cited += shown
        prefix = f"{name[0].upper()}{name[1:]}: {len(group)}. " if name else ""
        label = "Sceny" if len(shown) == len(group) else "Przykładowe sceny"
        lines.append(f"{prefix}{label}: {scenes}.")
    return " ".join(lines), cited
