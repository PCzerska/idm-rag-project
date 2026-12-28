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


# ------------------------------------------- narzędzia sceny (E3): get_scene, find_scenes


def tool_call(number: int, name: str, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"t{number}"}])


@pytest.fixture
def scene_settings(settings, monkeypatch):
    """Atrapy get_scene / find_scenes – bez Qdranta; zwracają tekst i sceny, które „zobaczył” agent."""
    from rag.scene_tools import ToolOutput

    monkeypatch.setattr(
        agent_module, "get_scene", lambda s, numer: ToolOutput(f"Scena {numer} | WN.", [numer])
    )
    monkeypatch.setattr(
        agent_module,
        "find_scenes",
        lambda s, fraza, postac, wn_pl, pora, hints=False: ToolOutput(
            f"Liczba scen: 2 ({fraza})", ["47", "67"]
        ),
    )
    return settings


def test_agent_has_three_tools_with_described_parameters(settings):
    tools = {t.name: t for t in agent_module.agent_tools(settings)}
    assert set(tools) == set(agent_module.TOOL_NAMES)
    for t in tools.values():
        props = t.tool_call_schema.model_json_schema()["properties"]
        assert all(p["description"] for p in props.values())
    get_schema = tools["get_scene"].tool_call_schema.model_json_schema()
    assert get_schema["required"] == ["numer"]


def test_agent_cites_only_scenes_returned_by_tools(scene_settings, monkeypatch):
    use_model(
        monkeypatch,
        tool_call(1, "find_scenes", fraza="wilk"),
        AIMessage("W dwóch scenach (sceny 47, 67). Podobnie w scenie 87."),
    )
    result = agent_module.run_agent_full("W ilu scenach wyją jak wilki?", scene_settings)
    assert result.seen_scenes == ["47", "67"]
    assert result.cited_scenes == ["47", "67"]  # 87 nie przyszła z narzędzi
    assert not result.refused and result.finished
    assert result.tool_calls == [{"name": "find_scenes", "fraza": "wilk"}]


def test_agent_search_docs_scenes_come_from_chunk_headings(settings, monkeypatch):
    monkeypatch.setattr(
        agent_module, "search_docs", lambda s, q, k, p: "Źródło: x\nScena 12 | WN. KOŚCIÓŁ\nTekst"
    )
    use_model(monkeypatch, call(1, query="x"), AIMessage("Tak (scena 12)."))
    result = agent_module.run_agent_full("?", settings)
    assert result.seen_scenes == ["12"] and result.cited_scenes == ["12"]


def test_agent_refusal_and_limit(scene_settings, monkeypatch):
    use_model(
        monkeypatch,
        tool_call(1, "get_scene", numer="42"),
        AIMessage("W dokumentach nie ma tej informacji (scena 42)."),
    )
    assert agent_module.run_agent_full("?", scene_settings).refused

    use_model(monkeypatch, *(tool_call(i, "get_scene", numer="42") for i in range(10)))
    result = agent_module.run_agent_full("?", scene_settings, max_steps=3)
    assert not result.finished and result.answer == LIMIT_MESSAGE and result.refused


def test_evaluate_agent_mode(scene_settings, monkeypatch, tmp_path):
    from rag import eval as eval_module
    from rag.eval import GoldItem, describe_experiment, experiment_label, write_grading_sheet

    monkeypatch.setattr(eval_module, "retrieve", lambda *a, **kw: [])
    use_model(
        monkeypatch,
        tool_call(1, "get_scene", numer="42"),
        AIMessage("Filip mówi, że Bóg jest po ich stronie (scena 42)."),
    )
    item = GoldItem(
        id="q1",
        question="Co mówi Filip w scenie 42?",
        answer="Bóg jest po naszej stronie.",
        source_ids=["scenariusz#s42", "scenariusz#s102"],
        tags=["fakt_jedna_scena", "latwe", "fakt"],
    )
    results = eval_module.evaluate([item], scene_settings, ks=(1, 2), agent=True)
    row = results["rows"][0]
    assert row["citations"] == ["42"] and row["cited_sources"] == ["scenariusz#s42"]
    assert row["refusal_ok"] is True and row["citation_hit"] is True
    assert row["cited_recall"] == 0.5 and row["agent_recall"] == 0.5
    assert row["agent_steps"] == 1 and row["structured_mode"] == "agent"
    assert results["summary"]["agent_recall"] == 0.5

    sheet = tmp_path / "ocena.csv"
    write_grading_sheet(results, sheet, top_k=2)
    assert ";42;" in sheet.read_text(encoding="utf-8-sig")  # znalezione_sceny = sceny agenta

    index = {"chunking": {"prepared": 1}, "embed_model": {"m": 1}, "points": 1}
    exp = describe_experiment(scene_settings, index, "eval/pytania.jsonl", "dev", True, agent=True)
    assert exp["prompt"] == "agent" and exp["agent"].startswith("search_docs")
    assert experiment_label(exp, "eval/pytania.jsonl").endswith("_agent")
