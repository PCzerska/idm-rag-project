"""Testy metadata filtering (filters.py): parsowanie `--filter`, filtr Qdranta, retrieval i agent."""

import uuid
from dataclasses import replace

import pytest
from langchain_core.documents import Document
from qdrant_client import models

from rag import agent as agent_module
from rag import retrieve as retrieve_module
from rag.config import load_settings
from rag.filters import build_filter, parse_filters
from rag.retrieve import retrieve
from rag.store import ensure_collection, get_client, upsert_chunks


@pytest.mark.parametrize(
    "items, expected",
    [
        (["scena=54"], {"scena": "54"}),  # numer sceny to tekst („13A”, „117*”)
        (["scena=43,44, 45"], {"scena": ["43", "44", "45"]}),
        (["postacie=Filip"], {"postacie": "FILIP"}),  # wielkie litery jak w scenariuszu
        (["strona=40..60"], {"strona": (40, 60)}),
        (["strona=..20"], {"strona": (None, 20)}),
        (["strona=46"], {"strona": 46}),
        (["source=scenariusz", "pora=noc"], {"source": "scenariusz", "pora": "NOC"}),
        (None, None),
    ],
)
def test_parse_filters(items, expected):
    assert parse_filters(items) == expected


@pytest.mark.parametrize(
    "item, message",
    [
        ("scena", "pole=wartość"),
        ("scena=", "pole=wartość"),
        ("scena=1..5", "zakres"),
        ("strona=abc", "liczbą"),
    ],
)
def test_parse_filters_errors(item, message):
    with pytest.raises(ValueError, match=message):
        parse_filters([item])


def test_build_filter_conditions():
    f = build_filter({"scena": ["1", "2"], "strona": (40, None), "pora": "NOC"})
    scena, strona, pora = f.must
    assert scena.match == models.MatchAny(any=["1", "2"])
    assert strona.range == models.Range(gte=40, lte=None)
    assert pora.match == models.MatchValue(value="NOC")
    assert build_filter(None) is None and build_filter({}) is None


# --------------------------------------------------------------- retrieve() z Qdrantem :memory:

SCENES = {
    "1": (2, ["FILIP", "GUCCI"], [1.0, 0.0, 0.0, 0.0]),
    "2": (10, ["DOMINIKA"], [0.9, 0.1, 0.0, 0.0]),
    "3": (50, ["FILIP"], [0.8, 0.2, 0.0, 0.0]),
}


@pytest.fixture
def settings(monkeypatch):
    name = f"test_{uuid.uuid4().hex[:8]}"
    cfg = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=name,
        top_k=3,
        embed_model="test-model",
    )
    client = get_client(cfg.qdrant_url)
    ensure_collection(client, name, dim=4)
    chunks = [
        Document(
            page_content=f"Scena {scena}",
            metadata={
                "source": "scenariusz",
                "chunking": "prepared",
                "chunk_index": f"scenariusz-{scena}",
                "scena": scena,
                "strona": strona,
                "postacie": postacie,
                "source_ids": [f"scenariusz#s{scena}"],
            },
        )
        for scena, (strona, postacie, _) in SCENES.items()
    ]
    upsert_chunks(client, name, chunks, [v for _, _, v in SCENES.values()], "test-model")
    monkeypatch.setattr(retrieve_module, "embed_query", lambda q, s: [1.0, 0.0, 0.0, 0.0])
    return cfg


def scenes(hits):
    return [h.metadata["scena"] for h in hits]


@pytest.mark.parametrize(
    "items, expected",
    [
        (None, ["1", "2", "3"]),
        (["postacie=filip"], ["1", "3"]),  # dowolny element listy
        (["scena=2,3"], ["2", "3"]),
        (["strona=5..60"], ["2", "3"]),
        (["postacie=FILIP", "strona=..10"], ["1"]),  # kilka warunków = AND
        (["postacie=KSIĄDZ"], []),
    ],
)
def test_retrieve_with_filters(settings, items, expected):
    assert scenes(retrieve("pytanie", settings, filters=parse_filters(items))) == expected


def test_filter_combines_with_scene_pin(settings):
    cfg = replace(settings, scene_filter="pin")
    hits = retrieve("co jest w scenie 2?", cfg, filters=parse_filters(["postacie=FILIP"]))
    assert scenes(hits) == ["1", "3"]  # scena 2 przypięta z pytania, ale filtr ją wyklucza


def test_agent_tool_filters_by_character(settings, monkeypatch):
    out = agent_module.search_docs(settings, "pytanie", k=5, postac="Filip")
    assert "Scena 1" in out and "Scena 3" in out and "Scena 2" not in out
    assert agent_module.search_docs(settings, "pytanie", postac="Ksiądz") == (
        "Brak scen z postacią KSIĄDZ."
    )
    assert "Scena 2" in agent_module.search_docs(settings, "pytanie", postac="")
