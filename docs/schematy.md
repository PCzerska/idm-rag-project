# Schematy kolejnych wersji systemu

Jak zmieniał się przepływ pytania przez system „Ministranci” od wersji bazowej (E1) do
końcowej (E9): E1–E7 to RAG na chunkach scen, E8–E9 dokładają graf scenariusza (GraphRAG). Na każdym schemacie **pogrubiona ramka** oznacza to, co doszło w tej wersji.
Wyniki pomiarów: [zestawienie.md](zestawienie.md), szczegóły modułów:
[przeplyw_danych.md](przeplyw_danych.md).

| wersja | co doszło | ustawienia w `.env` | R@5 | MRR | refusal_ok | s/pytanie |
|---|---|---|---|---|---|---|
| [E1](#e1--e2-wersja-bazowa-starter) | starter na scenach scenariusza | (domyślne) | 0.569 | 0.683 | 0.792 | 8.4 |
| [E2](#e1--e2-wersja-bazowa-starter) | większy LLM (`qwen3.5:9b`) | `LLM_MODEL` | 0.575 | 0.683 | 0.800 | 50.1 |
| [E3](#e3-hybrid-search--filtr-scen) | hybrid (dense + BM25) i filtr scen | `RETRIEVAL=hybrid`, `SCENE_FILTER=pin` | 0.703 | 0.822 | 0.850 | 8.7 |
| [E4](#e4-reranking-cross-encoderem) | reranking cross-encoderem | `RERANK=cross` | 0.787 | 0.911 | 0.883 | 27.5 |
| [E5](#e5-prompt-premise) | prompt `premise` | `PROMPT=premise` | 0.787 | 0.911 | 0.917 | 29.6 |
| [E6](#e6-liczenie-scen-w-kodzie) | liczenie scen w kodzie | `SCENE_COUNT=meta` | 0.787 | 0.916 | 0.925 | 21.9 |
| [E7](#e7-osobne-pytanie-do-każdej-sceny-i-rozbijanie-pytań-wersja-końcowa-etapu-chunków) | osobne pytanie do każdej sceny, rozbijanie pytań dwuczęściowych | `LIST_MODE=per_scene`, `SPLIT_QUESTIONS=llm` | 0.787 | 0.916 | 0.933 | 36.4 |
| [E8](#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa) | listy scen z grafu (kod, bez LLM) | `GRAPH_ANSWERS=lists` | 0.787 | 0.916 | 0.933 | 36.2 |
| [**E9**](#e8--e9-graphrag--scenariusz-jako-graf-wersja-końcowa) | sceny zdarzeń z grafu jako kandydaci retrievalu – **wersja końcowa** | `GRAPH_EVENTS=fuse`, `EVENT_TOP=10` | 0.797 | 0.933 | 0.942 | 50.4 |

Wyniki na 120 pytaniach `dev`; E1 w wierszu to E1mlx (`qwen3.5:4b-mlx`, jak E3–E5), E2 mierzony
na innym tagu modelu. Na zbiorze `test` (40 pytań): E1 R@5 0.694, E5 0.807, E9 0.834;
refusal_ok E6 0.825, E7–E9 0.875
([dev a test](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).

## Indeks: wspólny dla wszystkich wersji

Scenariusz dzieli na sceny `prepare_data.py`; ingest wczytuje gotowe chunki. Od E3 ten sam ingest zapisuje też wektor sparse BM25
(ponowny ingest z `--recreate`), więc wszystkie wersje działają na jednej kolekcji.

```mermaid
flowchart LR
    PDF[/"scenariusz.pdf<br>data/raw/"/] --> PREP["prepare_data.py<br>+ screenplay.py<br>podział na sceny,<br>linia Postacie:"]
    PREP --> AUD{"audyt danych<br>osobowych"}
    AUD -- "trafienia → kod 1" --> STOP(["popraw dane"])
    AUD -- "czysto" --> JSONL[/"chunks.jsonl<br>140 chunków<br>1 scena = 1 chunk"/]
    JSONL --> LOAD["ingest.py →<br>prepared.load_prepared"]
    LOAD --> EMB["embed_documents<br>qwen3-embedding:0.6b<br>(Ollama)"]
    LOAD --> BM25["sparse.py<br>BM25: tf z normalizacją<br>długości (od E3)"]
    EMB --> Q[("Qdrant<br>scenariusz_sceny")]
    BM25 --> Q
    Q -.- PAY["payload: text, scena, obiekt,<br>wn_pl, pora, strona, postacie,<br>source_ids = scenariusz#35;sN<br>+ indeksy payloadu"]
```

## E1 / E2: wersja bazowa (starter)

Pytanie → embedding → 5 najbliższych scen (cosinus) → LLM z promptem `base`. Odpowiedź jako
structured output (`Answer`: tekst + numery fragmentów); źródła z numerów mapuje kod, odmowę
rozpoznaje kod (`is_refusal`). E2 różni się tylko modelem (`qwen3.5:9b`): lepsze cytowania,
gorsze listy, 4× wolniej – błędy są głównie w retrievalu, więc dalej `4b`.

```mermaid
flowchart LR
    U(["pytanie"]) --> E["embed_query<br>qwen3-embedding:0.6b<br>+ instrukcja zapytania"]
    E --> D["Qdrant: dense<br>cosinus, top-5"]
    D --> P["prompt base<br>5 scen [1]…[5]"]
    U --> P
    P --> L["LLM qwen3.5:4b<br>(E2: 9b)<br>complete_structured"]
    L --> A["Answer<br>tekst + citations"]
    A --> R["kod: cited_hits → źródła<br>is_refusal → odmowa?"]
    R --> O(["odpowiedź z cytatami"])
```

**Słabości** (z [omówienia E1](zloty_zbior.md#wyniki-e1)): numer sceny w pytaniu („scena 40A”)
i nazwy przedmiotów giną w embeddingu całej sceny; pytania o kilka scen i agregacje mają
niski recall.

## E3: hybrid search + filtr scen

Dwie zmiany w retrievalu, generacja bez zmian:

- **hybrid** – Qdrant w jednym zapytaniu liczy ranking dense i ranking BM25 (dosłowne słowa:
  „ornat”, „radiowóz”, „BAZA”) i łączy je fuzją RRF;
- **filtr scen `pin`** – numery scen z pytania (`query_parse.py`: „sceny 43–46”, „13A”, „117*”)
  wyciągane są osobnym zapytaniem z filtrem `scena` i idą na początek; resztę top-5 dopełnia
  zwykłe wyszukiwanie.

```mermaid
flowchart LR
    U(["pytanie"]) --> E["embed_query"]
    U --> S["sparse.py<br>tokeny BM25<br>(scn117 dla 117*/117**)"]:::nowe
    U --> QP["query_parse.py<br>numery scen<br>z pytania"]:::nowe
    E --> H
    S --> H
    subgraph H ["Qdrant: jedno zapytanie (hybrid.py)"]
        direction TB
        PD["prefetch dense"] --> F["fuzja RRF<br>Σ 1/(60+pozycja)"]
        PB["prefetch bm25<br>(idf liczy Qdrant)"] --> F
    end
    QP --> PIN["SCENE_FILTER=pin<br>filtr scena ∈ {…}<br>→ na początek"]:::nowe
    F --> M["top-5:<br>przypięte sceny<br>+ dopełnienie z RRF"]
    PIN --> M
    M --> G["prompt base → LLM 4b-mlx<br>→ Answer → is_refusal"]
    G --> O(["odpowiedź"])
    style H stroke-width:3px
    classDef nowe stroke-width:3px
```

**Efekt** (E1mlx → E3): R@5 0.569 → 0.703, MRR 0.683 → 0.822, fałszywe odmowy 0.24 → 0.16.
Najwięcej zyskują pytania o przedmioty i agregacje (BM25). Koszt: ~0 (BM25 w tym samym
zapytaniu do Qdranta).

## E4: reranking cross-encoderem

Zamiast 5 kandydatów retrieval zwraca **20**, a cross-encoder ocenia każdą parę (pytanie,
scena) razem – dokładniej niż porównanie dwóch osobnych embeddingów. Przypięte sceny zostają na
początku, resztę porządkuje wynik cross-encodera.

```mermaid
flowchart LR
    U(["pytanie"]) --> RET["retrieval jak w E3<br>hybrid + pin<br>ale top-20"]
    RET --> C["20 kandydatów"]:::nowe
    C --> X["rerank.py<br>cross-encoder<br>bge-reranker-v2-m3-int8<br>(fastembed, CPU,<br>512 tokenów)"]:::nowe
    U --> X
    X --> K["top-5:<br>przypięte sceny,<br>potem malejąco<br>po score"]:::nowe
    K --> G["prompt base → LLM 4b-mlx<br>→ Answer → is_refusal"]
    G --> O(["odpowiedź"])
    classDef nowe stroke-width:3px
```

**Efekt** (E3 → E4): R@5 0.703 → 0.787, MRR 0.822 → 0.911, list_f1 0.45 → 0.65, fałszywe
odmowy 0.16 → 0.11. Koszt: +11–19 s na pytanie (CPU). Nowy problem: przy pytaniach bez
odpowiedzi trafniejszy, „bliski” kontekst kusi model do zmyśleń (correct_refusal 0.93 → 0.87).

## E5: prompt `premise`

Retrieval jak w E4. Zmienia się prompt: dochodzi zasada o pytaniach z błędnym założeniem
(najpierw sprostowanie tym, co jest w kontekście). Kod rozpoznający odmowy (`is_refusal`)
dostał nowe formuły („nie ma podanej…”, „tekst nie precyzuje…”).

```mermaid
flowchart LR
    U(["pytanie"]) --> RET["hybrid + pin<br>→ 20 kandydatów"]
    RET --> X["cross-encoder<br>→ top-5"]
    U --> X
    X --> P["prompt base<br>+ RULE_PREMISE"]:::nowe
    U --> P
    P --> L["LLM qwen3.5:4b-mlx<br>complete_structured"]
    L --> A["Answer"]
    A --> R["is_refusal<br>+ nowe formuły odmowy"]:::nowe
    R --> O(["odpowiedź z cytatami"])
    classDef nowe stroke-width:3px
```

**Efekt** (E4 → E5): refusal_ok 0.883 → 0.917, correct_refusal 0.87 → 1.00 (brak zmyśleń
w pytaniach bez odpowiedzi), list_f1 0.65 → 0.72. Na zbiorze `test` poprawa odmów się nie
potwierdziła ([zestawienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).

Włączenie E5 w `.env`:

```bash
RETRIEVAL=hybrid
SCENE_FILTER=pin
RERANK=cross
PROMPT=premise
```

## E6: liczenie scen w kodzie

Konfiguracja E5 plus `SCENE_COUNT=meta`. Pytanie „ile scen…” o nagłówki (miejsce, pora dnia,
wnętrze/plener, litera w numerze) omija retrieval i LLM: kod przegląda metadane wszystkich 140 scen
i wymienia policzone sceny z cytatami. Pytanie, w którym kod nie rozumie choć jednego słowa
(np. o treść sceny), idzie ścieżką E5.

```mermaid
flowchart LR
    U(["pytanie"]) --> C{"scene_count:<br>„ile scen…”<br>o nagłówki?"}:::nowe
    C -- "tak" --> M["metadane wszystkich scen<br>obiekt, pora, wn_pl"]:::nowe
    M --> O1(["liczba + lista scen<br>z cytatami, bez LLM"]):::nowe
    C -- "nie" --> E5["ścieżka E5:<br>hybrid + pin → rerank<br>→ prompt premise → LLM"]
    E5 --> O(["odpowiedź z cytatami"])
    classDef nowe stroke-width:3px
```

**Efekt** (E5 → E6, dev): `count_ok` 0.10 → 0.80 (16 pytań policzonych przez kod, wszystkie
poprawne), refusal_ok 0.917 → 0.925, citation_hit 0.838 → 0.857 (względem powtórki E5);
pozostałe różnice w granicach zmienności modelu. Na zbiorze `test` bez zmian – nie ma tam pytań
o nagłówki ([zestawienie](zestawienie.md#5-dev-a-test-e1-i-e5-na-zbiorze-test)).

Włączenie E6 w `.env`: ustawienia E5 oraz

```bash
SCENE_COUNT=meta
```

## E7: osobne pytanie do każdej sceny i rozbijanie pytań (wersja końcowa etapu chunków)

Konfiguracja E6 plus dwie nowe ścieżki generacji. Pytanie, którego odpowiedzią jest zbiór scen
(„w których / w ilu scenach…”), idzie do `scene_list.py`: model ocenia osobno każdą z 10 scen
z retrievalu (TAK/NIE + cytat), a listę i liczbę składa kod. Pytanie dwuczęściowe („…i co z nim
robi?”) idzie do `decompose.py`: LLM rozbija je na podpytania, każde ma osobny retrieval,
a odpowiedź powstaje na oryginalne pytanie ze wspólnego kontekstu. Pytanie dwuczęściowe nie trafia
do `per_scene`, więc ścieżki się nie nakładają; pozostałe pytania idą ścieżką E6.

```mermaid
flowchart LR
    U(["pytanie"]) --> C{"scene_count:<br>o nagłówki?"}
    C -- "tak" --> O1(["liczba + lista scen, bez LLM"])
    C -- "nie" --> L{"scene_list:<br>„w których / ile scen…”<br>bez drugiej części?"}:::nowe
    L -- "tak" --> R1["retrieval E6<br>→ 10 kandydatów"]
    R1 --> P["LLM osobno dla każdej sceny:<br>TAK/NIE + cytat"]:::nowe
    P --> O2(["kod składa liczbę i listę scen"]):::nowe
    L -- "nie" --> D{"decompose:<br>pytanie dwuczęściowe?"}:::nowe
    D -- "tak" --> SQ["LLM → 2–3 podpytania<br>→ retrieval dla każdego<br>→ wspólny kontekst (do 8)"]:::nowe
    D -- "nie" --> R2["retrieval E6<br>(hybrid + pin → rerank)"]
    SQ --> G["prompt premise → LLM<br>(oryginalne pytanie)"]
    R2 --> G
    G --> O(["odpowiedź z cytatami"])
    classDef nowe stroke-width:3px
```

**Efekt** (E6 → E7): dev refusal_ok 0.925 → 0.933, citation_hit 0.857 → 0.867, `count_ok`
0.80 → 0.85, `list_f1` 0.709 → 0.725; test (`E7_test`): refusal_ok 0.825 → 0.875, false_refusal 0.194 → 0.139, citation_hit 0.778 → 0.806, `count_ok` 0.33 → 0.67, `list_f1` 0.56 → 0.62 względem `E6_test`. Czas na dev 21.9 → 36.4 s na pytanie
(pytania list i dwuczęściowe ~70 s) ([omówienie](zloty_zbior.md#pomiar-łączny-e7-e6--list_modeper_scene--split_questionsllm)).

Włączenie E7 w `.env`: ustawienia E6 oraz

```bash
LIST_MODE=per_scene
SPLIT_QUESTIONS=llm
```

## Po E7: opcje dostępne, ale wyłączone domyślnie

Pełny przepływ `retrieve()` ze wszystkimi przełącznikami. Linie przerywane to opcje, które
nie weszły do konfiguracji końcowej (query rewriting – wynik negatywny) albo są używane tylko
na żądanie (filtr metadanych z CLI, filtr postaci w agencie).

```mermaid
flowchart TB
    U(["pytanie"]) --> QR{"QUERY_REWRITE"}
    QR -- "off (E5)" --> T["tekst do wyszukiwania<br>= pytanie"]
    QR -.->|"rewrite: LLM → słowa kluczowe<br>(dense i BM25)"| T
    QR -.->|"hyde: LLM → fikcyjna scena<br>(tylko dense, BM25 = pytanie)"| T
    T --> E["embedding"]
    T --> S["BM25"]
    E --> Q["Qdrant: hybrid RRF<br>+ SCENE_FILTER=pin"]
    S --> Q
    U -- "numer sceny<br>z oryginału" --> Q
    FLT["rag ask --filter<br>postacie=FILIP, strona=40..60,<br>scena=43,44 (filters.py)"] -.-> Q
    AG["agent: search_docs(postac=…)<br>(opis niżej)"] -.-> Q
    Q --> X["cross-encoder<br>(ocenia oryginalne pytanie)"]
    U --> X
    X --> G["prompt premise → LLM → Answer<br>→ is_refusal → cited_hits"]
    U --> G
    G --> O(["odpowiedź"])
```

| opcja | ustawienie | stan | wynik |
|---|---|---|---|
| query rewriting | `QUERY_REWRITE=rewrite` | wyłączone | R@5 −0.02 (z rerankingiem), gubi słowa kluczowe |
| HyDE | `QUERY_REWRITE=hyde` | wyłączone | z rerankingiem bez efektu, +1 wywołanie LLM |
| liczenie scen w kodzie | `SCENE_COUNT=meta` | w E6 | count_ok 0.10 → 0.80 na dev ([opis](zloty_zbior.md#liczenie-scen-w-kodzie-scene_countmeta)) |
| osobne pytanie do każdej sceny | `LIST_MODE=per_scene` | w E7 | count_ok 0.80 → 0.85, list_f1 0.709 → 0.725 na dev ([opis](zloty_zbior.md#osobne-pytanie-do-każdej-sceny-list_modeper_scene)) |
| kontekst w kolejności scen | `CONTEXT_ORDER=scene` | wstrzymane | mieszany na 20 pytaniach `ciaglosc_przedmiotu`: pytania o przebieg lepiej, `list_f1` 0.71 → 0.57 ([opis](zloty_zbior.md#kontekst-w-kolejności-scen-context_orderscene--wynik-mieszany)) |
| druga próba po odmowie | `REFUSAL_RETRY=top` | odrzucone | ~0 na 24 pytaniach z odmową: przyjęta 1 z 8 prób, poprawne odmowy bez zmian ([opis](zloty_zbior.md#druga-próba-po-odmowie-refusal_retrytop--wynik-zerowy)) |
| rozbijanie pytań dwuczęściowych | `SPLIT_QUESTIONS=llm` | w E7 | na 22 pytaniach dwuczęściowych: false_refusal 0.091 → 0.045, citation_hit 0.818 → 0.909 ([opis](zloty_zbior.md#rozbijanie-pytań-dwuczęściowych-split_questionsllm)) |
| pomiar łączny E7 | `LIST_MODE=per_scene` + `SPLIT_QUESTIONS=llm` | w E7 (wersja końcowa etapu chunków) | dev: refusal_ok 0.925 → 0.933, `count_ok` 0.80 → 0.85; test: refusal_ok 0.825 → 0.875, `count_ok` 0.33 → 0.67; czas 21.9 → 36.4 s ([opis](zloty_zbior.md#pomiar-łączny-e7-e6--list_modeper_scene--split_questionsllm)) |
| filtr metadanych | `rag ask --filter pole=wartość` | na żądanie | warunek przed rankingiem (AND), nie mierzony w `eval` |
| filtr postaci w agencie | `search_docs(postac=…)` | w agencie | mierzony razem z agentem (wiersz niżej) |
| agent z narzędziami | `rag agent`, `rag eval --agent` | odrzucony przy 4b | refusal_ok 0.925 → 0.742, `count_ok` 0.80 → 0.40 na dev, na teście remis w ocenie ręcznej ([opis](#agent-z-narzędziami-etap-e3-kursu-zmierzony-odrzucony-przy-4b)) |
| podpowiedzi agenta | `AGENT_HINTS=on` | odrzucone | względem agenta: `count_ok` 0.40 → 0.55, refusal_ok 0.742 → 0.733 – dalej daleko za E7 ([opis](zloty_zbior.md#podpowiedzi-agenta-agent_hintson--wynik-negatywny)) |

## Agent z narzędziami (etap E3 kursu; zmierzony, odrzucony przy 4b)

Zamiast stałego potoku model sam wybiera narzędzia i może wywołać kilka po kolei (limit 6 wywołań
modelu). „E3” to etap kursu, nie wersja E3 projektu. Opis narzędzi:
[przeplyw_danych.md](przeplyw_danych.md#agent-z-narzędziami-rag-agent-rag-eval---agent).

```mermaid
flowchart LR
    U(["pytanie"]) --> A{"agent (LLM)<br>wybiera narzędzie"}:::nowe
    A -->|"ogólne pytanie"| SD["search_docs<br>ścieżka E6: hybrid + pin<br>→ rerank, top-k ≤ 8"]
    A -->|"numer sceny"| GS["get_scene<br>pełna scena<br>(117 → 117*, 117**)"]:::nowe
    A -->|"w ilu scenach…"| FS["find_scenes<br>WSZYSTKIE sceny z frazą /<br>postacią / WN-PL / porą"]:::nowe
    SD --> A
    GS --> A
    FS --> A
    A -->|"koniec"| O(["odpowiedź<br>z numerami scen"])
    classDef nowe stroke-width:3px
```

**Efekt** (E6 → agent, dev, `eval/baseline/agent.*`): refusal_ok 0.925 → 0.742, false_refusal
0.086 → 0.276, `count_ok` 0.80 → 0.40, `list_f1` 0.71 → 0.31, 21.9 → 26.4 s na pytanie; lepiej
tylko przy fałszywej przesłance (0.20 → 0.60). Agent zwykle kończy po jednym wywołaniu,
a `find_scenes` przy frazie spoza tekstu zwraca 0 scen
([omówienie](zloty_zbior.md#agent-z-narzędziami-rag-eval---agent--wynik-negatywny-przy-4b)).
Agent nie wszedł do wersji końcowej (E6, potem E7 i E9).

## E8 / E9: GraphRAG – scenariusz jako graf (wersja końcowa)

Obok chunków w Qdrancie scenariusz jest **grafem wiedzy** (`networkx`, w pamięci): węzły to
sceny, postacie, miejsca, przedmioty, fragmenty treści (kwestie, opisy akcji) i zdarzenia,
a krawędzie mówią, kto mówi / jest obecny w scenie, gdzie pojawia się przedmiot, co następuje po
czym i które zdarzenie powoduje które. Opis etapów: [przeplyw_danych.md](przeplyw_danych.md#graf-scenariusza-z-metadanych-graphpy-graphrag-etap-1),
lista zadań: [TODO](TODO.md#graphrag--scenariusz-jako-graf-zrobione-wersja-końcowa-e9).

Budowa grafu (przy każdym uruchomieniu, bez LLM i bez Qdranta):

```mermaid
flowchart LR
    CH["chunks.jsonl<br>(140 scen)"] --> MD["etap 1: metadane<br>postacie, obiekt, kolejność"]:::nowe
    EN["graph/encje_sceny.jsonl<br>(adnotacja Claude)"] --> E2["etap 2: obecne / wspomniane<br>postacie, przedmioty"]:::nowe
    CH --> TX["etap 4: kwestie i opisy akcji<br>(tekst odtwarzalny z grafu)"]:::nowe
    ZD["graph/zdarzenia_sceny.jsonl<br>(adnotacja Claude)"] --> E5["etap 5: 216 zdarzeń<br>ROBI, DOTYCZY, OPISUJE, POWODUJE"]:::nowe
    MD --> GR[("graf scenariusza")]
    E2 --> GR
    TX --> GR
    E5 --> GR
    classDef nowe stroke-width:3px
```

Odpowiadanie w E9 (pogrubione: E8 – listy z grafu, E9 – zdarzenia w retrievalu):

```mermaid
flowchart LR
    U(["pytanie"]) --> C{"scene_count:<br>o nagłówki?"}
    C -- "tak" --> O1(["liczba + lista scen, bez LLM"])
    C -- "nie" --> GA{"graph_answers:<br>„w których / w ilu scenach<br>jest X” (1 encja)?"}:::nowe
    GA -- "tak" --> O3(["lista i liczba scen z grafu,<br>bez retrievalu i LLM"]):::nowe
    GA -- "nie" --> P["ścieżki E7: per_scene /<br>podpytania / zwykła"]
    P --> R["retrieval: hybrid + pin<br>→ 20 kandydatów"]
    U --> EV["embedding pytania vs opisy zdarzeń<br>→ 10 zdarzeń (+ przyczyny w „dlaczego”)"]:::nowe
    EV --> F["+ sceny tych zdarzeń<br>(do 30 kandydatów)"]:::nowe
    R --> F
    F --> X["cross-encoder → top-k"]
    X --> G["prompt premise → LLM"]
    G --> O(["odpowiedź z cytatami"])
    classDef nowe stroke-width:3px
```

**Efekt** (dev): E7 → E8 `count_ok` 0.85 → 0.95, `list_f1` 0.725 → 0.747; E8 → E9 R@5
0.787 → 0.797, refusal_ok 0.933 → 0.942, false_refusal 0.076 → 0.067, citation_hit
0.876 → 0.905, `cited_recall` 0.751 → 0.784, `list_f1` 0.747 → 0.734; czas 36 → 50 s na
pytanie. Test (`E9_test` względem `E7_test`/`E8_test`): R@5 0.807 → 0.834, `list_f1`
0.615 → 0.648, pozostałe metryki odpowiedzi bez zmian poza `cited_recall` 0.649 → 0.630
([zestawienie](zestawienie.md#2-generacja-pełny-pipeline)).

Włączenie E9 w `.env`: ustawienia E7 oraz

```bash
GRAPH_ANSWERS=lists
GRAPH_EVENTS=fuse
EVENT_TOP=10
```

Pełna konfiguracja E9 (razem z ustawieniami E3–E7):

```bash
RETRIEVAL=hybrid
SCENE_FILTER=pin
RERANK=cross
PROMPT=premise
SCENE_COUNT=meta
LIST_MODE=per_scene
SPLIT_QUESTIONS=llm
GRAPH_ANSWERS=lists
GRAPH_EVENTS=fuse
EVENT_TOP=10
```

| opcja grafu | ustawienie | stan | wynik |
|---|---|---|---|
| listy scen z grafu | `GRAPH_ANSWERS=lists` | w E8/E9 | 6 pytań dev bez LLM, wszystkie poprawne; na teście 1 pytanie |
| sceny z grafu jako kontekst pytań o przebieg | `GRAPH_ANSWERS=expand` | eksperyment | 18 pytań dev: `cited_recall` 0.60 → 0.76, ale 3 pytania gorzej |
| zdarzenia w retrievalu | `GRAPH_EVENTS=fuse`, `EVENT_TOP=10` | w E9 | jak wyżej |
| opis zdarzeń dla cross-encodera | `EVENT_RERANK=prefix` | odrzucone | R@5 0.797 → 0.813, ale refusal_ok 0.942 → 0.925, `list_f1` 0.734 → 0.655 |
