"""Testy konfiguracji modeli LangChain (llm.py) i formatu zapytań (embeddings.py) – bez sieci."""

from dataclasses import replace

import pytest

from rag import embeddings
from rag.config import load_settings
from rag.llm import chat_model, embedding_model


@pytest.fixture
def settings():
    return replace(load_settings(env_file=None), llm_model="m", llm_reasoning_effort="none")


def test_chat_model_sends_reasoning_effort_only_when_set(settings):
    assert chat_model(settings).reasoning_effort == "none"
    assert chat_model(replace(settings, llm_reasoning_effort="")).reasoning_effort is None


def test_embeddings_send_text_not_token_ids(settings):
    """Ollama nie rozumie tokenów OpenAI, które LangChain wysyła domyślnie."""
    assert embedding_model(settings).check_embedding_ctx_length is False


def test_only_query_gets_instruction(settings, monkeypatch):
    class Fake:
        def embed_query(self, text):
            return text

        def embed_documents(self, texts):
            return texts

    monkeypatch.setattr(embeddings, "embedding_model", lambda s: Fake())
    cfg = replace(settings, embed_query_instruction="Znajdź scenę")
    assert embeddings.embed_query("Lwów?", cfg) == "Instruct: Znajdź scenę\nQuery: Lwów?"
    assert embeddings.embed_query("Lwów?", replace(cfg, embed_query_instruction="")) == "Lwów?"
    assert embeddings.embed_documents(["Scena 1"], cfg) == ["Scena 1"]


def test_max_tokens_uses_parameter_respected_by_ollama(settings):
    assert chat_model(settings, max_tokens=100).extra_body == {"max_tokens": 100}
    assert chat_model(settings).extra_body is None
