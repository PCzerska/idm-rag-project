"""Hybrid search: dense (embeddingi z Qdranta) + BM25 (w pamięci), fuzja RRF – TODO(hybrid) z `retrieve.py`.

Dlaczego tak, a nie wektory sparse w Qdrancie (fastembed): bez nowych zależności, bez ponownego
ingestu i ze stemmingiem „po prefiksie” dla polskiego (angielski stemmer `Qdrant/bm25` psuje fleksję).
Korpus to kilkaset krótkich chunków pobranych raz z kolekcji, więc BM25 liczymy w pamięci.

BM25 łapie dokładne słowa i nazwy („Lwów”, „kominiarka”, imię psa), z którymi embeddingi radzą sobie
słabo. Wyniki obu rankingów łączy RRF: score = Σ 1 / (60 + pozycja). `Hit.score` w trybie hybrydowym
to więc score RRF (kilka setnych), a nie podobieństwo kosinusowe.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Collection

from qdrant_client import QdrantClient, models

from rag.store import search

RRF_K = 60
CANDIDATES = 20  # ilu kandydatów bierzemy z każdego rankingu przed fuzją (min.; przy dużym k 4·k)
BM25_K1 = 1.5
BM25_B = 0.75
STEM_LEN = 5  # rdzeń = pierwsze 5 liter (grube dopasowanie polskiej odmiany)

_FOLD = str.maketrans("ąćęłńóśźż", "acelnoszz")
_STOP = frozenset(
    "i w z na do po nie sie to ze za od o u a oraz czy jak jaki jaka jakie jakim jakiej ktory ktora "
    "ktore kto co ile gdzie kiedy dlaczego czemu jest sa byl byla bylo ten ta te tym tej tego dla "
    "scena sceny scenie scenach scen scene sceną".split()
)


def tokenize(text: str) -> list[str]:
    """Małe litery, bez polskich znaków, rdzenie słów; numery zostają w całości."""
    out: list[str] = []
    for tok in re.findall(r"[a-z0-9]+", text.lower().translate(_FOLD)):
        if tok in _STOP or (len(tok) < 2 and not tok.isdigit()):
            continue
        out.append(tok[:STEM_LEN] if tok.isalpha() else tok)
    return out


class BM25:
    """Okapi BM25 na liście zatokenizowanych dokumentów."""

    def __init__(self, docs: list[list[str]]):
        self.tf = [Counter(d) for d in docs]
        self.length = [len(d) for d in docs]
        self.avg = (sum(self.length) / len(docs)) if docs else 1.0
        df: Counter[str] = Counter()
        for tf in self.tf:
            df.update(tf.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query_tokens: list[str]) -> list[float]:
        out = []
        for tf, length in zip(self.tf, self.length, strict=True):
            s = 0.0
            for t in set(query_tokens):
                f = tf.get(t, 0)
                if f:
                    s += (
                        self.idf[t]
                        * f
                        * (BM25_K1 + 1)
                        / (f + BM25_K1 * (1 - BM25_B + BM25_B * length / self.avg))
                    )
            out.append(s)
        return out


_CORPUS: dict[tuple[int, str], tuple[list[models.Record], BM25]] = {}


def _corpus(client: QdrantClient, collection: str) -> tuple[list[models.Record], BM25]:
    """Chunki kolekcji (z pełnym payloadem) i indeks BM25 – liczone raz na proces."""
    key = (id(client), collection)
    if key not in _CORPUS:
        records: list[models.Record] = []
        offset = None
        while True:
            points, offset = client.scroll(
                collection_name=collection,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            records.extend(points)
            if offset is None:
                break
        _CORPUS[key] = (
            records,
            BM25([tokenize(str((r.payload or {}).get("text", ""))) for r in records]),
        )
    return _CORPUS[key]


def hybrid_search(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    k: int,
    query: str,
    query_filter: models.Filter | None = None,
    include_scenes: Collection[str] | None = None,
    exclude_scenes: Collection[str] | None = None,
) -> list[models.ScoredPoint]:
    """Top-k po fuzji RRF rankingu dense i BM25. Ograniczenia na sceny stosujemy do obu rankingów."""
    cand = max(CANDIDATES, 4 * k)
    dense = search(client, collection, vector, k=cand, query_filter=query_filter)
    records, bm25 = _corpus(client, collection)
    tokens = tokenize(query)
    scores = bm25.scores(tokens) if tokens else [0.0] * len(records)

    def allowed(rec: models.Record) -> bool:
        scena = str((rec.payload or {}).get("scena"))
        return (not include_scenes or scena in include_scenes) and not (
            exclude_scenes and scena in exclude_scenes
        )

    lexical = sorted(
        (i for i, s in enumerate(scores) if s > 0 and allowed(records[i])), key=lambda i: -scores[i]
    )
    fused: dict = {}
    for rank, p in enumerate(dense, 1):
        fused[p.id] = [1 / (RRF_K + rank), p.payload]
    for rank, i in enumerate(lexical[:cand], 1):
        rec = records[i]
        entry = fused.setdefault(rec.id, [0.0, rec.payload])
        entry[0] += 1 / (RRF_K + rank)
    top = sorted(fused.items(), key=lambda kv: -kv[1][0])[:k]
    return [
        models.ScoredPoint(id=pid, version=0, score=score, payload=payload)
        for pid, (score, payload) in top
    ]
