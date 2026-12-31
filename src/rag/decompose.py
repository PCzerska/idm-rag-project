"""Pytania dwuczęściowe: osobny retrieval dla każdej części (`SPLIT_QUESTIONS=llm`).

Pytanie „W których scenach pojawia się stuła i co się z nią dzieje?” ma dwie części, a jeden
retrieval top-5 trafia zwykle tylko w jedną z nich (`kilka_zrodel`, `ciaglosc_przedmiotu`).
Dlatego:

1. kod rozpoznaje pytanie z drugą częścią (`scene_list.has_second_part`: „…i co / kto / jak…”
   albo dwa znaki „?”) – inne pytania nie kosztują dodatkowego wywołania LLM,
2. LLM rozbija je na 2–3 samodzielne podpytania (`SubQuestions`, każde z podmiotem, bez „on”, „to”),
3. retrieval osobno dla całego pytania i dla każdego podpytania (podpytanie z zaimkiem – „Co się
   z nią dzieje?” – mały model zostawia mimo instrukcji – szukamy razem z poprzednim podpytaniem),
4. wyniki łączymy na zmianę (po jednym z każdej listy, bez powtórzeń) – do `SPLIT_MAX_HITS`.

Odpowiedź generuje zwykła ścieżka (`generate.py`) na ORYGINALNE pytanie, ze wspólnym kontekstem.
Gdy rozbicie się nie uda (mniej niż 2 podpytania, zepsuty JSON), zostaje zwykły retrieval.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

from rag.config import Settings
from rag.llm import chat_model
from rag.retrieve import Hit, retrieve
from rag.scene_list import has_second_part
from rag.structured import StructuredOutputError, complete_structured

log = logging.getLogger(__name__)

MAX_PARTS = 3  # więcej podpytań = dłuższy czas i za długi kontekst dla modelu 4b
SPLIT_MAX_HITS = 8  # wspólny kontekst: więcej niż top-k = 5, ale nadal mieści się w oknie modelu
SPLIT_MAX_TOKENS = 256

SYSTEM_PROMPT = """Rozbijasz pytanie o scenariusz filmu na 2–3 krótsze, SAMODZIELNE podpytania.
- Każde podpytanie dotyczy jednej części pytania i musi być zrozumiałe bez reszty: powtórz
  podmiot (np. „Co dzieje się ze stułą?”, a nie „Co się z nią dzieje?”).
- Nie dodawaj nic, czego nie ma w pytaniu, i nie odpowiadaj na nie.
Przykład: „W których scenach pojawia się stuła i co się z nią dzieje?” →
["W których scenach pojawia się stuła?", "Co dzieje się ze stułą?"]
"""


class SubQuestions(BaseModel):
    """Podpytania, na które model rozbił pytanie."""

    pytania: list[str] = Field(description="2–3 samodzielne podpytania.")

    @field_validator("pytania", mode="before")
    @classmethod
    def repair_list(cls, value: Any) -> Any:
        """Małe modele zwracają też jeden tekst (linie albo „?” jako separator)."""
        if isinstance(value, str):
            value = re.split(r"\n|(?<=\?)\s+", value)
        if isinstance(value, list):
            return [str(q).strip(" -•\t") for q in value if str(q).strip(" -•\t")]
        return value


def build_messages(question: str) -> list[dict[str, str]]:
    """Wiadomości dla rozbicia pytania."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Pytanie: {question}"},
    ]


def split_question(question: str, settings: Settings) -> list[str]:
    """Podpytania od LLM (najwyżej `MAX_PARTS`, bez powtórzeń pytania); [] gdy rozbicie się nie uda."""
    llm = chat_model(settings, max_tokens=SPLIT_MAX_TOKENS)
    try:
        parts, _ = complete_structured(llm, settings, build_messages(question), SubQuestions)
    except StructuredOutputError as err:
        log.warning("Nie udało się rozbić pytania (%s) – zwykły retrieval", err)
        return []
    unique = [q for q in dict.fromkeys(parts.pytania) if q.strip() != question.strip()]
    return unique[:MAX_PARTS]


# Zaimki odsyłające do poprzedniej części pytania („z nią”, „on”, „je”, „tego”).
_PRONOUN = re.compile(
    r"\b(?:on[aoi]?|nim|nią|niej|nich|niego|niemu|nimi|je|jej|jego|ich|tego|tym|tej|ten|ta|to)\b",
    re.IGNORECASE,
)


def search_queries(parts: list[str]) -> list[str]:
    """Zapytania do retrievalu: podpytanie z zaimkiem łączymy z poprzednim podpytaniem."""
    return [
        f"{parts[i - 1]} {part}" if i and _PRONOUN.search(part) else part
        for i, part in enumerate(parts)
    ]


def _key(hit: Hit) -> tuple[str, ...]:
    """Tożsamość chunka: źródła (scena), a bez nich – tekst."""
    return tuple(hit.source_ids) or (hit.text,)


def merge_hits(groups: list[list[Hit]], limit: int) -> list[Hit]:
    """Łączy listy wyników na zmianę (1. z każdej listy, potem 2. …), bez powtórzeń, do `limit`."""
    merged: dict[tuple[str, ...], Hit] = {}
    for rank in range(max((len(g) for g in groups), default=0)):
        for group in groups:
            if rank < len(group):
                merged.setdefault(_key(group[rank]), group[rank])
            if len(merged) >= limit:
                return list(merged.values())
    return list(merged.values())


def retrieve_parts(
    question: str,
    settings: Settings,
    k: int | None = None,
    collection: str | None = None,
    filters: dict[str, Any] | None = None,
) -> tuple[list[Hit], list[str]] | None:
    """Retrieval dla pytania dwuczęściowego: (wspólny kontekst, podpytania); None – zwykła ścieżka."""
    if not has_second_part(question):
        return None
    parts = split_question(question, settings)
    if len(parts) < 2:
        return None
    k = k or settings.top_k
    groups = [
        retrieve(q, settings, k=k, collection=collection, filters=filters)
        for q in [question, *search_queries(parts)]
    ]
    return merge_hits(groups, limit=max(k, SPLIT_MAX_HITS)), parts
