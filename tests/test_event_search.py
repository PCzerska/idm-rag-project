"""Testy retrievalu po zdarzeniach (event_search.py) – embeddingi i Qdrant zastąpione atrapami."""

from dataclasses import dataclass

import pytest

import rag.event_search as es
from rag.events import add_events
from rag.graph import build_graph
from rag.retrieve import Hit


@dataclass
class FakeSettings:
    embed_model: str = "atrapa"
    event_top: int = 1
    qdrant_url: str = ":memory:"


def scene(numer, tekst):
    return {"scena": numer, "obiekt": "KOŚCIÓŁ", "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": ["FILIP"], "tekst": tekst}  # fmt: skip


def event(eid, scena, opis, przyczyny=()):
    return {"id": eid, "scena": scena, "opis": opis, "kto": ["FILIP"], "komu": [],
            "przedmioty": [], "fragmenty": [0], "przyczyny": list(przyczyny)}  # fmt: skip


def chunk(scena, score=1.0):
    meta = {"scena": scena, "source_ids": [f"scenariusz#s{scena}"]}
    return Hit(f"tekst {scena}", score, meta)


@pytest.fixture
def graph(monkeypatch):
    g = build_graph([scene("1", "FILIP: A."), scene("2", "FILIP: B."), scene("3", "FILIP: C.")])
    add_events(
        g,
        [
            event("1.1", "1", "Filip zabiera klucze"),
            event("2.1", "2", "Filip otwiera sejf", przyczyny=["1.1"]),
            event("3.1", "3", "Filip idzie na basen"),
        ],
    )
    vectors = {"Filip zabiera klucze": [1.0, 0.0, 0.0], "Filip otwiera sejf": [0.0, 1.0, 0.0],
               "Filip idzie na basen": [0.0, 0.0, 1.0]}  # fmt: skip
    monkeypatch.setattr("rag.graph_answers.graph_for", lambda _s: g)
    monkeypatch.setattr(
        "rag.embeddings.embed_documents", lambda texts, _s: [vectors[t] for t in texts]
    )
    monkeypatch.setattr(es, "scene_chunks", lambda _s, _c: [chunk("1"), chunk("2"), chunk("3")])
    es._INDEX.clear()
    return g


def test_event_text_includes_reason():
    assert es.event_text({"opis": "Filip kradnie", "dlaczego": "dla biednych"}) == (
        "Filip kradnie Powód: dla biednych"
    )
    assert es.event_text({"opis": "Filip kradnie"}) == "Filip kradnie"


def test_best_event_scene_and_causes_for_why_questions(graph):
    settings = FakeSettings()
    assert es.event_scenes("Jak otwiera sejf?", [0.0, 1.0, 0.0], settings) == [("2", "2.1")]
    # „dlaczego” – dochodzi scena bezpośredniej przyczyny (POWODUJE 1.1 → 2.1)
    assert es.event_scenes("Dlaczego otwiera sejf?", [0.0, 1.0, 0.0], settings) == [
        ("2", "2.1"),
        ("1", "1.1"),
    ]


def test_fuse_with_rerank_appends_missing_scenes(graph):
    hits = [chunk("3", 0.9)]
    fused = es.fuse_event_scenes(
        "Jak otwiera sejf?", [0.0, 1.0, 0.0], hits, FakeSettings(), "k", True
    )
    assert [h.metadata["scena"] for h in fused] == ["3", "2"]
    assert fused[1].metadata["zdarzenie"] == "2.1"
    # scena już w puli nie jest dublowana
    again = es.fuse_event_scenes(
        "Jak otwiera sejf?", [0.0, 1.0, 0.0], [chunk("2")], FakeSettings(), "k", True
    )
    assert [h.metadata["scena"] for h in again] == ["2"]


def test_fuse_without_rerank_uses_rrf_and_keeps_length(graph):
    hits = [chunk("3"), chunk("2")]
    fused = es.fuse_event_scenes(
        "Jak otwiera sejf?", [0.0, 1.0, 0.0], hits, FakeSettings(), "k", False
    )
    # scena 2 jest w obu rankingach, więc wyprzedza scenę 3
    assert [h.metadata["scena"] for h in fused] == ["2", "3"]
    assert fused[0].score > fused[1].score


def test_missing_events_give_clear_error(monkeypatch):
    g = build_graph([scene("1", "FILIP: A.")])
    monkeypatch.setattr("rag.graph_answers.graph_for", lambda _s: g)
    es._INDEX.clear()
    with pytest.raises(RuntimeError, match="nie ma zdarzeń"):
        es.event_index(FakeSettings())


def test_setting_validation():
    from dataclasses import replace

    from rag.config import load_settings

    base = load_settings(env_file=None)
    with pytest.raises(ValueError, match="GRAPH_EVENTS"):
        replace(base, graph_events="tak").validate()
    with pytest.raises(ValueError, match="EVENT_TOP"):
        replace(base, graph_events="fuse", event_top=0).validate()


def test_matched_scenes_get_event_ids_and_rerank_text(graph):
    hits = [chunk("2", 0.9), chunk("3", 0.8)]
    fused = es.fuse_event_scenes(
        "Dlaczego otwiera sejf?", [0.0, 1.0, 0.0], hits, FakeSettings(), "k", True
    )
    by_scene = {h.metadata["scena"]: h for h in fused}
    # scena 2 była już w puli – też dostaje id zdarzenia; scena 1 doszła jako przyczyna
    assert by_scene["2"].metadata["zdarzenia"] == ["2.1"]
    assert by_scene["1"].metadata["zdarzenia"] == ["1.1"]
    assert "zdarzenia" not in by_scene["3"].metadata
    text = es.rerank_text(by_scene["2"], FakeSettings())
    assert text == "Zdarzenie: Filip otwiera sejf\n\ntekst 2"
    assert by_scene["2"].text == "tekst 2"  # model generujący dostaje sam tekst sceny
    assert es.rerank_text(by_scene["3"], FakeSettings()) == "tekst 3"


def test_rerank_scores_given_texts(monkeypatch):
    from rag import rerank as rr

    seen = {}

    def fake_scores(query, texts, model):
        seen["texts"] = texts
        return [0.0, 1.0]

    monkeypatch.setattr(rr, "score_pairs", fake_scores)
    hits = [chunk("1"), chunk("2")]
    out = rr.rerank("q", hits, 2, "m", texts=["a", "b"])
    assert seen["texts"] == ["a", "b"]
    assert [h.text for h in out] == ["tekst 2", "tekst 1"]


def test_event_rerank_needs_events_and_rerank():
    from dataclasses import replace

    from rag.config import load_settings

    base = load_settings(env_file=None)
    with pytest.raises(ValueError, match="EVENT_RERANK"):
        replace(base, event_rerank="tak").validate()
    with pytest.raises(ValueError, match="GRAPH_EVENTS=fuse i RERANK=cross"):
        replace(base, event_rerank="prefix", graph_events="fuse", rerank="off").validate()
    replace(base, event_rerank="prefix", graph_events="fuse", rerank="cross").validate()
