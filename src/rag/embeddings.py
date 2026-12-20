"""Embeddingi dokumentów i zapytań (model: `llm.embedding_model`).

Embedding zapytania i dokumentu liczymy INACZEJ: modele takie jak qwen3-embedding są trenowane
asymetrycznie – zapytanie dostaje instrukcję opisującą zadanie, dokument nie. Pominięcie
instrukcji zwykle obniża jakość retrievalu o kilka punktów procentowych.
"""

from __future__ import annotations

from rag.config import Settings
from rag.llm import embedding_model


def embed_documents(texts: list[str], settings: Settings) -> list[list[float]]:
    """Embeddingi dokumentów (chunków)."""
    return embedding_model(settings).embed_documents(texts)


def format_query(query: str, instruction: str) -> str:
    """Format zapytania zalecany dla qwen3-embedding: `Instruct: ...\\nQuery: ...`."""
    if not instruction:
        return query
    return f"Instruct: {instruction}\nQuery: {query}"


def embed_query(query: str, settings: Settings) -> list[float]:
    """Embedding pojedynczego zapytania (z instrukcją, jeśli skonfigurowana)."""
    text = format_query(query, settings.embed_query_instruction)
    return embedding_model(settings).embed_query(text)
