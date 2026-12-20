"""Agent z narzędziem `search_docs` (LangChain `create_agent`).

Pętla agenta: model dostaje historię rozmowy i definicję narzędzia; dopóki zwraca `tool_calls`,
LangChain wykonuje narzędzie i dopisuje wynik do historii; zwykły tekst kończy pętlę.
`ModelCallLimitMiddleware` chroni przed zapętleniem (model może bez końca wołać narzędzie).
"""

from __future__ import annotations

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
from rag.llm import chat_model
from rag.retrieve import retrieve

SYSTEM_PROMPT = """Jesteś asystentem, który odpowiada na pytania o dokumenty z bazy wiedzy.
Zanim odpowiesz, użyj narzędzia search_docs (możesz kilka razy, z różnymi zapytaniami).
Odpowiadaj po polsku, tylko na podstawie wyników wyszukiwania, i podawaj źródła w nawiasach,
np. (scenariusz, s. 14 › scena 12). Jeśli wyniki nie zawierają odpowiedzi, powiedz to wprost."""

LIMIT_MESSAGE = "Przekroczono limit kroków agenta – nie udało się ustalić odpowiedzi."


def search_docs(settings: Settings, query: str, k: int = 4, postac: str = "") -> str:
    """Implementacja narzędzia: retrieval i sformatowanie wyników jako tekst dla modelu.

    `postac` zawęża wyszukiwanie do scen z tą postacią (filtr po polu `postacie`, `filters.py`).
    """
    filters = parse_filters([f"postacie={postac}"]) if postac.strip() else None
    hits = retrieve(query, settings, k=max(1, min(k, 10)), filters=filters)
    if not hits:
        return f"Brak scen z postacią {postac.upper()}." if filters else "Brak wyników."
    return "\n\n".join(f"Źródło: {h.label()}\n{h.text}" for h in hits)


def search_docs_tool(settings: Settings) -> BaseTool:
    """Narzędzie dla modelu: LangChain buduje jego JSON Schema z sygnatury i opisów `Annotated`."""

    @tool(
        "search_docs",
        description="Przeszukuje bazę dokumentów i zwraca najbardziej pasujące fragmenty.",
    )
    def run(
        query: Annotated[str, "Zapytanie wyszukiwania."],
        k: Annotated[int, "Liczba fragmentów (1-10)."] = 4,
        postac: Annotated[
            str,
            "Opcjonalnie: tylko sceny z tą postacią (np. FILIP). "
            "Przydatne w pytaniach o wszystkie sceny danej postaci.",
        ] = "",
    ) -> str:
        return search_docs(settings, query, k, postac)

    return run


@dataclass
class AgentStep:
    """Jeden krok śladu agenta (do wyświetlenia w terminalu)."""

    kind: str  # "tool_call" | "answer"
    content: str
    arguments: dict[str, Any] = field(default_factory=dict)


def run_agent(
    question: str,
    settings: Settings,
    max_steps: int = 5,
    on_step: Callable[[AgentStep], None] | None = None,
) -> str:
    """Uruchamia agenta i zwraca odpowiedź końcową; każdy krok przekazuje do `on_step`.

    `max_steps` to limit wywołań modelu na jedno pytanie.
    """
    agent = create_agent(
        chat_model(settings),
        tools=[search_docs_tool(settings)],
        system_prompt=SYSTEM_PROMPT,
        middleware=[ModelCallLimitMiddleware(run_limit=max_steps, exit_behavior="error")],
    )

    def record(step: AgentStep) -> None:
        if on_step:
            on_step(step)

    answer = ""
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
                        answer = message.text
    except ModelCallLimitExceededError:
        answer = LIMIT_MESSAGE
    record(AgentStep("answer", answer))
    return answer
