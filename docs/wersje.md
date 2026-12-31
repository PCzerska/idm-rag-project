# Wersje systemu „Ministranci” i ich wpływ na wyniki

Krótki przegląd: co zmieniała każda wersja systemu (E1–E9) i jak zmieniła wyniki. Każda wersja
to poprzednia plus jedna zmiana. Szczegóły: schematy przepływu – [schematy.md](schematy.md),
wszystkie pomiary – [zestawienie.md](zestawienie.md), działanie modułów –
[przeplyw_danych.md](przeplyw_danych.md), metryki – [ewaluacja.md](ewaluacja.md).

**Wersja końcowa: E9.** Model we wszystkich wersjach poza E2: `qwen3.5:4b-mlx` (Ollama),
embeddingi `qwen3-embedding:0.6b`, 1 scena scenariusza = 1 chunk (140 chunków).

## Jak czytać liczby

Złoty zbiór: 120 pytań `dev` (na nich wybieraliśmy zmiany) i 40 pytań `test` (mierzone raz,
dla gotowych wersji). Wszystkie metryki liczy kod, bez oceny przez LLM.

| metryka | co mierzy | lepiej |
|---|---|---|
| R@5 | jaka część oczekiwanych scen jest w 5 scenach podanych modelowi | ↑ |
| MRR | jak wysoko w rankingu jest pierwsza trafna scena | ↑ |
| refusal_ok | odmowa wtedy i tylko wtedy, gdy odpowiedzi nie ma w scenariuszu | ↑ |
| false_refusal | odmowa, choć odpowiedź jest w scenariuszu | ↓ |
| citation_hit | odpowiedź cytuje co najmniej jedną oczekiwaną scenę | ↑ |
| count_ok | poprawna liczba w pytaniach „ile / w ilu scenach…” | ↑ |
| list_f1 | zgodność listy numerów scen z oczekiwaną (pytania „w których scenach…”) | ↑ |

## Wersje w skrócie

| wersja | co doszło | ustawienie | najważniejszy efekt (dev) |
|---|---|---|---|
| **E1** | starter kursu na scenach scenariusza: embedding, top-5, prompt bazowy | (domyślne) | punkt odniesienia |
| **E2** | większy model (`qwen3.5:9b`) | `LLM_MODEL` | cytaty lepsze, listy gorsze, 4× wolniej – **odrzucone** |
| **E3** | hybrid search (embedding + BM25) i przypinanie sceny z numerem w pytaniu | `RETRIEVAL=hybrid`, `SCENE_FILTER=pin` | R@5 0.569 → 0.703 |
| **E4** | reranking cross-encoderem 20 kandydatów | `RERANK=cross` | R@5 0.703 → 0.787, MRR 0.822 → 0.911, mniej fałszywych odmów |
| **E5** | prompt `premise` (odpowiedź częściowa zamiast odmowy, korekta błędnej przesłanki) | `PROMPT=premise` | refusal_ok 0.883 → 0.917, list_f1 0.654 → 0.722 |
| **E6** | liczenie scen po nagłówkach w kodzie, bez LLM | `SCENE_COUNT=meta` | count_ok 0.10 → 0.80 |
| **E7** | osobne pytanie do każdej sceny przy listach; rozbijanie pytań dwuczęściowych | `LIST_MODE=per_scene`, `SPLIT_QUESTIONS=llm` | count_ok 0.80 → 0.85, citation_hit 0.857 → 0.867; koniec etapu chunków |
| **E8** | graf scenariusza: listy „w których / w ilu scenach jest X” składa kod z grafu | `GRAPH_ANSWERS=lists` | count_ok 0.85 → 0.95, list_f1 0.725 → 0.747 |
| **E9** | sceny zdarzeń z grafu (opisy zdarzeń podobne do pytania) jako dodatkowi kandydaci retrievalu | `GRAPH_EVENTS=fuse`, `EVENT_TOP=10` | citation_hit 0.876 → 0.905, false_refusal 0.076 → 0.067 – **wersja końcowa** |

## Wyniki na zbiorze dev (120 pytań)

| wersja | R@5 | MRR | refusal_ok | false_refusal ↓ | citation_hit | count_ok | list_f1 | s/pytanie |
|---|---|---|---|---|---|---|---|---|
| E1 | 0.569 | 0.683 | 0.792 | 0.238 | 0.676 | 0.10 | 0.486 | 8 |
| E2 | 0.575 | 0.683 | 0.800 | 0.219 | 0.762 | 0.05 | 0.389 | 50 |
| E3 | 0.703 | 0.822 | 0.850 | 0.162 | 0.800 | 0.15 | 0.451 | 9 |
| E4 | 0.787 | 0.911 | 0.883 | 0.114 | 0.819 | 0.10 | 0.654 | 28 |
| E5 | 0.787 | 0.911 | 0.917 | 0.095 | 0.848 | 0.10 | 0.722 | 30 |
| E6 | 0.787 | 0.916 | 0.925 | 0.086 | 0.857 | 0.80 | 0.709 | 22 |
| E7 | 0.787 | 0.916 | 0.933 | 0.076 | 0.867 | 0.85 | 0.725 | 36 |
| E8 | 0.787 | 0.916 | 0.933 | 0.076 | 0.876 | **0.95** | **0.747** | 36 |
| **E9** | **0.797** | **0.933** | **0.942** | **0.067** | **0.905** | **0.95** | 0.734 | 50 |

E1 w tabeli to E1mlx (ten sam model co E3–E9); E2 mierzony na innym tagu modelu. Czas na
MacBooku: Ollama na GPU, cross-encoder na CPU; zależy od obciążenia laptopa.

## Wyniki na zbiorze test (40 pytań)

| wersja | R@5 | refusal_ok | false_refusal ↓ | citation_hit | count_ok | list_f1 |
|---|---|---|---|---|---|---|
| E1 | 0.694 | 0.825 | 0.194 | 0.722 | 0.00 | 0.316 |
| E5 | 0.807 | 0.825 | 0.194 | 0.778 | 0.33 | 0.562 |
| E6 | 0.807 | 0.825 | 0.194 | 0.778 | 0.33 | 0.562 |
| E7 | 0.807 | **0.875** | **0.139** | **0.806** | **0.67** | 0.615 |
| E8 | 0.807 | **0.875** | **0.139** | **0.806** | **0.67** | 0.615 |
| **E9** | **0.834** | **0.875** | **0.139** | **0.806** | **0.67** | **0.648** |

Zysk z retrievalu (E3–E4) i z listy po scenach (E7) potwierdził się na teście. E6 i E8 nie
zmieniają testu, bo test prawie nie ma pytań, które obsługują (liczenie po nagłówkach, lista
scen jednej postaci lub przedmiotu). E9 poprawia retrieval i `list_f1`, odpowiedzi poza tym
bez zmian (`cited_recall` 0.649 → 0.630).

## Poprawność odpowiedzi na teście (ocena ręczna)

Metryki wyżej liczy kod; nie mówią, czy odpowiedź jest **poprawna**. Tę mierzy ocena arkusza
`_ocena.csv` (`poprawna` / `bledna` / `poprawna_odmowa`, `rag grade`) według tych samych zasad
dla wszystkich pomiarów: odpowiedź częściowa albo z dopisanym błędnym faktem = `bledna`, odmowa
bez sprostowania przy fałszywej przesłance = `poprawna_odmowa`.

| pomiar | poprawne | dokładność | `brak_fragmentu` | `blad_ekstrakcji` | `zla_odmowa` | `halucynacja` |
|---|---|---|---|---|---|---|
| E1_test | 20/40 | 0.50 | 11 | 8 | 1 | 0 |
| E5_test | 20/40 | 0.50 | 6 | 10 | 4 | 0 |
| **E9_test** | **21/40** | **0.53** | 5 | 10 | 3 | 1 |
| agent_test | 20/40 | 0.50 | 8 | 10 | 0 | 2 |

E1_test i E5_test ocenił człowiek z tekstem scenariusza (2026-12-16); E9_test i agent_test
(2026-12-31) – model (Claude) na podstawie odpowiedzi wzorcowej i fraz ze scen ze złotego zbioru,
według tych samych zasad, z oznaczeniem `NIEPEWNE` w `uwagach` (E9: 3 odpowiedzi, agent: 4).
Różnica 21 vs 20 to jedno pytanie – w granicach szumu (1 pytanie = 2,5 p.p.).

**Wniosek:** od E1 do E9 lepszy retrieval zmniejsza `brak_fragmentu` (11 → 5), ale liczba
poprawnych odpowiedzi praktycznie się nie zmienia – rosną błędy ekstrakcji (8 → 10): model 4b
dostaje właściwe sceny i źle z nich wyciąga odpowiedź (odwrócona kolejność zdarzeń w q145, q146,
zły powód w q140, odmowy mimo sceny w q125, q128, q139). E9 naprawia względem E5 liczenie scen
(q151, q152), psuje q129. Agent na teście ma inny rozkład błędów (brak odmów mimo sceny, więcej
scen, do których narzędzia nie dotarły), ale tę samą dokładność co E1 i E5.

## Ograniczenia

- **Mały zbiór test**: 40 pytań, 1 pytanie = 2,5 p.p.; różnice poniżej ~2 pytań to szum.
- **Zysk E6 i E8 potwierdzony tylko na dev**: reguły liczenia po nagłówkach i listy z grafu
  powstały na pytaniach dev, a test prawie nie ma takich pytań – wynik dev jest optymistyczny.
- **Heurystyki odpowiedzi** (`is_refusal`, `count_ok`, `list_f1`) nie sprawdzają treści; nie
  widzą m.in. przyjętej fałszywej przesłanki (agent na teście) – dlatego ocena ręczna wyżej.
- **Ocena E9_test i agent_test przez model**, nie człowieka (opis wyżej); przy E1_test i E5_test
  ocena ręczna ze scenariuszem.
- **Pomiary z `-dirty`**: `E9` (dev) i `E7_test` mierzono na niezacommitowanym kodzie
  (`git_commit` z `-dirty`) – według [ewaluacja.md](ewaluacja.md) nie są referencyjne; `E9_test`
  jest z czystego commita.
- **Model**: wszystko na `qwen3.5:4b-mlx`; większego modelu nie sprawdzaliśmy na wersji końcowej
  (`9b` tylko w E2), więc teza „ograniczeniem jest model” opiera się na rozkładzie błędów.
- **Graf**: przedmioty, obecność postaci i zdarzenia pochodzą z adnotacji scen przygotowanych
  przez LLM (`graph/*.jsonl`), nie wprost z tekstu scenariusza.
- **Czas**: ~50 s na pytanie (E1: ~8 s), na MacBooku; na CPU bez GPU wolniej.

## Sprawdzone i odrzucone

| zmiana | wynik (dev) |
|---|---|
| większy model `9b` (E2) | 4× wolniej, listy gorsze |
| prompty `strict`, `detail`, `partial`, `notes` | więcej fałszywych odmów niż `premise` |
| query rewriting (`QUERY_REWRITE=rewrite`, `hyde`) | R@5 bez zysku albo gorzej, +1 wywołanie LLM |
| agent z narzędziami (`rag agent`) | refusal_ok 0.925 → 0.742, count_ok 0.80 → 0.40 względem E6 |
| podpowiedzi agenta (`AGENT_HINTS=on`) | ~0 względem agenta |
| druga próba po odmowie (`REFUSAL_RETRY=top`) | ~0 |
| kontekst w kolejności scen (`CONTEXT_ORDER=scene`) | mieszany (na 20 pytaniach), wstrzymane |
| sceny z grafu zamiast retrievalu (`GRAPH_ANSWERS=expand`) | na 18 pytaniach lepsze cytaty, ale 3 pytania gorzej |
| opis zdarzeń dla cross-encodera (`EVENT_RERANK=prefix`) | R@5 0.797 → 0.813, ale refusal_ok 0.942 → 0.925, list_f1 0.734 → 0.655 |

## Wnioski

1. **Najwięcej dał retrieval**: hybrid search i reranking (E3–E4) podniosły R@5 z 0.57 do 0.79
   i ten zysk utrzymał się na teście.
2. **Pytania o liczbę i listy scen najlepiej rozwiązuje kod**, nie model: liczenie po nagłówkach
   (E6), osobna ocena każdej sceny (E7) i listy z grafu (E8) podniosły `count_ok` z 0.10 do 0.95.
3. **Graf pomaga w retrievalu, mniej w odpowiedziach**: zdarzenia (E9) dają lepsze sceny w
   kontekście, ale model 4b tylko częściowo zamienia to na lepsze odpowiedzi – to on jest teraz
   głównym ograniczeniem (`EVENT_RERANK` poprawił ranking, a pogorszył odpowiedzi).
4. **Koszt**: wersja końcowa odpowiada w ~50 s na pytanie (E1: ~8 s); większość czasu to
   cross-encoder na CPU i dodatkowe wywołania LLM przy listach i pytaniach dwuczęściowych.
5. **Poprawność odpowiedzi na teście nie wzrosła** (E1 0.50 → E9 0.53, w granicach szumu,
   [ocena ręczna](#poprawność-odpowiedzi-na-teście-ocena-ręczna)): system coraz lepiej znajduje
   sceny, ale model 4b nie zamienia tego na więcej poprawnych odpowiedzi.
6. **Agent z narzędziami (etap E3 kursu)** przy 4b nie zastępuje potoku: na dev gorszy we
   wszystkich metrykach poza fałszywą przesłanką, na teście ta sama dokładność co E1 (0.50).

Włączenie wersji końcowej: [uruchomienie.md](uruchomienie.md) (gotowy `.env.e9.example`, także
na Windowsie / bez GPU), lista zmiennych w
[schematy.md](schematy.md#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa).
