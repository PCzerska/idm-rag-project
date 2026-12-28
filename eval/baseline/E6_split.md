# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_split-llm_wybrane · 20261228-202212

## Eksperyment

| parametr | wartość |
|---|---|
| złoty zbiór | `eval/pytania.jsonl` |
| część zbioru | `dev` |
| kolekcja | `scenariusz_sceny` |
| chunking (z kolekcji) | `prepared` |
| liczba chunków | `140` |
| model embeddingów | `qwen3-embedding:0.6b` |
| query instruction | `Given a question, retrieve passages from the documents that answer it` |
| embeddingi w kolekcji | `qwen3-embedding:0.6b` |
| top-k (kontekst) | `5` |
| retrieval (RETRIEVAL) | `hybrid` |
| filtr scen (SCENE_FILTER) | `pin` |
| reranking (RERANK) | `cross` |
| model rerankingu | `BAAI/bge-reranker-v2-m3-int8` |
| kandydaci do rerankingu | `20` |
| query rewriting (QUERY_REWRITE) | `off` |
| LLM | `qwen3.5:4b-mlx` |
| temperature | `0.0` |
| reasoning effort | `none` |
| structured output | `prompt` |
| prompt (PROMPT) | `premise` |
| liczenie scen (SCENE_COUNT) | `meta` |
| listy scen (LIST_MODE) | `off` |
| kolejność kontekstu (CONTEXT_ORDER) | `rank` |
| druga próba po odmowie (REFUSAL_RETRY) | `off` |
| rozbijanie pytań (SPLIT_QUESTIONS) | `llm` |
| commit | `5f511a4` |
| tylko pytania (--ids) | `q001,q004,q021,q023,q033,q041,q043,q049,q050,q053,q054,q076,q082,q083,q084,q087,q088,q092,q093,q094,q098,q099` |
| użyte tryby structured output | `{'prompt': 22}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | Gdzie dzieje się scena 1 i czy to wnętrze, czy plener? | 1.00 | 1.00 | 1.00 | 1.00 | 9206 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 58.84 |
| q004 | Kto w scenie 4 chce zapalić papierosa i kto mu go wyciąga z ust? | 1.00 | 1.00 | 1.00 | 1.00 | 5140 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 48.86 |
| q021 | co tam ministranci wcinają jak z butli pod kościołem i ile to ma procent? | 1.00 | 1.00 | 1.00 | 1.00 | 4711 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 71.34 |
| q023 | kim jest ten Długi i co on robi w tych szatniach? | 0.33 | 1.00 | 1.00 | 1.00 | 7459 | ✓ | ✗ | ✓ | 0.33 | ✓ | – | – | – | ✗ | 53.53 |
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 1.00 | 1.00 | 1.00 | 1.00 | 6145 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 66.41 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.50 | 0.75 | 1.00 | 2969 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | – | – | ✗ | 66.05 |
| q043 | Jak Filip i ministranci straszą Ojca Dominiki przez domofon i kto mówi do słuchawki? | 1.00 | 1.00 | 1.00 | 1.00 | 7515 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 61.70 |
| q049 | Ile ojciec Gucciego daje na potrzebujących i ile kieszonkowego dostaje Gucci? | 1.00 | 1.00 | 1.00 | 1.00 | 6433 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 65.65 |
| q050 | Jaki jest wynik zawodów w scenie 1 i dlaczego ministranci zaczynają się bić? | 1.00 | 1.00 | 1.00 | 1.00 | 10803 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 89.74 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 0.00 | 5410 | ✗ | ✓ | ✗ | 0.00 | ✓ | – | – | – | ✗ | 68.67 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 3903 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 74.03 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 3603 | ✓ | ✗ | ✓ | 0.40 | ✓ | 1.00 | 0.40 | 0.57 | ✗ | 101 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | ✓ | 0.67 | ✓ | – | – | – | ✗ | 107 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 1.00 | 2290 | ✓ | ✗ | ✓ | 0.60 | ✓ | – | – | – | ✗ | 80.23 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.50 | 0.50 | 0.50 | 1.00 | 5305 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 82.74 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 1.00 | 2641 | ✓ | ✗ | ✓ | 0.50 | ✓ | 1.00 | 0.50 | 0.67 | ✗ | 74.96 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.50 | 1.00 | 1.00 | 1.00 | 7168 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 91.28 |
| q092 | Jaką karę dostają ministranci od Proboszcza po bójce na zawodach i gdzie widać jej wykonanie? | 0.33 | 0.33 | 0.33 | 1.00 | 5057 | ✓ | ✗ | ✗ | 0.00 | ✓ | – | – | – | ✗ | 111 |
| q093 | Co się dzieje z kopertą, którą Filip daje Dominice, i jakie to ma skutki? | 0.33 | 0.33 | 0.33 | 1.00 | 4478 | ✓ | ✗ | ✓ | 0.67 | ✗ | – | – | – | ✗ | 132 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.00 | 0.00 | 0.00 | 0.00 | 9142 | ✓ | ✗ | ✓ | 0.17 | ✓ | – | – | – | ✗ | 75.78 |
| q098 | Jak przebiega procesja z sceny 117 i dlaczego zmienia kierunek? | 0.50 | 1.00 | 1.00 | 1.00 | 3039 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 63.70 |
| q099 | Czy Filip usuwa nagrania spowiedzi i czy to kończy cały wątek z podsłuchiwaniem? | 0.33 | 0.33 | 0.33 | 1.00 | 5095 | ✓ | ✗ | ✓ | 0.33 | ✓ | – | – | – | ✗ | 53.77 |
| **średnia** | 22 pytań | **0.54** | **0.69** | **0.73** | **0.91** | **5518** | **0.95** | **0.04** | **0.91** | **0.69** | **0.95** | **1.00** | **0.45** | **0.62** | **0.00** | **77.16** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ciaglosc_przedmiotu | 8 | 0.35 | 0.59 | 0.66 | 0.88 | 4276 | 0.88 | 0.12 | 0.88 | 0.65 | 1.00 | 1.00 | 0.45 | 0.62 | 0.00 | 84.95 |
| fakt_jedna_scena | 2 | 1.00 | 1.00 | 1.00 | 1.00 | 7173 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | – | – | – | 0.00 | 53.85 |
| kilka_zrodel | 10 | 0.57 | 0.65 | 0.68 | 0.90 | 6068 | 1.00 | 0.00 | 0.90 | 0.67 | 0.90 | – | – | – | 0.00 | 78.54 |
| potoczne_parafrazy | 2 | 0.67 | 1.00 | 1.00 | 1.00 | 6085 | 1.00 | 0.00 | 1.00 | 0.67 | 1.00 | – | – | – | 0.00 | 62.44 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| latwe | 4 | 0.83 | 1.00 | 1.00 | 1.00 | 6629 | 1.00 | 0.00 | 1.00 | 0.83 | 1.00 | – | – | – | 0.00 | 58.14 |
| srednie | 7 | 0.75 | 0.79 | 0.82 | 0.86 | 6168 | 0.86 | 0.14 | 0.86 | 0.79 | 1.00 | – | – | – | 0.00 | 70.32 |
| trudne | 11 | 0.30 | 0.52 | 0.57 | 0.91 | 4701 | 1.00 | 0.00 | 0.91 | 0.58 | 0.91 | 1.00 | 0.45 | 0.62 | 0.00 | 88.42 |
