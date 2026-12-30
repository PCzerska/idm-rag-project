"""Konfiguracja projektu wczytywana z pliku `.env` i zmiennych środowiskowych.

Cała konfiguracja jest w jednym miejscu, żeby było jasne, co można zmienić bez dotykania kodu.
Przełączenie z lokalnej Ollamy na Gemini API to wyłącznie zmiana `.env`
(obie usługi mają API zgodne z OpenAI).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlparse

from dotenv import load_dotenv

STRUCTURED_OUTPUT_MODES = ("auto", "native", "prompt")
SCENE_FILTER_MODES = ("off", "pin", "only")
RETRIEVAL_MODES = ("vector", "hybrid")
RERANK_MODES = ("off", "cross")
QUERY_REWRITE_MODES = ("off", "rewrite", "hyde")
SCENE_COUNT_MODES = ("off", "meta")
LIST_MODES = ("off", "per_scene")
GRAPH_ANSWER_MODES = ("off", "lists", "expand")
GRAPH_EVENT_MODES = ("off", "fuse")
EVENT_RERANK_MODES = ("off", "prefix")
CONTEXT_ORDERS = ("rank", "scene")
REFUSAL_RETRY_MODES = ("off", "top")
SPLIT_QUESTION_MODES = ("off", "llm")
AGENT_HINT_MODES = ("off", "on")
# = generate.PROMPT_VARIANTS
PROMPT_VARIANTS = ("base", "detail", "premise", "partial", "strict", "notes")


def _prompt_variant() -> str:
    """Wariant promptu: `RAG_PROMPT`, a bez niego `PROMPT`.

    W `cmd` na Windowsie `PROMPT` to systemowa zmienna wyglądu znaku zachęty (np. `$P$G`), więc
    wartość z `$` pomijamy (tak samo jak brak zmiennej). Na Windowsie: `set RAG_PROMPT=premise`.
    """
    value = _env("RAG_PROMPT", "") or _env("PROMPT", "base")
    return "base" if "$" in value else value


def _env(name: str, default: str) -> str:
    """Zwraca zmienną środowiskową albo wartość domyślną (pusty string traktujemy jak brak)."""
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    """Wszystkie ustawienia projektu. Nazwy pól odpowiadają zmiennym w `.env`."""

    # --- LLM (chat completions) ---
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    # "none" wyłącza tryb thinking w qwen3.5 (w Ollamie: ~100x krótszy czas odpowiedzi).
    # Pusty string = nie wysyłaj parametru (np. gdy provider go nie obsługuje).
    llm_reasoning_effort: str
    llm_temperature: float

    # --- Embedding ---
    embed_base_url: str
    embed_api_key: str
    embed_model: str
    # Instrukcja doklejana do zapytań (nie do dokumentów) – qwen3-embedding jest trenowany
    # asymetrycznie. Pusty string = brak instrukcji (np. dla modeli Gemini).
    embed_query_instruction: str

    # --- Dane ---
    data_dir: str

    # --- Vector store ---
    qdrant_url: str
    collection: str

    # --- RAG ---
    top_k: int
    structured_output: str
    # Filtr po numerze sceny z pytania (rag/scenes.py): off | pin | only. Domyślnie wyłączony.
    scene_filter: str = "off"
    # Wyszukiwanie: vector (dense) albo hybrid (dense + BM25, fuzja RRF – rag/hybrid.py).
    retrieval: str = "vector"
    # Reranking cross-encoderem (rag/rerank.py): off | cross. Model lokalnie przez fastembed.
    rerank: str = "off"
    rerank_model: str = "BAAI/bge-reranker-v2-m3-int8"
    # Ilu kandydatów z retrievalu dostaje reranker (wynik i tak przycinamy do top-k).
    rerank_candidates: int = 20
    # Wariant promptu generacji (rag/generate.py): base (starter) | detail | premise | partial
    # (jedna dodatkowa zasada) | strict (wszystkie trzy) | notes (premise + notatki do fragmentów).
    prompt: str = "base"
    # Przepisanie pytania przez LLM przed retrievalem (rag/query_rewrite.py): off | rewrite | hyde.
    query_rewrite: str = "off"
    # Pytania „ile scen…” o nagłówki (rag/scene_count.py): off | meta (liczy kod, bez LLM).
    scene_count: str = "off"
    # Pytania o listę / liczbę scen (rag/scene_list.py): off | per_scene (model ocenia każdą
    # scenę osobno, listę i liczbę składa kod) na `list_candidates` kandydatach z retrievalu.
    list_mode: str = "off"
    list_candidates: int = 10
    # Odpowiedzi z grafu scenariusza (rag/graph_answers.py): off | lists (pytania „w których /
    # w ilu scenach jest X” – listę składa kod z grafu) | expand (lists + sceny z grafu jako
    # kontekst pytań o przebieg: „prześledź…”, „w których scenach … i co się dzieje”).
    graph_answers: str = "off"
    # Retrieval po zdarzeniach z grafu (rag/event_search.py): off | fuse – sceny `event_top`
    # zdarzeń najbardziej podobnych do pytania dołączane do kandydatów przed rerankingiem.
    graph_events: str = "off"
    event_top: int = 5
    # Opis zdarzeń dla cross-encodera (rag/event_search.py): off | prefix – przed tekstem sceny
    # dopisujemy opisy dopasowanych zdarzeń (tylko do scoringu; model dostaje sam tekst sceny).
    event_rerank: str = "off"
    # Kolejność fragmentów w kontekście (rag/generate.py): rank (ranking) | scene (kolejność scen
    # w scenariuszu – pytania „za pierwszym razem…”, śledzenie przedmiotu).
    context_order: str = "rank"
    # Druga próba po odmowie (rag/generate.py): off | top – gdy model odmówił, a najlepsza scena ma
    # wynik cross-encodera >= `refusal_retry_min_score`, pytamy jeszcze raz tylko z
    # `refusal_retry_hits` najlepszymi scenami. Próg dotyczy wyniku cross-encodera (RERANK=cross).
    refusal_retry: str = "off"
    refusal_retry_min_score: float = 1.0
    refusal_retry_hits: int = 2
    # Pytania dwuczęściowe (rag/decompose.py): off | llm – LLM rozbija pytanie na podpytania,
    # każde ma własny retrieval, a odpowiedź na całe pytanie powstaje ze wspólnego kontekstu.
    split_questions: str = "off"
    # Podpowiedzi w narzędziach agenta (rag/agent.py, rag/scene_tools.py): off | on – przy pustym
    # albo bardzo długim wyniku `find_scenes`, przy powtórzonym `get_scene` i w prompcie agenta.
    agent_hints: str = "off"
    # Model sędziego w metrykach Ragas (rag/judge.py). Pusty string = LLM_MODEL.
    judge_model: str = ""

    def validate(self) -> None:
        """Sprawdza wartości, które łatwo wpisać błędnie, i rzuca czytelny błąd."""
        if self.structured_output not in STRUCTURED_OUTPUT_MODES:
            raise ValueError(
                f"STRUCTURED_OUTPUT={self.structured_output!r}; dozwolone: {STRUCTURED_OUTPUT_MODES}"
            )
        if self.scene_filter not in SCENE_FILTER_MODES:
            raise ValueError(f"SCENE_FILTER={self.scene_filter!r}; dozwolone: {SCENE_FILTER_MODES}")
        if self.retrieval not in RETRIEVAL_MODES:
            raise ValueError(f"RETRIEVAL={self.retrieval!r}; dozwolone: {RETRIEVAL_MODES}")
        if self.rerank not in RERANK_MODES:
            raise ValueError(f"RERANK={self.rerank!r}; dozwolone: {RERANK_MODES}")
        if self.prompt not in PROMPT_VARIANTS:
            raise ValueError(f"PROMPT={self.prompt!r}; dozwolone: {PROMPT_VARIANTS}")
        if self.query_rewrite not in QUERY_REWRITE_MODES:
            raise ValueError(
                f"QUERY_REWRITE={self.query_rewrite!r}; dozwolone: {QUERY_REWRITE_MODES}"
            )
        if self.scene_count not in SCENE_COUNT_MODES:
            raise ValueError(f"SCENE_COUNT={self.scene_count!r}; dozwolone: {SCENE_COUNT_MODES}")
        if self.list_mode not in LIST_MODES:
            raise ValueError(f"LIST_MODE={self.list_mode!r}; dozwolone: {LIST_MODES}")
        if self.graph_answers not in GRAPH_ANSWER_MODES:
            raise ValueError(
                f"GRAPH_ANSWERS={self.graph_answers!r}; dozwolone: {GRAPH_ANSWER_MODES}"
            )
        if self.graph_events not in GRAPH_EVENT_MODES:
            raise ValueError(f"GRAPH_EVENTS={self.graph_events!r}; dozwolone: {GRAPH_EVENT_MODES}")
        if self.event_top < 1:
            raise ValueError("EVENT_TOP musi być dodatnie (np. 5)")
        if self.event_rerank not in EVENT_RERANK_MODES:
            raise ValueError(f"EVENT_RERANK={self.event_rerank!r}; dozwolone: {EVENT_RERANK_MODES}")
        if self.event_rerank != "off" and (self.graph_events == "off" or self.rerank == "off"):
            raise ValueError(
                "EVENT_RERANK=prefix działa tylko z GRAPH_EVENTS=fuse i RERANK=cross "
                "(opis zdarzenia czyta cross-encoder). Włącz oba albo ustaw EVENT_RERANK=off."
            )
        if self.list_candidates < 1:
            raise ValueError("LIST_CANDIDATES musi być dodatnie (np. 10)")
        if self.context_order not in CONTEXT_ORDERS:
            raise ValueError(f"CONTEXT_ORDER={self.context_order!r}; dozwolone: {CONTEXT_ORDERS}")
        if self.refusal_retry not in REFUSAL_RETRY_MODES:
            raise ValueError(
                f"REFUSAL_RETRY={self.refusal_retry!r}; dozwolone: {REFUSAL_RETRY_MODES}"
            )
        if self.refusal_retry_hits < 1:
            raise ValueError("REFUSAL_RETRY_HITS musi być dodatnie (np. 2)")
        if self.split_questions not in SPLIT_QUESTION_MODES:
            raise ValueError(
                f"SPLIT_QUESTIONS={self.split_questions!r}; dozwolone: {SPLIT_QUESTION_MODES}"
            )
        if self.agent_hints not in AGENT_HINT_MODES:
            raise ValueError(f"AGENT_HINTS={self.agent_hints!r}; dozwolone: {AGENT_HINT_MODES}")
        if self.rerank_candidates < 1:
            raise ValueError("RERANK_CANDIDATES musi być dodatnie (np. 20)")

    @property
    def is_local_ollama(self) -> bool:
        """Czy LLM działa lokalnie (wtedy `make check` sprawdza też Ollamę i pobrane modele)."""
        host = urlparse(self.llm_base_url).hostname
        return host in ("localhost", "127.0.0.1")


def load_settings(env_file: str | None = ".env") -> Settings:
    """Wczytuje `.env` (jeśli istnieje) i buduje obiekt `Settings`.

    Zmienne ustawione w powłoce mają pierwszeństwo przed `.env`
    (np. `LLM_MODEL=qwen3.5:9b make ask Q="..."`).
    """
    if env_file:
        load_dotenv(env_file, override=False)

    llm_base_url = _env("LLM_BASE_URL", "http://localhost:11434/v1")
    llm_api_key = _env("LLM_API_KEY", "ollama")
    settings = Settings(
        llm_base_url=llm_base_url,
        llm_api_key=llm_api_key,
        llm_model=_env("LLM_MODEL", "qwen3.5:4b"),
        llm_reasoning_effort=os.getenv("LLM_REASONING_EFFORT", "none"),
        llm_temperature=float(_env("LLM_TEMPERATURE", "0")),
        embed_base_url=_env("EMBED_BASE_URL", llm_base_url),
        embed_api_key=_env("EMBED_API_KEY", llm_api_key),
        embed_model=_env("EMBED_MODEL", "qwen3-embedding:0.6b"),
        embed_query_instruction=os.getenv(
            "EMBED_QUERY_INSTRUCTION",
            "Given a question, retrieve passages from the documents that answer it",
        ),
        data_dir=_env("DATA_DIR", "data"),
        qdrant_url=_env("QDRANT_URL", "http://localhost:6333"),
        collection=_env("COLLECTION", "docs"),
        top_k=int(_env("TOP_K", "5")),
        structured_output=_env("STRUCTURED_OUTPUT", "auto"),
        scene_filter=_env("SCENE_FILTER", "off"),
        retrieval=_env("RETRIEVAL", "vector"),
        rerank=_env("RERANK", "off"),
        rerank_model=_env("RERANK_MODEL", "BAAI/bge-reranker-v2-m3-int8"),
        rerank_candidates=int(_env("RERANK_CANDIDATES", "20")),
        prompt=_prompt_variant(),
        query_rewrite=_env("QUERY_REWRITE", "off"),
        scene_count=_env("SCENE_COUNT", "off"),
        list_mode=_env("LIST_MODE", "off"),
        list_candidates=int(_env("LIST_CANDIDATES", "10")),
        graph_answers=_env("GRAPH_ANSWERS", "off"),
        graph_events=_env("GRAPH_EVENTS", "off"),
        event_top=int(_env("EVENT_TOP", "5")),
        event_rerank=_env("EVENT_RERANK", "off"),
        context_order=_env("CONTEXT_ORDER", "rank"),
        refusal_retry=_env("REFUSAL_RETRY", "off"),
        refusal_retry_min_score=float(_env("REFUSAL_RETRY_MIN_SCORE", "1.0")),
        refusal_retry_hits=int(_env("REFUSAL_RETRY_HITS", "2")),
        split_questions=_env("SPLIT_QUESTIONS", "off"),
        agent_hints=_env("AGENT_HINTS", "off"),
        judge_model=_env("JUDGE_MODEL", ""),
    )
    settings.validate()
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Ustawienia wczytane raz na proces (wygodne w CLI)."""
    return load_settings()
