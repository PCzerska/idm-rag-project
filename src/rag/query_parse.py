"""Wykrywanie numerów scen w pytaniu – podstawa filtra po metadanych (`scenes.py`).

Embeddingi słabo rozróżniają numery („scena 63” vs „scena 36”), więc numer wyciągamy z pytania
regexem i używamy go do filtra po polu `scena`. Rozpoznajemy: `scena 63`, `sceny 43, 44 i 45`,
`scenach 43–46` (zakres), `scena 13A`, `scena 117*`, `scena nr 12`.
Słowo „scenariusz” NIE jest sceną (wzorzec wymaga formy „scen…” zakończonej granicą słowa).
"""

from __future__ import annotations

import re
from collections.abc import Iterable

_NUM = r"\d{1,3}[A-Za-z]?\*{0,2}"
_SEP = r"\s*(?:,|;|i|oraz|lub|albo|-|–|—|do)\s*"
_SCENE_WORD = r"\bscen(?:a|y|ie|ę|ą|ach|om|ami)?\b"
SCENE_MENTION = re.compile(
    rf"{_SCENE_WORD}\s*(?:nr\.?\s*)?(?P<list>{_NUM}(?:{_SEP}{_NUM})*)", re.IGNORECASE
)
_SPLIT = re.compile(rf"({_SEP})", re.IGNORECASE)
_RANGE_SEPS = {"-", "–", "—", "do"}
MAX_RANGE = 20  # dłuższych zakresów („sceny 1-100”) nie rozwijamy


def extract_scenes(query: str) -> list[str]:
    """Numery scen wspomniane w pytaniu (wielkie litery, bez duplikatów, w kolejności)."""
    found: list[str] = []
    for match in SCENE_MENTION.finditer(query):
        parts = _SPLIT.split(match.group("list"))
        nums = parts[0::2]
        seps = [s.strip().lower() for s in parts[1::2]]
        for i, raw in enumerate(nums):
            num = raw.upper()
            found.append(num)
            if i + 1 < len(nums) and seps[i] in _RANGE_SEPS:
                end = nums[i + 1].upper()
                if num.isdigit() and end.isdigit() and 0 < int(end) - int(num) <= MAX_RANGE:
                    found.extend(str(n) for n in range(int(num) + 1, int(end)))
    return list(dict.fromkeys(found))


def expand_scenes(requested: Iterable[str], known: Iterable[str]) -> list[str]:
    """Zamienia numery z pytania na id scen istniejące w indeksie.

    `117` obejmuje też `117*` i `117**` (kolejne miejsca jednej sekwencji – procesji), ale nie
    warianty z literą (`13` ≠ `13A`: to osobne sceny). Numerów, których nie ma w indeksie
    (np. `150`), nie zwracamy – wtedy retrieval działa jak bez filtra.
    """
    known_set = set(known)
    out: list[str] = []
    for r in requested:
        if r in known_set:
            out.append(r)
        if r.isdigit():
            out.extend(v for v in (r + "*", r + "**") if v in known_set)
    return list(dict.fromkeys(out))
