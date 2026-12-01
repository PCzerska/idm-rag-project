"""Testy wykrywania numerów scen w pytaniu (query_parse.py) – bez sieci."""

import pytest

from rag.query_parse import expand_scenes, extract_scenes


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Jakie rekwizyty będą potrzebne do sceny 63?", ["63"]),
        ("Co dzieje się w scenie 13A?", ["13A"]),
        ("co jest w scenie 13a", ["13A"]),
        ("Jakie rekwizyty będą potrzebne do scen 43, 44 i 45?", ["43", "44", "45"]),
        ("Komu rozdają pieniądze w scenach 43–46?", ["43", "44", "45", "46"]),
        ("sceny 43 do 45", ["43", "44", "45"]),
        ("sceny 62 oraz 62A", ["62", "62A"]),
        ("Co jest w scenie 117* a co w 117**?", ["117*"]),
        ("scena 117**", ["117**"]),
        ("scena nr 12", ["12"]),
        ("Gdzie dzieje się scena 1 i czy to wnętrze, czy plener?", ["1"]),
        ("sceny 4 i 87", ["4", "87"]),
        ("sceny 1-100", ["1", "100"]),  # zakres zbyt długi – nie rozwijamy
        ("W ilu scenach pojawia się koperta?", []),
        ("Ile scen dzieje się w nocy?", []),
        ("W scenariuszu 12 postaci ma kominiarki", []),  # „scenariusz” to nie scena
        ("Kto gra Filipa?", []),
    ],
)
def test_extract_scenes(query, expected):
    assert extract_scenes(query) == expected


def test_expand_scenes_adds_star_variants_but_not_letter_variants():
    known = {"13", "13A", "117", "117A", "117*", "117**", "62"}
    assert expand_scenes(["117"], known) == ["117", "117*", "117**"]
    assert expand_scenes(["13"], known) == ["13"]  # 13A to osobna scena
    assert expand_scenes(["13A", "62"], known) == ["13A", "62"]
    assert expand_scenes(["150"], known) == []  # brak w indeksie
    assert expand_scenes(["117*"], known) == ["117*"]
