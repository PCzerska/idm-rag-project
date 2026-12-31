"""LLM-as-judge: automatyczna ocena treści odpowiedzi metrykami Ragas.

Heurystyki z `eval.py` sprawdzają tylko odmowy, cytaty, liczby i listy scen. Tutaj drugi model
(`JUDGE_MODEL`, domyślnie `LLM_MODEL`) ocenia sens odpowiedzi:

- `answer_correctness` – zgodność z odpowiedzią wzorcową. Ragas rozbija obie odpowiedzi na
  twierdzenia i liczy F1 (twierdzenia wspólne / zmyślone / pominięte). Wyłączamy składnik
  podobieństwa embeddingów (waga 0), bo jest wysoki także dla błędnych odpowiedzi na ten sam temat.
- `faithfulness` – jaka część twierdzeń odpowiedzi wynika z ZACYTOWANYCH scen.

Oceniamy zapisany przebieg (`rag rejudge wynik.json` albo `rag eval --generate --judge`), więc
odpowiedzi nie są generowane ponownie. Szczególne przypadki:
- błąd generacji → `answer_correctness` = 0, bez pytania sędziego;
- pytanie spoza dokumentów → brak oceny (mierzy je `correct_refusal`);
- odmowa przy pytaniu, które ma odpowiedź (`false_refusal`) → sędzia ocenia tylko poprawność.
  Nie wpisujemy zera z góry, bo heurystyka odmów myli się na sprostowaniach fałszywej przesłanki.

Sędzia też się myli, dlatego `calibrate` porównuje go z oceną ręczną z arkusza CSV.

Ocena 120 pytań trwa długo, więc oceny trafiają po każdym pytaniu do pliku postępu (`.jsonl`,
`append_progress`); przerwany `rejudge` uruchomiony ponownie pomija pytania już ocenione tym
samym sędzią (`load_progress`).
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

# Ragas domyślnie wysyła statystyki użycia na zewnętrzny serwer – wyłączamy przed importem.
os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")

from ragas.llms.base import InstructorBaseRagasLLM  # noqa: E402
from ragas.metrics.collections import AnswerCorrectness, Faithfulness  # noqa: E402

from rag.config import Settings  # noqa: E402
from rag.grade import final_grade  # noqa: E402
from rag.ingest import build_chunks  # noqa: E402
from rag.llm import chat_model  # noqa: E402
from rag.structured import StructuredOutputError, complete_structured  # noqa: E402

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

JUDGE_METRICS = ("answer_correctness", "faithfulness")
# Od tej wartości `answer_correctness` odpowiedź liczy się w kalibracji jako poprawna.
CORRECT_THRESHOLD = 0.5

# Prompty Ragas są po angielsku; bez tego model tłumaczy twierdzenia i gubi nazwy własne.
KEEP_LANGUAGE = " Write the statements in the same language as the answer (Polish)."

# Prompt Ragas zawiera JSON Schema i qwen3.5:9b odsyłał sam schemat zamiast danych.
RETURN_DATA = (
    "\n\nReturn the resulting data itself, in the same form as the Output in the examples. "
    "Do NOT return or repeat the JSON Schema."
)
# Limit długości odpowiedzi sędziego: qwen3.5:4b potrafi się zapętlić i pisać bez końca.
MAX_TOKENS = 4096
# Tyle pierwszych nieudanych ocen z rzędu przerywa przebieg (model nie nadaje się na sędziego).
MAX_FAILED_AT_START = 3


def judge_settings(settings: Settings) -> Settings:
    """Ustawienia sędziego: te same co systemu, z modelem `JUDGE_MODEL` (jeśli podany)."""
    return replace(settings, llm_model=settings.judge_model or settings.llm_model)


class JudgeLLM(InstructorBaseRagasLLM):
    """Model LangChain dla metryk Ragas.

    Ragas potrzebuje tylko „prompt → obiekt Pydantic”. Używamy `complete_structured`, bo Ollama
    z runnerem MLX nie obsługuje `response_format`, na którym polega domyślny klient Ragas.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = judge_settings(settings)
        self.llm = chat_model(self.settings, max_tokens=MAX_TOKENS)

    def generate(self, prompt: str, response_model: type[T]) -> T:
        """Odpowiedź modelu jako obiekt `response_model`."""
        try:
            return self._ask(prompt + RETURN_DATA, response_model)
        except StructuredOutputError:
            # Model mimo polecenia przepisał schemat – bez niego zostaje format z przykładów Ragas.
            schema = json.dumps(response_model.model_json_schema())
            return self._ask(prompt.replace(schema, "") + RETURN_DATA, response_model)

    def _ask(self, prompt: str, response_model: type[T]) -> T:
        # add_schema=False: drugi schemat na końcu promptu prowokuje model do jego przepisania
        messages = [{"role": "user", "content": prompt}]
        return complete_structured(
            self.llm, self.settings, messages, response_model, add_schema=False
        )[0]

    async def agenerate(self, prompt: str, response_model: type[T]) -> T:
        """Wersja asynchroniczna (metryki Ragas wołają tylko ją)."""
        return await asyncio.to_thread(self.generate, prompt, response_model)


def build_metrics(settings: Settings) -> tuple[AnswerCorrectness, Faithfulness]:
    """Obie metryki z tym samym sędzią."""
    llm = JudgeLLM(settings)
    correctness = AnswerCorrectness(llm=llm, weights=[1.0, 0.0])
    faithfulness = Faithfulness(llm=llm)
    for metric in (correctness, faithfulness):
        metric.statement_generator_prompt.instruction += KEEP_LANGUAGE
    return correctness, faithfulness


def load_scene_texts(settings: Settings) -> dict[str, str]:
    """`source_id` → tekst sceny z `DATA_DIR` (części długiej sceny są sklejone)."""
    texts: dict[str, str] = {}
    for chunk in build_chunks([Path(settings.data_dir)]):
        for source_id in chunk.metadata["source_ids"]:
            previous = texts.get(source_id)
            texts[source_id] = (
                f"{previous}\n{chunk.page_content}" if previous else chunk.page_content
            )
    if not texts:
        raise RuntimeError(
            f"Brak chunków w DATA_DIR={settings.data_dir!r}, a sędzia potrzebuje tekstu "
            "zacytowanych scen. Zbuduj chunks.jsonl skryptem prepare_data.py."
        )
    return texts


def judge_row(
    row: dict[str, Any],
    texts: dict[str, str],
    correctness: Any,
    faithfulness: Any,
) -> dict[str, Any]:
    """Oceny sędziego dla jednego wiersza wyniku (`answer_correctness`, `faithfulness`)."""
    if not row["expected_sources"]:
        return {}
    if row.get("gen_error"):
        return {"answer_correctness": 0.0}
    sample = {"user_input": row["question"], "response": row["answer"]}
    tasks = {"answer_correctness": (correctness, {"reference": row["expected"]})}
    contexts = [texts[s] for s in row["cited_sources"] if s in texts]
    if contexts and not row.get("false_refusal"):
        tasks["faithfulness"] = (faithfulness, {"retrieved_contexts": contexts})

    scores: dict[str, Any] = {}
    for name, (metric, extra) in tasks.items():
        try:
            value = metric.score(**sample, **extra).value
        except StructuredOutputError as err:  # zły JSON sędziego nie przerywa przebiegu
            log.warning("%s: %s bez oceny – sędzia zwrócił zły JSON", row["id"], name)
            scores["judge_error"] = f"{name}: {err}"[:500]
            continue
        # NaN = Ragas nie wydzielił żadnych twierdzeń
        scores[name] = None if math.isnan(value) else round(value, 3)
    return scores


def judge_rows(
    rows: list[dict[str, Any]],
    settings: Settings,
    on_row: Callable[[int, int, dict[str, Any]], None] | None = None,
    done: dict[str, dict[str, Any]] | None = None,
) -> None:
    """Dopisuje oceny sędziego do wierszy przebiegu z `--generate` (poprzednie oceny nadpisuje).

    `done` – oceny z przerwanego przebiegu (`load_progress`): te pytania nie trafiają do sędziego.
    """
    if not any("answer" in r for r in rows):
        raise ValueError("Wynik nie ma odpowiedzi modelu – sędzia ocenia przebieg z --generate.")
    done = done or {}
    texts = load_scene_texts(settings)
    correctness, faithfulness = build_metrics(settings)
    for position, row in enumerate(rows, start=1):
        for key in (*JUDGE_METRICS, "judge_error"):
            row.pop(key, None)
        if row["id"] in done:
            row |= done[row["id"]]
        elif "answer" in row:
            row |= judge_row(row, texts, correctness, faithfulness)
        if on_row:
            on_row(position, len(rows), row)
        if position == MAX_FAILED_AT_START and all("judge_error" in r for r in rows[:position]):
            raise RuntimeError(
                f"Sędzia {judge_settings(settings).llm_model} nie ocenił żadnej z pierwszych "
                f"{position} odpowiedzi (zły JSON) – ustaw inny JUDGE_MODEL. "
                f"Ostatni błąd: {row['judge_error']}"
            )


def append_progress(path: Path, row: dict[str, Any], judge_model: str) -> None:
    """Dopisuje oceny jednego pytania do pliku postępu (1 linia JSON = 1 pytanie)."""
    scores = {key: row[key] for key in (*JUDGE_METRICS, "judge_error") if key in row}
    line = {"id": row["id"], "judge_model": judge_model, **scores}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def load_progress(path: Path, judge_model: str) -> dict[str, dict[str, Any]]:
    """Oceny z przerwanego przebiegu: id pytania → oceny, tylko od tego samego sędziego.

    Pytania z błędem sędziego (`judge_error`) pomijamy, żeby wznowienie oceniło je jeszcze raz.
    """
    if not path.exists():
        return {}
    done: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        if entry.pop("judge_model", None) != judge_model or "judge_error" in entry:
            continue
        done[entry.pop("id")] = entry
    return done


def calibrate(
    rows: list[dict[str, Any]],
    sheet: list[dict[str, str]],
    threshold: float = CORRECT_THRESHOLD,
) -> dict[str, Any] | None:
    """Zgodność sędziego z oceną ręczną: odsetek zgodnych ocen i macierz pomyłek.

    Liczą się pytania, które mają i `answer_correctness`, i ocenę ręczną `poprawna` / `bledna`.
    Klucze macierzy: (ocena ręczna, ocena sędziego). None, gdy nie ma czego porównać.
    """
    manual = {r["id"]: final_grade(r) for r in sheet}
    matrix: Counter[tuple[str, str]] = Counter()
    for row in rows:
        grade, score = manual.get(row["id"]), row.get("answer_correctness")
        if grade in ("poprawna", "bledna") and score is not None:
            matrix[grade, "poprawna" if score >= threshold else "bledna"] += 1
    n = sum(matrix.values())
    if not n:
        return None
    agreed = sum(count for (human, judge), count in matrix.items() if human == judge)
    return {"n": n, "agreement": round(agreed / n, 3), "matrix": dict(matrix)}
