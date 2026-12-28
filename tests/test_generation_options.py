"""Testy opcji zwykłej ścieżki generacji: CONTEXT_ORDER, REFUSAL_RETRY, SPLIT_QUESTIONS
(`generate.py`, `decompose.py`) i podpowiedzi agenta (AGENT_HINTS) – bez sieci, na atrapach."""

from dataclasses import replace

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from rag import agent as agent_module
from rag import decompose, generate
from rag import eval as ev
from rag.config import load_settings
from rag.decompose import SubQuestions, merge_hits
from rag.generate import Answer, answer_question, order_context, retry_hits
from rag.retrieve import Hit
from rag.scene_list import has_second_part
from rag.scene_tools import ToolOutput


def hit(scene: str, score: float = 0.0) -> Hit:
    return Hit(
        text=f"Scena {scene} | WN. KOŚCIÓŁ. DZIEŃ\ntreść sceny {scene}",
        score=score,
        metadata={"scena": scene, "source": "scenariusz", "source_ids": [f"scenariusz#s{scene}"]},
    )


@pytest.fixture
def settings():
    return load_settings(env_file=None)


def scenes(hits: list[Hit]) -> list[str]:
    return [h.metadata["scena"] for h in hits]


# --------------------------------------------------------------------------- CONTEXT_ORDER


def test_context_order_scene_sorts_by_screenplay(settings):
    hits = [hit("87"), hit("13A"), hit("117*"), hit("13"), hit("117")]
    assert order_context(hits, settings) == hits  # domyślnie ranking
    ordered = order_context(hits, replace(settings, context_order="scene"))
    assert scenes(ordered) == ["13", "13A", "87", "117", "117*"]


def test_context_order_changes_numbers_in_prompt_and_citations(settings, monkeypatch):
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: [hit("50"), hit("4")])
    seen = {}

    def fake_llm(llm, s, messages, schema):
        seen["user"] = messages[1]["content"]
        return Answer(answer="Głośnik jest w scenie 4 [1].", citations=[1]), "prompt"

    monkeypatch.setattr(generate, "complete_structured", fake_llm)
    result = answer_question("Gdzie jest głośnik?", replace(settings, context_order="scene"))
    assert seen["user"].index("treść sceny 4") < seen["user"].index("treść sceny 50")
    assert scenes(result.cited_hits()) == ["4"]  # [1] = scena 4 po zmianie kolejności


# --------------------------------------------------------------------------- REFUSAL_RETRY


def test_retry_hits_needs_confident_best_scene(settings):
    s = replace(settings, refusal_retry="top", refusal_retry_min_score=1.0, refusal_retry_hits=2)
    assert retry_hits([hit("1", 0.5), hit("2", -3.0)], s) == []
    best = retry_hits([hit("1", -1.0), hit("2", 2.5), hit("3", 1.2)], s)
    assert scenes(best) == ["2", "3"]  # po score, nie po kolejności (przypięta scena bywa 1.)


def answers(*texts: str):
    """Atrapa modelu: kolejne odpowiedzi; zapisuje, ile fragmentów dostał model."""
    calls = []

    def fake(llm, s, messages, schema):
        calls.append(messages[1]["content"].count("treść sceny"))
        text = texts[len(calls) - 1]
        return Answer(answer=text, citations=[] if "nie ma" in text else [1]), "prompt"

    return fake, calls


def test_refusal_retry_accepts_second_answer(settings, monkeypatch):
    s = replace(settings, refusal_retry="top")
    hits = [hit("1", -2.0), hit("75A", 3.0), hit("9", 0.1)]
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: hits)
    fake, calls = answers("W dokumentach nie ma tej informacji.", "Filip nagrywa księdza [1].")
    monkeypatch.setattr(generate, "complete_structured", fake)
    result = answer_question("Co nagrywa Filip?", s)
    assert calls == [3, 2]  # druga próba tylko z 2 najlepszymi scenami
    assert result.retried and result.mode == "prompt+retry"
    assert scenes(result.cited_hits()) == ["75A"]


def test_refusal_retry_keeps_refusal(settings, monkeypatch):
    s = replace(settings, refusal_retry="top")
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: [hit("1", 3.0)])
    refusal = "W dokumentach nie ma tej informacji."
    fake, calls = answers(refusal, refusal)
    monkeypatch.setattr(generate, "complete_structured", fake)
    result = answer_question("Jaki kolor ma ornat?", s)
    assert len(calls) == 2 and not result.retried and result.answer.answer == refusal


def test_refusal_retry_skipped_when_off_or_low_score(settings, monkeypatch):
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: [hit("1", 0.2)])
    fake, calls = answers("W dokumentach nie ma tej informacji.", "x [1].")
    monkeypatch.setattr(generate, "complete_structured", fake)
    answer_question("Pytanie?", settings)  # REFUSAL_RETRY=off
    answer_question("Pytanie?", replace(settings, refusal_retry="top"))  # score 0.2 < 1.0
    assert calls == [1, 1]


# --------------------------------------------------------------------------- SPLIT_QUESTIONS


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("W których scenach pojawia się stuła i co się z nią dzieje?", True),
        ("Kim jest Długi i co on robi w szatniach?", True),
        ("Kto chce zapalić? Kto mu wyciąga papierosa?", True),
        ("Co robi Filip w scenie 12?", False),
        ("Filip i Dominika rozmawiają w której scenie?", False),
    ],
)
def test_has_second_part(question, expected):
    assert has_second_part(question) is expected


def test_merge_hits_round_robin_without_duplicates():
    groups = [[hit("1"), hit("2"), hit("3")], [hit("2"), hit("7")], [hit("9")]]
    assert scenes(merge_hits(groups, limit=10)) == ["1", "2", "9", "7", "3"]
    assert scenes(merge_hits(groups, limit=3)) == ["1", "2", "9"]


def test_search_queries_join_pronoun_parts_with_previous():
    parts = ["W których scenach pojawia się stuła?", "Co się z nią dzieje?", "Kto nosi stułę?"]
    assert decompose.search_queries(parts) == [
        parts[0],
        f"{parts[0]} {parts[1]}",
        parts[2],
    ]


def test_sub_questions_repair():
    parts = SubQuestions.model_validate({"pytania": "Gdzie jest stuła? Co dzieje się ze stułą?"})
    assert parts.pytania == ["Gdzie jest stuła?", "Co dzieje się ze stułą?"]


def test_split_retrieves_each_part_and_answers_original_question(settings, monkeypatch):
    s = replace(settings, split_questions="llm")
    question = "W których scenach pojawia się stuła i co się z nią dzieje?"
    parts = ["W których scenach pojawia się stuła?", "Co dzieje się ze stułą?"]
    found = {question: [hit("50"), hit("78")], parts[0]: [hit("50")], parts[1]: [hit("101")]}
    queries = []

    def fake_retrieve(q, *a, **kw):
        queries.append(q)
        return found[q]

    def fake_llm(llm, settings_, messages, schema):
        if schema is SubQuestions:
            return SubQuestions(pytania=parts), "prompt"
        assert messages[1]["content"].endswith(f"Pytanie: {question}")  # oryginał
        return Answer(answer="Stuła [1] [3].", citations=[1, 3]), "prompt"

    monkeypatch.setattr(decompose, "retrieve", fake_retrieve)
    monkeypatch.setattr(decompose, "complete_structured", fake_llm)
    monkeypatch.setattr(generate, "complete_structured", fake_llm)
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: pytest.fail("zwykły retrieval"))
    result = answer_question(question, s)
    assert queries == [question, *parts]
    assert scenes(result.hits) == ["50", "101", "78"]
    assert result.sub_questions == parts


def test_split_falls_back_when_question_has_one_part_or_llm_fails(settings, monkeypatch):
    s = replace(settings, split_questions="llm")
    monkeypatch.setattr(decompose, "complete_structured", lambda *a, **kw: pytest.fail("LLM"))
    assert decompose.retrieve_parts("Co robi Filip w scenie 12?", s) is None
    monkeypatch.setattr(
        decompose, "complete_structured", lambda *a, **kw: (SubQuestions(pytania=["x?"]), "p")
    )
    assert decompose.retrieve_parts("Kim jest Długi i co on robi?", s) is None


# --------------------------------------------------------------------------- AGENT_HINTS


class FakeChat(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def get_scene_twice(monkeypatch, settings):
    calls = []
    monkeypatch.setattr(
        agent_module,
        "get_scene",
        lambda s, numer: calls.append(numer) or ToolOutput(f"Scena {numer} | WN.", [numer]),
    )
    messages = [
        AIMessage("", tool_calls=[{"name": "get_scene", "args": {"numer": "42"}, "id": "a"}]),
        AIMessage("", tool_calls=[{"name": "get_scene", "args": {"numer": "42"}, "id": "b"}]),
        AIMessage("W scenie 42 (scena 42)."),
    ]
    monkeypatch.setattr(agent_module, "chat_model", lambda s: FakeChat(messages=iter(messages)))
    result = agent_module.run_agent_full("Co jest w scenie 42?", settings)
    return calls, result


def test_agent_hints_block_repeated_get_scene(settings, monkeypatch):
    calls, result = get_scene_twice(monkeypatch, replace(settings, agent_hints="on"))
    assert calls == ["42"]
    assert "już wyżej w rozmowie" in result.steps[1].content
    calls, _ = get_scene_twice(monkeypatch, settings)  # AGENT_HINTS=off – bez zmian
    assert calls == ["42", "42"]


def test_agent_hint_rules_in_prompt(settings):
    assert agent_module.system_prompt(settings) == agent_module.SYSTEM_PROMPT
    assert agent_module.HINT_RULES in agent_module.system_prompt(
        replace(settings, agent_hints="on")
    )


# --------------------------------------------------------------------------- ustawienia i eval


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("context_order", "fabula"),
        ("refusal_retry", "always"),
        ("refusal_retry_hits", 0),
        ("split_questions", "on"),
        ("agent_hints", "yes"),
    ],
)
def test_invalid_options_are_rejected(settings, field, value):
    with pytest.raises(ValueError):
        replace(settings, **{field: value}).validate()


def test_experiment_records_new_options(settings):
    s = replace(settings, context_order="scene", refusal_retry="top", split_questions="llm")
    exp = ev.describe_experiment(s, {}, "eval/pytania.jsonl", generate=True)
    assert exp["context_order"] == "scene" and exp["refusal_retry_min_score"] == 1.0
    label = ev.experiment_label(exp, "eval/pytania.jsonl")
    assert label.endswith("ctx-scene_retry-top_split-llm")
    base = ev.describe_experiment(settings, {}, "eval/pytania.jsonl", generate=False)
    assert base["context_order"] is None and base["refusal_retry_min_score"] is None


def test_partial_run_has_distinct_label(settings):
    exp = ev.describe_experiment(settings, {}, "eval/pytania.jsonl")
    full = ev.experiment_label(exp, "eval/pytania.jsonl")
    exp["ids"] = "q031,q057"
    assert ev.experiment_label(exp, "eval/pytania.jsonl") == f"{full}_wybrane"
