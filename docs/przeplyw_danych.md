# Przepływ danych: od scenariusza do indeksu RAG

Jak PDF scenariusz zamienia się w chunki z metadanymi w Qdrancie. Ustalenia
o samych danych (rola dokumentów, numeracja scen, rozbieżności) są w
[notatki_dane.md](notatki_dane.md).

## Przegląd

```
data/raw/scenariusz.pdf
   │
   │  prepare_data.py  ──► src/rag/screenplay.py
   │    1. read_lines      linie z pozycją na stronie (pdfplumber), bez strony tytułowej
   │    2. group_scenes    nagłówek sceny otwiera scenę, kolejne linie to jej treść
   │    3. build_paragraphs  linie → akapity, kwestie jako „POSTAĆ: tekst”
   │    4. scene_chunks    1 scena = 1 chunk (+ nagłówek w tekście, metadane)
   │    5. audyt + raport
   ▼
data/processed/chunks.jsonl  (+ raport.txt)
   │
   │  make ingest DATA=data/processed/chunks.jsonl  ──► src/rag/ingest.py
   │    6. prepared.load_prepared   rekord JSONL → Document LangChain (source_ids, etykiety)
   │    7. embeddings.embed_documents
   │    8. store.upsert_chunks      wektory „dense” i „bm25” (sparse) + payload
   ▼
Qdrant, kolekcja scenariusz_sceny (COLLECTION w .env albo --collection)
```

Tylko scenariusz trafia do indeksu – i tylko on jest źródłem złotego zbioru. Pozostałe dokumenty
produkcji (tabela inscenizacyjna, listy, spis obiektów…) nie są używane
([decyzja](notatki_dane.md#decyzja-rola-dokumentów-2026-11-15)).

## Uruchomienie

```bash
uv run python prepare_data.py --in data/raw --out data/processed
make ingest DATA=data/processed/chunks.jsonl ARGS="--collection scenariusz_sceny --recreate"
```

- `--in` – katalog ze scenariuszem; plik jest wybierany po nazwie (`scenariusz` albo
  `MINISTRANCI…WER`).
- Bez `DATA=...` ingest szuka plików `.jsonl` w `DATA_DIR` (rekurencyjnie). Inne pliki, np.
  `raport.txt` obok `chunks.jsonl`, są pomijane; podane wprost dają błąd.
- `--recreate` czyści kolekcję przed zapisem.
- Kolekcja projektu to `scenariusz_sceny` (140 chunków, `chunking=prepared`). Domyślna kolekcja
  startera (`COLLECTION=docs` w `.env.example`) to inny indeks – pomiar na niej nie jest
  porównywalny z E1. Ustaw `COLLECTION=scenariusz_sceny` w `.env` albo podawaj `--collection`;
  `rag eval` wypisuje na starcie, co jest w kolekcji ([ewaluacja.md](ewaluacja.md#krok-0-indeks-na-którym-mierzymy)).

## Etap 1: odczyt PDF-a – `read_lines`

`pdfplumber` zwraca każdą linię tekstu z pozycją: numer strony, tekst, wcięcie `x0`, `top`,
`bottom` (punkty PDF). Tekst przechodzi przez `clean`: Unicode NFC, twarde spacje i tabulatory
→ spacja, obcięcie spacji.

**Strona 1 (tytułowa, nazwisko reżysera) jest pomijana** (`SKIP_PAGES = 1`) – to element
anonimizacji.

Pełna normalizacja startera nie jest stosowana (kod usunięty) – uzasadnienie
w [notatki_dane.md › Normalizacja tekstu](notatki_dane.md#normalizacja-tekstu).

## Etap 2: podział na sceny – `group_scenes`

Każda linia jest klasyfikowana:

1. **Numer strony** – sama liczba z `x0 > 450` → pomijana.
2. **Nagłówek sceny** (`match_heading`) – wszystkie warunki naraz:
   - zaczyna się numerem sceny: cyfry, opcjonalnie litera i gwiazdki (`12`, `6A`, `117*`, `117**`),
   - po numerze kropka (`12. `) albo – tylko po gwiazdkach – sama spacja (`117** PL.`),
   - reszta linii WIELKIMI LITERAMI,
   - `x0 < 150` (lewy margines).

   Nagłówek otwiera nową scenę.
3. **Treść** – każda inna linia należy do bieżącej sceny. Tekst przed pierwszą sceną jest
   odrzucany.

Nagłówek jest rozbijany po kropkach przez `parse_heading`:

```
117*. PL. DROGA PRZY KOŚCIELE. DZIEŃ
  │    │          │              └── pora dnia: DZIEŃ / NOC / WIECZÓR / ŚWIT / DZIEŃ/SEKWENCJA
  │    │          └── miejsce akcji (wszystko pomiędzy)
  │    └── WN / PL / PL/WN (wnętrze / plener), jeśli jest pierwszym członem
  └── numer sceny
```

Brakujący człon (np. `117A. UJĘCIE Z TELEFONU FILIPA` – bez WN/PL i pory) daje `None`.

Scena z `USUNIĘTA`/`SKREŚLONA` w nagłówku jest oznaczana jako usunięta (`Scene.removed`)
i nie dostaje chunka.

## Etap 3: akapity – `build_paragraphs`

Rodzaj linii zależy od wcięcia (`line_kind`); progi odpowiadają układowi tego scenariusza:

| `x0` | Rodzaj | Przykład | Co się dzieje |
| --- | --- | --- | --- |
| < 170 | akcja | `Filip wchodzi do kościoła.` | linie sklejane w akapit; odstęp > 8 pt = nowy akapit |
| 170–240 | dialog, didaskalia | `Gdzie on idzie?`, `(Szeptem)` | doklejane do bieżącej kwestii |
| ≥ 240 | postać | `PROBOSZCZ` | otwiera kwestię |

Wynik:

```
Skonsternowani ludzie idą za figurą. Proboszcz z monstrancją jest kompletnie zaskoczony.
PROBOSZCZ: Gdzie on idzie?
WIKARY: Nie wiem.
FILIP: (Szeptem) Pomóżcie mi.
```

`CUT TO:` (x0 ≈ 473) jest klasyfikowane jak postać, ale nie ma po nim dialogu, więc znika
z tekstu – to przejście montażowe, nie treść.

## Etap 4: chunki – `scene_chunks`

**1 scena = 1 chunk.** Tekst chunka zaczyna się nagłówkiem z numerem, miejscem i stroną,
a w drugiej linii – listą mówiących postaci. Embedding „widzi” więc też te informacje:

```
Scena 117* | PL. DROGA PRZY KOŚCIELE. DZIEŃ | scenariusz, s. 114
Postacie: PROBOSZCZ, WIKARY
Skonsternowani ludzie idą za figurą. …
```

**Postacie** (`scene_characters`, `character_names`) to imiona z linii przed kwestiami, bez
powtórzeń, w kolejności pierwszej kwestii:

- dopiski techniczne są odcinane: `GUCCI FACETIME`, `PROBOSZCZ O.S.`, `OJCIEC DOMINIKI GŁOS`,
  `… OFF`, `… NAGRANIE`, `… EKRAN`, `… GŁOŚNIK` → samo imię;
- `MAŁY KURCZAK/KURCZAK` (kwestia mówiona razem) → dwie postacie;
- literówki ze scenariusza poprawiane: `FIILP`, `FILIPA` → `FILIP`;
- `CUT TO:` i `KONIEC` (ta sama kolumna co imiona) nie są postaciami;
- scena bez kwestii → brak linii `Postacie:`, pole `postacie: []`.

Pozostałe zasady:

- Scena bez treści (wstawki: `95A`, `103A`, `117A`) → tekst `(brak opisu)` pod nagłówkiem.
- Scena dłuższa niż `MAX_WORDS = 900` słów → części po akapitach, każda z nagłówkiem
  i dopiskiem `(część i/k)` oraz linią `Postacie:`, id `scenariusz-40A-1`, `scenariusz-40A-2`…
  Na obecnych danych żadna scena nie przekracza limitu (najdłuższa, scena 1: 752 słowa).

Rekord w `chunks.jsonl` (jedna linia JSON):

```json
{"id": "scenariusz-117*", "dokument": "scenariusz", "zrodlo": "scenariusz.pdf",
 "tekst": "Scena 117* | PL. DROGA PRZY KOŚCIELE. DZIEŃ | scenariusz, s. 114\nPostacie: PROBOSZCZ, WIKARY\n…",
 "meta": {"scena": "117*", "obiekt": "DROGA PRZY KOŚCIELE", "wn_pl": "PL",
          "pora": "DZIEŃ", "strona": 114, "strona_do": 114,
          "postacie": ["PROBOSZCZ", "WIKARY"]}}
```

| Pole `meta` | Źródło |
| --- | --- |
| `scena` | numer z nagłówka |
| `obiekt`, `wn_pl`, `pora` | człony nagłówka (`parse_heading`) |
| `strona` | strona nagłówka |
| `strona_do` | strona ostatniej linii treści sceny |
| `postacie` | imiona przed kwestiami (`scene_characters`) |

## Etap 5: audyt i raport – `prepare_data.py`

- **Audyt** przeszukuje tekst i metadane każdego chunka: e-mail, telefon, kod pocztowy, adres
  (`ul./al./os.`), link, numer mieszkania. Niczego nie zmienia – zgłasza trafienia.
- **`raport.txt`**: liczba chunków i scen, usunięte sceny, długość chunków (min/mediana/max
  słów), duplikaty numerów scen i id chunków, wynik audytu.
- **Kod wyjścia 1, gdy audyt coś znalazł.** `chunks.jsonl` jest zapisany mimo to – nie
  indeksuj go, dopóki trafienia nie zostaną wyjaśnione.

## Etap 6: adapter – `prepared.load_prepared`

Adapter zamienia rekord JSONL na `Document` LangChain (`page_content` + `metadata`) i dokłada pola
potrzebne dalej w systemie:

| Pole | Wartość | Do czego |
| --- | --- | --- |
| `source` | `scenariusz` | etykieta źródła |
| `source_ids` | `["scenariusz#s117*"]` | ewaluacja – złoty zbiór wskazuje oczekiwane sceny tymi id |
| `page` | = `strona` | etykieta `scenariusz, s. 114` |
| `section` | `scena 117*` | etykieta `… › scena 117*` |
| `chunking` | `prepared` | składnik id punktu |
| `chunk_index` | = `id` rekordu | stabilne id punktu (uuid5) – ponowny ingest nadpisuje zamiast dublować |

Pola o wartości `None` są usuwane. `zrodlo` (nazwa pliku) nie trafia do payloadu.

`source_ids` odnoszą się do **sceny**, nie do chunka: części jednej długiej sceny mają to samo
id, więc recall@k liczy się per scena niezależnie od chunkingu.

## Etapy 7–8: embedding i zapis

- `embeddings.embed_documents` – wektory z modelu `EMBED_MODEL` (`.env`) przez `OpenAIEmbeddings`
  z LangChain (`llm.embedding_model`), w paczkach po 32.
- `store.upsert_chunks` – punkt z wektorem nazwanym `dense`, wektorem sparse `bm25` i payloadem:
  metadane chunka, `text` i `embed_model`. `retrieve` porównuje `embed_model` z bieżącym ustawieniem i rzuca
  błąd, gdy kolekcję zbudowano innym modelem.

Wektor `bm25` (`src/rag/sparse.py`) to BM25 zapisany w Qdrancie, potrzebny do `RETRIEVAL=hybrid`:
- tokenizacja: odwołania do stron (`s. 54-55`) wycinane; wzmianki o scenach („Scena 54”, „sceny
  43–45”, „scena 117*”) → osobne tokeny `scn54`, `scn43`…`scn45`, `scn117` (gwiazdki pomijane);
  reszta: małe litery, bez polskich znaków, stop-słowa (też „scena/scenie…”), rdzeń = pierwsze
  5 liter słowa, pozostałe numery w całości (`13A` → `13a`);
- indeks słowa = CRC32 tokenu, wartość = nasycone tf z normalizacją długości chunka
  (`k1=1.5`, `b=0.75`, średnia długość z chunków jednego ingestu);
- `idf` liczy Qdrant z całej kolekcji (`Modifier.IDF`), pytanie ma wagę 1 na słowo, więc wynik
  zapytania sparse to dokładnie BM25.

Dlaczego osobne tokeny scen: nagłówek każdego chunka zawiera numery stron, a strona 63 i scena 63
to dla BM25 ten sam token „63”. Przed zmianą 98 ze 116 numerów scen występowało też w chunkach
innych scen; po zmianie zostały 4 – prawdziwe odsyłacze w tekście („razem ze sceną 36”).

Kolekcja zbudowana przed dodaniem `bm25` (albo przed zmianą tokenizacji) wymaga przebudowy:
`make ingest DATA=… ARGS=--recreate`. Bez `bm25` ingest i zapytania hybrydowe kończą się błędem
z tym poleceniem.

Pełny payload jednego punktu:

```json
{
  "text": "Scena 117* | PL. DROGA PRZY KOŚCIELE. DZIEŃ | scenariusz, s. 114\nPostacie: PROBOSZCZ, WIKARY\n…",
  "embed_model": "qwen3-embedding:0.6b",
  "scena": "117*", "obiekt": "DROGA PRZY KOŚCIELE", "wn_pl": "PL", "pora": "DZIEŃ",
  "strona": 114, "strona_do": 114, "postacie": ["PROBOSZCZ", "WIKARY"],
  "page": 114, "section": "scena 117*",
  "source": "scenariusz", "source_ids": ["scenariusz#s117*"],
  "chunking": "prepared", "chunk_index": "scenariusz-117*"
}
```

## Wyszukiwanie: `RETRIEVAL`, `SCENE_FILTER`, `RERANK` i `QUERY_REWRITE`

Schematy przepływu pytania w kolejnych wersjach (E1–E6): [schematy.md](schematy.md).

`retrieve.retrieve` liczy embedding pytania i woła `scenes.search_with_scenes`. Dwa niezależne
ustawienia w `.env` (domyślnie `vector` + `off` – zachowanie startera):

| ustawienie | wartość | działanie |
|---|---|---|
| `RETRIEVAL` | `vector` | samo wyszukiwanie dense (`store.search`) |
| | `hybrid` | `hybrid.hybrid_search`: jedno zapytanie do Qdranta – `prefetch` dense i `prefetch` bm25 (po `max(20, 4·k)` kandydatów, z tym samym filtrem), fuzja RRF (`k=60`); `Hit.score` to score RRF (ok. 0,016–0,033), nie cosinus |
| `SCENE_FILTER` | `off` | bez filtra scen |
| | `pin` | chunki scen wspomnianych w pytaniu na początek wyników, resztę `k` dopełnia zwykłe wyszukiwanie po pozostałych scenach |
| | `only` | tylko chunki scen wspomnianych w pytaniu |

Numery scen z pytania wyciąga `query_parse.extract_scenes` („scena 63”, „sceny 43, 44 i 45”,
„scenach 43–46” – zakres do 20 scen, „13A”, „117*”, „scena nr 12”; „scenariusz” to nie scena).
`query_parse.expand_scenes` zamienia je na sceny z indeksu: `117` obejmuje `117*` i `117**`
(jedna sekwencja), ale `13` nie obejmuje `13A` (osobna scena). Pytanie bez numeru albo z numerem
spoza indeksu – filtr scen nie działa (jak `off`). Filtr scen i `--filter` łączą się ze sobą
i działają w obu trybach `RETRIEVAL`.

### Liczenie scen w kodzie (`SCENE_COUNT`)

`SCENE_COUNT=meta` (domyślnie `off`): na pytania „ile scen…” o nagłówki odpowiada kod
(`scene_count.py`), bez retrievalu i LLM. Model widzi tylko top-k scen, więc nie policzy 13 scen
nocnych; kod przegląda payload wszystkich scen kolekcji (`obiekt`, `pora`, `wn_pl`, `scena`).

| w pytaniu | warunek |
|---|---|
| WIELKIE LITERY („nagłówek zawiera POD KOŚCIOŁEM”) | dokładna fraza w nagłówku |
| miejsce małymi literami („w kancelarii”, „pod kościołem”) | te same słowa w nagłówku, w dowolnej odmianie; „pod kościołem” ≠ „w kościele” |
| noc, dzień, wieczór, świt | słowo w nagłówku |
| wnętrza / plenery | podział na WN, PL, mieszane i bez oznaczenia |
| „z literą w numerze” | sceny typu `13A` |

Każde słowo pytania musi być zrozumiane, inaczej pytanie idzie zwykłą ścieżką RAG. Dotyczy to pytań
o treść scen („w ilu scenach pojawia się kominiarka”), przeczeń („poza kościołem”) i miejsc, których
nie ma w nagłówkach. Odpowiedź wymienia policzone sceny ze znacznikami `[n]` (przy ponad 30 scenach
tylko przykłady). Działa w `rag ask` i `rag eval --generate`, także z `--filter`; agent liczy
po staremu, przez `search_docs`.

### Listy scen: osobne pytanie do każdej sceny (`LIST_MODE`)

`LIST_MODE=per_scene` (domyślnie `off`): na pytania, których całą odpowiedzią jest zbiór scen
(„W których scenach…”, „Ile scen…”, „W ilu scenach…”), model nie dostaje wszystkich scen naraz.
Najczęstszy błąd generacji to pomijanie scen, które są w kontekście (q151 na teście: 5 scen
z pimpkiem w kontekście, model wymienił 3), a z jedną sceną mały model radzi sobie dobrze.
Kroki (`scene_list.py`):

1. `is_scene_list_question` – pytanie zaczyna się od zbioru scen i nie ma drugiej części
   („…i co się z nim dzieje”, „…i kto je nosi” – sama lista by ją zgubiła);
2. retrieval jak zwykle, ale `LIST_CANDIDATES` scen (domyślnie 10) zamiast top-k;
3. dla każdej sceny osobne, krótkie wywołanie modelu: scena + oryginalne pytanie → `SceneVerdict`
   (`pasuje`, `cytat`; zepsuty JSON = nie pasuje);
4. kod składa odpowiedź: „Odpowiedź: 2 sceny. Sceny: 50 [1], 78 [2].” i pod spodem cytaty.

Pytania o nagłówki najpierw obsługuje `SCENE_COUNT=meta` (bez LLM). Gdy żadna scena nie pasuje,
odpowiada zwykła ścieżka, żeby tryb nie dokładał fałszywych odmów. Wynik obejmuje tylko sceny
z retrievalu – sceny spoza `LIST_CANDIDATES` nie zostaną policzone. Koszt: +1 krótkie wywołanie
LLM na scenę, tylko dla tych pytań.

Pomiar na dev (2026-12-28, `eval/baseline/E6_lista.*`): `count_ok` 0.80 → 0.85, `list_f1`
0.709 → 0.725, odmowy bez zmian; najwięcej zyskuje liczenie po treści (q067 kominiarka: 4 → 10
scen, poprawnie). Omówienie: [zloty_zbior.md](zloty_zbior.md#osobne-pytanie-do-każdej-sceny-list_modeper_scene).

### Poprawki zwykłej ścieżki generacji (`CONTEXT_ORDER`, `REFUSAL_RETRY`, `SPLIT_QUESTIONS`)

Trzy niezależne flagi (domyślnie wyłączone) na błędy generacji mimo dobrego kontekstu
(`blad_ekstrakcji`, `zla_odmowa` w ocenie ręcznej). Działają na pytaniach, których nie obsłużył
wcześniej `SCENE_COUNT` ani `LIST_MODE`. Kolejność w `generate.answer_question`:

```
pytanie ─► [SPLIT_QUESTIONS=llm i pytanie dwuczęściowe] ─► LLM: 2–3 podpytania
   │               └─► retrieval: całe pytanie + każde podpytanie ─► łączenie na zmianę (≤ 8)
   └─► (inaczej) zwykły retrieval top-k
        ─► [CONTEXT_ORDER=scene] sortowanie fragmentów w kolejności scen
        ─► LLM: odpowiedź na ORYGINALNE pytanie
        ─► [REFUSAL_RETRY=top, odmowa, najlepszy score ≥ próg] ─► LLM jeszcze raz z 1–2 scenami
```

- **`CONTEXT_ORDER=rank|scene`** – fragmenty w kolejności scenariusza zamiast rankingu
  (`generate.order_context`). Model widzi przebieg fabuły: „za pierwszym razem…”, co dalej dzieje
  się z przedmiotem (`ciaglosc_przedmiotu`). Numery [n] i cytowania odnoszą się do kontekstu po
  zmianie kolejności. Koszt: 0. Pomiar na 20 pytaniach `ciaglosc_przedmiotu`
  (`eval/baseline/E6_ctx.*`): mieszany – lepiej pytania „ostatni raz”, gorzej listy scen;
  wstrzymane ([omówienie](zloty_zbior.md#kontekst-w-kolejności-scen-context_orderscene--wynik-mieszany)).
- **`REFUSAL_RETRY=off|top`** – gdy `is_refusal` rozpozna odmowę, a najlepsza scena ma wynik
  cross-encodera ≥ `REFUSAL_RETRY_MIN_SCORE` (domyślnie 1.0), pytamy jeszcze raz tylko
  z `REFUSAL_RETRY_HITS` (2) najlepszymi scenami (`generate.retry_hits`). Krótszy kontekst to mniej
  fałszywych odmów (obserwacja z pomiaru agenta na teście). Drugą odpowiedź przyjmujemy tylko,
  gdy nie jest odmową; `structured_mode` dostaje wtedy dopisek `+retry`, wiersz wyniku – `retried`.
  Próg ma sens tylko z `RERANK=cross` (cosinus i RRF są dużo mniejsze, więc druga próba się nie
  uruchomi). Ryzyko: poprawne odmowy. W E6 na dev próg 1.0 obejmuje 6 fałszywych odmów (q033,
  q117–q120 – fałszywa przesłanka, q039 ma score −0.90, więc nie) i 2 poprawne odmowy (q114 1.01,
  q115 1.76) – pilnować `correct_refusal`. Koszt: +1 wywołanie LLM, tylko przy odmowach.
  Pomiar na 24 pytaniach z odmową (`eval/baseline/E6_retry.*`): efekt zerowy – 7 z 8 drugich prób
  to znowu odmowa, poprawne odmowy bez zmian; odrzucone
  ([omówienie](zloty_zbior.md#druga-próba-po-odmowie-refusal_retrytop--wynik-zerowy)).
- **`SPLIT_QUESTIONS=off|llm`** – pytanie z drugą częścią („…i co się z nią dzieje”, „…i kto je
  nosi”, dwa znaki „?”; `scene_list.has_second_part`) LLM rozbija na 2–3 samodzielne podpytania
  (`decompose.py`, `SubQuestions`). Model 4b mimo instrukcji zostawia zaimki („Co się z nią
  dzieje?”), więc takie podpytanie szukamy razem z poprzednim (`decompose.search_queries`).
  Retrieval idzie osobno dla całego pytania i każdego podpytania,
  a wyniki łączymy na zmianę (1. z każdej listy, potem 2. …, bez powtórzeń) do 8 fragmentów
  (`SPLIT_MAX_HITS`). Odpowiedź – na oryginalne pytanie, ze wspólnym kontekstem. Gdy rozbicie się
  nie uda, zostaje zwykły retrieval. W dev takich pytań jest 22 (10 `kilka_zrodel`,
  8 `ciaglosc_przedmiotu`). Podpytania trafiają do wiersza wyniku (`sub_questions`). Koszt: +1
  wywołanie LLM i 2–3 dodatkowe retrievale (z rerankingiem po kilka sekund każdy). Pomiar na 22
  pytaniach dwuczęściowych dev (`eval/baseline/E6_split.*`): false_refusal 0.091 → 0.045,
  citation_hit 0.818 → 0.909, czas 28 → 77 s
  ([omówienie](zloty_zbior.md#rozbijanie-pytań-dwuczęściowych-split_questionsllm)).

Razem z `LIST_MODE=per_scene` na pełnym dev (**E7**, 2026-12-29, `eval/baseline/E7.*`): ścieżki się
nie nakładają (per_scene pomija pytania dwuczęściowe); względem E6 refusal_ok 0.925 → 0.933,
citation_hit 0.857 → 0.867, `count_ok` 0.80 → 0.85, czas 21.9 → 36.4 s
([omówienie](zloty_zbior.md#pomiar-łączny-e7-e6--list_modeper_scene--split_questionsllm)).

### Filtr metadanych (`--filter`)

Niezależnie od ustawień w `.env` można zawęzić wyszukiwanie do chunków o podanych metadanych
(`filters.py`; filtr działa w Qdrancie PRZED rankingiem, łączy się z `SCENE_FILTER`, `RETRIEVAL`,
`RERANK` i `QUERY_REWRITE`):

```bash
uv run rag ask "Co robi Filip w nocy?" --filter postacie=Filip --filter pora=noc
uv run rag ask "Kto jest w scenach?" --filter scena=43,44,45,46
uv run rag ask "..." --filter strona=40..60       # zakres, też strona=..20 / strona=100..
make ask Q="..." ARGS="--filter wn_pl=PL"
```

| zapis | warunek Qdranta | przykład |
|---|---|---|
| `pole=wartość` | `MatchValue` (dla list – dowolny element) | `postacie=FILIP`, `scena=13A` |
| `pole=a,b` | `MatchAny` | `scena=43,44` |
| `pole=od..do` | `Range` (włącznie) – tylko pola liczbowe | `strona=40..60` |

- Kilka `--filter` = wszystkie warunki naraz (AND).
- `postacie`, `obiekt`, `pora`, `wn_pl` są w scenariuszu WIELKIMI LITERAMI – wartość zamieniamy
  na wielkie litery (`postacie=Filip` działa). Dopasowanie jest dokładne: `obiekt=KOŚCIÓŁ` nie
  znajdzie „KOŚCIÓŁ. ZAKRYSTIA”.
- Liczbami są tylko `strona`, `strona_do`, `page`; `scena` to tekst („13A”, „117*”).
- `postacie` to postacie mówiące (z kwestii) – postać bez dialogu (np. Błażejek) filtrem jej
  nie znajdziemy ([TODO](TODO.md)).
- Agent ma ten sam filtr jako parametr `postac` narzędzia `search_docs` – model może zawęzić
  wyszukiwanie do scen danej postaci; `find_scenes` używa go do warunków `postac`, `wn_pl`, `pora`
  ([agent](#agent-z-narzędziami-rag-agent-rag-eval---agent)).
- Indeksy payloadu (`store.PAYLOAD_INDEXES`) przyspieszają filtrowanie; `ensure_collection`
  zakłada brakujące także w istniejącej kolekcji, więc wystarczy zwykły `make ingest`
  (bez `--recreate`). W trybie lokalnym (`:memory:`, testy) Qdrant filtruje bez indeksów.

### Reranking (`RERANK`)

Trzeci, niezależny krok (`rerank.py`), domyślnie wyłączony:

| ustawienie | domyślnie | działanie |
|---|---|---|
| `RERANK` | `off` | `off` – bez rerankingu; `cross` – cross-encoder przesortowuje kandydatów |
| `RERANK_MODEL` | `BAAI/bge-reranker-v2-m3-int8` | model z listy `fastembed` (lokalnie, ONNX na CPU, ~0,6 GB; pobierany przy pierwszym użyciu); pełny `BAAI/bge-reranker-v2-m3` ma ~2,3 GB |
| `RERANK_CANDIDATES` | `20` | ilu kandydatów pobiera retrieval przed rerankingiem (min. `k`) |

Przepływ przy `RERANK=cross`: `search_with_scenes` zwraca `RERANK_CANDIDATES` chunków (dense albo
hybrid, z filtrem scen), cross-encoder ocenia każdą parę (pytanie, chunk) razem i zostaje top-k.
Bi-encoder (embedding) koduje pytanie i chunk osobno, więc jest szybki, ale mniej dokładny;
cross-encoder jest dokładniejszy, ale wolny – stąd tylko kilkunastu kandydatów.

- Chunki scen przypiętych przez `SCENE_FILTER=pin` zostają na początku (reranking sortuje je
  między sobą i osobno resztę) – cross-encoder nie traktuje numeru sceny w pytaniu jako twardego
  wskazania.
- `Hit.score` po rerankingu to wynik cross-encodera (logit, może być ujemny).
- Reranking zmienia tylko kolejność i wybór spośród kandydatów: sceny spoza `RERANK_CANDIDATES`
  nie wrócą. Nie wymaga ponownego ingestu.
- Para pytanie + chunk jest obcinana do 512 tokenów (`rerank.MAX_TOKENS`). Bez tego fastembed
  bierze limit modelu (8192), a porcje kandydatów są dopełniane do najdłuższej sceny (do 1574
  tokenów) – jedno pytanie trwało kilka minut. 512 mieści ~90% scen (mediana 203 tokeny).
- Koszt na CPU (MacBook, 20 kandydatów, limit 512): `bge-reranker-v2-m3-int8` ~16 s na pytanie,
  pełny `bge-reranker-v2-m3` ~17 s, `jina-reranker-v2-base-multilingual` ~9 s (pojedyncza
  porcja; w pełnym pomiarze średnio mniej, bo kandydaci bywają krótsi). Pomiar dev (120 pytań):
  22 min z `bge-…-int8`, 13 min z `jina-…` – zamiast ~1 min bez rerankingu. Wyniki:
  [zloty_zbior.md](zloty_zbior.md#reranking-sam-retrieval). CoreML (GPU Maca) nie pomaga –
  onnxruntime dzieli model na 171 fragmentów i sama kompilacja trwa ponad 10 min.

### Query rewriting (`QUERY_REWRITE`)

Krok PRZED wyszukiwaniem (`query_rewrite.py`), domyślnie wyłączony. LLM (ten sam co do generacji,
`LLM_MODEL`, `temperature=0`, bez thinkingu) przepisuje pytanie – jedno dodatkowe wywołanie na
pytanie (~2 s na `4b-mlx`, HyDE ~5 s, bo tekst jest dłuższy).

| `QUERY_REWRITE` | embedding (dense) liczony z | BM25 liczony z |
|---|---|---|
| `off` | pytania (z instrukcją zapytania) | pytania |
| `rewrite` | zapytania od LLM: 3–12 słów kluczowych, potoczne słowa zamienione na zwykłe | zapytania od LLM |
| `hyde` | hipotetycznego fragmentu scenariusza od LLM, **jak dokumentu** (bez instrukcji zapytania) | oryginalnego pytania |

- Oryginalne pytanie zostaje do filtra scen (numer sceny z pytania – LLM mógłby go zgubić),
  rerankingu (trafność względem tego, o co pytał użytkownik) i generacji odpowiedzi.
- HyDE (Hypothetical Document Embeddings): embedding zmyślonej odpowiedzi leży bliżej prawdziwych
  scen niż embedding pytania – zmyślone szczegóły (imiona, liczby) nie szkodzą, bo liczy się styl
  i słownictwo. Dlatego BM25 dostaje pytanie, a nie zmyślony fragment.
- Przykład w prompcie `rewrite` jest spoza złotego zbioru. Pierwsza wersja promptu z opisem
  formatu scenariusza („nagłówki scen, imiona WIELKIMI LITERAMI”) dawała zapytania typu
  „SCENA 1; SKLEP SPOŻYWCZY; OPIS AKCJI; DIALOGI” – model kopiował opis formatu.
- Błąd LLM albo pusta odpowiedź → wyszukiwanie oryginalnym pytaniem (z ostrzeżeniem w logu).
- Wynik jest cache'owany w procesie (`lru_cache`): ewaluacja robi retrieval dwa razy na pytanie
  (pomiar + generacja), a LLM pytamy raz. W wierszu wyniku ewaluacji pole `search_query`
  zawiera tekst od LLM.
- Wariant multi-query (kilka zapytań + fuzja RRF) nie jest zrobiony.

Wszystkie cztery ustawienia zapisuje ewaluacja w bloku `experiment` (`docs/ewaluacja.md`),
a niedomyślne wartości trafiają do nazwy pliku wyniku (`…_hybrid_scen-pin_rerank-cross_qr-rewrite`).

### Agent z narzędziami (`rag agent`, `rag eval --agent`)

Zamiast stałego potoku (retrieval → jedna odpowiedź) model sam wybiera narzędzia i może wywołać
kilka po kolei (`agent.py`, LangChain `create_agent`, limit `max_steps=6` wywołań modelu na
pytanie). Narzędzia to czyste funkcje w `scene_tools.py`, opakowane w `@tool` w `agent.py`:

| narzędzie | co zwraca | do jakich pytań |
|---|---|---|
| `search_docs(query, k, postac)` | top-k scen z `retrieve()` – retrieval z `.env` (hybrid, filtr scen, reranking); `k` ≤ 8 (`MAX_SEARCH_K`, okno 16k) | ogólne pytania o treść |
| `get_scene(numer)` | pełny tekst sceny; numer bez gwiazdki zwraca też warianty (117 → 117, 117*, 117**) | pytania z numerem sceny |
| `find_scenes(fraza, postac, wn_pl, pora)` | WSZYSTKIE sceny spełniające warunki, z ich liczbą | „w ilu scenach…”, „gdzie pojawia się…” |

`find_scenes` przegląda cały scenariusz (~140 chunków, tanio): warunki metadanych to filtr
Qdranta (`filters.build_filter`), fraza jest sprawdzana w Pythonie – najpierw dokładnie, a gdy nic
nie pasuje, po rdzeniach słów (wynik mówi o tym wprost). Przy trafieniach dokładnych i frazie
z co najmniej 2 rdzeniami dochodzi sekcja „dodatkowo” – sceny z którymkolwiek rdzeniem (do 8
z fragmentem). Przy ponad 30 scenach (`LISTING_LIMIT`) wynik to same numery scen, bez fragmentów.

Każde narzędzie zapisuje, które sceny agent zobaczył; cytaty to sceny wymienione w odpowiedzi
(„(scena 42)”), które przyszły z narzędzi – na tym liczona jest ewaluacja (`agent_recall`,
`citation_hit`; [opis](ewaluacja.md#tryb-agenta---agent-etap-e3-kursu)). `PROMPT` i
`SCENE_COUNT` agenta nie dotyczą – ma własny prompt o wyborze narzędzia.

Pomiar na dev (2026-12-28, `eval/baseline/agent.*`): przy `qwen3.5:4b-mlx` gorzej niż E6 –
agent zwykle kończy po jednym wywołaniu, `find_scenes` z frazą spoza tekstu zwraca 0 scen,
a przy długim wyniku narzędzia model odmawia mimo trafnych scen
([wyniki](zloty_zbior.md#agent-z-narzędziami-rag-eval---agent--wynik-negatywny-przy-4b)).

**`AGENT_HINTS=on`** (domyślnie `off`) – poprawki na te błędy:
- `find_scenes` bez trafień dla frazy dopisuje podpowiedź (`scene_tools.HINT_EMPTY`: krótszy rdzeń,
  inne słowo, `search_docs`; bez przykładowego słowa – model 4b kopiował przykład do niepasujących
  zapytań), a przy ponad 30 scenach – „zawęź frazę” (`HINT_TOO_MANY`);
- powtórzone `get_scene` dla tej samej sceny zwraca tylko przypomnienie, że tekst jest już
  w rozmowie (3 pytania kończyły się na limicie kroków przez powtarzanie);
- prompt agenta dostaje zasady `HINT_RULES`: po pustym wyniku spróbuj innego słowa albo
  narzędzia, odmawiaj dopiero po drugiej nieudanej próbie.
Pole `agent_hints` w bloku `experiment`, w nazwie pliku `…_hints`. Pomiar na dev (2026-12-29,
`eval/baseline/agent_hints.*`): wynik negatywny – refusal_ok 0.742 → 0.733, false_refusal 0.276 → 0.286, citation_hit 0.705 → 0.714, `count_ok` 0.40 → 0.55, `list_f1` 0.309 → 0.300
([omówienie](zloty_zbior.md#podpowiedzi-agenta-agent_hintson--wynik-negatywny)).

## Graf scenariusza z metadanych (`graph.py`, GraphRAG etap 1)

Pierwszy etap GraphRAG ([plan](TODO.md#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9)):
graf z jawnej struktury scenariusza – nagłówków scen, etykiet kwestii i kolejności – **bez LLM**.
Budowa trwa ułamek sekundy z `data/processed/chunks.jsonl` (bez Qdranta i bez sieci), więc graf
nie jest zapisywany na dysk. Sam etap 1 nie zmienia odpowiedzi systemu; jest podstawą kolejnych
etapów, a odpowiedzi zmieniają dopiero etapy 3 (E8) i 6 (E9, wersja końcowa).

```bash
uv run rag graph                          # statystyki, postacie z największą liczbą scen, pary postaci
uv run rag graph --pary 20                # więcej par postaci występujących razem (domyślnie 10)
uv run rag graph --postac "ksiądz proboszcz"   # sceny (kolejność fabuły) i miejsca postaci
uv run rag graph --miejsce zakrystia      # sceny w miejscu
uv run rag graph --eksport graf.graphml   # zapis do GraphML (Gephi, yEd)
```

Eksport GraphML (`export_graphml`) zapisuje wszystkie węzły i krawędzie z atrybutami; typ krawędzi
jest w atrybucie `rel` (`MOWI_W`, `DZIEJE_SIE_W`, `NASTEPNA`), a `label` węzła to numer sceny albo
nazwa. Plik służy do oglądania – źródłem grafu zostaje `chunks.jsonl`, więc nie trzymamy go w gicie.

**Model grafu i jego źródła.** Graf heterogeniczny (`networkx.MultiDiGraph`) z trzema typami węzłów:

| węzeł / krawędź | z czego | dlaczego tak (literatura) |
|---|---|---|
| `scena:<numer>` (kolejność, obiekt, pora, wn_pl, strona) | nagłówek sceny | scena jako jednostka narracyjna, w której liczy się interakcje postaci – standard dla dramatu i scenariusza [1], [2] |
| `postac:<NAZWA>` | etykiety kwestii (`postacie`), po scaleniu wariantów | identyfikacja postaci i scalanie ich nazw to pierwszy krok budowy sieci postaci [1] |
| `miejsce:<NAZWA>` | człony pola `obiekt` („KOŚCIÓŁ. ZAKRYSTIA” → KOŚCIÓŁ, ZAKRYSTIA) | węzły pozwalające wrócić z grafu do scen (chunków), jak encje w GraphRAG [5] |
| `postac –MOWI_W→ scena` (`kwestie`) | kwestie w tekście sceny | interakcja = kwestia mówiona, waga = liczba kwestii – sieć z dialogów [3], parsowanie struktury scenariusza [4] |
| `scena –DZIEJE_SIE_W→ miejsce` | `obiekt` | „gdzie bywa postać”, „co dzieje się w kościele” |
| `scena –NASTEPNA→ scena` | kolejność scen | czas fabuły: sieć dynamiczna [1], łańcuch scen [6] |

Sieć postaci (para → liczba wspólnych scen z kwestiami obu) liczy `co_occurrence` – postacie
połączone, gdy występują w tej samej scenie [2]. Na scenariuszu: 140 scen, 32 postacie, 75 miejsc,
272 krawędzie `MOWI_W`; najsilniejsze pary to FILIP–GUCCI (42 sceny), FILIP–KURCZAK (34),
GUCCI–KURCZAK (33).

**Scalanie wariantów imion** (`characters.py`): jawna tabela sprawdzona ręcznie na tekście scen
zamiast dopasowania podobieństwa nazw – `MAŁY KURCZAK` i `KURCZAK` to dwaj bracia, a `MATKA`
w scenie 8 to matka Gucciego. Scalone: `KSIĄDZ PROBOSZCZ` → `PROBOSZCZ`, `REKOLEKCJONISTA` →
`KSIĄDZ REKOLEKCJONISTA`, `MATKA` → `MATKA FILIPA` (poza sceną 8 → `MATKA GUCCIEGO`), `OJCIEC
KURCZAKA` → `OJCIEC KURCZAKÓW`, `NAUCZYCIELKA` → `NAUCZYCIELKA HISTORII`, `KSIĄDZ` w scenie 1 →
`PROBOSZCZ` („Ksiądz Proboszcz kibicuje…”, zaraz potem kwestia `KSIĄDZ`; wykryte kontrolą adnotacji
z etapu 2); grupa `KURCZAKOWIE` → obaj bracia; `WSZYSCY` i `TŁUM` nie są postaciami. Wynik:
41 etykiet → 32 postacie (PROBOSZCZ 11 → 16 scen, MATKA FILIPA 6 → 13). Scalanie działa tylko w grafie – chunki i pole `postacie`
w Qdrancie zostają bez zmian, żeby nie zmieniać danych pod pomiarami E1–E7.

**Ograniczenie: postacie niemówiące.** Krawędź `MOWI_W` powstaje tylko z kwestii, a 48 ze 140 scen
nie ma żadnej (akcja bez dialogu, np. 40A). Postać obecna w scenie, ale milcząca, nie ma do niej
krawędzi, więc „w ilu scenach występuje X” z samego grafu jest zaniżone. Reguły na rdzeniach imion
dawały fałszywe trafienia („Ojciec Dominiki” dopasowuje też DOMINIKĘ), więc uzupełnia to adnotacja
scen – [etap 2](#postacie-i-przedmioty-z-adnotacji-scen-entitiespy-graphrag-etap-2).

**Literatura.**

1. V. Labatut, X. Bost, *Extraction and Analysis of Fictional Character Networks: A Survey*,
   ACM Computing Surveys 52(5), 2019, [doi:10.1145/3344548](https://www.doi.org/10.1145/3344548),
   [arXiv:1907.02704](https://arxiv.org/abs/1907.02704v5).
2. C.-Y. Weng, W.-T. Chu, J.-L. Wu, *RoleNet: Movie Analysis from the Perspective of Social
   Networks*, IEEE Transactions on Multimedia 11(2), 2009, s. 256–271, doi:10.1109/TMM.2008.2009684.
3. F. Moretti, *Network Theory, Plot Analysis*, Stanford Literary Lab Pamphlet 2, 2011
   ([PDF](https://publikationen.ub.uni-frankfurt.de/opus4/files/46951/LiteraryLabPamphlet2.pdf)).
4. A. Agarwal, S. Balasubramanian, J. Zheng, S. Dash, *Parsing Screenplays for Extracting Social
   Networks from Movies*, CLfL 2014, s. 50–58, [ACL W14-0907](https://aclanthology.org/W14-0907).
5. D. Edge i in., *From Local to Global: A Graph RAG Approach to Query-Focused Summarization*,
   2024, [arXiv:2404.16130](https://arxiv.org/abs/2404.16130v2).
6. P. J. Gorinski, M. Lapata, *Movie Script Summarization as Graph-based Scene Extraction*,
   NAACL 2015, s. 1066–1076, [ACL N15-1113](https://aclanthology.org/N15-1113/).

## Postacie i przedmioty z adnotacji scen (`entities.py`, GraphRAG etap 2)

Etap 2 dokłada do grafu to, czego nie ma w metadanych: postacie obecne bez kwestii, postacie
tylko wspomniane i przedmioty ważne dla akcji. Źródłem jest plik
[graph/encje_sceny.jsonl](../graph/encje_sceny.jsonl) – 1 linia = 1 scena:

```json
{"scena": "43", "obecne": ["KURCZAK", "PARAFIANKA 1"], "wspomniane": [], "przedmioty": ["kominiarka", "koperta"]}
```

**Pochodzenie: adnotacja, nie ekstrakcja skryptem.** Plik przygotował Claude (model Anthropic,
Opus 5.5) 2026-12-29, czytając po kolei tekst wszystkich 140 scen – na prośbę autora projektu,
zamiast ekstrakcji przez lokalny `qwen3.5:4b-mlx` (próbny prompt na 4b zwracał np. samą listę
postaci zamiast obiektu z dwiema listami). Nie ma kodu, który ją odtwarza: zmiana scenariusza
albo podziału na sceny = poprawienie pliku ręcznie (albo ponowna adnotacja) i `rag graph --sprawdz`.
Plik zawiera tylko nazwy, bez cytatów ze scenariusza, więc leży w gicie (scenariusz w `data/raw/`
nie). Leży poza `data/`, bo ingest wczytuje rekurencyjnie każdy `.jsonl` z `data/` jako chunki.

Zasady adnotacji:

- `obecne` – postać jest w scenie: działa, mówi, jest widziana albo słychać ją z nagrania spowiedzi
  czy zza drzwi; także bez imienia, jeśli da się ją wskazać (`OJCIEC BŁAŻEJKA`, `PARAFIANKA 1`,
  `OCHRONIARZ`), i pies `PIMPEK`. Grupa „ministranci” = czterej bohaterowie, jeśli z kontekstu
  wynika, że są wszyscy. Bez zbiorowości (tłum, dresiarze, chór, policja jako grupa);
- `wspomniane` – ktoś o postaci mówi albo myśli, a jej w scenie nie ma (s4: „Ukradłem staremu” –
  `OJCIEC KURCZAKÓW`); postać słyszana tylko jako awantura zza okna (s66) też tu;
- `przedmioty` – przedmioty ważne dla akcji (kominiarka, koperta, kamerka, klucz, sejf…),
  w mianowniku, małymi literami; tak, jak nazywa je tekst sceny (inna czapka w s13A to
  `czapka z daszkiem`). Synonimy scala dopiero kod – jawna tabela `ITEM_ALIASES` w `entities.py`
  (jak imiona w `characters.py`): `czapka` → `kominiarka` (s42: „mogą zasłonić całą twarz jak
  kominiarki”), `komórka` → `telefon`, `obuwie` → `buty`, `pismo święte` → `biblia`, `banknot` →
  `pieniądze`. Celowo bez `maska` (s47: tylko wzmianka o wcześniejszej akcji; s102: „w maskach
  i kapturach” – tekst nie mówi, że to kominiarki). Kontrola porównuje z tekstem nazwy sprzed
  scalenia.

W grafie: `postac –OBECNA_W→ scena`, `postac –WSPOMNIANA_W→ scena`, `przedmiot –POJAWIA_SIE_W→
scena` (węzły `przedmiot:<nazwa>`). Postać, która w scenie mówi, ma tylko `MOWI_W` (etykiety
kwestii są pewniejsze). `character_scenes(g, x)` domyślnie zwraca sceny z kwestiami (jak w etapie 1),
`rels=(MOWI_W, OBECNA_W)` – wszystkie sceny, w których postać jest. Sieć postaci (`co_occurrence`)
i miejsca postaci liczą się nadal z `MOWI_W`.

```bash
uv run rag graph --sprawdz                 # kontrola adnotacji (błędy → kod wyjścia 1)
uv run rag graph --postac dominika         # sceny z kwestiami + obecna bez kwestii + wspomniana
uv run rag graph --przedmiot kominiarka    # sceny z przedmiotem (dokładna nazwa albo rdzeń)
```

**Kontrola automatyczna** (`check_entities`, bez oceny ręcznej): **błędy** – brak sceny albo scena
spoza chunków, postać mówiąca w scenie (etykieta kwestii) nie jest w `obecne`, ta sama postać
obecna i wspomniana, nazwa niekanoniczna; **do przejrzenia** – nazwa postaci spoza etykiet kwestii
albo przedmiotu, której rdzenia (3–5 pierwszych liter każdego słowa) nie ma w tekście sceny.
Wynik na repo: 0 błędów (po dopisaniu wyjątku `KSIĄDZ` w scenie 1), 2 do przejrzenia – oba
poprawne: s47 („kobieta się przewróciła” = `PARAFIANKA 1`) i s98 („Dziadek leje psa” = `PIMPEK`).
Kontrola sprawdza spójność z tekstem i metadanymi, nie trafność: obecności postaci bez kwestii
nie da się sprawdzić automatycznie bez drugiej, niezależnej adnotacji.

**Wynik.** 218 krawędzi `OBECNA_W`, 57 `WSPOMNIANA_W`, 279 przedmiotów w scenach w adnotacji
(120 nazw; po scaleniu synonimów 115 przedmiotów i 276 krawędzi `POJAWIA_SIE_W`),
8 nowych postaci bez kwestii (BŁAŻEJEK, OJCIEC BŁAŻEJKA, PARAFIANKA 1, PIMPEK, HEJTERKA,
OCHRONIARZ, RATOWNIK, BABCIA KURCZAKÓW). Sceny bez żadnej obecnej postaci: 48 → 3 (95A, 103A, 117A
– sceny „brak opisu”). Sceny z kwestiami → wszystkie sceny obecności: FILIP 70 → 121, GUCCI
49 → 78, KURCZAK 38 → 65, MAŁY KURCZAK 25 → 66, WIKARY 7 → 18, DOMINIKA 6 → 14, BŁAŻEJEK 0 → 4.
Najczęstsze przedmioty: pieniądze (25 scen), telefon (12), konfesjonał i koperta (11),
kominiarka (10 po scaleniu synonimów), kamerka (8). Na odpowiedzi wpływa dopiero
[etap 3](#odpowiedzi-z-grafu-graph_answers-graph_answerslistsexpand-graphrag-etap-3).

**Zgodność ze złotym zbiorem (dev, tylko listy scen, bez LLM).** Sceny z grafu względem `elements`
13 pytań o postać albo przedmiot: zgodne w q031 (Błażejek), q051 (lekcjonarz), q067 (kominiarka,
po scaleniu `czapka`), q068 (koperta), q069 i q078 (kamerka), q053 (stuła, po poprawce s1).
Nadmiarowe sceny tam, gdzie pytanie zawęża przedmiot, a graf zna tylko nazwę: q077 (klucz do
drzwi Filipa w s6A), q079 (inne koszyki), q082 (wino mszalne w s79), q052 (głośnik bez marki
JBL). q083: s100 (Staruszek woła pimpka, którego nie ma) jest w adnotacji wzmianką, w złotym zbiorze
sceną z pimpkiem.

## Treść scen w grafie (`graph_text.py`, GraphRAG etap 4)

Etapy 1–2 zapisują w grafie tylko encje (kto i co jest w scenie), a treść zostaje w chunkach.
Etap 4 dokłada samą treść, żeby graf był pełnym źródłem: z węzłów da się odtworzyć tekst każdej
sceny słowo w słowo. Bez LLM – podział robi kod według zapisu z
[etapu 3](#etap-3-akapity--build_paragraphs): akapit `ETYKIETA: tekst` to kwestia, każdy inny
akapit to opis akcji (kolejne opisy, też znaczniki montażu jak `QUICK CUT:`, sklejamy w jeden
fragment). Nagłówek chunka („Scena 12 | …”, „Postacie: …”) to metadane, nie treść.

| element | węzeł / krawędź | atrybuty |
|---|---|---|
| kwestia | `kwestia:<scena>:<poz>` | `etykieta` (jak w scenariuszu), `tekst`, `scena`, `poz` |
| opis akcji | `akcja:<scena>:<poz>` | `tekst`, `scena`, `poz` |
| tekst sceny | atrybut `tekst` węzła `scena:` | cała treść bez nagłówka |
| przynależność | `fragment –W_SCENIE→ scena` | – |
| kto mówi | `postac –MOWI→ kwestia` | po scaleniu wariantów imion (`characters.py`) |
| kolejność | `fragment –NASTEPNY→ fragment` | tylko w obrębie sceny (sceny łączy `NASTEPNA`) |

`poz` to wspólna numeracja kwestii i akcji w scenie (od 0). Kwestia „WSZYSCY” albo „TŁUM” ma tylko
etykietę, bez krawędzi `MOWI` – tak jak `MOWI_W` w etapie 1. `MOWI_W` (postać → scena, z liczbą
kwestii) zostaje bez zmian; `MOWI` schodzi poziom niżej, do konkretnej wypowiedzi.

**Wynik.** 881 kwestii, 460 opisów akcji, 1341 krawędzi `W_SCENIE`, 879 `MOWI`, 1201
`NASTEPNY`. Odtworzenie tekstu z węzłów (`graph_text.scene_text`) zgadza się z chunkiem
w 140/140 scenach – sprawdza to `rag graph --sprawdz`. Graf buduje się dalej w < 1 s.

**Zapytania.** `rag graph --scena 42` – tekst sceny złożony z węzłów grafu; `rag graph --kwestie
FILIP` – kwestie postaci w kolejności fabuły, z `--przedmiot kominiarka` albo `--miejsce KOŚCIÓŁ`
tylko w scenach z przedmiotem / w miejscu (połączenie encji z etapu 2 z treścią: 14 kwestii Filipa
w scenach z kominiarką). W kodzie: `character_lines(g, name, scenes)`.

**Wpływ na odpowiedzi.** Brak – treść w węzłach to ten sam tekst, który retrieval bierze
z Qdranta, a `graph_answers` dopasowuje pytanie tylko do postaci i przedmiotów (plany odpowiedzi
na 160 pytaniach identyczne z grafem bez treści, więc E8 obowiązuje). Treść w grafie to podstawa
dla następnego kroku: zdarzeń z relacjami (kto, co, komu, czym, dlaczego) przypiętych do
fragmentów, i retrievalu po grafie (wyszukanie fragmentu → przejście krawędziami do scen i encji).

## Zdarzenia z relacjami (`events.py`, GraphRAG etap 5)

Etapy 1–4 mówią, kto i co jest w scenie i co dokładnie jest powiedziane, ale nie – co się dzieje.
Etap 5 dokłada zdarzenia: jedno zdanie o akcji fabuły z rolami postaci, przedmiotami, fragmentami
tekstu, z których wynika, i związkami przyczynowymi (też między odległymi scenami). To odpowiednik
łańcuchów narracyjnych (Chambers i Jurafsky 2008) i par encja–relacja z GraphRAG (Edge i in. 2024).

**Skąd dane.** Plik `graph/zdarzenia_sceny.jsonl` (poza `data/`, jak adnotacja etapu 2) to
adnotacja zrobiona przez Claude (Opus 5.5) przy czytaniu wszystkich scen z numerami fragmentów
(`graph_text.py`), w 7 partiach po ~20 scen, każda sprawdzona `rag graph --sprawdz` – jak etap 2,
bez qwen i bez skryptu z LLM. Jeden wiersz na zdarzenie:

```json
{"id": "13A.3", "scena": "13A", "opis": "Filip chce przerwać wyzwanie, ale Gucci i Kurczak go
 powstrzymują…", "kto": ["FILIP", "GUCCI", "KURCZAK"], "komu": ["BŁAŻEJEK"],
 "przedmioty": ["telefon"], "fragmenty": [9, 10, 11, 12, 13, 14, 15, 16, 17],
 "dlaczego": "Gucci boi się, że jedna wpadka i Filipa wyrzucą ze szkoły",
 "przyczyny": ["12.2", "13A.1"]}
```

| pole | znaczenie | reguła |
|---|---|---|
| `kto` | postacie, które działają | nazwy kanoniczne (`characters.py`), obecne w scenie |
| `komu` | kogo zdarzenie dotyczy | może być postać tylko wspomniana (ojciec okradziony z papierosów) |
| `przedmioty` | czym / czego dotyczy | nazwy z adnotacji etapu 2, synonimy scala `canonical_item` |
| `fragmenty` | skąd to wiemy | `poz` kwestii i akcji sceny – krawędzie `OPISUJE` |
| `dlaczego` | powód | tylko gdy tekst go podaje (cytat albo parafraza), bez domysłów |
| `przyczyny` | bez czego by się nie wydarzyło | wcześniejsze zdarzenia (kontrola pilnuje kolejności fabuły) |

Węzły `zdarzenie:<id>`; krawędzie `postac –ROBI→ zdarzenie`, `zdarzenie –DOTYCZY→ postac |
przedmiot`, `zdarzenie –W_SCENIE→ scena`, `zdarzenie –OPISUJE→ kwestia | akcja`, `zdarzenie
–POWODUJE→ zdarzenie`.

**Kontrola** (`rag graph --sprawdz`, `events.check_events`). Błędy: nieznana scena, zły format
id, powtórzone id, pusty opis albo `kto`, brak `fragmenty` albo fragment spoza sceny, nazwa
niekanoniczna, przyczyna nieznana albo nie wcześniej w fabule. Do przejrzenia: działa postać
nieobecna w scenie, `komu` spoza adnotacji sceny, przedmiot spoza adnotacji sceny, ta sama postać
w `kto` i `komu`. Wynik: 0 błędów, 1 do przejrzenia – 24.2 (Gucci pisze SMS-a, więc działa,
choć nie ma go w scenie; poprawne).

**Wynik.** 216 zdarzeń w 137 scenach (bez zdarzeń tylko sceny „brak opisu”: 95A, 103A, 117A),
418 krawędzi `ROBI`, 549 `DOTYCZY`, 1350 `OPISUJE`, 204 `POWODUJE`; `dlaczego` w 30 zdarzeniach,
51 zdarzeń bez przyczyny (początki wątków). Najdłuższy łańcuch przyczyn ma 59 ogniw – od
przegranej na zawodach (s1) do zakończenia (s122). Najczęstsze przedmioty w zdarzeniach:
pieniądze (26), koperta (14), telefon (13), konfesjonał i kominiarka (11); najaktywniejsze postacie:
FILIP (143), GUCCI (79), KURCZAK (61), MAŁY KURCZAK (54).

**Zapytania.** `rag graph --zdarzenia FILIP` albo `--zdarzenia kominiarka` – zdarzenia postaci
(robi albo dotyczy jej) / przedmiotu w kolejności fabuły; `rag graph --zdarzenia --scena 102` –
zdarzenia sceny; `rag graph --przyczyny 79.1` – cały łańcuch przyczyn zdarzenia (np. umorzenie
opłat przez kurię ← szantaż Rekolekcjonisty ← przesłuchanie ← … ← zbiórka w s19). W kodzie:
`events_of(g, węzeł)`, `causes(g, id)`.

**Wpływ na odpowiedzi.** Na razie brak: `graph_answers` dopasowuje pytania tylko do postaci
i przedmiotów (plany na 160 pytaniach bez zmian, E8 obowiązuje). Zdarzenia to dane pod retrieval
po grafie – wyszukanie zdarzeń pasujących do pytania (embedding / BM25 na `opis`), przejście
`OPISUJE` / `W_SCENIE` do tekstu i `POWODUJE` do przyczyn dla pytań „dlaczego”.

## Retrieval po zdarzeniach (`event_search.py`, `GRAPH_EVENTS=fuse`, GraphRAG etap 6)

Opisy zdarzeń są pisane językiem streszczenia („Mały Kurczak wyjmuje klucze z kurtki
Proboszcza…”), a scenariusz – dialogiem i didaskaliami. Pytanie bywa bliżej opisu zdarzenia niż
tekstu sceny, więc zdarzenia mogą podsunąć sceny, których retrieval po chunkach nie znalazł.

| krok | co robi |
|---|---|
| 1. indeks zdarzeń | embedding (`embed_documents`, ten sam model co chunki) tekstu zdarzenia: `opis` + `Powód: dlaczego`; liczony raz na proces (216 tekstów, kilka sekund) |
| 2. zdarzenia do pytania | cosinus z embeddingiem pytania (tym samym, którego używa Qdrant) → `EVENT_TOP` najlepszych |
| 3. „dlaczego / czemu / po co” | do każdego zdarzenia dochodzą jego bezpośrednie przyczyny (`POWODUJE`) |
| 4. sceny | sceny zdarzeń (`scena`), bez powtórzeń, w kolejności zdarzeń; chunki z Qdranta (`scene_count.all_scenes`) |
| 5. fuzja | z `RERANK=cross`: chunki scen ze zdarzeń dopisane do 20 kandydatów, top-k wybiera cross-encoder (przypięte sceny jak zwykle pierwsze); bez rerankingu: RRF obu rankingów (`Hit.score` = score RRF) |

Chunk dołączony ze zdarzenia ma w metadanych `zdarzenie` (id), żeby było widać, skąd przyszedł.
Każdy kandydat, którego scena ma dopasowane zdarzenie (także chunk, który był już w puli
z Qdranta), dostaje w metadanych `zdarzenia` – listę id tych zdarzeń.

**Opis zdarzenia dla cross-encodera** (`EVENT_RERANK=off|prefix`, domyślnie `off`, wymaga
`GRAPH_EVENTS=fuse` i `RERANK=cross`). Cross-encoder ocenia parę pytanie + tekst sceny, więc
sam nie wie, dlaczego scena trafiła do kandydatów. Z `prefix` dostaje przed tekstem sceny opisy
jej dopasowanych zdarzeń (`event_search.rerank_text`):

```
Zdarzenie: Mały Kurczak wyjmuje klucze z kurtki Proboszcza… Powód: …

Scena 27 | WN. KOŚCIÓŁ – ZAKRYSTIA | DZIEŃ …
```

Opis idzie na początek, bo para jest obcinana do 512 tokenów (`rerank.py`) i koniec długiej sceny
by przepadł. To zmienia tylko scoring: `Hit.text`, kontekst modelu i cytowania zostają bez zmian.
Ustawienia: `GRAPH_EVENTS=off|fuse` (domyślnie `off`), `EVENT_TOP` (domyślnie 5). Przy
`QUERY_REWRITE=hyde` zdarzenia są pomijane (wektor zapytania to wtedy embedding dokumentu).
Retrieval z `fuse` działa wszędzie, gdzie `retrieve.py` – w `rag ask`, ewaluacji, agencie
(`search_docs`) i podpytaniach `SPLIT_QUESTIONS`.

**Pomiar samego retrievalu** (dev, 120 pytań, hybrid + pin + cross, bez LLM;
[zestawienie R16–R18](zestawienie.md#1-retrieval-bez-generacji)):

| wariant | R@1 | R@3 | R@5 | MRR | lepiej / gorzej (R@5) |
|---|---|---|---|---|---|
| bez zdarzeń (R16) | 0.516 | 0.718 | 0.787 | 0.916 | – |
| `EVENT_TOP=5` (R17) | 0.513 | 0.719 | 0.790 | 0.919 | 2 / 0 |
| `EVENT_TOP=10` (R18) | 0.515 | 0.726 | 0.797 | 0.933 | 5 / 2 |
| `EVENT_TOP=10` + `EVENT_RERANK=prefix` (R19) | 0.518 | 0.732 | 0.813 | 0.938 | 7 / 5 względem R18 |

Zysk jest mały: sceny ze zdarzeń zwykle już są wśród 20 kandydatów z Qdranta (hybrid z BM25 dobrze
łapie nazwy przedmiotów i imiona), a nowe kandydatki muszą jeszcze wygrać u cross-encodera, który
widzi tylko pytanie i tekst sceny, nie opis zdarzenia. Pomogło w `ciaglosc_przedmiotu` i
`kilka_zrodel` – pytania o przebieg, gdzie trafna scena nie zawiera słów z pytania.
Opis zdarzenia dla cross-encodera (`EVENT_RERANK=prefix`, R19) dokłada R@5 +0.016 – reranker
wie już, czemu scena trafiła do kandydatów („Gucci wyjmuje pieniądze z sejfu” pasuje do opisu
zdarzenia, a w tekście sceny 33 to tylko didaskalia). Straty są głównie w pytaniach liczących,
na które w pełnym pipeline odpowiada kod.
Z generacją (E9_zdrr, [zestawienie G19](zestawienie.md#2-generacja-pełny-pipeline)) zysk znika:
refusal_ok 0.942 → 0.925, `list_f1` 0.734 → 0.655, citation_hit bez zmian – większość różnic to
pytania z prawie tym samym retrievalem (zmienność modelu) i q081 (lista bez numerów scen).
Dlatego `EVENT_RERANK` zostaje domyślnie `off` i poza E9.

Pełny pomiar z generacją **E9** = E8 + `GRAPH_EVENTS=fuse` `EVENT_TOP=10` (dev, 2026-12-30,
`eval/baseline/E9.*`, [zestawienie G18](zestawienie.md#2-generacja-pełny-pipeline)): refusal_ok
0.933 → 0.942, false_refusal 0.076 → 0.067, citation_hit 0.876 → 0.905, `cited_recall`
0.751 → 0.784, `list_f1` 0.747 → 0.734. Lepszy retrieval przekłada się głównie na mniej
fałszywych odmów i trafniejsze cytaty; ceną jest czas (36 → 50 s/pytanie), bo cross-encoder ocenia
do 30 kandydatów w każdym retrievalu, również w podpytaniach `SPLIT_QUESTIONS`.

Na zbiorze test (`eval/baseline/E9_test.*`, jednorazowo) retrieval zyskuje więcej niż na dev
(R@5 0.807 → 0.834 względem E8_test), ale metryki odpowiedzi prawie się nie zmieniają: refusal_ok,
citation_hit i `count_ok` jak w E8_test, `list_f1` 0.615 → 0.648, `cited_recall` 0.649 → 0.630.

## Odpowiedzi z grafu (`graph_answers`, `GRAPH_ANSWERS=lists|expand`, GraphRAG etap 3)

Pytania „w których / w ilu scenach jest X” (postać albo przedmiot) mają w grafie gotową
odpowiedź: krawędzie z etapów 1–2 obejmują wszystkie sceny, a retrieval top-k widzi kilka
(`LIST_MODE=per_scene` ocenia tylko `LIST_CANDIDATES` kandydatów). `GRAPH_ANSWERS` (domyślnie `off`)
działa przed `LIST_MODE` i po `SCENE_COUNT` (nagłówki), tylko bez `filters` (`rag ask --filter`):

| tryb | pytania | odpowiedź | `RagResult.mode` |
|---|---|---|---|
| `lists` | „W których scenach / W ilu scenach / Ile scen … X?”, „W której scenie X pojawia się pierwszy / ostatni raz?” – dokładnie jedna encja, każde inne słowo zrozumiane | lista i liczba scen z grafu składane przez kod, bez retrievalu i LLM; pierwsza linia jak w `per_scene` (czytają ją `count_ok` i `list_f1`) | `graph` |
| `expand` | to co `lists` oraz pytania o przebieg: „Prześledź…”, „historia…”, „w których scenach … i co / kto …”, „po raz pierwszy” | sceny z grafu (najwyżej `MAX_CONTEXT_SCENES` = 12, w kolejności fabuły, wszystkie części długich scen) zamiast retrievalu; odpowiada model | `graph+<tryb>` |

Krawędzie: przedmiot – `POJAWIA_SIE_W`; postać w liście – `MOWI_W` + `OBECNA_W` („jest w scenie”,
także bez kwestii), przy „mówi” tylko `MOWI_W`; postać w kontekście – także `WSPOMNIANA_W`
(przebieg wątku obejmuje sceny, w których o niej mowa). W kontekście z kilkoma przedmiotami
(„wino lub butelka wina”) – suma scen; postacie obok przedmiotu („klucze Proboszcza”) to
właściciele, nie osobny warunek.

**Rozpoznanie encji** (`match_entities`): słowo pytania pasuje do słowa nazwy, gdy ma wspólny
początek co najmniej rdzenia (`entities.stem`), najwyżej bez 3 ostatnich liter nazwy i nie krótszy
niż 4 litery („kominiarki” ~ kominiarka, „pimpka” ~ PIMPEK, ale „notatkę” ≠ notes); słowa z listy
`_FILLER` („pojawia”, „scenach”) nigdy nie są nazwą. Warianty z tabel (`ALIASES`, `ITEM_ALIASES`)
też się liczą. Przy nakładaniu wygrywa nazwa dłuższa („Ojca Dominiki” → OJCIEC DOMINIKI, nie
DOMINIKA), potem dokładniejsza („kamerki” → kamerka, nie kamera). Encja po „z” za inną encją to
jej opis („koperta z pieniędzmi” → koperta). Treść nawiasów jest pomijana („(w dowolnej formie
wyrazu)”).

**Kiedy nie** (zwykła ścieżka, jak w `scene_count.py` – lepiej nie odpowiedzieć z grafu, niż
odpowiedzieć na inne pytanie): w pytaniu-liście zostaje słowo spoza `_FILLER` (q052: „ministranci
puszczają muzykę z głośnika JBL” – warunku „puszczają muzykę” graf nie zna), kilka postaci naraz
(q097: „Filip i Dominika rozmawiają”), pytanie o jedną scenę bez „pierwszy / ostatni raz”
(fakty obsługuje retrieval), więcej niż 12 scen w kontekście (q079: koszyk + pieniądze).

**Które pytania dev obejmuje** (sprawdzone bez LLM, `plan_answer` na `eval/pytania.jsonl`):
listy – q031, q051, q055, q067, q068, q069 (wszystkie zgodne ze złotym zbiorem); kontekst
(`expand`) – q040, q041, q052, q053, q054, q076, q077, q078, q081, q082, q083, q087. Ryzyko:
q087 („czyta lub cytuje Pismo Święte”) dostaje sceny z biblią jako przedmiotem, a cytaty są też
w scenach bez niej (60, 75A, 84, 86).

**Pomiar częściowy** (2026-12-29, ustawienia E7 + `GRAPH_ANSWERS`, 18 pytań dev z listy wyżej,
`--ids`; pliki `eval/baseline/graf_lists_18.*` i `graf_expand_18.*`; E7 na tych samych pytaniach):

| na 18 pytaniach | E7 | `lists` | `expand` |
|---|---|---|---|
| refusal_ok | 0.944 | 0.889 | 0.944 |
| citation_hit | 0.889 | 0.889 | 0.944 |
| cited_recall | 0.602 | 0.690 | 0.759 |
| `count_ok` (3 pytania) | 0.333 | **1.000** | **1.000** |
| `list_f1` (7 pytań) | 0.742 | **0.814** | 0.677 |
| średni czas [s] | 54.9 | 30.4 | 10.8 |

Część różnic to zmienność modelu: q041, q076 i q087 w `lists` idą tą samą ścieżką co w E7,
a zmieniły wynik (q041 – odmowa, stąd refusal_ok 0.889). Dlatego liczą się pytania, które
naprawdę przeszły przez graf:

- **`lists`, 6 list z kodu – same poprawy:** q068 (koperta) i q069 (kamerka) `count_ok` źle →
  dobrze, q031 (Błażejek) `list_f1` 0.667 → 1.0, q055 (ostatnia kominiarka) cytuje właściwą scenę
  87; q051 i q067 dobre jak w E7. Bez LLM – poniżej sekundy na pytanie.
- **`expand`, 12 pytań z kontekstem z grafu – wynik mieszany (3 lepiej, 3 gorzej):** lepiej
  q053 (stuła: odmowa → odpowiedź), q040 (Hejterka, `list_f1` 0.571 → 0.667), q087 (0.4 → 0.5);
  gorzej q081 (`list_f1` 0.889 → 0.0 – z 11 scen model wypisał napisy z samymi znacznikami [n],
  bez numerów scen, i doliczył zdania mówione), q041 (odmowa: s90 z ciastem w kontekście, „nic
  nie dzieje się na basenie”; w `lists` też odmowa, więc częściowo zmienność), q076 (10 scen
  streszczone zakresami „w scenach 43–65”). Kontekst z grafu jest kompletny, ale 4b źle układa
  10–11 scen naraz.

Decyzja: `GRAPH_ANSWERS=lists` do wersji E8 (E7 + `lists`, pełny pomiar na dev); `expand` zostaje
eksperymentem – do poprawy (fuzja z rankingiem Qdranta zamiast zastąpienia, numery scen
w odpowiedzi, mniejszy limit scen).

Pełny dev (**E8** = E7 + `GRAPH_ANSWERS=lists`, 2026-12-29, `eval/baseline/E8.*`): graf odpowiada
na 6 pytań, pozostałe idą jak w E7. `count_ok` 0.85 → 0.95, `list_f1` 0.725 → 0.747,
citation_hit 0.867 → 0.876, `cited_recall` 0.728 → 0.751; refusal_ok, false_refusal, R@5 i MRR bez
zmian. Jedyne pogorszenie (q076) jest na ścieżce bez grafu. Zestawienie: wiersz G17
w [zestawieniu](zestawienie.md).
Na zbiorze test (`eval/baseline/E8_test.*`) wynik jest identyczny z `E7_test`: graf odpowiada
tylko na q149, a pozostałe pytania o listy mają warunek spoza grafu (treść sceny) albo określenie
przedmiotu spoza `_FILLER` (q150 „radiowóz policji”, q153 „kamerka do nagrywania spowiedzi”).

## Testy

Bez PDF-a, sieci i Qdranta (`make test`):

- [tests/test_screenplay.py](../tests/test_screenplay.py) – nagłówki (`117*`, `117**`,
  odrzucanie linii, które nie są nagłówkami), rozbicie nagłówka, akapity i dialogi, grupowanie
  w sceny (odtworzona strona 114), sceny usunięte, dzielenie długich scen, postacie (dopiski,
  `/`, literówki, `CUT TO:`; linia `Postacie:` w tekście i w każdej części długiej sceny).
- [tests/test_prepared.py](../tests/test_prepared.py) – `source_ids`, payload i etykiety,
  stabilność id.
- [tests/test_prepare_data.py](../tests/test_prepare_data.py) – audyt danych osobowych
  `prepare_data.py` (każdy wzorzec, metadane, brak fałszywych alarmów na typowym tekście
  scenariusza), `chunks.jsonl` + `raport.txt`, kod wyjścia 1 przy trafieniach (parsowanie PDF
  zastąpione atrapą).
- [tests/test_ingest.py](../tests/test_ingest.py) – z katalogu brane są tylko pliki
  `.jsonl`, tekst sceny zostaje bez zmian; ingest do Qdranta `:memory:` (payload sceny, ponowny ingest bez duplikatów).

Wyszukiwanie (Qdrant `:memory:`, atrapy embeddingów, LLM i cross-encodera):

- [tests/test_query_parse.py](../tests/test_query_parse.py) – numery scen z pytania (zakresy,
  `13A`, `117*`), rozwijanie sekwencji.
- [tests/test_scenes.py](../tests/test_scenes.py) – `SCENE_FILTER=off|pin|only`.
- [tests/test_hybrid.py](../tests/test_hybrid.py) – tokenizacja BM25, hybrid + RRF.
- [tests/test_rerank.py](../tests/test_rerank.py) – kolejność po rerankingu, przypięte sceny,
  kandydaci.
- [tests/test_query_rewrite.py](../tests/test_query_rewrite.py) – `rewrite`/`hyde`, fallback na
  oryginał, cache, filtr scen z oryginalnego pytania.
- [tests/test_filters.py](../tests/test_filters.py) – składnia `--filter`, warunki Qdranta,
  filtr w retrievalu i w narzędziu agenta.
- [tests/test_agent.py](../tests/test_agent.py) – pętla agenta, limit kroków, schemat narzędzi,
  `rag eval --agent` na atrapie modelu.
- [tests/test_scene_tools.py](../tests/test_scene_tools.py) – `get_scene` (117 → 117*, 117**),
  `find_scenes` (fraza dokładnie i po rdzeniach, sekcja „dodatkowo”, warunki metadanych).
- [tests/test_scene_list.py](../tests/test_scene_list.py) – `LIST_MODE`: wykrywanie pytań, składanie
  odpowiedzi czytelnej dla `count_ok` / `list_f1`, powrót do zwykłej ścieżki.
- [tests/test_generation_options.py](../tests/test_generation_options.py) – `CONTEXT_ORDER`
  (kolejność i cytowania), `REFUSAL_RETRY` (próg, przyjęcie / odrzucenie drugiej próby),
  `SPLIT_QUESTIONS` (wykrywanie, łączenie wyników, oryginalne pytanie w prompcie, powrót do
  zwykłej ścieżki), `AGENT_HINTS`, opis eksperymentu i `--ids`.
- [tests/test_llm.py](../tests/test_llm.py) – konfiguracja modeli LangChain, instrukcja zapytania.

## Ograniczenia

- **Progi wcięć i warunki nagłówka są dopasowane do tego PDF-a** (stałe na początku
  `screenplay.py`). Inny eksport scenariusza może wymagać ich korekty – sprawdź rozkład `x0`
  linii i raport.
- **Postacie = tylko mówiące.** Postać obecna, ale bez kwestii (np. Proboszcz w scenie 117)
  nie trafia na listę; postać mówiąca przez telefon (`OJCIEC DOMINIKI FACETIME`) – trafia,
  choć nie jest na miejscu akcji.
- **Imiona nie są scalane między wariantami**: `PROBOSZCZ` / `KSIĄDZ PROBOSZCZ`,
  `REKOLEKCJONISTA` / `KSIĄDZ REKOLEKCJONISTA`, `MATKA` / `MATKA FILIPA` to osobne wpisy –
  czy to te same osoby, wymaga decyzji (patrz notatki).
- Metadane (`scena`, `obiekt`, `pora`, `wn_pl`, `postacie`, `strona`) są używane w filtrze scen
  (`SCENE_FILTER`) i w filtrze metadanych (`rag ask --filter`, parametr `postac` agenta) –
  [opis](#filtr-metadanych---filter); w rankingu (dense, BM25) liczy się tylko tekst chunka,
  w którym są nagłówek sceny i linia `Postacie:`.
- Przypisy autora `*(kwestia do rozstrzygnięcia…)` i `QUICK CUT:` zostają w tekście.
