# TODO – system RAG „Ministranci”

Lista zadań rozwojowych systemu. Uzasadnienia i wyniki: [notatki_dane.md](notatki_dane.md),
[notatki_testy.md](notatki_testy.md), opis przepływu danych: [przeplyw_danych.md](przeplyw_danych.md),
ewaluacja: [ewaluacja.md](ewaluacja.md) (jak mierzyć), [zloty_zbior.md](zloty_zbior.md) (zbiór i wyniki),
[zestawienie.md](zestawienie.md) (wszystkie pomiary i wkład składników),
[schematy.md](schematy.md) (schematy wersji E1–E9), [wersje.md](wersje.md) (krótki przegląd wersji i wyników), [podsumowanie_chunki.md](podsumowanie_chunki.md)
(zamknięcie etapu chunków: zmiany, wpływ, wnioski).

**Etap „RAG na chunkach scen” (E1–E7) jest zamknięty (2026-12-29)**, podsumowanie:
[podsumowanie_chunki.md](podsumowanie_chunki.md). **Etap GraphRAG (E8–E9) jest zamknięty
(2026-12-30)**: [GraphRAG](#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9).
**Rozwój systemu jest zakończony (2026-12-30), wersja końcowa: E9.** Otwarte punkty niżej to
pomysły na dalszą pracę, nie zaległości.

## Po zakończeniu rozwoju (przed Demo Day 2027-01-11)

- [x] Ocena `E9_test` i `agent_test` (2026-12-31): 21/40 i 20/40, E1_test i E5_test po 20/40 –
      [wersje.md](wersje.md#poprawność-odpowiedzi-na-teście-ocena-ręczna).
- [x] Sekcja „Ograniczenia” w [wersje.md](wersje.md#ograniczenia), uruchomienie wersji końcowej:
      [uruchomienie.md](uruchomienie.md), `.env.e9.example`.
- [ ] Powtórzyć `E9` (dev) z czystego commita (obecny pomiar ma `-dirty`), opisać `E7_test` (`-dirty`).
- [ ] PR wersji końcowej do `main`, usunięcie zbędnych gałęzi (`e6-agent`, `e6-agent-fix`,
      `agent-narzedzia`, `po-e5-rewrite-filtr-zestawienie` po scaleniu).
- [ ] Demo Day: slajdy (na bazie `wersje.md`), 3–4 pytania do pokazu sprawdzone pod kątem czasu.

## Stan obecny

- Źródło wiedzy: scenariusz (PDF) → 140 chunków (1 scena = 1 chunk, linia `Postacie:` w tekście
  i pole `postacie` w metadanych) → kolekcja `scenariusz_sceny` w Qdrancie.
- Retrieval: dense (`qwen3-embedding:0.6b`), top-k = 5; opcjonalnie hybrid dense + BM25
  (`RETRIEVAL=hybrid`), filtr po numerze sceny (`SCENE_FILTER`), reranking cross-encoderem
  (`RERANK=cross`), query rewriting (`QUERY_REWRITE=rewrite|hyde` – wynik negatywny) i filtr
  metadanych (`rag ask --filter`), sceny zdarzeń z grafu jako dodatkowi kandydaci
  (`GRAPH_EVENTS=fuse`). Najlepszy retrieval w wersji końcowej: hybrid + `pin` + zdarzenia
  (`EVENT_TOP=10`) + rerank (R@5 0.797, MRR 0.933 na dev; 0.834 / 0.884 na teście).
- Generacja: `qwen3.5:4b-mlx` przez LangChain (`llm.py`, structured output w `structured.py`),
  warianty promptu `PROMPT=base|detail|premise|partial|strict|notes`; pytania „ile scen…”
  o nagłówki może liczyć kod po metadanych (`SCENE_COUNT=meta`, `scene_count.py`), a pytania
  o listy scen – osobne pytanie do każdej sceny (`LIST_MODE=per_scene`, `scene_list.py`).
  Pozostałe flagi: `SPLIT_QUESTIONS=llm` (`decompose.py`, dodatnie na 22 pytaniach),
  `REFUSAL_RETRY=top` (efekt zerowy, odrzucone), `CONTEXT_ORDER=scene` (mieszany, wstrzymane),
  dla agenta `AGENT_HINTS=on` (wynik negatywny, odrzucone).
- **Wersja końcowa: E9** (od 2026-12-30) = E7 + `GRAPH_ANSWERS=lists` (listy scen z grafu, E8)
  + `GRAPH_EVENTS=fuse` `EVENT_TOP=10` (sceny zdarzeń w retrievalu). Dev: refusal_ok 0.942,
  false_refusal 0.067, citation_hit 0.905, `count_ok` 0.95, `list_f1` 0.734; test (`E9_test`):
  R@5 0.834, refusal_ok 0.875, citation_hit 0.806, `count_ok` 0.667, `list_f1` 0.648
  ([zestawienie](zestawienie.md#2-generacja-pełny-pipeline), [schemat](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa)).
- Wersja końcowa etapu chunków: **E7** (2026-12-29) = E6 + `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm`,
  gdzie E6 = E5 (hybrid + `pin` + rerank + `PROMPT=premise`) + `SCENE_COUNT=meta`.
  Dev: refusal_ok 0.933, false_refusal 0.076, citation_hit 0.867, `count_ok` 0.85; test (`E7_test`): refusal_ok 0.825 → 0.875, false_refusal 0.194 → 0.139, citation_hit 0.778 → 0.806, `count_ok` 0.33 → 0.67, `list_f1` 0.56 → 0.62 względem `E6_test`
  ([zestawienie](zestawienie.md#2-generacja-pełny-pipeline), [schemat](schematy.md#e7-osobne-pytanie-do-każdej-sceny-i-rozbijanie-pytań-wersja-końcowa-etapu-chunków)).
  Wcześniej E6: dev refusal_ok 0.925, `count_ok` 0.80; test jak E5 (R@5 0.807,
  refusal_ok 0.825), bo w teście nie ma pytań o nagłówki.
  Domyślne wartości w `.env.example` zostają jak w starterze (reranking kosztuje ~11–20 s na
  pytanie na CPU, zależnie od obciążenia laptopa).
- **Model: tylko `qwen3.5:4b-mlx`** (decyzja 2026-12-28) – do generacji, agenta, sędziego
  i ewentualnej ekstrakcji grafu; `9b` odrzucony (E2: 4× wolniej, gorsze listy).
- Ocena treści odpowiedzi sędzią LLM (Ragas, `judge.py`, `rag rejudge`): kalibracja pokazała, że
  tylko `9b-mlx` zgadza się z oceną ręczną (0.80; `4b-mlx` 0.51), więc przy samym 4b sędzia jest
  tylko pomocniczy, a główną miarą zostaje ocena ręczna.
- `ask` (odpowiedź z cytowaniami, `--filter`) i `agent` działają na tej kolekcji. Agent
  (`agent.py`, LangChain `create_agent`) ma narzędzia `search_docs` (z parametrem `postac`),
  `get_scene` i `find_scenes` (`scene_tools.py`); pomiar `rag eval --agent` na dev (2026-12-28)
  wypada gorzej niż E6, a na teście w ocenie ręcznej remis
  ([wyniki](#agent--wyniki-i-propozycje-poprawek)), więc E6 zostało wtedy wersją końcową (od 2026-12-29: E7).
- Złoty zbiór: 160 pytań (`eval/pytania_ministranci.jsonl`): 120 `dev` (strojenie) + 40 `test`
  (zamrożony, tylko pomiar gotowej wersji); pomiary referencyjne E1, E2, E1mlx, E3, E4, E5, E6,
  E7, E6_lista, E6_split, E6_retry, E6_ctx, agent, agent_hints (+ `E1_test`, `E5_test`, `E6_test`, `E7_test`, `agent_test`) w `eval/baseline/` – [omówienie](zloty_zbior.md).
- Repozytorium: etapy na osobnych gałęziach piętrowych (każda zawiera poprzednią), wszystkie na
  GitHubie: `e3-hybrid-filtr-scen` → `e4-reranking` → `e5-prompt-premise` →
  `po-e5-rewrite-filtr-zestawienie` (query rewriting, filtr metadanych, zestawienie, schematy,
  testy, LangChain i Ragas, sędzia LLM, prompt `notes`, E6 – zacommitowane 2026-12-20).
  Gałąź `agent-narzedzia` (agent z narzędziami, `rag eval --agent`) wychodzi z E6. E1 i E2 są na
  `main`. Pull requesty pominięte. Gałąź `e2-filtr-scen` usunięta z GitHuba.
- Ocena ręczna: arkusze E1_test, E5_test (po 40) i E5 (120) ocenione w całości: 0.50 / 0.50 /
  0.46 ([wyniki](zestawienie.md#ocena-ręczna-pełnych-arkuszy-2026-12-16)). Arkusze E1, E1mlx,
  E2–E4 i E6 (dev, test) bez oceny.

## Najbliższe kroki

0. **Etap E3 kursu (agent, termin 21.12)**: pomiar agenta (`rag eval --agent`, narzędzia
   `get_scene` i `find_scenes`, [opis](ewaluacja.md#tryb-agenta---agent-etap-e3-kursu)) na dev
   **zrobiony 2026-12-28** – gorzej niż E6 (refusal_ok 0.925 → 0.742, count_ok 0.80 → 0.40,
   list_f1 0.71 → 0.31; [wyniki](#agent--wyniki-i-propozycje-poprawek)). Wynik: `eval/baseline/agent.*`.
   Pomiar na teście zrobiony 2026-12-28 (`eval/baseline/agent_test.*`): w ocenie ręcznej
   zmienionych odpowiedzi remis z E6_test, decyzja bez zmian.
1. ~~Commit zmian E6~~ – zrobione 2026-12-20 (6 commitów na `po-e5-rewrite-filtr-zestawienie`).
2. ~~`ipykernel` w zależnościach deweloperskich~~ – zrobione 2026-12-29 (`uv add --dev ipykernel`,
   grupa `dev` w `pyproject.toml`). (Gałąź `e2-filtr-scen` już usunięta z GitHuba.)
3. ~~GraphRAG~~ – zrobione 2026-12-29/30 (etapy 1–6, wersja końcowa E9): scenariusz jako graf
   (sceny, postacie, miejsca, przedmioty, treść, zdarzenia), opis i etapy w sekcji [GraphRAG](#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9).
4. Błędy generacji mimo dobrego kontekstu: `blad_ekstrakcji` i `zla_odmowa` to 14 z 20 błędów
   E5 na teście. Poprawki zaimplementowane 2026-12-28 (`CONTEXT_ORDER`, `REFUSAL_RETRY`,
   `SPLIT_QUESTIONS`, sekcja [Generowanie odpowiedzi](#propozycje-poprawek-generacji-zaimplementowane-2026-12-28-do-zmierzenia));
   pomiary na dev zrobione (osobno: `E6_lista`, `E6_split`, `E6_retry`, `E6_ctx`; razem: **E7**,
   2026-12-29 – najlepszy wynik na dev, refusal_ok 0.933, citation_hit 0.867, `count_ok` 0.85).
   Pomiar E7 na test (2026-12-29, `E7_test`) potwierdził zysk: refusal_ok 0.825 → 0.875,
   `count_ok` 0.33 → 0.67 – **E7 jest wersją końcową**. Opcjonalnie: ręczna ocena
   `E7_ocena.csv` i `E7_test_ocena.csv`.
5. Liczenie scen po treści („w ilu scenach pojawia się kominiarka”) – w teście to wszystkie
   pytania o liczbę. Osobne pytanie do każdej sceny (`LIST_MODE=per_scene`, `E6_lista`) zmierzone
   na dev 2026-12-28: `count_ok` 0.80 → 0.85, liczby dużo bliżej prawdy (q067 4 → 10 poprawnie,
   q068 3 → 9 z 11). Większe `LIST_CANDIDATES` pominięte (decyzja 2026-12-29); dalej: zapytanie do grafu.
6. ~~Few-shot dla fałszywej przesłanki~~ – pominięte przy zamknięciu etapu chunków (2026-12-29, [podsumowanie](podsumowanie_chunki.md#4-zmiany-odrzucone--i-dlaczego)): ocena ręczna daje 0.80,
   a refusal_ok 0.20 wynika głównie z heurystyki; wcześniejsze zmiany promptu dawały fałszywe odmowy.
7. ~~Wznawianie przerwanego `rejudge`~~ – zrobione 2026-12-29 ([opis](#ewaluacja)); sędzia `9b-mlx` odrzucony
   razem z modelem 9b.
8. ~~Pozostałe eksperymenty retrievalu~~ (sekcja
   [Retrieval](#retrieval--eksperymenty-każdy-jako-osobna-kolekcja--flaga-porównanie-z-wynikiem-bazowym))
   i ~~poprawki agenta~~ (sekcja [Agent](#agent--wyniki-i-propozycje-poprawek)) – pominięte przy zamknięciu etapu chunków (2026-12-29, [podsumowanie](podsumowanie_chunki.md#4-zmiany-odrzucone--i-dlaczego)).

Stan 2026-12-29: zaimplementowane są wszystkie propozycje poprawek generacji i agenta
(`LIST_MODE`, `CONTEXT_ORDER`, `REFUSAL_RETRY`, `SPLIT_QUESTIONS`, `AGENT_HINTS`). Zmierzone:
`LIST_MODE` (pełny dev) i `SPLIT_QUESTIONS` (22 pytania dwuczęściowe) – oba dodatnie, razem
weszły do **wersji końcowej E7** (pełny dev: `E7`, test: `E7_test` – refusal_ok 0.825 → 0.875,
`count_ok` 0.33 → 0.67); `REFUSAL_RETRY` (24 pytania z odmową) – efekt zerowy, odrzucone;
`CONTEXT_ORDER` (20 pytań `ciaglosc_przedmiotu`) – mieszany, wstrzymane. Większe
`LIST_CANDIDATES` pominięte. `AGENT_HINTS` (pełny dev, `agent_hints`) – wynik negatywny, odrzucone.
Nieruszony zostaje GraphRAG.
Zasady pomiarów (decyzja 2026-12-28 – zostajemy przy obecnym zbiorze `test`, bez nowych pytań):
poprawki stroimy i porównujemy tylko na `dev` (względem E7, `eval/baseline/E7.*`; zysk potwierdzamy ręczną oceną
zmienionych odpowiedzi, 1 pytanie dev = ok. 0.8 p.p.), a na `test` mierzymy raz gotową następną
wersję i porównujemy z `E7_test`. Błędów z testu nie używamy przy strojeniu. Część błędów testu
jest już opisana (np. q151, q152 przy propozycjach poprawek generacji), więc kolejny wynik na
teście traktujemy jako orientacyjny.

## GraphRAG – scenariusz jako graf (zrobione, wersja końcowa E9)

**Stan 2026-12-30:** etapy 1–6 zrobione i zmierzone; do wersji końcowej E9 weszły
`GRAPH_ANSWERS=lists` i `GRAPH_EVENTS=fuse` (`EVENT_TOP=10`), `GRAPH_ANSWERS=expand` zostaje
eksperymentem, `EVENT_RERANK=prefix` odrzucone. Plan poniżej (model grafu, etapy) zostawiamy
w pierwotnej postaci z zaznaczeniem, co zrobiono; schemat wersji końcowej:
[schematy.md](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa).

**Po co.** Największe otwarte problemy (ocena ręczna E5, dev) dotyczą wielu scen naraz:
śledzenie przedmiotu (`ciaglosc_przedmiotu` 0.20), pytania o kilka źródeł (`kilka_zrodel` 0.27),
liczenie scen po treści i pytania „dlaczego”, których odpowiedź jest rozłożona na kilka scen.
Retrieval „1 scena = 1 chunk, top-k = 5” nie zbiera tych scen razem, a model 4b gubi je
w długim kontekście. Graf zapisuje powiązania między scenami jawnie, więc część pytań może
rozwiązać zapytanie do grafu (kod), a reszta dostaje kontekst złożony po grafie.

**Model grafu (propozycja).**

- Węzły: `Scena` (numer, kolejność, obiekt, pora, strona), `Postać`, `Miejsce`, `Przedmiot`
  (kamerka, koperta, kominiarka, pies pimpek…), opcjonalnie `Zdarzenie` (np. „podrzucenie
  koperty”).
- Krawędzie z metadanych, bez LLM: `Postać –WYSTĘPUJE_W→ Scena` (pole `postacie`),
  `Scena –DZIEJE_SIĘ_W→ Miejsce` (`obiekt`), `Scena –NASTĘPNA→ Scena` (kolejność),
  sekwencje `117 / 117* / 117**`.
- Krawędzie wyciągane przez LLM z treści sceny: `Przedmiot –POJAWIA_SIĘ_W→ Scena`,
  `Postać –MA / DAJE / ZABIERA→ Przedmiot`, relacje między postaciami, postacie niemówiące
  (np. Błażejek), `Zdarzenie –POWODUJE→ Zdarzenie` (pytania „dlaczego”).

**Etapy.**

- [x] Graf z samych metadanych (bez LLM): postacie, miejsca, kolejność scen – zrobione
      2026-12-29 na gałęzi `graf-metadane` (`graph.py`, `characters.py`, `rag graph`;
      [opis i literatura](przeplyw_danych.md#graf-scenariusza-z-metadanych-graphpy-graphrag-etap-1)):
      140 scen, 32 postacie (po scaleniu 41 etykiet), 75 miejsc, krawędzie `MOWI_W`,
      `DZIEJE_SIE_W`, `NASTEPNA`; sieć postaci `co_occurrence`. Odpowiedzi systemu bez zmian.
  - [x] **Decyzja: postacie niemówiące** – decyzja 2026-12-29: bez reguł na rdzeniach imion
        (fałszywe trafienia) i bez ekstrakcji przez qwen; adnotacja scen przez Claude (etap 2
        niżej), z rozróżnieniem obecna / tylko wspomniana.
  - [x] Pierwsze zapytania w odpowiedziach – `GRAPH_ANSWERS=lists|expand` (2026-12-29,
        `graph_answers.py`, [opis](przeplyw_danych.md#odpowiedzi-z-grafu-graph_answers-graph_answerslistsexpand-graphrag-etap-3)):
        listy „w których / w ilu scenach jest X” z kodu, sceny z grafu jako kontekst pytań
        o przebieg. Bez LLM obejmuje 6 list na dev (wszystkie zgodne ze złotym zbiorem) i 12 pytań
        z kontekstem.
  - [x] Pomiar częściowy `GRAPH_ANSWERS` na 18 pytaniach dev (2026-12-29,
        `eval/baseline/graf_lists_18.*`, `graf_expand_18.*`,
        [wyniki](przeplyw_danych.md#odpowiedzi-z-grafu-graph_answers-graph_answerslistsexpand-graphrag-etap-3)):
        `lists` – 6 list z kodu, same poprawy (`count_ok` 0.33 → 1.00 na 3 pytaniach); `expand` –
        3 lepiej, 3 gorzej. Decyzja: `lists` do E8, `expand` zostaje eksperymentem.
  - [x] Pełny pomiar E8 = E7 + `GRAPH_ANSWERS=lists` na dev (2026-12-29, `eval/baseline/E8.*`,
        wiersz G17 w [zestawieniu](zestawienie.md)): `count_ok` 0.85 → 0.95, `list_f1`
        0.725 → 0.747, citation_hit 0.867 → 0.876, refusal_ok bez zmian; lepiej q031, q055, q068,
        q069, gorzej tylko q076 (ścieżka bez grafu – zmienność modelu).
  - [ ] Poprawa `expand`: fuzja scen z grafu z rankingiem Qdranta zamiast zastąpienia, numery scen
        w odpowiedzi (q081), mniejszy limit scen (q076: 10 scen streszczone zakresami).
- [x] Postacie i przedmioty w każdej scenie – zrobione 2026-12-29 (`entities.py`,
      `graph/encje_sceny.jsonl`, `rag graph --sprawdz`;
      [opis](przeplyw_danych.md#postacie-i-przedmioty-z-adnotacji-scen-entitiespy-graphrag-etap-2)):
      adnotacja przez Claude (Opus 5.5) zamiast ekstrakcji przez `4b-mlx` (decyzja autora),
      kontrola automatyczna spójności z etykietami kwestii i tekstem sceny (0 błędów).
      218 `OBECNA_W`, 57 `WSPOMNIANA_W`, 119 przedmiotów; sceny bez obecnej postaci 48 → 3.
  - [x] Synonimy przedmiotów – jawna tabela `ITEM_ALIASES` w `entities.py` (2026-12-29):
        `czapka` → `kominiarka` (s42), `komórka` → `telefon`, `obuwie` → `buty`, `pismo święte` →
        `biblia`, `banknot` → `pieniądze`; celowo bez `maska` (s47, s102 niejednoznaczne).
  - [ ] Relacje `Postać –MA / DAJE / ZABIERA→ Przedmiot` – jeszcze nie ma (`Zdarzenie –POWODUJE→
        Zdarzenie` zrobione w etapie 5).
- [x] Treść scen w grafie – zrobione 2026-12-29 (`graph_text.py`, `rag graph --scena`,
      `--kwestie`; [opis](przeplyw_danych.md#treść-scen-w-grafie-graph_textpy-graphrag-etap-4)):
      881 kwestii i 460 opisów akcji jako węzły (`MOWI`, `W_SCENIE`, `NASTEPNY`), tekst każdej
      sceny odtwarzalny z grafu (140/140, sprawdza `rag graph --sprawdz`). Odpowiedzi bez zmian.
- [x] Zdarzenia z relacjami – zrobione 2026-12-29 (`events.py`, `graph/zdarzenia_sceny.jsonl`,
      `rag graph --zdarzenia`, `--przyczyny`;
      [opis](przeplyw_danych.md#zdarzenia-z-relacjami-eventspy-graphrag-etap-5)): adnotacja przez
      Claude (jak etap 2), 216 zdarzeń w 137 scenach z rolami (`ROBI`, `DOTYCZY`), fragmentami
      (`OPISUJE`) i przyczynami (`POWODUJE`, 204 krawędzie); kontrola 0 błędów. Odpowiedzi bez zmian.
  - [x] Retrieval po zdarzeniach – `GRAPH_EVENTS=fuse` (2026-12-29, `event_search.py`,
        [opis](przeplyw_danych.md#retrieval-po-zdarzeniach-event_searchpy-graph_eventsfuse-graphrag-etap-6)):
        embedding opisów zdarzeń, sceny `EVENT_TOP` najlepszych (+ przyczyny w „dlaczego”) dołączone
        do kandydatów przed cross-encoderem. Sam retrieval na dev: `EVENT_TOP=10` R@5
        0.787 → 0.797, MRR 0.916 → 0.933 (5 pytań lepiej, 2 gorzej); `EVENT_TOP=5` prawie bez zmian.
  - [x] Pomiar z generacją E9 = E8 + `GRAPH_EVENTS=fuse` `EVENT_TOP=10` na dev (2026-12-30,
        `eval/baseline/E9.*`): refusal_ok 0.933 → 0.942, citation_hit 0.876 → 0.905,
        `cited_recall` 0.751 → 0.784, `list_f1` 0.747 → 0.734, czas 36 → 50 s/pytanie.
  - [x] Opis zdarzenia dla cross-encodera – `EVENT_RERANK=prefix` (2026-12-30): sam retrieval na
        dev (R19) R@5 0.797 → 0.813, MRR 0.933 → 0.938 (7 pytań lepiej, 5 gorzej).
  - [x] Pomiar z generacją E9 + `EVENT_RERANK=prefix` na dev (2026-12-30, `eval/baseline/E9_zdrr.*`):
        retrieval lepszy (R@5 0.813), generacja nie – refusal_ok 0.942 → 0.925, `list_f1`
        0.734 → 0.655 (głównie q081); E9 zostaje bez `EVENT_RERANK`.
  - [ ] Opis zdarzenia w kontekście dla modelu (dziś widzi tylko tekst sceny).
  - [x] E9 na zbiorze test (2026-12-30, `eval/baseline/E9_test.*`, commit `9404b5f`): R@5
        0.807 → 0.834, `list_f1` 0.615 → 0.648, pozostałe metryki odpowiedzi jak w E8_test
        (`cited_recall` 0.649 → 0.630).
- [x] Retrieval po grafie (pierwsza wersja): `GRAPH_ANSWERS=expand` – sceny z przedmiotem albo
      postacią w kolejności fabuły zastępują retrieval w pytaniach o przebieg. Do zrobienia:
      fuzja z rankingiem Qdranta zamiast zastąpienia (np. dla q087, gdzie część scen nie ma
      przedmiotu w adnotacji).
- [x] Pytania o liczbę i listy po treści („w ilu scenach pojawia się kominiarka”) liczone
      zapytaniem do grafu – `GRAPH_ANSWERS=lists`.
- [ ] Opcjonalnie: streszczenia grup scen (wątków, społeczności w grafie) do pytań ogólnych
      o fabułę – podejście „global search” z GraphRAG.
- [ ] Pomiar na `dev` względem E7 (`eval/baseline/E7.*`), osobno dla kategorii `ciaglosc_przedmiotu`, `kilka_zrodel`,
      `agregacja_liczenie`; ręczna ocena zmienionych odpowiedzi.
- [x] Pomiar E8 (E7 + `GRAPH_ANSWERS=lists`) na `test`, porównanie z `E7_test` (2026-12-29,
      `eval/baseline/E8_test.*`, [omówienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)):
      wszystkie metryki jak w E7_test; graf odpowiada na 1 pytanie (q149, poprawnie, 0 s).
      W q150 i q153 lista z grafu byłaby poprawna, ale pytanie ma określenie spoza `_FILLER` –
      do sprawdzenia na dev (bez strojenia na teście). Kolejna wersja z grafem = nowy pomiar
      na test dopiero po zmianach zmierzonych na dev.

**Decyzje otwarte.**

- ~~Gdzie trzymać graf~~ – decyzja 2026-12-29: w pamięci (`networkx`, `uv add networkx`).
  140 scen to mały graf (budowa < 1 s z `chunks.jsonl`), kod jest prosty i testowalny bez sieci,
  a laptop nie potrzebuje drugiej bazy; Neo4j odrzucony (dodatkowy kontener, Cypher). Qdrant
  zostaje do retrievalu dense + BM25.
- Gotowa biblioteka GraphRAG czy własny kod: zasady repo – LangChain i bez drugiego frameworka
  (np. LlamaIndex), czytelność dydaktyczna; własny kod na `complete_structured` jest bliżej
  reszty projektu. Ewentualne nowe zależności tylko przez `uv add`.
- ~~Ekstrakcja na `4b-mlx`~~ – decyzja 2026-12-29: postacie i przedmioty adnotuje Claude,
  nie qwen (adnotacja ręczna, bez skryptu odtwarzającego; opis pochodzenia w `entities.py`).
- Dokumentacja: nowy schemat wersji w [schematy.md](schematy.md), opis w
  [przeplyw_danych.md](przeplyw_danych.md), pomiary w [zestawienie.md](zestawienie.md).

## Agent – wyniki i propozycje poprawek

**Pomiar na dev (2026-12-28)**: `RETRIEVAL=hybrid SCENE_FILTER=pin RERANK=cross make eval
ARGS="--agent --split dev"`, `qwen3.5:4b-mlx`, wynik w `eval/baseline/agent.*`
(pomiar referencyjny), 102 min na 120 pytań. Porównanie z E6 (`scripts/porownaj.py`):

| metryka | E6 | agent |
|---|---|---|
| refusal_ok | 0.925 | 0.742 |
| false_refusal (niżej = lepiej) | 0.086 | 0.276 |
| correct_refusal | 1.000 | 0.867 (zmyślone odpowiedzi: q108, q114) |
| citation_hit | 0.857 | 0.705 |
| count_ok | 0.800 | 0.400 |
| list_f1 | 0.709 | 0.309 |
| czas na pytanie | 21.9 s | 26.4 s |

Agent jest lepszy tylko przy fałszywej przesłance (refusal_ok 0.20 → 0.60, 5 pytań); najwięcej
traci w `agregacja_liczenie` (13 pytań gorzej, 2 lepiej), `kilka_zrodel` (list_f1 0.71 → 0.17)
i `ciaglosc_przedmiotu` (0.71 → 0.39). Średnio 1.24 wywołania narzędzi na pytanie,
`agent_recall` 0.76. Hipotezy przyczyn 52 błędów (`scripts/bledy_agenta.py`, do potwierdzenia
ręcznie): narzędzia nie dotarły do oczekiwanych scen – 35 (`find_scenes` z frazą, której nie ma
w tekście, zwraca 0 scen: q063, q065, q071, q072, q074; albo za szeroko – ponad 100 scen: q061,
q064), odmowa mimo trafnych scen – 11 (q058, q073: `find_scenes` zwróciło dokładnie oczekiwane
sceny), limit kroków – 3 (powtarzane `get_scene`), odpowiedź na pytanie bez odpowiedzi – 2.
Wniosek: przy modelu 4b agent nie zastępuje E6.

**Zadania wokół pomiaru.**

- [x] Zapis wyniku jako pomiaru referencyjnego (`eval/baseline/agent.*`) i wpis w
      [zestawienie.md](zestawienie.md#2-generacja-pełny-pipeline) (G13, koszt czasowy,
      podsumowanie: „odrzucone przy 4b”).
- [x] Pomiar agenta na `test` (2026-12-28, `eval/baseline/agent_test.*`, 47 min): metryki
      automatyczne lepsze niż E6_test (refusal_ok 0.825 → 0.975, citation_hit 0.778 → 0.944),
      gorsze correct_refusal (1.00 → 0.75) i `list_f1` (0.56 → 0.33); ręcznie: lepsze q125,
      q128, częściowo q136, a q134, q139, q156 przyjmują fałszywą przesłankę, gorsze q149, q153,
      q159 (zmyślenie) – remis ([zestawienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).
- [ ] Opcjonalnie: ręczna ocena arkusza agenta (`_ocena.csv`) – potwierdzenie hipotez przyczyn.
- [ ] Opcjonalnie: sędzia (`--judge` / `rag rejudge`) na wyniku agenta.

**Propozycje poprawek (niezaczęte)**, w kolejności spodziewanego zysku; pomiar na dev względem
tego wyniku i E6:

- [x] Puste i za szerokie wyniki `find_scenes` (35 z 52 błędów): przy 0 trafień albo ponad 30
      scenach narzędzie dopisuje podpowiedź („spróbuj innego słowa / search_docs”, „zawęź
      frazę”) – `AGENT_HINTS=on` (2026-12-28).
- [x] Za mało kroków (1.24 na pytanie): zasada w prompcie „po pustym wyniku spróbuj innego
      słowa albo narzędzia, odmawiaj po drugiej nieudanej próbie” i przypomnienie zamiast
      powtórnego `get_scene` – też `AGENT_HINTS=on`.
  - [x] Pomiar `AGENT_HINTS=on` na dev względem `agent.*` (2026-12-29, `eval/baseline/agent_hints.*`):
        refusal_ok 0.742 → 0.733, false_refusal 0.276 → 0.286, citation_hit 0.705 → 0.714, `count_ok` 0.40 → 0.55, `list_f1` 0.309 → 0.300; zysk tylko w liczeniu, straty w parafrazach i fałszywej przesłance.
        **Odrzucone** ([omówienie](zloty_zbior.md#podpowiedzi-agenta-agent_hintson--wynik-negatywny)).
- Odmowy mimo trafnych scen (lista z `find_scenes` składana przez kod) i agent jako uzupełnienie
  E6 dla liczenia po treści – nie robimy osobno: to samo robi już potok przez `LIST_MODE=per_scene`
  (liczbę i listę składa kod, model ocenia po jednej scenie), więc drugi mechanizm w agencie
  dublowałby go.
- ~~Agent na `qwen3.5:9b-mlx`~~ – odrzucone 2026-12-28 (zostajemy przy 4b).
- ~~Odmiana słów w `find_scenes`~~ („kominiarka” nie łapie „kominiarkach”, wyszło przy
  `AGENT_HINTS`) – pominięte przy zamknięciu etapu chunków (2026-12-29, [podsumowanie](podsumowanie_chunki.md#4-zmiany-odrzucone--i-dlaczego)): dotyczy tylko odrzuconego agenta.
- Związek z [GraphRAG](#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9): `find_scenes`
  to prosty zalążek wyszukiwania po encjach; graf usuwa jego główną słabość – szukanie po
  dokładnej frazie, której może nie być w tekście.

## Ocena ręczna

Stan 2026-12-16: 200 odpowiedzi ocenionych. Jak oceniać:
[ewaluacja.md](ewaluacja.md#krok-3-ocena-ręczna).

- [x] **Skrócony arkusz** `eval/baseline/ocena_priorytet.csv` – 38 odpowiedzi (2026-12-12),
      przeniesione do pełnych arkuszy. Późniejsze poprawki są tylko w pełnych arkuszach.
- [x] Pełne arkusze `E5_test_ocena.csv`, `E1_test_ocena.csv` (po 40) i `E5_ocena.csv` (120) –
      ocenione i sprawdzone z tekstem scenariusza (2026-12-16).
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
- ~~Few-shot dla błędnej przesłanki~~ – pominięte przy zamknięciu etapu chunków (2026-12-29, [podsumowanie](podsumowanie_chunki.md#4-zmiany-odrzucone--i-dlaczego)). Sprostowanie bez formuły odmowy w 1. zdaniu
      (`falszywa_przeslanka` 0.20 we wszystkich wersjach od E3 –
      [omówienie](zestawienie.md#generacja-refusal_ok-i-list_f1-per-kategoria-dev)); ocena
      ręczna q116–q120: 4 z 5 poprawne, więc problemem jest głównie heurystyka.
- [x] Prompt `notes` (najpierw notatka do każdego fragmentu, potem odpowiedź) – wynik negatywny:
      false_refusal 0.095 → 0.229, list_f1 0.722 → 0.497
      ([omówienie](zloty_zbior.md#prompt-notes-promptnotes--wynik-negatywny)).
- [x] Liczenie scen w kodzie po metadanych (`SCENE_COUNT=meta`, `scene_count.py`): count_ok
      0.10 → 0.80 na dev, pozostałe metryki bez pogorszenia poza zmiennością modelu
      ([omówienie](zloty_zbior.md#liczenie-scen-w-kodzie-scene_countmeta)).
- [x] Pomiar `SCENE_COUNT=meta` na zbiorze test – bez zmian względem E5_test: test nie ma pytań
      o nagłówki, wszystkie 6 pytań o liczbę dotyczy treści scen.
- [x] Liczenie scen po treści („w ilu scenach pojawia się kominiarka”, q067–q069) – częściowo
      przez `LIST_MODE=per_scene` w E7 (q067 poprawnie, q068 9 z 11); resztę ma rozwiązać graf.
- [ ] Łagodniejsza zasada o szczegółach (tylko liczby i kolory).

### Propozycje poprawek generacji (zaimplementowane 2026-12-28, do zmierzenia)

Błędy mimo dobrego kontekstu (ocena ręczna E5_test: `blad_ekstrakcji` 10, `zla_odmowa` 4 z 20):
odmowa mimo sceny w kontekście (q125: scena 75A na 1. miejscu; pytania „dlaczego” z kilku scen:
q136, q139), pominięcia w listach i liczeniu (q151: model miał wszystkie 5 scen, wymienił 3;
q152: błędnie wykluczona scena 50), odpowiedź tylko na część pytania dwuczęściowego (q140,
q145–q147). Kolejne zasady w prompcie raczej nie pomogą (`strict`, `detail`, `partial`, `notes`
dały więcej fałszywych odmów, `9b` gorsze listy) – trzeba zmienić, ile model czyta naraz.
Każda zmiana jako osobna flaga, pomiar na dev względem E6. Kolejność według spodziewanego zysku:

- [x] **Osobne pytanie do każdej sceny przy listach i liczeniu** (map-reduce) – zaimplementowane
      2026-12-28 jako `LIST_MODE=per_scene` (`scene_list.py`), zmierzone na dev (`E6_lista`):
      `count_ok` 0.80 → 0.85, `list_f1` 0.709 → 0.725, `cited_recall` 0.694 → 0.713, odmowy bez
      zmian; 10 pytań nową ścieżką, gorzej tylko q031
      ([omówienie](zloty_zbior.md#osobne-pytanie-do-każdej-sceny-list_modeper_scene)). Dla pytań
      „w ilu scenach / którzy / wymień” model dostaje jedną scenę i krótkie pytanie („Czy w tej
      scenie Matka Filipa pali papierosa? Zacytuj zdanie albo napisz NIE”), a listę i liczbę
      składa kod. Model 4b dobrze odpowiada z jednej sceny (`fakt_jedna_scena` 0.95). Obejmuje
      też liczenie scen po treści. Koszt: do k krótkich wywołań, tylko dla tych pytań.
  - ~~`LIST_CANDIDATES=15` i `20` na dev~~ – pominięte (decyzja 2026-12-29). Dotyczyłoby głównie
        q068 (11 scen) i q057 (pasujące sceny poza top-10), kosztem +5–10 wywołań LLM na pytanie
        listy i ryzyka fałszywie dopisanych scen (q069: scena 88). Kompletne listy ma dać graf.
  - [ ] Ręczna ocena 10 odpowiedzi per_scene w `E6_lista_ocena.csv`.
  - [ ] Opcjonalnie: wykrywanie dodatkowych pytań list („Wymień sceny…”, „Którzy…”) – teraz
        tylko „w których / ile / w ilu scen…”.
  - Wykrywanie „Wymień sceny…” – pominięte: w dev nie ma takich pytań (nie da się zmierzyć).
- [x] **Kontekst w kolejności scen** zamiast kolejności rankingu – zaimplementowane jako
      `CONTEXT_ORDER=scene` (`generate.order_context`); może pomóc w pytaniach „za pierwszym /
      za drugim razem” i śledzeniu przedmiotu.
  - [x] Pomiar na 20 pytaniach `ciaglosc_przedmiotu` (2026-12-28, `eval/baseline/E6_ctx.*`):
        mieszany – lepiej pytania o przebieg (q055 „ostatni raz” poprawnie, q082), citation_hit
        0.90 → 0.95; gorzej listy (`list_f1` 0.71 → 0.57: q052, q076). Wstrzymane, poza pomiarem
        łącznym ([omówienie](zloty_zbior.md#kontekst-w-kolejności-scen-context_orderscene--wynik-mieszany)).
  - [ ] Opcjonalnie: kolejność scen tylko dla pytań o przebieg („pierwszy / ostatni raz”,
        „prześledź”, „jak zmienia się”); pomiar na pełnym dev.
- [x] **Druga próba po odmowie** – zaimplementowane jako `REFUSAL_RETRY=top`
      (`REFUSAL_RETRY_MIN_SCORE=1.0`, `REFUSAL_RETRY_HITS=2`): gdy `is_refusal` rozpozna odmowę,
      a cross-encoder ocenił najlepszą scenę wysoko, pytanie jeszcze raz tylko z 2 najlepszymi
      scenami; drugą odpowiedź przyjmujemy, gdy nie jest odmową. W E6 na dev próg 1.0 obejmuje
      q033 i q117–q120 (fałszywe odmowy) oraz q114, q115 (poprawne odmowy) – ryzyko zmyśleń.
  - [x] Pomiar na 24 pytaniach, na które E6 odmówiło (2026-12-28, `eval/baseline/E6_retry.*`):
        efekt zerowy – druga próba w 8 pytaniach, przyjęta tylko w q117 (częściowo); false_refusal
        (9 pytań) 1.00 → 0.89, `correct_refusal` bez zmian. Pozostałe fałszywe odmowy mają
        najlepszą scenę z ujemnym score – odpowiedzi nie ma w kontekście. **Odrzucone**
        ([omówienie](zloty_zbior.md#druga-próba-po-odmowie-refusal_retrytop--wynik-zerowy)).
- [x] **Rozbijanie pytań dwuczęściowych** – zaimplementowane jako `SPLIT_QUESTIONS=llm`
      (`decompose.py`): LLM daje 2–3 podpytania, retrieval osobno dla każdego, wspólny kontekst
      (do 8 fragmentów), odpowiedź na oryginalne pytanie. Obejmuje 22 pytania dev (10
      `kilka_zrodel`, 8 `ciaglosc_przedmiotu`). Częściowo pokrywa się z [GraphRAG](#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9).
  - [x] Pomiar na 22 pytaniach dwuczęściowych dev (2026-12-28, `eval/baseline/E6_split.*`):
        refusal_ok 0.909 → 0.955, citation_hit 0.818 → 0.909, `cited_recall` 0.607 → 0.689;
        q033, q094: odmowa → odpowiedź; gorzej q053, q023, q083; czas 28 → 77 s
        ([omówienie](zloty_zbior.md#rozbijanie-pytań-dwuczęściowych-split_questionsllm)).
  - [ ] Opcjonalnie: ręczna ocena 22 odpowiedzi w `E6_split_ocena.csv`.
  - ~~Lepsze podpytania (8 z zaimkiem mimo instrukcji)~~ – pominięte przy zamknięciu etapu chunków (2026-12-29, [podsumowanie](podsumowanie_chunki.md#4-zmiany-odrzucone--i-dlaczego)); retrieval
        i tak łączy podpytanie z zaimkiem z poprzednim (`decompose.search_queries`).
- [x] Pomiar wszystkich dodatnich opcji razem (E6 + `LIST_MODE` + `SPLIT_QUESTIONS`; bez
      wstrzymanego `CONTEXT_ORDER` i odrzuconego `REFUSAL_RETRY`) na pełnym dev – zrobiony
      2026-12-29 jako **E7** (`eval/baseline/E7.*`): refusal_ok 0.925 → 0.933, false_refusal
      0.086 → 0.076, citation_hit 0.857 → 0.867, `cited_recall` 0.694 → 0.728, `count_ok`
      0.80 → 0.85, `list_f1` 0.709 → 0.725; czas 21.9 → 36.4 s
      ([omówienie](zloty_zbior.md#pomiar-łączny-e7-e6--list_modeper_scene--split_questionsllm)).
  - [x] Jednorazowy pomiar E7 na test względem `E6_test` (2026-12-29, `eval/baseline/E7_test.*`):
        refusal_ok 0.825 → 0.875, false_refusal 0.194 → 0.139, citation_hit 0.778 → 0.806,
        `cited_recall` 0.579 → 0.649, `count_ok` 0.33 → 0.67, `list_f1` 0.56 → 0.62; lepiej q136,
        q150, q151, q152 (+ pełniejsze listy q143, q144, q153), gorzej q138. **E7 = wersja
        końcowa** ([omówienie](zloty_zbior.md#e7-na-zbiorze-test)).
  - [ ] Opcjonalnie: ręczna ocena zmienionych odpowiedzi w `E7_ocena.csv`.

## Ewaluacja

- [x] **LLM-as-judge** (`judge.py`, Ragas) – `answer_correctness` i `faithfulness` na zapisanym
      przebiegu: `rag rejudge <wynik.json>` albo `rag eval --generate --judge`; model w `JUDGE_MODEL`;
      zgodność z oceną ręczną liczona automatycznie, gdy obok leży wypełniony arkusz
      ([opis](ewaluacja.md#sędzia-llm-ragas)).
- [x] Kalibracja sędziego na 40 odpowiedziach E5: `9b-mlx` zgodny z człowiekiem w 0.80, `4b-mlx`
      w 0.51 ([wyniki](ewaluacja.md#kalibracja-2026-12-16)).
- ~~Sędzia `9b-mlx` na pełnych arkuszach~~ – odrzucone 2026-12-28 (tylko 4b); poprawność
      oceniamy ręcznie, sędzia 4b najwyżej pomocniczo.
- [x] Zapis ocen sędziego po każdym pytaniu i wznawianie przerwanego `rejudge` (2026-12-29:
      `judge.append_progress` / `load_progress`, plik `<wynik>_judged_postep.jsonl`,
      [opis](ewaluacja.md#sędzia-llm-ragas)).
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

- [x] Scalanie wariantów imion: `PROBOSZCZ` / `KSIĄDZ PROBOSZCZ`, `REKOLEKCJONISTA` /
      `KSIĄDZ REKOLEKCJONISTA`, `MATKA` / `MATKA FILIPA` – zrobione 2026-12-29 w grafie
      (`characters.py`, plus `OJCIEC KURCZAKA`, `NAUCZYCIELKA`, wyjątek: `MATKA` w scenie 8 =
      matka Gucciego); chunki bez zmian, żeby nie ruszać danych pod pomiarami E1–E7.
- [x] Postacie niemówiące: sceny bez dialogu (np. 40A) mają pustą listę `postacie` – uzupełnione
      w grafie z adnotacji scen (2026-12-29, `entities.py`); chunki i pole `postacie` bez zmian.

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
- [x] Pomiar agenta na pytaniach „we wszystkich scenach” (agregacja, ciągłość) – `rag eval
      --agent` na dev, 2026-12-28 ([wyniki](#agent--wyniki-i-propozycje-poprawek)). Postacie
      niemówiące (np. Błażejek) nadal nie są w `postacie`.
- [-] (pominięte 2026-12-29) Sekwencje wielu scen (np. 117 / 117* / 117**): większe k albo dołączanie sąsiednich scen.
- [x] Query rewriting (`QUERY_REWRITE=rewrite|hyde`, `query_rewrite.py`) – wynik negatywny na E3:
      R@5 0.703 → 0.680 / 0.693, MRR 0.822 → 0.779 / 0.749
      ([omówienie](zloty_zbior.md#query-rewriting-query_rewrite--wynik-negatywny)).
- [-] (pominięte 2026-12-29) Query rewriting jako dodatek do pytania (pytanie + słowa od LLM) zamiast zastąpienia;
      multi-query (kilka zapytań + RRF).
- [-] (pominięte 2026-12-29) Mniejsze chunki (~150 słów z nagłówkiem sceny).
- [-] (pominięte 2026-12-29) Instrukcja zapytania dla embeddera – jest (`EMBED_QUERY_INSTRUCTION`, domyślnie włączona);
      brak pomiaru z/bez instrukcji.
- [-] (pominięte 2026-12-29) Inny model embeddingów (wymaga ponownego ingestu i aktualizacji `docs/`; README zostaje bez zmian).

## Testy automatyczne

- [x] `prepare_data.py`: audyt danych osobowych (wzorce, kod wyjścia 1 przy trafieniach), raport
      (`tests/test_prepare_data.py`).
- [x] `ingest`: ścieżka plików `.jsonl` → `prepared.load_prepared` – `tests/test_ingest.py`.
- [x] Agent, modele LangChain i sędzia Ragas na atrapach LLM (`tests/test_agent.py`,
      `test_llm.py`, `test_judge.py`).

## Do potwierdzenia z produkcją

- [ ] Znaczenie symboli numeracji scen (`A`/`B`, `*`/`**`) – teraz wywnioskowane z konwencji
      ([notatki_dane.md](notatki_dane.md#numeracja-scen)).
- [ ] Scena `84B` bez `84A` w scenariuszu – informacyjnie, nie wpływa na system ani złoty zbiór.

## Zrobione

- [x] LangChain zamiast bezpośredniego SDK `openai` (`llm.py`, `embeddings.py`, `structured.py`,
      `agent.py`, `query_rewrite.py`) i `Document` zamiast własnej klasy `Chunk` (2026-12-16).
      Sprawdzone na konfiguracji hybrid + `pin` + `premise` bez rerankingu: ten sam ranking na 120
      pytaniach dev i te same odpowiedzi na 12 pytań co przed zmianą
      (w powtórkach 1–2 odpowiedzi różnią się między uruchomieniami, także na starym kodzie).
- [x] Usunięty nieużywany kod startera: loadery PDF/MD/TXT, `normalize.py`, `chunking.py`, tryb
      `STRUCTURED_OUTPUT=tool`, dane przykładowe, przyczyna `blad_cypher`, `ocena_priorytet.py`.
- [x] Parsowanie scenariusza w `src/rag/screenplay.py` (testy: `tests/test_screenplay.py`).
      Naprawione rozpoznawanie scen `117*` i `117**` (wcześniej doklejane do 117A) –
      140 chunków zamiast 138.
- [x] Chunkowany jest tylko scenariusz; parsery pozostałych dokumentów usunięte z
      `prepare_data.py` (dostępne w historii gita, commit 6a28f57).
- [x] Postacie w chunkach: linia `Postacie:` w tekście i pole `postacie` w metadanych.
- [x] Indeksowanie w osobnej kolekcji `scenariusz_sceny` (ingest z `--recreate`).
