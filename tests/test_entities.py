"""Testy adnotacji scen (entities.py) i jej krawędzi w grafie (graph.py, etap 2)."""

import json

import pytest

from rag.entities import ENTITIES_PATH, check_entities, load_entities, name_in_text, stem
from rag.graph import (
    MOWI_W,
    OBECNA_W,
    POJAWIA_SIE_W,
    WSPOMNIANA_W,
    build_graph,
    character_scenes,
    graph_stats,
    item_scenes,
)


def scene(numer, postacie, tekst):
    return {"scena": numer, "obiekt": "KOŚCIÓŁ", "pora": "DZIEŃ", "wn_pl": "WN", "strona": 1,
            "postacie": postacie, "tekst": tekst}  # fmt: skip


SCENES = [
    scene("1", ["FILIP"], "FILIP: Masz?\nKurczak w kominiarce wręcza kopertę."),
    scene("2", [], "Mały Kurczak je ciasto. Myśli o Dominice. W masce jest dziura."),
]


def write(tmp_path, rows):
    path = tmp_path / "encje.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return path


ROWS = [
    {"scena": "1", "obecne": ["FILIP", "Kurczak"], "wspomniane": [],
     "przedmioty": ["Kominiarka", "koperta"]},
    {"scena": "2", "obecne": ["MAŁY KURCZAK"], "wspomniane": ["DOMINIKA"],
     "przedmioty": ["ciasto", "maska"]},
]  # fmt: skip


def test_load_normalizes_names_and_items(tmp_path):
    entities = load_entities(write(tmp_path, ROWS))
    assert entities["1"]["obecne"] == ["FILIP", "KURCZAK"]
    assert entities["1"]["przedmioty"] == ["kominiarka", "koperta"]
    assert load_entities(tmp_path / "brak.jsonl") == {}


def test_load_rejects_duplicates_and_bad_rows(tmp_path):
    with pytest.raises(ValueError, match="drugi raz"):
        load_entities(write(tmp_path, [ROWS[0], ROWS[0]]))
    with pytest.raises(ValueError, match="zły wiersz"):
        load_entities(write(tmp_path, [{"obecne": []}]))


def test_stem_matches_polish_inflection():
    assert stem("maska") == "mas" and name_in_text("maska", "w masce")
    assert stem("kominiarka") == "komin" and name_in_text("kominiarka", "w kominiarce")
    assert not name_in_text("kamerka", "Kurczak je ciasto.")


def test_check_passes_and_flags_problems(tmp_path):
    entities = load_entities(write(tmp_path, ROWS))
    speakers = {"1": ["FILIP"], "2": []}
    assert check_entities(SCENES, entities, speakers) == {"bledy": [], "do_przejrzenia": []}

    entities["1"]["obecne"] = ["KURCZAK"]  # FILIP mówi, a nie jest obecny
    entities["2"]["wspomniane"] = ["MAŁY KURCZAK", "PIMPEK"]
    entities["2"]["przedmioty"].append("kamerka")
    del entities["1"]
    entities["3"] = {"obecne": [], "wspomniane": [], "przedmioty": []}
    result = check_entities(SCENES, entities, speakers)
    assert result["bledy"] == [
        "s1: brak wiersza adnotacji",
        "s3: scena spoza chunków",
        "s2: MAŁY KURCZAK jednocześnie w `obecne` i `wspomniane`",
    ]
    assert result["do_przejrzenia"] == [
        "s2: postaci PIMPEK nie ma w tekście sceny",
        "s2: przedmiotu 'kamerka' nie ma w tekście sceny",
    ]


def test_speaker_missing_from_present_is_an_error(tmp_path):
    entities = load_entities(write(tmp_path, ROWS))
    entities["1"]["obecne"] = ["KURCZAK"]
    result = check_entities(SCENES, entities, {"1": ["FILIP"], "2": []})
    assert result["bledy"] == ["s1: FILIP mówi w scenie, a nie ma go w `obecne`"]


def test_graph_gets_presence_mention_and_item_edges(tmp_path):
    g = build_graph(SCENES, load_entities(write(tmp_path, ROWS)))
    rels = {(u, v, k) for u, v, k in g.edges(keys=True)}
    assert ("postac:FILIP", "scena:1", MOWI_W) in rels
    assert ("postac:FILIP", "scena:1", OBECNA_W) not in rels  # mówi – bez drugiej krawędzi
    assert ("postac:KURCZAK", "scena:1", OBECNA_W) in rels
    assert ("postac:DOMINIKA", "scena:2", WSPOMNIANA_W) in rels
    assert ("przedmiot:kominiarka", "scena:1", POJAWIA_SIE_W) in rels
    assert character_scenes(g, "kurczak") == []  # domyślnie tylko sceny z kwestiami
    assert character_scenes(g, "kurczak", rels=(MOWI_W, OBECNA_W)) == ["1"]
    assert item_scenes(g, "kominiarki") == ["1"]  # rdzeń nazwy
    stats = graph_stats(g)
    assert stats["przedmioty"] == 4 and stats["sceny_bez_postaci"] == []


def test_repo_annotation_is_consistent_with_its_own_rules():
    """Plik adnotacji w repo: każda scena raz, nazwy kanoniczne, bez sprzeczności obecna/wspomniana."""
    entities = load_entities(ENTITIES_PATH)
    assert len(entities) == 140
    for number, row in entities.items():
        assert not set(row["obecne"]) & set(row["wspomniane"]), number
        assert all(name == name.upper() for name in row["obecne"] + row["wspomniane"]), number
