"""Testy agenta (agent.py) na atrapie modelu czatu – bez sieci i bez Qdranta."""

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from rag import agent as agent_module
from rag.agent import LIMIT_MESSAGE, run_agent, search_docs_tool
from rag.config import load_settings


class FakeChat(GenericFakeChatModel):
    """Zwraca kolejne wiadomości z listy; `bind_tools` nic nie zmienia."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(number: int, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": "search_docs", "args": args, "id": f"c{number}"}])


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setattr(
        agent_module, "search_docs", lambda s, query, k, postac: f"{query}|{k}|{postac}"
    )
    return load_settings(env_file=None)


def use_model(monkeypatch, *messages: AIMessage) -> None:
    monkeypatch.setattr(agent_module, "chat_model", lambda s: FakeChat(messages=iter(messages)))


def test_agent_calls_tool_and_answers(settings, monkeypatch):
    use_model(monkeypatch, call(1, query="Gucci", postac="GUCCI"), AIMessage("Gucci pali."))
    steps = []
    assert run_agent("Co robi Gucci?", settings, on_step=steps.append) == "Gucci pali."
    assert [s.kind for s in steps] == ["tool_call", "answer"]
    assert steps[0].content == "Gucci|4|GUCCI"  # k domyślne z sygnatury narzędzia
    assert steps[0].arguments == {"name": "search_docs", "query": "Gucci", "postac": "GUCCI"}


def test_agent_stops_at_model_call_limit(settings, monkeypatch):
    use_model(monkeypatch, *(call(i, query="x") for i in range(10)))
    steps = []
    assert run_agent("?", settings, max_steps=3, on_step=steps.append) == LIMIT_MESSAGE
    assert [s.kind for s in steps] == ["tool_call"] * 3 + ["answer"]


def test_tool_schema_describes_parameters(settings):
    schema = search_docs_tool(settings).tool_call_schema.model_json_schema()
    assert schema["required"] == ["query"]
    assert set(schema["properties"]) == {"query", "k", "postac"}
    assert all(p["description"] for p in schema["properties"].values())
