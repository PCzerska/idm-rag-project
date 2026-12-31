# AGENTS.md

Kontekst dla agentów kodujących (Claude Code, Codex, Cursor, Copilot…) pracujących w tym repo.
Czytaj w całości przed zmianami. Instrukcje dla ludzi: `README.md` (starter od prowadzących)
i `docs/` (projekt „Ministranci”).

## Cel projektu

RAG nad scenariuszem filmu na kurs „Inżynieria dużych modeli językowych” (WEiTI PW). Priorytetem jest
**czytelność dydaktyczna**: student ma zrozumieć cały przepływ, czytając kod. Wybieraj proste,
jawne rozwiązania zamiast sprytnych abstrakcji. Repo musi działać na laptopach 8–16 GB
(macOS/Windows/Linux).

## Projekt na starterze

Repo to starter z kursu rozwijany w projekt **„Ministranci”**: RAG nad scenariuszem filmu (PDF).
Scenariusz jest dzielony na sceny poza starterem (`prepare_data.py` → `screenplay.py`,
1 scena = 1 chunk), a ingest wczytuje gotowe chunki (`prepared.py`). Ścieżka startera
(loadery PDF/MD/TXT, normalizacja, strategie chunkingu) jest usunięta – README nadal ją opisuje.
LLM, embeddingi, structured output i agent działają przez **LangChain**, ocena treści odpowiedzi
przez **Ragas**. Dokumentacja projektu: `docs/` (przepływ danych, notatki
o danych, ewaluacja, złoty zbiór, zestawienie pomiarów, schematy wersji E1–E9, krótki przegląd
wersji i ich wyników `docs/wersje.md`, podsumowanie etapu chunków, TODO). Etapy „RAG na chunkach scen” (E1–E7) i GraphRAG (E8–E9) są zamknięte; **wersja
końcowa to E9** (E7 + listy scen z grafu + sceny zdarzeń w retrievalu, `docs/schematy.md`).
Nowe pomiary porównujemy z E9.

## Architektura

```
prepare_data.py ──► screenplay.py          PDF scenariusza → data/processed/chunks.jsonl
cli.py ──► ingest.py ──► prepared.py (.jsonl → Document) ──► embeddings.py ──► store.py (Qdrant)
   ├─► generate.py ──► retrieve.py ──► embeddings.py, store.py
   │        │              ├─► scenes.py (SCENE_FILTER) ──► query_parse.py, hybrid.py (RETRIEVAL)
   │        │              │                                  └─► sparse.py (BM25), store.py
   │        │              ├─► rerank.py (RERANK, cross-encoder przez fastembed)
   │        │              ├─► query_rewrite.py (QUERY_REWRITE: rewrite / HyDE) ──► llm.py
   │        │              └─► filters.py (rag ask --filter, parametr `postac` agenta)
   │        ├─► scene_count.py (SCENE_COUNT: „ile scen…” liczy kod po metadanych) ──► store.py
   │        ├─► scene_list.py (LIST_MODE: „w których scenach…” – model ocenia każdą scenę osobno)
   │        ├─► decompose.py (SPLIT_QUESTIONS: podpytania pytania dwuczęściowego, osobny retrieval)
   │        └────────► structured.py ──► llm.py (ChatOpenAI / OpenAIEmbeddings, base_url z .env)
   ├─► agent.py ────► create_agent (LangChain), narzędzia: search_docs (retrieve.py),
   │                  get_scene i find_scenes (scene_tools.py), llm.py; `rag eval --agent` (etap E3 kursu);
   │                  AGENT_HINTS: podpowiedzi przy pustym / za szerokim wyniku i powtórzonym get_scene
   ├─► eval.py ─────► retrieve.py, generate.py, store.describe_collection (opis eksperymentu)
   ├─► judge.py ────► metryki Ragas (rejudge, eval --judge) na structured.py + kalibracja z grade.py
   ├─► grade.py ────► arkusz ręcznej oceny (CSV) → dokładność, przyczyny błędów
   └─► check.py ────► wszystko powyżej (smoke test)
graph.py ──► characters.py, ingest.py     graf scenariusza z metadanych (GraphRAG etap 1, networkx)
   ├─► graph_answers.py (GRAPH_ANSWERS)  listy scen / kontekst z grafu; woła go generate.py (etap 3)
   ├─► entities.py                       postacie i przedmioty scen z graph/encje_sceny.jsonl (etap 2)
   ├─► graph_text.py                     treść scen: kwestie i opisy akcji jako węzły (etap 4)
   ├─► events.py                         zdarzenia z relacjami z graph/zdarzenia_sceny.jsonl (etap 5)
   └─► event_search.py (GRAPH_EVENTS)    sceny zdarzeń podobnych do pytania jako kandydaci; woła retrieve.py (etap 6)
config.py – jedyne źródło ustawień (dataclass `Settings` z .env)
scripts/convert_questions.py – eval/pytania_ministranci.jsonl → eval/pytania.jsonl
scripts/summ.py – zestawienie pomiarów retrievalu z eval/results/ obok siebie
```

Kluczowe kontrakty:
- **Chunk payload** w Qdrancie: `text`, `source`, `page`|`section`, `source_ids` (lista), `chunking`,
  `chunk_index`, `embed_model`. Dwa wektory nazwane: `dense` (embeddingi) i sparse `bm25`
  (`sparse.py`: tf z normalizacją długości liczone przy ingeście, idf liczy Qdrant – `Modifier.IDF`).
  Zmiana tokenizacji w `sparse.py` = ponowny ingest (`make ingest ARGS=--recreate`); kolekcja
  bez `bm25` jest odrzucana z takim komunikatem.
  Chunki scen (`chunking="prepared"`) mają zamiast `page`/`section` metadane sceny: `scena`,
  `obiekt`, `wn_pl`, `pora`, `strona`, `strona_do`, `postacie` (opis: `docs/przeplyw_danych.md`).
- **`source_ids`** są niezależne od chunkingu (`plik.pdf#p3`, `plik.md#Sekcja`, `plik.txt`;
  w projekcie sceny: `scenariusz#s12`, `scenariusz#s117*`); złote zbiory w `eval/*.jsonl` się
  do nich odwołują. Zmiana formatu = aktualizacja złotych zbiorów.
- **Złoty zbiór projektu**: źródłem jest `eval/pytania_ministranci.jsonl` (edytowany ręcznie),
  `eval/pytania.jsonl` generuje `scripts/convert_questions.py` – nie edytuj go ręcznie.
  `tags = [kategoria, trudnosc, typ]`, `split` = `dev` | `test` (test tylko do pomiaru końcowego).
- **Wynik ewaluacji** zaczyna się od bloku `experiment` (chunking i embeddingi odczytane
  z kolekcji, LLM, top-k, commit); każdy wiersz ma `retrieved` (ranking). Pomiary referencyjne
  leżą w `eval/baseline/` (w gicie; `agent.*` = `rag eval --agent`), bieżące w `eval/results/`
  (poza gitem). Szczegóły:
  `docs/ewaluacja.md`.
- **Tryby retrievalu** (`docs/przeplyw_danych.md`): `RETRIEVAL=vector|hybrid` (hybrid = dense +
  BM25 w jednym zapytaniu do Qdranta, fuzja RRF; `Hit.score` to wtedy score RRF, nie cosinus)
  i `SCENE_FILTER=off|pin|only` (numer sceny z pytania → filtr po polu `scena`), opcjonalnie
  `RERANK=off|cross` (cross-encoder na `RERANK_CANDIDATES` kandydatach, przypięte sceny zostają
  na początku; `Hit.score` to wtedy wynik cross-encodera) i `QUERY_REWRITE=off|rewrite|hyde`
  (LLM przepisuje pytanie do embeddingu/BM25; filtr scen, reranking i generacja dostają
  oryginał). Domyślnie `vector` + `off` + `off` + `off`.
  Wszystkie trafiają do bloku `experiment` wyniku ewaluacji.
- **Liczenie scen** (`SCENE_COUNT=off|meta`, `scene_count.py`): „ile scen…” o nagłówki liczy kod
  po payloadzie wszystkich scen, bez LLM (`RagResult.mode` = `count`, `hits` może być więcej niż k).
  Niezrozumiane słowo w pytaniu = zwykły RAG; nie dopisuj do `_FILLER` słów zmieniających sens.
- **Listy scen** (`LIST_MODE=off|per_scene`, `scene_list.py`): na pytania, których całą odpowiedzią
  jest zbiór scen, model ocenia osobno każdą z `LIST_CANDIDATES` scen (TAK/NIE + cytat), listę
  i liczbę składa kod (`RagResult.mode` = `per_scene`). Brak pasujących scen = zwykły RAG.
  Pierwsza linia odpowiedzi ma tylko liczbę i numery scen – czytają ją `count_ok` i `list_f1`.
- **Opcje zwykłej ścieżki** (`generate.py`, każda domyślnie wyłączona): `CONTEXT_ORDER=scene`
  (kontekst w kolejności scen; [n] odnoszą się do kontekstu po zmianie kolejności),
  `REFUSAL_RETRY=top` (po odmowie druga próba z `REFUSAL_RETRY_HITS` najlepszymi scenami, gdy
  score cross-encodera ≥ `REFUSAL_RETRY_MIN_SCORE`; przyjmowana tylko, gdy nie jest odmową)
  i `SPLIT_QUESTIONS=llm` (`decompose.py`: retrieval osobno dla każdego podpytania, odpowiedź na
  oryginalne pytanie). Opis i koszty: `docs/przeplyw_danych.md`.
- **Cytowania**: model zwraca numery fragmentów kontekstu (`Answer.citations`), mapowanie na źródła
  robi kod (`RagResult.cited_hits`). Nie każ modelowi przepisywać nazw plików.
- **Odmowę** rozpoznaje kod (`generate.is_refusal`: formuła odmowy w 1. zdaniu albo brak cytatów),
  nie model ani sam brak cytatów – małe modele dopisują `[1][2]` do odmów. Zmiana reguły =
  `rag rescore` pomiaru referencyjnego.
- **Structured output**: zawsze przez `structured.complete_structured()` (`auto`: native → prompt).
  Nie wywołuj `with_structured_output` ani `response_format` bezpośrednio – nie działają na Ollamie
  z runnerem MLX. Dlatego Ragas też dostaje własny adapter (`judge.JudgeLLM`), a nie `llm_factory`.
- **Sędzia** (`judge.py`): `answer_correctness` i `faithfulness` (Ragas) dopisywane do wierszy
  zapisanego wyniku, `JUDGE_MODEL` (domyślnie `LLM_MODEL`). Statystyki użycia Ragas są wyłączone
  (`RAGAS_DO_NOT_TRACK`) – nie włączaj ich. Ragas importuj tylko w `judge.py` (wolny import).
- **Graf** (`graph.py`, GraphRAG etap 1): `networkx` w pamięci, budowany z `chunks.jsonl`
  (bez Qdranta, bez LLM); węzły `scena:`/`postac:`/`miejsce:`, krawędzie `MOWI_W`, `DZIEJE_SIE_W`,
  `NASTEPNA`. Warianty imion scala tabela w `characters.py` (ręcznie sprawdzona – nie zgaduj
  podobieństwem nazw); chunki i pole `postacie` zostają bez zmian. Etap 2 (`entities.py`):
  `OBECNA_W`, `WSPOMNIANA_W`, `przedmiot: –POJAWIA_SIE_W→` z `graph/encje_sceny.jsonl` – to
  adnotacja zrobiona przez Claude przy czytaniu scen, nie wynik skryptu ani LLM w repo; nie
  generuj jej ponownie bez prośby, poprawki ręczne + `rag graph --sprawdz` (0 błędów). Plik leży
  poza `data/` (ingest wczytuje każdy `.jsonl` z `data/`). Synonimy przedmiotów: jawna tabela
  `ITEM_ALIASES` w `entities.py` (jak imiona). Etap 4 (`graph_text.py`): treść scen w grafie –
  węzły `kwestia:`/`akcja:` (`postac –MOWI→ kwestia`, `–W_SCENIE→ scena`, `NASTEPNY`), tekst
  sceny odtwarzalny z grafu słowo w słowo (`--sprawdz`); kod, który przegląda węzły, filtruje
  po `typ` (fragmenty nie mają `nazwa`). Etap 5 (`events.py`): zdarzenia z
  `graph/zdarzenia_sceny.jsonl` (`ROBI`, `DOTYCZY`, `OPISUJE`, `POWODUJE`) – też adnotacja Claude,
  te same zasady co etap 2 (bez regeneracji bez prośby, `--sprawdz` = 0 błędów).
  `GRAPH_EVENTS=off|fuse` (`event_search.py`): sceny `EVENT_TOP` zdarzeń najbliższych pytaniu
  (embedding opisu) dołączane do kandydatów przed rerankingiem; trafia do bloku `experiment`.
  `EVENT_RERANK=prefix` (wymaga `fuse` i `RERANK=cross`): opisy dopasowanych zdarzeń przed tekstem
  sceny tylko dla cross-encodera (`rerank_text`); `Hit.text` i kontekst modelu bez zmian.
- **Odpowiedzi z grafu** (`GRAPH_ANSWERS=off|lists|expand`, `graph_answers.py`): „w których /
  w ilu scenach jest X” – listę składa kod z grafu (`RagResult.mode` = `graph`, pierwsza linia
  jak w `per_scene`); `expand` – sceny z grafu jako kontekst pytań o przebieg (`graph+…`).
  Tylko jedna encja i same zrozumiane słowa (`_FILLER`), inaczej zwykły RAG; nie dopisuj do
  `_FILLER` słów zmieniających warunek.
- **Qdrant** obsługujemy przez `qdrant-client`, nie `langchain-qdrant`: potrzebny jest własny BM25
  (polskie rdzenie, numery scen), filtr scen i płaski payload, na którym stoją pomiary referencyjne.

## Komendy

```bash
make setup | pull | up | down          # środowisko
make check                             # smoke test (wymaga Ollamy i Qdranta)
make ingest [DATA=...] [ARGS=...]      # uv run rag ingest
make ask Q="..." | make agent Q="..."  # uv run rag ask / agent
make eval [ARGS=--generate]            # uv run rag eval --golden $(GOLDEN), domyślnie eval/pytania.jsonl
make eval ARGS="--generate --split dev --ids q031,q057"   # pomiar częściowy (tylko wybrane pytania)
uv run python scripts/summ.py [pliki]  # porównanie pomiarów (domyślnie eval/results/*_dev_*.json)
uv run rag grade <arkusz.csv>          # podsumowanie ręcznej oceny
uv run rag graph [--postac X | --miejsce Y | --przedmiot Z | --eksport graf.graphml]   # graf (GraphRAG)
uv run rag graph --sprawdz              # kontrola adnotacji scen (etap 2) i odtwarzalności treści (etap 4)
uv run rag graph --scena 42 | --kwestie FILIP [--przedmiot X]   # treść scen z grafu (etap 4)
uv run rag graph --zdarzenia FILIP | --zdarzenia --scena 42 | --przyczyny 79.1   # zdarzenia (etap 5)
uv run rag rescore <wynik.json>        # przelicz heurystyki bez pytania modelu
uv run rag rejudge <wynik.json>        # oceń odpowiedzi sędzią LLM (Ragas), bez ponownej generacji
uv run python scripts/convert_questions.py --force   # po zmianie pytania_ministranci.jsonl
make test                              # pytest, bez sieci – uruchamiaj po każdej zmianie
make lint                              # ruff check + ruff format --check (src, tests, scripts)
```

Przed zakończeniem pracy: `make lint && make test`. Jeśli zmieniasz retrieval, chunking albo prompt –
także `make eval` (na `--split dev`) i porównaj z pomiarami referencyjnymi w `eval/baseline/`: E1
(starter) i E9 (wersja końcowa = E7 + `GRAPH_ANSWERS=lists` + `GRAPH_EVENTS=fuse` `EVENT_TOP=10`,
gdzie E7 = E6 + `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm`, E6 = E5 + `SCENE_COUNT=meta`;
pełna lista zmiennych: `docs/schematy.md`, zestawienie: `docs/zestawienie.md`).

## Konwencje

- Python 3.12, `uv` (zależności tylko przez `uv add`), typy w sygnaturach, docstring w każdym
  module i publicznej funkcji. Ruff (`line-length = 100`).
- Docstringi, komentarze i komunikaty dla użytkownika **po polsku**, ale terminy techniczne
  **po angielsku**: embedding, chunk, chunking, retrieval, reranking, bag of words, prompt, tool calling.
  Nie tłumacz ich („osadzenie”, „fragmentacja” – źle).
- Małe moduły o jednej odpowiedzialności; nowe techniki jako osobne funkcje włączane flagą/ustawieniem,
  a nie przepisanie istniejących.
- Nowe ustawienie = pole w `Settings` + wpis w `.env.example` z komentarzem + opis w `docs/`.
- Testy jednostkowe nie mogą wymagać sieci, Ollamy ani Qdranta (atrapy jak w `tests/test_structured.py`,
  Qdrant `:memory:`).
- Błędy dla użytkownika: `RuntimeError`/`ValueError` z komunikatem „co się stało + jak naprawić”
  (CLI wypisuje je bez tracebacka).
- Commity małe i logiczne, opis po polsku lub angielsku, bez sekretów.
- Dokumentacja projektu idzie do `docs/`; nowa funkcja/komenda = aktualizacja odpowiedniego pliku
  w `docs/` (README zostaje bez zmian, patrz niżej).

## Czego NIE robić

- **Nie zmieniaj `README.md`** – to instrukcja startera od prowadzących. Opis zmian projektu
  piszemy w `docs/`.

- **Nie uruchamiaj Ollamy w Dockerze** – na Macu brak dostępu do Metal (GPU). `docker-compose.yml`
  jest tylko dla Qdranta.
- **Nie omijaj `llm.py`** – modele czatu i embeddingów twórz tylko przez `chat_model()` i
  `embedding_model()` (LangChain). Nie dokładaj drugiego frameworka (np. LlamaIndex).
- **Nie instaluj niczego globalnie** (`pip install`, `brew install`, `npm -g`) bez pytania użytkownika.
- **Nie commituj** `.env`, kluczy API, `data/raw/*` (poza `manifest.json`/`.gitkeep`), `eval/results/*`, `.qdrant/`.
- Nie zmieniaj `EMBED_MODEL` w kodzie ani domyślnych wartości bez ponownego ingestu i aktualizacji `docs/`.
- Nie ustawiaj domyślnie thinkingu (`LLM_REASONING_EFFORT`) na nic innego niż `none` – qwen3.5
  z thinkingiem odpowiada ~100× wolniej.
- Nie zakładaj, że `response_format` / `tool_choice` są respektowane przez każdy serwer.
- Nie wstawiaj do kodu twardych adresów, kluczy ani nazw modeli poza `config.py`.
