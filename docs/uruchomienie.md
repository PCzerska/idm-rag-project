# Uruchomienie wersji końcowej (E9)

Wersja końcowa systemu „Ministranci” to **E9**: hybrid search + filtr scen + reranking + prompt
`premise` + liczenie i listy scen w kodzie + graf scenariusza
([wersje.md](wersje.md), [schematy.md](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa)).
Ustawienia są w `.env.e9.example`.

## 1. Przygotowanie (raz)

Scenariusz (PDF) musi leżeć w `data/raw/` (nie jest w repozytorium).

**macOS / Linux**

```bash
uv sync
cp .env.e9.example .env          # na Linuksie zmień LLM_MODEL na qwen3.5:4b
ollama pull qwen3.5:4b-mlx       # Linux: qwen3.5:4b
ollama pull qwen3-embedding:0.6b
make up                          # Qdrant w Dockerze (albo QDRANT_URL=local:./.qdrant w .env)
uv run python prepare_data.py --in data/raw --out data/processed
uv run rag ingest data/processed/chunks.jsonl --collection scenariusz_sceny --recreate
uv run rag check                 # wszystko na zielono, „Okno kontekstu: 16384”
```

**Windows (`cmd`), także bez działającego GPU**

```bat
py -m uv sync
copy .env.e9.example .env
rem w .env zmień LLM_MODEL=qwen3.5:4b, a bez Dockera QDRANT_URL=local:./.qdrant
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
py -m uv run python prepare_data.py --in data/raw --out data/processed
py -m uv run rag ingest data/processed/chunks.jsonl --collection scenariusz_sceny --recreate
py -m uv run rag check
```

Ollama musi mieć okno kontekstu 16384 (inaczej długi kontekst jest obcinany – README, „Okno
kontekstu Ollamy”). Na Windowsie: zamknij Ollamę w zasobniku (Quit) i w osobnym oknie, które
zostaje otwarte:

```bat
set OLLAMA_CONTEXT_LENGTH=16384
rem tylko gdy GPU zgłasza błędy CUDA (stary sterownik) – liczenie na CPU:
set CUDA_VISIBLE_DEVICES=-1
ollama serve
```

`ollama ps` po pierwszym pytaniu powinien pokazać kontekst 16384. Ikona w zasobniku po restarcie
komputera uruchamia Ollamę z ustawieniami domyślnymi (kontekst 4096) – wtedy powtórz krok wyżej.

## 2. Pytania

```bash
uv run rag ask "W których scenach pojawia się kominiarka?"     # lista z grafu (E8)
uv run rag ask "Ile scen dzieje się w nocy?"                    # liczenie po nagłówkach (E6)
uv run rag ask "Dlaczego Filip zabiera psa Staruszkowi?" --show-context
uv run rag agent "W ilu scenach ministranci wyją jak wilki?"   # agent z narzędziami (etap E3)
```

Na Windowsie przed każdą komendą `py -m uv run` zamiast `uv run`. Czas odpowiedzi: ~50 s na
pytanie na MacBooku (reranking na CPU, dodatkowe wywołania LLM przy listach); bez GPU dłużej.

## 3. Pomiar

```bash
make eval ARGS="--generate --split dev"     # Windows: py -m uv run rag eval --golden eval/pytania.jsonl --generate --split dev
uv run rag grade eval/results/<wynik>_ocena.csv
```

Zbiór `test` uruchamiamy tylko raz dla gotowej wersji (`--split test`) – zasady w
[ewaluacja.md](ewaluacja.md). Pomiary referencyjne: `eval/baseline/E9.*`, `E9_test.*`.
