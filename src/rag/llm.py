"""Modele LangChain: chat (`ChatOpenAI`) i embeddingi (`OpenAIEmbeddings`).

Oba klienty mówią protokołem OpenAI i dostają własny `base_url` z `.env`, więc ten sam kod
działa z lokalną Ollamą i z Gemini (endpoint zgodny z OpenAI).
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from rag.config import Settings


def chat_model(settings: Settings, max_tokens: int | None = None) -> ChatOpenAI:
    """Model czatu dla `LLM_MODEL`.

    `reasoning_effort="none"` wyłącza thinking w qwen3.5 (Ollama mapuje go na `think=false`).
    Bez tego model generuje setki tokenów „rozumowania” przed odpowiedzią.

    `max_retries=0`: przy lokalnej Ollamie ponawianie tylko wydłuża czekanie na błąd,
    a błędy chcemy zobaczyć od razu (np. 501 przy braku structured output).

    `max_tokens` ogranicza długość odpowiedzi. Idzie przez `extra_body`, bo LangChain wysyła
    `max_completion_tokens`, a Ollama ten parametr ignoruje.
    """
    return ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        temperature=settings.llm_temperature,
        reasoning_effort=settings.llm_reasoning_effort or None,
        max_retries=0,
        extra_body={"max_tokens": max_tokens} if max_tokens else None,
        use_responses_api=False,  # Ollama i Gemini obsługują chat completions
    )


def embedding_model(settings: Settings) -> OpenAIEmbeddings:
    """Model embeddingów dla `EMBED_MODEL` (może wskazywać na innego providera niż LLM).

    `check_embedding_ctx_length=False`: domyślnie LangChain dzieli tekst tokenizerem OpenAI
    i wysyła numery tokenów, a serwery inne niż OpenAI oczekują zwykłego tekstu.
    """
    return OpenAIEmbeddings(
        model=settings.embed_model,
        base_url=settings.embed_base_url,
        api_key=settings.embed_api_key,
        check_embedding_ctx_length=False,
        chunk_size=32,  # ile tekstów w jednym żądaniu
        max_retries=1,
    )
