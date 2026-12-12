import pytest

from rag.config import load_settings


def test_defaults(monkeypatch):
    for var in ("LLM_MODEL", "EMBED_BASE_URL", "LLM_BASE_URL", "STRUCTURED_OUTPUT"):
        monkeypatch.delenv(var, raising=False)
    s = load_settings(env_file=None)
    assert s.llm_model == "qwen3.5:4b"
    assert s.embed_base_url == s.llm_base_url  # embeddingi domyślnie z tego samego serwera
    assert s.is_local_ollama


def test_invalid_structured_mode(monkeypatch):
    monkeypatch.setenv("STRUCTURED_OUTPUT", "magic")
    with pytest.raises(ValueError, match="STRUCTURED_OUTPUT"):
        load_settings(env_file=None)


def test_prompt_variant(monkeypatch):
    monkeypatch.delenv("RAG_PROMPT", raising=False)
    monkeypatch.delenv("PROMPT", raising=False)
    assert load_settings(env_file=None).prompt == "base"  # E1–E4 liczone na prompcie startera
    monkeypatch.setenv("PROMPT", "mocny")
    with pytest.raises(ValueError, match="PROMPT"):
        load_settings(env_file=None)


def test_prompt_variant_windows_cmd(monkeypatch):
    monkeypatch.delenv("RAG_PROMPT", raising=False)
    monkeypatch.setenv("PROMPT", "$P$G")  # znak zachęty cmd na Windowsie, nie wariant promptu
    assert load_settings(env_file=None).prompt == "base"
    monkeypatch.setenv("RAG_PROMPT", "premise")  # RAG_PROMPT ma pierwszeństwo
    assert load_settings(env_file=None).prompt == "premise"
