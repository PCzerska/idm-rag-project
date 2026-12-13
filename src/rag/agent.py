"""Agent z tool callingiem (E3: model sam wybiera narzędzia). Pętla agenta jest napisana jawnie.

Schemat pętli:
    1. Wyślij historię rozmowy + definicje narzędzi do LLM.
    2. Jeśli model zwrócił `tool_calls` → wykonaj każde narzędzie, dopisz wynik jako
       wiadomość `role="tool"` i wróć do kroku 1.
    3. Jeśli model zwrócił zwykły tekst → to odpowiedź końcowa.
Limit kroków chroni przed zapętleniem (model może bez końca wołać narzędzia).

Narzędzia (każde odpowiada na inny typ pytania ze złotego zbioru):
- `search_docs`  – wyszukiwanie semantyczne/hybrydowe (ta sama konfiguracja co `rag ask`:
                   RETRIEVAL, SCENE_FILTER, RERANK z `.env`), opcjonalnie tylko sceny z postacią;
- `get_scene`    – pełny tekst sceny o danym numerze (pytania z numerem sceny – bez rankingu);
- `find_scenes`  – lista WSZYSTKICH scen spełniających warunki: fraza w tekście, postać,
                   WN/PL, pora dnia (pytania „w ilu scenach…”, „gdzie ostatni raz…” – top-k
                   z rankingu nie wystarcza, bo odpowiedź wymaga przejrzenia całego scenariusza).

Odpowiedź końcowa cytuje sceny w tekście, np. „(scena 42)”. Cytaty liczy kod: numery scen
z odpowiedzi (`query_parse.extract_scenes`), które agent faktycznie dostał z narzędzi.
"""

from __future__ import annotations

import inspect
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from qdrant_client import QdrantClient

from rag.config import Settings
from rag.filters import UPPERCASE_FIELDS, build_filter, parse_filters
from rag.generate import is_refusal
from rag.llm import chat_kwargs, llm_client
from rag.query_parse import expand_scenes, extract_scenes
from rag.retrieve import retrieve
from rag.store import get_client

SYSTEM_PROMPT = """Jesteś asystentem, który odpowiada na pytania o scenariusz filmu „Ministranci”.
Masz narzędzia – wybierz właściwe do pytania:
- get_scene – gdy pytanie podaje numer sceny (np. „w scenie 75A”): pobierz tę scenę.
- find_scenes – gdy pytanie dotyczy WSZYSTKICH scen z czymś („w ilu scenach…”, „w których
  scenach…”, „kiedy ostatni raz…”, liczenie scen WN/PL): szukaj frazy w całym scenariuszu.
  Podawaj 1–2 słowa kluczowe, np. „kominiar”, „radiowóz”, „wilk” (bez odmiany, bez „jak”, „w”).
  Wynik podaje liczbę scen – sprawdź we fragmentach, czy każda scena pasuje do pytania.
- search_docs – pozostałe pytania (fakty, powody, opisy wydarzeń bez numeru sceny).
Możesz wołać narzędzia kilka razy. Zasady odpowiedzi:
- Odpowiadaj po polsku, zwięźle, TYLKO na podstawie wyników narzędzi.
- Przy każdym twierdzeniu podaj numer sceny w nawiasie, np. „Filip nagrywa księdza (scena 75A).”
- Gdy pytanie zakłada coś, czemu scenariusz przeczy, zacznij od sprostowania ze sceną.
- Jeśli wyniki narzędzi nie zawierają odpowiedzi, napisz: „W dokumentach nie ma tej informacji.”"""

SEARCH_DOCS_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": "Przeszukuje scenariusz i zwraca najbardziej pasujące sceny (pełny tekst).",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Zapytanie wyszukiwania."},
                "k": {"type": "integer", "description": "Liczba scen (1-8).", "default": 4},
                "postac": {
                    "type": "string",
                    "description": "Opcjonalnie: tylko sceny z tą postacią (np. FILIP).",
                },
            },
            "required": ["query"],
        },
    },
}

GET_SCENE_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "get_scene",
        "description": "Zwraca pełny tekst sceny o podanym numerze (np. 12, 75A, 117).",
        "parameters": {
            "type": "object",
            "properties": {"numer": {"type": "string", "description": "Numer sceny, np. 75A."}},
            "required": ["numer"],
        },
    },
}

FIND_SCENES_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "find_scenes",
        "description": "Lista WSZYSTKICH scen spełniających warunki (w kolejności scenariusza), "
        "z liczbą scen i fragmentem tekstu przy frazie. Podaj co najmniej jeden warunek.",
        "parameters": {
            "type": "object",
            "properties": {
                "fraza": {
                    "type": "string",
                    "description": "Fragment tekstu sceny (bez wielkości liter), najlepiej rdzeń "
                    "słowa, np. „kominiar”.",
                },
                "postac": {"type": "string", "description": "Postać mówiąca w scenie, np. FILIP."},
                "wn_pl": {
                    "type": "string",
                    "description": "Wnętrze/plener z nagłówka: WN, PL, WN/PL albo PL/WN.",
                },
                "pora": {"type": "string", "description": "Pora dnia z nagłówka: DZIEŃ, NOC…"},
            },
        },
    },
}

TOOL_DEFINITIONS = [SEARCH_DOCS_TOOL, GET_SCENE_TOOL, FIND_SCENES_TOOL]

MAX_SEARCH_K = 8  # więcej pełnych scen nie zmieści się w oknie 16k razem z historią rozmowy
LISTING_LIMIT = 30  # przy dłuższej liście find_scenes podaje same numery scen (bez fragmentów)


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


def search_docs(settings: Settings, query: str, k: int = 4, postac: str | None = None) -> str:
    """Narzędzie `search_docs` jako tekst (zgodność ze starszym API i testami)."""
    return search_docs_tool(settings, query, k, postac).text


def search_docs_tool(
    settings: Settings, query: str, k: int = 4, postac: str | None = None
) -> ToolOutput:
    """Retrieval (konfiguracja z `.env`) i sformatowanie wyników jako tekst dla modelu.

    `postac` zawęża wyszukiwanie do scen z tą postacią (filtr po polu `postacie`, `filters.py`).
    """
    filters = parse_filters([f"postacie={postac}"]) if postac and postac.strip() else None
    hits = retrieve(query, settings, k=max(1, min(int(k), MAX_SEARCH_K)), filters=filters)
    if not hits:
        text = f"Brak scen z postacią {postac.upper()}." if filters and postac else "Brak wyników."
        return ToolOutput(text)
    scenes = [str(h.metadata["scena"]) for h in hits if "scena" in h.metadata]
    return ToolOutput(
        "\n\n".join(f"Źródło: {h.label()}\n{h.text}" for h in hits), list(dict.fromkeys(scenes))
    )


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


STEM_LEN = (
    4  # rdzeń = pierwsze 4 litery słowa („wilki” → „wilk”); krótsze („wyć”, „jak”) pomijane
)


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


EXTRA_LIMIT = 8  # tyle dodatkowych scen (po rdzeniach) pokazujemy z fragmentami; więcej – same numery
MIN_EXTRA_STEMS = 2  # dodatkowe sceny tylko dla fraz z co najmniej tyloma rdzeniami


def _stems_in(text: str, stems: list[str]) -> list[str]:
    """Rdzenie z listy, które zaczynają jakieś słowo tekstu (w kolejności rdzeni)."""
    flat = _normalize(text)
    return [s for s in stems if re.search(rf"\b{re.escape(s)}", flat)]


def extra_stem_matches(
    chunks: "list[SceneChunk]", exact_scenes: set[str], phrase: str
) -> "dict[str, tuple[SceneChunk, list[str]]]":
    """Sceny bez dokładnej frazy, w których którykolwiek jej rdzeń zaczyna jakieś słowo.

    Dotyczy tylko fraz z >= MIN_EXTRA_STEMS rdzeniami (jednowyrazowa fraza zostaje jak była).
    Wynik: scena -> (pierwsza pasująca część sceny, pasujące rdzenie).
    """
    stems = phrase_stems(phrase)
    if len(stems) < MIN_EXTRA_STEMS:
        return {}
    extras: "dict[str, tuple[SceneChunk, list[str]]]" = {}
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


def _extras_lines(extras: "dict[str, tuple[SceneChunk, list[str]]]") -> list[str]:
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
) -> ToolOutput:
    """WSZYSTKIE sceny spełniające warunki: metadane filtrem Qdranta, fraza w tekście w Pythonie.

    Scenariusz ma ~140 chunków, więc przejrzenie wszystkich jest tanie. Fraza: najpierw dokładnie,
    a gdy nic nie pasuje – po rdzeniach słów (`phrase_stems`), o czym wynik mówi wprost.
    Przy trafieniach dokładnych i frazie z >= 2 rdzeniami osobna sekcja „dodatkowo” (którykolwiek
    rdzeń, bez dokładnej frazy). Wynik:
    liczba scen, a przy każdej nagłówek i (z frazą) fragment tekstu – albo same numery.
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
        chunks = exact or [c for c in candidates if matches_phrase(c.text, phrase, approximate=True)]
        if exact:
            extras = extra_stem_matches(candidates, {c.scene for c in exact}, phrase)
    by_scene: dict[str, SceneChunk] = {}
    for c in chunks:
        by_scene.setdefault(c.scene, c)  # pierwsza część sceny z dopasowaniem
    scenes = list(by_scene)
    described = ", ".join(f"{k}={v}" for k, v in [("fraza", fraza), *filters.items()] if v)
    if not scenes:
        return ToolOutput(f"Żadna scena nie spełnia warunków ({described}).")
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


# --------------------------------------------------------------------------- pętla agenta


@dataclass
class AgentStep:
    """Jeden krok śladu agenta (do wyświetlenia w terminalu)."""

    kind: str  # "tool_call" | "answer"
    content: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    """Wynik agenta: odpowiedź, ślad wywołań i sceny, które zwróciły narzędzia (do ewaluacji)."""

    question: str
    answer: str
    steps: list[AgentStep] = field(default_factory=list)
    seen_scenes: list[str] = field(default_factory=list)  # kolejność pierwszego pojawienia się
    latency_s: float = 0.0
    finished: bool = True  # False = przekroczony limit kroków

    @property
    def tool_calls(self) -> list[dict[str, Any]]:
        return [s.arguments for s in self.steps if s.kind == "tool_call"]

    @property
    def cited_scenes(self) -> list[str]:
        """Sceny wymienione w odpowiedzi, które agent faktycznie dostał z narzędzi."""
        mentioned = expand_scenes(extract_scenes(self.answer), self.seen_scenes)
        return [s for s in mentioned if s in set(self.seen_scenes)]

    @property
    def refused(self) -> bool:
        """Odmowa = formuła odmowy w pierwszym zdaniu albo brak cytowanych scen (jak w RAG)."""
        return is_refusal(self.answer) or not self.cited_scenes


def _call_tool(tools: dict[str, Callable[..., ToolOutput]], name: str, raw_args: str) -> tuple:
    """Wywołuje narzędzie; błędy argumentów zwraca modelowi jako tekst zamiast przerywać pętlę."""
    try:
        args = json.loads(raw_args or "{}")
    except json.JSONDecodeError:
        return {}, ToolOutput(f"Błędne argumenty (to nie jest JSON): {raw_args[:200]}")
    if not isinstance(args, dict):
        return {}, ToolOutput("Błędne argumenty: oczekiwano obiektu JSON.")
    tool = tools.get(name)
    if tool is None:
        return args, ToolOutput(f"Nieznane narzędzie: {name}. Dostępne: {', '.join(tools)}.")
    allowed = set(inspect.signature(tool).parameters)
    args = {k: v for k, v in args.items() if k in allowed}  # małe modele dopisują zbędne pola
    try:
        return args, tool(**args)
    except (TypeError, ValueError) as err:
        return args, ToolOutput(f"Błąd narzędzia {name}: {err}")


def agent_tools(settings: Settings) -> dict[str, Callable[..., ToolOutput]]:
    """Implementacje narzędzi z ustawieniami (nazwy = `function.name` w definicjach)."""

    def search(query: str, k: int = 4, postac: str | None = None) -> ToolOutput:
        return search_docs_tool(settings, query, k, postac)

    def scene(numer: str) -> ToolOutput:
        return get_scene(settings, numer)

    def find(
        fraza: str | None = None,
        postac: str | None = None,
        wn_pl: str | None = None,
        pora: str | None = None,
    ) -> ToolOutput:
        return find_scenes(settings, fraza, postac, wn_pl, pora)

    return {"search_docs": search, "get_scene": scene, "find_scenes": find}


def run_agent_full(
    question: str,
    settings: Settings,
    max_steps: int = 6,
    on_step: Callable[[AgentStep], None] | None = None,
) -> AgentResult:
    """Uruchamia pętlę agenta; zwraca odpowiedź ze śladem (każdy krok trafia też do `on_step`)."""
    started = time.perf_counter()
    client = llm_client(settings)
    tools = agent_tools(settings)
    result = AgentResult(question, "")
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    def record(step: AgentStep) -> None:
        result.steps.append(step)
        if on_step:
            on_step(step)

    for _ in range(max_steps):
        response = client.chat.completions.create(
            **chat_kwargs(settings), messages=messages, tools=TOOL_DEFINITIONS
        )
        message = response.choices[0].message

        if not message.tool_calls:  # brak wywołań narzędzi → odpowiedź końcowa
            result.answer = message.content or ""
            record(AgentStep("answer", result.answer))
            break

        # Odpowiedź asystenta z tool_calls musi trafić do historii PRZED wynikami narzędzi.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            args, output = _call_tool(tools, call.function.name, call.function.arguments)
            result.seen_scenes = list(dict.fromkeys([*result.seen_scenes, *output.scenes]))
            record(AgentStep("tool_call", output.text, {"name": call.function.name, **args}))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output.text})
    else:
        result.answer = "Przekroczono limit kroków agenta – nie udało się ustalić odpowiedzi."
        result.finished = False
        record(AgentStep("answer", result.answer))
    result.latency_s = round(time.perf_counter() - started, 2)
    return result


def run_agent(
    question: str,
    settings: Settings,
    max_steps: int = 6,
    on_step: Callable[[AgentStep], None] | None = None,
) -> str:
    """Uruchamia pętlę agenta i zwraca samą odpowiedź końcową (`rag agent`)."""
    return run_agent_full(question, settings, max_steps, on_step).answer
