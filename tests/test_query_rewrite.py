"""Testy query rewriting (query_rewrite.py) na atrapie klienta LLM – bez sieci i bez Ollamy."""

import uuid
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError

from rag import query_rewrite as qr
from rag import retrieve as retrieve_module
from rag.chunking import Chunk
from rag.config import load_settings
from rag.retrieve import retrieve
from rag.store import ensure_collection, get_client, upsert_chunks


class FakeLLM:
    """Atrapa `llm_client`: zwraca stałą odpowiedź i zapamiętuje wiadomości."""

    def __init__(self, reply: str | None = None, error: Exception | None = None):
        self.reply, self.error, self.calls = reply, error, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, messages, **kwargs):
        self.calls.append(messages)
        if self.error:
            raise self.error
        msg = SimpleNamespace(content=self.reply)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


@pytest.fixture(autouse=True)
def clear_cache():
    qr.rewrite_query.cache_clear()
    yield
    qr.rewrite_query.cache_clear()


def use_llm(monkeypatch, fake: FakeLLM) -> FakeLLM:
    monkeypatch.setattr(qr, "llm_client", lambda settings: fake)
    return fake


def cfg(mode: str):
    return replace(load_settings(env_file=None), query_rewrite=mode)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Zapytanie: Mały Kurczak ciasto worek na głowie", "Mały Kurczak ciasto worek na głowie"),
        ("„Filip pies Staruszek”\n\nWyjaśnienie: …", "Filip pies Staruszek"),
        ("  \n Gucci sejf pieniądze \n", "Gucci sejf pieniądze"),
        ("", ""),
    ],
)
def test_clean_output_rewrite(raw, expected):
    assert qr.clean_output(raw, "rewrite") == expected


def test_clean_output_hyde_keeps_lines_and_caps_length():
    assert (
        qr.clean_output("FILIP wchodzi.\nGUCCI: Cześć.", "hyde") == "FILIP wchodzi.\nGUCCI: Cześć."
    )
    assert len(qr.clean_output("x" * 5000, "hyde")) == qr.MAX_CHARS


def test_off_does_not_call_llm(monkeypatch):
    fake = use_llm(monkeypatch, FakeLLM("nie powinno być użyte"))
    assert qr.search_query("pytanie", cfg("off")) == qr.SearchQuery("pytanie", "pytanie")
    assert fake.calls == []


def test_rewrite_used_for_dense_and_bm25(monkeypatch):
    fake = use_llm(monkeypatch, FakeLLM("Mały Kurczak ciasto worek"))
    sq = qr.search_query("w czym uwalił się Mały Kurczak?", cfg("rewrite"))
    assert sq == qr.SearchQuery("Mały Kurczak ciasto worek", "Mały Kurczak ciasto worek")
    assert fake.calls[0][0]["content"] == qr.REWRITE_PROMPT
    assert "w czym uwalił się Mały Kurczak?" in fake.calls[0][1]["content"]


def test_hyde_passage_for_dense_question_for_bm25(monkeypatch):
    use_llm(monkeypatch, FakeLLM("MAŁY KURCZAK brudzi się ciastem."))
    sq = qr.search_query("w czym uwalił się Mały Kurczak?", cfg("hyde"))
    assert sq.dense == "MAŁY KURCZAK brudzi się ciastem."
    assert sq.sparse == "w czym uwalił się Mały Kurczak?"
    assert sq.is_passage


def test_llm_error_falls_back_to_question(monkeypatch):
    error = APIConnectionError(request=httpx.Request("POST", "http://localhost"))
    use_llm(monkeypatch, FakeLLM(error=error))
    sq = qr.search_query("pytanie", cfg("hyde"))
    assert sq == qr.SearchQuery("pytanie", "pytanie", is_passage=False)


def test_empty_reply_falls_back_to_question(monkeypatch):
    use_llm(monkeypatch, FakeLLM(""))
    assert qr.rewrite_query("pytanie", cfg("rewrite")) == "pytanie"


def test_result_is_cached(monkeypatch):
    fake = use_llm(monkeypatch, FakeLLM("zapytanie"))
    settings = cfg("rewrite")
    qr.rewrite_query("pytanie", settings)
    qr.rewrite_query("pytanie", settings)
    assert len(fake.calls) == 1  # eval robi retrieval dwa razy na pytanie


def test_config_rejects_unknown_mode():
    with pytest.raises(ValueError, match="QUERY_REWRITE"):
        cfg("multi").validate()


# --------------------------------------------------------------- retrieve() z Qdrantem :memory:

VECTORS = {"1": [1.0, 0.0, 0.0, 0.0], "2": [0.0, 1.0, 0.0, 0.0], "3": [0.0, 0.0, 1.0, 0.0]}


@pytest.fixture
def collection_settings(monkeypatch):
    name = f"test_{uuid.uuid4().hex[:8]}"
    settings = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection=name,
        top_k=1,
        embed_model="test-model",
    )
    client = get_client(settings.qdrant_url)
    ensure_collection(client, name, dim=4)
    chunks = [
        Chunk(
            f"Scena {scena}",
            {
                "source": "scenariusz",
                "chunking": "prepared",
                "chunk_index": f"scenariusz-{scena}",
                "scena": scena,
                "source_ids": [f"scenariusz#s{scena}"],
            },
        )
        for scena in VECTORS
    ]
    upsert_chunks(client, name, chunks, list(VECTORS.values()), "test-model")
    # atrapa embeddingów: tekst → wektor sceny o numerze z tekstu (zapytanie) albo sceny 3 (dokument)
    monkeypatch.setattr(
        retrieve_module, "embed_query", lambda q, s: VECTORS["2" if "dwa" in q else "1"]
    )
    monkeypatch.setattr(retrieve_module, "embed_documents", lambda texts, s: [VECTORS["3"]])
    return settings


def test_retrieve_embeds_rewritten_query(monkeypatch, collection_settings):
    use_llm(monkeypatch, FakeLLM("dwa"))
    assert retrieve("jeden", collection_settings)[0].metadata["scena"] == "1"  # QUERY_REWRITE=off
    settings = replace(collection_settings, query_rewrite="rewrite")
    assert retrieve("jeden", settings)[0].metadata["scena"] == "2"


def test_retrieve_hyde_embeds_passage_as_document(monkeypatch, collection_settings):
    use_llm(monkeypatch, FakeLLM("FILIP coś robi."))
    settings = replace(collection_settings, query_rewrite="hyde")
    assert retrieve("jeden", settings)[0].metadata["scena"] == "3"


def test_retrieve_scene_pin_uses_original_question(monkeypatch, collection_settings):
    use_llm(monkeypatch, FakeLLM("dwa"))  # przepisane zapytanie gubi numer sceny
    settings = replace(collection_settings, query_rewrite="rewrite", scene_filter="pin")
    assert retrieve("co jest w scenie 3?", settings)[0].metadata["scena"] == "3"
