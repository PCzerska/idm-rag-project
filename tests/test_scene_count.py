"""Testy liczenia scen po nagłówkach (scene_count.py) na Qdrancie w pamięci – bez sieci i LLM."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document

from rag import generate
from rag.config import load_settings
from rag.scene_count import MAX_LISTED, count_scenes, parse_count_question, same_word
from rag.store import ensure_collection, get_client, upsert_chunks

# scena: (wn_pl, obiekt, pora)
SCENES = {
    "1": ("WN", "KOŚCIÓŁ", "DZIEŃ"),
    "2": ("PL", "POD KOŚCIOŁEM", "DZIEŃ"),
    "3": ("WN", "KOŚCIÓŁ. ZAKRYSTIA", "NOC"),
    "3A": ("PL", "DACH", "NOC"),
    "4": ("WN/PL", "POD MARKETEM/MARKET", "DZIEŃ"),
    "5": (None, "MIESZKANIE FILIPA", None),
    "6": ("WN", "POKÓJ FILIPA", "DZIEŃ/SEKWENCJA"),
    "7": ("WN", "MIESZKANIE KURCZAKÓW", "DZIEŃ"),
    "8": ("PL", "PARK", "DZIEŃ"),
    "9": ("PL", "PARKING", "DZIEŃ"),
    "10": ("PL", "KOŚCIÓŁ/WIECZÓR", "DZIEŃ"),
}


def build_settings(scenes):
    name = f"test_{uuid.uuid4().hex[:8]}"
    cfg = replace(load_settings(env_file=None), qdrant_url=":memory:", collection=name)
    client = get_client(cfg.qdrant_url)
    ensure_collection(client, name, dim=2)
    chunks = []
    for scena, values in scenes.items():
        header = dict(zip(("wn_pl", "obiekt", "pora"), values, strict=True))
        meta = {"source": "scenariusz", "chunking": "prepared", "chunk_index": f"s-{scena}"}
        meta |= {"scena": scena, "source_ids": [f"scenariusz#s{scena}"]}
        meta |= {key: value for key, value in header.items() if value}
        chunks.append(Document(page_content=f"Scena {scena}", metadata=meta))
    upsert_chunks(client, name, chunks, [[1.0, 0.0]] * len(chunks), "test-model")
    return cfg


@pytest.fixture
def settings():
    return build_settings(SCENES)


def counted(question, settings, **kwargs):
    result = count_scenes(question, settings, **kwargs)
    return None if result is None else [h.metadata["scena"] for h in result[1]]


@pytest.mark.parametrize(
    "question, scenes",
    [
        ("Ile scen dzieje się w nocy?", ["3", "3A"]),
        ("W ilu nagłówkach scen występuje słowo KOŚCIÓŁ?", ["1", "3", "10"]),
        ("Ile scen toczy się w kościele?", ["1", "3", "10"]),
        ("Ile scen dzieje się pod kościołem?", ["2"]),
        ("Ile scen dzieje się nocą w kościele?", ["3"]),
        ("Ile scen toczy się w mieszkaniu lub pokoju Filipa?", ["5", "6"]),
        ("Ile scen toczy się u chłopaka (nagłówek POKÓJ FILIPA)?", None),  # „chłopaka” nie ma
        ("Ile scen toczy się w zakrystii (nagłówek zawiera ZAKRYSTIA)?", ["3"]),
        ("Ile scen jest w sklepie (market, park)?", None),  # „sklepu” nie ma w nagłówkach
        ("Ile scen toczy się w parku?", ["8"]),
        ("Ile nagłówków scen zawiera słowo WIECZÓR?", ["10"]),
        ("Ile scen w nagłówku ma oznaczenie SEKWENCJA?", ["6"]),
        ("Ile jest scen z literą w numerze (np. 6A)?", ["3A"]),
    ],
)
def test_counts_scenes_by_heading(settings, question, scenes):
    assert counted(question, settings) == scenes


@pytest.mark.parametrize(
    "question",
    [
        "W ilu scenach pojawia się kominiarka?",
        "W ilu scenach pojawia się Filip?",  # „FILIPA” jest w nagłówkach, ale pytanie o postać
        "Ile scen dzieje się poza kościołem?",
        "Ile scen nie dzieje się w nocy?",
        "Ile scen dzieje się w dzień i w nocy?",
        "Ile scen z Filipem dzieje się w nocy?",
        "Ile lat ma Filip?",
        "W której scenie Filip jest na dachu?",
        "Ile scen ma scenariusz?",
    ],
)
def test_other_questions_go_to_rag(settings, question):
    assert count_scenes(question, settings) is None


def test_interior_and_exterior_are_reported_as_groups(settings):
    text, _ = count_scenes("Ile scen to wnętrza, a ile plenery?", settings)
    for part in ("Wnętrza (WN): 4.", "Plenery (PL): 5.", "Mieszane (WN/PL): 1.", "oznaczenia: 1."):
        assert part in text


def test_long_lists_are_shortened():
    cfg = build_settings({str(n): ("WN", "BUS", "DZIEŃ") for n in range(1, MAX_LISTED + 2)})
    text, cited = count_scenes("Ile scen toczy się w busie?", cfg)
    assert f": {MAX_LISTED + 1}." in text and "Przykładowe sceny" in text and len(cited) == 5


def test_metadata_filter_limits_counting(settings):
    assert counted("Ile scen dzieje się w nocy?", settings, filters={"wn_pl": "PL"}) == ["3A"]


def test_same_word_inflection():
    assert same_word("dachu", "dach") and same_word("kosciele", "kosciol")
    assert not same_word("parku", "parking") and not same_word("market", "supermarket")


def test_parse_ignores_questions_without_scene_count():
    assert parse_count_question("Ile pieniędzy jest w scenie w Bazie?") is None


def test_answer_question_counts_without_llm_only_when_enabled(settings, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("zwykła ścieżka RAG")

    monkeypatch.setattr(generate, "retrieve", fail)
    question = "Ile scen dzieje się w nocy?"
    result = generate.answer_question(question, replace(settings, scene_count="meta"))
    assert result.mode == "count" and not result.refused
    assert result.answer.answer == (
        "Liczba scen (policzone po nagłówkach): 2. Sceny: 3 [1], 3A [2]."
    )
    assert [h.metadata["scena"] for h in result.cited_hits()] == ["3", "3A"]
    with pytest.raises(AssertionError, match="zwykła ścieżka"):
        generate.answer_question(question, settings)
