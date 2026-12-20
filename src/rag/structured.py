"""Structured output: odpowiedź LLM zgodna z JSON Schema (model Pydantic).

Dwa sposoby, od mocniejszego do słabszego:

1. `native` – LangChain `with_structured_output(method="json_schema")`: serwer ogranicza dekodowanie
   (constrained decoding / grammar), więc model FIZYCZNIE nie może wygenerować niepoprawnego JSON-a.
2. `prompt` – schemat wklejony do promptu + walidacja Pydantic + 1 ponowienie z opisem błędu.
   Działa wszędzie, ale to tylko „prośba” – stąd walidacja. Przed ponowieniem próbujemy lokalnej
   naprawy typowego błędu (`repair_quotes`: polski cudzysłów „…" zamknięty zwykłym `"`).

`STRUCTURED_OUTPUT=auto` próbuje native, a gdy serwer go nie obsługuje – prompt. Wykryty tryb
zapisujemy na dysku (`.cache/structured_output.json`, klucz: base_url + model), więc kolejne
uruchomienia CLI nie płacą za ponowne próby. Rozróżniamy dwa rodzaje porażek:
- tryb NIEDOSTĘPNY (serwer zwraca błąd HTTP, np. 501) – zapisujemy w cache i więcej go nie próbujemy;
- pojedyncza NIEUDANA odpowiedź (zły JSON) – schodzimy niżej tylko dla tego pytania, cache się
  nie zmienia.
Reset cache: `make reset-cache` (np. po aktualizacji Ollamy).
Na Macu z Ollamą (runner MLX) tryb `native` zwraca błąd 501 „structured output is unavailable”.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from langchain_core.exceptions import OutputParserException
from langchain_core.language_models import BaseChatModel
from openai import APIStatusError
from pydantic import BaseModel, ValidationError

from rag.config import Settings

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)
Messages = list[dict[str, Any]]

AUTO_ORDER = ("native", "prompt")

CACHE_PATH = Path(".cache/structured_output.json")
# Kody HTTP oznaczające „serwer nie obsługuje tej funkcji” (a nie chwilową awarię).
UNSUPPORTED_STATUS = {400, 404, 422, 501}


class StructuredOutputError(RuntimeError):
    """Dany tryb nie dał poprawnej odpowiedzi (przechodzimy do następnego)."""


def _native(llm: BaseChatModel, messages: Messages, schema: type[T], _: bool) -> T:
    result = llm.with_structured_output(schema, method="json_schema").invoke(messages)
    if not isinstance(result, schema):
        raise StructuredOutputError("serwer nie zwrócił obiektu zgodnego ze schematem")
    return result


def extract_json(text: str) -> str:
    """Wyciąga obiekt JSON z odpowiedzi tekstowej (usuwa ```json ... ``` i tekst wokół)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise StructuredOutputError("w odpowiedzi nie ma obiektu JSON")
    return text[start : end + 1]


# „tekst"  ->  „tekst”: polski cudzysłów otwarty „ (U+201E), a zamknięty zwykłym " (U+0022), który
# w JSON-ie kończy string. Pomijamy \" (poprawnie escapowany cudzysłów).
_UNCLOSED_PL_QUOTE = re.compile(r'„([^"„”\n\\]*)(?<!\\)"')

RETRY_HINT = (
    'Cudzysłów wewnątrz tekstu zapisz jako „…” (polski) albo \\"…\\" – zwykły " kończy string JSON.'
)


def repair_quotes(text: str) -> str:
    """Zamienia „tekst" na „tekst” – małe modele zamykają polski cudzysłów zwykłym `"`.

    Przykład (qwen3.5, E1/E2): `{"answer": "Zdanie „to nie jest nasza sprawa" mówi…"}` – JSON
    kończy się przedwcześnie. Ponowienie nie pomaga: przy temperature=0 model zwraca to samo.
    Stosujemy TYLKO, gdy zwykłe parsowanie się nie udało (poprawny JSON zostaje nietknięty).
    """
    return _UNCLOSED_PL_QUOTE.sub("„\\1”", text)


def wrap_bare_list(content: str, schema: type[BaseModel]) -> str:
    """Lista zamiast obiektu z jednym polem: `[…]` → `{"pole": […]}`.

    Małe modele pomijają obiekt, gdy schemat ma tylko jedno pole z listą (schematy metryk Ragas,
    np. `{"statements": [...]}`). Schematów z kilkoma polami (np. `Answer`) to nie dotyczy.
    """
    start, end = content.find("["), content.rfind("]")
    brace = content.find("{")
    if len(schema.model_fields) != 1 or start == -1 or end < start or -1 < brace < start:
        return content
    (name,) = schema.model_fields
    return f'{{"{name}": {content[start : end + 1]}}}'


def parse_json_reply(content: str, schema: type[T]) -> T:
    """JSON z odpowiedzi tekstowej → obiekt `schema`; przy błędzie jedna próba `repair_quotes`."""
    text = extract_json(wrap_bare_list(content, schema))
    try:
        return schema.model_validate_json(text)
    except ValidationError as err:
        repaired = repair_quotes(text)
        if repaired == text:
            raise
        try:
            result = schema.model_validate_json(repaired)
        except ValidationError:
            raise err from None
        log.info('structured output: naprawiono cudzysłów „…" w JSON-ie')
        return result


def _prompt(llm: BaseChatModel, messages: Messages, schema: type[T], add_schema: bool) -> T:
    instruction = (
        "Odpowiedz WYŁĄCZNIE jednym obiektem JSON zgodnym z tym JSON Schema "
        "(bez komentarzy i tekstu poza JSON-em):\n"
        + json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )
    attempt: Messages = list(messages)
    if add_schema:
        attempt.append({"role": "system", "content": instruction})
    for retry in range(2):  # pierwsza próba + 1 ponowienie
        content = llm.invoke(attempt).text
        try:
            return parse_json_reply(content, schema)
        except (ValidationError, StructuredOutputError) as err:
            if retry == 1:
                # Początek surowej odpowiedzi – żeby dało się zobaczyć, co model zepsuł.
                reason = err.errors()[0]["msg"] if isinstance(err, ValidationError) else str(err)
                raise StructuredOutputError(
                    f"niepoprawny JSON po ponowieniu ({reason}); odpowiedź modelu: {content[:300]!r}"
                ) from err
            attempt = [
                *attempt,
                {"role": "assistant", "content": content},
                {
                    "role": "user",
                    "content": f"Ten JSON jest niepoprawny: {err}. {RETRY_HINT} Popraw go.",
                },
            ]
    raise AssertionError("unreachable")


_MODES: dict[str, Callable[[BaseChatModel, Messages, type[Any], bool], Any]] = {
    "native": _native,
    "prompt": _prompt,
}


# --------------------------------------------------------------------------- cache trybu


def _cache_key(settings: Settings) -> str:
    return f"{settings.llm_base_url}|{settings.llm_model}"


def _read_cache() -> dict[str, Any]:
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def cached_mode(settings: Settings) -> str | None:
    """Tryb zapisany w cache dla bieżącego base_url + model (None, jeśli brak)."""
    return _read_cache().get(_cache_key(settings), {}).get("mode")


def _save_mode(settings: Settings, mode: str) -> None:
    cache = _read_cache()
    cache[_cache_key(settings)] = {"mode": mode}
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def reset_cache() -> bool:
    """Usuwa cache wykrytych trybów. Zwraca True, jeśli plik istniał."""
    existed = CACHE_PATH.exists()
    CACHE_PATH.unlink(missing_ok=True)
    return existed


# --------------------------------------------------------------------------- łańcuch trybów


def complete_structured(
    llm: BaseChatModel,
    settings: Settings,
    messages: Messages,
    schema: type[T],
    add_schema: bool = True,
) -> tuple[T, str]:
    """Zwraca (obiekt zgodny ze `schema`, nazwa trybu, który zadziałał).

    `add_schema=False`, gdy wiadomości już zawierają JSON Schema (prompty Ragas).
    """
    if settings.structured_output != "auto":
        order: tuple[str, ...] = (settings.structured_output,)
        start_mode = None
    else:
        start_mode = cached_mode(settings)
        order = (
            AUTO_ORDER[AUTO_ORDER.index(start_mode) :] if start_mode in AUTO_ORDER else AUTO_ORDER
        )

    unavailable: set[str] = set()
    chain: list[str] = []  # do jednej linii logu, np. "native niedostępny → prompt"
    errors: list[str] = []
    for mode in order:
        try:
            result = _MODES[mode](llm, messages, schema, add_schema)
        except APIStatusError as err:
            if err.status_code not in UNSUPPORTED_STATUS:
                raise  # np. 500/503 – awaria serwera, a nie brak funkcji
            unavailable.add(mode)
            chain.append(f"{mode} niedostępny")
            errors.append(f"{mode}: HTTP {err.status_code} {err.message[:150]}")
            log.debug("structured output: %s niedostępny: %s", mode, err.message)
            continue
        except (ValidationError, StructuredOutputError, OutputParserException) as err:
            chain.append(f"{mode} nieudany")
            errors.append(f"{mode}: {str(err)[:450]}")
            log.debug("structured output: %s – niepoprawna odpowiedź: %s", mode, err)
            continue

        if settings.structured_output == "auto":
            # Najwyższy tryb, który serwer obsługuje (pojedyncze nieudane odpowiedzi go nie obniżają).
            best = next(m for m in order if m not in unavailable)
            if best != start_mode:
                _save_mode(settings, best)
                log.info(
                    "structured output: %s (zapisano tryb %s w %s)",
                    " → ".join([*chain, mode]),
                    best,
                    CACHE_PATH,
                )
            elif chain:
                log.info("structured output: %s", " → ".join([*chain, mode]))
        return result, mode
    raise StructuredOutputError("żaden tryb structured output nie zadziałał:\n" + "\n".join(errors))
