"""Reranking: cross-encoder przesortowuje kandydatów z retrievalu (`RERANK=cross`).

Dlaczego: bi-encoder (embedding) koduje pytanie i chunk osobno, a BM25 liczy wspólne słowa.
Cross-encoder czyta pytanie i chunk RAZEM i zwraca jedną liczbę: jak bardzo ten chunk
odpowiada na to pytanie. Jest dokładniejszy, ale wolny (jedno przejście modelu na parę), więc
stosujemy go tylko do kilkunastu kandydatów: `retrieve()` pobiera `RERANK_CANDIDATES` (np. 20)
chunków zwykłym retrievalem (dense albo hybrid, z filtrem scen), a reranking wybiera z nich top-k.

Model działa lokalnie przez `fastembed` (ONNX, CPU), bez Ollamy. Pierwsze użycie pobiera go
do cache fastembed. Domyślny `BAAI/bge-reranker-v2-m3-int8` jest wielojęzyczny (polski)
i zajmuje ok. 0,6 GB.

Sceny przypięte filtrem `SCENE_FILTER=pin` zostają na początku: reranking sortuje je między sobą
i osobno resztę. Cross-encoder nie wie, że „scena 54” w pytaniu to twarde wskazanie źródła.

`Hit.score` po rerankingu to wynik cross-encodera (logit, może być ujemny), a nie cosinus ani RRF.

Długość pary (pytanie + chunk) obcinamy do `MAX_TOKENS`. fastembed domyślnie przyjmuje limit modelu
(8192 dla bge-m3), a kandydaci są liczeni w porcjach dopełnianych do najdłuższego – jedna scena
z 1500 tokenami spowalniała całe pytanie do kilku minut na CPU. 512 tokenów mieści ~90% scen
(mediana 203); w dłuższych reranker widzi początek: nagłówek, postacie i pierwsze akapity.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # tylko dla typów: retrieve.py importuje ten moduł
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    from rag.retrieve import Hit

MAX_TOKENS = 512  # limit długości pary pytanie + chunk (jak przy treningu bge-reranker)


@lru_cache(maxsize=2)
def _cross_encoder(model_name: str) -> TextCrossEncoder:
    """Ładuje model raz na proces (ładowanie trwa kilka sekund, pierwsze – także pobieranie)."""
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    try:
        model = TextCrossEncoder(model_name=model_name)
    except ValueError as e:
        supported = [m["model"] for m in TextCrossEncoder.list_supported_models()]
        raise ValueError(
            f"RERANK_MODEL={model_name!r} nie jest obsługiwany przez fastembed. "
            f"Dostępne: {', '.join(supported)}"
        ) from e
    model.model.tokenizer.enable_truncation(max_length=MAX_TOKENS)  # obcinamy chunk, nie pytanie
    return model


def score_pairs(query: str, texts: list[str], model_name: str) -> list[float]:
    """Trafność każdego tekstu względem pytania (im wyżej, tym lepiej)."""
    if not texts:
        return []
    return [float(s) for s in _cross_encoder(model_name).rerank(query, texts)]


def rerank(
    query: str,
    hits: list[Hit],
    k: int,
    model_name: str,
    pinned_scenes: Iterable[str] = (),
    texts: list[str] | None = None,
) -> list[Hit]:
    """Top-k kandydatów po rerankingu; chunki przypiętych scen (pole `scena`) zostają na początku.

    `texts` – opcjonalnie inne teksty do scoringu niż `Hit.text` (np. z opisem zdarzenia,
    `EVENT_RERANK=prefix`); zwracane hity mają niezmieniony `text`.
    """
    scores = score_pairs(query, texts if texts is not None else [h.text for h in hits], model_name)
    scored = [replace(h, score=s) for h, s in zip(hits, scores, strict=True)]
    pinned = set(pinned_scenes)

    def order(hit: Hit) -> tuple[bool, float]:
        is_pinned = str(hit.metadata.get("scena")) in pinned
        return (not is_pinned, -hit.score)  # najpierw przypięte, w grupie malejąco po score

    return sorted(scored, key=order)[:k]
