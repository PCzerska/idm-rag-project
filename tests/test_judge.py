"""Testy sędziego (judge.py): prawdziwe metryki Ragas na atrapie LLM – bez sieci."""

import json
from dataclasses import replace

import pytest
from ragas.metrics.collections.faithfulness.util import (
    StatementGeneratorInput,
    StatementGeneratorOutput,
)

from rag import judge as judge_module
from rag.config import load_settings
from rag.judge import (
    JudgeLLM,
    append_progress,
    build_metrics,
    calibrate,
    judge_row,
    judge_rows,
    judge_settings,
    load_progress,
)
from rag.structured import StructuredOutputError

TEXTS = {"scenariusz#s1": "Filip rzuca kamieniem.", "scenariusz#s2": "Gucci śpi."}


def row(**kw):
    base = {
        "id": "q1",
        "question": "Co robi Filip?",
        "expected": "Rzuca kamieniem.",
        "answer": "Rzuca kamieniem i ucieka [1].",
        "expected_sources": ["scenariusz#s1"],
        "cited_sources": ["scenariusz#s1"],
        "false_refusal": False,
    }
    return base | kw


def fake_structured(prompts):
    """Atrapa `complete_structured`: odpowiada zależnie od schematu, którego żąda Ragas."""

    def reply(llm, settings, messages, schema, add_schema):
        assert not add_schema  # schemat jest już w prompcie Ragas
        prompts.append(messages[0]["content"])
        verdict = {"statement": "s", "reason": "r"}
        data = {
            "StatementGeneratorOutput": {"statements": ["rzuca", "ucieka"]},
            "ClassificationWithReason": {
                "TP": [{"statement": "rzuca", "reason": "r"}],
                "FP": [{"statement": "ucieka", "reason": "r"}],
                "FN": [],
            },
            "NLIStatementOutput": {
                "statements": [{**verdict, "verdict": 1}, {**verdict, "verdict": 0}]
            },
        }[schema.__name__]
        return schema.model_validate(data), "prompt"

    return reply


@pytest.fixture
def settings():
    return load_settings(env_file=None)


@pytest.fixture
def prompts(monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(judge_module, "complete_structured", fake_structured(seen))
    return seen


def test_judge_row_scores_correctness_and_faithfulness(settings, prompts):
    scores = judge_row(row(), TEXTS, *build_metrics(settings))
    assert scores == {"answer_correctness": 0.667, "faithfulness": 0.5}  # F1 z TP=1, FP=1, FN=0
    assert any("Filip rzuca kamieniem." in p for p in prompts)  # zacytowana scena
    assert not any("Gucci śpi." in p for p in prompts)  # niezacytowanej sędzia nie widzi


@pytest.mark.parametrize(
    "changes, expected",
    [
        ({"gen_error": True, "answer": ""}, {"answer_correctness": 0.0}),
        ({"expected_sources": []}, {}),  # pytanie spoza dokumentów ocenia correct_refusal
    ],
)
def test_clear_cases_do_not_ask_the_judge(settings, prompts, changes, expected):
    assert judge_row(row(**changes), TEXTS, *build_metrics(settings)) == expected
    assert prompts == []


def test_refusal_is_judged_for_correctness_only(settings, prompts):
    """Sprostowanie fałszywej przesłanki bywa oznaczone jako odmowa – sędzia musi je przeczytać."""
    scores = judge_row(row(false_refusal=True), TEXTS, *build_metrics(settings))
    assert scores == {"answer_correctness": 0.667}


def test_invalid_judge_reply_does_not_stop_the_run(settings, monkeypatch, tmp_path):
    def broken(*args, **kwargs):
        raise StructuredOutputError("zły JSON")

    monkeypatch.setattr(judge_module, "complete_structured", broken)
    scene = {"id": "s-1", "dokument": "scenariusz", "tekst": "Filip.", "meta": {"scena": "1"}}
    (tmp_path / "chunks.jsonl").write_text(json.dumps(scene), "utf-8")
    rows = [row(answer_correctness=1.0), row(id="q2", gen_error=True)]
    judge_rows(rows, replace(settings, data_dir=str(tmp_path)))
    assert "answer_correctness" not in rows[0] and "zły JSON" in rows[0]["judge_error"]
    assert rows[1]["answer_correctness"] == 0.0


def test_run_stops_when_judge_fails_from_the_start(settings, monkeypatch):
    def broken(*args, **kwargs):
        raise StructuredOutputError("zły JSON")

    monkeypatch.setattr(judge_module, "complete_structured", broken)
    monkeypatch.setattr(judge_module, "load_scene_texts", lambda s: TEXTS)
    seen = []
    with pytest.raises(RuntimeError, match="JUDGE_MODEL"):
        judge_rows([row() for _ in range(10)], settings, on_row=lambda *a: seen.append(a))
    assert len(seen) == 3


def test_judge_needs_generated_answers(settings):
    with pytest.raises(ValueError, match="--generate"):
        judge_rows([{"id": "q1", "question": "?"}], settings)


def test_judge_model_defaults_to_llm_model(settings):
    assert judge_settings(settings).llm_model == settings.llm_model
    assert judge_settings(replace(settings, judge_model="sędzia")).llm_model == "sędzia"


def test_calibration_compares_judge_with_manual_grades():
    scores = {"a": 0.9, "b": 0.2, "c": 0.8, "d": 0.9, "e": None}
    rows = [{"id": i, "answer_correctness": s} for i, s in scores.items()]
    grades = {"a": "poprawna", "b": "bledna", "c": "bledna", "d": "", "e": "poprawna"}
    result = calibrate(rows, [{"id": i, "ocena": g} for i, g in grades.items()])
    assert result["n"] == 3 and result["agreement"] == 0.667  # bez oceny (d) i bez wyniku (e)
    assert result["matrix"][("bledna", "poprawna")] == 1
    assert calibrate(rows, []) is None


def test_judge_retries_without_schema_when_model_echoes_it(settings, monkeypatch):
    prompts = []

    def echo_then_answer(llm, s, messages, schema, add_schema):
        prompts.append(messages[0]["content"])
        if '"properties"' in prompts[-1]:
            raise StructuredOutputError("model odesłał schemat")
        return schema.model_validate({"statements": ["a"]}), "prompt"

    monkeypatch.setattr(judge_module, "complete_structured", echo_then_answer)
    correctness, _ = build_metrics(settings)
    data = StatementGeneratorInput(question="?", answer="x")
    prompt = correctness.statement_generator_prompt.to_string(data)
    result = JudgeLLM(settings).generate(prompt, StatementGeneratorOutput)
    assert result.statements == ["a"] and len(prompts) == 2


def test_progress_keeps_scores_of_the_same_judge_only(tmp_path):
    """Plik postępu: wznowienie bierze oceny tego samego sędziego, bez wierszy z błędem."""
    path = tmp_path / "wynik_judged_postep.jsonl"
    append_progress(path, row(answer_correctness=0.8, faithfulness=1.0), "4b")
    append_progress(path, row(id="q2", judge_error="zły JSON"), "4b")
    append_progress(path, row(id="q3", answer_correctness=0.1), "9b")
    assert load_progress(path, "4b") == {"q1": {"answer_correctness": 0.8, "faithfulness": 1.0}}
    assert load_progress(tmp_path / "brak.jsonl", "4b") == {}


def test_resumed_rows_are_not_sent_to_the_judge(settings, monkeypatch):
    def broken(*args, **kwargs):
        raise AssertionError("sędzia nie powinien oceniać pytań już ocenionych")

    monkeypatch.setattr(judge_module, "complete_structured", broken)
    monkeypatch.setattr(judge_module, "load_scene_texts", lambda s: TEXTS)
    rows = [row(), row(id="q2")]
    done = {"q1": {"answer_correctness": 0.5}, "q2": {"answer_correctness": 1.0}}
    judge_rows(rows, settings, done=done)
    assert [r["answer_correctness"] for r in rows] == [0.5, 1.0]
