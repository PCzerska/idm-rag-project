"""Testy odpowiedzi z grafu (graph_answers.py, GRAPH_ANSWERS) – mały graf w pamięci, bez sieci."""

from dataclasses import replace

import pytest

from rag import eval as ev
from rag import generate
from rag.config import load_settings
from rag.entities import canonical_item
from rag.generate import Answer, answer_question
from rag.graph import build_graph
from rag.graph_answers import (
    GraphPlan,
    format_list,
    match_entities,
    plan_answer,
    scene_hits,
)
from rag.retrieve import Hit


def scene(numer, postacie, tekst=""):
    return {"scena": numer, "obiekt": "KOŚCIÓŁ", "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": postacie, "tekst": tekst}  # fmt: skip


def row(obecne=(), wspomniane=(), przedmioty=()):
    return {"obecne": list(obecne), "wspomniane": list(wspomniane), "przedmioty": list(przedmioty)}


SCENES = [
    scene("13", ["FILIP"], "FILIP: Co?"),
    scene("13A", ["FILIP"], "FILIP: Dobra."),
    scene("43", []),
    scene("44", ["GUCCI"], "GUCCI: Proszę."),
    scene("87", ["FILIP", "KURCZAK"], "FILIP: Git.\nKURCZAK: Walić."),
    scene("98", ["FILIP"], "FILIP: Jest chora."),
    scene("99", ["FILIP"], "FILIP: Mamo."),
]
ENTITIES = {
    "13": row(["FILIP"], ["BŁAŻEJEK"]),
    "13A": row(["FILIP", "BŁAŻEJEK", "OJCIEC DOMINIKI"]),
    "43": row(["KURCZAK"], przedmioty=["kominiarka", "koperta"]),
    "44": row(["GUCCI"], przedmioty=["kominiarka", "koperta", "pieniądze"]),
    "87": row(["FILIP", "KURCZAK"], przedmioty=["kominiarka", "kamera"]),
    "98": row(["FILIP"], ["PIMPEK"], ["kamerka"]),
    "99": row(["FILIP", "PIMPEK", "DOMINIKA"], przedmioty=["kamerka"]),
}


@pytest.fixture
def g():
    return build_graph(SCENES, ENTITIES)


def names(question, g):
    return [m.name for m in match_entities(question, g)]


def test_match_uses_inflection_and_prefers_longer_and_closer_names(g):
    assert names("W ilu scenach pojawia się kominiarka?", g) == ["kominiarka"]
    assert names("Prześledź historię pimpka", g) == ["PIMPEK"]
    assert names("Co robi Ojciec Dominiki?", g) == ["OJCIEC DOMINIKI"]  # nie DOMINIKA
    assert names("Gdzie są kamerki?", g) == ["kamerka"]  # nie „kamera”
    assert names("Kto ma kopertę z pieniędzmi?", g) == ["koperta"]  # „z pieniędzmi” to opis
    assert names("W których scenach pojawia się notatka?", g) == []  # „pojawia” ≠ „pojazd” itd.


def test_scene_list_question_is_answered_from_graph(g):
    plan = plan_answer("W ilu scenach pojawia się kominiarka (w dowolnej formie)?", g, "lists")
    assert plan.kind == "lista" and plan.scenes == ["43", "44", "87"]
    plan = plan_answer("W których scenach Błażejek pojawia się jako postać?", g, "lists")
    assert plan.scenes == ["13A"]  # obecność, bez wzmianki w 13
    plan = plan_answer("W których scenach mówi Kurczak?", g, "lists")
    assert plan.scenes == ["87"]  # tylko kwestie (MOWI_W), bez obecności w 43
    plan = plan_answer("W której scenie kominiarki pojawiają się ostatni raz?", g, "lists")
    assert plan.scenes == ["87"]


def test_unknown_condition_or_two_entities_fall_back(g):
    assert plan_answer("W których scenach Filip puszcza muzykę?", g, "lists") is None
    assert plan_answer("W których scenach Filip i Dominika rozmawiają?", g, "expand") is None
    assert plan_answer("Kto nosi kominiarkę?", g, "expand") is None  # bez pytania o przebieg
    assert plan_answer("Ile lat ma Filip?", g, "expand") is None


def test_expand_gives_graph_scenes_as_context(g):
    question = "W których scenach pojawia się kominiarka i kto ją nosi?"
    assert plan_answer(question, g, "lists") is None  # druga część pytania – nie sama lista
    plan = plan_answer(question, g, "expand")
    assert plan.kind == "kontekst" and plan.scenes == ["43", "44", "87"]
    plan = plan_answer("Prześledź historię pimpka: co się z nim dzieje?", g, "expand")
    assert plan.scenes == ["98", "99"]  # postać: obecność i wzmianki


def test_list_answer_first_line_is_read_by_eval_metrics():
    hits = [Hit("t", 1.0, {"scena": s}) for s in ("43", "44", "87")]
    text, cited = format_list(GraphPlan("lista", ["43", "44", "87"], [], "przedmiot"), hits)
    assert text.splitlines()[0] == "Odpowiedź: 3 sceny. Sceny: 43 [1], 44 [2], 87 [3]."
    assert cited == [1, 2, 3]
    assert ev.count_ok(text, [3])
    assert ev.list_scores(text, ["43", "44", "87"])["list_f1"] == 1.0


def test_scene_hits_keep_order_and_all_parts():
    hits = [Hit(f"{s}-{i}", 1.0, {"scena": s}) for s, i in (("87", 1), ("43", 1), ("87", 2))]
    assert [h.text for h in scene_hits(["87", "43"], hits)] == ["87-1", "87-2", "43-1"]


def test_item_synonyms_are_explicit():
    assert canonical_item("Czapka") == "kominiarka"
    assert canonical_item("komórka") == "telefon"
    assert canonical_item("czapka z daszkiem") == "czapka z daszkiem"  # s13A: inna czapka


def test_answer_question_uses_graph_before_retrieval(monkeypatch):
    settings = replace(load_settings(env_file=None), graph_answers="expand")
    hits = [
        Hit("treść sceny 43", 1.0, {"scena": "43"}),
        Hit("treść sceny 87", 1.0, {"scena": "87"}),
    ]
    lista = GraphPlan("lista", ["43", "87"], [], "przedmiot „kominiarka” w scenie")
    monkeypatch.setattr(generate, "answer_from_graph", lambda *a, **kw: (lista, hits, 0.01))
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: pytest.fail("bez retrievalu"))
    result = answer_question("W ilu scenach jest kominiarka?", settings)
    assert result.mode == "graph" and result.cited_hits() == hits

    kontekst = GraphPlan("kontekst", ["43", "87"])
    monkeypatch.setattr(generate, "answer_from_graph", lambda *a, **kw: (kontekst, hits, 0.01))
    seen = {}

    def fake_llm(llm, s, messages, schema):
        seen["user"] = messages[1]["content"]
        return Answer(answer="Nosi ją Kurczak [1].", citations=[1]), "prompt"

    monkeypatch.setattr(generate, "complete_structured", fake_llm)
    result = answer_question("Prześledź kominiarki: kto je nosi?", settings)
    assert result.mode == "graph+prompt" and "treść sceny 87" in seen["user"]

    monkeypatch.setattr(generate, "answer_from_graph", lambda *a, **kw: pytest.fail("bez grafu"))
    monkeypatch.setattr(generate, "retrieve", lambda *a, **kw: hits)
    off = replace(settings, graph_answers="off")
    assert answer_question("Prześledź kominiarki", off).mode == "prompt"


def test_setting_is_validated():
    with pytest.raises(ValueError, match="GRAPH_ANSWERS"):
        replace(load_settings(env_file=None), graph_answers="tak").validate()
