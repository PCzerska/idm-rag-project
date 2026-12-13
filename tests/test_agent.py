"""Testy agenta (agent.py): narzędzia get_scene / find_scenes na Qdrancie w pamięci, pętla agenta
z atrapą LLM i tryb `--agent` w ewaluacji – bez sieci i bez Ollamy."""

import json
import uuid
from dataclasses import replace
from types import SimpleNamespace

import pytest

from rag import agent as agent_module
from rag import retrieve as retrieve_module
from rag.chunking import Chunk
from rag.config import load_settings
from rag.eval import (
    GoldItem,
    describe_experiment,
    evaluate,
    experiment_label,
    write_grading_sheet,
)
from rag.store import ensure_collection, get_client, upsert_chunks

# scena: (tekst, postacie, wn_pl, pora)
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
            Chunk(
                f"{header}\n{text}",
                {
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
    assert sorted(scenes, key=agent_module.scene_sort_key) == [
        "2", "13", "13A", "117", "117*", "117**",
    ]  # fmt: skip


def test_get_scene_exact_and_star_variants(settings):
    out = agent_module.get_scene(settings, "13a")
    assert out.scenes == ["13A"] and "Kurczak zakłada kominiarkę" in out.text
    out = agent_module.get_scene(settings, "117")
    assert out.scenes == ["117", "117*"]  # kolejne miejsca procesji
    out = agent_module.get_scene(settings, "150")
    assert out.scenes == [] and "nie ma sceny 150" in out.text


def test_find_scenes_by_phrase_counts_all_scenes(settings):
    out = agent_module.find_scenes(settings, fraza="KOMINIAR")  # wielkość liter bez znaczenia
    assert out.scenes == ["13A", "42", "87"]
    assert "Liczba scen: 3" in out.text and "białych kominiarkach" in out.text


def test_find_scenes_falls_back_to_word_stems(settings):
    # „białe kominiarki” nie występuje dosłownie; rdzenie „biał” + „komi” są razem tylko w 87
    out = agent_module.find_scenes(settings, fraza="białe kominiarki")
    assert out.scenes == ["87"] and "dopasowanie po rdzeniach: biał, komi" in out.text
    assert agent_module.find_scenes(settings, fraza="kominiarkę").text.count("rdzeniach") == 0
    assert agent_module.phrase_stems("wyj jak wilki") == ["wilk"]  # krótkie słowa pominięte
    assert agent_module.phrase_stems("w ul") == ["w", "ul"]  # same krótkie – zostają


def test_find_scenes_combines_phrase_and_metadata(settings):
    out = agent_module.find_scenes(settings, fraza="po naszej stronie", postac="filip")
    assert out.scenes == ["42", "102"]
    assert agent_module.find_scenes(settings, wn_pl="PL", pora="noc").scenes == ["102"]
    assert agent_module.find_scenes(settings, wn_pl="WN").scenes == ["13A", "42"]


def test_find_scenes_needs_a_condition_and_reports_no_match(settings):
    assert agent_module.find_scenes(settings).scenes == []
    assert "co najmniej jeden warunek" in agent_module.find_scenes(settings, fraza=" ").text
    assert "Żadna scena" in agent_module.find_scenes(settings, fraza="smok").text


def test_find_scenes_long_list_has_only_numbers(settings, monkeypatch):
    monkeypatch.setattr(agent_module, "LISTING_LIMIT", 2)
    out = agent_module.find_scenes(settings, pora="DZIEŃ")
    assert "Sceny: 13A, 42, 87, 117, 117*" in out.text and "„" not in out.text


def test_search_docs_reports_scenes(settings):
    out = agent_module.search_docs_tool(settings, "pytanie", k=2)
    assert out.scenes == ["13A", "42"] and "Źródło: scenariusz" in out.text


def test_call_tool_survives_bad_arguments(settings):
    tools = agent_module.agent_tools(settings)
    _, out = agent_module._call_tool(tools, "get_scene", "{nie json")
    assert "nie jest JSON" in out.text
    _, out = agent_module._call_tool(tools, "brak", "{}")
    assert "Nieznane narzędzie" in out.text
    _, out = agent_module._call_tool(tools, "get_scene", "{}")  # brak wymaganego argumentu
    assert "Błąd narzędzia get_scene" in out.text
    args, out = agent_module._call_tool(tools, "get_scene", '{"numer": "42", "powod": "x"}')
    assert args == {"numer": "42"} and out.scenes == ["42"]  # zbędne pole pominięte


# --------------------------------------------------------------------------- pętla agenta


class FakeMessage(SimpleNamespace):
    def model_dump(self, exclude_none=True):
        return {"role": "assistant", "content": self.content, "tool_calls": []}


def fake_llm(script):
    """Atrapa klienta OpenAI: kolejne odpowiedzi to wywołania narzędzi (dict) albo tekst (str)."""
    replies = iter(script)

    def create(**kwargs):
        assert kwargs["tools"] == agent_module.TOOL_DEFINITIONS
        reply = next(replies)
        if isinstance(reply, str):
            message = FakeMessage(content=reply, tool_calls=None)
        else:
            calls = [
                SimpleNamespace(
                    id=f"c{i}", function=SimpleNamespace(name=name, arguments=json.dumps(args))
                )
                for i, (name, args) in enumerate(reply.items())
            ]
            message = FakeMessage(content=None, tool_calls=calls)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_agent_cites_only_scenes_it_has_seen(settings, monkeypatch):
    script = [
        {"find_scenes": {"fraza": "po naszej stronie"}},
        "W dwóch scenach: 42 i 102 (sceny 42, 102). Podobnie w scenie 87.",
    ]
    monkeypatch.setattr(agent_module, "llm_client", lambda s: fake_llm(script))
    steps = []
    result = agent_module.run_agent_full("W ilu scenach…?", settings, on_step=steps.append)
    assert result.seen_scenes == ["42", "102"]
    assert result.cited_scenes == ["42", "102"]  # 87 nie przyszła z narzędzi
    assert not result.refused and result.finished
    assert result.tool_calls == [{"name": "find_scenes", "fraza": "po naszej stronie"}]
    assert [s.kind for s in steps] == ["tool_call", "answer"]


def test_agent_refusal_and_step_limit(settings, monkeypatch):
    script = [{"get_scene": {"numer": "42"}}, "W dokumentach nie ma tej informacji (scena 42)."]
    monkeypatch.setattr(agent_module, "llm_client", lambda s: fake_llm(script))
    assert agent_module.run_agent_full("?", settings).refused

    loop = [{"get_scene": {"numer": "42"}}] * 3
    monkeypatch.setattr(agent_module, "llm_client", lambda s: fake_llm(loop))
    result = agent_module.run_agent_full("?", settings, max_steps=3)
    assert not result.finished and result.refused and len(result.tool_calls) == 3


# --------------------------------------------------------------------------- ewaluacja --agent


def test_evaluate_agent_mode(settings, monkeypatch, tmp_path):
    script = [{"get_scene": {"numer": "42"}}, "Filip mówi, że Bóg jest po ich stronie (scena 42)."]
    monkeypatch.setattr(agent_module, "llm_client", lambda s: fake_llm(script))
    item = GoldItem(
        id="q1",
        question="Co mówi Filip w scenie 42?",
        answer="Bóg jest po naszej stronie.",
        source_ids=["scenariusz#s42", "scenariusz#s102"],
        tags=["fakt_jedna_scena", "latwe", "fakt"],
    )
    results = evaluate([item], settings, ks=(1, 2), agent=True)
    row = results["rows"][0]
    assert row["citations"] == ["42"] and row["cited_sources"] == ["scenariusz#s42"]
    assert row["refusal_ok"] is True and row["citation_hit"] is True
    assert row["cited_recall"] == 0.5 and row["agent_recall"] == 0.5
    assert row["agent_steps"] == 1 and row["structured_mode"] == "agent"
    assert "recall@2" in row  # retrieval z .env liczony jak zwykle, do porównania
    assert results["summary"]["agent_recall"] == 0.5

    sheet = tmp_path / "ocena.csv"
    write_grading_sheet(results, sheet, top_k=2)
    assert ";42;" in sheet.read_text(encoding="utf-8-sig")  # znalezione_sceny = sceny agenta


def test_agent_experiment_label(settings):
    index = {"chunking": {"prepared": 6}, "embed_model": {"test-model": 6}, "points": 6}
    exp = describe_experiment(
        settings, index, "eval/pytania.jsonl", "dev", generate=True, agent=True
    )
    assert exp["prompt"] == "agent" and exp["agent"].startswith("search_docs")
    assert experiment_label(exp, "eval/pytania.jsonl").endswith("_agent")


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
            Chunk(
                f"Scena {scena} | PL. POD KOŚCIOŁEM. DZIEŃ | scenariusz, s. {50 + i}\n{text}",
                {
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
    out = agent_module.find_scenes(settings, fraza="wyją jak wilki")
    assert out.scenes == ["67", "47"]  # najpierw dokładne, potem dodatkowe
    assert "Liczba scen z dokładną frazą: 1" in out.text
    assert "Dodatkowo, dopasowanie po rdzeniach (wilk)" in out.text
    assert "wyć jak wilk" in out.text  # fragment wokół dopasowanego rdzenia, nie początek sceny


def test_find_scenes_single_word_phrase_gets_no_extras(settings):
    _add_scenes(settings, WILKI)
    out = agent_module.find_scenes(settings, fraza="wilki")
    assert out.scenes == ["67"] and "Dodatkowo" not in out.text


def test_find_scenes_no_extras_when_nothing_else_matches_a_stem(settings):
    out = agent_module.find_scenes(settings, fraza="po naszej stronie")
    assert out.scenes == ["42", "102"] and "Dodatkowo" not in out.text


def test_find_scenes_long_extras_list_has_only_numbers(settings, monkeypatch):
    _add_scenes(settings, WILKI)
    monkeypatch.setattr(agent_module, "EXTRA_LIMIT", 0)
    out = agent_module.find_scenes(settings, fraza="wyją jak wilki")
    assert "Sceny: 47" in out.text and "wyć jak wilk" not in out.text
