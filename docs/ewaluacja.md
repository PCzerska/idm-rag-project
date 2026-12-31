# Ewaluacja – jak przeprowadzić pomiar

Instrukcja pomiaru jakości systemu RAG „Ministranci”: od złotego zbioru do ręcznej oceny.
Opis samego zbioru i omówienie wyników: [zloty_zbior.md](zloty_zbior.md). README w korzeniu
repo to instrukcja startera od prowadzących; w projekcie obowiązuje to, co poniżej.

## Przegląd

```
eval/pytania_ministranci.jsonl     ← edytujemy ręcznie (polskie pola, źródła z frazą)
   │  scripts/convert_questions.py  (kontrola fraz w chunkach, przepinanie scen)
   ▼
eval/pytania.jsonl                 ← format startera (GoldItem), generowany – nie edytować
   │  make eval [ARGS=--generate]   ──► src/rag/eval.py
   ▼
eval/results/<czas>_<etykieta>.json / .md / _ocena.csv   (poza gitem)
   │  ręczna ocena w arkuszu CSV
   │  uv run rag grade <arkusz>     ──► src/rag/grade.py
   ▼
dokładność odpowiedzi ogółem / per kategoria / per trudność + przyczyny błędów
   │  pomiar referencyjny kopiujemy do eval/baseline/ (w gicie)
```

## Krok 0: indeks, na którym mierzymy

Wynik zależy od tego, **co jest w kolekcji**, a nie od `.env`. Domyślna kolekcja startera
(`COLLECTION=docs`) to inny indeks – pomiar na niej nie jest porównywalny z E1.

Ustawienia projektu w `.env` (różnią się od `.env.example` startera):

```bash
QDRANT_URL=http://localhost:6333   # make up
COLLECTION=scenariusz_sceny        # 1 scena = 1 chunk (chunking="prepared")
DATA_DIR=data/processed
LLM_MODEL=qwen3.5:4b               # model bazowy; porównania przez zmienną w powłoce
```

Budowa indeksu (szczegóły w [przeplyw_danych.md](przeplyw_danych.md)):

```bash
make up
uv run python prepare_data.py --in data/raw --out data/processed
make ingest DATA=data/processed/chunks.jsonl ARGS="--collection scenariusz_sceny --recreate"
```

`rag eval` na starcie wypisuje, co znalazł w kolekcji, np.
`Kolekcja scenariusz_sceny: 140 chunków · chunking prepared · embeddingi qwen3-embedding:0.6b`.
Jeśli liczba chunków albo chunking się nie zgadza – przerwij i przebuduj indeks.

## Krok 1: złoty zbiór

Zmiany wprowadzamy **tylko** w `eval/pytania_ministranci.jsonl`, potem:

```bash
uv run python scripts/convert_questions.py --force
```

Skrypt szuka każdej `fraza` w tekście chunków z `data/processed/chunks.jsonl`:

| komunikat | znaczenie | co zrobić |
|---|---|---|
| `przepięto` | sceny nie ma w indeksie, fraza jest w innym chunku | sprawdzić, czy przepięcie jest sensowne |
| `needs_review=true` | sceny ani frazy nie ma w indeksie | poprawić źródło albo usunąć pytanie |
| `fraza nie znaleziona` | scena jest, frazy w niej nie ma | poprawić frazę (literówka, inny cudzysłów) |

Na końcu powinno być: `Wszystkie źródła i frazy zgodne z indeksem.` `make test` sprawdza schemat,
rozkład trudności, pole `split`, to, czy źródła istnieją w indeksie, i brak danych osobowych
(te same wzorce co audyt w `prepare_data.py` – `test_no_personal_data`).

### Podział dev / test

Pole `zbior` (w `pytania.jsonl`: `split`) mówi, do czego służy pytanie:

- `dev` – eksperymenty: na tych pytaniach oglądamy błędy i poprawiamy system. **120 pytań**
  (q001–q120).
- `test` – tylko pomiar końcowy. **40 pytań** (q121–q160), dopisane i zamrożone 2026-12-01
  (commit `70c6edf`) według zasad niżej. Pomiar końcowy E5: 2026-12-06 (`eval/baseline/E5_test.*`);
  pomiar odniesienia E1 na teście: 2026-12-06 (`eval/baseline/E1_test.*`). Porównanie:
  [zestawienie.md](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test). Później raz na teście
  zmierzono E6 (`E6_test`, 2026-12-20), agenta (`agent_test`, 2026-12-28), wersję końcową etapu
  chunków E7 (`E7_test`, 2026-12-29), E8 (`E8_test`, 2026-12-29) i wersję końcową E9
  (`E9_test`, 2026-12-30).

Wybór części: `make eval ARGS="--split dev"`. Bez `--split` liczone są wszystkie 160 pytań,
razem z testowymi – **eksperymenty uruchamiaj zawsze z `--split dev`**.

### Zbiór testowy – zasady

**Kto i kiedy**

- **Przed** strojeniem promptu i retrievalu pod błędy z dev.
- Najlepiej osoba, która **nie analizowała błędów** E1/E2 (arkuszy oceny, omówienia w
  [zloty_zbior.md](zloty_zbior.md)) – inaczej pytania nieświadomie ominą albo wyolbrzymią znane
  słabości systemu.
- Po napisaniu zbiór jest **zamrożony**: nie oglądamy jego błędów, nie poprawiamy pytań pod
  wyniki, uruchamiamy go raz – na końcowej konfiguracji i na konfiguracji E1 jako odniesieniu
  (`make eval ARGS="--generate --split test"`).

**Treść**

- Jedyne źródło: **scenariusz** (pytania, odpowiedzi, źródła) –
  [decyzja](notatki_dane.md#decyzja-rola-dokumentów-2026-11-15).
- **Nowe pytania, nie parafrazy pytań z dev** – inne sceny albo inne fakty z tych samych scen.
  Parafraza pytania z dev to wyciek: test mierzyłby to samo co dev.
- Te same kategorie i poziomy trudności co w dev (opis kategorii:
  [zloty_zbior.md](zloty_zbior.md#kategorie)), podobny rozkład. Zbiór test ma dokładnie
  rozkład z tabeli:

| kategoria | dev | test | trudność |
|---|---|---|---|
| `fakt_jedna_scena` | 20 | 7 | `latwe` |
| `potoczne_parafrazy` | 10 | 3 | `latwe` |
| `kilka_zrodel` | 30 | 10 | `srednie` / `trudne` |
| `ciaglosc_przedmiotu` | 20 | 7 | `srednie` / `trudne` |
| `agregacja_liczenie` | 20 | 7 | `srednie` / `trudne` |
| `falszywa_przeslanka` | 5 | 2 | `brak` |
| `brak_w_dokumentach` | 10 | 3 | `brak` |
| `spoza_zakresu` | 5 | 1 | `brak` |

  Pytania odmowne (ostatnie trzy wiersze) trzymamy w podobnej proporcji – bez nich nie zmierzymy
  poprawnych odmów.

**Format** – rekordy dopisujemy na końcu `eval/pytania_ministranci.jsonl`:

```json
{"id": "q121", "kategoria": "fakt_jedna_scena", "trudnosc": "latwe", "zbior": "test",
 "pytanie": "…", "typ": "fakt", "oczekiwane": "…",
 "zrodla": [{"dokument": "scenariusz", "scena": "12", "strona": 15,
             "fraza": "dosłowny fragment tekstu sceny"}]}
```

| pole | wymaganie |
|---|---|
| `id` | kontynuacja numeracji: `q121`, `q122`, … |
| `zbior` | `"test"` |
| `pytanie`, `oczekiwane` | unikalne w całym pliku (sprawdza `make test`) |
| `zrodla[].fraza` | **dosłowny** fragment tekstu sceny – konwersja sprawdza go w chunkach |
| `typ` | `fakt` / `wyjasnienie` / `lista` / `liczba` / `odmowa_brak` / `odmowa_spoza` / `odmowa_falszywa_przeslanka` |
| `liczba` | `oczekiwane` zaczyna się od liczby (z niej liczony jest `count_ok`) albo liczby w `elementy` |
| `lista` | `elementy` z numerami scen (z nich `list_p/r/f1`) |
| `brak_w_dokumentach`, `spoza_zakresu` | puste `zrodla` – oczekiwana odmowa |
| `falszywa_przeslanka` | **ze** źródłami (sceny, które pozwalają skorygować przesłankę), `oczekiwane` zaczyna się od `ODMOWA/KOREKTA:` |

**Sprawdzenie**

```bash
uv run python scripts/convert_questions.py --force   # na końcu: „Wszystkie źródła i frazy zgodne z indeksem.”
make test                                            # schemat, unikalność, kategorie, źródła w indeksie
```

`make test` sprawdza m.in., że rozkład dev się nie zmienił (120 pytań), pytania test używają
znanych kategorii i trudności, a zbiór test ma zarówno pytania z odpowiedzią, jak i odmowne.
Rozkład kategorii w test (tabela wyżej) to zalecenie – testy go nie wymuszają.

## Krok 2: pomiar

```bash
make eval                                 # sam retrieval: recall@1/3/5, MRR (~1 min)
RERANK=cross make eval ARGS="--split dev" # z rerankingiem: ~22 min (cross-encoder na CPU)
QUERY_REWRITE=rewrite make eval ARGS="--split dev"  # query rewriting: +1 wywołanie LLM na pytanie
make eval ARGS=--generate                 # + odpowiedzi modelu (~10 s/pytanie przy 4b)
LLM_MODEL=qwen3.5:9b make eval ARGS=--generate     # inny model bez zmiany .env
make eval ARGS="--generate --sample 12"   # szybka próba (nie pełny pomiar)
make eval ARGS="--generate --split dev --ids q031,q057,q067"  # tylko wybrane pytania
make eval ARGS="--generate --judge"       # + ocena treści sędzią LLM (Ragas, niżej)
```

`make eval` używa `GOLDEN=eval/pytania.jsonl` (Makefile). Ctrl+C zapisuje wyniki częściowe
(`_czesciowe` w nazwie). Generacja działa z `temperature=0`.

### Co zapisuje każdy pomiar

Nazwa pliku: `<czas>_<zbiór>[_<split>]_<kolekcja>_<chunking>_<embedding>[_<LLM>]`, np.
`20261115-120000_pytania_scenariusz_sceny_prepared_qwen3-embedding-0.6b_qwen3.5-4b.json`.

| plik | zawartość |
|---|---|
| `.json` | `experiment` (co mierzyliśmy), `config` (pełne ustawienia, bez kluczy), `rows` (wiersz na pytanie), `summary`, `by_category`, `by_difficulty` |
| `.md` | tabela „Eksperyment” + tabele wyników (do raportu) |
| `_ocena.csv` | arkusz do ręcznej oceny (tylko z `--generate`) |

Blok `experiment`:

| pole | skąd |
|---|---|
| `collection`, `chunking`, `chunks`, `index_embed_model` | **odczytane z payloadu kolekcji** (`store.describe_collection`) |
| `embed_model`, `embed_query_instruction`, `top_k` | ustawienia zapytania |
| `retrieval`, `scene_filter` | tryb wyszukiwania (`RETRIEVAL=vector\|hybrid`) i filtr scen (`SCENE_FILTER=off\|pin\|only`); w nazwie pliku tylko, gdy niedomyślne (np. `…_hybrid_scen-pin`) |
| `query_rewrite`, `query_rewrite_model` | query rewriting (`QUERY_REWRITE=off\|rewrite\|hyde`) i LLM, który przepisywał (tylko przy `rewrite`/`hyde`, także bez `--generate`); w nazwie pliku `…_qr-rewrite`; tekst od LLM w polu `search_query` każdego wiersza |
| `rerank`, `rerank_model`, `rerank_candidates` | reranking (`RERANK=off\|cross`), model i liczba kandydatów (dwa ostatnie tylko przy `cross`); w nazwie pliku `…_rerank-cross` |
| `llm_model`, `llm_temperature`, `llm_reasoning_effort`, `structured_output` | ustawienia generacji (puste bez `--generate`) |
| `prompt` | wariant promptu generacji (`PROMPT=base\|detail\|premise\|partial\|strict\|notes`, puste bez `--generate`); w nazwie pliku np. `…_prompt-premise`, gdy nie `base` |
| `scene_count` | liczenie scen w kodzie (`SCENE_COUNT=off\|meta`, puste bez `--generate`); w nazwie pliku `…_licz-meta`; odpowiedzi policzone przez kod mają `structured_mode` = `count` |
| `list_mode`, `list_candidates` | listy scen ocenianych po jednej (`LIST_MODE=off\|per_scene`, `LIST_CANDIDATES`; puste bez `--generate`); w nazwie pliku `…_lista-per_scene`; takie odpowiedzi mają `structured_mode` = `per_scene` |
| `context_order` | kolejność fragmentów w kontekście (`CONTEXT_ORDER=rank\|scene`; puste bez `--generate` i w trybie agenta); w nazwie pliku `…_ctx-scene` |
| `refusal_retry`, `refusal_retry_min_score`, `refusal_retry_hits` | druga próba po odmowie (`REFUSAL_RETRY=off\|top`, próg i liczba scen tylko przy `top`); w nazwie pliku `…_retry-top`; przyjęte drugie próby mają `structured_mode` z `+retry` i pole `retried` w wierszu |
| `split_questions` | rozbijanie pytań dwuczęściowych (`SPLIT_QUESTIONS=off\|llm`); w nazwie pliku `…_split-llm`; podpytania w polu `sub_questions` wiersza |
| `agent_hints` | podpowiedzi w narzędziach agenta (`AGENT_HINTS=off\|on`, tylko z `--agent`); w nazwie pliku `…_hints` |
| `ids` | pomiar częściowy (`--ids`): lista pytań; w nazwie pliku `…_wybrane` – nie porównuj średnich z pełnym pomiarem |
| `golden`, `split` | złoty zbiór i jego część |
| `git_commit` | commit kodu (`-dirty` = niezacommitowane zmiany – takiego pomiaru nie traktuj jako referencyjnego) |

Wiersz pytania ma oprócz metryk pole `retrieved`: ranking chunków (`rank`, `source_ids`,
`score`) – model dostaje pierwsze `top_k` z nich.

## Metryki

Retrieval (pytania z niepustym `source_ids`):

| metryka | znaczenie |
|---|---|
| `recall@k` | część oczekiwanych scen w top-k chunkach |
| `mrr` | 1 / pozycja pierwszego trafnego chunka |
| `ctx_chars` | znaki kontekstu w top-k – porównując chunking, patrz na recall razem z nim |

Generacja (`--generate`):

| metryka | znaczenie | lepiej |
|---|---|---|
| `refusal_ok` | odpowiedział na pytanie z dokumentów / odmówił na pytanie spoza nich | ↑ |
| `false_refusal` | odmowa, choć odpowiedź jest w dokumentach | ↓ |
| `correct_refusal` | odmowa na pytanie spoza dokumentów | ↑ |
| `citation_hit` | któryś cytowany chunk jest oczekiwanym źródłem | ↑ |
| `cited_recall` | część oczekiwanych źródeł zacytowana | ↑ |
| `inline_cited` | odpowiedź ma znaczniki `[n]` | ↑ |
| `count_ok` | (typ `liczba`) oczekiwana liczba jest w odpowiedzi, numery scen się nie liczą – heurystyka | ↑ |
| `list_p/r/f1` | (typ `lista` scen) zgodność numerów scen – heurystyka | ↑ |
| `gen_error` | model nie dał poprawnej odpowiedzi strukturalnej (zepsuty JSON po ponowieniu) | ↓ |
| `latency_s` | retrieval + generacja | ↓ |

Do 2026-12-16 `count_ok` zaliczało też numery scen: w q066 oczekiwane „8” pasowało do „Scena 8”.
Zapisane pomiary na dev (E1–E5 i warianty) mają przez to `count_ok` zawyżone o 0.05 (1 z 20
pytań), na teście bez zmian. Plików i tabel nie przeliczano; `rag rescore` daje nowe wartości.

Te metryki nie mówią, czy odpowiedź jest **poprawna** – to daje ocena ręczna, a orientacyjnie
[sędzia LLM](#sędzia-llm-ragas).

### Odmowa

Odmowę ustala kod (`generate.is_refusal`), nie model: odpowiedź jest odmową, gdy jej
**pierwsze zdanie** zawiera formułę odmowy albo gdy nie cytuje żadnego fragmentu:

- formuły jednoznaczne – zawsze: „nie ma informacji”, „brak informacji”, „nie zawiera
  informacji”, „nie ma podanej…”, „nie wiem”, „nie mogę odpowiedzieć”, „nie da się ustalić”;
- formy występujące też w opisie – tylko obok słowa o źródle (kontekst, dokument, tekst,
  fragment, scenariusz): „nie jest podany / określony / wymieniony…”, „nie znajduje się”,
  „nie wspomina”, „nie podaje”, „nie precyzuje / określa / wymienia / mówi”. Słowo „scena” nie
  jest słowem o źródle („W scenie 50 Filip nie podaje ręki” to opis). Dzięki temu „suma *nie jest określona* liczbowo” to odpowiedź,
  a „konkretny fragment *nie jest podany w kontekście*” – odmowa.
 Znaczniki `[n]` doklejone do
odmowy nie liczą się jako cytaty (małe modele dopisują `[1][2][3]` także do odmów).
Zastrzeżenie dopiero w dalszym zdaniu („X [1]. Nie ma informacji o Y”) to częściowa odpowiedź.
Wiersz wyniku ma pole `refusal_in_text` – przy nowym modelu warto przejrzeć, czy heurystyka
nie myli się na jego stylu odpowiedzi. Z tej samej reguły korzysta `rag ask` (przy odmowie nie
pokazuje źródeł).

Pytanie z `gen_error` nie przerywa pomiaru: liczy się jako nieudane (brak odpowiedzi, cytatów
i poprawnej odmowy – nie jest pomijane, bo to zawyżyłoby wynik), w arkuszu ma
`[BŁĄD GENERACJI] …` i `ocena_auto=bledna`, a treść błędu (z początkiem surowej odpowiedzi
modelu) jest w polu `error` w `.json`. Typowy błąd – polski cudzysłów „…" zamknięty zwykłym `"` –
tryb `prompt` naprawia lokalnie (`structured.repair_quotes`), bez ponownego pytania modelu.
Inna awaria (np. Ollama przestała odpowiadać) zapisuje wyniki częściowe jak Ctrl+C.

### Tryb structured output

`STRUCTURED_OUTPUT=auto` wybiera tryb przy pierwszym użyciu modelu i zapisuje go w
`.cache/structured_output.json` (osobno dla każdego modelu). Ten sam model może dostać inny tryb
na innym komputerze – np. `qwen3.5:4b` w pierwszym pomiarze E1 działał w trybie `native`, a przy
nowym na innym laptopie dostał `prompt` (prawdopodobna przyczyna: inna wersja / runner Ollamy –
patrz AGENTS.md o MLX), w którym częściej psuje JSON. Dlatego `experiment.structured_modes`
zapisuje, ile odpowiedzi dał każdy tryb; porównując pomiary, sprawdź, czy tryb był ten sam.
`make reset-cache` wymusza ponowne wykrycie.

### Tryb agenta (`--agent`, etap E3 kursu)

```bash
RETRIEVAL=hybrid SCENE_FILTER=pin RERANK=cross make eval ARGS="--agent --split dev"
RETRIEVAL=hybrid SCENE_FILTER=pin RERANK=cross make eval ARGS="--agent --split dev --judge"
uv run python scripts/porownaj.py eval/baseline/E6.json eval/results/<wynik_agenta>.json
uv run python scripts/bledy_agenta.py eval/results/<wynik_agenta>.json eval/baseline/E6.json
```

„E3” to tu etap kursu (agent z narzędziami), nie wersja E3 projektu (hybrid + filtr scen).

Zamiast potoku RAG odpowiada agent (`agent.py`, LangChain `create_agent`) z narzędziami
`search_docs` (retrieval z `.env` – ustaw ten sam co w porównywanym pomiarze, E5/E6),
`get_scene` (scena po numerze) i `find_scenes` (wszystkie sceny z frazą / postacią / WN-PL /
porą, z liczbą scen; przy odmianie słów – dopasowanie po rdzeniach) – `scene_tools.py`.
Cytaty to sceny wymienione w odpowiedzi („(scena 42)”), które agent dostał z narzędzi, więc
`refusal_ok`, `citation_hit`, `count_ok`, `list_f1` i sędzia (`--judge`) są porównywalne
z potokiem RAG. Dodatkowe pola: `agent_recall` (część oczekiwanych scen wśród zwróconych przez
narzędzia), `agent_steps`, `tool_calls` (ślad), `agent_scenes` (w arkuszu: `znalezione_sceny`).
`PROMPT` i `SCENE_COUNT` agenta nie dotyczą (ma własny prompt). Na Windowsie (`cmd`) wariant
promptu RAG ustawiaj przez `set RAG_PROMPT=premise` – `PROMPT` to tam znak zachęty (`$P$G`).

Pomiar referencyjny agenta na dev (2026-12-28, retrieval jak w E6, `qwen3.5:4b-mlx`):
`eval/baseline/agent.*` – wynik gorszy niż E6 (refusal_ok 0.742 zamiast 0.925, `count_ok` 0.40
zamiast 0.80); omówienie: [zestawienie](zestawienie.md#2-generacja-pełny-pipeline),
[złoty zbiór](zloty_zbior.md#agent-z-narzędziami-rag-eval---agent--wynik-negatywny-przy-4b).

## Krok 3: ocena ręczna

Arkusz `_ocena.csv`: średnik, UTF-8 z BOM. Excel/Numbers – import z separatorem „;”; pandas:

```python
df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
df.to_csv(path, sep=";", index=False, encoding="utf-8-sig")   # zapis bez zmiany formatu
```

| kolumna | kto | znaczenie |
|---|---|---|
| `odpowiedz_systemu` | eval | odpowiedź modelu |
| `cytowane_sceny` | eval | sceny, które model zacytował |
| `oczekiwane_sceny` | złoty zbiór | gdzie jest odpowiedź |
| `znalezione_sceny` | eval | top-k scen, które model dostał w kontekście (w kolejności rankingu) |
| `ocena_auto`, `przyczyna_auto` | eval | podpowiedź tam, gdzie wynik jest jednoznaczny (odmowy, liczby) |
| `ocena` | człowiek | `poprawna` / `bledna` / `poprawna_odmowa` |
| `przyczyna_bledu` | człowiek | dla `bledna`, patrz niżej |
| `uwagi` | człowiek | dowolnie |

Przyczyny błędów:

| przyczyna | kiedy |
|---|---|
| `brak_fragmentu` | oczekiwanej sceny nie ma w `znalezione_sceny` – błąd retrievalu |
| `blad_ekstrakcji` | scena była w kontekście, ale model wyciągnął z niej złą informację |
| `halucynacja` | odpowiedź zawiera fakty, których nie ma w kontekście |
| `zla_odmowa` | model odmówił, choć odpowiedź była w kontekście |

Gdy pasuje kilka przyczyn, wpisz pierwszą pasującą z tej listy:

1. `halucynacja` – główna treść odpowiedzi jest zmyślona (także gdy brakowało sceny),
2. `zla_odmowa` – model odmówił, choć kontekst pozwalał odpowiedzieć przynajmniej częściowo
   (nie dotyczy liczenia: bez kompletu scen policzyć się nie da),
3. `blad_ekstrakcji` – model źle odczytał lub pominął scenę, którą miał, i to wystarcza, żeby
   odpowiedź była błędna,
4. `brak_fragmentu` – o błędzie przesądza brak oczekiwanej sceny w kontekście. Przy liczeniu
   ma pierwszeństwo przed `blad_ekstrakcji`: bez kompletu scen dobry wynik był nieosiągalny.
   Przy listach zdecyduj, co bardziej przesądza o błędzie: brak scen czy złe odczytanie.

Podsumowanie:

```bash
uv run rag grade eval/baseline/E1_ocena.csv              # tylko oceny ręczne
uv run rag grade eval/baseline/E1_ocena.csv --use-auto   # braki uzupełnia ocena_auto
```

`ocena_auto` dla odmów wynika z rozpoznania odmowy w kodzie (patrz [Odmowa](#odmowa)) –
to heurystyka, więc przy ocenie ręcznej warto ją potwierdzić.

**Skrócony arkusz** `eval/baseline/ocena_priorytet.csv` (38 odpowiedzi, 2026-12-12) to zapis
pierwszego etapu oceny. Oceny są przeniesione do pełnych arkuszy i tam były później poprawiane;
skrypt, który go budował, jest usunięty (historia gita: `scripts/ocena_priorytet.py`).

Po poprawce heurystyk (`count_ok`, `list_*`, rozpoznawanie odmów) można przeliczyć zapisany przebieg bez pytania
modelu: `uv run rag rescore <plik.json>` (tworzy `_rescored.json` i nowy arkusz – ręczne oceny
trzeba przenieść).

## Sędzia LLM (Ragas)

`src/rag/judge.py` ocenia treść zapisanych odpowiedzi drugim modelem (LLM-as-a-judge, metryki
[Ragas](https://docs.ragas.io)). Odpowiedzi nie są generowane ponownie.

```bash
JUDGE_MODEL=qwen3.5:9b-mlx uv run rag rejudge eval/baseline/E5.json            # → E5_judged.json / .md
JUDGE_MODEL=qwen3.5:9b-mlx uv run rag rejudge eval/baseline/E5.json --limit 5  # szybka próba
make eval ARGS="--generate --judge --split dev"                                # pomiar + sędzia
```

| metryka | co sprawdza |
|---|---|
| `answer_correctness` | zgodność z odpowiedzią wzorcową: F1 na twierdzeniach wspólnych, zmyślonych i pominiętych (bez podobieństwa embeddingów) |
| `faithfulness` | jaka część twierdzeń odpowiedzi wynika z **zacytowanych** scen |

- Wzorce pochodzą z bieżącego złotego zbioru (`--golden`), teksty scen z `DATA_DIR`.
- Błąd generacji = 0 bez pytania sędziego; pytania spoza dokumentów nie są oceniane.
- Zły JSON sędziego zostawia pustą ocenę i opis w `judge_error`; 3 takie wiersze na początku
  przerywają przebieg. Odpowiedź sędziego jest ograniczona do 4096 tokenów (4b potrafi się zapętlić).
- Gdy obok wyniku leży wypełniony `<wynik>_ocena.csv`, komenda wypisuje zgodność z oceną ręczną
  (`answer_correctness` ≥ 0.5 = „poprawna”).
- Oceny trafiają po każdym pytaniu do pliku postępu `<wynik>_judged_postep.jsonl` (1 linia =
  1 pytanie, z nazwą sędziego). Przerwany przebieg (Ctrl+C, awaria) wznawia **to samo polecenie**:
  pomija pytania ocenione wcześniej tym samym `JUDGE_MODEL`, a ocenia ponownie te z `judge_error`.
  Po zapisie pełnego wyniku plik postępu jest usuwany.

### Kalibracja (2026-12-16)

Co trzecie pytanie dev z E5 (40 odpowiedzi, z czego 35 z oceną `poprawna` / `bledna`), ten sam prompt:

| sędzia | zgodność z człowiekiem | wykryte błędne | odrzucone poprawne |
|---|---|---|---|
| `qwen3.5:4b-mlx` (model, który pisał odpowiedzi) | 18/35 (0.51) | 8/23 | 2/12 |
| **`qwen3.5:9b-mlx`** | **28/35 (0.80)** | 17/23 | 1/12 |
| odniesienie: wszystko „błędna” | 23/35 (0.66) | 23/23 | 12/12 |

- **Sędzią powinien być `qwen3.5:9b-mlx`.** 4b nie odróżnia odpowiedzi dobrych od złych: średnie
  `answer_correctness` to 0.53 dla poprawnych i 0.52 dla błędnych (9b: 0.63 i 0.33).
- Czy 4b zawyża oceny dlatego, że ocenia sam siebie, czy dlatego, że jest za mały – ta próba tego
  nie rozdziela.
- `answer_correctness` około 0.5 znaczy „niepewne”: 4 z 7 pomyłek 9b mają dokładnie 0.50, ale tyle
  samo mają dwie poprawne odpowiedzi (q016, q037).
- `faithfulness` nie mierzy poprawności: niepełna lista scen bywa w całości zgodna z cytatami.
- Przy liczeniu scen ważniejsze jest `count_ok`.
- Próba jest mała, a oba modele są z jednej rodziny. Sędzia to metryka pomocnicza, główną miarą
  zostaje ocena ręczna. Koszt 9b: ok. 1–2 min na pytanie.
- **Decyzja 2026-12-28: w projekcie zostajemy tylko przy `qwen3.5:4b-mlx`**, także jako sędzi.
  Wyniki sędziego 4b traktujemy wyłącznie pomocniczo (zgodność 0.51, poniżej odniesienia 0.66);
  o poprawności odpowiedzi rozstrzyga ocena ręczna.
- Przebieg był dzielony: po poprawkach obsługi złego JSON-a i limitu długości dogrywane były tylko
  brakujące pytania (4b: 13, 9b: 4).

## Krok 4: pomiar referencyjny i porównania

`eval/results/` jest poza gitem. Pomiar, do którego się porównujemy, kopiujemy do
`eval/baseline/` pod krótką nazwą (`E1.json`, `E1.md`, `E1_ocena.csv`) i commitujemy razem
z omówieniem w [zloty_zbior.md](zloty_zbior.md). Wszystkie pomiary obok siebie (wkład każdego
składnika, kategorie, koszt, dev ↔ test): [zestawienie.md](zestawienie.md).

Zasady porównań:

- jedna zmiana na eksperyment (model **albo** chunking **albo** retrieval), reszta jak w E1;
- zmiana chunkingu lub modelu embeddingów = nowa kolekcja (ingest z `--collection`) – blok
  `experiment` pokaże, na czym mierzono;
- porównujemy na tym samym złotym zbiorze i tej samej części (`split`);
- pomiar z `git_commit` zakończonym na `-dirty` nie jest referencyjny.

Porównanie kilku pomiarów retrievalu obok siebie (R@1/3/5, MRR, R@5 per kategoria, w ilu pytaniach
lepiej / gorzej niż pierwszy plik):

```bash
uv run python scripts/summ.py                                  # wszystkie *_dev_*.json z eval/results/
uv run python scripts/summ.py eval/baseline/E1.json eval/results/<pomiar>.json
```

Tryb (`scene_filter/retrieval`, np. `pin/hybr`) skrypt czyta z bloku `experiment`; starsze wyniki
bez tych pól pokazuje jako `off/vect`, a pomiary z rerankingiem mają dopisek `+rr`
(`pin/hybr+rr`), z query rewriting – `+rewr` / `+hyde`. Eksperymenty retrievalu (`RETRIEVAL`,
`SCENE_FILTER`, `RERANK`, `QUERY_REWRITE`) nie zmieniają
kolekcji, więc mierzymy je na tej samej `scenariusz_sceny` – po ponownym ingeście
z wektorem `bm25` (`make ingest DATA=data/processed/chunks.jsonl ARGS=--recreate`).
