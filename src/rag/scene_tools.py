"""Narzędzia agenta do scenariusza (E3 z kursu: model sam wybiera narzędzia).

Czyste funkcje na kolekcji Qdranta, niezależne od LangChaina – `agent.py` opakowuje je w `@tool`:
- `get_scene`   – pełny tekst sceny o danym numerze (pytania z numerem sceny – bez rankingu);
- `find_scenes` – lista WSZYSTKICH scen spełniających warunki: fraza w tekście, postać, WN/PL,
                  pora dnia (pytania „w ilu scenach…”, „gdzie ostatni raz…” – top-k z rankingu
                  nie wystarcza, bo odpowiedź wymaga przejrzenia całego scenariusza).
Każde narzędzie zwraca `ToolOutput`: tekst dla modelu i listę scen, które agent zobaczył
(z niej ewaluacja liczy, czy cytowana scena faktycznie przyszła z narzędzia).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from qdrant_client import QdrantClient

from rag.config import Settings
from rag.filters import UPPERCASE_FIELDS, build_filter
from rag.query_parse import expand_scenes, extract_scenes
from rag.store import get_client

MAX_SEARCH_K = 8  # więcej pełnych scen nie zmieści się w oknie 16k razem z historią rozmowy
LISTING_LIMIT = 30  # przy dłuższej liście find_scenes podaje same numery scen (bez fragmentów)

# Podpowiedzi przy `AGENT_HINTS=on` (pomiar agenta: 35 z 52 błędów to puste albo za szerokie
# wyniki `find_scenes`, po których agent od razu odpowiadał).
HINT_EMPTY = (
    "Podpowiedź: tej frazy nie ma w tekście scen. Spróbuj samego początku tego słowa (bez "
    "końcówki), innego słowa o tym samym znaczeniu albo narzędzia search_docs, zanim odpowiesz."
)
HINT_TOO_MANY = (
    "Podpowiedź: fraza jest bardzo ogólna (ponad {limit} scen). Zawęź ją – dłuższe albo bardziej "
    "konkretne słowo, warunek postac=… – albo użyj search_docs."
)


# --------------------------------------------------------------------------- dane scen


@dataclass
class SceneChunk:
    """Chunk sceny z payloadu Qdranta (długa scena może mieć kilka części)."""

    scene: str
    text: str
    metadata: dict[str, Any]

    @property
    def heading(self) -> str:
        """Pierwsza linia chunka, np. `Scena 12 | WN. KOŚCIÓŁ. DZIEŃ | scenariusz, s. 14`."""
        return self.text.split("\n", 1)[0]


def scene_sort_key(scene: str) -> tuple[int, str]:
    """Kolejność scen w scenariuszu: 13 < 13A < 14, 117 < 117* < 117**."""
    m = re.match(r"(\d+)(.*)", scene)
    return (int(m.group(1)), m.group(2)) if m else (10**6, scene)


def all_scene_chunks(client: QdrantClient, collection: str, query_filter=None) -> list[SceneChunk]:
    """Wszystkie chunki scen (opcjonalnie tylko pasujące do filtra metadanych), w kolejności scen."""
    chunks: list[SceneChunk] = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection,
            scroll_filter=query_filter,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for p in points:
            payload = dict(p.payload or {})
            if "scena" in payload:
                text = payload.pop("text", "")
                chunks.append(SceneChunk(str(payload["scena"]), text, payload))
        if offset is None:
            break
    return sorted(
        chunks, key=lambda c: (scene_sort_key(c.scene), str(c.metadata.get("chunk_index")))
    )


# --------------------------------------------------------------------------- narzędzia


@dataclass
class ToolOutput:
    """Wynik narzędzia: tekst dla modelu + sceny, które agent zobaczył (do liczenia cytatów)."""

    text: str
    scenes: list[str] = field(default_factory=list)


def get_scene(settings: Settings, numer: str) -> ToolOutput:
    """Pełny tekst sceny o podanym numerze (`117` obejmuje też `117*` i `117**`)."""
    requested = extract_scenes(f"scena {numer}") or [str(numer).strip().upper()]
    client = get_client(settings.qdrant_url)
    chunks = all_scene_chunks(client, settings.collection)
    ids = expand_scenes(requested, {c.scene for c in chunks})
    found = [c for c in chunks if c.scene in ids]
    if not found:
        return ToolOutput(f"W scenariuszu nie ma sceny {numer}.")
    return ToolOutput("\n\n".join(c.text for c in found), list(dict.fromkeys(ids)))


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


STEM_LEN = 4  # rdzeń = pierwsze 4 litery słowa („wilki” → „wilk”); krótsze („wyć”, „jak”) pomijane


def phrase_stems(phrase: str) -> list[str]:
    """Rdzenie słów frazy do dopasowania przybliżonego: pierwsze 4 litery słów z ≥ 4 literami.

    Krótsze słowa („jak”, „w”, „wyj”) pomijamy – chyba że fraza ma tylko krótkie słowa. Polska
    odmiana zmienia końcówki („wyją jak wilki” / „wyć jak wilk”), więc dokładna fraza często
    nie pasuje, a rdzeń „wilk” – tak.
    """
    words = re.findall(r"\w+", phrase.lower())
    stems = [w[:STEM_LEN] for w in words if len(w) >= STEM_LEN]
    return list(dict.fromkeys(stems or words))


def matches_phrase(text: str, phrase: str, approximate: bool) -> bool:
    """Dokładnie: fraza jako fragment tekstu. Przybliżenie: każdy rdzeń zaczyna któreś słowo."""
    flat = _normalize(text)
    if not approximate:
        return phrase in flat
    return all(re.search(rf"\b{re.escape(stem)}", flat) for stem in phrase_stems(phrase))


def _snippet(text: str, phrase: str, width: int = 90) -> str:
    """Fragment tekstu wokół pierwszego wystąpienia frazy (albo jej pierwszego rdzenia)."""
    flat = re.sub(r"\s+", " ", text)
    i = flat.lower().find(phrase)
    if i < 0:  # dopasowanie przybliżone – szukamy pierwszego rdzenia
        stems = phrase_stems(phrase)
        m = re.search(rf"\b{re.escape(stems[0])}", flat.lower()) if stems else None
        i, phrase = (m.start(), m.group(0)) if m else (0, "")
    start, end = max(0, i - width), min(len(flat), i + len(phrase) + width)
    return ("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else "")


EXTRA_LIMIT = (
    8  # tyle dodatkowych scen (po rdzeniach) pokazujemy z fragmentami; więcej – same numery
)
MIN_EXTRA_STEMS = 2  # dodatkowe sceny tylko dla fraz z co najmniej tyloma rdzeniami


def _stems_in(text: str, stems: list[str]) -> list[str]:
    """Rdzenie z listy, które zaczynają jakieś słowo tekstu (w kolejności rdzeni)."""
    flat = _normalize(text)
    return [s for s in stems if re.search(rf"\b{re.escape(s)}", flat)]


def extra_stem_matches(
    chunks: list[SceneChunk], exact_scenes: set[str], phrase: str
) -> dict[str, tuple[SceneChunk, list[str]]]:
    """Sceny bez dokładnej frazy, w których którykolwiek jej rdzeń zaczyna jakieś słowo.

    Dotyczy tylko fraz z >= MIN_EXTRA_STEMS rdzeniami (jednowyrazowa fraza zostaje jak była).
    Wynik: scena -> (pierwsza pasująca część sceny, pasujące rdzenie).
    """
    stems = phrase_stems(phrase)
    if len(stems) < MIN_EXTRA_STEMS:
        return {}
    extras: dict[str, tuple[SceneChunk, list[str]]] = {}
    for c in chunks:
        if c.scene in exact_scenes or c.scene in extras:
            continue
        found = _stems_in(c.text, stems)
        if found:
            extras[c.scene] = (c, found)
    return extras


def _snippet_stem(text: str, stem: str, width: int = 90) -> str:
    """Fragment tekstu wokół pierwszego słowa zaczynającego się od rdzenia."""
    flat = re.sub(r"\s+", " ", text)
    m = re.search(rf"\b{re.escape(stem)}", flat.lower())
    i, found = (m.start(), m.group(0)) if m else (0, "")
    start, end = max(0, i - width), min(len(flat), i + len(found) + width)
    return ("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else "")


def _extras_lines(extras: dict[str, tuple[SceneChunk, list[str]]]) -> list[str]:
    """Sekcja „dodatkowo” w wyniku find_scenes: osobno od trafień dokładnych, z oznaczeniem."""
    stems = list(dict.fromkeys(s for _, found in extras.values() for s in found))
    lines = [
        f"Dodatkowo, dopasowanie po rdzeniach ({', '.join(stems)}), bez dokładnej frazy. "
        f"Liczba dodatkowych scen: {len(extras)}. "
        "Sprawdź we fragmentach, czy te sceny dotyczą pytania, i policz tylko pasujące."
    ]
    if len(extras) > EXTRA_LIMIT:
        lines.append("Sceny: " + ", ".join(extras))
    else:
        for scene, (c, found) in extras.items():
            lines.append(f"- scena {scene}: {c.heading}\n  „{_snippet_stem(c.text, found[0])}”")
    return lines


def find_scenes(
    settings: Settings,
    fraza: str | None = None,
    postac: str | None = None,
    wn_pl: str | None = None,
    pora: str | None = None,
    hints: bool = False,
) -> ToolOutput:
    """WSZYSTKIE sceny spełniające warunki: metadane filtrem Qdranta, fraza w tekście w Pythonie.

    Scenariusz ma ~140 chunków, więc przejrzenie wszystkich jest tanie. Fraza: najpierw dokładnie,
    a gdy nic nie pasuje – po rdzeniach słów (`phrase_stems`), o czym wynik mówi wprost.
    Przy trafieniach dokładnych i frazie z >= 2 rdzeniami osobna sekcja „dodatkowo” (którykolwiek
    rdzeń, bez dokładnej frazy). Wynik:
    liczba scen, a przy każdej nagłówek i (z frazą) fragment tekstu – albo same numery.
    `hints=True` (`AGENT_HINTS=on`) – podpowiedź dla agenta przy pustym albo bardzo długim wyniku.
    """
    raw = {"postacie": postac, "wn_pl": wn_pl, "pora": pora}
    conditions = {k: v.strip() for k, v in raw.items() if v and v.strip()}
    phrase = _normalize(fraza) if fraza and fraza.strip() else ""
    if not conditions and not phrase:
        return ToolOutput("Podaj co najmniej jeden warunek: fraza, postac, wn_pl albo pora.")
    filters = {k: v.upper() if k in UPPERCASE_FIELDS else v for k, v in conditions.items()}
    client = get_client(settings.qdrant_url)
    chunks = all_scene_chunks(client, settings.collection, build_filter(filters))
    approximate = False
    extras: dict[str, tuple[SceneChunk, list[str]]] = {}  # sceny tylko z rdzeniami frazy
    if phrase:
        candidates = chunks
        exact = [c for c in candidates if matches_phrase(c.text, phrase, approximate=False)]
        approximate = not exact
        chunks = exact or [
            c for c in candidates if matches_phrase(c.text, phrase, approximate=True)
        ]
        if exact:
            extras = extra_stem_matches(candidates, {c.scene for c in exact}, phrase)
    by_scene: dict[str, SceneChunk] = {}
    for c in chunks:
        by_scene.setdefault(c.scene, c)  # pierwsza część sceny z dopasowaniem
    scenes = list(by_scene)
    described = ", ".join(f"{k}={v}" for k, v in [("fraza", fraza), *filters.items()] if v)
    if not scenes:
        text = f"Żadna scena nie spełnia warunków ({described})."
        return ToolOutput(f"{text}\n{HINT_EMPTY}" if hints and phrase else text)
    if extras:  # dwie grupy – liczba dotyczy tylko trafień dokładnych
        lines = [f"Warunki: {described}. Liczba scen z dokładną frazą: {len(scenes)}."]
    else:
        lines = [f"Warunki: {described}. Liczba scen: {len(scenes)}."]
    if approximate:
        lines.append(
            f"Dokładnej frazy nie ma – dopasowanie po rdzeniach: {', '.join(phrase_stems(phrase))}. "
            "Sprawdź we fragmentach, czy sceny naprawdę dotyczą pytania."
        )
    if len(scenes) > LISTING_LIMIT:
        lines.append("Sceny: " + ", ".join(scenes))
        if hints and phrase:
            lines.append(HINT_TOO_MANY.format(limit=LISTING_LIMIT))
    else:
        for scene, c in by_scene.items():
            line = f"- scena {scene}: {c.heading}"
            if phrase:
                line += f"\n  „{_snippet(c.text, phrase)}”"
            lines.append(line)
    if extras:  # po dokładnych; do listy scen trafiają na końcu
        lines.extend(_extras_lines(extras))
        scenes = scenes + list(extras)
    return ToolOutput("\n".join(lines), scenes)


_HEADING = re.compile(r"^Scena (\S+) \|", re.MULTILINE)


def scenes_in_text(text: str) -> list[str]:
    """Numery scen z nagłówków chunków w tekście wyniku (`Scena 12 | WN. …`), bez powtórzeń.

    Tak `agent.py` ustala, które sceny zwróciło `search_docs` – narzędzie oddaje modelowi tekst.
    """
    return list(dict.fromkeys(_HEADING.findall(text)))
