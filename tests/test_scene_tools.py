"""Testy narzędzi agenta (scene_tools.py): get_scene / find_scenes na Qdrancie w pamięci."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document

from rag import retrieve as retrieve_module
from rag import scene_tools
from rag.config import load_settings
from rag.store import ensure_collection, get_client, upsert_chunks

SCENES = {
    "13A": ("Kurczak zakłada kominiarkę.", ["KURCZAK"], "WN", "DZIEŃ"),
    "42": (
        "FILIP: Bóg jest po naszej stronie. Kurczak wyciąga kominiarki.",
        ["FILIP"],
        "WN",
        "DZIEŃ",
    ),
    "87": ("Ministranci w białych kominiarkach nagrywają hymn.", ["KURCZAK"], "PL", "DZIEŃ"),
    "102": ("FILIP: Bóg jest po naszej stronie. Podjeżdża radiowóz.", ["FILIP"], "PL", "NOC"),
    "117": ("Procesja rusza.", [], "PL", "DZIEŃ"),
    "117*": ("Procesja na osiedlu.", [], "PL", "DZIEŃ"),
}


@pytest.fixture
def settings(monkeypatch):
    name = f"test_{uuid.uuid4().hex[:8]}"
    cfg = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=name,
        top_k=2,
        embed_model="test-model",
    )
    client = get_client(cfg.qdrant_url)
    ensure_collection(client, name, dim=4)
    chunks, vectors = [], []
    for i, (scena, (text, postacie, wn_pl, pora)) in enumerate(SCENES.items()):
        header = f"Scena {scena} | {wn_pl}. MIEJSCE. {pora} | scenariusz, s. {i + 1}"
        chunks.append(
            Document(
                page_content=f"{header}\n{text}",
                metadata={
                    "source": "scenariusz",
                    "chunking": "prepared",
                    "chunk_index": f"scenariusz-{scena}",
                    "scena": scena,
                    "wn_pl": wn_pl,
                    "pora": pora,
                    "postacie": postacie,
                    "source_ids": [f"scenariusz#s{scena}"],
                },
            )
        )
        vectors.append([1.0 - i * 0.1, i * 0.1, 0.0, 0.0])
    upsert_chunks(client, name, chunks, vectors, "test-model")
    monkeypatch.setattr(retrieve_module, "embed_query", lambda q, s: [1.0, 0.0, 0.0, 0.0])
    return cfg


# --------------------------------------------------------------------------- narzędzia


def test_scene_order():
    scenes = ["117*", "13A", "2", "117", "13", "117**"]
    assert sorted(scenes, key=scene_tools.scene_sort_key) == [
        "2", "13", "13A", "117", "117*", "117**",
    ]  # fmt: skip


def test_get_scene_exact_and_star_variants(settings):
    out = scene_tools.get_scene(settings, "13a")
    assert out.scenes == ["13A"] and "Kurczak zakłada kominiarkę" in out.text
    out = scene_tools.get_scene(settings, "117")
    assert out.scenes == ["117", "117*"]  # kolejne miejsca procesji
    out = scene_tools.get_scene(settings, "150")
    assert out.scenes == [] and "nie ma sceny 150" in out.text


def test_find_scenes_by_phrase_counts_all_scenes(settings):
    out = scene_tools.find_scenes(settings, fraza="KOMINIAR")  # wielkość liter bez znaczenia
    assert out.scenes == ["13A", "42", "87"]
    assert "Liczba scen: 3" in out.text and "białych kominiarkach" in out.text


def test_find_scenes_falls_back_to_word_stems(settings):
    # „białe kominiarki” nie występuje dosłownie; rdzenie „biał” + „komi” są razem tylko w 87
    out = scene_tools.find_scenes(settings, fraza="białe kominiarki")
    assert out.scenes == ["87"] and "dopasowanie po rdzeniach: biał, komi" in out.text
    assert scene_tools.find_scenes(settings, fraza="kominiarkę").text.count("rdzeniach") == 0
    assert scene_tools.phrase_stems("wyj jak wilki") == ["wilk"]  # krótkie słowa pominięte
    assert scene_tools.phrase_stems("w ul") == ["w", "ul"]  # same krótkie – zostają


def test_find_scenes_combines_phrase_and_metadata(settings):
    out = scene_tools.find_scenes(settings, fraza="po naszej stronie", postac="filip")
    assert out.scenes == ["42", "102"]
    assert scene_tools.find_scenes(settings, wn_pl="PL", pora="noc").scenes == ["102"]
    assert scene_tools.find_scenes(settings, wn_pl="WN").scenes == ["13A", "42"]


def test_find_scenes_needs_a_condition_and_reports_no_match(settings):
    assert scene_tools.find_scenes(settings).scenes == []
    assert "co najmniej jeden warunek" in scene_tools.find_scenes(settings, fraza=" ").text
    assert "Żadna scena" in scene_tools.find_scenes(settings, fraza="smok").text


def test_find_scenes_long_list_has_only_numbers(settings, monkeypatch):
    monkeypatch.setattr(scene_tools, "LISTING_LIMIT", 2)
    out = scene_tools.find_scenes(settings, pora="DZIEŃ")
    assert "Sceny: 13A, 42, 87, 117, 117*" in out.text and "„" not in out.text


# ------------------------------------------- find_scenes: dodatkowe sceny po rdzeniach frazy

WILKI = {
    "67": "Kurczak wypija. Wyją jak wilki. Ich głos niesie się po osiedlu.",
    "47": "Ministranci zaczynają wyć jak wilk pod blokiem.",
}


def _add_scenes(settings, scenes):
    """Dokłada sceny (numer -> tekst) do kolekcji z fixture, nie ruszając wspólnego SCENES."""
    chunks, vectors = [], []
    for i, (scena, text) in enumerate(scenes.items()):
        chunks.append(
            Document(
                page_content=f"Scena {scena} | PL. POD KOŚCIOŁEM. DZIEŃ | scenariusz, s. {50 + i}\n{text}",
                metadata={
                    "source": "scenariusz",
                    "chunking": "prepared",
                    "chunk_index": f"scenariusz-{scena}",
                    "scena": scena,
                    "wn_pl": "PL",
                    "pora": "DZIEŃ",
                    "postacie": [],
                    "source_ids": [f"scenariusz#s{scena}"],
                },
            )
        )
        vectors.append([0.5, 0.5, 0.0, 0.0])
    client = get_client(settings.qdrant_url)
    upsert_chunks(client, settings.collection, chunks, vectors, "test-model")


def test_find_scenes_adds_stem_matches_next_to_exact_ones(settings):
    _add_scenes(settings, WILKI)
    out = scene_tools.find_scenes(settings, fraza="wyją jak wilki")
    assert out.scenes == ["67", "47"]  # najpierw dokładne, potem dodatkowe
    assert "Liczba scen z dokładną frazą: 1" in out.text
    assert "Dodatkowo, dopasowanie po rdzeniach (wilk)" in out.text
    assert "wyć jak wilk" in out.text  # fragment wokół dopasowanego rdzenia, nie początek sceny


def test_find_scenes_single_word_phrase_gets_no_extras(settings):
    _add_scenes(settings, WILKI)
    out = scene_tools.find_scenes(settings, fraza="wilki")
    assert out.scenes == ["67"] and "Dodatkowo" not in out.text


def test_find_scenes_no_extras_when_nothing_else_matches_a_stem(settings):
    out = scene_tools.find_scenes(settings, fraza="po naszej stronie")
    assert out.scenes == ["42", "102"] and "Dodatkowo" not in out.text


def test_find_scenes_long_extras_list_has_only_numbers(settings, monkeypatch):
    _add_scenes(settings, WILKI)
    monkeypatch.setattr(scene_tools, "EXTRA_LIMIT", 0)
    out = scene_tools.find_scenes(settings, fraza="wyją jak wilki")
    assert "Sceny: 47" in out.text and "wyć jak wilk" not in out.text


def test_scenes_in_text_reads_chunk_headings():
    text = "Źródło: x\nScena 42 | WN. KOŚCIÓŁ. DZIEŃ | s. 1\nTekst\n\nScena 117* | PL. X | s. 2"
    assert scene_tools.scenes_in_text(text) == ["42", "117*"]
    assert scene_tools.scenes_in_text("W Scena 5 | nie na początku linii") == []


# ------------------------------------------- find_scenes: podpowiedzi agenta (AGENT_HINTS=on)


def test_find_scenes_hints_only_when_enabled(settings, monkeypatch):
    assert scene_tools.HINT_EMPTY not in scene_tools.find_scenes(settings, fraza="smok").text
    empty = scene_tools.find_scenes(settings, fraza="smok", hints=True).text
    assert empty.startswith("Żadna scena") and scene_tools.HINT_EMPTY in empty
    monkeypatch.setattr(scene_tools, "LISTING_LIMIT", 1)
    wide = scene_tools.find_scenes(settings, fraza="kominiar", hints=True).text
    assert "Zawęź" in wide
    # bez frazy (same metadane) podpowiedź nie ma sensu
    assert "Zawęź" not in scene_tools.find_scenes(settings, pora="DZIEŃ", hints=True).text
