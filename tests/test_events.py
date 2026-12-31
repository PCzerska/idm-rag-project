"""Testy zdarzeń z relacjami (events.py): wczytanie, węzły i krawędzie, łańcuch przyczyn, kontrola."""

import json

import pytest

from rag.events import (
    DOTYCZY,
    OPISUJE,
    POWODUJE,
    ROBI,
    add_events,
    causes,
    check_events,
    events_of,
    load_events,
)
from rag.graph import build_graph, graph_stats
from rag.graph_answers import match_entities
from rag.graph_text import scene_fragments


def scene(numer, postacie, tekst):
    return {"scena": numer, "obiekt": "KOŚCIÓŁ", "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": postacie, "tekst": tekst}  # fmt: skip


SCENES = [
    scene("1", ["FILIP", "GUCCI"], "Filip znajduje koszyk.\nFILIP: Zabieramy?\nGUCCI: Tak."),
    scene("2", ["FILIP"], "FILIP: Masz.\nFilip daje kopertę Staruszce."),
]
ENTITIES = {
    "1": {"obecne": ["FILIP", "GUCCI"], "wspomniane": [], "przedmioty": ["koszyk"]},
    "2": {"obecne": ["FILIP", "STARUSZKA"], "wspomniane": [], "przedmioty": ["koperta"]},
}


def event(eid, scena, kto, komu=(), przedmioty=(), fragmenty=(0,), przyczyny=(), **extra):
    return {"id": eid, "scena": scena, "opis": f"opis {eid}", "kto": list(kto),
            "komu": list(komu), "przedmioty": list(przedmioty), "fragmenty": list(fragmenty),
            "przyczyny": list(przyczyny), **extra}  # fmt: skip


EVENTS = [
    event("1.1", "1", ["FILIP", "GUCCI"], przedmioty=["koszyk"], fragmenty=[0, 1, 2]),
    event("2.1", "2", ["FILIP"], ["STARUSZKA"], ["koperta"], [0, 1], ["1.1"], dlaczego="na leki"),
]


@pytest.fixture
def g():
    graph = build_graph(SCENES, ENTITIES)
    add_events(graph, EVENTS)
    return graph


def test_load_events_reads_jsonl_and_requires_fields(tmp_path):
    path = tmp_path / "zdarzenia.jsonl"
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in EVENTS), encoding="utf-8")
    assert [e["id"] for e in load_events(path)] == ["1.1", "2.1"]
    assert load_events(tmp_path / "brak.jsonl") == []
    path.write_text('{"id": "1.1"}', encoding="utf-8")
    with pytest.raises(ValueError, match="brak pól"):
        load_events(path)


def test_event_nodes_and_edges(g):
    node = "zdarzenie:2.1"
    assert g.nodes[node]["dlaczego"] == "na leki"
    assert g.has_edge("postac:FILIP", node, ROBI)
    assert g.has_edge(node, "postac:STARUSZKA", DOTYCZY)
    assert g.has_edge(node, "przedmiot:koperta", DOTYCZY)
    assert g.has_edge(node, "kwestia:2:0", OPISUJE) and g.has_edge(node, "akcja:2:1", OPISUJE)
    assert g.has_edge("zdarzenie:1.1", node, POWODUJE)
    assert graph_stats(g)["zdarzenia"] == 2


def test_events_do_not_disturb_fragments_and_matching(g):
    assert scene_fragments(g, "2") == ["kwestia:2:0", "akcja:2:1"]  # bez węzła zdarzenia
    assert [m.node for m in match_entities("W których scenach jest koperta?", g)] == [
        "przedmiot:koperta"
    ]


def test_events_of_and_causes(g):
    assert events_of(g, "postac:FILIP") == ["zdarzenie:1.1", "zdarzenie:2.1"]
    assert events_of(g, "postac:STARUSZKA") == ["zdarzenie:2.1"]
    assert causes(g, "2.1") == ["zdarzenie:1.1"]
    assert causes(g, "1.1") == []
    with pytest.raises(ValueError, match="Nie ma zdarzenia"):
        causes(g, "9.9")


def test_check_passes_for_consistent_annotation():
    g = build_graph(SCENES, ENTITIES)
    assert check_events(g, EVENTS, ENTITIES) == {"bledy": [], "do_przejrzenia": []}


def test_check_finds_errors_and_items_to_review():
    g = build_graph(SCENES, ENTITIES)
    bad = [
        event("1.1", "1", ["FILIP"], fragmenty=[7]),  # brak fragmentu
        event("1.2", "1", ["Ksiądz Proboszcz"]),  # niekanoniczna nazwa
        event("2.1", "2", ["GUCCI"], ["GUCCI"], ["lodówka"], przyczyny=["2.2"]),
        event("2.2", "2", ["FILIP"], przyczyny=["5.1"]),
        event("3.1", "3", ["FILIP"]),  # nie ma sceny
    ]
    result = check_events(g, bad, ENTITIES)
    errors = "\n".join(result["bledy"])
    assert "1.1: brak fragmentu 7" in errors
    assert "niekanoniczna nazwa" in errors
    assert "2.1: przyczyna 2.2 nie jest wcześniej w fabule" in errors
    assert "2.2: nieznana przyczyna '5.1'" in errors
    assert "3.1: nie ma sceny" in errors
    review = "\n".join(result["do_przejrzenia"])
    assert "2.1: GUCCI działa, a nie jest obecny w s2" in review
    assert "2.1: GUCCI jednocześnie w `kto` i `komu`" in review
    assert "przedmiotu 'lodówka' nie ma w adnotacji s2" in review
