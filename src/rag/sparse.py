"""Wektory sparse BM25 zapisywane w Qdrancie obok embeddingów (wektor nazwany `bm25`).

BM25 = Σ po słowach pytania: idf(t) · tf(t, d)·(k1+1) / (tf + k1·(1 − b + b·|d|/avg|d|)).
Dzielimy go między ingest a Qdranta:
- przy ingeście liczymy część zależną od dokumentu (nasycenie tf i normalizacja długości) i zapisujemy
  jako wartości wektora sparse chunka (`document_vectors`),
- `idf` liczy Qdrant z całej kolekcji (`Modifier.IDF` w `store.ensure_collection`), więc dodanie
  chunków nie wymaga przeliczania starych,
- wektor pytania ma wagę 1 dla każdego słowa (`query_vector`), więc iloczyn skalarny w Qdrancie
  daje dokładnie wynik BM25.

Słowo → indeks wektora: CRC32 rdzenia (stabilny między procesami, w odróżnieniu od `hash()`),
bez słownika do przechowywania. Kolizje są możliwe, ale przy kilku tysiącach słów pomijalne.

Tokenizacja jest nasza, nie `Qdrant/bm25` z fastembed: angielski stemmer psuje polską fleksję.
Numery mają dwie pułapki: nagłówek chunka („Scena 54 | … | scenariusz, s. 54-55”) zawiera numery
stron, a numer sceny i numer strony to dla BM25 ten sam token „54”. Dlatego odwołania do stron
(`s. 54-55`) wycinamy, a wzmianki o scenach („scena 117*”, „sceny 43–45”) zamieniamy na osobne
tokeny `scn117`, `scn43`, `scn44`, `scn45` (gwiazdki pomijamy: 117, 117* i 117** to jedna sekwencja).
"""

from __future__ import annotations

import re
import zlib
from collections import Counter

from qdrant_client import models

from rag.query_parse import SCENE_MENTION, extract_scenes

BM25_K1 = 1.5
BM25_B = 0.75
STEM_LEN = 5  # rdzeń = pierwsze 5 liter (grube dopasowanie polskiej odmiany)

_PAGES = re.compile(r"\bs\.\s*\d+(?:\s*[-–]\s*\d+)?", re.IGNORECASE)  # „s. 54”, „s. 54-55”
_FOLD = str.maketrans("ąćęłńóśźż", "acelnoszz")
_STOP = frozenset(
    "i w z na do po nie sie to ze za od o u a oraz czy jak jaki jaka jakie jakim jakiej ktory ktora "
    "ktore kto co ile gdzie kiedy dlaczego czemu jest sa byl byla bylo ten ta te tym tej tego dla "
    "scena sceny scenie scenach scen scene sceną".split()
)


def scene_token(number: str) -> str:
    """Token numeru sceny: `117*` → `scn117`, `13A` → `scn13a` (inny niż token liczby „117”)."""
    return "scn" + number.rstrip("*").lower()


def tokenize(text: str) -> list[str]:
    """Tokeny scen (`scn54`), potem rdzenie słów: małe litery, bez polskich znaków, bez stron.

    Pozostałe numery (np. w dialogach) zostają w całości.
    """
    text = _PAGES.sub(" ", text)
    out = [scene_token(n) for n in extract_scenes(text)]
    text = SCENE_MENTION.sub(" ", text)
    for tok in re.findall(r"[a-z0-9]+", text.lower().translate(_FOLD)):
        if tok in _STOP or (len(tok) < 2 and not tok.isdigit()):
            continue
        out.append(tok[:STEM_LEN] if tok.isalpha() else tok)
    return out


def term_index(token: str) -> int:
    """Indeks słowa w wektorze sparse (CRC32 – ten sam w każdym procesie)."""
    return zlib.crc32(token.encode("utf-8"))


def _to_sparse(weights: dict[int, float]) -> models.SparseVector:
    indices = sorted(weights)
    return models.SparseVector(indices=indices, values=[weights[i] for i in indices])


def document_vectors(texts: list[str]) -> list[models.SparseVector]:
    """Wektory sparse chunków: waga słowa = nasycone tf z normalizacją długości (bez idf).

    Średnią długość liczymy z chunków podanych w tym wywołaniu (jeden ingest).
    """
    docs = [tokenize(t) for t in texts]
    avg_len = (sum(len(d) for d in docs) / len(docs)) if docs else 1.0
    avg_len = avg_len or 1.0
    vectors = []
    for doc in docs:
        norm = BM25_K1 * (1 - BM25_B + BM25_B * len(doc) / avg_len)
        weights: dict[int, float] = {}
        for token, tf in Counter(doc).items():
            idx = term_index(token)
            weights[idx] = weights.get(idx, 0.0) + tf * (BM25_K1 + 1) / (tf + norm)
        vectors.append(_to_sparse(weights))
    return vectors


def query_vector(text: str) -> models.SparseVector | None:
    """Wektor sparse pytania (waga 1 na słowo); `None`, gdy po tokenizacji nic nie zostało."""
    tokens = tokenize(text)
    if not tokens:
        return None
    return _to_sparse({term_index(t): 1.0 for t in tokens})
