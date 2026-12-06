"""Query rewriting: LLM przepisuje pytanie przed retrievalem (`QUERY_REWRITE`).

Dlaczego: pytania bywają potoczne („w czym uwalił się Mały Kurczak, jak wcinał ciacho”), a scenariusz
mówi innymi słowami („ciasto”, „brudzi się”). Embedding i BM25 potocznego pytania słabo trafiają.

Warianty (szkielet `rewrite_query` ze startera):
- `rewrite` – LLM zamienia pytanie na jedno zwięzłe zapytanie w języku dokumentów (bez
  grzeczności, z synonimami ze scenariusza). Używane do embeddingu i do BM25.
- `hyde` (Hypothetical Document Embeddings) – LLM pisze krótki, hipotetyczny fragment scenariusza
  odpowiadający na pytanie; embedding liczymy z NIEGO, jak z dokumentu (bez instrukcji zapytania).
  BM25 dostaje oryginalne pytanie: zmyślony fragment ma zmyślone szczegóły, a słowa kluczowe
  (imiona, przedmioty) są w pytaniu.

Oryginalne pytanie zostaje do: filtra scen (`SCENE_FILTER` – numer sceny z pytania), rerankingu
(cross-encoder ocenia trafność względem pytania użytkownika) i generacji odpowiedzi.

Koszt: jedno dodatkowe wywołanie LLM na pytanie. Wynik jest cache'owany w procesie (eval wywołuje
retrieval dwa razy na pytanie). Gdy LLM zawiedzie albo zwróci pusty tekst – używamy oryginału
(retrieval nie może przestać działać przez pomocniczy krok).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from functools import lru_cache

from openai import OpenAIError

from rag.config import Settings
from rag.llm import chat_kwargs, llm_client

log = logging.getLogger(__name__)

MAX_CHARS = 600  # zabezpieczenie przed rozgadanym modelem (zapytanie, nie esej)

# Przykład w prompcie jest celowo spoza złotego zbioru (eval/pytania_ministranci.jsonl).
REWRITE_PROMPT = """Zamieniasz pytanie użytkownika na krótkie zapytanie do wyszukiwarki w scenariuszu filmu.
Zasady:
- Zwróć jedną linię: 3–12 słów kluczowych, bez komentarza i bez cudzysłowów.
- Zachowaj imiona, nazwy miejsc i przedmioty z pytania.
- Słowa potoczne i slang zamień na zwykłe słowa; możesz dopisać 2–3 synonimy.
- Nie dopisuj numerów scen ani słów, których nie ma w pytaniu i które nie są synonimami.
- Nie odpowiadaj na pytanie.
Przykład:
Pytanie: czemu ta babka z kiosku tak się wydziera na chłopaków?
Zapytanie: kioskarka krzyczy na chłopców kłótnia powód
"""

HYDE_PROMPT = """Piszesz krótki fragment scenariusza filmowego (opis akcji i ewentualnie dialog),
który mógłby zawierać odpowiedź na pytanie użytkownika.
Zasady:
- 2–4 zdania po polsku, styl scenariusza; imiona postaci WIELKIMI LITERAMI.
- Użyj imion, miejsc i przedmiotów z pytania. Nie dodawaj numeru sceny ani komentarza.
- Zwróć tylko fragment.
"""

PROMPTS = {"rewrite": REWRITE_PROMPT, "hyde": HYDE_PROMPT}


@dataclass(frozen=True)
class SearchQuery:
    """Teksty do wyszukiwania wyprowadzone z pytania.

    `dense` – tekst do embeddingu; `sparse` – tekst do BM25; `is_passage` – embedding liczymy jak
    dla dokumentu (HyDE), bez instrukcji zapytania.
    """

    dense: str
    sparse: str
    is_passage: bool = False


def clean_output(text: str, mode: str) -> str:
    """Porządkuje odpowiedź modelu: `rewrite` – pierwsza niepusta linia bez cudzysłowów i etykiet."""
    text = text.strip()
    if mode == "rewrite":
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        text = lines[0] if lines else ""
        text = re.sub(r"^(?:zapytanie|query)\s*:\s*", "", text, flags=re.IGNORECASE)
        text = text.strip("\"'„”“` ")
    return text[:MAX_CHARS].strip()


@lru_cache(maxsize=1024)
def rewrite_query(query: str, settings: Settings) -> str:
    """Tekst od LLM dla wariantu `settings.query_rewrite` (`rewrite`/`hyde`); oryginał przy błędzie."""
    mode = settings.query_rewrite
    messages = [
        {"role": "system", "content": PROMPTS[mode]},
        {"role": "user", "content": f"Pytanie: {query}"},
    ]
    try:
        response = llm_client(settings).chat.completions.create(
            messages=messages, **chat_kwargs(settings)
        )
        text = clean_output(response.choices[0].message.content or "", mode)
    except OpenAIError as err:
        log.warning("query rewriting nie zadziałał (%s) – szukam oryginalnym pytaniem", err)
        return query
    log.debug("query rewriting (%s): %r → %r", mode, query, text)
    return text or query


def search_query(query: str, settings: Settings) -> SearchQuery:
    """Co trafia do embeddingu i do BM25 – zależnie od `QUERY_REWRITE` (off | rewrite | hyde)."""
    if settings.query_rewrite == "rewrite":
        rewritten = rewrite_query(query, settings)
        return SearchQuery(dense=rewritten, sparse=rewritten)
    if settings.query_rewrite == "hyde":
        passage = rewrite_query(query, settings)
        return SearchQuery(dense=passage, sparse=query, is_passage=passage != query)
    return SearchQuery(dense=query, sparse=query)
