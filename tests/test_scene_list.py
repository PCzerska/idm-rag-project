"""Testy `scene_list.py` (LIST_MODE=per_scene): wykrywanie pytań, składanie odpowiedzi, ścieżka w generate."""

from dataclasses import replace

import pytest

from rag import eval as ev
from rag import generate, scene_list
from rag.config import load_settings
from rag.retrieve import Hit
from rag.scene_list import SceneVerdict, format_answer, is_scene_list_question


def hit(scene: str, text: str = "") -> Hit:
    return Hit(
        text=text or f"Scena {scene} | WN. KOŚCIÓŁ. DZIEŃ\ntreść sceny {scene}",
        score=1.0,
        metadata={"scena": scene, "source": "scenariusz", "source_ids": [f"scenariusz#s{scene}"]},
    )


@pytest.fixture
def settings():
    return load_settings(env_file=None)


@pytest.mark.parametrize(
    "question",
    [
        "W ilu scenach pojawia się kominiarka?",
        "W których scenach pojawia się Lekcjonarz?",
        "Które sceny mają adnotację, że są realizowane razem z inną sceną?",
        "Ile scen dzieje się na dachu bloku?",
        "Ile jest scen z literą w numerze?",
        "w ilu nagłówkach scen występuje słowo KOŚCIÓŁ",
    ],
)
def test_detects_scene_list_questions(question):
    assert is_scene_list_question(question)


@pytest.mark.parametrize(
    "question",
    [
        "Gdzie dzieje się scena 1?",
        "Jakie rekwizyty pojawiają się w salce ministrantów w scenie 42?",
        "Którzy parafianie dostają koperty z pieniędzmi?",
        "Ile pieniędzy było w kopercie Głowackiego?",
        "Kto wyciąga Kurczakowi papierosa z ust w scenie 4?",
        # druga część pytania – sama lista scen by ją zgubiła
        "Prześledź kominiarki: w których scenach się pojawiają i kto je nosi?",
        "W których scenach pojawia się stuła i co się z nią dzieje?",
        "Jakie napisy są na kopertach z pieniędzmi i w których scenach?",
    ],
)
def test_other_questions_are_not_scene_lists(question):
    assert not is_scene_list_question(question)


def test_answer_lists_matched_scenes_in_screenplay_order():
    hits = [hit("78"), hit("4"), hit("50"), hit("117*")]
    verdicts = [
        SceneVerdict(pasuje=True, cytat="Matka pali przy oknie."),
        SceneVerdict(pasuje=False),
        SceneVerdict(pasuje=True, cytat="Matka zapala papierosa."),
        SceneVerdict(pasuje=True),
    ]
    text, cited = format_answer(hits, verdicts)
    assert text.splitlines()[0] == "Odpowiedź: 3 sceny. Sceny: 50 [3], 78 [1], 117* [4]."
    assert "„Matka zapala papierosa.”" in text
    assert cited == [3, 1, 4]


def test_answer_is_readable_by_count_and_list_metrics():
    """Pierwsza linia nie może mieć innych liczb niż wynik – inaczej `count_ok` się myli."""
    hits = [hit(str(n)) for n in (99, 100, 109, 110, 112, 4, 5, 6, 7, 8)]
    verdicts = [SceneVerdict(pasuje=i < 5) for i in range(10)]
    text, _ = format_answer(hits, verdicts)
    assert ev.count_ok(text, [5])
    assert not ev.count_ok(text, [10])  # liczba kandydatów nie trafia do tekstu
    assert ev.list_scores(text, ["99", "100", "109", "110", "112"])["list_f1"] == 1.0


@pytest.mark.parametrize(
    "n, word", [(1, "scena"), (3, "sceny"), (5, "scen"), (12, "scen"), (22, "sceny")]
)
def test_scenes_word(n, word):
    assert scene_list.scenes_word(n) == word


def test_no_matching_scene_returns_none():
    assert format_answer([hit("1")], [SceneVerdict(pasuje=False)]) is None


def test_verdict_repairs_small_model_output():
    assert SceneVerdict.model_validate({"pasuje": "tak", "cytat": None}) == SceneVerdict(
        pasuje=True, cytat=""
    )
    assert not SceneVerdict.model_validate({"pasuje": "NIE"}).pasuje


def test_answer_question_uses_per_scene_only_when_enabled(settings, monkeypatch):
    candidates = [hit("50"), hit("78"), hit("4")]
    calls = {"k": None, "judged": []}

    def fake_retrieve(question, settings, k=None, collection=None, filters=None):
        calls["k"] = k
        return candidates

    def fake_judge(question, h, settings):
        calls["judged"].append(h.metadata["scena"])
        return SceneVerdict(pasuje=h.metadata["scena"] != "4", cytat="pali")

    def fail_llm(*args, **kwargs):
        raise AssertionError("zwykła generacja nie powinna być wołana")

    monkeypatch.setattr(generate, "retrieve", fake_retrieve)
    monkeypatch.setattr(scene_list, "judge_scene", fake_judge)
    monkeypatch.setattr(generate, "complete_structured", fail_llm)

    on = replace(settings, list_mode="per_scene", list_candidates=7)
    result = generate.answer_question("W ilu scenach Matka Filipa pali papierosa?", on)
    assert result.mode == "per_scene"
    assert calls["k"] == 7
    assert calls["judged"] == ["50", "78", "4"]
    assert [h.metadata["scena"] for h in result.cited_hits()] == ["50", "78"]
    assert not result.refused

    # pytanie nie o sceny – zwykła ścieżka, bez oceny scen
    calls["judged"].clear()
    with pytest.raises(AssertionError, match="zwykła generacja"):
        generate.answer_question("Gdzie dzieje się scena 1?", on)
    assert calls["judged"] == []


def test_no_match_falls_back_to_normal_generation(settings, monkeypatch):
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: [hit("1")])
    monkeypatch.setattr(scene_list, "judge_scene", lambda *a: SceneVerdict(pasuje=False))
    answer = generate.Answer(answer="W dokumentach nie ma tej informacji.", citations=[])
    monkeypatch.setattr(generate, "complete_structured", lambda *a, **kw: (answer, "prompt"))
    on = replace(settings, list_mode="per_scene")
    result = generate.answer_question("W ilu scenach pojawia się radiowóz?", on)
    assert result.mode == "prompt"
    assert result.refused


def test_list_mode_is_validated(settings):
    with pytest.raises(ValueError, match="LIST_MODE"):
        replace(settings, list_mode="tak").validate()
