# Podsumowanie etapu: RAG na chunkach scen (E1–E7)

Zamknięcie pierwszej części projektu „Ministranci”, w której scenariusz jest reprezentowany jako
zbiór chunków (1 scena = 1 chunk) w Qdrancie. Dokument zbiera w jednym miejscu: co zmienialiśmy,
dlaczego, jak każda zmiana wpłynęła na wynik i jakie wnioski z tego płyną. Stan na 2026-12-29;
od tej chwili na tej reprezentacji nie robimy nowych przebiegów, a dalszy rozwój to graf
([GraphRAG](TODO.md#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9)). **Po etapie
GraphRAG wersją końcową całego systemu jest E9** = E7 + listy scen z grafu + sceny zdarzeń
w retrievalu ([schemat](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa),
[zestawienie](zestawienie.md#podsumowanie)); ten dokument opisuje stan do E7.

Szczegóły, do których odsyłamy: tabele wszystkich pomiarów – [zestawienie.md](zestawienie.md),
omówienia pojedynczych pomiarów z przykładami pytań – [zloty_zbior.md](zloty_zbior.md), metryki
i zasady ewaluacji – [ewaluacja.md](ewaluacja.md), schematy wersji – [schematy.md](schematy.md),
działanie modułów – [przeplyw_danych.md](przeplyw_danych.md).

## 1. Wynik w skrócie

**Wersja końcowa etapu chunków: E7** = hybrid search (dense + BM25) + filtr scen `pin` + reranking
cross-encoderem + prompt `premise` + liczenie scen w kodzie (`SCENE_COUNT=meta`) + osobne pytanie
do każdej sceny przy listach (`LIST_MODE=per_scene`) + rozbijanie pytań dwuczęściowych
(`SPLIT_QUESTIONS=llm`). LLM `qwen3.5:4b-mlx`, embeddingi `qwen3-embedding:0.6b`, top-k = 5.

| metryka | E1 dev | **E7 dev** | E1 test | **E7 test** |
|---|---|---|---|---|
| recall@5 | 0.569 | **0.787** | 0.694 | **0.807** |
| MRR | 0.683 | **0.916** | 0.746 | **0.882** |
| refusal_ok | 0.792 | **0.933** | 0.825 | **0.875** |
| false_refusal ↓ | 0.238 | **0.076** | 0.194 | **0.139** |
| correct_refusal | **1.00** | **1.00** | **1.00** | **1.00** |
| citation_hit | 0.676 | **0.867** | 0.722 | **0.806** |
| cited_recall | 0.463 | **0.728** | 0.537 | **0.649** |
| list_f1 | 0.486 | **0.725** | 0.316 | **0.615** |
| count_ok | 0.10 | **0.85** | 0.00 | **0.67** |
| s/pytanie | **8.4** | 36.4 | **9.6** | 36.4 |

E1 to starter na scenach (`E1mlx`: ten sam model `4b-mlx`, domyślne ustawienia). Dev = 120 pytań
do strojenia, test = 40 pytań zamrożonych 2026-12-01, uruchamianych tylko dla gotowych wersji.
1 pytanie = 0.8 p.p. na dev i 2.5 p.p. na teście – różnice poniżej ~0.02 ogółem traktujemy jako
szum.

Wszystkie metryki odpowiedzi poprawiły się na obu zbiorach, a poprawne odmowy (pytania bez
odpowiedzi w scenariuszu) zostały na 1.00 – system nie zaczął zmyślać. Ceną jest czas: ~4× więcej
na pytanie, głównie przez reranking na CPU i dodatkowe wywołania LLM przy listach.

## 2. Reprezentacja danych: dlaczego 1 scena = 1 chunk

Scenariusz (PDF, 146 scen, po audycie 140 chunków) dzielimy na sceny w `prepare_data.py`
(`screenplay.py`), a nie ogólnym chunkingiem startera. Argumenty:

- **Scena to naturalna jednostka znaczenia i cytowania**: ma numer, miejsce, porę dnia i postacie;
  złoty zbiór odwołuje się do scen (`scenariusz#s12`), więc trafność retrievalu liczymy wprost.
- **Metadane sceny w payloadzie** (`scena`, `obiekt`, `wn_pl`, `pora`, `strona`, `postacie`)
  umożliwiły trzy techniki niedostępne przy chunkach o stałej długości: filtr scen po numerze,
  liczenie scen po nagłówkach w kodzie i filtr postaci.
- **Nagłówek i lista postaci w tekście chunka** – embedding i BM25 „widzą” miejsce i osoby.

Koszt tej decyzji widać w otwartych problemach (punkt 6): długość scen różni się ~20× (mediana 98
słów, max 752), a odpowiedź na wiele pytań jest rozłożona na 5–15 scen, z których top-k = 5
podaje modelowi tylko część.

## 3. Zmiany przyjęte – argumentacja i wpływ

Kolejność jak w rozwoju systemu. „Δ” to zmiana względem poprzedniej wersji na dev, chyba że
podano inaczej.

| wersja | zmiana | problem, który rozwiązuje | wpływ (dev) | wpływ (test) |
|---|---|---|---|---|
| E3 | **hybrid search** (dense + BM25, fuzja RRF w Qdrancie) | embedding całej sceny rozmywa konkretne słowa (przedmioty, imiona, „BAZA”) | R@5 +0.10 (vector → hybrid), razem z `pin` 0.569 → 0.703; `ciaglosc_przedmiotu` +0.16, `agregacja_liczenie` +0.17 | R@5 +0.11 (E1 → E5) |
| E3 | **filtr scen `pin`** (numer sceny z pytania → scena na początku) | pytania o konkretną scenę | R@5 +0.03 bez rerankingu, po rerankingu ~0 (1 pytanie) | – |
| E4 | **reranking** cross-encoderem (`bge-reranker-v2-m3`, 20 kandydatów) | trafna scena wśród kandydatów, ale na 4.–5. miejscu | R@5 0.703 → 0.787, MRR 0.822 → 0.911; false_refusal 0.162 → 0.114, `list_f1` +0.20 | utrzymany (R@5 0.807) |
| E5 | **prompt `premise`** (sprostuj błędne założenie pytania) | zmyślenia przy fałszywej przesłance i pytaniach bez odpowiedzi | refusal_ok 0.883 → 0.917, correct_refusal 0.87 → 1.00 | **~0**: refusal_ok E1 = E5 = 0.825 |
| E6 | **liczenie scen w kodzie** (`SCENE_COUNT=meta`) | „ile scen dzieje się w nocy / w kościele” – odpowiedź w metadanych wszystkich 140 scen, nie w top-5 | `count_ok` 0.10 → 0.80 (16 pytań policzonych przez kod, wszystkie poprawnie) | 0 – w teście brak pytań o nagłówki |
| E7 | **osobne pytanie do każdej sceny** (`LIST_MODE=per_scene`) | model 4b pomija sceny przy listach i liczeniu po treści (q151: miał 5 scen, wymienił 3) | `count_ok` 0.80 → 0.85, `list_f1` 0.709 → 0.725 | `count_ok` 0.33 → 0.67, q150–q152 poprawnie |
| E7 | **rozbijanie pytań dwuczęściowych** (`SPLIT_QUESTIONS=llm`) | model odpowiada na jedną część albo odmawia, gdy kontekst pokrywa jedną część | na 22 pytaniach: false_refusal 0.091 → 0.045, citation_hit 0.818 → 0.909 | q136 odmowa → poprawna odpowiedź |

Argumenty za każdą przyjętą zmianą:

1. **Hybrid i reranking** dają razem +0.22 R@5 i +0.23 MRR na dev, +0.11 / +0.14 na teście.
   Uzupełniają się: BM25 poprawia **pulę kandydatów**, cross-encoder **kolejność** w puli.
   Ablacja E5 bez jednego składnika: bez rerankingu `list_f1` −0.20 i false_refusal +0.07, bez
   hybrid `list_f1` −0.17 i powrót zmyśleń (correct_refusal 1.00 → 0.87). To jedyne zmiany,
   których zysk w retrievalu w pełni przeniósł się na test.
2. **Filtr `pin`** zostaje mimo efektu w granicach szumu: jest darmowy (bez wywołań modelu)
   i nie odcina reszty sceny, w przeciwieństwie do `only`.
3. **Prompt `premise`** zostaje, choć na teście nie pomógł: na dev naprawia 5 pytań (dwa bez
   odpowiedzi, trzy z fałszywą przesłanką) i nie pogarsza żadnej metryki – jako jedyny z pięciu
   wariantów promptu.
4. **Liczenie w kodzie** zastępuje LLM tam, gdzie odpowiedź jest strukturalna: liczba scen
   o danym nagłówku wymaga przejrzenia wszystkich scen, czego retrieval top-k z definicji nie
   robi. Kod nie rozumie słowa w pytaniu → pytanie wraca do zwykłej ścieżki, więc reguła nie
   psuje innych pytań.
5. **Osobne pytanie do każdej sceny i rozbijanie pytań** zmieniają, **ile model czyta naraz**:
   jedną scenę z krótkim pytaniem TAK/NIE albo kontekst zebrany osobno dla każdej części pytania.
   Model 4b dobrze odpowiada z jednej sceny (`fakt_jedna_scena` 0.95–1.00), a myli się, gdy musi
   zebrać informację z pięciu. To **pierwsza zmiana generacji, której zysk potwierdził się na
   teście** – i to silniej niż na dev (`count_ok` +0.33 zamiast +0.05), bo w teście wszystkie
   pytania o liczbę dotyczą treści scen.

## 4. Zmiany odrzucone – i dlaczego

| zmiana | wynik | powód odrzucenia |
|---|---|---|
| query rewriting `rewrite` / HyDE | R@5 −0.02 / ~0 z rerankingiem | pytania złotego zbioru są precyzyjne; przepisanie gubi słowa kluczowe, HyDE przejmuje fałszywą przesłankę; +1 wywołanie LLM |
| reranker `jina-reranker-v2` zamiast `bge` | R@5 0.787 → 0.772, MRR −0.05 | gorszy na polskim tekście |
| filtr `only` zamiast `pin` | identyczny wynik | odcina pozostałe sceny w pytaniach o kilka scen |
| prompty `strict`, `detail`, `partial`, `notes` | false_refusal 0.16 → 0.20–0.29; `notes`: fałszywe odmowy 10 → 24 | zasady „nie podawaj szczegółów spoza kontekstu” każą małemu modelowi odmawiać przy niepełnym kontekście |
| większy LLM `qwen3.5:9b` | cytowania lepsze, `list_f1` gorsze (0.389), 4× wolniej | koszt nieproporcjonalny do zysku na laptopie 8–16 GB |
| agent z narzędziami (`search_docs`, `get_scene`, `find_scenes`) | dev: refusal_ok 0.925 → 0.742, `count_ok` 0.80 → 0.40, `list_f1` 0.71 → 0.31; test: remis w ocenie ręcznej | model 4b kończy po ~1 wywołaniu narzędzia, odmawia po pustym wyniku `find_scenes`, na teście przyjmuje fałszywe przesłanki |
| podpowiedzi agenta (`AGENT_HINTS=on`) | `count_ok` +0.15, refusal_ok −0.01 (15 pytań lepiej, 13 gorzej) | przesuwa błędy między kategoriami; liczenie lepiej rozwiązuje potok E7 |
| druga próba po odmowie (`REFUSAL_RETRY=top`) | 1 z 9 fałszywych odmów naprawiona częściowo | w pozostałych odpowiedzi nie ma w kontekście – krótszy kontekst nie pomaga |
| kontekst w kolejności scen (`CONTEXT_ORDER=scene`) | mieszany: pytania „ostatni raz” lepiej, `list_f1` 0.71 → 0.57 | wstrzymane: najlepsza scena przestaje być na 1. miejscu kontekstu |

Zmiany pominięte przy zamknięciu etapu (bez przebiegów, decyzja 2026-12-29): większe
`LIST_CANDIDATES` (zysk w 2 pytaniach), odmiana słów w `find_scenes` (dotyczy tylko odrzuconego
agenta), few-shot dla fałszywej przesłanki (ryzyko fałszywych odmów jak przy promptach wyżej),
lepsze podpytania w `SPLIT_QUESTIONS` (8 podpytań z zaimkiem – retrieval i tak łączy je
z poprzednim), eksperymenty retrievalu wymagające ponownego ingestu (mniejsze chunki, inny model
embeddingów). Ich miejsce zajmuje graf, który atakuje te same problemy u źródła.

## 5. Wnioski

1. **Retrieval uogólnia się, strojenie promptu – nie.** Zyski z hybrid i rerankingu utrzymały
   się na teście (R@5 +0.11), a zysk promptu `premise` w odmowach (+0.13 na dev) zniknął (0 na
   teście). Reguły dobierane na pytaniach dev (prompt, heurystyka odmów) są dopasowane do dev;
   dlatego test uruchamialiśmy tylko dla gotowych wersji (E1, E5, E6, E7 i agent).
2. **Lepszy kontekst nie wystarcza małemu modelowi.** W ocenie ręcznej E1 i E5 mają na teście po
   20/40: błędów z braku sceny w kontekście jest mniej (11 → 6), ale przybywa błędów odczytu
   (8 → 10) i odmów mimo trafnej sceny (1 → 4). Pomaga dopiero zmiana zadania modelu (E7), nie
   dodatkowe zasady w prompcie.
3. **Co da się policzyć kodem, liczy kod.** Liczenie po metadanych (E6) i składanie listy z ocen
   pojedynczych scen (E7) podniosły `count_ok` z 0.10 do 0.85 na dev – czego nie dał ani lepszy
   ranking, ani większy model. LLM zostaje do oceny jednej sceny, kod do agregacji.
4. **Agent wymaga silniejszego modelu.** Przy 4b swoboda wyboru narzędzi szkodzi: agent wykonuje
   średnio 1.2–1.5 wywołania, ufa pierwszemu (często pustemu) wynikowi, a podpowiedzi tylko
   przesuwają błędy. Ten sam pomysł – krótki kontekst, jedna scena naraz – zadziałał w potoku
   sterowanym kodem (`per_scene`).
5. **Metryki automatyczne trzeba czytać razem z odpowiedziami.** Heurystyka odmów nie widzi
   przyjęcia fałszywej przesłanki (agent na teście: refusal_ok 0.975, ręcznie remis), a niskie
   refusal_ok w `falszywa_przeslanka` (0.20) wynika głównie z heurystyki – ręcznie ta kategoria
   ma 0.80. Każdą decyzję opieraliśmy na różnicach pytanie po pytaniu, nie tylko na średnich.
6. **Pomiar częściowy przyspiesza iteracje, ale decyzję podejmuje pełny przebieg.** Opcje
   działające na podzbiór pytań (rozbijanie: 22 pytania, druga próba: 24) mierzyliśmy przez
   `--ids`; opcje zmieniające każde pytanie (kolejność kontekstu) wymagają pełnego dev, a wersja
   końcowa – pełnego dev i testu.

## 6. Ograniczenia i problemy otwarte

- **Mała próba**: 120 + 40 pytań, kategorie po 5–30 pytań; wyniki kategorii na teście są
  orientacyjne. Ocena ręczna objęła E1_test, E5_test i E5 (dev); arkusze E6, E7 i E7_test czekają.
- **Jeden model generujący** (`qwen3.5:4b-mlx`) i jeden sprzęt; czasy zależą od obciążenia
  laptopa (część pomiarów na baterii lub przy pełnym swapie) i nie są porównywalne wprost.
- **Reguły dobrane na dev** (`SCENE_COUNT`, wykrywanie pytań list i pytań dwuczęściowych) – wynik
  dev jest optymistyczny; test to potwierdza tylko częściowo, bo nie ma w nim pytań o nagłówki.
- **Problemy, których nie rozwiązuje reprezentacja chunków** (ręcznie, E5 dev): śledzenie
  przedmiotu przez fabułę (0.20), pytania o kilka źródeł (0.27) i listy dłuższe niż liczba
  kandydatów (q068: 11 scen przy 10 kandydatach). Wspólna przyczyna: odpowiedź jest rozłożona
  na wiele scen, a retrieval podaje modelowi kilka chunków bez relacji między nimi.

## 7. Co dalej: graf zamiast samych chunków

Graf (sceny, postacie, miejsca, przedmioty i relacje między nimi) adresuje problemy z punktu 6
bez zwiększania kontekstu: pytania o liczbę i listy po treści rozwiązuje zapytanie do grafu (jak
`SCENE_COUNT=meta` dla nagłówków), a pytania o ciągłość dostają wszystkie powiązane sceny
w kolejności fabuły. Chunki scen zostają jako warstwa tekstu, do której graf odsyła. Plan:
[TODO](TODO.md#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9), schemat:
[schematy.md](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa). Punkt odniesienia dla
grafu: E7 na dev (`eval/baseline/E7.*`) i raz na teście (`eval/baseline/E7_test.*`).

## 8. Odtworzenie wyników

Wersja końcowa E7 w `.env` (domyślne wartości `.env.example` zostają jak w starterze):

```bash
RETRIEVAL=hybrid
SCENE_FILTER=pin
RERANK=cross
PROMPT=premise
SCENE_COUNT=meta
LIST_MODE=per_scene
SPLIT_QUESTIONS=llm
```

Pomiar: `make eval ARGS="--generate --split dev"` (~1,5–2 h na laptopie), porównanie z pomiarem
referencyjnym: `uv run python scripts/porownaj.py eval/baseline/E7.json <wynik.json>`.
Pomiary referencyjne wszystkich wersji leżą w `eval/baseline/` (lista:
[zestawienie.md](zestawienie.md#warunki-porównania)).
