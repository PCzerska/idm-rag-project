"""Pytania o listę lub liczbę scen: osobne pytanie do każdej sceny (`LIST_MODE=per_scene`).

Najczęstszy błąd generacji w E5/E6: model dostaje naraz kilka scen i część z nich pomija, choć
są w kontekście (q151: miał 5 scen z pimpkiem, wymienił 3). Z jedną sceną naraz mały model radzi
sobie dobrze, więc dzielimy zadanie:

1. kod rozpoznaje pytanie, na które odpowiedzią jest sam zbiór scen („W których scenach…”,
   „Ile scen…”, „W ilu scenach…”; bez pytań z drugą częścią, np. „…i co się z nim dzieje”),
2. retrieval zwraca `LIST_CANDIDATES` kandydatów (więcej niż top-k, bo scen bywa wiele),
3. model ocenia KAŻDĄ scenę osobno: czy spełnia warunek z pytania + cytat (`SceneVerdict`),
4. listę i liczbę pasujących scen składa kod (jak `scene_count.py`).

Gdy żadna scena nie pasuje, zwracamy None – odpowiada zwykła ścieżka (odmowa albo odpowiedź
z kontekstu), żeby nie dokładać fałszywych odmów. Wynik obejmuje tylko sceny z retrievalu.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

from rag.config import Settings
from rag.llm import chat_model
from rag.retrieve import Hit
from rag.scene_tools import scene_sort_key
from rag.structured import StructuredOutputError, complete_structured

log = logging.getLogger(__name__)

# Krótka odpowiedź: werdykt i jedno zdanie cytatu.
VERDICT_MAX_TOKENS = 256

_FOLD = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
# Pytania, na które odpowiedzią jest zbiór scen – tylko gdy pytanie się od tego zaczyna.
# Bez „którzy / jakie rekwizyty” (odpowiedzią są osoby albo rzeczy) i bez pytań z drugą częścią
# („…w których scenach i co się z nim dzieje”) – sama lista scen zgubiłaby tę część.
_SCENE_QUESTION = re.compile(
    r"^\W*(?:"
    r"w\s+(?:ktorych|jakich)\s+scen"  # „W których scenach…”
    r"|ktore\s+sceny"  # „Które sceny mają adnotację…”
    r"|w\s+ilu\s+(?:scen|naglowk)"  # „W ilu scenach…”, „W ilu nagłówkach…”
    r"|ile\s+(?:jest\s+)?(?:scen|naglowk)"  # „Ile scen…”, „Ile jest scen…”
    r")",
    re.IGNORECASE,
)
_SECOND_PART = re.compile(
    r"\bi\s+(?:co|kto|jak|jaki\w*|czy|gdzie|dlaczego|kiedy|ile)\b", re.IGNORECASE
)

SYSTEM_PROMPT = """Oceniasz JEDNĄ scenę scenariusza filmowego. Pytanie dotyczy wielu scen naraz,
a Ty sprawdzasz tylko, czy TA scena jest jedną z tych, o które pyta pytanie.
- pasuje = true, jeśli w tej scenie jest to, o co pyta pytanie (przedmiot, postać, zdarzenie,
  miejsce). Liczą się też inne formy wyrazu i oczywiste określenia tej samej rzeczy.
- pasuje = false, jeśli scena tego nie zawiera albo spełnia tylko część warunku z pytania.
- cytat: jedno krótkie zdanie przepisane DOSŁOWNIE ze sceny, które to potwierdza;
  przy pasuje = false zostaw pusty tekst.
Nie odpowiadaj na całe pytanie i nie licz scen – oceń tylko tę jedną scenę.
"""


class SceneVerdict(BaseModel):
    """Werdykt dla jednej sceny: czy spełnia warunek z pytania i zdanie, które to pokazuje."""

    pasuje: bool = Field(description="Czy ta scena spełnia warunek z pytania.")
    cytat: str = Field(default="", description="Zdanie ze sceny, które to potwierdza.")

    @field_validator("pasuje", mode="before")
    @classmethod
    def repair_bool(cls, value: Any) -> Any:
        """Małe modele zwracają też „tak” / „nie” albo "true" jako tekst."""
        if isinstance(value, str):
            return value.strip().lower() in {"true", "tak", "yes", "1"}
        return value

    @field_validator("cytat", mode="before")
    @classmethod
    def repair_quote(cls, value: Any) -> Any:
        """`null` zamiast pustego tekstu."""
        return "" if value is None else value


def has_second_part(question: str) -> bool:
    """Czy pytanie ma drugą część („…i co się z nim dzieje”, „…i kto je nosi”) albo dwa znaki „?”."""
    return bool(_SECOND_PART.search(question.translate(_FOLD))) or question.count("?") > 1


def is_scene_list_question(question: str) -> bool:
    """Czy całą odpowiedzią jest lista albo liczba scen („W których scenach…”, „Ile scen…”)."""
    folded = question.translate(_FOLD)
    return bool(_SCENE_QUESTION.search(folded)) and not has_second_part(question)


def scene_number(hit: Hit) -> str:
    """Numer sceny z metadanych chunka (pole `scena`), w razie braku – etykieta źródła."""
    return str(hit.metadata.get("scena") or hit.label())


def build_messages(question: str, hit: Hit) -> list[dict[str, str]]:
    """Wiadomości dla oceny jednej sceny: instrukcja + tekst sceny + oryginalne pytanie."""
    user = f"Scena {scene_number(hit)}:\n{hit.text}\n\nPytanie: {question}"
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def judge_scene(question: str, hit: Hit, settings: Settings) -> SceneVerdict:
    """Pyta model o jedną scenę. Zepsuty JSON (po ponowieniu) liczymy jako „nie pasuje”."""
    llm = chat_model(settings, max_tokens=VERDICT_MAX_TOKENS)
    try:
        verdict, _ = complete_structured(llm, settings, build_messages(question, hit), SceneVerdict)
    except StructuredOutputError as err:
        log.warning("Scena %s: brak poprawnego werdyktu (%s)", scene_number(hit), err)
        return SceneVerdict(pasuje=False)
    return verdict


def scenes_word(n: int) -> str:
    """Odmiana: 1 scena, 2–4 sceny (bez 12–14), 5 scen."""
    if n == 1:
        return "scena"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "sceny"
    return "scen"


def format_answer(hits: list[Hit], verdicts: list[SceneVerdict]) -> tuple[str, list[int]] | None:
    """Tekst odpowiedzi i numery cytowanych fragmentów (1 = pierwszy z `hits`); None, gdy brak scen.

    Sceny w kolejności scenariusza. Pierwsza linia ma tylko liczbę i listę numerów scen (bez innych
    liczb – z niej `count_ok` i `list_f1` odczytują wynik; „5 scen” to dla `eval.scene_refs` liczba,
    a nie numer sceny), cytaty są w kolejnych liniach.
    """
    matched = [
        (i, hit, v)
        for i, (hit, v) in enumerate(zip(hits, verdicts, strict=True), start=1)
        if v.pasuje
    ]
    if not matched:
        return None
    matched.sort(key=lambda m: scene_sort_key(scene_number(m[1])))
    listed = ", ".join(f"{scene_number(hit)} [{i}]" for i, hit, _ in matched)
    lines = [f"Odpowiedź: {len(matched)} {scenes_word(len(matched))}. Sceny: {listed}."]
    for i, hit, verdict in matched:
        quote = re.sub(r"\s+", " ", verdict.cytat).strip()
        lines.append(f"- scena {scene_number(hit)} [{i}]" + (f": „{quote}”" if quote else ""))
    # bez liczby kandydatów – `count_ok` uznałby ją za wynik
    lines.append("(Każdą ze scen znalezionych w retrievalu sprawdzono osobno.)")
    return "\n".join(lines), [i for i, _, _ in matched]


def answer_by_scenes(
    question: str, hits: list[Hit], settings: Settings
) -> tuple[str, list[int]] | None:
    """Ocena każdej sceny osobno i odpowiedź złożona w kodzie; None – brak pasujących scen."""
    verdicts = [judge_scene(question, hit, settings) for hit in hits]
    return format_answer(hits, verdicts)
