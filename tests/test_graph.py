"""Testy grafu scenariusza z metadanych (graph.py) i scalania wariantów imion (characters.py)."""

import pytest

from rag.characters import canonical_characters, canonical_name
from rag.graph import (
    DZIEJE_SIE_W,
    MOWI_W,
    NASTEPNA,
    build_graph,
    character_places,
    character_scenes,
    co_occurrence,
    count_lines,
    graph_stats,
    place_names,
    place_scenes,
)


def scene(numer, obiekt, postacie, tekst=""):
    return {"scena": numer, "obiekt": obiekt, "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": postacie, "tekst": tekst}  # fmt: skip


SCENES = [
    scene("2", "BUS", ["FILIP", "KSIĄDZ PROBOSZCZ"], "FILIP: Jedziemy?\nKSIĄDZ PROBOSZCZ: Tak."),
    scene("10", "MIESZKANIE FILIPA/KUCHNIA", ["MATKA", "FILIP"], "MATKA: Jedz.\nMATKA O.S.: No!"),
    scene("8", "DOM GUCCIEGO", ["GUCCI", "MATKA"]),
    scene("10A", "KOŚCIÓŁ. ZAKRYSTIA", []),  # scena bez kwestii
    scene("9", "KOŚCIÓŁ", ["PROBOSZCZ", "FILIP", "WSZYSCY", "KURCZAKOWIE"]),
]


@pytest.fixture
def g():
    return build_graph(SCENES)


def test_name_variants_are_merged():
    assert canonical_name("Ksiądz  proboszcz") == "PROBOSZCZ"
    assert canonical_name("MATKA") == "MATKA FILIPA"
    assert canonical_name("MATKA", scene="8") == "MATKA GUCCIEGO"  # wyjątek zależny od sceny
    assert canonical_name("MAŁY KURCZAK") == "MAŁY KURCZAK"  # inny brat – bez scalania


def test_groups_are_expanded_and_crowds_dropped():
    names = canonical_characters(["WSZYSCY", "KURCZAKOWIE", "KURCZAK", "TŁUM"])
    assert names == ["KURCZAK", "MAŁY KURCZAK"]


def test_scenes_follow_story_order_and_merge_variants(g):
    assert character_scenes(g, "proboszcz") == ["2", "9"]
    assert character_scenes(g, "Matka Filipa") == ["10"]  # scena 8 to matka Gucciego
    assert character_scenes(g, "MAŁY KURCZAK") == ["9"]


def test_edges_and_line_counts(g):
    rels = {k for _, _, k in build_graph(SCENES, with_text=False).edges(keys=True)}
    assert rels == {MOWI_W, DZIEJE_SIE_W, NASTEPNA}  # sama struktura; treść – test_graph_text.py
    assert g.edges["postac:MATKA FILIPA", "scena:10", MOWI_W]["kwestie"] == 2  # z dopiskiem O.S.
    assert count_lines("FILIP: A\nOpis akcji: bez kwestii.\nFILIP: B", "1") == {"FILIP": 2}
    assert g.has_edge("scena:9", "scena:10", NASTEPNA)
    assert g.has_edge("scena:10", "scena:10A", NASTEPNA)


def test_places_split_into_parts(g):
    assert place_names("KOŚCIÓŁ. ZAKRYSTIA") == ["KOŚCIÓŁ", "ZAKRYSTIA"]
    assert place_scenes(g, "kościół") == ["9", "10A"]
    assert character_places(g, "FILIP") == {"BUS": 1, "KOŚCIÓŁ": 1, "MIESZKANIE FILIPA": 1,
                                            "KUCHNIA": 1}  # fmt: skip


def test_co_occurrence_and_stats(g):
    assert co_occurrence(g)[("FILIP", "PROBOSZCZ")] == 2
    stats = graph_stats(g)
    assert stats["sceny"] == 5 and stats["sceny_bez_kwestii"] == ["10A"]
    assert "WSZYSCY" not in {name for name, _ in stats["najwiecej_scen"]}


def test_unknown_character_lists_known_names(g):
    with pytest.raises(ValueError, match="Znane postacie: .*FILIP"):
        character_scenes(g, "Batman")


def test_long_scene_parts_become_one_node():
    parts = [scene("117*", "DROGA", ["FILIP"]), scene("117*", "DROGA", ["WIKARY"])]
    g = build_graph(parts)
    assert character_scenes(g, "WIKARY") == ["117*"] and graph_stats(g)["sceny"] == 1


def test_graphml_export_round_trip(g, tmp_path):
    import networkx as nx

    from rag.graph import export_graphml

    path = export_graphml(g, tmp_path / "graf.graphml")
    back = nx.read_graphml(path)
    assert back.number_of_nodes() == g.number_of_nodes()
    assert back.number_of_edges() == g.number_of_edges()
    assert back.nodes["scena:10A"]["label"] == "10A"
    edge = next(d for u, v, d in back.edges(data=True) if (u, v) == ("postac:FILIP", "scena:2"))
    assert edge["rel"] == "MOWI_W" and edge["kwestie"] == 1
