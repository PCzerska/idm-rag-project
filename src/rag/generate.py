"""Generacja odpowiedzi na podstawie znalezionych chunków (część „G” w RAG).

Model dostaje ponumerowane fragmenty kontekstu [1], [2], ... i:
- wstawia znaczniki [n] w tekście odpowiedzi przy każdym twierdzeniu,
- zwraca listę numerów cytowanych fragmentów (`citations`).
Mapowanie numer → źródło (plik, strona, cytat) robimy w kodzie, więc model nie może
„wymyślić” nazwy pliku, numeru strony ani treści cytatu.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field, field_validator

from rag.config import Settings
from rag.decompose import retrieve_parts
from rag.graph_answers import answer_from_graph, format_list
from rag.llm import chat_model
from rag.retrieve import Hit, retrieve
from rag.scene_count import count_scenes
from rag.scene_list import answer_by_scenes, is_scene_list_question, scene_number
from rag.scene_tools import scene_sort_key
from rag.structured import complete_structured

SYSTEM_PROMPT = """Jesteś asystentem odpowiadającym na pytania WYŁĄCZNIE na podstawie podanego kontekstu.
Zasady:
- Odpowiadaj po polsku, zwięźle i konkretnie.
- Przy KAŻDYM twierdzeniu wstaw w tekście numer fragmentu w nawiasach kwadratowych, np. „... 8192 tokeny [2].”
- W polu citations podaj listę liczb – numery wszystkich użytych fragmentów, np. [2, 3].
- Jeśli kontekst nie zawiera odpowiedzi, napisz wprost, że w dokumentach nie ma tej informacji,
  i zostaw pustą listę citations. Nie zgaduj.
"""

# Dodatkowe zasady na błędy z pomiarów E3/E4 (docs/zloty_zbior.md), każda osobno włączana
# przez `PROMPT` (jedna zmiana na eksperyment), wszystkie razem – `PROMPT=strict`.
# Formuła odmowy jest stała, żeby rozpoznał ją `is_refusal`.

# `detail`: zmyślanie szczegółu, gdy kontekst jest o tej samej scenie, ale go nie podaje
# (q109: kolor ornatu, q111: liczba statystów).
RULE_DETAIL = """- Jeśli pytanie dotyczy konkretnego szczegółu (liczba, kolor, nazwa, imię, data, kwota),
  a żaden fragment nie podaje go wprost, odpowiedz: „W dokumentach nie ma tej informacji.” – nawet
  jeśli fragmenty opisują tę samą scenę lub temat. Nie wywnioskowuj szczegółu z ogólnego opisu.
"""
# `premise`: odmowa zamiast sprostowania przy pytaniu z błędnym założeniem (`falszywa_przeslanka`).
RULE_PREMISE = """- Jeśli pytanie zakłada coś, czemu kontekst przeczy, zacznij od sprostowania tym, co jest
  w kontekście (np. „To nie Filip, tylko Gucci [2].”), a nie od formuły odmowy.
"""
# `partial`: odmowa, gdy kontekst daje część odpowiedzi (q056, q075: liczenie scen).
RULE_PARTIAL = """- Jeśli kontekst zawiera tylko część odpowiedzi, podaj tę część ze znacznikami źródeł i dopisz,
  czego w podanych fragmentach brakuje.
"""
STRICT_RULES = RULE_DETAIL + RULE_PREMISE + RULE_PARTIAL
# `notes`: pomijanie scen, które są w kontekście (najczęstszy błąd generacji w E5). Model najpierw
# robi notatkę do każdego fragmentu (pole `notes` w `NotedAnswer`), a dopiero potem odpowiada.
RULE_NOTES = """- Najpierw wypełnij pole notes: po jednej krótkiej notatce do KAŻDEGO fragmentu, po kolei,
  np. „[1] pasuje: Anna wyjmuje klucz z szuflady”, „[2] nie dotyczy pytania”.
- Potem ułóż answer na podstawie notatek: uwzględnij WSZYSTKIE fragmenty, które pasują. Jeśli
  żaden nie pasuje, napisz, że w dokumentach nie ma tej informacji.
"""

PROMPT_VARIANTS = {
    "base": SYSTEM_PROMPT,
    "detail": SYSTEM_PROMPT + RULE_DETAIL,
    "premise": SYSTEM_PROMPT + RULE_PREMISE,
    "partial": SYSTEM_PROMPT + RULE_PARTIAL,
    "strict": SYSTEM_PROMPT + STRICT_RULES,
    "notes": SYSTEM_PROMPT + RULE_PREMISE + RULE_NOTES,  # E5 (`premise`) + notatki
}

_MARKER = re.compile(r"\[(\d+)\]")


class Answer(BaseModel):
    """Schemat odpowiedzi (z niego generujemy JSON Schema dla structured output).

    Celowo tylko dwa pola – im prostszy schemat, tym rzadziej mały model się myli.
    Odmowę rozpoznaje kod (`is_refusal` + brak cytatów), a nie osobna flaga od modelu.
    """

    answer: str = Field(description="Odpowiedź ze znacznikami źródeł w tekście, np. [1].")
    citations: list[int] = Field(
        default_factory=list, description="Numery fragmentów kontekstu użytych w odpowiedzi."
    )

    @field_validator("citations", mode="before")
    @classmethod
    def repair_citations(cls, value: Any) -> Any:
        """Krok naprawy PRZED walidacją: małe modele często zwracają "[2], [3]" zamiast [2, 3].

        Akceptujemy string ("[2], [3]", "2, 3"), listę (["[2]", 3]) i pojedynczą liczbę:
        zamieniamy wszystko na tekst i wyciągamy z niego liczby całkowite (słowa są ignorowane).
        """
        if value is None:
            return []
        if isinstance(value, list):
            value = " ".join(map(str, value))
        return [int(n) for n in re.findall(r"\d+", str(value))]


# Limit długości odpowiedzi z notatkami: mały model potrafi wpaść w pętlę, powtarzając notatki.
NOTES_MAX_TOKENS = 2048


class NotedAnswer(BaseModel):
    """Schemat dla `PROMPT=notes`: `Answer` poprzedzony notatkami.

    `notes` musi być PIERWSZYM polem – model generuje JSON po kolei, więc notatki powstają przed
    odpowiedzią i może się na nich oprzeć. Osobna klasa, bo pola dziedziczone są zawsze pierwsze.
    """

    notes: list[str] = Field(description="Po jednej krótkiej notatce do każdego fragmentu.")
    answer: str = Field(description="Odpowiedź ze znacznikami źródeł w tekście, np. [1].")
    citations: list[int] = Field(
        default_factory=list, description="Numery fragmentów kontekstu użytych w odpowiedzi."
    )

    @field_validator("notes", mode="before")
    @classmethod
    def repair_notes(cls, value: Any) -> Any:
        """Małe modele zwracają też jeden string albo listę obiektów – zamieniamy na listę tekstów."""
        if isinstance(value, str):
            return value.splitlines()
        if isinstance(value, dict):
            return [f"{key}: {note}" for key, note in value.items()]
        return [str(note) for note in value] if isinstance(value, list) else value

    @field_validator("citations", mode="before")
    @classmethod
    def repair_citations(cls, value: Any) -> Any:
        """Ta sama naprawa co w `Answer`."""
        return Answer.repair_citations(value)


# Formuły odmowy po polsku. Szukamy ich tylko w PIERWSZYM zdaniu: „X [1]. Nie ma informacji o Y”
# to częściowa odpowiedź, a „Nie ma informacji o X [1][2]” – odmowa, mimo doklejonych znaczników.
# Jednoznaczne formuły odmowy:
_REFUSAL = re.compile(
    r"\b(?:"
    r"nie ma (?:tu |w nim |w nich )?(?:tej |takiej |żadnej |konkretnej )?informacj"
    r"|nie ma (?:tu |w nim |w nich )?podan\w*"  # „nie ma podanej liczby…” (E5, q111)
    r"|brak (?:tej |takiej |żadnej )?informacj"
    r"|nie zawiera\w* (?:\w+ ){0,3}informacj"
    r"|nie wiem\b"
    r"|nie mogę (?:odpowiedzieć|ustalić|stwierdzić)"
    r"|nie (?:da się|można) (?:\w+ )?(?:ustalić|stwierdzić|określić|odpowiedzieć)"
    r")",
    re.IGNORECASE,
)
# Formy, które występują też w zwykłym opisie („suma nie jest określona”, „Filip nie podaje
# ręki”, „Matka nie mówi nic”) – odmowa tylko wtedy, gdy zdanie mówi o kontekście / dokumentach.
_NOT_GIVEN = re.compile(
    r"\b(?:"
    r"nie (?:jest|są|został\w*|zostało) (?:\w+ ){0,2}"
    r"(?:podan|wymienion|opisan|wspomnian|określon|wskazan)\w*"
    r"|nie znajduj\w* się"
    r"|nie wspomina\w*"
    r"|nie podaj\w*"
    r"|nie (?:precyzuj|określa|wymienia|mówi)\w*"  # „tekst nie precyzuje koloru” (E5, q109)
    r")",
    re.IGNORECASE,
)
_SOURCE_WORD = re.compile(
    r"\b(?:kontek\w*|dokument\w*|tekst\w*|fragment\w*|scenariusz\w*|źródł\w*|materiał\w*)",
    re.IGNORECASE,
)


def first_sentence(text: str) -> str:
    """Pierwsze zdanie odpowiedzi bez znaczników [n]."""
    flat = _MARKER.sub("", text).strip()
    return re.split(r"(?<=[.!?])\s+", flat, maxsplit=1)[0]


def is_refusal(text: str) -> bool:
    """Czy odpowiedź jest odmową – formuła typu „w kontekście nie ma informacji…” w 1. zdaniu.

    Formy „nie jest podany / określony…”, „nie znajduje się”, „nie wspomina”, „nie podaje”,
    „nie precyzuje / określa / wymienia / mówi” liczą się tylko obok słowa o źródle (kontekst,
    dokument, tekst, fragment, scenariusz). Słowo „scena” nim nie jest: „W scenie 50 Filip nie
    podaje ręki” to opis.

    Potrzebne, bo małe modele dopisują znaczniki [1][2][3] także do odmów, więc sam brak
    cytatów nie wystarcza do rozpoznania odmowy. Heurystyka – do sprawdzenia w ocenie ręcznej.
    """
    sentence = first_sentence(text)
    if _REFUSAL.search(sentence):
        return True
    return bool(_NOT_GIVEN.search(sentence) and _SOURCE_WORD.search(sentence))


def inline_markers(text: str) -> list[int]:
    """Numery ze znaczników [n] w tekście odpowiedzi (w kolejności, bez powtórzeń)."""
    return list(dict.fromkeys(int(n) for n in _MARKER.findall(text)))


def _words(text: str) -> set[str]:
    return {w.lower() for w in re.findall(r"\w{4,}", text)}


# Linie, które nie są treścią: nagłówek Markdowna, metadane chunka sceny (`screenplay.scene_chunks`:
# „Scena 12 | WN. KOŚCIÓŁ. DZIEŃ | scenariusz, s. 46”, „Postacie: …”) i śródtytuły scen
# („WIDOWNIA--”). Kropka w „s. 46” kończyła „zdanie”, więc nagłówek doklejał się do cytatu.
_NOT_CONTENT = re.compile(r"^\s*(?:#|Scena \S+ \||Postacie:)|--\s*$")


def best_quote(text: str, answer: str, max_len: int = 200) -> str:
    """Zdanie z chunka, które ma najwięcej wspólnych słów z odpowiedzią (cytat dociągany w kodzie).

    Pomijamy nagłówki (Markdown, nagłówek sceny, `Postacie:`) i sklejamy linie, bo PDF/MD łamią
    zdania w środku.
    """
    lines = [ln for ln in text.splitlines() if not _NOT_CONTENT.search(ln)]
    flat = re.sub(r"\s+", " ", " ".join(lines)).strip()
    sentences = [s for s in re.split(r"(?<=[.!?;])\s+", flat) if s]
    if not sentences:
        return ""
    answer_words = _words(answer)
    best = max(sentences, key=lambda s: len(answer_words & _words(s)))
    return best if len(best) <= max_len else best[: max_len - 1] + "…"


@dataclass
class RagResult:
    """Wynik pełnego zapytania RAG."""

    question: str
    answer: Answer
    hits: list[Hit]
    mode: str
    retrieve_s: float
    generate_s: float
    notes: list[str] = field(default_factory=list)  # tylko `PROMPT=notes`
    sub_questions: list[str] = field(default_factory=list)  # tylko `SPLIT_QUESTIONS=llm`
    retried: bool = False  # `REFUSAL_RETRY=top`: odpowiedź z drugiej próby

    @property
    def cited_numbers(self) -> list[int]:
        """Poprawne numery cytowanych fragmentów: znaczniki z tekstu ∪ lista `citations`."""
        numbers = inline_markers(self.answer.answer) + self.answer.citations
        return sorted({n for n in numbers if 1 <= n <= len(self.hits)})

    @property
    def has_inline_citations(self) -> bool:
        """Czy tekst odpowiedzi zawiera co najmniej jeden poprawny znacznik [n]."""
        return any(1 <= n <= len(self.hits) for n in inline_markers(self.answer.answer))

    @property
    def refused(self) -> bool:
        """Odmowa = formuła odmowy w pierwszym zdaniu albo brak cytatów."""
        return is_refusal(self.answer.answer) or not self.cited_numbers

    @property
    def answered_from_context(self) -> bool:
        """Odpowiedź oparta na kontekście = cytuje co najmniej jeden fragment i nie jest odmową."""
        return not self.refused

    def cited_hits(self) -> list[Hit]:
        """Chunki cytowane przez model."""
        return [self.hits[n - 1] for n in self.cited_numbers]

    def retrieved_only(self) -> list[tuple[int, Hit]]:
        """Chunki pobrane w retrievalu, ale niecytowane (numer, chunk)."""
        cited = set(self.cited_numbers)
        return [(i, h) for i, h in enumerate(self.hits, start=1) if i not in cited]


def format_context(hits: list[Hit]) -> str:
    """Kontekst dla modelu: ponumerowane fragmenty z etykietą źródła."""
    return "\n\n".join(f"[{i}] ({hit.label()})\n{hit.text}" for i, hit in enumerate(hits, start=1))


def build_messages(question: str, hits: list[Hit], variant: str = "base") -> list[dict[str, str]]:
    """Wiadomości dla modelu czatu: instrukcja systemowa (wariant `PROMPT`) + kontekst + pytanie."""
    user = f"Kontekst:\n{format_context(hits)}\n\nPytanie: {question}"
    system = PROMPT_VARIANTS[variant]
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def order_context(hits: list[Hit], settings: Settings) -> list[Hit]:
    """Kolejność fragmentów w kontekście: ranking (`CONTEXT_ORDER=rank`) albo kolejność scen (`scene`).

    W kolejności scen model widzi przebieg fabuły („za pierwszym razem…”, co dzieje się dalej
    z przedmiotem). Numery [n] odnoszą się do kontekstu po zmianie kolejności, więc cytowania
    mapujemy na tę samą listę (`RagResult.hits`).
    """
    if settings.context_order == "scene":
        return sorted(hits, key=lambda h: scene_sort_key(scene_number(h)))
    return hits


def generate_answer(
    question: str, hits: list[Hit], settings: Settings
) -> tuple[Answer, str, list[str]]:
    """Jedno wywołanie modelu: (odpowiedź, tryb structured output, notatki przy `PROMPT=notes`)."""
    messages = build_messages(question, hits, settings.prompt)
    if settings.prompt == "notes":
        llm = chat_model(settings, max_tokens=NOTES_MAX_TOKENS)
        noted, mode = complete_structured(llm, settings, messages, NotedAnswer)
        return Answer(answer=noted.answer, citations=noted.citations), mode, noted.notes
    answer, mode = complete_structured(chat_model(settings), settings, messages, Answer)
    return answer, mode, []


def retry_hits(hits: list[Hit], settings: Settings) -> list[Hit]:
    """Sceny do drugiej próby po odmowie: `REFUSAL_RETRY_HITS` najlepszych według score.

    Pusta lista = bez drugiej próby: najlepsza scena ma score poniżej `REFUSAL_RETRY_MIN_SCORE`
    (cross-encoder nie jest pewny, że scena odpowiada na pytanie – odmowa może być poprawna).
    """
    best = sorted(hits, key=lambda h: -h.score)[: settings.refusal_retry_hits]
    if not best or best[0].score < settings.refusal_retry_min_score:
        return []
    return best


def answer_question(
    question: str,
    settings: Settings,
    k: int | None = None,
    collection: str | None = None,
    filters: dict[str, Any] | None = None,
) -> RagResult:
    """Retrieval top-k (opcjonalnie z filtrem metadanych, `filters.py`) + generacja odpowiedzi.

    Przy `SCENE_COUNT=meta` na pytania „ile scen…” o nagłówki odpowiada kod (`scene_count.py`):
    bez retrievalu i LLM, `mode` = "count", a `hits` to policzone sceny (może ich być więcej niż k).
    Przy `LIST_MODE=per_scene` na pytania o listę / liczbę scen model ocenia osobno każdą
    z `LIST_CANDIDATES` scen, a odpowiedź składa kod (`scene_list.py`, `mode` = "per_scene");
    gdy żadna scena nie pasuje, odpowiada zwykła ścieżka.
    Przy `GRAPH_ANSWERS=lists|expand` pytania o sceny postaci / przedmiotu obsługuje graf
    (`graph_answers.py`, przed `LIST_MODE`): lista z kodu (`mode` = "graph") albo – w `expand` –
    sceny z grafu jako kontekst (`mode` = "graph+…"); bez grafu przy `filters` (`rag ask --filter`).
    Zwykła ścieżka ma trzy opcje (każda osobną flagą, domyślnie wyłączone):
    `SPLIT_QUESTIONS=llm` – osobny retrieval dla części pytania dwuczęściowego (`decompose.py`);
    `CONTEXT_ORDER=scene` – fragmenty w kolejności scen; `REFUSAL_RETRY=top` – po odmowie druga
    próba z 1–2 najlepszymi scenami (`mode` z dopiskiem "+retry", gdy ją przyjęliśmy).
    """
    t0 = time.perf_counter()
    if settings.scene_count == "meta":
        counted = count_scenes(question, settings, collection=collection, filters=filters)
        if counted is not None:
            text, scenes = counted
            answer = Answer(answer=text, citations=list(range(1, len(scenes) + 1)))
            elapsed = round(time.perf_counter() - t0, 2)
            return RagResult(question, answer, scenes, "count", elapsed, 0.0)
    graph_hits: list[Hit] | None = None
    if settings.graph_answers != "off" and not filters:
        planned = answer_from_graph(question, settings, collection=collection)
        if planned is not None:
            plan, scenes, graph_s = planned
            if plan.kind == "lista":
                text, cited = format_list(plan, scenes)
                answer = Answer(answer=text, citations=cited)
                return RagResult(question, answer, scenes, "graph", graph_s, 0.0)
            graph_hits = scenes  # `expand`: sceny z grafu zamiast retrievalu
    if graph_hits is not None:
        t1 = time.perf_counter()
        answer, mode, notes = generate_answer(question, graph_hits, settings)
        t2 = time.perf_counter()
        return RagResult(
            question, answer, graph_hits, f"graph+{mode}", round(t1 - t0, 2),
            round(t2 - t1, 2), notes,
        )  # fmt: skip
    if settings.list_mode == "per_scene" and is_scene_list_question(question):
        candidates = retrieve(
            question, settings, k=settings.list_candidates, collection=collection, filters=filters
        )
        t1 = time.perf_counter()
        listed = answer_by_scenes(question, candidates, settings)
        if listed is not None:
            text, cited = listed
            t2 = time.perf_counter()
            answer = Answer(answer=text, citations=cited)
            return RagResult(
                question, answer, candidates, "per_scene", round(t1 - t0, 2), round(t2 - t1, 2)
            )
    sub_questions: list[str] = []
    split = None
    if settings.split_questions == "llm":
        split = retrieve_parts(question, settings, k=k, collection=collection, filters=filters)
    if split is not None:
        hits, sub_questions = split
    else:
        hits = retrieve(question, settings, k=k, collection=collection, filters=filters)
    hits = order_context(hits, settings)
    t1 = time.perf_counter()
    answer, mode, notes = generate_answer(question, hits, settings)
    retried = False
    if settings.refusal_retry == "top" and is_refusal(answer.answer):
        top = retry_hits(hits, settings)
        if top:
            second, second_mode, second_notes = generate_answer(question, top, settings)
            # drugą próbę przyjmujemy tylko wtedy, gdy nie jest znowu odmową
            if not is_refusal(second.answer):
                answer, hits, notes, retried = second, top, second_notes, True
                mode = f"{second_mode}+retry"
    t2 = time.perf_counter()
    return RagResult(
        question,
        answer,
        hits,
        mode,
        round(t1 - t0, 2),
        round(t2 - t1, 2),
        notes,
        sub_questions,
        retried,
    )
