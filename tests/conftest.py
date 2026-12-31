"""Wspólna konfiguracja testów: ustawienia z powłoki nie mogą zmieniać wyników."""

from dataclasses import fields

import pytest

from rag.config import Settings


@pytest.fixture(autouse=True)
def _clean_settings_env(monkeypatch):
    """Usuwa z otoczenia wszystkie zmienne odpowiadające polom `Settings`."""
    for field in fields(Settings):
        monkeypatch.delenv(field.name.upper(), raising=False)
    monkeypatch.delenv("RAG_PROMPT", raising=False)  # zamiennik PROMPT na Windowsie (config.py)
