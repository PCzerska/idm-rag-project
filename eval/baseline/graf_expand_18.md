# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_lista-per_scene_graf-expand_split-llm_wybrane · 20261229-154943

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
| listy scen (LIST_MODE) | `per_scene` |
| odpowiedzi z grafu (GRAPH_ANSWERS) | `expand` |
| kandydaci dla LIST_MODE | `10` |
| kolejność kontekstu (CONTEXT_ORDER) | `rank` |
| druga próba po odmowie (REFUSAL_RETRY) | `off` |
| rozbijanie pytań (SPLIT_QUESTIONS) | `llm` |
| commit | `f86f00d` |
| tylko pytania (--ids) | `q031,q040,q041,q051,q052,q053,q054,q055,q067,q068,q069,q076,q077,q078,q081,q082,q083,q087` |
| użyte tryby structured output | `{'graph': 6, 'graph+prompt': 12}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q031 | W których scenach Błażejek pojawia się jako postać (nie tylko we wzmiance)? | 0.25 | 0.75 | 0.75 | 1.00 | 3767 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 0.12 |
| q040 | W których scenach ministranci planują i wykonują „nauczkę” dla Hejterki? | 0.25 | 0.50 | 0.50 | 1.00 | 4400 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | 1.00 | 0.50 | 0.67 | ✗ | 11.38 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.50 | 0.75 | 1.00 | 2969 | ✗ | ✓ | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 10.79 |
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 1.00 | 8517 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 0.06 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.50 | 1.00 | 1.00 | 1.00 | 4802 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 11.32 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 0.00 | 5410 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 15.57 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 3903 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 15.69 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 1.00 | 1.00 | 1.00 | 1.00 | 3670 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 0.08 |
| q067 | W ilu scenach pojawia się kominiarka (w dowolnej formie wyrazu)? | 0.10 | 0.30 | 0.50 | 1.00 | 2811 | ✓ | ✗ | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.03 |
| q068 | W ilu scenach pojawia się koperta z pieniędzmi? | 0.09 | 0.27 | 0.45 | 1.00 | 2072 | ✓ | ✗ | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q069 | W ilu scenach występuje kamerka (ta malutka z konfesjonału)? | 0.12 | 0.38 | 0.62 | 1.00 | 4184 | ✓ | ✗ | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 3603 | ✓ | ✗ | ✓ | 0.60 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 14.77 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.25 | 0.25 | 0.25 | 1.00 | 3815 | ✓ | ✗ | ✓ | 0.75 | ✓ | – | – | – | – | ✗ | 11.05 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.38 | 0.62 | 1.00 | 6848 | ✓ | ✗ | ✓ | 0.62 | ✓ | – | – | – | – | ✗ | 26.95 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.25 | 0.75 | 1.00 | 1.00 | 2727 | ✓ | ✗ | ✓ | 0.75 | ✓ | – | 0.00 | 0.00 | 0.00 | ✗ | 19.08 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 19.21 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 1.00 | 2290 | ✓ | ✗ | ✓ | 0.60 | ✓ | – | – | – | – | ✗ | 18.11 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 1.00 | 2641 | ✓ | ✗ | ✓ | 0.33 | ✓ | – | 1.00 | 0.33 | 0.50 | ✗ | 20.64 |
| **średnia** | 18 pytań | **0.30** | **0.57** | **0.68** | **0.94** | **4018** | **0.94** | **0.06** | **0.94** | **0.76** | **1.00** | **1.00** | **0.86** | **0.60** | **0.68** | **0.00** | **10.83** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 3 | 0.10 | 0.32 | 0.53 | 1.00 | 3022 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | – | – | – | 0.00 | 0.02 |
| ciaglosc_przedmiotu | 12 | 0.37 | 0.63 | 0.72 | 0.92 | 4343 | 1.00 | 0.00 | 1.00 | 0.76 | 1.00 | – | 0.80 | 0.55 | 0.61 | 0.00 | 14.38 |
| kilka_zrodel | 3 | 0.25 | 0.58 | 0.67 | 1.00 | 3712 | 0.67 | 0.33 | 0.67 | 0.50 | 1.00 | – | 1.00 | 0.75 | 0.83 | 0.00 | 7.43 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| srednie | 8 | 0.47 | 0.72 | 0.75 | 0.88 | 4680 | 0.88 | 0.12 | 0.88 | 0.75 | 1.00 | – | 1.00 | 0.88 | 0.92 | 0.00 | 8.13 |
| trudne | 10 | 0.17 | 0.46 | 0.62 | 1.00 | 3488 | 1.00 | 0.00 | 1.00 | 0.77 | 1.00 | 1.00 | 0.67 | 0.24 | 0.36 | 0.00 | 12.99 |
