"""Łańcuch trybów structured output i cache na dysku – na atrapie modelu LangChain (bez sieci)."""

from dataclasses import replace

import httpx
import pytest
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from openai import APIConnectionError, InternalServerError
from pydantic import BaseModel

from rag import structured
from rag.config import load_settings
from rag.structured import StructuredOutputError, cached_mode, complete_structured, extract_json


class Out(BaseModel):
    answer: str


class FakeLLM:
    """Atrapa modelu LangChain: native → błąd `native` albo wynik, prompt → `prompt_replies`."""

    def __init__(self, prompt_replies=('{"answer": "42"}',) * 5, native=None):
        self.prompt_replies = list(prompt_replies)
        self.native = native or unsupported()
        self.calls: list[str] = []

    def with_structured_output(self, schema, method):
        assert method == "json_schema"
        return RunnableLambda(self._native)

    def _native(self, messages):
        self.calls.append("native")
        if isinstance(self.native, Exception):
            raise self.native
        return self.native

    def invoke(self, messages):
        self.calls.append("prompt")
        return AIMessage(self.prompt_replies.pop(0))


def unsupported() -> InternalServerError:
    """Odpowiedź serwera bez obsługi native (Ollama z runnerem MLX)."""
    response = httpx.Response(501, request=httpx.Request("POST", "http://x"))
    return InternalServerError("structured output is unavailable", response=response, body=None)


@pytest.fixture
def settings(monkeypatch, tmp_path):
    monkeypatch.setenv("STRUCTURED_OUTPUT", "auto")
    monkeypatch.setattr(structured, "CACHE_PATH", tmp_path / "structured_output.json")
    return load_settings(env_file=None)


def test_native_unavailable_falls_back_to_prompt_and_caches_it(settings):
    llm = FakeLLM()
    result, mode = complete_structured(llm, settings, [], Out)
    assert (result.answer, mode) == ("42", "prompt")
    assert llm.calls == ["native", "prompt"]
    assert cached_mode(settings) == "prompt"


def test_cache_skips_unavailable_native_in_next_process(settings):
    complete_structured(FakeLLM(), settings, [], Out)
    llm = FakeLLM()  # „nowy proces”: nowa atrapa, ten sam plik cache
    complete_structured(llm, settings, [], Out)
    assert llm.calls == ["prompt"]


def test_invalid_native_answer_falls_back_but_keeps_native_in_cache(settings):
    llm = FakeLLM(native=OutputParserException("to nie JSON"))
    _, mode = complete_structured(llm, settings, [], Out)
    assert mode == "prompt"
    assert cached_mode(settings) == "native"  # serwer obsługuje native, zawiodła jedna odpowiedź


def test_native_result_is_returned(settings):
    llm = FakeLLM(native=Out(answer="ok"))
    result, mode = complete_structured(llm, settings, [], Out)
    assert (result.answer, mode, llm.calls) == ("ok", "native", ["native"])


def test_connection_error_is_not_treated_as_unsupported(settings):
    llm = FakeLLM(native=APIConnectionError(request=httpx.Request("POST", "http://x")))
    with pytest.raises(APIConnectionError):
        complete_structured(llm, settings, [], Out)
    assert cached_mode(settings) is None


def test_prompt_mode_retries_once_on_invalid_json(settings):
    replies = ("nie json", '```json\n{"answer": "a"}\n```')
    llm = FakeLLM(prompt_replies=replies)
    prompt_only = replace(settings, structured_output="prompt")
    result, mode = complete_structured(llm, prompt_only, [], Out)
    assert (result.answer, mode) == ("a", "prompt")
    assert llm.calls == ["prompt", "prompt"]
    assert cached_mode(settings) is None  # tryb wymuszony w .env nie trafia do cache


def test_reset_cache(settings):
    complete_structured(FakeLLM(), settings, [], Out)
    assert structured.reset_cache() is True
    assert cached_mode(settings) is None
    assert structured.reset_cache() is False


def test_extract_json():
    assert extract_json('Oto wynik: {"a": 1} dzięki') == '{"a": 1}'
    with pytest.raises(StructuredOutputError):
        extract_json("brak")


# Surowe odpowiedzi qwen3.5 (4b i 9b) z E1/E2: polski cudzysłów zamknięty zwykłym ".
BROKEN_QUOTE = (
    '{\n  "answer": "Zdanie „to nie jest nasza sprawa" mówi Filip [3].",\n  "citations": [3]\n}'
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ('"Zdanie „to nie jest nasza sprawa" mówi"', '"Zdanie „to nie jest nasza sprawa” mówi"'),
        ('"Dzieje się „pod kościołem" [3]."', '"Dzieje się „pod kościołem” [3]."'),
        ('"Poprawny „cytat” zostaje"', '"Poprawny „cytat” zostaje"'),
        ('"Escapowany „cytat\\" zostaje"', '"Escapowany „cytat\\" zostaje"'),
    ],
)
def test_repair_quotes(raw, expected):
    assert structured.repair_quotes(raw) == expected


def test_prompt_mode_repairs_quotes_without_second_call(settings):
    llm = FakeLLM(prompt_replies=(BROKEN_QUOTE,))
    prompt_only = replace(settings, structured_output="prompt")
    result, mode = complete_structured(llm, prompt_only, [], Out)
    assert result.answer == "Zdanie „to nie jest nasza sprawa” mówi Filip [3]."
    assert llm.calls == ["prompt"]  # naprawa lokalna, bez ponownego pytania modelu


def test_valid_json_with_escaped_quote_is_not_repaired():
    text = '{"answer": "Cytat „nauczkę\\" w tekście"}'
    assert structured.parse_json_reply(text, Out).answer == 'Cytat „nauczkę" w tekście'


def test_prompt_mode_error_shows_model_reply(settings):
    llm = FakeLLM(prompt_replies=("nie json",) * 2)
    prompt_only = replace(settings, structured_output="prompt")
    with pytest.raises(StructuredOutputError, match="odpowiedź modelu: 'nie json'"):
        complete_structured(llm, prompt_only, [], Out)


class Items(BaseModel):
    items: list[dict]


@pytest.mark.parametrize("raw", ['[{"a": 1}, {"a": 2}]', '```json\n[{"a": 1}, {"a": 2}]\n```'])
def test_bare_list_is_wrapped_for_single_field_schema(raw):
    """qwen3.5 w metrykach Ragas zwraca samą listę zamiast obiektu z jednym polem."""
    assert structured.parse_json_reply(raw, Items).items == [{"a": 1}, {"a": 2}]


def test_object_reply_with_list_inside_is_not_wrapped():
    assert structured.parse_json_reply('{"items": [{"a": 1}]}', Items).items == [{"a": 1}]


def test_schema_is_not_repeated_when_already_in_messages(settings, monkeypatch):
    sent = []
    llm = FakeLLM()
    monkeypatch.setattr(llm, "invoke", lambda m: sent.append(m) or AIMessage('{"answer": "a"}'))
    prompt_only = replace(settings, structured_output="prompt")
    complete_structured(llm, prompt_only, [{"role": "user", "content": "x"}], Out, add_schema=False)
    assert sent == [[{"role": "user", "content": "x"}]]
