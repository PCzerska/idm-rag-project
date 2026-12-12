# TODO – system RAG „Ministranci”

Lista zadań rozwojowych systemu. Uzasadnienia i wyniki: [notatki_dane.md](notatki_dane.md),
[notatki_testy.md](notatki_testy.md), opis przepływu danych: [przeplyw_danych.md](przeplyw_danych.md),
ewaluacja: [ewaluacja.md](ewaluacja.md) (jak mierzyć), [zloty_zbior.md](zloty_zbior.md) (zbiór i wyniki),
[zestawienie.md](zestawienie.md) (wszystkie pomiary i wkład składników),
[schematy.md](schematy.md) (schematy wersji E1–E5).

## Stan obecny

- Źródło wiedzy: scenariusz (PDF) → 140 chunków (1 scena = 1 chunk, linia `Postacie:` w tekście
  i pole `postacie` w metadanych) → kolekcja `scenariusz_sceny` w Qdrancie.
- Retrieval: dense (`qwen3-embedding:0.6b`), top-k = 5; opcjonalnie hybrid dense + BM25
  (`RETRIEVAL=hybrid`), filtr po numerze sceny (`SCENE_FILTER`), reranking cross-encoderem
  (`RERANK=cross`), query rewriting (`QUERY_REWRITE=rewrite|hyde` – wynik negatywny) i filtr
  metadanych (`rag ask --filter`). Najlepszy retrieval: hybrid + `pin` + rerank (R@5 0.787,
  MRR 0.911 na dev).
- Generacja: `qwen3.5:4b-mlx`, warianty promptu `PROMPT=base|detail|premise|partial|strict`.
  Najlepsza konfiguracja end-to-end: **E5** = hybrid + `pin` + rerank + `PROMPT=premise`
  (dev: refusal_ok 0.917, false_refusal 0.095; **test: R@5 0.807, refusal_ok 0.825**) –
  [podsumowanie](zloty_zbior.md#podsumowanie-pomiarów). Domyślne wartości w `.env.example`
  zostają jak w starterze (reranking kosztuje ~11–20 s na pytanie na CPU, zależnie od obciążenia laptopa).
- `ask` (odpowiedź z cytowaniami, `--filter`) i `agent` (narzędzie `search_docs` z parametrem
  `postac`) działają na tej kolekcji.
- Złoty zbiór: 160 pytań (`eval/pytania_ministranci.jsonl`): 120 `dev` + 40 `test` (zamrożony);
  pomiary referencyjne E1, E2, E1mlx, E3, E4, E5 (+ `E1_test`, `E5_test` na zbiorze test) w `eval/baseline/` – [omówienie](zloty_zbior.md).
- Repozytorium: etapy na osobnych gałęziach piętrowych (każda zawiera poprzednią), wszystkie na
  GitHubie: `e3-hybrid-filtr-scen` → `e4-reranking` → `e5-prompt-premise` →
  `po-e5-rewrite-filtr-zestawienie` (query rewriting, filtr metadanych, zestawienie, schematy,
  testy). E1 i E2 są na `main`. Pull requesty pominięte.
- Ocena ręczna: **żaden arkusz nie jest jeszcze oceniony** – wnioski o odmowach opierają się na
  heurystyce `is_refusal` ([Ocena ręczna](#ocena-ręczna)).

## Najbliższe kroki

1. **Ocena ręczna skróconego arkusza** `eval/baseline/ocena_priorytet.csv` (38 odpowiedzi,
   [opis](#ocena-ręczna)), potem `merge` i `rag grade`. Wynik do
   [zestawienie.md](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test) i
   [zloty_zbior.md](zloty_zbior.md#pomiar-końcowy-e5-na-zbiorze-test).
2. Decyzja: usunąć gałąź `e2-filtr-scen` z GitHuba (duplikuje gałęzie etapów; nazwa myląca –
   E2 w dokumentacji to `qwen3.5:9b`)?
3. Opcjonalnie: few-shot dla fałszywej przesłanki (jedyna kategoria bez poprawy od E3:
   refusal_ok 0.20) – pomiar tylko na dev, porównanie z E5.
4. Opcjonalnie: LLM-as-judge – automatyczna ocena treści odpowiedzi względem wzorca
   ([opis](#ewaluacja)); kalibracja na ocenie ręcznej z punktu 1.
5. Opcjonalnie: pozostałe eksperymenty retrievalu i pomiar agenta (sekcja
   [Retrieval](#retrieval--eksperymenty-każdy-jako-osobna-kolekcja--flaga-porównanie-z-wynikiem-bazowym)).

## Ocena ręczna

Żaden arkusz nie jest oceniony (stan 2026-12-07). Jak oceniać:
[ewaluacja.md](ewaluacja.md#krok-3-ocena-ręczna).

- [ ] **Skrócony arkusz** `eval/baseline/ocena_priorytet.csv` – 38 odpowiedzi, od których zależą
      wnioski, każda z fragmentem oczekiwanej sceny (`scripts/ocena_priorytet.py build`):
  - priorytet 1 – zbiór test, E5_test i E1_test: odmowy, w których wersje się różnią (q125,
    q128, q136 – odmówił E5; q142, q148, q154 – odmówił E1), odmowy w obu (q134, q139, q150,
    q156) i cytat z innej sceny (q130). Od tego zależy wniosek „poprawa odmów nie uogólnia się
    na test”;
  - priorytet 2 – E5 dev: fałszywa przesłanka q117–q120 (czy sprostowanie po formule odmowy
    to dobra odpowiedź – wtedy kategoria nie ma 0.20) i odmowy q033, q036, q038, q039, q064, q094;
  - priorytet 3 – E5 dev: brak sceny w kontekście (q053), cytaty z innych scen (q002, q027,
    q055, q092, q100).

  Po ocenie: `uv run python scripts/ocena_priorytet.py merge` (oceny → pełne arkusze), potem
  `uv run rag grade eval/baseline/E5_test_ocena.csv --use-auto` (i `E1_test`, `E5`).
- [ ] Pełne arkusze `E5_test_ocena.csv`, `E1_test_ocena.csv` (po 40) i `E5_ocena.csv` (120):
      listy i pytania o wiele scen (częściowa odpowiedź – decyzja, czy poprawna), pojedyncze
      fakty z trafną sceną; oceny automatyczne (odmowy w `brak_w_dokumentach`/`spoza_zakresu`,
      liczby w agregacji) tylko potwierdzić.
- [ ] Opcjonalnie, do porównania przyczyn błędów między wersjami: `E4_ocena.csv` (najpierw q053,
      q109, q111, q025, q039, q056, q075), `E3_ocena.csv` (q109, q053, q080, q031, q085, q089),
      `E1_ocena.csv`, `E2_ocena.csv`.

## Generowanie odpowiedzi

- [x] **Cytaty pod odpowiedzią** – `best_quote` (`src/rag/generate.py`) doklejał nagłówek sceny
      i linię `Postacie:` do pierwszego zdania („46 Filip kończy…”). Teraz je pomija (także
      śródtytuły „POKÓJ--”) + test. ([szczegóły](notatki_testy.md#błąd-cytaty-zaczynają-się-od-numeru-strony))
- [x] **Prompt `strict`** (`PROMPT=strict`, `generate.STRICT_RULES`) – dodatkowe zasady do promptu
      startera: odmowa, gdy kontekst nie podaje pytanego szczegółu (q109, q111); sprostowanie
      błędnej przesłanki zamiast odmowy; częściowa odpowiedź zamiast odmowy (q056, q075).
      Domyślnie `base` (E1–E4). Pomiar na konfiguracji E3: wynik negatywny – q109 naprawione,
      ale false_refusal 0.16 → 0.25 ([omówienie](zloty_zbior.md#prompt-strict-promptstrict--wynik-negatywny)).
- [x] Prompt: każda zasada `strict` osobno (`PROMPT=detail|premise|partial`) – fałszywe odmowy
      to zasada `detail`; `premise` jedyna bez straty (refusal_ok 0.85 → 0.86, q109 naprawione)
      ([omówienie](zloty_zbior.md#każda-zasada-strict-osobno)).
- [x] `PROMPT=premise` + reranking (E5) – zysk się utrzymuje: refusal_ok 0.883 → 0.917,
      list_f1 0.65 → 0.72 ([omówienie](zloty_zbior.md#wyniki-e5-hybrid--pin--reranking--promptpremise-z-generacją)).
- [x] Pomiar końcowy E5 na `test` (`eval/baseline/E5_test.*`): R@5 0.807, refusal_ok 0.825,
      false_refusal 0.194 ([omówienie](zloty_zbior.md#pomiar-końcowy-e5-na-zbiorze-test)).
- [x] **Pomiar odniesienia E1 na zbiorze test** (`eval/baseline/E1_test.*`): R@5 0.694,
      refusal_ok 0.825 – E5 poprawia retrieval (+0.11), odmowy bez zmian
      ([omówienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).
- [x] **Zestawienie pomiarów** ([zestawienie.md](zestawienie.md)): E5 bez jednego składnika
      (`premise`, reranking, hybrid, `pin`), reranking na samym vector, query rewriting
      z rerankingiem; wpływ na kategorie, koszt czasowy, dev ↔ test.
- [x] `is_refusal` rozpoznaje „nie ma podanej liczby…”, „tekst nie precyzuje…” (q109, q111
      w E5) + testy; `rag rescore` E1–E5 – zmieniło się tylko E5 (correct_refusal 0.867 → 1.0).
- [ ] Few-shot dla błędnej przesłanki: sprostowanie bez formuły odmowy w 1. zdaniu
      (`falszywa_przeslanka` 0.20 we wszystkich wersjach od E3 –
      [omówienie](zestawienie.md#generacja-refusal_ok-i-list_f1-per-kategoria-dev)); najpierw
      ocena ręczna q117–q120 – może problemem jest heurystyka, nie odpowiedź.
- [ ] Łagodniejsza zasada o szczegółach (tylko liczby i kolory).

## Ewaluacja

- [ ] **LLM-as-judge** – automatyczne porównanie treści odpowiedzi z wzorcem. Dziś kod sprawdza
      tylko odmowy, cytaty (`citation_hit`), liczby (`count_ok`, 20 pytań dev) i listy scen
      (`list_f1`, 11 pytań); dla 74 z 120 pytań dev (fakty, wyjaśnienia, listy nie-scen, fałszywa
      przesłanka) o poprawności treści decyduje tylko ocena ręczna.
  - [ ] Moduł `judge.py`: model dostaje pytanie, odpowiedź wzorcową (`answer`), odpowiedź systemu
        i zacytowane sceny; zwraca przez `complete_structured` ocenę (`poprawna` / `czesciowa` /
        `bledna`) i krótkie uzasadnienie. Dwie metryki w stylu RAGAS: **answer correctness**
        (zgodność z wzorcem) i **faithfulness** (czy twierdzenia wynikają z zacytowanych scen).
  - [ ] Flaga w `eval` (np. `--judge`) + `rag rejudge <wynik.json>` jak `rescore` – bez ponownej
        generacji; ustawienie modelu sędziego w `Settings` (`JUDGE_MODEL`, domyślnie `LLM_MODEL`),
        wpis w `.env.example`, opis w `ewaluacja.md`, testy na atrapie LLM.
  - [ ] Kalibracja: zgodność sędziego z oceną ręczną (`ocena_priorytet.csv`, potem pełne
        arkusze) – odsetek zgodnych ocen, macierz pomyłek. Bez kalibracji wyniki sędziego tylko
        orientacyjne.
  - [ ] Ryzyka: `qwen3.5:4b` oceniający własne odpowiedzi (lepiej inny / większy model, np. `9b`
        – wolniej); koszt +1 wywołanie LLM na pytanie; wyniki sędziego niedeterministyczne mimo
        temperatury 0 przy zmianie modelu.
  - Bez RAGAS: zależy m.in. od `langchain-core`, a repo nie używa frameworków RAG
    ([AGENTS.md](../AGENTS.md)); własny moduł to kilkadziesiąt linii zgodnych z resztą kodu.
- [x] **Złoty zbiór** (`eval/*.jsonl`, `source_ids` w formacie `scenariusz#sN`) –
      [opis](zloty_zbior.md):
  - [x] format (`pytania_ministranci.jsonl` → `convert_questions.py` → `pytania.jsonl`),
        160 pytań (120 dev + 40 test), 8 kategorii, 4 poziomy trudności;
  - [x] typy pytań: fakt z jednej sceny, kilka źródeł, ciągłość przedmiotu, agregacja
        (oznaczone osobno – mierzą ograniczenie top-k), parafrazy potoczne, odmowy;
  - [x] podział: pole `zbior`/`split`, 120 pytań `dev` (q001–q120);
  - [x] **zbiór `test`** – 40 pytań (q121–q160), zamrożony 2026-12-01 (zasady:
        [ewaluacja.md](ewaluacja.md#zbiór-testowy--zasady)); uruchamiany tylko w pomiarze
        końcowym (`make eval ARGS="--generate --split test"`);
  - [x] **źródło: tylko scenariusz** – inne dokumenty produkcji nie są używane
        ([decyzja](notatki_dane.md#decyzja-rola-dokumentów-2026-11-15)); 19 pytań o sceny z listy
        rozbieżności tabela ↔ scenariusz (np. `40A`, `84B`, `103A`, `117*`) zostaje;
  - [x] bez nazwisk statystów i adresów z dokumentów produkcji – audyt 2026-12-07: wzorce
        z `prepare_data.py` (e-mail, telefon, adres, link…) na wszystkich polach + każde słowo
        z wielkiej litery spoza scenariusza. Jedno trafienie: q028 „ul. Niepodległości” – fikcyjny
        adres z dialogu sceny 89, zapisany jak w scenariuszu („ulicy”). Słowa spoza scenariusza to
        tylko pytania `spoza_zakresu` (Cannes, „Boyhood”, Dijkstra…) i początki zdań. Test
        `test_questions.py::test_no_personal_data` pilnuje wzorców przy nowych pytaniach.
- [x] **Wynik bazowy E1** – `scenariusz_sceny`, `qwen3.5:4b`, retrieval + generacja
      (`eval/baseline/E1.*`) – [omówienie](zloty_zbior.md#wyniki-e1).
- [x] **Odmowa ustalana w kodzie** (`generate.is_refusal`: formuła odmowy w 1. zdaniu albo brak
      cytatów) – wcześniej odmowy z doklejonymi `[1][2][3]` liczyły się jako odpowiedzi
      (11 w E1). E1 przeliczony `rag rescore` ([szczegóły](ewaluacja.md#odmowa)).
- [x] **E2: `qwen3.5:9b`** – ten sam indeks i zbiór (`eval/baseline/E2.*`,
      [omówienie](zloty_zbior.md#wyniki-e2-qwen359b)): lepsze cytowania, gorsze liczenie, 4× wolniej;
      główne błędy to retrieval → eksperymenty dalej na 4b.
- [x] **Zepsuty JSON w trybie `prompt` przy cudzysłowach „…”** – model zamykał „ zwykłym `"`;
      `structured.repair_quotes` + wskazówka przy ponowieniu + surowa odpowiedź w błędzie.
      q088 (E1) i q040, q074, q088 (E2) zadane ponownie – 0 `gen_error`.
- [x] **Zawężenie heurystyki odmowy** – „nie jest podany/określony…”, „nie znajduje się”,
      „nie wspomina”, „nie podaje” tylko obok słowa o źródle (fałszywy alarm q080 w E2).
      E1 i E2 przeliczone `rag rescore` – zmieniło się tylko q080 w E2.

## Przygotowanie danych – decyzje otwarte

- [ ] Scalanie wariantów imion: `PROBOSZCZ` / `KSIĄDZ PROBOSZCZ`, `REKOLEKCJONISTA` /
      `KSIĄDZ REKOLEKCJONISTA`, `MATKA` / `MATKA FILIPA`.
- [ ] Postacie niemówiące: sceny bez dialogu (np. 40A) mają pustą listę `postacie` – czy
      uzupełniać je z opisu akcji.

## Retrieval – eksperymenty (każdy jako osobna kolekcja / flaga, porównanie z wynikiem bazowym)

- [x] Hybrid search dense + BM25 (`RETRIEVAL=hybrid`) – wektor sparse `bm25` w Qdrancie, fuzja
      RRF; numery scen jako osobne tokeny (`scn117` obejmuje `117*`/`117**`), numery stron
      wycięte z nagłówka. Opis: [przeplyw_danych.md](przeplyw_danych.md).
- [x] Filtr po numerze sceny z pytania (`SCENE_FILTER=off|pin|only`).
- [x] Reranking cross-encoderem (`RERANK=cross`, `rerank.py`, `fastembed`,
      `BAAI/bge-reranker-v2-m3-int8`) na `RERANK_CANDIDATES=20` kandydatach; przypięte sceny
      zostają na początku. Opis: [przeplyw_danych.md](przeplyw_danych.md). Hybrid/pin + rerank:
      R@5 0.703 → 0.787, MRR 0.828 → 0.911 ([wyniki](zloty_zbior.md#reranking-sam-retrieval));
      koszt ~11 s na pytanie na CPU bez obciążenia (~19 s w pomiarze E4).
- [x] Pomiar z generacją: hybrid/pin + rerank na `4b-mlx` (E4, `eval/baseline/E4.*`) –
      [omówienie](zloty_zbior.md#wyniki-e4-hybrid--pin--reranking-z-generacją): list_f1
      0.45 → 0.65, false_refusal 0.16 → 0.11, ale correct_refusal 0.93 → 0.87 (q109, q111).
- [x] Ponowny ingest `scenariusz_sceny` z `--recreate` (kolekcja z wektorem `bm25`).
- [x] Pomiar na dev: `vector`/`hybrid` × `off`/`pin`/`only`, porównanie z E1
      (`scripts/summ.py`); najlepszy wariant (`hybrid`/`pin`) z generacją → `eval/baseline/E3.*`,
      E1 odtworzony na `4b-mlx` → `eval/baseline/E1mlx.*`
      ([omówienie](zloty_zbior.md#wyniki-e3-hybrid--filtr-scen-retrievalhybrid-scene_filterpin)).
- [x] Zmyślanie przy `SCENE_FILTER=pin` dla pytań bez odpowiedzi (q109, q111) – rozwiązane
      w E5 (`PROMPT=premise` + rozszerzone `is_refusal`): correct_refusal 1.0 na dev i test.
- [x] Metadata filtering: `rag ask --filter pole=wartość` (równość, listy, zakresy – `filters.py`),
      indeksy payloadu (`store.PAYLOAD_INDEXES`: `scena`, `obiekt`, `postacie`, `pora`, `wn_pl`,
      `strona`, …) zakładane też przy ingeście do istniejącej kolekcji
      ([opis](przeplyw_danych.md#filtr-metadanych---filter)).
- [x] Filtr `postacie = X` w narzędziu agenta (parametr `postac` w `search_docs`).
- [x] Agent E3 (`agent.py`): narzędzia `get_scene` (scena po numerze) i `find_scenes` (wszystkie
      sceny z frazą / postacią / WN-PL / porą), ewaluacja `rag eval --agent` (te same metryki
      co `--generate`, plus `agent_recall`, `agent_steps`, ślad `tool_calls`).
- [ ] Pomiar agenta z `postac` na pytaniach „we wszystkich scenach” (agregacja, ciągłość) –
      `eval` mierzy dziś tylko `ask`; postacie niemówiące (np. Błażejek) nie są w `postacie`.
- [ ] Sekwencje wielu scen (np. 117 / 117* / 117**): większe k albo dołączanie sąsiednich scen.
- [x] Query rewriting (`QUERY_REWRITE=rewrite|hyde`, `query_rewrite.py`) – wynik negatywny na E3:
      R@5 0.703 → 0.680 / 0.693, MRR 0.822 → 0.779 / 0.749
      ([omówienie](zloty_zbior.md#query-rewriting-query_rewrite--wynik-negatywny)).
- [ ] Query rewriting jako dodatek do pytania (pytanie + słowa od LLM) zamiast zastąpienia;
      multi-query (kilka zapytań + RRF).
- [ ] Mniejsze chunki (~150 słów z nagłówkiem sceny).
- [ ] Instrukcja zapytania dla embeddera – jest (`EMBED_QUERY_INSTRUCTION`, domyślnie włączona);
      brak pomiaru z/bez instrukcji.
- [ ] Inny model embeddingów (wymaga ponownego ingestu i aktualizacji `docs/`; README zostaje bez zmian).

## Testy automatyczne

- [x] `prepare_data.py`: audyt danych osobowych (wzorce, kod wyjścia 1 przy trafieniach), raport
      (`tests/test_prepare_data.py`).
- [x] `ingest`: ścieżka plików `.jsonl` → `prepared.load_prepared` (bez normalizacji i chunkingu
      startera) – `tests/test_ingest.py`.
- [x] Skrócony arkusz oceny: fragmenty scen i przenoszenie ocen do pełnych arkuszy
      (`tests/test_ocena_priorytet.py`).

## Do potwierdzenia z produkcją

- [ ] Znaczenie symboli numeracji scen (`A`/`B`, `*`/`**`) – teraz wywnioskowane z konwencji
      ([notatki_dane.md](notatki_dane.md#numeracja-scen)).
- [ ] Scena `84B` bez `84A` w scenariuszu – informacyjnie, nie wpływa na system ani złoty zbiór.

## Zrobione

- [x] Parsowanie scenariusza w `src/rag/screenplay.py` (testy: `tests/test_screenplay.py`).
      Naprawione rozpoznawanie scen `117*` i `117**` (wcześniej doklejane do 117A) –
      140 chunków zamiast 138.
- [x] Chunkowany jest tylko scenariusz; parsery pozostałych dokumentów usunięte z
      `prepare_data.py` (dostępne w historii gita, commit 6a28f57).
- [x] Postacie w chunkach: linia `Postacie:` w tekście i pole `postacie` w metadanych.
- [x] Indeksowanie w osobnej kolekcji `scenariusz_sceny` (ingest z `--recreate`).
