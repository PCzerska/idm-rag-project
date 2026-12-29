# Złoty zbiór i wyniki ewaluacji

Opis zbioru pytań do oceny systemu RAG „Ministranci” i omówienie pomiarów. Jak uruchomić
pomiar i ocenić odpowiedzi: [ewaluacja.md](ewaluacja.md). Wszystkie pomiary obok siebie, z wkładem
każdego składnika (z nim i bez niego): [zestawienie.md](zestawienie.md). Zamknięcie etapu chunków
(E1–E7) z wnioskami: [podsumowanie_chunki.md](podsumowanie_chunki.md).

## Podsumowanie pomiarów

Pomiary referencyjne (`eval/baseline/`), 120 pytań dev (E1, E2 – sprzed podziału na dev/test,
te same 120 pytań), `E1_test` i `E5_test` – 40 pytań test. Wszystkie z generacją, top-k = 5, embeddingi
`qwen3-embedding:0.6b`. Metryki automatyczne – ocena ręczna jeszcze nie wypełniona.

| pomiar | LLM | retrieval | filtr scen | rerank | prompt | R@5 | MRR | refusal_ok | false_refusal ↓ | correct_refusal | citation_hit | list_f1 | s/pytanie |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | `4b` | vector | off | off | base | 0.575 | 0.683 | 0.817 | 0.210 | 1.00 | 0.686 | 0.499 | 11.7 |
| E2 | `9b` | vector | off | off | base | 0.575 | 0.683 | 0.800 | 0.219 | 0.93 | 0.762 | 0.389 | 50.1 |
| E1mlx | `4b-mlx` | vector | off | off | base | 0.569 | 0.683 | 0.792 | 0.238 | 1.00 | 0.676 | 0.486 | 8.4 |
| E3 | `4b-mlx` | hybrid | pin | off | base | 0.703 | 0.822 | 0.850 | 0.162 | 0.93 | 0.800 | 0.451 | 8.7 |
| E4 | `4b-mlx` | hybrid | pin | cross | base | **0.787** | **0.911** | 0.883 | 0.114 | 0.87 | 0.819 | 0.654 | 27.5 |
| **E5** | `4b-mlx` | hybrid | pin | cross | premise | **0.787** | **0.911** | **0.917** | **0.095** | **1.00** | **0.848** | **0.722** | 29.6 |
| E1_test | `4b-mlx` | vector | off | off | base | 0.694 | 0.746 | 0.825 | 0.194 | 1.00 | 0.722 | 0.316 | 9.6 |
| E5_test | `4b-mlx` | hybrid | pin | cross | premise | 0.807 | 0.882 | 0.825 | 0.194 | 1.00 | 0.778 | 0.562 | 24.3 |

Kolejne kroki i ich efekt (dev):

1. **E1 → E2** (większy model): lepsze cytowania, gorsze liczenie, 4× wolniej – błędy są
   głównie w retrievalu, więc dalej `4b`.
2. **E1mlx → E3** (hybrid BM25 + przypięcie sceny z pytania): R@5 +0.13, MRR +0.14.
3. **E3 → E4** (reranking cross-encoderem): R@5 +0.08, MRR +0.09, list_f1 +0.20; koszt ~20 s
   na pytanie (CPU).
4. **E4 → E5** (prompt `premise`): mniej fałszywych odmów, brak zmyśleń w pytaniach bez
   odpowiedzi.
5. **Wyniki negatywne** (nie weszły do konfiguracji): prompt `strict` i zasada `detail`
   (fałszywe odmowy), `partial`, query rewriting (`rewrite`, `hyde` – R@5 w dół).
6. **E5 na teście**: retrieval na poziomie dev, generacja gorsza (false_refusal 0.19) –
   omówienie w [Pomiar końcowy](#pomiar-końcowy-e5-na-zbiorze-test).

7. **E1 vs E5 na teście**: R@5 +0.11, list_f1 +0.25, ale refusal_ok i false_refusal bez
   zmian (0.825 / 0.194) – poprawa odmów z dev się nie uogólnia
   ([zestawienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).
8. **Wkład składników** (E5 bez jednego składnika, dev): reranking i hybrid ważą najwięcej,
   filtr scen po rerankingu ~0, query rewriting z rerankingiem nadal nie pomaga
   ([zestawienie](zestawienie.md)).

## Zbiór pytań

**160 pytań** o scenariusz filmu, z oczekiwaną odpowiedzią i scenami, w których ona jest:
120 `dev` (q001–q120, eksperymenty) i 40 `test` (q121–q160, tylko pomiar końcowy).

| plik | rola |
|---|---|
| `eval/pytania_ministranci.jsonl` | źródło – edytowane ręcznie |
| `eval/pytania.jsonl` | format startera (generowany przez `scripts/convert_questions.py`) |

Rekord źródłowy:

```json
{"id": "q001", "kategoria": "fakt_jedna_scena", "trudnosc": "latwe", "zbior": "dev",
 "pytanie": "Gdzie dzieje się scena 1 i czy to wnętrze, czy plener?", "typ": "fakt",
 "oczekiwane": "Sala Domu Kultury Katolickiej (widownia i scena); wnętrze (WN), dzień.",
 "zrodla": [{"dokument": "scenariusz", "scena": "1", "strona": 2,
             "fraza": "SALA DOMU KULTURY KATOLICKIEJ"}]}
```

| pole | znaczenie | w `pytania.jsonl` |
|---|---|---|
| `kategoria`, `trudnosc`, `typ` | patrz niżej | `tags = [kategoria, trudnosc, typ]` |
| `zbior` | `dev` / `test` | `split` |
| `pytanie`, `oczekiwane` | pytanie i wzorcowa odpowiedź | `question`, `answer` |
| `zrodla` | scena + strona + **fraza** z tekstu sceny | `source_ids = ["scenariusz#s1"]` |
| `elementy` | oczekiwane elementy listy (np. numery scen) | `elements` |
| – | oczekiwane liczby (typ `liczba`) | `numbers` (z `oczekiwane` albo `elementy`) |

`fraza` pozwala automatycznie sprawdzić, czy źródło nadal pasuje do indeksu po zmianie parsera
– tak wykryto scenę `117*`, wcześniej doklejaną do `117A`.

### Kategorie

| kategoria | n | id | co sprawdza | źródeł (mediana / max) |
|---|---|---|---|---|
| `fakt_jedna_scena` | 20 | q001–q020 | fakt z jednej sceny | 1 / 1 |
| `potoczne_parafrazy` | 10 | q021–q030 | to samo, ale potocznie („ile tego hajsu…”) – odporność embeddingu na styl | 1 / 3 |
| `kilka_zrodel` | 30 | q031–q050, q091–q100 | odpowiedź złożona z kilku scen | 2 / 6 |
| `ciaglosc_przedmiotu` | 20 | q051–q055, q076–q090 | gdzie pojawia się rekwizyt / wątek | 3 / 10 |
| `agregacja_liczenie` | 20 | q056–q075 | liczenie po całym scenariuszu („ile scen w sklepie?”) | 8 / 28 |
| `falszywa_przeslanka` | 5 | q116–q120 | pytanie z błędnym założeniem – oczekiwana korekta | 1 / 3 |
| `brak_w_dokumentach` | 10 | q106–q115 | pytanie o projekt, ale odpowiedzi nie ma w scenariuszu – odmowa | 0 |
| `spoza_zakresu` | 5 | q101–q105 | pytanie niezwiązane z filmem – odmowa | 0 |

Trudność: `latwe` 30, `srednie` 30, `trudne` 40, `brak` 20 (= trzy ostatnie kategorie).
Typ odpowiedzi: `fakt` 36, `wyjasnienie` 26, `liczba` 20, `lista` 18, `odmowa_*` 20.

Zbiór obejmuje 133 różne sceny (na 140 w indeksie). Wszystkie źródła wskazują scenariusz –
jedyne źródło wiedzy systemu i złotego zbioru.

### Ograniczenia wbudowane w zbiór

- **17 pytań ma więcej niż 5 oczekiwanych scen** (13 z `agregacja_liczenie`, do 28 scen).
  Przy `TOP_K=5` recall@5 nie może osiągnąć 1, a model nie widzi wszystkich scen – te pytania
  mierzą ograniczenie top-k, nie jakość embeddingu. Do nich są liczenie scen w kodzie
  ([E6](#liczenie-scen-w-kodzie-scene_countmeta)) i agent z `find_scenes`
  ([wynik](#agent-z-narzędziami-rag-eval---agent--wynik-negatywny-przy-4b)).
- **`falszywa_przeslanka` ma źródła**, więc eval traktuje je jak pytania z odpowiedzią:
  poprawna korekta („Filip nie pali, pali Kurczak”) liczy się jako odpowiedź, a odmowa jako
  `false_refusal`. Grupa trudności `brak` łączy te 5 pytań z 15 odmowami – recall dla `brak`
  dotyczy tylko fałszywych przesłanek. O poprawności decyduje ocena ręczna.
- Zmiany z 2026-12-16 (po pomiarach E1–E5): q064 liczy tylko sceny z indeksu (84 WN, 39 PL,
  5 mieszanych; wcześniej 88 WN razem z usuniętymi scenami), a q071 pyta wprost o nagłówek, bo
  scena 116 też dzieje się pod tym blokiem. Zapisane pomiary mają starą treść q071.
- `count_ok` i `list_*` to heurystyki na tekście odpowiedzi (liczby i numery scen) – wymagają
  potwierdzenia w ocenie ręcznej.

### Otwarte kwestie

**Sceny z listy rozbieżności – zostają.** 19 pytań odwołuje się do scen, których numeracja nie
zgadza się między tabelą inscenizacyjną a scenariuszem (np. `40A`, `84B`, `103A`, `117*`):
q024, q058, q061–q064, q066, q069, q070, q074, q078, q083, q086, q087, q095, q096, q098–q100.
Wszystkie są oparte wyłącznie na scenariuszu, a scenariusz jest jedynym źródłem wiedzy systemu
i złotego zbioru, więc rozbieżność z tabelą ich nie dotyczy
([decyzja 2026-11-15](notatki_dane.md#decyzja-rola-dokumentów-2026-11-15)).

Tabela wyżej opisuje zbiór `dev`. **Zbiór testowy**: 40 pytań (q121–q160), dopisany
2026-12-01 i zamrożony ([zasady](ewaluacja.md#zbiór-testowy--zasady)) – te same kategorie
w proporcjach dev: `kilka_zrodel` 10, `fakt_jedna_scena` 7, `ciaglosc_przedmiotu` 7,
`agregacja_liczenie` 7, `potoczne_parafrazy` 3, `brak_w_dokumentach` 3, `falszywa_przeslanka` 2,
`spoza_zakresu` 1; trudność: `latwe` 10, `srednie` 19, `trudne` 5, `brak` 6. Pomiar końcowy
(E5) zrobiony 2026-12-06 – [wyniki](#pomiar-końcowy-e5-na-zbiorze-test).

## Wyniki E1

Pomiar referencyjny (2026-11-15): `eval/baseline/E1.json`, `E1.md`, `E1_ocena.csv`.

| parametr | wartość |
|---|---|
| indeks | `scenariusz_sceny`, 140 chunków, `chunking=prepared` (1 scena = 1 chunk) |
| embeddingi | `qwen3-embedding:0.6b` z query instruction |
| retrieval | dense, top-k = 5, bez filtrów |
| LLM | `qwen3.5:4b`, `temperature=0`, reasoning `none` |
| structured output | `auto` → `prompt` (120 odpowiedzi) |
| odmowa | ustalana w kodzie (`generate.is_refusal`) – przeliczone `rag rescore` |
| naprawa JSON | `structured.repair_quotes` – q088 zadane ponownie po wdrożeniu |
| zbiór | 120 pytań (`dev`) |

Pole `git_commit` = `f664aec-dirty`: pomiar uruchomiono na lokalnym commicie, który potem
cofnięto (kod bez zmian), a ocenę odmów przeliczono na zapisanych odpowiedziach. q088 (pierwotnie
`gen_error`) zadano ponownie po naprawie cudzysłowów i podmieniono jego wiersz. Wcześniejsza
wersja E1 (kolekcja `docs`, inny podział na chunki) była błędna i została usunięta – nie
porównujemy się do niej.

### Wyniki ogółem

| metryka | E1 |
|---|---|
| recall@1 / @3 / @5 | 0.34 / 0.54 / 0.57 |
| MRR | 0.68 |
| ctx_chars (top-5) | 5097 |
| refusal_ok | 0.82 |
| false_refusal ↓ | 0.21 |
| correct_refusal | 1.00 (15/15) |
| citation_hit | 0.69 |
| cited_recall | 0.47 |
| inline_cited | 0.78 |
| count_ok | 0.15 |
| list_p / list_r / list_f1 | 0.68 / 0.42 / 0.50 |
| gen_error ↓ | 0 |
| latency_s | 11.7 (max 28) |

### Per kategoria

| kategoria | n | recall@5 | MRR | false_refusal ↓ | citation_hit | cited_recall | t [s] |
|---|---|---|---|---|---|---|---|
| `potoczne_parafrazy` | 10 | 0.90 | 0.90 | 0.10 | 0.80 | 0.77 | 11.0 |
| `fakt_jedna_scena` | 20 | 0.80 | 0.65 | 0.05 | 0.70 | 0.70 | 8.3 |
| `falszywa_przeslanka` | 5 | 0.70 | 0.57 | 1.00 | 0.00 | 0.00 | 12.8 |
| `kilka_zrodel` | 30 | 0.57 | 0.62 | 0.27 | 0.67 | 0.49 | 13.5 |
| `ciaglosc_przedmiotu` | 20 | 0.45 | 0.61 | 0.05 | 0.85 | 0.44 | 13.7 |
| `agregacja_liczenie` | 20 | 0.30 | 0.81 | 0.30 | 0.65 | 0.20 | 10.9 |
| `brak_w_dokumentach` | 10 | – | – | – | – | – | 11.5 |
| `spoza_zakresu` | 5 | – | – | – | – | – | 11.2 |

`correct_refusal` = 1.00 w obu kategoriach odmów. `count_ok` (agregacja) = 0.15.

### Wnioski

**1. Retrieval: problemem jest liczba scen, a nie styl pytania.**

- Pytania z 1 źródłem: recall@1 = 0.61, recall@5 = 0.85. Pytania z ≤ 5 źródłami: recall@5 = 0.64,
  z > 5 (17 pytań): **0.22**.
- Parafrazy potoczne (recall@5 = 0.90) wypadają lepiej niż pytania „książkowe”, więc embedding
  radzi sobie ze stylem pytania.
- Agregacja ma wysoki MRR (0.81 – pierwsza scena zwykle trafiona) i niski recall@5 (0.30):
  przy top-5 model nie może policzyć 8–28 scen. Tu potrzebny jest filtr po metadanych lub agent,
  a nie lepszy embedding.
- W 20 ze 105 pytań z odpowiedzią żadna oczekiwana scena nie trafiła do top-5.

**2. Model odmawia za często: 22 fałszywe odmowy (21%).** Podział według `retrieved`:

| sytuacja | liczba | pytania |
|---|---|---|
| sceny **nie było** w kontekście (retrieval) | 12 | q014, q025, q033, q034, q036, q037, q038, q052, q064, q091, q094, q116 |
| scena **była** w kontekście (model) | 10 | q041, q057, q059, q072, q073, q074, q117, q118, q119, q120 |

Do tego 11 odpowiedzi bez cytatu oczekiwanej sceny (w 3 scena była w kontekście). Odmowy na
pytania bez odpowiedzi są bezbłędne (15/15) – model jest raczej zbyt ostrożny niż skłonny do
zmyślania. Kolumna `znalezione_sceny` w arkuszu pozwala wpisać dla każdego błędu
`brak_fragmentu` albo `zla_odmowa` / `blad_ekstrakcji`.

**3. Odmowę ustala kod, a nie model.** `qwen3.5:4b` w trybie `prompt` dokleja znaczniki
`[1][2][3]` także do odmów („W podanym kontekście nie ma informacji… [1][2][3]”). Gdy odmowę
rozpoznawano po samym braku cytatów, 11 odmów liczyło się jako odpowiedzi. Teraz odmowa to
formuła odmowy w **pierwszym** zdaniu albo brak cytatów, a cytaty odmowy się nie liczą.
Zastrzeżenie dopiero w dalszym zdaniu („X [1]. Nie ma informacji o Y”) to częściowa odpowiedź.
Heurystyka sprawdzona na wszystkich 119 odpowiedziach E1 (11 zmian, wszystkie trafne); przy
nowym modelu warto przejrzeć pole `refusal_in_text`.

**4. Fałszywe przesłanki: model odmawia zamiast korygować** (5/5 to odmowy, np. „nie ma
informacji o tym, w której scenie Filip pali”). Oczekiwana jest korekta („Filip nie pali,
próbuje Kurczak”). Eval liczy to jako `false_refusal`. Czy odmowa jest tu akceptowalna,
rozstrzyga ocena ręczna.

**5. Liczenie: `count_ok` = 0.15** – wynika wprost z punktu 1 (top-5 nie obejmuje wszystkich
scen). Lepszy prompt tego nie naprawi.

**6. Stabilność.** Po naprawie cudzysłowów (`structured.repair_quotes`, patrz wnioski E2,
punkt 5) 0 `gen_error`; wcześniej 1/120 (q088). Średnio 11.7 s na pytanie, cały pomiar około
24 min.

### Do zrobienia na podstawie E1

- **Ocena ręczna** `eval/baseline/E1_ocena.csv` (`ocena_auto` dla odmów jest już zgodna
  z tekstem odpowiedzi).
- ~~E2 `qwen3.5:9b`~~ – zrobione, patrz [Wyniki E2](#wyniki-e2-qwen359b).
- Retrieval: filtr / agent dla agregacji i ciągłości (punkt 1), hybrid BM25 dla 20 pytań bez
  trafienia w top-5 – patrz [TODO](TODO.md). ~~Hybrid BM25 i filtr scen~~ – zrobione, patrz
  [Wyniki E3](#wyniki-e3-hybrid--filtr-scen-retrievalhybrid-scene_filterpin); reranking –
  [Reranking](#reranking-sam-retrieval).

## Wyniki E2: `qwen3.5:9b`

Pomiar 2026-11-15: `eval/baseline/E2.json`, `E2.md`, `E2_ocena.csv`. Jedyna zmiana względem
E1 to LLM: ten sam indeks, embeddingi, top-k i zbiór. Retrieval jest identyczny (recall i MRR
co do liczby), więc różnice dotyczą wyłącznie generacji.

| parametr | wartość |
|---|---|
| LLM | `qwen3.5:9b`, `temperature=0`, reasoning `none` |
| structured output | `auto` → `prompt` (120) – `native` niedostępny już przy 1. pytaniu, tak samo jak przy 4b, więc tryb jest ten sam co w E1 |
| naprawa JSON | q040, q074, q088 (pierwotnie `gen_error`) zadane ponownie po wdrożeniu `structured.repair_quotes` |
| commit | `f664aec-dirty` (niezacommitowane zmiany, kod jak przy przeliczeniu E1) |

### E1 vs E2

| metryka | E1 (4b) | E2 (9b) |
|---|---|---|
| false_refusal ↓ | **0.21** | 0.22 |
| correct_refusal | 1.00 | 0.93 |
| citation_hit | 0.69 | **0.76** |
| cited_recall | 0.47 | **0.51** |
| count_ok | **0.15** | 0.05 |
| list_f1 | **0.50** | 0.39 |
| gen_error ↓ | 0 | 0 |
| latency_s ↓ | **11.7** | 50.1 (47.7 bez q074*) |
| czas pomiaru | ~24 min | ~94 min |

\* q074 przy ponownym zadaniu trwało 327 s (obciążony laptop); czasy pytań zadanych ponownie
nie pochodzą z ciągłego przebiegu.

| kategoria | false_refusal E1 → E2 | citation_hit E1 → E2 | t [s] E2 |
|---|---|---|---|
| `agregacja_liczenie` | 0.30 → **0.05** | 0.65 → **0.90** | 55.8* |
| `fakt_jedna_scena` | **0.05** → 0.20 | 0.70 → **0.80** | 57.2 |
| `ciaglosc_przedmiotu` | **0.05** → 0.15 | 0.85 → 0.85 | 52.5 |
| `kilka_zrodel` | **0.27** → 0.30 | 0.67 → 0.67 | 41.6 |
| `potoczne_parafrazy` | 0.10 → 0.10 | 0.80 → **0.90** | 51.0 |
| `falszywa_przeslanka` | 1.00 → 1.00 | 0.00 → 0.00 | 41.4 |
| `brak_w_dokumentach` | correct_refusal **1.00** → 0.90 | – | 51.4 |
| `spoza_zakresu` | correct_refusal 1.00 → 1.00 | – | 43.5 |

### Wnioski

**1. Większy model nie usuwa głównego problemu, bo leży on w retrievalu.** Z 23 fałszywych
odmów E2 aż 18 dotyczy pytań, w których oczekiwanej sceny nie było w kontekście (E1: 12 z 22).
9b częściej uczciwie odmawia, gdy kontekst nie zawiera odpowiedzi – np. q001 i q016, gdzie
retrieval nie znalazł sceny. Odpowiedzi bez cytatu oczekiwanej sceny: 2 (E1: 11).

**2. 9b częściej odpowiada na agregację, ale liczy gorzej.** Fałszywe odmowy w agregacji
spadły z 0.30 do 0.05, a `count_ok` z 0.15 do 0.05: model liczy sceny, które widzi w top-5,
i podaje za małą liczbę zamiast odmówić. Bez zmian w retrievalu (filtr/agent) żaden model
tego nie rozwiąże. `list_f1` spadło z tego samego powodu w ciągłości i kilku źródłach.

**3. Cytowania są lepsze, liczby gorsze.** `citation_hit` 0.76 i `cited_recall` 0.51 to
najlepsze wyniki (E1: 0.69 / 0.47), ale różnice (4–7 pp na ~100 pytaniach) to kilka pytań.

**4. 4× wolniej.** Średnio około 48 s na pytanie (w ciągłym przebiegu maksymalnie 242 s); pełny pomiar trwa około
półtorej godziny. Przy obecnym retrievalu zysk nie uzasadnia kosztu – **eksperymenty
z retrievalem robimy na 4b** (E1 jako odniesienie), a 9b sprawdzamy na końcu.

**5. Zepsuty JSON przy cudzysłowach – naprawione.** Pierwotnie 3 `gen_error` w E2 (q040, q074,
q088) i 1 w E1 (q088). Odtworzenie z zapisem surowej odpowiedzi potwierdziło przyczynę: model
otwiera cytat polskim `„`, a zamyka zwykłym `"` (`"answer": "Zdanie „to nie jest nasza sprawa"
mówi…"`), co kończy string JSON. Ponowienie nie pomagało – przy `temperature=0` model zwracał
identyczny JSON. Naprawa: `structured.repair_quotes` zamienia `„tekst"` na `„tekst”`, tylko gdy
zwykłe parsowanie się nie uda (poprawny JSON, także z `\"`, zostaje nietknięty); ponowienie
dostaje konkretną wskazówkę, a błąd zapisuje początek surowej odpowiedzi. Te 4 pytania zadano
ponownie: wszystkie dały poprawne odpowiedzi, retrieval bez zmian.

**6. Heurystyka odmowy na stylu 9b.** Pierwsza wersja reguły pomyliła się raz: q080
(„suma pieniędzy *nie jest określona* liczbowo…” w pierwszym zdaniu merytorycznej odpowiedzi).
Regułę zawężono: formy „nie jest podany / określony…”, „nie znajduje się”, „nie wspomina”,
„nie podaje” liczą się jako odmowa tylko obok słowa o źródle („w kontekście”, „w dokumentach”,
„w tekście”…). E1 i E2 przeliczono `rag rescore`; zmieniło się wyłącznie q080 w E2 (pozostałe
decyzje w obu pomiarach bez zmian). Uwaga: q119 (fałszywa przesłanka) to odmowa **z korektą**
(„nie ma informacji, że płaci… W scenie 75A Filip grozi…”), czyli zachowanie oczekiwane, a eval
liczy je jako `false_refusal` – rozstrzyga ocena ręczna.

## Wyniki E3: hybrid + filtr scen (`RETRIEVAL=hybrid`, `SCENE_FILTER=pin`)

Pomiar 2026-12-05 na commicie `c1ce87d` (czysty), dev, 120 pytań, `structured_output=prompt`
(120/120), 0 `gen_error`. Dwa przebiegi:

- `eval/baseline/E1mlx.*` – **E1 odtworzony na `qwen3.5:4b-mlx`** (`vector` / `off`). Modele
  bez tagu `-mlx`, na których powstały E1 i E2, nie są już pobrane, a `-mlx` to inna kwantyzacja
  (nvfp4, runner MLX), więc generację porównujemy z tym przebiegiem, nie z E1.
- `eval/baseline/E3.*` – jedyna zmiana względem E1mlx: retrieval `hybrid` (dense + BM25, RRF)
  i filtr scen `pin` (opis: [przeplyw_danych.md](przeplyw_danych.md)).

Wybór wariantu: pomiar samego retrievalu wszystkich kombinacji (dev, R@5 / MRR):
`vector/off` 0.569 / 0.683, `vector/pin` = `vector/only` 0.607 / 0.726, `hybrid/off`
0.675 / 0.789, `hybrid/pin` = `hybrid/only` 0.703 / 0.828. `pin` i `only` dają ten sam ranking
złotych scen, ale `only` zostawia w kontekście tylko wymienione sceny (mniej kontekstu), więc
do generacji wybrano `pin`.

### E1 vs E1mlx vs E3

| metryka | E1 (`4b`) | E1mlx (`4b-mlx`) | E3 (`4b-mlx`, hybrid/pin) |
|---|---|---|---|
| recall@5 | 0.575 | 0.569 | **0.703** |
| MRR | 0.683 | 0.683 | **0.822** |
| refusal_ok | 0.82 | 0.79 | **0.85** |
| false_refusal ↓ | 0.21 | 0.24 | **0.16** |
| correct_refusal | **1.00** | **1.00** | 0.93 |
| citation_hit | 0.69 | 0.68 | **0.80** |
| cited_recall | 0.47 | 0.46 | **0.53** |
| inline_cited | 0.78 | 0.81 | **0.89** |
| count_ok | **0.15** | 0.10 | **0.15** |
| list_f1 | **0.50** | 0.49 | 0.45 |
| latency_s ↓ | 11.7 | **8.4** | 8.7 |

Różnica E1 → E1mlx w recall to q083 (pytanie poprawione po E1), nie zmiana retrievalu.

| kategoria | false_refusal E1mlx → E3 | citation_hit E1mlx → E3 | recall@5 E1mlx → E3 |
|---|---|---|---|
| `agregacja_liczenie` | 0.35 → **0.15** | 0.65 → **0.85** | 0.30 → 0.46 |
| `fakt_jedna_scena` | 0.10 → **0.05** | 0.70 → **0.85** | 0.80 → 0.95 |
| `ciaglosc_przedmiotu` | **0.05** → 0.10 | 0.85 → 0.85 | 0.41 → 0.57 |
| `kilka_zrodel` | 0.30 → **0.23** | 0.63 → **0.73** | 0.57 → 0.68 |
| `potoczne_parafrazy` | 0.10 → **0.00** | 0.80 → **1.00** | 0.90 → 0.95 |
| `falszywa_przeslanka` | 1.00 → **0.80** | 0.00 → **0.20** | 0.70 → 0.87 |
| `brak_w_dokumentach` | correct_refusal **1.00** → 0.90 | – | – |
| `spoza_zakresu` | correct_refusal 1.00 → 1.00 | – | – |

### Wnioski

**1. Zmiana modelu na `-mlx` jest niewielka.** Retrieval identyczny; generacja nieco częściej
odmawia (false_refusal 0.21 → 0.24) i gorzej liczy (count_ok 0.15 → 0.10), za to jest
~30% szybsza. Dalsze eksperymenty odnosimy do E1mlx.

**2. Lepszy retrieval przekłada się na odpowiedzi.** Fałszywe odmowy: 10 pytań naprawionych
(q001, q025, q041, q052, q057, q059, q072, q074, q091, q116), 2 nowe (q053, q080) – w obu recall
się nie zmienił (0 i 0.33), więc to zmienność modelu przy innym kontekście, nie retrieval.
Największy zysk w agregacji i parafrazach; na 12 pytaniach z numerem sceny `pin` daje
recall@5 = MRR = 1.0.

**3. Ryzyko `pin`: zmyślanie przy pytaniu o nieistniejący szczegół.** q109 („Jakiego koloru
ornat wybiera Gucci w scenie 1?”, `brak_w_dokumentach`): przypięta scena 1 jest tematycznie
trafna, ale nie podaje koloru, a model odpowiedział „ornat w odpowiednim kolorze dla daty
27 listopada [1]” zamiast odmówić. Jedna odpowiedź na 10 pytań tej kategorii, ale to typowy
skutek przypinania: kontekst „pasuje” do pytania, choć nie zawiera odpowiedzi.

**4. Listy: precyzja niższa przy tym samym recall.** `list_p` spadło w q031 (1.0 → 0.5), q085
(1.0 → 0.33), q089 (1.0 → 0.5) – recall@5 bez zmian, model wymienia dodatkowe sceny z szerszego
kontekstu. `list_*` to heurystyka, potwierdzić oceną ręczną.

**5. Fałszywe przesłanki nadal najsłabsze** (refusal_ok 0.0 → 0.2): model rzadko prostuje
błędne założenie pytania – to problem promptu, nie retrievalu.

### Do zrobienia na podstawie E3

- Ocena ręczna `eval/baseline/E3_ocena.csv`, w pierwszej kolejności q109, q053, q080, q031,
  q085, q089.
- ~~Obrona przed zmyślaniem przy `pin` (q109)~~ – zrobione w E5 (`PROMPT=premise`), patrz
  [Wyniki E5](#wyniki-e5-hybrid--pin--reranking--promptpremise-z-generacją).
- E3 jako nowy punkt odniesienia dla kolejnych eksperymentów z retrievalem.

## Reranking (sam retrieval)

Pomiar 2026-12-06, dev, bez generacji: hybrid/pin (jak E3) + `RERANK=cross`,
`RERANK_CANDIDATES=20`, para pytanie + scena obcięta do 512 tokenów. Pliki w `eval/results/`
(`…_hybrid_scen-pin_rerank-cross.json`); opis mechanizmu:
[przeplyw_danych.md](przeplyw_danych.md#reranking-rerank).

| metryka | hybrid/pin (E3) | + `bge-reranker-v2-m3-int8` | + `jina-reranker-v2-base-multilingual` |
|---|---|---|---|
| recall@1 | 0.471 | **0.513** | 0.464 |
| recall@3 | 0.625 | **0.715** | 0.673 |
| recall@5 | 0.703 | **0.787** | 0.772 |
| MRR | 0.828 | **0.911** | 0.862 |
| czas pomiaru | ~1 min | 22 min | 13 min |

| kategoria (R@5) | E3 | + bge | + jina |
|---|---|---|---|
| `agregacja_liczenie` | 0.47 | 0.61 | **0.62** |
| `ciaglosc_przedmiotu` | 0.57 | **0.72** | 0.69 |
| `kilka_zrodel` | 0.68 | **0.74** | 0.72 |
| `fakt_jedna_scena` | 0.95 | **1.00** | 0.95 |
| `potoczne_parafrazy` | 0.95 | **1.00** | **1.00** |
| `falszywa_przeslanka` | 0.87 | 0.80 | **0.90** |

**Wnioski.** `bge-reranker-v2-m3-int8` (domyślny `RERANK_MODEL`) poprawia recall@5 w 30
pytaniach, pogarsza w 6 (q040, q070, q084, q086, q093, q117). Zysk jest największy tam, gdzie
złotych scen jest kilka (ciągłość, agregacja): z 20 kandydatów cross-encoder wybiera trafniejsze
5 niż fuzja RRF. Jina jest prawie 2× szybsza, ale wyraźnie słabsza na MRR. Koszt: ~11 s na
pytanie na CPU, więc `RERANK` zostaje domyślnie `off` – do pomiarów końcowych i porównań,
nie do szybkich eksperymentów. Następny krok: pomiar z generacją (E4) i porównanie z E3.

## Wyniki E4: hybrid + `pin` + reranking, z generacją

Pomiar 2026-12-06 na commicie `5a5cfa3` (czysty): `eval/baseline/E4.json`, `E4.md`,
`E4_ocena.csv`. Jedyna zmiana względem E3: `RERANK=cross` (`bge-reranker-v2-m3-int8`,
20 kandydatów). Dev, 120 pytań, `qwen3.5:4b-mlx`, `structured_output=prompt` (120/120),
0 `gen_error`.

| metryka | E3 | E4 (+ rerank) |
|---|---|---|
| recall@5 | 0.703 | **0.787** |
| MRR | 0.822 | **0.911** |
| refusal_ok | 0.85 | **0.88** |
| false_refusal ↓ | 0.16 | **0.11** |
| correct_refusal | **0.93** | 0.87 |
| citation_hit | 0.80 | **0.82** |
| cited_recall | 0.53 | **0.59** |
| inline_cited | 0.89 | **0.91** |
| count_ok | **0.15** | 0.10 |
| list_p / list_r | 0.60 / 0.40 | **0.76 / 0.61** |
| list_f1 | 0.45 | **0.65** |
| latency_s ↓ | **8.7** | 27.5* |

\* Reranking na CPU (~11 s na pytanie bez obciążenia) plus obciążony laptop: w trakcie pomiaru
działał obcy proces zajmujący ~1 rdzeń. Czas nie wpływa na pozostałe metryki.

| kategoria | false_refusal E3 → E4 | citation_hit E3 → E4 | list_f1 E3 → E4 | recall@5 E3 → E4 |
|---|---|---|---|---|
| `kilka_zrodel` | 0.23 → **0.13** | 0.73 → **0.80** | 0.46 → **0.67** | 0.68 → 0.74 |
| `ciaglosc_przedmiotu` | 0.10 → **0.00** | 0.85 → **0.90** | 0.44 → **0.65** | 0.57 → 0.72 |
| `fakt_jedna_scena` | 0.05 → **0.00** | 0.85 → **0.90** | – | 0.95 → 1.00 |
| `agregacja_liczenie` | 0.15 → 0.15 | 0.85 → 0.85 | – | 0.47 → 0.61 |
| `potoczne_parafrazy` | **0.00** → 0.10 | **1.00** → 0.80 | – | 0.95 → 1.00 |
| `falszywa_przeslanka` | 0.80 → 0.80 | 0.20 → 0.20 | – | 0.87 → 0.80 |
| `brak_w_dokumentach` | correct_refusal **0.90** → 0.80 | – | – | – |
| `spoza_zakresu` | correct_refusal 1.00 → 1.00 | – | – | – |

### Wnioski

**1. Reranking najbardziej pomaga listom.** `list_f1` 0.45 → 0.65, `list_r` 0.40 → 0.61:
w pytaniach o kilka scen (ciągłość, kilka źródeł) do top-5 trafia więcej złotych scen i model
je wymienia. Spadek `list_p` z E3 (q031, q085, q089) wrócił do 1.0.

**2. Mniej fałszywych odmów, ale nie wszystkie zmiany to zasługa retrievalu.** Naprawione:
q014, q034, q037, q053, q060, q073, q080, q094, q096; nowe: q025, q039, q056, q075. W trzech
nowych (q025, q056, q075) recall się poprawił lub był pełny – model odmawia mimo trafnego
kontekstu (q056, q075: „kontekst zawiera tylko fragmenty, nie wszystkie sceny” – liczenie
po całym scenariuszu nadal przekracza top-5). q053 przestało być odmową, ale recall@5 = 0:
odpowiedź o stule w scenie 13A jest najpewniej zmyślona – do oceny ręcznej.

**3. Więcej zmyślania w pytaniach bez odpowiedzi.** `correct_refusal` 0.93 → 0.87: oprócz
q109 (ornat, jak w E3) doszło q111 („Ilu statystów ma być w procesji w scenie 117?”) – model
opisuje procesję zamiast powiedzieć, że liczby nie ma. Lepszy kontekst jest bardziej „pasujący”
do pytania, więc mały model chętniej odpowiada. Oba pytania wymieniają numer sceny (`pin`).

**4. Liczenie się nie poprawia** (`count_ok` 0.15 → 0.10): agregacja ma recall@5 0.61, ale
odpowiedź wymaga wszystkich scen (mediana 8), a top-5 ich nie pomieści.

**5. Koszt.** Reranking dodaje ~11 s na pytanie na CPU. E4 to najlepsza konfiguracja jakościowo,
ale do szybkich eksperymentów zostaje E3 (`RERANK=off`).

### Do zrobienia na podstawie E4

- Ocena ręczna `eval/baseline/E4_ocena.csv`: q053 (możliwe zmyślenie przy recall 0), q109, q111,
  nowe odmowy q025, q039, q056, q075.
- ~~Prompt: przy pytaniu o szczegół (kolor, liczba) odmawiać, gdy kontekst go nie podaje – q109,
  q111~~ – zasada `detail` dała fałszywe odmowy; q109 i q111 naprawił `premise` (E5).
- Agregacja wymaga innego podejścia niż top-k: filtr metadanych i parametr `postac` agenta są
  zrobione ([przeplyw_danych.md](przeplyw_danych.md#filtr-metadanych---filter)); pomiar agenta –
  [wynik negatywny przy 4b](#agent-z-narzędziami-rag-eval---agent--wynik-negatywny-przy-4b).

## Prompt `strict` (`PROMPT=strict`) – wynik negatywny

Pomiar 2026-12-06 (commit `31e01c6` + niezacommitowany wariant promptu), konfiguracja E3
(hybrid / `pin`, bez rerankingu, `4b-mlx`), dev. Jedyna zmiana: `PROMPT=strict` – trzy zasady
dopisane do promptu startera (`generate.STRICT_RULES`): odmowa, gdy kontekst nie podaje pytanego
szczegółu; sprostowanie błędnej przesłanki zamiast odmowy; częściowa odpowiedź zamiast odmowy.
Wynik tylko w `eval/results/` (nie jest punktem odniesienia).

| metryka | E3 (`base`) | `strict` |
|---|---|---|
| refusal_ok | **0.85** | 0.78 |
| false_refusal ↓ | **0.16** | 0.25 |
| correct_refusal | 0.93 | **1.00** |
| citation_hit | **0.80** | 0.75 |
| inline_cited | **0.89** | 0.78 |
| count_ok | **0.15** | 0.05 |
| list_f1 | 0.45 | **0.52** |

**Wnioski.**

1. **Zasada o szczegółach działa, ale za mocno.** q109 (kolor ornatu) – teraz poprawna odmowa,
   q111 – odmowa jak w E3; `correct_refusal` = 1.0. Kosztem 11 nowych fałszywych odmów (naprawione
   2: q034, q080), w tym przy pełnym recall: q013 („Jakim samochodem jeździ ojciec Gucciego?”),
   q045 (oferty pracy). Mały model nie odróżnia „szczegół jest w kontekście, ale opisany innymi
   słowami” od „szczegółu nie ma” i przy słowie „jaki / ile” odmawia.
2. **Sprostowanie przesłanki nie zadziałało** – `falszywa_przeslanka` bez zmian (q117–q120 nadal
   „W dokumentach nie ma tej informacji.”). Zasada o szczegółach wręcz podsuwa gotową formułę
   odmowy.
3. **Częściowa odpowiedź działa w formie** (q056, q075: „W kontekście są dwie sceny… brakuje
   informacji o innych”), stąd wyższe `list_f1`, ale liczba nadal jest zła (`count_ok` 0.05) –
   problemem jest top-k, nie prompt.

**Decyzja:** domyślnie zostaje `PROMPT=base`; `strict` zostaje w kodzie jako opcja do porównań.
Bilans to −7 pp `refusal_ok` za +1 poprawną odmowę. Dalsze próby: osobno każda zasada (jedna
zmiana na eksperyment), łagodniejsze sformułowanie zasady o szczegółach (np. tylko liczby
i kolory, bez „nazwa, imię”), sprostowanie przesłanki z przykładem w prompcie (few-shot).

### Każda zasada `strict` osobno

Pomiar 2026-12-06, ta sama konfiguracja (E3: hybrid / `pin`, bez rerankingu, `4b-mlx`, dev),
`PROMPT=detail|premise|partial` – prompt startera + jedna zasada, tekst identyczny jak w `strict`.
Retrieval we wszystkich identyczny (recall@5 0.703), 0 `gen_error`. Wyniki w `eval/results/`
(`…_prompt-<wariant>.json`).

| metryka | `base` (E3) | `detail` | `premise` | `partial` | `strict` |
|---|---|---|---|---|---|
| refusal_ok | 0.85 | 0.75 | **0.86** | 0.82 | 0.78 |
| false_refusal ↓ | **0.16** | 0.29 | **0.16** | 0.20 | 0.25 |
| correct_refusal | 0.93 | **1.00** | **1.00** | 0.93 | **1.00** |
| citation_hit | **0.80** | 0.70 | **0.80** | 0.77 | 0.75 |
| inline_cited | 0.89 | 0.68 | **0.93** | 0.91 | 0.78 |
| list_f1 | 0.45 | 0.42 | **0.53** | 0.40 | 0.52 |
| count_ok | **0.15** | 0.10 | 0.10 | 0.05 | 0.05 |

Zmiany `refusal_ok` względem `base` (pytania):

| wariant | lepiej | gorzej |
|---|---|---|
| `detail` | q080, q109 | q013, q016, q039, q041, q045, q055, q056, q057, q061, q070, q072, q074, q087, q091 |
| `premise` | q060, q080, q096, q109 | q026, q039, q041 |
| `partial` | q080 | q039, q041, q070, q072, q095 |

**Wnioski.**

1. **Za fałszywe odmowy w `strict` odpowiada zasada `detail`** (14 pogorszeń, false_refusal
   0.16 → 0.29, najmocniej agregacja 0.85 → 0.55). Jedyny zysk – q109 – daje też `premise`.
   Zasadę w tej formie odrzucamy.
2. **`premise` to jedyny wariant bez straty**: `refusal_ok` 0.86 (+1 pytanie netto), q109
   poprawnie odmówione, wyższe `inline_cited` i `list_f1`. Różnica mieści się jednak w szumie –
   przy `temperature=0` każda zmiana promptu przestawia kilka odpowiedzi w obie strony
   (q039 i q041 pogarszają się we wszystkich trzech wariantach).
3. **Kategoria `falszywa_przeslanka` bez zmian (0.2) w każdym wariancie**, ale z innego powodu
   niż w `base`: przy `premise` model często prostuje przesłankę w tym samym zdaniu, które
   zaczyna od formuły odmowy (q120: „W kontekście nie ma informacji o zawieszeniu Gucciego…;
   jest tylko informacja o zawieszeniu Filipa [5]”, podobnie q118). `is_refusal` liczy to jako
   odmowę – rozstrzyga ocena ręczna (jak q119 w E1).
4. **`partial` nie pomaga**: forma odpowiedzi w agregacji się zmienia, ale liczby nadal złe,
   a `list_p` spada (model dopisuje sceny spoza złotego zbioru).

**Decyzja:** domyślnie nadal `base`. Kandydat do dalszych pomiarów: `premise` (np. z rerankingiem
jako E5 i na teście na końcu); `detail` i `partial` zostają w kodzie tylko do porównań.

## Wyniki E5: hybrid + `pin` + reranking + `PROMPT=premise`, z generacją

Pomiar 2026-12-06, konfiguracja E4 (hybrid, `SCENE_FILTER=pin`, `RERANK=cross`
z `bge-reranker-v2-m3-int8`, generacja na `qwen3.5:4b-mlx`) + `PROMPT=premise`, dev (120 pytań).
Plik: `eval/baseline/E5.json` (przeliczony `rag rescore` po rozszerzeniu `is_refusal` – patrz
niżej). Retrieval identyczny jak w E4 (recall@5 0.787, MRR 0.911),
więc różnica E4 → E5 to sam prompt. 0 `gen_error`.

| metryka | E3 | `premise` (E3) | E4 | **E5** |
|---|---|---|---|---|
| refusal_ok | 0.85 | 0.858 | 0.883 | **0.917** |
| false_refusal ↓ | 0.162 | 0.162 | 0.114 | **0.095** |
| correct_refusal | 0.933 | **1.00** | 0.867 | **1.00** |
| citation_hit | 0.80 | 0.80 | 0.819 | **0.848** |
| cited_recall | 0.53 | 0.545 | 0.59 | **0.618** |
| inline_cited | 0.886 | 0.933 | 0.914 | **0.971** |
| list_f1 | 0.451 | 0.525 | 0.654 | **0.722** |
| count_ok | **0.15** | 0.10 | 0.10 | 0.10 |
| latency_s | 8.7 | 10.2 | 27.5 | 29.6 |

Zmiany `refusal_ok` względem E4: lepiej q025, q056, q075 (agregacja 0.85 → 0.95, parafrazy
0.9 → 1.0), q109 i q111 (poprawne odmowy zamiast zmyślonych szczegółów), gorzej q094 (odmowa przy pytaniu o kilka scen na dachu).

**Wnioski.**

1. **Zysk `premise` utrzymuje się z rerankingiem i się sumuje**: E5 jest najlepsze we wszystkich
   metrykach odpowiedzi poza `count_ok`. Bilans względem E4 to +4 pytania netto (3 z nich
   w odmowach) – kierunek zgodny z pomiarem bez rerankingu.
2. **`is_refusal` rozszerzone po tym pomiarze.** Z promptem `premise` model odmawia bez słowa
   „informacja”: q109 „…ale tekst nie precyzuje konkretnego koloru [2]”, q111 „W scenie 117 nie
   ma podanej liczby statystów [1]”. Pierwotnie liczone jako odpowiedzi (`correct_refusal` 0.867,
   `refusal_ok` 0.90). Dodano „nie ma podan…” (formuła jednoznaczna) i „nie precyzuje / określa /
   wymienia / mówi” (tylko obok słowa o źródle, „scena” nim nie jest) – opis w
   [ewaluacja.md](ewaluacja.md#odmowa). `rag rescore` E1–E5: zmieniły się wyłącznie q109 i q111
   w E5 (w E1–E4 te formy nie występują w pierwszym zdaniu). q109 to przypadek graniczny –
   część odpowiedzi i odmowa szczegółu w jednym zdaniu; przy pytaniu o kolor ocena „odmowa” jest
   poprawna.
3. **`falszywa_przeslanka` nadal 0.2**: q118 i q120 prostują przesłankę w zdaniu zaczętym od
   formuły odmowy, q117 i q119 to czyste odmowy. Rozstrzyga ocena ręczna.
4. **Koszt**: ~30 s na pytanie (reranking na CPU), jak E4.

**Decyzja:** E5 to najlepsza dotąd konfiguracja (kandydat do pomiaru końcowego na `test`).
Domyślne wartości w `.env.example` zostają bez zmian (`RERANK=off`, `PROMPT=base`) ze względu
na koszt rerankingu.

## Pomiar końcowy: E5 na zbiorze `test`

Pomiar 2026-12-06 na commicie `f793659` (czysty), konfiguracja E5 bez zmian (hybrid, `pin`,
`RERANK=cross`, `PROMPT=premise`, `qwen3.5:4b-mlx`), `--split test` (40 pytań, q121–q160,
pierwsze i jedyne użycie zbioru testowego). Pliki: `eval/baseline/E5_test.json`, `E5_test.md`,
`E5_test_ocena.csv`. 0 `gen_error`.

| metryka | E5 dev (120) | **E5 test (40)** |
|---|---|---|
| recall@5 | 0.787 | 0.807 |
| MRR | 0.911 | 0.882 |
| refusal_ok | 0.917 | 0.825 |
| false_refusal ↓ | 0.095 | 0.194 |
| correct_refusal | 1.00 | 1.00 |
| citation_hit | 0.848 | 0.778 |
| inline_cited | 0.971 | 0.944 |
| count_ok | 0.10 | 0.33 |
| list_f1 | 0.722 | 0.562 |
| latency_s | 29.6 | 24.3 |

Nieudane pytania (7 z 40):

| pytanie | kategoria | przyczyna |
|---|---|---|
| q125, q128, q136, q156 | fakt / parafraza / kilka źródeł / fałszywa przesłanka | oczekiwana scena w top-5, model odmówił |
| q139 | kilka_zrodel | 2 z 3 scen w top-5, model odmówił („jedynie opisuje się, że tak czynią”) |
| q134 | kilka_zrodel | retrieval: żadna z 4 scen (s43–s46) w top-5 |
| q150 | agregacja_liczenie | retrieval: żadna scena z radiowozem w top-5 |

**Wnioski.**

1. **Retrieval się uogólnia** – recall@5 i MRR na teście w granicach różnic dev (±0.03).
2. **Generacja wypada gorzej niż na dev**: `false_refusal` 0.095 → 0.194, czyli 5 z 7 błędów to
   odmowy mimo trafnego kontekstu. Część różnicy to optymizm dev (prompt `premise` i reguła
   `is_refusal` dobierane na pytaniach dev), część – mała próba (40 pytań: 1 pytanie = 2,5 p.p.,
   w kategoriach 1–10 pytań). Odmowy przy `premise` często mają formę „nie ma informacji
   o tym, dlaczego…; opisuje się jedynie, że…” – model ma fakty, ale nie widzi wprost
   wyjaśnienia.
3. **Bez halucynacji w odmowach**: `correct_refusal` 1.0 (4 pytania bez odpowiedzi).
4. `count_ok` i `list_f1` na teście opierają się na kilku pytaniach – nie porównujemy ich z dev.

Zbioru `test` nie używamy do dalszych zmian (tylko raportowanie). Do potwierdzenia ocena ręczna
`E5_test_ocena.csv`.

## Prompt `notes` (`PROMPT=notes`) – wynik negatywny

Pomiar 2026-12-16, konfiguracja E5, dev (120 pytań). Cel: model ma nie pomijać scen, które są już
w kontekście (wg przeglądu ocen E5 – 16 z 35 błędów generacji). Przed odpowiedzią wypełnia pole
`notes`: po jednej notatce do każdego z 5 fragmentów (`generate.NotedAnswer`), zasada `premise`
zostaje. Punkt odniesienia to powtórka E5 na tym samym kodzie (po przejściu na LangChain).

| metryka | E5 (2026-12-06, przeliczone) | powtórka E5 | `notes` |
|---|---|---|---|
| refusal_ok | 0.917 | 0.917 | **0.783** |
| false_refusal | 0.095 | 0.095 | **0.229** |
| correct_refusal | 1.0 | 1.0 | 0.867 |
| citation_hit | 0.848 | 0.838 | 0.752 |
| count_ok | 0.05 | 0.10 | 0.05 |
| list_f1 | 0.722 | 0.722 | **0.497** |
| czas [s/pytanie] | 29.6 | 27.4 | 33.5 |

E5 przeliczone na obecnym złotym zbiorze. Powtórka daje prawie te same metryki, choć tekst odpowiedzi
jest identyczny tylko w 75 ze 120 pytań – różnice `notes` nie są więc szumem. `count_ok` powtórki
rośnie przez q071, którego treść zmieniła się po pomiarze E5.

1. **Fałszywe odmowy: 10 → 24 ze 105 pytań.** Błąd przenosi się do notatek: w q034 model uznał
   wszystkie sceny za „nie dotyczy pytania”, choć cztery zawierały odpowiedź.
2. **Dobre notatki nie wystarczają**: w q072 model zanotował wszystkie 5 scen z bazą, a potem
   odmówił podania ich liczby.
3. **Nie zawsze powstaje komplet notatek**: w 33 ze 120 pytań było ich mniej niż 5.
4. `list_f1` jest trochę zaniżone: model czasem podaje numer fragmentu zamiast numeru sceny (q082).
5. Wstępny przegląd odpowiedzi (bez oceny ręcznej): poprawione względem powtórki E5 q027, q029,
   q055; zepsute q013, q037, q052, q060, q108, q109.

**Decyzja:** zostaje `premise`; `notes` jest w kodzie tylko do porównań.

## Liczenie scen w kodzie (`SCENE_COUNT=meta`)

Pomiar 2026-12-16, konfiguracja E5 + `SCENE_COUNT=meta`, dev (120 pytań), względem powtórki E5 na
tym samym modelu. Na pytania „ile scen…” o nagłówki odpowiada kod, nie model
([opis działania](przeplyw_danych.md#liczenie-scen-w-kodzie-scene_count)).

| metryka | powtórka E5 | `SCENE_COUNT=meta` |
|---|---|---|
| count_ok (20 pytań) | 0.10 | **0.80** |
| refusal_ok | 0.917 | 0.925 |
| false_refusal | 0.095 | 0.086 |
| correct_refusal | 1.0 | 1.0 |
| citation_hit | 0.838 | 0.857 |
| cited_recall | 0.604 | 0.694 |
| list_f1 | 0.722 | 0.709 |
| czas [s/pytanie] | 27.4 | 21.9 |

1. **Kod policzył 16 pytań, wszystkie dobrze**: poprawna liczba i komplet oczekiwanych scen.
2. **4 pytania o liczbę zostały dla modelu i nadal są błędne**: q067–q069 (kominiarka, koperta,
   kamerka) pytają o treść scen, a q057 („na dachu bloku”) łączy słowa, których razem nie ma
   w żadnym nagłówku.
3. Pozostałe 104 odpowiedzi daje ta sama ścieżka co w E5. Różnice między przebiegami (q076: list_f1
   0.60 → 0.46, q100: citation_hit na plus) to zmienność modelu, nie skutek zmiany. Część różnicy
   czasu też może wynikać z obciążenia laptopa.
4. **Wynik jest optymistyczny**: reguły powstały ze znajomością pytań dev, a wiele z nich podaje
   wprost słowo z nagłówka. Na zbiorze test nie mierzone.

**Decyzja:** domyślnie `off`, jak pozostałe ustawienia; zalecane razem z konfiguracją E5.

**Zbiór test (pomiar jednorazowy, 2026-12-20):** kod nie policzył żadnego z 40 pytań. Wszystkie
6 pytań o liczbę w teście (q148–q152, q154) dotyczy treści scen („w ilu scenach pojawia się
radiowóz”), nie nagłówków, więc poprawnie trafiły do modelu. Metryki są takie same jak w E5_test
(refusal_ok 0.825, count_ok 0.333, list_f1 0.562, ranking identyczny); wyższy czas (35.3 s wobec
24.3 s) to praca laptopa na baterii. Test nie potwierdza więc ani nie obala zysku z dev: zmiana
pomaga tylko pytaniom o nagłówki, a w teście takich nie ma. Ponownie nie mierzymy (test zużyty).

## Agent z narzędziami (`rag eval --agent`) – wynik negatywny przy 4b

Pomiar 2026-12-28 na dev (120 pytań), `eval/baseline/agent.*`: zamiast potoku E6 odpowiada agent
z narzędziami `search_docs` (retrieval jak w E6: hybrid + `pin` + reranking), `get_scene`
i `find_scenes` ([opis](przeplyw_danych.md#agent-z-narzędziami-rag-agent-rag-eval---agent)),
`qwen3.5:4b-mlx`. Etap E3 kursu – nie mylić z wersją E3 projektu. Porównanie:
`scripts/porownaj.py`, przyczyny błędów: `scripts/bledy_agenta.py`.

| metryka | E6 | agent |
|---|---|---|
| refusal_ok | **0.925** | 0.742 |
| false_refusal ↓ | **0.086** | 0.276 |
| correct_refusal | **1.000** | 0.867 |
| citation_hit | **0.857** | 0.705 |
| cited_recall | **0.694** | 0.591 |
| count_ok | **0.800** | 0.400 |
| list_f1 | **0.709** | 0.309 |
| czas na pytanie | **21.9 s** | 26.4 s |

R@5 i MRR są takie same jak w E6 (0.787 / 0.916) – to ranking samego retrievalu, a nie kontekst
agenta. Część oczekiwanych scen zwróconych agentowi przez narzędzia (`agent_recall`): 0.76;
średnio 1.24 wywołania narzędzi na pytanie.

| kategoria (pytań) | refusal_ok E6 / agent | citation_hit E6 / agent | list_f1 / count_ok E6 / agent |
|---|---|---|---|
| agregacja_liczenie (20) | 1.00 / 0.45 | 1.00 / 0.45 | count_ok 0.80 / 0.40 |
| brak_w_dokumentach (10) | 1.00 / 0.80 | – | – |
| ciaglosc_przedmiotu (20) | 1.00 / 0.75 | 0.90 / 0.65 | list_f1 0.71 / 0.39 |
| fakt_jedna_scena (20) | 1.00 / 0.95 | 0.90 / **0.95** | – |
| falszywa_przeslanka (5) | 0.20 / **0.60** | 0.20 / **0.60** | – |
| kilka_zrodel (30) | 0.83 / 0.73 | 0.80 / 0.73 | list_f1 0.71 / 0.17 |
| potoczne_parafrazy (10) | 1.00 / 0.80 | 0.90 / 0.80 | – |
| spoza_zakresu (5) | 1.00 / 1.00 | – | – |

Hipotezy przyczyn 52 błędnych odpowiedzi (`bledy_agenta.py`, metryki automatyczne – do
potwierdzenia ręcznie w `agent_ocena.csv`):

- **narzędzia nie dotarły do oczekiwanych scen – 35**: agent kończy po jednym wywołaniu;
  `find_scenes` z frazą, której nie ma w tekście, zwraca 0 scen (q063, q065, q071, q072, q074),
  a zbyt ogólna fraza – ponad 100 scen bez fragmentów (q061, q064);
- **odmowa mimo trafnych scen – 11**: np. q058 i q073 – `find_scenes` zwróciło dokładnie
  oczekiwane sceny, a model odpisał, że nie ma informacji (długi wynik narzędzia);
- **limit kroków – 3** (q014, q066, q078: powtarzane `get_scene`);
- **odpowiedź na pytanie bez odpowiedzi w dokumentach – 2** (q108, q114, po `get_scene`).

**Wnioski.** Przy modelu 4b agent nie zastępuje E6: pytania „ile scen…” o nagłówki E6 liczy
w kodzie bezbłędnie, a agent musi dobrać frazę i przepisać długą listę. Agent pomaga tylko przy
fałszywej przesłance (2 pytania lepiej, 5 w kategorii) i lekko przy faktach z jednej sceny
(`get_scene`). Propozycje poprawek (podpowiedzi przy pustym/za szerokim wyniku, liczba i lista
scen składane przez kod, więcej kroków, agent tylko dla wybranych typów pytań; `9b` odrzucony):
[TODO](TODO.md#agent--wyniki-i-propozycje-poprawek).

**Zbiór test (pomiar jednorazowy, 2026-12-28, `eval/baseline/agent_test.*`):** metryki
automatyczne lepsze niż E6_test (refusal_ok 0.825 → 0.975, false_refusal 0.194 → 0.000,
citation_hit 0.778 → 0.944), ale gorsze correct_refusal (1.00 → 0.75) i `list_f1` (0.562 → 0.333).
Ręczne przeczytanie zmienionych odpowiedzi: naprawdę lepsze q125, q128, częściowo q136; w q134,
q139 i q156 agent przyjął fałszywą przesłankę (metryka liczy to jako brak fałszywej odmowy);
gorsze q149 (8 scen zamiast 3), q153 i q159 (zmyślone „0,5 litra”). W sumie remis – decyzja bez
zmian, agent nie zastępuje E6 ([zestawienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).

## Podpowiedzi agenta (`AGENT_HINTS=on`) – wynik negatywny

Pomiar 2026-12-29 na pełnym dev (`eval/baseline/agent_hints.*`), `rag eval --agent` +
`AGENT_HINTS=on`, ta sama konfiguracja retrievalu co `agent.*`. Podpowiedzi odpowiadają na
hipotezy przyczyn błędów agenta (wyżej): `find_scenes` przy 0 trafień dopisuje „spróbuj samego
początku słowa / innego słowa / search_docs”, przy ponad 30 scenach – „zawęź frazę”; prompt
dostaje zasadę „odmawiaj dopiero po drugiej nieudanej próbie”, a powtórzone `get_scene` zwraca
przypomnienie ([opis](przeplyw_danych.md#agent-z-narzędziami-rag-agent-rag-eval---agent)).

| metryka | agent | agent + podpowiedzi | E7 |
|---|---|---|---|
| refusal_ok | 0.742 | 0.733 | **0.933** |
| false_refusal ↓ | 0.276 | 0.286 | **0.076** |
| correct_refusal | 0.867 | 0.867 | **1.00** |
| citation_hit | 0.705 | 0.714 | **0.867** |
| count_ok | 0.40 | 0.55 | **0.85** |
| list_f1 | 0.309 | 0.300 | **0.725** |
| wywołania narzędzi / pytanie | 1.24 | 1.46 | – |
| s/pytanie | 26.4 | 23.5 | 36.4 |

- **Lepiej – 15 pytań** (refusal_ok albo `count_ok`), głównie `agregacja_liczenie`: q061, q063,
  q065, q071, q072, q074 (refusal_ok kategorii 0.45 → 0.65, `count_ok` 0.40 → 0.55); poza tym
  q014, q022, q033, q040, q047, q051, q055, q087, q119.
- **Gorzej – 13 pytań**: `potoczne_parafrazy` q023, q025, q028, q030 (refusal_ok 0.80 → 0.50),
  `falszywa_przeslanka` q116, q118, q120 (0.60 → 0.20), a także q006, q035, q039, q053, q082,
  q084, q095 i `count_ok` w q060, q064. `kilka_zrodel` `list_f1` 0.17 → 0.08.
- **Kroki**: 87 pytań nadal kończy się po jednym wywołaniu narzędzia (w `agent.*` większość
  też), limit kroków 3 → 4 pytania. Ile razy podpowiedź się pokazała – nieznane: wynik zapisuje
  argumenty narzędzi, nie ich odpowiedzi.
- **Przyczyna strat (hipoteza)**: zasada „odmawiaj po drugiej nieudanej próbie” wzmacnia odmowy
  – po dwóch próbach bez dosłownego trafienia agent odmawia także przy parafrazach. Pustego
  wyniku nie daje też najczęstszy problem z liczenia: `find_scenes("kominiarka")` zwraca 1 scenę
  zamiast 10, bo fraza nie łapie odmiany („kominiarkach”), więc podpowiedź się nie włącza.
- Test na 4 pytaniach przed pomiarem pokazał, że model 4b kopiował przykład z podpowiedzi
  („kominiar”) do niepasujących zapytań (q040: Hejterka) – przykład usunięto przed pełnym
  pomiarem. Wynik zapisuje commit `3beb69c`, choć poprawka `HINT_EMPTY` weszła po nim.

**Decyzja:** `AGENT_HINTS=off`, odrzucone. Podpowiedzi przesuwają błędy agenta między
kategoriami, a liczenie po treści lepiej rozwiązuje potok (`LIST_MODE=per_scene` w E7, `count_ok`
0.85). Agent przy modelu 4b pozostaje odrzucony.

## Osobne pytanie do każdej sceny (`LIST_MODE=per_scene`)

Pomiar 2026-12-28 na dev (120 pytań), konfiguracja E6 + `LIST_MODE=per_scene`
(`LIST_CANDIDATES=10`), `eval/baseline/E6_lista.*`. Na pytania, których całą odpowiedzią jest
zbiór scen, model ocenia osobno każdą scenę z retrievalu, a listę i liczbę składa kod
([opis działania](przeplyw_danych.md#listy-scen-osobne-pytanie-do-każdej-sceny-list_mode)).

| metryka | E6 | `LIST_MODE=per_scene` |
|---|---|---|
| count_ok | 0.800 | **0.850** |
| list_f1 | 0.709 | **0.725** |
| cited_recall | 0.694 | **0.713** |
| citation_hit | **0.857** | 0.848 |
| refusal_ok / false_refusal / correct_refusal | 0.925 / 0.086 / 1.0 | bez zmian |
| R@5 / MRR | 0.787 / 0.916 | bez zmian |
| czas [s/pytanie] | 21.9 | 46.3 (obciążony laptop) |

Nową ścieżką poszło 10 z 11 wykrytych pytań (pozostałe 16 pytań „ile scen…” o nagłówki liczy
wcześniej `SCENE_COUNT=meta`). W q040 żadna scena nie pasowała, więc odpowiedziała zwykła ścieżka.

| pytanie | oczekiwane | E6 | per_scene |
|---|---|---|---|
| q067 kominiarka (ile) | 10 | 4 | **10** (komplet) |
| q068 koperta z pieniędzmi (ile) | 11 | 3 | 9 |
| q069 kamerka (ile) | 8 | 3 | 7 (w tym błędna 88) |
| q057 dach bloku (ile) | 6 | 2 | 3 |
| q095 adnotacje o realizacji | – | cited_recall 0.5 | **1.0** |
| q096 notatki „do dopisania” | – | list_f1 0.67 | 0.75 |
| q097 Filip i Dominika | – | list_f1 0.75 | **0.89** |
| q051, q052 | – | 1.0 | 1.0 |
| q031 Błażejek | – | list_f1 0.86 | 0.67 (odrzucona scena 46) |

1. **Liczenie po treści wyraźnie lepsze**: model 4b z jedną sceną rzadko pomija przedmiot;
   liczba jest dużo bliżej prawdy, ale tylko q067 jest dokładna (`count_ok` liczy tylko dokładną).
2. **Ograniczeniem jest teraz retrieval**: przy 11 pasujących scenach i 10 kandydatach komplet
   jest niemożliwy (q068), a w q057 pasujące sceny są poza top-10. Większe
   `LIST_CANDIDATES` (15–20) pominięte (decyzja 2026-12-29: +1 wywołanie LLM na kandydata,
   zysk w 2 pytaniach); kompletne listy ma dać zapytanie do grafu (GraphRAG).
3. Pozostałe 110 odpowiedzi idzie tą samą ścieżką co w E6; różnice (q034, q041, q079, q083, q100)
   to zmienność modelu.
4. Czas pytań list 24 → 83 s, ale cały przebieg był ~2× wolniejszy przez obciążenie laptopa.

**Decyzja:** domyślnie `off`; zalecane razem z E6 dla pytań o listy i liczenie. Na test
niezmierzone osobno; razem z `SPLIT_QUESTIONS=llm` weszło do wersji końcowej E7 ([E7 na zbiorze test](#e7-na-zbiorze-test)).

## Rozbijanie pytań dwuczęściowych (`SPLIT_QUESTIONS=llm`)

Pomiar 2026-12-28 na dev, tylko 22 pytania z drugą częścią („…i co się z nią dzieje”, dwa „?”;
`rag eval --ids`, `eval/baseline/E6_split.*`), konfiguracja E6 + `SPLIT_QUESTIONS=llm`. LLM rozbija
pytanie na podpytania, każde ma osobny retrieval, odpowiedź powstaje na oryginalne pytanie ze
wspólnego kontekstu do 8 fragmentów ([opis działania](przeplyw_danych.md#poprawki-zwykłej-ścieżki-generacji-context_order-refusal_retry-split_questions)).
Porównanie z wierszami E6 dla tych samych pytań:

| metryka (22 pytania) | E6 | `SPLIT_QUESTIONS=llm` |
|---|---|---|
| refusal_ok | 0.909 | **0.955** |
| false_refusal ↓ | 0.091 | **0.045** |
| citation_hit | 0.818 | **0.909** |
| cited_recall | 0.607 | **0.689** |
| list_f1 (2 pytania) | 0.462 | **0.619** |
| czas [s/pytanie] | **28.4** | 77.2 |

Rozbite zostały wszystkie 22 pytania (10 `kilka_zrodel`, 8 `ciaglosc_przedmiotu`, 2
`fakt_jedna_scena`, 2 `potoczne_parafrazy`); 12 bez zmian w metrykach.

- **Lepiej – 7**: q033 (E6 odmawiało; teraz „Mały Kurczak wziął połowę zbiórki”, scena 33 – bez
  kwoty „dwa koła”), q094 (E6: „nie ma informacji o dachu”; teraz odpowiedź ze sceną 108, ale
  lista scen dalej niepełna, `cited_recall` 0.17), q084 (0.5 → 1.0), q093, q041, a w listach q076
  i q087 (`list_f1` +0.11 i +0.20).
- **Gorzej – 3**: q053 („stuła”) – częściowa odpowiedź z „nie ma informacji o tym, co się z nią
  dzieje” w 1. zdaniu liczona jako odmowa; treść słaba w obu wersjach (złe sceny). q023, q083 –
  mniej cytowanych scen (q083 wymienia za to wprost sceny 99, 109B, 112).
- **Zaimki w podpytaniach**: w 8 z 44+ podpytań model 4b zostawił zaimek mimo instrukcji
  („Co on robi w tych szatniach?”); takie podpytanie szukamy razem z poprzednim
  (`decompose.search_queries`), więc nie psuje retrievalu.
- Próba jest mała (1 pytanie = 4.5 p.p.) – pewne są głównie odmowy zamienione na odpowiedzi
  (q033, q094); część zmian `cited_recall` to zmienność modelu (jak w `E6_lista`).

**Decyzja:** domyślnie `off`; dodatni kandydat do wersji końcowej. Na całym dev pozostałe 98
pytań idzie starą ścieżką, więc zysk w średnich będzie ~5× mniejszy (refusal_ok ok. +0.01).
Pełny dev – przy pomiarze wszystkich opcji razem; test – raz, dla gotowej wersji.

## Pomiar łączny E7 (E6 + `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm`)

Pomiar 2026-12-29 na pełnym dev (120 pytań, `eval/baseline/E7.*`), obie dodatnie opcje razem;
bez wstrzymanego `CONTEXT_ORDER` i odrzuconego `REFUSAL_RETRY`. Ścieżki się nie nakładają:
22 pytania rozbite na podpytania, 10 przez per_scene (q031, q051, q052, q057, q067–q069,
q095–q097; pytania dwuczęściowe per_scene pomija), 88 zwykłą ścieżką E6.

| metryka | E6 | E6_lista | E7 |
|---|---|---|---|
| recall@5 / MRR | 0.787 / 0.916 | 0.787 / 0.916 | 0.787 / 0.916 |
| refusal_ok | 0.925 | 0.925 | **0.933** |
| false_refusal ↓ | 0.086 | 0.086 | **0.076** |
| correct_refusal | 1.000 | 1.000 | 1.000 |
| citation_hit | 0.857 | 0.848 | **0.867** |
| cited_recall | 0.694 | 0.713 | **0.728** |
| count_ok | 0.800 | **0.850** | **0.850** |
| list_f1 | 0.709 | **0.725** | **0.725** |
| czas [s/pytanie] | **21.9** | 46.3 | 36.4 |

- **Kategorie**: `kilka_zrodel` refusal_ok 0.83 → 0.90, citation_hit 0.80 → 0.83;
  `agregacja_liczenie` `count_ok` 0.80 → 0.85; `ciaglosc_przedmiotu` refusal_ok 1.00 → 0.95
  (q053), `list_f1` 0.71 → 0.73; pozostałe kategorie bez zmian.
- **Rozbijanie (22 pytania)** – te same zmiany co w `E6_split`: lepiej q033, q094 (odmowa →
  odpowiedź), q084, q093, q076; gorzej q053 (fałszywa odmowa), q023, q083, q087.
- **per_scene (10 pytań)** – te same zmiany co w `E6_lista`: q067 liczba poprawna, `cited_recall`
  q068, q069, q095, q097 w górę; gorzej q031 (`list_f1` 0.86 → 0.67).
- **Zmienność modelu** (pytania zwykłej ścieżki): q100 citation_hit 1 → 0, q079 `cited_recall`
  0.75 → 0.25, q035 0.50 → 1.00.
- **Czas**: rozbite 28.4 → 71.8 s, per_scene 24.2 → 66.5 s, pozostałe 20.0 → 24.1 s.

**Wniosek:** E7 to najlepszy wynik na dev we wszystkich metrykach odpowiedzi, ale zysk jest mały
(refusal_ok +1 pytanie, citation_hit +1, `count_ok` +1) i kosztuje +66 % czasu. Opcje zostały
dobrane na dev, więc wynik jest optymistyczny. O zastąpieniu E6 decydował jednorazowy pomiar na
test (niżej).

### E7 na zbiorze test

Pomiar 2026-12-29 (`eval/baseline/E7_test.*`), jednorazowy, ta sama konfiguracja co na dev:

| metryka (40 pytań) | E6_test | E7_test |
|---|---|---|
| recall@5 / MRR | 0.807 / 0.882 | 0.807 / 0.882 |
| refusal_ok | 0.825 | **0.875** |
| false_refusal ↓ | 0.194 | **0.139** |
| correct_refusal | **1.00** | **1.00** |
| citation_hit | 0.778 | **0.806** |
| cited_recall | 0.579 | **0.649** |
| count_ok (6 pytań) | 0.333 | **0.667** |
| list_f1 | 0.562 | **0.615** |

- **per_scene (9 pytań: q143, q144, q148–q154)**: q151 („W ilu scenach pada imię psa
  Pimpka?”) 3 → 5 scen (99, 100, 109B, 110, 112 – poprawnie), q152 (Matka pali papierosa)
  1 → 2 sceny (50, 78 – poprawnie), q150 (radiowóz) odmowa → „1 scena: 102” (oczekiwane 89
  i 102); pełniejsze listy w q143 (`list_f1` 0.29 → 0.44), q144, q153. Liczenie po treści było
  w ocenie ręcznej E5_test najczęstszym błędem (q151: model miał 5 scen, wymienił 3).
- **Rozbijanie (6 pytań: q129, q136–q138, q142, q145)**: q136 („Dlaczego Filip zabiera od
  Staruszka psa i co z nim robi?”) – E6 odmawiało, E7 odpowiada poprawnie (bił psa; Filip karmi
  Pimpka w mieszkaniu). Gorzej q138 – brak cytatu sceny spowiedzi; inscenizacji (deskorolka,
  udawane potrącenie) nie ma w żadnej wersji.
- Pozostałe 25 pytań – bez zmian w metrykach.

**Decyzja: E7 = wersja końcowa.** Zysk z dev potwierdził się na teście i jest większy, bo
w teście wszystkie pytania o liczbę dotyczą treści scen. To pierwsza zmiana generacji, której
zysk na odmowach przenosi się na test (prompt `premise` dawał go tylko na dev). Przy 40
pytaniach (1 pytanie = 2.5 p.p.) wynik jest orientacyjny; arkusz `E7_test_ocena.csv` czeka na
ocenę ręczną.

## Kontekst w kolejności scen (`CONTEXT_ORDER=scene`) – wynik mieszany

Pomiar 2026-12-28 na dev, tylko 20 pytań `ciaglosc_przedmiotu` (`rag eval --ids`,
`eval/baseline/E6_ctx.*`), konfiguracja E6 + `CONTEXT_ORDER=scene`: te same fragmenty, ale
w kolejności scenariusza zamiast rankingu
([opis działania](przeplyw_danych.md#poprawki-zwykłej-ścieżki-generacji-context_order-refusal_retry-split_questions)).

| metryka (20 pytań) | E6 | `CONTEXT_ORDER=scene` |
|---|---|---|
| refusal_ok / false_refusal | 1.00 / 0.00 | 1.00 / 0.00 |
| citation_hit | 0.90 | **0.95** |
| cited_recall | 0.562 | **0.602** |
| list_f1 (7 pytań) | **0.708** | 0.566 |
| list_p / list_r | **0.89 / 0.66** | 0.76 / 0.51 |

- **Lepiej w pytaniach o przebieg** (w nie celuje zmiana): q055 „w której scenie kominiarki
  pojawiają się ostatni raz” – E6: 65 (źle), teraz 87 (dobrze); q082 (wino Matki) – sceny
  w kolejności 6, 11, 50, wszystkie trafne (`cited_recall` 0.67 → 1.0); q078, q079.
- **Gorzej w listach scen**: q052 (głośnik JBL) – „w scenach 4 i 10” zamiast 4 i 87 (zmyślony
  numer, możliwe pomylenie z numerem fragmentu); q076 – postacie bez numerów scen
  (`list_f1` 0.46 → 0); q088, q089 – mniej / inne sceny.
- Przyczyna: w kolejności scen najlepiej dopasowana scena nie jest na 1. miejscu kontekstu,
  a mały model najbardziej polega na początku kontekstu. Próba mała (listy: 7 pytań, 1 = 14 p.p.).

**Decyzja:** `off`, wstrzymane – nie wchodzi do pomiaru łącznego. Flaga zmienia każde pytanie,
więc do ostatecznej decyzji potrzebny byłby pełny dev. Możliwy wariant: kolejność scen tylko dla
pytań o przebieg („pierwszy / ostatni raz”, „prześledź”, „jak zmienia się”), bo listy „w których
scenach…” obsługuje i tak `LIST_MODE`.

## Druga próba po odmowie (`REFUSAL_RETRY=top`) – wynik zerowy

Pomiar 2026-12-28 na dev, tylko 24 pytania, na które E6 odpowiedziało odmową (`rag eval --ids`,
`eval/baseline/E6_retry.*`), konfiguracja E6 + `REFUSAL_RETRY=top` (próg 1.0, 2 sceny). Gdy model
odmówi, a najlepsza scena ma score cross-encodera ≥ 1.0, pytamy jeszcze raz tylko z 2 najlepszymi
scenami; drugą odpowiedź przyjmujemy, gdy nie jest odmową
([opis działania](przeplyw_danych.md#poprawki-zwykłej-ścieżki-generacji-context_order-refusal_retry-split_questions)).

| metryka | E6 | `REFUSAL_RETRY=top` |
|---|---|---|
| false_refusal ↓ (9 pytań z odpowiedzią) | 1.000 | 0.889 |
| correct_refusal (15 pytań bez odpowiedzi) | 1.000 | 1.000 |
| refusal_ok (24) | 0.625 | 0.667 |
| citation_hit / cited_recall (9) | 0 / 0 | 0 / 0 |
| czas [s/pytanie] | 28.2 | 27.6 |

- **Druga próba ruszyła w 8 pytaniach** (score najlepszej sceny ≥ 1.0): q033, q114, q115,
  q117–q120. W 7 model odmówił ponownie, więc została pierwsza odpowiedź.
- **Przyjęta tylko w q117** (fałszywa przesłanka „Gucci wyjmuje pieniądze z sejfu”): „W scenie 27
  Gucci opisuje plan… ale nie wyjmuje ich tam [1]” – częściowe sprostowanie, bez oczekiwanej
  sceny 33 (Mały Kurczak bierze pieniądze), więc citation_hit dalej 0.
- **Poprawne odmowy nie ucierpiały**: q114 i q115 (score 1.01 i 1.76) przy drugiej próbie znowu
  odmówiły – obawa o zmyślenia się nie potwierdziła.
- **Pozostałe fałszywe odmowy poza zasięgiem**: q036, q038, q039, q094 mają najlepszą scenę ze
  score od −0.36 do −2.28 – odpowiedzi nie ma w kontekście, krótszy kontekst nic nie zmieni
  (q094 naprawia `SPLIT_QUESTIONS`). Obniżenie progu objęłoby głównie poprawne odmowy (q110:
  −0.36).

**Wniosek:** model 4b nie odmawia przez nadmiar kontekstu, tylko przez brak właściwej sceny
(`kilka_zrodel`) albo formułę odmowy przy fałszywej przesłance – oba przypadki druga próba
z tymi samymi scenami omija. **Decyzja:** `off`, odrzucone (kod zostaje jako flaga).

## Query rewriting (`QUERY_REWRITE`) – wynik negatywny

Pomiar 2026-12-06, sam retrieval na dev, konfiguracja E3 (hybrid / `pin`, bez rerankingu);
LLM do przepisywania `qwen3.5:4b-mlx`. Pomiar eksploracyjny (kod niezacommitowany –
`e256056-dirty`), wyniki w `eval/results/…_qr-rewrite.json` i `…_qr-hyde.json`. Opis wariantów:
[przeplyw_danych.md](przeplyw_danych.md#query-rewriting-query_rewrite).

| metryka | E3 (`off`) | `rewrite` | `hyde` |
|---|---|---|---|
| recall@1 | **0.466** | 0.412 | 0.394 |
| recall@3 | **0.623** | 0.588 | 0.578 |
| recall@5 | **0.703** | 0.680 | 0.693 |
| MRR | **0.822** | 0.779 | 0.749 |
| pytania lepiej / gorzej (R@5) | – | 9 / 17 | 9 / 14 |

R@5 per kategoria: `rewrite` pomaga w `potoczne_parafrazy` (0.95 → 1.0, q025: „wywala” →
„wyrzuca”) i `kilka_zrodel` (0.68 → 0.70), `hyde` w `fakt_jedna_scena` (0.95 → 1.0) –
reszta kategorii spada, najmocniej agregacja (0.47 → 0.37 / 0.42) i fałszywa przesłanka.

**Dlaczego gorzej.**

1. **`rewrite` gubi słowa, które trafiały BM25**: q072 „Ile scen rozgrywa się w bazie
   ministrantów (nagłówek ze słowem BAZA…)” → „bazę ministrantów ile scen” (R@5 0.6 → 0.0),
   q056 „…w sklepie (supermarket, market, sklep spożywczy)” → „sceny supermarketu dialogi”
   (1.0 → 0.25), q016 „pies, którego Filip przyprowadza” → „Filip przynosi psa do domu imię”
   (1.0 → 0.0). Pytania ze złotego zbioru są już dość precyzyjne – przepisanie częściej usuwa
   informację, niż ją dodaje.
2. **`hyde` zmyśla postacie i miejsca**: „KAMERMAN WOLFGANG”, „KAROLNA i TOMASZ”, „SKLEP
   DOBOWY” – małe 4b nie zna filmu, więc hipotetyczna scena jest w innym świecie niż scenariusz.
   Pomaga tam, gdzie pytanie jest bardzo krótkie, a styl sceny ważniejszy (q014, q033, q083),
   szkodzi przy pytaniach o konkretne nazwy (q120 1.0 → 0.0, q051 1.0 → 0.5).
3. **Koszt**: +1 wywołanie LLM na pytanie (~2 s `rewrite`, ~5 s `hyde`).

**Decyzja:** `QUERY_REWRITE=off` (domyślnie). Kod zostaje do porównań. Hipoteza: z rerankingiem
strata będzie mniejsza (reranker i tak ocenia oryginalne pytanie) – sprawdzona niżej. Otwarte:
rewrite jako dopisanie słów do pytania zamiast zastąpienia ([TODO](TODO.md)).

**Z rerankingiem** (pomiar 2026-12-07, konfiguracja E4/E5, commit `22cbb60`): `rewrite` R@5
0.787 → 0.770, MRR 0.911 → 0.892 (7 pytań lepiej / 8 gorzej); `hyde` R@5 0.781, MRR 0.913
(5 / 8) – strata mniejsza, ale zysku brak. Decyzja bez zmian
([zestawienie](zestawienie.md#wkład-składników-retrievalu)).
