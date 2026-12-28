"""Agent z narzędziami (LangChain `create_agent`) – E3 z kursu: model sam wybiera narzędzia.

Pętla agenta: model dostaje historię rozmowy i definicje narzędzi; dopóki zwraca `tool_calls`,
LangChain wykonuje narzędzia i dopisuje wyniki do historii; zwykły tekst kończy pętlę.
`ModelCallLimitMiddleware` chroni przed zapętleniem (model może bez końca wołać narzędzia).

Narzędzia (każde odpowiada na inny typ pytania ze złotego zbioru):
- `search_docs`  – retrieval z `.env` (RETRIEVAL, SCENE_FILTER, RERANK – jak w `rag ask`),
                   opcjonalnie tylko sceny z postacią;
- `get_scene`    – pełny tekst sceny o danym numerze (`scene_tools.py`);
- `find_scenes`  – WSZYSTKIE sceny z frazą / postacią / WN-PL / porą, z liczbą (`scene_tools.py`).

Odpowiedź cytuje sceny w tekście, np. „(scena 42)”. Cytaty liczy kod (`AgentResult.cited_scenes`):
numery scen z odpowiedzi, które agent faktycznie dostał z narzędzi.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Annotated, Any

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import BaseTool, tool

from rag.config import Settings
from rag.filters import parse_filters
from rag.generate import is_refusal
from rag.llm import chat_model
from rag.query_parse import expand_scenes, extract_scenes
from rag.retrieve import retrieve
from rag.scene_tools import MAX_SEARCH_K, find_scenes, get_scene, scenes_in_text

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

# `AGENT_HINTS=on`: zasady na błędy z pomiaru agenta (docs/zloty_zbior.md) – agent kończył po
# jednym wywołaniu mimo pustego wyniku i powtarzał `get_scene` aż do limitu kroków.
HINT_RULES = """
- Gdy narzędzie zwróciło 0 scen albo nic pasującego, spróbuj jeszcze raz: innym słowem
  albo innym narzędziem (np. search_docs). Odmów dopiero po drugiej nieudanej próbie.
- Nie pobieraj drugi raz tej samej sceny – jej tekst jest już wyżej w rozmowie."""
REPEAT_MESSAGE = (
    "Scena {numer} jest już wyżej w rozmowie – nie pobieraj jej ponownie, "
    "odpowiedz na podstawie wcześniejszego wyniku albo użyj innego narzędzia."
)

LIMIT_MESSAGE = "Przekroczono limit kroków agenta – nie udało się ustalić odpowiedzi."
TOOL_NAMES = ("search_docs", "get_scene", "find_scenes")


def search_docs(settings: Settings, query: str, k: int = 4, postac: str = "") -> str:
    """Implementacja narzędzia: retrieval i sformatowanie wyników jako tekst dla modelu.

    `postac` zawęża wyszukiwanie do scen z tą postacią (filtr po polu `postacie`, `filters.py`).
    """
    filters = parse_filters([f"postacie={postac}"]) if postac.strip() else None
    hits = retrieve(query, settings, k=max(1, min(k, 10)), filters=filters)
    if not hits:
        return f"Brak scen z postacią {postac.upper()}." if filters else "Brak wyników."
    return "\n\n".join(f"Źródło: {h.label()}\n{h.text}" for h in hits)


def search_docs_tool(settings: Settings, seen: list[str] | None = None) -> BaseTool:
    """Narzędzie dla modelu: LangChain buduje jego JSON Schema z sygnatury i opisów `Annotated`.

    `seen` – lista, do której dopisujemy sceny zwrócone modelowi (do liczenia cytatów).
    """

    @tool(
        "search_docs",
        description="Przeszukuje scenariusz i zwraca najbardziej pasujące sceny (pełny tekst).",
    )
    def run(
        query: Annotated[str, "Zapytanie wyszukiwania."],
        k: Annotated[int, f"Liczba scen (1-{MAX_SEARCH_K})."] = 4,
        postac: Annotated[
            str,
            "Opcjonalnie: tylko sceny z tą postacią (np. FILIP). "
            "Przydatne w pytaniach o wszystkie sceny danej postaci.",
        ] = "",
    ) -> str:
        text = search_docs(settings, query, min(k, MAX_SEARCH_K), postac)
        if seen is not None:
            seen.extend(scenes_in_text(text))
        return text

    return run


def system_prompt(settings: Settings) -> str:
    """Prompt agenta; przy `AGENT_HINTS=on` z dodatkowymi zasadami (`HINT_RULES`)."""
    return SYSTEM_PROMPT + (HINT_RULES if settings.agent_hints == "on" else "")


def get_scene_tool(settings: Settings, seen: list[str] | None = None) -> BaseTool:
    """Narzędzie `get_scene`: pełny tekst sceny o podanym numerze.

    Przy `AGENT_HINTS=on` powtórzone wywołanie dla tej samej sceny zwraca tylko przypomnienie
    (`REPEAT_MESSAGE`), żeby agent nie zużywał kroków na ten sam tekst.
    """
    fetched: set[str] = set()

    @tool(
        "get_scene",
        description="Zwraca pełny tekst sceny o podanym numerze (np. 12, 75A, 117).",
    )
    def run(numer: Annotated[str, "Numer sceny, np. 75A."]) -> str:
        key = str(numer).strip().upper()
        if settings.agent_hints == "on" and key in fetched:
            return REPEAT_MESSAGE.format(numer=numer)
        fetched.add(key)
        out = get_scene(settings, numer)
        if seen is not None:
            seen.extend(out.scenes)
        return out.text

    return run


def find_scenes_tool(settings: Settings, seen: list[str] | None = None) -> BaseTool:
    """Narzędzie `find_scenes`: wszystkie sceny spełniające warunki, z liczbą scen."""

    @tool(
        "find_scenes",
        description="Lista WSZYSTKICH scen spełniających warunki (w kolejności scenariusza), "
        "z liczbą scen i fragmentem tekstu przy frazie. Podaj co najmniej jeden warunek.",
    )
    def run(
        fraza: Annotated[
            str, "Słowo kluczowe z tekstu sceny (bez wielkości liter), np. „kominiar”, „wilk”."
        ] = "",
        postac: Annotated[str, "Postać mówiąca w scenie, np. FILIP."] = "",
        wn_pl: Annotated[str, "Wnętrze/plener z nagłówka: WN, PL, WN/PL albo PL/WN."] = "",
        pora: Annotated[str, "Pora dnia z nagłówka: DZIEŃ, NOC…"] = "",
    ) -> str:
        out = find_scenes(settings, fraza, postac, wn_pl, pora, hints=settings.agent_hints == "on")
        if seen is not None:
            seen.extend(out.scenes)
        return out.text

    return run


def agent_tools(settings: Settings, seen: list[str] | None = None) -> list[BaseTool]:
    """Wszystkie narzędzia agenta; sceny z ich wyników trafiają do `seen`."""
    return [
        search_docs_tool(settings, seen),
        get_scene_tool(settings, seen),
        find_scenes_tool(settings, seen),
    ]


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
        seen = set(self.seen_scenes)
        mentioned = expand_scenes(extract_scenes(self.answer), self.seen_scenes)
        return [s for s in mentioned if s in seen]

    @property
    def refused(self) -> bool:
        """Odmowa = formuła odmowy w pierwszym zdaniu albo brak cytowanych scen (jak w RAG)."""
        return is_refusal(self.answer) or not self.cited_scenes


def run_agent_full(
    question: str,
    settings: Settings,
    max_steps: int = 6,
    on_step: Callable[[AgentStep], None] | None = None,
) -> AgentResult:
    """Uruchamia agenta; zwraca odpowiedź ze śladem (każdy krok trafia też do `on_step`).

    `max_steps` to limit wywołań modelu na jedno pytanie.
    """
    started = time.perf_counter()
    seen: list[str] = []
    result = AgentResult(question, "")
    agent = create_agent(
        chat_model(settings),
        tools=agent_tools(settings, seen),
        system_prompt=system_prompt(settings),
        middleware=[ModelCallLimitMiddleware(run_limit=max_steps, exit_behavior="error")],
    )

    def record(step: AgentStep) -> None:
        result.steps.append(step)
        if on_step:
            on_step(step)

    calls: dict[str, dict[str, Any]] = {}  # id wywołania → nazwa i argumenty narzędzia
    try:
        # stream_mode="updates": po każdym kroku dostajemy tylko nowe wiadomości
        for update in agent.stream(
            {"messages": [{"role": "user", "content": question}]}, stream_mode="updates"
        ):
            for node in update.values():
                for message in (node or {}).get("messages", []):
                    if isinstance(message, ToolMessage):
                        record(
                            AgentStep(
                                "tool_call", message.text, calls.get(message.tool_call_id, {})
                            )
                        )
                    elif isinstance(message, AIMessage) and message.tool_calls:
                        calls |= {
                            c["id"]: {"name": c["name"], **c["args"]} for c in message.tool_calls
                        }
                    elif isinstance(message, AIMessage):
                        result.answer = message.text
    except ModelCallLimitExceededError:
        result.answer = LIMIT_MESSAGE
        result.finished = False
    record(AgentStep("answer", result.answer))
    result.seen_scenes = list(dict.fromkeys(seen))
    result.latency_s = round(time.perf_counter() - started, 2)
    return result


def run_agent(
    question: str,
    settings: Settings,
    max_steps: int = 6,
    on_step: Callable[[AgentStep], None] | None = None,
) -> str:
    """Uruchamia agenta i zwraca samą odpowiedź końcową (`rag agent`)."""
    return run_agent_full(question, settings, max_steps, on_step).answer
