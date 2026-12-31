"""Testy treści scen w grafie (graph_text.py): kwestie, opisy akcji i odtworzenie tekstu."""

import pytest

from rag.graph import build_graph, graph_stats
from rag.graph_answers import match_entities
from rag.graph_text import (
    MOWI,
    NASTEPNY,
    W_SCENIE,
    character_lines,
    scene_body,
    scene_fragments,
    scene_text,
    split_fragments,
    text_check,
)


def scene(numer, postacie, tekst):
    return {"scena": numer, "obiekt": "KOŚCIÓŁ", "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": postacie, "tekst": tekst}  # fmt: skip


TEXT_2 = (
    "Scena 2 | WN. KOŚCIÓŁ. DZIEŃ | scenariusz, s. 3\n"
    "Postacie: FILIP, KSIĄDZ PROBOSZCZ, WSZYSCY\n"
    "Filip wchodzi do kościoła.\n"
    "Rozgląda się.\n"
    "FILIP: Jest tu ktoś?\n"
    "KSIĄDZ PROBOSZCZ: Jestem.\n"
    "QUICK CUT:\n"
    "WSZYSCY: Amen."
)
SCENES = [
    scene("2", ["FILIP", "KSIĄDZ PROBOSZCZ", "WSZYSCY"], TEXT_2),
    scene("3", ["FILIP"], "Scena 3 | PL. PODWÓRKO. NOC | scenariusz, s. 4\nFILIP: Idę."),
]


@pytest.fixture
def g():
    return build_graph(SCENES)


def test_header_is_not_content():
    assert scene_body(TEXT_2).startswith("Filip wchodzi")
    assert "Postacie:" not in scene_body(TEXT_2)


def test_fragments_split_lines_and_merge_actions():
    frags = split_fragments(scene_body(TEXT_2))
    assert [f["typ"] for f in frags] == ["akcja", "kwestia", "kwestia", "akcja", "kwestia"]
    assert frags[0]["tekst"] == "Filip wchodzi do kościoła.\nRozgląda się."
    assert frags[1] == {"typ": "kwestia", "etykieta": "FILIP", "tekst": "Jest tu ktoś?"}
    assert frags[3]["tekst"] == "QUICK CUT:"  # znacznik montażu to nie kwestia


def test_scene_text_is_rebuilt_from_fragment_nodes(g):
    assert scene_text(g, "2") == scene_body(TEXT_2)
    assert text_check(g, SCENES) == []
    g.nodes["kwestia:2:1"]["tekst"] = "zmienione"
    assert text_check(g, SCENES) == ["2"]


def test_fragment_edges(g):
    nodes = scene_fragments(g, "2")
    assert nodes == ["akcja:2:0", "kwestia:2:1", "kwestia:2:2", "akcja:2:3", "kwestia:2:4"]
    assert all(g.has_edge(n, "scena:2", W_SCENIE) for n in nodes)
    assert g.has_edge("kwestia:2:1", "kwestia:2:2", NASTEPNY)
    assert not g.has_edge("kwestia:2:4", "kwestia:3:0", NASTEPNY)  # sceny łączy NASTEPNA
    assert g.has_edge("postac:PROBOSZCZ", "kwestia:2:2", MOWI)  # wariant imienia scalony
    assert not any(k == MOWI for _, _, k in g.in_edges("kwestia:2:4", keys=True))  # WSZYSCY
    assert g.nodes["kwestia:2:4"]["etykieta"] == "WSZYSCY"


def test_character_lines_in_story_order_and_filtered(g):
    assert character_lines(g, "filip") == [("2", "Jest tu ktoś?"), ("3", "Idę.")]
    assert character_lines(g, "FILIP", scenes=["3"]) == [("3", "Idę.")]


def test_stats_and_entity_matching_ignore_fragments(g):
    stats = graph_stats(g)
    assert (stats["kwestie"], stats["akcje"]) == (4, 2)
    assert stats["sceny"] == 2
    # słowo z treści fragmentu nie jest encją – dopasowanie widzi tylko postacie i przedmioty
    assert [m.node for m in match_entities("W których scenach mówi Filip?", g)] == ["postac:FILIP"]


def test_graph_without_text():
    g = build_graph(SCENES, with_text=False)
    assert graph_stats(g)["kwestie"] == 0
    assert "tekst" not in g.nodes["scena:2"]
