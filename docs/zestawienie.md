# Zestawienie pomiarów: jak poszczególne techniki wpływają na wyniki

Wszystkie pomiary systemu „Ministranci” w jednym miejscu: tabela wersji, wkład każdego składnika
(z nim i bez niego, przy tych samych pozostałych ustawieniach), wpływ na kategorie pytań, koszt
czasowy i porównanie dev ↔ test. Szczegółowe omówienia pojedynczych pomiarów (przykłady pytań,
przyczyny błędów): [zloty_zbior.md](zloty_zbior.md). Jak mierzymy i co znaczą metryki:
[ewaluacja.md](ewaluacja.md). Schematy przepływu każdej wersji (E1–E7): [schematy.md](schematy.md). Zamknięcie etapu
chunków – argumentacja zmian i wnioski w jednym miejscu: [podsumowanie_chunki.md](podsumowanie_chunki.md).

## Warunki porównania

- **Zbiór**: 120 pytań `dev` (q001–q120); zbiór `test` (40 pytań) tylko dla E1, E5, E6, E7 i agenta –
  [Dev a test](#5-dev-a-test-e1-i-e5-na-zbiorze-test).
- **Stałe**: kolekcja `scenariusz_sceny` (140 scen, 1 scena = 1 chunk), embeddingi
  `qwen3-embedding:0.6b`, top-k = 5, LLM `qwen3.5:4b-mlx` (temperatura 0, bez thinkingu),
  reranker `BAAI/bge-reranker-v2-m3-int8` na 20 kandydatach.
- **Heurystyki odpowiedzi** (`is_refusal` itd.) – wszystkie pomiary z generacją przeliczone
  `rag rescore` według obecnej reguły (2026-12-07); żaden wynik się nie zmienił.
- **Szum**: 1 pytanie = 0.8 p.p. w metrykach ogółem, w kategorii 3–20 p.p. (kategorie mają
  5–30 pytań: `falszywa_przeslanka` i `spoza_zakresu` po 5, `kilka_zrodel` 30).
  Różnice ogółem poniżej ~0.02 traktujemy jako brak efektu.
- **Pliki**: pomiary referencyjne w `eval/baseline/` (E1…E6, `E7`, `E8`, `E9`, `E9_zdrr`, `E6_lista`, `E6_split`, `E6_retry`, `E6_ctx`, `agent`, `agent_hints`, `graf_lists_18`, `graf_expand_18`, `E1_test`, `E5_test`, `E6_test`, `E7_test`, `E8_test`, `E9_test`, `agent_test`), pozostałe
  w `eval/results/` (poza gitem) – znacznik czasu w kolumnie „pomiar”. Pomiary z `-dirty`
  w `git_commit` są eksploracyjne (kod niezacommitowany w chwili pomiaru).
- Porównanie dowolnych plików obok siebie: `uv run python scripts/summ.py <pliki>`.

## 1. Retrieval (bez generacji)

| # | pomiar | retrieval | filtr scen | rerank | query rewrite | R@1 | R@3 | R@5 | MRR |
|---|---|---|---|---|---|---|---|---|---|
| R1 | E1mlx / `20261205-185017` | vector | off | off | off | 0.340 | 0.536 | 0.569 | 0.683 |
| R2 | `20261205-185026` | vector | pin | off | off | 0.381 | 0.571 | 0.607 | 0.726 |
| R3 | `20261205-185034` | vector | only | off | off | 0.381 | 0.571 | 0.607 | 0.726 |
| R4 | `20261205-185041` | hybrid | off | off | off | 0.444 | 0.597 | 0.675 | 0.789 |
| R5 | E3 / `20261205-184850` | hybrid | pin | off | off | 0.466 | 0.623 | 0.703 | 0.822 |
| R6 | `20261205-185057` | hybrid | only | off | off | 0.471 | 0.625 | 0.703 | 0.828 |
| R7 | `20261206-222526` | vector | off | cross | off | 0.473 | 0.657 | 0.699 | 0.858 |
| R8 | `20261207-042856` | vector | pin | cross | off | 0.485 | 0.674 | 0.718 | 0.877 |
| R9 | `20261207-021157` | hybrid | off | cross | off | 0.510 | 0.707 | 0.777 | 0.902 |
| R10 | **E4 / E5** / `20261206-010936` | hybrid | pin | cross | off | **0.513** | **0.715** | **0.787** | 0.911 |
| R11 | `20261206-012303` | hybrid | pin | cross (jina) | off | 0.464 | 0.673 | 0.772 | 0.862 |
| R12 | `20261206-203027` | hybrid | pin | off | rewrite | 0.412 | 0.588 | 0.680 | 0.779 |
| R13 | `20261206-203916` | hybrid | pin | off | hyde | 0.394 | 0.578 | 0.693 | 0.749 |
| R14 | `20261206-232711` | hybrid | pin | cross | rewrite | 0.501 | 0.702 | 0.770 | 0.892 |
| R15 | `20261207-001408` | hybrid | pin | cross | hyde | 0.503 | 0.712 | 0.781 | 0.913 |
| R16 | `20261229-205820` (R10 powtórzony) | hybrid | pin | cross | off | 0.516 | 0.718 | 0.787 | 0.916 |
| R17 | `20261229-211358` + `GRAPH_EVENTS=fuse`, `EVENT_TOP=5` | hybrid | pin | cross | off | 0.513 | 0.719 | 0.790 | 0.919 |
| R18 | `20261229-215539` + `GRAPH_EVENTS=fuse`, `EVENT_TOP=10` | hybrid | pin | cross | off | 0.515 | 0.726 | 0.797 | 0.933 |
| R19 | `20261230-093231` + `GRAPH_EVENTS=fuse`, `EVENT_TOP=10`, `EVENT_RERANK=prefix` | hybrid | pin | cross | off | **0.518** | **0.732** | **0.813** | **0.938** |

R11 – reranker `jinaai/jina-reranker-v2-base-multilingual` zamiast bge (porównanie:
[Reranking](zloty_zbior.md#reranking-sam-retrieval)).

R16–R18 (2026-12-29, retrieval po zdarzeniach z grafu,
[opis](przeplyw_danych.md#retrieval-po-zdarzeniach-event_searchpy-graph_eventsfuse-graphrag-etap-6)):
R16 to konfiguracja R10 zmierzona ponownie tego dnia (punkt odniesienia; różnica z R10 ±0.005 –
reranker na CPU, inna wersja bibliotek). Sceny `EVENT_TOP` zdarzeń najbardziej podobnych do
pytania dołączone do 20 kandydatów przed cross-encoderem. `EVENT_TOP=5`: lepiej 2 pytania (q057,
q094), gorzej 0. `EVENT_TOP=10`: R@5 +0.010, MRR +0.017; lepiej 5 (q031, q053, q057, q065, q094),
gorzej 2 (q073, q096); zysk w `ciaglosc_przedmiotu` (0.719 → 0.744), `kilka_zrodel`
(0.735 → 0.748) i `agregacja_liczenie` (0.608 → 0.617), pozostałe kategorie bez zmian. Pliki
w `eval/results/` (kod zacommitowany po pomiarach w `d63f68b` i `7700348`).

R19 (2026-12-30) = R18 + `EVENT_RERANK=prefix`: cross-encoder czyta opisy dopasowanych zdarzeń
przed tekstem sceny. Względem R18: R@5 0.797 → 0.813, MRR 0.933 → 0.938; lepiej 7 pytań (q073,
q084, q085, q086, q093, q095, q117 – np. q117 „W której scenie Gucci wyjmuje pieniądze z sejfu?”
R@5 0 → 1), gorzej 5 (q057, q062, q069, q081, q120). Trzy z gorszych (q057, q062, q069) i jedno
z lepszych (q073) to pytania liczące, na które w E8/E9 odpowiada kod (`SCENE_COUNT`, graf), nie
retrieval; realnie gorzej q081 i q120. Zysk w `ciaglosc_przedmiotu` (0.744 → 0.783), `kilka_zrodel` (0.748 → 0.767)
i `falszywa_przeslanka` (0.8 → 0.9). Uwaga: opis podnosi score cross-encodera scen ze
zdarzeniem (q117: 1.6 → 3.1), więc progi na score (`REFUSAL_RETRY_MIN_SCORE`) trzeba by
skalibrować ponownie.

### Wkład składników retrievalu

Ta sama zmiana zmierzona w różnych konfiguracjach (Δ R@5 / Δ MRR):

| składnik | bez rerankingu | z rerankingiem | wniosek |
|---|---|---|---|
| **hybrid** (BM25 + RRF) zamiast vector | +0.106 / +0.063 (R1→R4)<br>+0.096 / +0.096 (R2→R5) | +0.078 / +0.044 (R7→R9)<br>+0.069 / +0.034 (R8→R10) | największy pojedynczy zysk; reranker go nie zastępuje – nie dostanie sceny, której nie ma wśród 20 kandydatów |
| **filtr scen `pin`** | +0.038 / +0.043 (R1→R2)<br>+0.028 / +0.033 (R4→R5) | +0.019 / +0.019 (R7→R8)<br>+0.010 / +0.009 (R9→R10) | pomaga tylko pytaniom z numerem sceny (głównie `fakt_jedna_scena`); po rerankingu prawie bez znaczenia (1 pytanie, q034) |
| `only` zamiast `pin` | 0 / 0 (R2→R3)<br>0 / +0.006 (R5→R6) | – | ten sam efekt co `pin`; `pin` zostaje, bo nie odcina reszty sceny dla pytań o kilka scen |
| **reranking** (cross-encoder) | – | +0.130 / +0.175 (R1→R7)<br>+0.084 / +0.089 (R5→R10) | drugi co do wielkości zysk, głównie MRR i R@1 (trafna scena na 1. miejscu) |
| query rewriting `rewrite` | −0.023 / −0.043 (R5→R12) | −0.017 / −0.019 (R10→R14) | szkodzi; reranker (ocenia oryginalne pytanie) zmniejsza stratę |
| query rewriting `hyde` | −0.010 / −0.073 (R5→R13) | −0.006 / +0.002 (R10→R15) | bez rerankingu szkodzi, z rerankingiem bez efektu (szum) |

**Wnioski.**

1. Zyski z hybrid i rerankingu **sumują się tylko częściowo**: każdy z osobna daje +0.10–0.13
   R@5 nad vector, razem +0.22. Hybrid poprawia **pulę kandydatów** (BM25 łapie słowa
   kluczowe: przedmioty, imiona, „BAZA”), reranking – **kolejność** w puli.
2. **Filtr scen jest prawie zbędny po rerankingu**: cross-encoder i tak stawia na 1. miejscu scenę
   o numerze z pytania. Zostaje w konfiguracji, bo jest darmowy (bez wywołań modelu) i nie szkodzi.
3. **Query rewriting nie pomaga w żadnej konfiguracji** – pytania w złotym zbiorze są dość
   precyzyjne, a przepisanie częściej gubi słowa kluczowe niż je dodaje
   ([omówienie](zloty_zbior.md#query-rewriting-query_rewrite--wynik-negatywny)). Z rerankingiem
   HyDE jest neutralne: lepiej w `kilka_zrodel` (0.735 → 0.756), gorzej w `falszywa_przeslanka`
   (0.80 → 0.70 – zmyślony fragment przejmuje fałszywe założenie pytania); +1 wywołanie LLM na
   pytanie.

## 2. Generacja (pełny pipeline)

| # | pomiar | retrieval | filtr | rerank | prompt | R@5 | refusal_ok | false_refusal ↓ | correct_refusal | citation_hit | list_f1 | count_ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | E1mlx | vector | off | off | base | 0.569 | 0.792 | 0.238 | 1.00 | 0.676 | 0.486 | 0.10 |
| G2 | E3 | hybrid | pin | off | base | 0.703 | 0.850 | 0.162 | 0.93 | 0.800 | 0.451 | 0.15 |
| G3 | `20261206-134504` | hybrid | pin | off | strict | 0.703 | 0.783 | 0.248 | 1.00 | 0.752 | 0.521 | 0.05 |
| G4 | `20261206-141412` | hybrid | pin | off | detail | 0.703 | 0.750 | 0.286 | 1.00 | 0.695 | 0.415 | 0.10 |
| G5 | `20261206-143458` | hybrid | pin | off | premise | 0.703 | 0.858 | 0.162 | 1.00 | 0.800 | 0.525 | 0.10 |
| G6 | `20261206-145820` | hybrid | pin | off | partial | 0.703 | 0.817 | 0.200 | 0.93 | 0.771 | 0.401 | 0.05 |
| G7 | E4 | hybrid | pin | cross | base | 0.787 | 0.883 | 0.114 | 0.87 | 0.819 | 0.654 | 0.10 |
| G8 | `20261207-042856` | vector | pin | cross | premise | 0.718 | 0.883 | 0.114 | 0.87 | 0.848 | 0.553 | 0.05 |
| G9 | `20261207-021157` | hybrid | off | cross | premise | 0.777 | 0.908 | 0.105 | 1.00 | 0.848 | **0.722** | 0.10 |
| G10 | E5 | hybrid | pin | cross | premise | 0.787 | 0.917 | 0.095 | **1.00** | 0.848 | **0.722** | 0.10 |
| G11 | `20261216-171119` | hybrid | pin | cross | notes | 0.787 | 0.783 | 0.229 | 0.87 | 0.752 | 0.497 | 0.05 |
| G12 | **E6** (E5 + `SCENE_COUNT=meta`) | hybrid | pin | cross | premise | 0.787 | 0.925 | 0.086 | **1.00** | 0.857 | 0.709 | 0.80 |
| G13 | agent (`--agent`, narzędzia) | hybrid | pin | cross | prompt agenta | 0.787* | 0.742 | 0.276 | 0.87 | 0.705 | 0.309 | 0.40 |
| G14 | E6_lista (E6 + `LIST_MODE=per_scene`) | hybrid | pin | cross | premise | 0.787 | 0.925 | 0.086 | **1.00** | 0.848 | **0.725** | **0.85** |
| G15 | **E7** – wersja końcowa etapu chunków (E6 + `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm`) | hybrid | pin | cross | premise | 0.787 | 0.933 | 0.076 | **1.00** | 0.867 | **0.725** | **0.85** |
| G16 | agent_hints (agent + `AGENT_HINTS=on`) | hybrid | pin | cross | prompt agenta + `HINT_RULES` | 0.787* | 0.733 | 0.286 | 0.87 | 0.714 | 0.300 | 0.55 |
| G17 | **E8** (E7 + `GRAPH_ANSWERS=lists`) | hybrid | pin | cross | premise | 0.787 | 0.933 | 0.076 | **1.00** | 0.876 | **0.747** | **0.95** |
| G18 | **E9** – wersja końcowa (E8 + `GRAPH_EVENTS=fuse`, `EVENT_TOP=10`) | hybrid | pin | cross | premise | 0.797 | **0.942** | **0.067** | **1.00** | **0.905** | 0.734 | **0.95** |
| G19 | E9_zdrr (E9 + `EVENT_RERANK=prefix`) | hybrid | pin | cross | premise | **0.813** | 0.925 | 0.076 | 0.93 | **0.905** | 0.655 | **0.95** |

Dodatkowo, sprzed przejścia na `-mlx` (te same 120 pytań, inne tagi modelu – nie porównujemy
wprost z G1–G10): E1 `qwen3.5:4b` refusal_ok 0.817, citation_hit 0.686, list_f1 0.499, 11.7 s;
E2 `qwen3.5:9b` refusal_ok 0.800, citation_hit 0.762, list_f1 0.389, 50.1 s
([omówienie](zloty_zbior.md#wyniki-e2-qwen359b)).

G11 i G12 zmierzono 2026-12-16, po przejściu na LangChain i Ragas. Powtórka E5 na tym kodzie dała
prawie te same metryki co G10 (refusal_ok 0.917, false_refusal 0.095, citation_hit 0.838,
list_f1 0.722), choć identyczny tekst miało tylko 75 ze 120 odpowiedzi – to punkt odniesienia dla
G11 i G12 ([omówienie](zloty_zbior.md#prompt-notes-promptnotes--wynik-negatywny)).

- **G11, prompt `notes`** (notatka do każdego fragmentu przed odpowiedzią): wynik negatywny,
  fałszywe odmowy 10 → 24 ze 105 pytań, `list_f1` −0.23.
- **G12 = E6, liczenie scen w kodzie**: na 16 pytań „ile scen…” o nagłówki odpowiada kod po
  metadanych wszystkich scen, bez LLM – wszystkie 16 poprawne. `count_ok` 0.10 → 0.80; pozostałe
  4 pytania o liczbę dotyczą treści scen (kominiarka, koperta, kamerka) albo łączą słowa, których
  razem nie ma w nagłówku (q057), i zostają dla modelu. Inne różnice (q076 `list_f1`, q100
  citation_hit) to zmienność modelu między przebiegami. Reguły powstały na pytaniach dev, więc
  wynik jest optymistyczny ([omówienie](zloty_zbior.md#liczenie-scen-w-kodzie-scene_countmeta)).
- **G13, agent z narzędziami** (2026-12-28, `eval/baseline/agent.*`, gałąź `agent-narzedzia`):
  zamiast potoku odpowiada agent (`create_agent`, `qwen3.5:4b-mlx`) z narzędziami `search_docs`
  (retrieval jak w E5/E6), `get_scene` i `find_scenes` ([opis](ewaluacja.md#tryb-agenta---agent-etap-e3-kursu)).
  \*R@5 to ranking samego retrievalu, taki sam jak w E6 – kontekst agenta zależy od jego wywołań
  narzędzi (`agent_recall` 0.76, średnio 1.24 wywołania na pytanie). Wynik negatywny: gorzej niż
  E6 we wszystkich metrykach oprócz fałszywej przesłanki (refusal_ok 0.20 → 0.60, 5 pytań);
  najwięcej traci w `agregacja_liczenie` (13 pytań gorzej, 2 lepiej), `kilka_zrodel` (`list_f1`
  0.71 → 0.17) i `ciaglosc_przedmiotu` (0.71 → 0.39). Hipotezy przyczyn 52 błędów
  (`scripts/bledy_agenta.py`): narzędzia nie dotarły do oczekiwanych scen – 35 (`find_scenes`
  z frazą, której nie ma w tekście, zwraca 0 scen, albo zwraca ponad 100), odmowa mimo trafnych
  scen – 11, limit kroków – 3, odpowiedź na pytanie bez odpowiedzi w dokumentach – 2 (q108, q114).
  Przy modelu 4b agent nie zastępuje E6; propozycje poprawek: [TODO](TODO.md#agent--wyniki-i-propozycje-poprawek).
- **G14, osobne pytanie do każdej sceny** (2026-12-28, `eval/baseline/E6_lista.*`): na pytania,
  których odpowiedzią jest zbiór scen, model ocenia osobno każdą z 10 scen z retrievalu (TAK/NIE
  + cytat), listę i liczbę składa kod ([opis](przeplyw_danych.md#listy-scen-osobne-pytanie-do-każdej-sceny-list_mode)).
  Nową ścieżką poszło 10 pytań (q040: żadna scena nie pasowała → zwykła ścieżka). `count_ok`
  0.80 → 0.85, `list_f1` 0.709 → 0.725, `cited_recall` 0.694 → 0.713, reszta metryk bez zmian.
  Najwięcej zyskuje liczenie po treści: q067 (kominiarka) 4 → 10 scen (poprawnie), q068 3 → 9
  (oczekiwane 11), q069 3 → 7 (8), q057 2 → 3 (6); `cited_recall` tych pytań 0.27–0.40 →
  0.50–1.00. Lepsze listy w q095–q097, bez zmian q051 i q052 (już 1.0); gorzej q031 (model
  odrzucił scenę 46, `list_f1` 0.86 → 0.67). Ograniczeniem jest teraz liczba kandydatów:
  przy 11 pasujących scenach i `LIST_CANDIDATES=10` nawet bezbłędny model nie da kompletu.
  Różnice poza tymi pytaniami (q034, q041, q079, q083, q100) to zmienność modelu.
- **Rozbijanie pytań dwuczęściowych** (2026-12-28, `eval/baseline/E6_split.*`, E6 +
  `SPLIT_QUESTIONS=llm`, pomiar częściowy `--ids` na 22 pytaniach z drugą częścią – nie wpisany
  do tabeli, bo średnie z 22 pytań nie są porównywalne z wierszami na 120): względem E6 na tych
  samych pytaniach refusal_ok 0.909 → 0.955, false_refusal 0.091 → 0.045, citation_hit 0.818 →
  0.909, `cited_recall` 0.607 → 0.689, `list_f1` (2 pytania) 0.46 → 0.62; czas 28 → 77 s.
  Pewne poprawy: q033 i q094 (odmowa → odpowiedź), q084; gorzej q053 (częściowa odpowiedź
  liczona jako odmowa), q023, q083 (mniej cytowanych scen). Na całym dev zysk będzie ~5× mniejszy
  (pozostałe 98 pytań idzie starą ścieżką) ([omówienie](zloty_zbior.md#rozbijanie-pytań-dwuczęściowych-split_questionsllm)).
- **Druga próba po odmowie** (2026-12-28, `eval/baseline/E6_retry.*`, E6 + `REFUSAL_RETRY=top`,
  pomiar częściowy na 24 pytaniach, na które E6 odmówiło): wynik praktycznie zerowy. Druga próba
  ruszyła w 8 pytaniach (najlepsza scena ≥ 1.0), przyjęta tylko w q117 (częściowe sprostowanie
  fałszywej przesłanki, bez oczekiwanej sceny 33); false_refusal na 9 pytaniach z odpowiedzią
  1.00 → 0.89, `correct_refusal` bez zmian (1.00 – q114, q115 znowu odmówiły), citation_hit 0
  → 0. Pozostałe fałszywe odmowy (q036, q038, q039, q094) mają najlepszą scenę z ujemnym score –
  odpowiedzi nie ma w kontekście, więc krótszy kontekst nie pomoże
  ([omówienie](zloty_zbior.md#druga-próba-po-odmowie-refusal_retrytop--wynik-zerowy)).
- **Kontekst w kolejności scen** (2026-12-28, `eval/baseline/E6_ctx.*`, E6 + `CONTEXT_ORDER=scene`,
  pomiar częściowy na 20 pytaniach `ciaglosc_przedmiotu`): wynik mieszany. Lepiej w pytaniach
  o przebieg – q055 („ostatni raz”: 65 → 87, poprawnie), q082 (sceny w kolejności 6, 11, 50),
  citation_hit 0.90 → 0.95, `cited_recall` 0.56 → 0.60; gorzej w listach – `list_f1` (7 pytań)
  0.71 → 0.57 (q052: „sceny 4 i 10” zamiast 4 i 87, q076: brak numerów scen). Najlepsza scena
  przestaje być na 1. miejscu kontekstu. Flaga zmienia każde pytanie, więc wynik z 20 pytań jest
  tylko wstępny; nie wchodzi do pomiaru łącznego
  ([omówienie](zloty_zbior.md#kontekst-w-kolejności-scen-context_orderscene--wynik-mieszany)).
- **G15 = E7, pomiar łączny** (2026-12-29, `eval/baseline/E7.*`, pełny dev): E6 +
  `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm` (bez wstrzymanego `CONTEXT_ORDER` i odrzuconego
  `REFUSAL_RETRY`). Ścieżki się nie nakładają: 22 pytania rozbite na podpytania, 10 przez
  per_scene (pytania dwuczęściowe per_scene pomija), 88 bez zmian ścieżki. Względem E6:
  refusal_ok 0.925 → 0.933, false_refusal 0.086 → 0.076, citation_hit 0.857 → 0.867,
  `cited_recall` 0.694 → 0.728, `count_ok` 0.80 → 0.85, `list_f1` 0.709 → 0.725; R@5, MRR
  i `correct_refusal` bez zmian. Zmiany pytań powtarzają pomiary osobne: lepiej q033, q094
  (odmowa → odpowiedź), q084, q093, q076 (split) oraz q067–q069, q095, q097 (per_scene); gorzej
  q053 (nowa fałszywa odmowa), q023, q083, q087 (split) i q031 (per_scene). Zmienność modelu:
  q100 (citation_hit 1 → 0), q079, q035. Najlepszy wynik na dev, ale zysk jest mały
  (1 pytanie = 0.8 p.p.) i kosztuje czas: 21.9 → 36.4 s na pytanie. Na teście zysk jest większy
  i E7 zostało wersją końcową ([E7 na zbiorze test](#5-dev-a-test-e1-i-e5-na-zbiorze-test);
  [omówienie](zloty_zbior.md#pomiar-łączny-e7-e6--list_modeper_scene--split_questionsllm)).
- **Graf, pomiar częściowy** (2026-12-29, `eval/baseline/graf_lists_18.*`, `graf_expand_18.*`;
  18 pytań dev, które obejmuje `GRAPH_ANSWERS` – nie porównuj średnich z wierszami G):
  `lists` `count_ok` 0.333 → 1.000 (3 pytania), `list_f1` 0.742 → 0.814 (7), czas 54.9 → 30.4 s;
  `expand` `list_f1` 0.677 i cited_recall 0.602 → 0.759, ale 3 pytania gorzej. `lists` → E8
  ([omówienie](przeplyw_danych.md#odpowiedzi-z-grafu-graph_answers-graph_answerslistsexpand-graphrag-etap-3)).
- **G19 = E9_zdrr, opis zdarzeń dla cross-encodera** (2026-12-30, `eval/baseline/E9_zdrr.*`, pełny
  dev, `f86f00d-dirty` – kod zacommitowany po pomiarze w `7700348`): E9 + `EVENT_RERANK=prefix`. Retrieval jak w R19 (R@5 0.797 → 0.813,
  MRR 0.933 → 0.938), ale generacja nie zyskuje: refusal_ok 0.942 → 0.925, false_refusal
  0.067 → 0.076, `correct_refusal` 1.00 → 0.93, citation_hit bez zmian (0.905), `cited_recall`
  0.784 → 0.780, `list_f1` 0.734 → 0.655, `count_ok` bez zmian. Lepiej q117 (fałszywa przesłanka
  „Gucci wyjmuje pieniądze z sejfu” – scena 33 w top-5, model koryguje, że tylko liczy), q086,
  q092, q100, q116. Gorzej q081 (`list_f1` 0.8 → 0: s45 zamiast s62 w top-5, a odpowiedź bez
  numerów scen w pierwszej linii – sam ten jeden wiersz to większość spadku `list_f1`), q108
  (pytanie bez odpowiedzi w dokumentach: zamiast odmowy „kręcimy w dzień, jak podaje nagłówek”),
  q033 i q039 (odmowy przy prawie tym samym retrievalu – zmienność modelu) oraz q014.
  Wniosek: lepszy ranking nie przekłada się na odpowiedzi modelu 4b; E9 zostaje bez
  `EVENT_RERANK`. Średni czas jak w E9 (50.5 s/pytanie; przebieg szedł przy prawie pełnym swapie).
- **G18 = E9, retrieval po zdarzeniach – wersja końcowa** (2026-12-30, `eval/baseline/E9.*`, pełny
  dev, `f86f00d-dirty` – kod etapów 4–6 zacommitowany po pomiarze w `d63f68b` i `7700348`): E8 + `GRAPH_EVENTS=fuse`
  `EVENT_TOP=10`. Retrieval jak w R18 (R@5 0.787 → 0.797, MRR 0.916 → 0.933). Względem E8:
  refusal_ok 0.933 → 0.942, false_refusal 0.076 → 0.067, citation_hit 0.876 → 0.905,
  `cited_recall` 0.751 → 0.784, `count_ok` bez zmian (0.95), `list_f1` 0.747 → 0.734.
  Lepiej m.in. q039 (zamiast odmowy poprawne „Brolin i Zanieś”), q053 (stuła w s16 zamiast odmowy),
  q094 (`cited_recall` 0.17 → 0.67, s26 i s47 trafiły do top-5), q079, q080, q002, q014.
  Gorzej q040 (nowa kandydatka s92 wypchnęła s42, model odmówił), `list_f1` w q081 i q096
  (q096 straciła s26 w top-5) oraz `cited_recall` w q088 i q090 przy prawie tym samym
  retrievalu (zmienność modelu). Koszt: 36.2 → 50.4 s/pytanie (pytania rozbite 77 → 118 s,
  pozostałe 27 → 35 s) – cross-encoder ocenia do 30 kandydatów zamiast 20, także w każdym
  podpytaniu.
- **G17 = E8, odpowiedzi z grafu** (2026-12-29, `eval/baseline/E8.*`, pełny dev, commit
  `f86f00d`): E7 + `GRAPH_ANSWERS=lists`. Graf odpowiada na 6 pytań (q031, q051, q055, q067–q069),
  pozostałe 114 idą jak w E7. Względem E7: citation_hit 0.867 → 0.876, `cited_recall`
  0.728 → 0.751, `count_ok` 0.85 → 0.95, `list_f1` 0.725 → 0.747; R@5, MRR, refusal_ok,
  false_refusal i `correct_refusal` bez zmian. Lepiej q031 (`list_f1` 0.67 → 1.0), q055 (cytat
  z właściwej sceny), q068 i q069 (`count_ok`); q051 i q067 były dobre już w E7, teraz bez LLM
  (0 s zamiast 47–65 s). Gorzej tylko q076 (`list_f1` 0.67 → 0.57) – ścieżka bez grafu, czyli
  zmienność modelu. Średni czas bez zmian (36.4 → 36.2 s/pytanie): oszczędność ~5 min na 6
  pytaniach zjadła zmienność czasu pozostałych.
- **G16, agent z podpowiedziami** (2026-12-29, `eval/baseline/agent_hints.*`, `--agent` +
  `AGENT_HINTS=on`): podpowiedzi przy pustym / za szerokim wyniku `find_scenes`, zasada „odmawiaj
  po drugiej nieudanej próbie” i blokada powtórzonego `get_scene`. Względem G13: refusal_ok 0.742 → 0.733, false_refusal 0.276 → 0.286, citation_hit 0.705 → 0.714, `count_ok` 0.40 → 0.55, `list_f1` 0.309 → 0.300; wywołań
  narzędzi 1.24 → 1.46 na pytanie. Zysk tylko w `agregacja_liczenie` (refusal_ok 0.45 → 0.65,
  `count_ok` 0.40 → 0.55), straty w `potoczne_parafrazy` (refusal_ok 0.80 → 0.50) i
  `falszywa_przeslanka` (0.60 → 0.20). Wynik negatywny – agent dalej daleko za E6/E7
  ([omówienie](zloty_zbior.md#podpowiedzi-agenta-agent_hintson--wynik-negatywny)).

### Wkład składników: E5 bez jednego składnika

Od E5 odejmujemy po jednym składniku, reszta bez zmian (Δ = wynik bez składnika − E5):

| bez składnika | pomiar | Δ R@5 | Δ refusal_ok | Δ false_refusal | Δ correct_refusal | Δ citation_hit | Δ list_f1 | pytania gorzej / lepiej (refusal_ok) |
|---|---|---|---|---|---|---|---|---|
| prompt `premise` (→ `base`) | G7 = E4 | 0 | −0.034 | +0.019 | −0.13 | −0.029 | −0.068 | 5 / 1 |
| reranking | G5 | −0.084 | −0.059 | +0.067 | 0 | −0.048 | −0.197 | 7 / 0 |
| hybrid (→ vector) | G8 | −0.069 | −0.034 | +0.019 | −0.13 | 0 | −0.169 | 5 / 1 |
| filtr scen `pin` | G9 | −0.010 | −0.009 | +0.010 | 0 | 0 | 0 | 1 / 0 |

**Wnioski.**

1. **Reranking ma największy wpływ na odpowiedzi**: lepsza kolejność kontekstu to mniej
   fałszywych odmów (0.162 → 0.095) i dużo pełniejsze listy (`list_f1` +0.20). Trafna scena na
   1. miejscu kontekstu zamiast na 4.–5. wystarcza, żeby model 4b odpowiedział zamiast odmówić.
2. **Hybrid** jest drugi: bez niego spada recall, a przez to `list_f1` (−0.17 – pytania o kilka
   scen i ciągłość przedmiotu). Ciekawe: bez hybrid wracają też **zmyślenia w pytaniach bez
   odpowiedzi** (correct_refusal 1.00 → 0.87: q109, q115) – gorszy kontekst zawiera sceny
   „prawie pasujące”, z których model składa odpowiedź (q115: „nie jest podana nazwa utworu”
   – formuła, której `is_refusal` nie rozpoznaje).
3. **Prompt `premise`** nie zmienia retrievalu, ale naprawia 5 pytań: dwa bez odpowiedzi (q109,
   q111 – brak zmyśleń), trzy z błędną/potoczną przesłanką (q025, q056, q075).
4. **Filtr scen** – efekt w granicach szumu (1 pytanie, q034 – pytanie o konkretną scenę).
5. **Warianty promptu** (G2–G6, bez rerankingu): tylko `premise` nie pogarsza żadnej metryki;
   `strict` i `detail` zwiększają fałszywe odmowy (0.16 → 0.25 / 0.29) – zasada „nie podawaj
   szczegółów, których nie ma w kontekście” sprawia, że model odmawia przy niepełnym kontekście.
   `partial` (odpowiadaj częściowo) – mniej trafnych cytatów i krótsze listy.
6. **Ścieżka E1mlx → E5** (G1 → G10): R@5 +0.22, refusal_ok +0.13, false_refusal −0.14
   (0.238 → 0.095), citation_hit +0.17, list_f1 +0.24. `count_ok` (zawyżone o 0.05, patrz
   [ewaluacja](ewaluacja.md#metryki); dokładna liczba w pytaniach
   „ile…”) stoi w miejscu (0.05–0.15) – ograniczenie top-k = 5 przy pytaniach o 6–15 scen, nie
   do naprawienia lepszym rankingiem.

## 3. Wpływ na kategorie pytań

### Retrieval: recall@5 per kategoria (dev)

| kategoria (pytań) | vector | vector + pin | hybrid | hybrid + pin (E3) | vector + rerank | vector + pin + rerank | hybrid + rerank | **E4/E5** |
|---|---|---|---|---|---|---|---|---|
| `fakt_jedna_scena` (20) | 0.80 | 0.90 | 0.85 | 0.95 | 0.90 | 0.95 | 1.00 | **1.00** |
| `potoczne_parafrazy` (10) | 0.90 | 0.90 | 0.95 | 0.95 | 1.00 | 1.00 | 1.00 | **1.00** |
| `kilka_zrodel` (30) | 0.566 | 0.633 | 0.642 | 0.676 | 0.699 | 0.733 | 0.702 | **0.735** |
| `ciaglosc_przedmiotu` (20) | 0.415 | 0.415 | 0.574 | 0.574 | 0.626 | 0.626 | 0.719 | **0.719** |
| `agregacja_liczenie` (20) | 0.299 | 0.299 | 0.465 | 0.465 | 0.454 | 0.454 | 0.608 | **0.608** |
| `falszywa_przeslanka` (5) | 0.70 | 0.70 | **0.867** | **0.867** | 0.567 | 0.567 | 0.80 | 0.80 |

(`brak_w_dokumentach` i `spoza_zakresu` nie mają oczekiwanych scen – bez recall.)

- **`pin`** działa tylko w `fakt_jedna_scena` i `kilka_zrodel` (pytania z numerem sceny).
- **Hybrid** najbardziej pomaga pytaniom o **przedmioty i agregacji** (`ciaglosc_przedmiotu`
  +0.16, `agregacja_liczenie` +0.17): to pytania z konkretnym słowem („ornat”, „radiowóz”,
  „BAZA”), które BM25 znajduje dosłownie, a embedding całej sceny rozmywa.
- **Reranking** pomaga wszędzie poza **fałszywą przesłanką**, gdzie bez hybrid szkodzi
  (0.70 → 0.57; tylko 5 pytań, więc to ~1 scena): cross-encoder ocenia zgodność z pytaniem,
  a pytanie z błędnym założeniem promuje sceny pasujące do błędnej wersji. Z hybrid wynik
  wraca do 0.80.

### Generacja: refusal_ok i list_f1 per kategoria (dev)

| kategoria | E1mlx | E3 | E3 + `premise` | E4 | **E5** | E5 bez `pin` | E5 bez hybrid |
|---|---|---|---|---|---|---|---|
| `fakt_jedna_scena` | 0.90 | 0.95 | 0.95 | 1.00 | **1.00** | 1.00 | 0.95 |
| `potoczne_parafrazy` | 0.90 | 1.00 | 0.90 | 0.90 | **1.00** | 1.00 | 1.00 |
| `kilka_zrodel` | 0.70 | 0.77 | 0.73 | 0.87 | 0.83 | 0.80 | 0.87 |
| `ciaglosc_przedmiotu` | 0.95 | 0.90 | 0.95 | 1.00 | **1.00** | 1.00 | 1.00 |
| `agregacja_liczenie` | 0.65 | 0.85 | 0.90 | 0.85 | **0.95** | 0.95 | 0.85 |
| `falszywa_przeslanka` | 0.00 | 0.20 | 0.20 | 0.20 | 0.20 | 0.20 | 0.20 |
| `brak_w_dokumentach` | 1.00 | 0.90 | 1.00 | 0.80 | **1.00** | 1.00 | 0.80 |
| `spoza_zakresu` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| list_f1 `ciaglosc_przedmiotu` | 0.42 | 0.44 | 0.56 | 0.65 | **0.73** | 0.73 | 0.53 |
| list_f1 `kilka_zrodel` | 0.60 | 0.46 | 0.46 | 0.67 | **0.71** | 0.71 | 0.60 |

- **`falszywa_przeslanka` nie drgnęła** (0.20 = 1 z 5 pytań we wszystkich konfiguracjach od
  E3): pytania mają odpowiedź (sprostowanie), a model zaczyna od formuły odmowy („W kontekście
  nie ma informacji o aresztowaniu…”) i dopiero dalej prostuje – `is_refusal` liczy to jako
  fałszywą odmowę. Ocena ręczna uznaje 4 z 5 odpowiedzi E5 (błędna jest q118 – fałszywe
  sprostowanie), więc to problem zarówno formy odpowiedzi (few-shot na sprostowanie –
  [TODO](TODO.md)), jak i heurystyki.
- **`brak_w_dokumentach`**: sam reranking (E4) pogorszył odmowy (0.90 → 0.80) – trafniejszy,
  ale „bliski” kontekst kusi model do odpowiedzi; `premise` to naprawia (1.00). Bez hybrid
  problem wraca nawet z `premise`.
- **Listy** (`list_f1`) rosną z każdym ulepszeniem retrievalu – model wymienia tylko to, co
  widzi w top-5.

## 4. Koszt czasowy

Średni czas na pytanie z generacją (MacBook, Ollama na GPU, reranker na CPU):

| konfiguracja | s/pytanie | narzut |
|---|---|---|
| E1mlx (vector, base) | 8.4 | – |
| E3 (hybrid + pin) | 8.7 | +0.3 s – BM25 liczy Qdrant w tym samym zapytaniu |
| E3 + `premise` | 10.2 | +1.5 s – dłuższy prompt i dłuższe odpowiedzi |
| E4 (+ reranking) | 27.5 | **+19 s – cross-encoder na 20 kandydatach, CPU** (bez obciążenia laptopa ~11–16 s) |
| E5 (+ `premise`) | 29.6 | +2 s |
| E6 (+ liczenie scen w kodzie) | 21.9 | 16 pytań bez retrievalu i LLM (~0 s); część różnicy to mniejsze obciążenie laptopa |
| agent + `AGENT_HINTS=on` | 23.5 | więcej wywołań narzędzi (1.46 zamiast 1.24), ale krótsze odpowiedzi; cały przebieg ~75 min |
| agent (narzędzia, `4b-mlx`) | 26.4 | +4.5 s względem E6 – kilka wywołań LLM na pytanie; cały przebieg 102 min (~51 s/pytanie z retrievalem do metryk) |
| E6_ctx (+ `CONTEXT_ORDER=scene`, 20 pytań) | 23.3 | bez dodatkowych wywołań LLM (E6 na tych pytaniach 29.6 s – różnica to obciążenie laptopa) |
| E6_retry (+ `REFUSAL_RETRY=top`, 24 pytania z odmową) | 27.6 | jak E6 (28.2 s): druga próba tylko w 8 pytaniach, krótki kontekst |
| E6_split (+ `SPLIT_QUESTIONS=llm`, 22 pytania) | 77.2 | E6 na tych pytaniach 28.4 s: +1 wywołanie LLM i 2–3 dodatkowe retrievale z rerankingiem (do ~4 min na pytanie z 3 podpytaniami) |
| E7 (E6 + `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm`) | 36.4 | pytania rozbite (22) 28.4 → 71.8 s, per_scene (10) 24.2 → 66.5 s, pozostałe (88) 20.0 → 24.1 s |
| E9 (E8 + `GRAPH_EVENTS=fuse`, `EVENT_TOP=10`) | 50.4 | E8 36.2 s: do 10 dodatkowych kandydatów dla cross-encodera w każdym retrievalu; pytania rozbite 77 → 118 s, pozostałe 27 → 35 s |
| E6_lista (+ `LIST_MODE=per_scene`) | 46.3 | pytania list 24.2 → 82.8 s (10 kolejnych wywołań LLM); pozostałe pytania też 2× wolniej (21.7 → 43.0 s) – mocne obciążenie laptopa, czasów nie porównujemy wprost |
| query rewriting | – | +~2 s (`rewrite`) / ~5 s (`hyde`) na pytanie, +1 wywołanie LLM |
| E2 (`9b` zamiast `4b`) | 50.1 | 4× wolniej niż E1 |

Pomiary „E5 bez `pin`” (35.1 s) i „E5 bez hybrid” (39.2 s) szły w nocy przy prawie pełnym
swapie (19.7 z 20 GB) – ich czasy są zawyżone i nie nadają się do porównań; metryki jakości
nie zależą od czasu.

**Wniosek:** prawie cały koszt E5 to reranking (~2/3 czasu pytania). Hybrid i filtr scen są
praktycznie darmowe. Dlatego domyślne `.env.example` zostaje bez rerankingu (starter ma działać
szybko na słabszych laptopach), a E5 włącza się czterema zmiennymi w `.env`.

## 5. Dev a test: E1 i E5 na zbiorze test

Zgodnie z [zasadami zbioru testowego](ewaluacja.md#zbiór-testowy--zasady) zbiór `test`
(40 pytań, q121–q160) uruchomiono tylko dla konfiguracji końcowej (E5) i odniesienia (E1 na
`qwen3.5:4b-mlx`, domyślny `.env`). Pliki: `eval/baseline/E1_test.*`, `eval/baseline/E5_test.*`.

| metryka | E1mlx dev | E5 dev | Δ dev | E1 test | E5 test | Δ test |
|---|---|---|---|---|---|---|
| recall@1 | 0.340 | 0.513 | +0.17 | 0.396 | 0.509 | +0.11 |
| recall@5 | 0.569 | 0.787 | +0.22 | 0.694 | 0.807 | +0.11 |
| MRR | 0.683 | 0.911 | +0.23 | 0.746 | 0.882 | +0.14 |
| refusal_ok | 0.792 | 0.917 | +0.13 | 0.825 | 0.825 | **0** |
| false_refusal ↓ | 0.238 | 0.095 | −0.14 | 0.194 | 0.194 | **0** |
| correct_refusal | 1.00 | 1.00 | 0 | 1.00 | 1.00 | 0 |
| citation_hit | 0.676 | 0.848 | +0.17 | 0.722 | 0.778 | +0.06 |
| list_f1 | 0.486 | 0.722 | +0.24 | 0.316 | 0.562 | +0.25 |
| s/pytanie | 8.4 | 29.6 | | 9.6 | 24.3 | |

Na teście E5 jest lepsze w 10 pytaniach, gorsze w 2 (recall@5); refusal_ok: 3 lepiej
(q142, q148, q154), 3 gorzej (q125, q128, q136).

**Wnioski.**

1. **Poprawa retrievalu się uogólnia**, choć jest mniejsza niż na dev (R@5 +0.11 zamiast +0.22).
   Pytania testowe są dla E1 łatwiejsze (R@5 0.69 zamiast 0.57) przy podobnych proporcjach
   kategorii, więc E5 ma mniej do poprawienia. Na teście najwięcej zyskują `agregacja_liczenie`
   (R@5 0.43 → 0.67) i `ciaglosc_przedmiotu` (0.64 → 0.79) – te same kategorie co na dev.
2. **Poprawa odmów się nie uogólnia**: refusal_ok i false_refusal są na teście identyczne dla
   E1 i E5. E5 naprawia 3 pytania (lepszy kontekst), ale psuje 3 inne – odmowy „nie ma
   informacji, dlaczego…” mimo trafnych scen. Zysk z dev (+0.13) wynikał w dużej części
   z dobierania promptu `premise` i reguły `is_refusal` na pytaniach dev (dopasowanie do dev).
3. **Listy i cytowania** poprawiają się na teście podobnie jak na dev (`list_f1` +0.25,
   citation_hit +0.06), bo zależą głównie od retrievalu.
4. Mała próba: 1 pytanie testowe = 2.5 p.p., kategorie po 1–10 pytań – różnice w kategoriach
   testu traktujemy jako orientacyjne.

**E6 na zbiorze test** (`eval/baseline/E6_test.*`, 2026-12-20): metryki identyczne z E5_test
(R@5 0.807, refusal_ok 0.825, false_refusal 0.194, `count_ok` 0.333, `list_f1` 0.562, ten sam
ranking). Kod nie policzył żadnego pytania: wszystkie 6 pytań testowych o liczbę (q148–q152, q154)
dotyczy treści scen, nie nagłówków, i poprawnie trafiło do modelu. Test nie potwierdza więc ani
nie obala zysku z dev – w teście nie ma pytań, których dotyczy zmiana. Czas 35.3 s na pytanie
(laptop na baterii) nie nadaje się do porównań.

**Agent na zbiorze test** (`eval/baseline/agent_test.*`, 2026-12-28, etap E3 kursu):

| metryka | E6_test | agent_test |
|---|---|---|
| refusal_ok | 0.825 | **0.975** |
| false_refusal ↓ | 0.194 | **0.000** |
| correct_refusal | **1.00** | 0.75 |
| citation_hit | 0.778 | **0.944** |
| cited_recall | 0.579 | **0.689** |
| count_ok | 0.333 | 0.333 |
| list_f1 | **0.562** | 0.333 |
| s/pytanie | 35.3 | 45.5 |

Metryki automatyczne wypadają lepiej niż na dev, ale ręczne przeczytanie zmienionych odpowiedzi
daje mniej więcej remis. Według skryptu agent jest lepszy w 7 pytaniach (q125, q128, q130, q134,
q136, q139, q156), ale naprawdę lepsze są tylko q125, q128 i częściowo q136; w q134, q139 i q156
agent nie odmawia, tylko przyjmuje fałszywą przesłankę (heurystyka odmów tego nie widzi), q130
to remis. Gorzej: q149 (8 scen zamiast 3), q153, q159 (zmyślone „0,5 litra” – stąd
correct_refusal 0.75). Wniosek: wynik testu nie zmienia decyzji – agent nie zastępuje E6.
Obserwacja poboczna: krótszy kontekst (wynik jednego narzędzia) daje mniej fałszywych odmów, co
wspiera podejście „osobne pytanie do każdej sceny” (G14).

**E7 na zbiorze test** (`eval/baseline/E7_test.*`, 2026-12-29, jednorazowy pomiar wersji
z G15):

| metryka | E6_test | E7_test |
|---|---|---|
| recall@5 / MRR | 0.807 / 0.882 | 0.807 / 0.882 |
| refusal_ok | 0.825 | **0.875** |
| false_refusal ↓ | 0.194 | **0.139** |
| correct_refusal | **1.00** | **1.00** |
| citation_hit | 0.778 | **0.806** |
| cited_recall | 0.579 | **0.649** |
| count_ok | 0.333 | **0.667** |
| list_f1 | 0.562 | **0.615** |
| s/pytanie | 35.3 | 36.4 |

Przez per_scene poszło 9 pytań (q143, q144, q148–q154), rozbite na podpytania – 6 pytań
dwuczęściowych (q129, q136–q138, q142, q145). Lepiej: q151
(imię psa: 3 → 5 scen, poprawnie), q152 (Matka pali: 1 → 2 sceny, poprawnie), q150 (radiowóz:
odmowa → 1 scena z 2), q136 (pies Staruszka: odmowa → poprawna odpowiedź), pełniejsze listy
w q143, q144, q153. Gorzej: q138 (kierowca – brak cytatu sceny spowiedzi; treść słaba w obu
wersjach). W kategoriach: `agregacja_liczenie` refusal_ok 0.86 → 1.00, `count_ok` 0.33 → 0.67;
`kilka_zrodel` refusal_ok 0.70 → 0.80; `ciaglosc_przedmiotu` `list_f1` 0.64 → 0.72. Wynik
testu jest lepszy niż zysk na dev, bo w teście wszystkie pytania o liczbę dotyczą treści scen –
tam per_scene pomaga najbardziej. Czasy nie są porównywalne wprost (E6_test mierzony na
baterii). Wniosek: **E7 zostaje wersją końcową**; przy 40 pytaniach (1 pytanie = 2.5 p.p.)
wynik jest orientacyjny.

**E8 na zbiorze test** (`eval/baseline/E8_test.*`, 2026-12-29, jednorazowy pomiar wersji z G17,
kod z commita `f86f00d`; `-dirty` w wyniku to tylko niezacommitowana dokumentacja): wszystkie
metryki jakości **identyczne z E7_test** (refusal_ok 0.875, false_refusal 0.139, citation_hit
0.806, `cited_recall` 0.649, `count_ok` 0.667, `list_f1` 0.615; R@5 i MRR bez zmian), również
pytanie po pytaniu. Graf odpowiedział na 1 pytanie (q149 „w ilu scenach pojawia się Zanieś”:
3 sceny, poprawnie – jak per_scene w E7, ale w 0 s zamiast 58 s). Pozostałe pytania o listy i
liczby w teście mają warunek, którego graf nie zna, więc zgodnie z regułą idą zwykłą ścieżką
(q143 „wątek sejfu”, q144 „napis na kopertach”, q148 „Filip mówi, że…”, q151 „pada imię”,
q152 „pali papierosa”, q154 bez encji). Dwa przypadki pokazują koszt ostrożnej reguły: w q150
(„radiowóz policji”) i q153 („mała kamerka do nagrywania spowiedzi”) lista z grafu byłaby
zgodna ze złotym zbiorem, ale słowa „policji” i „do nagrywania spowiedzi” nie są w `_FILLER`.
Tych pytań **nie używamy do strojenia** (zasady testu) – wniosek o rozpoznawaniu określeń
przedmiotu trzeba sprawdzić na dev. Średni czas 36.4 → 46.3 s/pytanie (pytania per_scene
wolniejsze o 5–25 s – zmienność obciążenia, bo ścieżka się nie zmieniła). Wniosek: E8 nie
pogarsza testu i przyspiesza pytania obsłużone grafem, ale na teście poprawy nie widać –
w teście pytania o liczbę dotyczą głównie treści scen, nie samej obecności encji.

**E9 na zbiorze test** (`eval/baseline/E9_test.*`, 2026-12-30, jednorazowy pomiar wersji z G18,
commit `9404b5f`, czysty kod): retrieval lepszy niż w E7_test/E8_test – R@3 0.711 → 0.752, R@5
0.807 → 0.834, MRR 0.882 → 0.884 (lepiej q142 i q155, gorzej żadne), czyli zysk z dev
(R@5 +0.010) utrzymuje się i jest większy. Odpowiedzi: refusal_ok (0.875), false_refusal (0.139),
`correct_refusal` (1.00), citation_hit (0.806) i `count_ok` (0.667) bez zmian; `list_f1`
0.615 → 0.648 (q153), `cited_recall` 0.649 → 0.630. Lepiej q142 (`ciaglosc_przedmiotu`: druga
scena w top-5 i zacytowana, `cited_recall` 0.5 → 1.0) i q153 (`list_f1` 0.4 → 0.5); gorzej
`cited_recall` w q135–q137 (`kilka_zrodel`: odpowiedź poprawna, ale cytuje 1 z 2–3 scen).
Średni czas 46.3 → 45.3 s/pytanie. Wniosek: zdarzenia z grafu poprawiają retrieval także na
teście, ale model 4b prawie nie zamienia tego na lepsze odpowiedzi – na teście zmiana jest
w granicach szumu (2 pytania lepiej, 3 gorzej w `cited_recall`).

### Ocena ręczna pełnych arkuszy (2026-12-16)

Wszystkie 200 odpowiedzi ocenione ręcznie i sprawdzone z tekstem scenariusza (zastępuje ocenę
skróconego arkusza z 2026-12-12):

| pomiar | poprawne | dokładność | `brak_fragmentu` | `blad_ekstrakcji` | `zla_odmowa` | `halucynacja` |
|---|---|---|---|---|---|---|
| E1_test | 20/40 | 0.50 | 11 | 8 | 1 | 0 |
| E5_test | 20/40 | 0.50 | 6 | 10 | 4 | 0 |
| E5 (dev) | 55/120 | 0.46 | 30 | 28 | 2 | 5 |
| E9_test¹ | 21/40 | 0.53 | 5 | 10 | 3 | 1 |
| agent_test¹ | 20/40 | 0.50 | 8 | 10 | 0 | 2 |

¹ 2026-12-31, ocena modelu (Claude) na podstawie odpowiedzi wzorcowej i fraz ze złotego zbioru,
według tych samych zasad co E1_test i E5_test; niepewne oceny oznaczone `NIEPEWNE` w `uwagach`
(E9: q133, q135, q142; agent: q125, q131, q135, q136).

- **E9 na teście: 21/40, praktycznie jak E1 i E5 (20/40).** Względem E5 naprawia liczenie scen
  (q151, q152), psuje q129 (dzierganie czapek przypisane Kurczakom). Bez zmian zostają odwrócone
  kolejności zdarzeń (q145, q146), zły powód (q140) i odmowy mimo sceny w kontekście (q125, q128,
  q139). `brak_fragmentu` maleje od E1 (11 → 5), błędów ekstrakcji przybywa (8 → 10).
- **Agent na teście: 20/40.** Trafia tam, gdzie E5/E9 odmawiają (q125, q128, q143, q145), ale
  przyjmuje fałszywą przesłankę (q156), zmyśla (q141, q159) i przy liczeniu zostaje z niepełną
  listą, gdy `find_scenes` nie zwróci wszystkich scen (q150–q153).
- **Na teście E1 i E5 mają tę samą dokładność.** E5 naprawia 5 pytań (q123, q144, q149, q154,
  q155) i psuje 5 innych (q125, q128, q131, q133, q140).
- **Zmienia się przyczyna błędów**: lepszy retrieval zmniejsza `brak_fragmentu` (11 → 6), ale
  przybywa błędów ekstrakcji (8 → 10) i odmów mimo sceny w kontekście (1 → 4).
- **Dev, E5**: bardzo dobre fakty z jednej sceny (0.95) i pytania bez odpowiedzi w dokumentach
  (1.00); najsłabsze liczenie scen (0.05), `ciaglosc_przedmiotu` (0.20) i `kilka_zrodel` (0.27).
- Odmowę bez sprostowania przy fałszywej przesłance liczymy jako poprawną odmowę (fałszywa
  przesłanka na dev: 0.80, 4 z 5 pytań).

## Podsumowanie

Wersja opisowa z argumentacją każdej zmiany: [podsumowanie_chunki.md](podsumowanie_chunki.md).

| składnik | wpływ na retrieval | wpływ na odpowiedzi | koszt | decyzja |
|---|---|---|---|---|
| hybrid (BM25 + RRF) | **duży** (+0.07–0.11 R@5) | listy, mniej zmyśleń | ~0 | w E5 |
| reranking (cross-encoder) | **duży** (+0.08–0.13 R@5, +0.09–0.18 MRR) | **największy** (false_refusal, listy) | +19 s/pytanie | w E5 |
| filtr scen `pin` | mały, po rerankingu ~0 | ~0 | 0 | w E5 (nie szkodzi) |
| prompt `premise` | – | średni (odmowy, błędna przesłanka) na dev, ~0 na teście | +2 s | w E5 |
| liczenie scen w kodzie (`SCENE_COUNT=meta`) | – | **duży** dla pytań o nagłówki (`count_ok` 0.10 → 0.80 na dev), w teście brak takich pytań | ~0 (mniej wywołań LLM) | w E6 |
| prompty `strict`, `detail`, `partial`, `notes` | – | ujemny (fałszywe odmowy) | – | odrzucone |
| query rewriting `rewrite` / `hyde` | ujemny / zerowy | – | +1 wywołanie LLM | odrzucone |
| większy LLM (`9b`) | – | cytowania lepsze, listy gorsze | 4× wolniej | odrzucone |
| agent z narzędziami (`get_scene`, `find_scenes`, `4b`) | – | ujemny na dev (refusal_ok −0.18, `count_ok` −0.40, `list_f1` −0.40), na teście remis w ocenie ręcznej | +4.5 s, kilka wywołań LLM | odrzucone przy 4b |
| podpowiedzi agenta (`AGENT_HINTS=on`) | – | ~0 względem agenta (`count_ok` +0.15, refusal_ok −0.01; 15 pytań lepiej, 13 gorzej) | +0.2 wywołania narzędzi na pytanie | odrzucone |
| kontekst w kolejności scen (`CONTEXT_ORDER=scene`) | – | mieszany na 20 pytaniach `ciaglosc_przedmiotu` (pytania „ostatni raz” lepiej, `list_f1` −0.14) | 0 | wstrzymane (bez pełnego dev) |
| druga próba po odmowie (`REFUSAL_RETRY=top`) | – | ~0 (1 z 9 fałszywych odmów naprawiona częściowo, poprawne odmowy bez zmian) | +1 wywołanie LLM przy odmowie z wysokim score | odrzucone |
| rozbijanie pytań dwuczęściowych (`SPLIT_QUESTIONS=llm`) | – | dodatni na 22 pytaniach dwuczęściowych (false_refusal −0.05, citation_hit +0.09, `cited_recall` +0.08); na pełnym dev razem z per_scene (E7) refusal_ok +0.008, citation_hit +0.010; na teście q136 odmowa → odpowiedź, gorzej q138 | ~+45 s na pytanie dwuczęściowe | w E7 |
| osobne pytanie do każdej sceny (`LIST_MODE=per_scene`) | – | średni dla list i liczenia po treści (`count_ok` 0.80 → 0.85, `list_f1` +0.016 na dev); **duży na teście** w E7 (`count_ok` 0.33 → 0.67, q150 odmowa → odpowiedź) | +10 krótkich wywołań LLM na pytanie listy | w E7 |
| GraphRAG: listy scen z grafu (`GRAPH_ANSWERS=lists`) | – | dodatni na dev (`count_ok` 0.85 → 0.95, `list_f1` +0.022), na teście 0 (graf obsługuje 1 pytanie) | ~0 (6 pytań bez LLM) | w E8 |
| GraphRAG: retrieval po zdarzeniach (`GRAPH_EVENTS=fuse`, `EVENT_TOP=10`) | mały dodatni (R@5 +0.010 dev, +0.027 test) | dodatni na dev (citation_hit +0.029, refusal_ok +0.009), ~0 na teście | +14 s/pytanie (więcej kandydatów dla cross-encodera); adnotacja zdarzeń ręczna (Claude) | w E9 |
| opis zdarzeń dla cross-encodera (`EVENT_RERANK=prefix`) | dodatni (R@5 +0.016 dev) | ujemny na dev (refusal_ok −0.017, `list_f1` −0.079) | ~0 | odrzucone |

Najwięcej dał **retrieval** (hybrid + reranking): wyższy recall utrzymuje się na zbiorze
testowym (R@5 +0.11), a błędów z braku sceny w kontekście jest tam mniej (11 → 6).
**Dokładność odpowiedzi na teście jednak nie wzrosła**: w ocenie ręcznej E1 i E5 mają po 20/40,
bo model częściej źle odczytuje sceny, które dostał, albo odmawia mimo ich obecności. Zysk
z dev w automatycznych metrykach odmów też się na teście nie potwierdził. Przy 40 pytaniach
to wynik orientacyjny.

Wersja końcowa etapu chunków to **E7** = E6 + osobne pytanie do każdej sceny (`LIST_MODE=per_scene`)
+ rozbijanie pytań dwuczęściowych (`SPLIT_QUESTIONS=llm`), gdzie E6 = E5 + liczenie scen w kodzie.
E6 rozwiązuje pytania „ile scen…” o nagłówki (0.05 w ocenie ręcznej E5), których nie naprawiał
lepszy ranking – ograniczeniem był top-k i mały model. E7 zmienia, ile model czyta naraz: przy
listach jedną scenę, przy pytaniach dwuczęściowych kontekst zebrany osobno dla każdej części.
To pierwsza zmiana generacji, której zysk potwierdził się na teście (refusal_ok 0.825 → 0.875,
`count_ok` 0.33 → 0.67) – zmiany promptu (`premise`) dawały zysk tylko na dev. Koszt: ~70 s
na pytanie listy lub dwuczęściowe. Arkusze `E6_ocena.csv`, `E6_test_ocena.csv`, `E7_ocena.csv`
i `E7_test_ocena.csv` nie są jeszcze ocenione ręcznie.

Największe otwarte problemy (ocena ręczna E5, dev): liczenie scen po treści („w ilu scenach
pojawia się…” – w teście to wszystkie pytania o liczbę), śledzenie przedmiotu (0.20) i pytania
o kilka źródeł (0.27). Fałszywa przesłanka wypada dobrze (0.80) – niskie refusal_ok (0.20) to
głównie skutek heurystyki odmów ([TODO](TODO.md)).

**GraphRAG** (etapy 1–6, zmierzone 2026-12-29/30). Scenariusz jest dodatkowo grafem: sceny,
postacie, miejsca, przedmioty, treść scen i zdarzenia z relacjami przyczynowymi (adnotacja
Claude). Do wersji z grafem weszły dwie rzeczy: listy scen z grafu (**E8**, `count_ok` na dev
0.85 → 0.95) i sceny zdarzeń jako kandydaci retrievalu (**E9**, citation_hit na dev
0.876 → 0.905; na teście R@5 0.807 → 0.834 przy odpowiedziach na poziomie E8_test). Opis
zdarzeń dla cross-encodera (`EVENT_RERANK`) poprawia ranking, ale pogarsza odpowiedzi – odrzucony.
Wniosek jak przy retrievalu: graf podaje lepsze sceny, ale ograniczeniem odpowiedzi pozostaje
model 4b. **Wersja końcowa systemu: E9** (decyzja 2026-12-30) – na dev lepsza od E7 w R@5,
refusal_ok, citation_hit, `cited_recall`, `count_ok` i `list_f1`, na teście nie gorsza poza
`cited_recall` (0.649 → 0.630) przy lepszym retrievalu i `list_f1`. Koszt: ~50 s na pytanie
zamiast ~36 s. Schemat: [schematy.md](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa),
etapy: [TODO](TODO.md#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9). Pozostałe
propozycje poprawek są już zaimplementowane jako flagi (2026-12-28). Zmierzone: osobne pytanie do
każdej sceny (G14), oba dodatnie razem (E7, G15 – wersja końcowa etapu chunków, potwierdzona na teście), rozbijanie pytań dwuczęściowych (`SPLIT_QUESTIONS=llm`, 22 pytania, dodatnie)
druga próba po odmowie (`REFUSAL_RETRY=top`, 24 pytania, efekt zerowy) i kontekst w kolejności
scen (`CONTEXT_ORDER=scene`, 20 pytań, mieszany) oraz podpowiedzi agenta (`AGENT_HINTS=on`,
G16, wynik negatywny). Opis:
[przeplyw_danych.md](przeplyw_danych.md#poprawki-zwykłej-ścieżki-generacji-context_order-refusal_retry-split_questions),
plan pomiarów: [TODO](TODO.md#propozycje-poprawek-generacji-zaimplementowane-2026-12-28-do-zmierzenia).
