# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_ctx-scene_wybrane · 20261228-215000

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
| kolejność kontekstu (CONTEXT_ORDER) | `scene` |
| druga próba po odmowie (REFUSAL_RETRY) | `off` |
| rozbijanie pytań (SPLIT_QUESTIONS) | `off` |
| commit | `0f68bd4` |
| tylko pytania (--ids) | `q051,q052,q053,q054,q055,q076,q077,q078,q079,q080,q081,q082,q083,q084,q085,q086,q087,q088,q089,q090` |
| użyte tryby structured output | `{'prompt': 20}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 1.00 | 8517 | ✓ | ✗ | ✓ | 1.00 | ✓ | 1.00 | 1.00 | 1.00 | ✗ | 19.82 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.50 | 1.00 | 1.00 | 1.00 | 4802 | ✓ | ✗ | ✓ | 0.50 | ✓ | 0.50 | 0.50 | 0.50 | ✗ | 18.67 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 0.00 | 5410 | ✓ | ✗ | ✗ | 0.00 | ✓ | – | – | – | ✗ | 22.51 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 3903 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 15.24 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 1.00 | 1.00 | 1.00 | 1.00 | 3670 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 17.49 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 3603 | ✓ | ✗ | ✓ | 0.20 | ✓ | 0.00 | 0.00 | 0.00 | ✗ | 15.98 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.25 | 0.25 | 0.25 | 1.00 | 3815 | ✓ | ✗ | ✓ | 0.25 | ✓ | – | – | – | ✗ | 17.94 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.38 | 0.62 | 1.00 | 6848 | ✓ | ✗ | ✓ | 0.62 | ✓ | – | – | – | ✗ | 29.24 |
| q079 | Co się dzieje z koszykiem ze zbiórki ministrantów — od zbierania do momentu, gdy pieniądze znikają? | 0.25 | 0.75 | 1.00 | 1.00 | 4194 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 25.25 |
| q080 | Ile pieniędzy ministranci mają po pierwszej akcji, a ile po drugiej i skąd się wzięła druga suma? | 0.33 | 0.67 | 0.67 | 1.00 | 5392 | ✓ | ✗ | ✓ | 0.33 | ✓ | – | – | – | ✗ | 24.34 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.25 | 0.75 | 1.00 | 1.00 | 2727 | ✓ | ✗ | ✓ | 1.00 | ✓ | 0.80 | 1.00 | 0.89 | ✗ | 24.78 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | ✓ | 1.00 | ✓ | – | – | – | ✗ | 25.83 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 1.00 | 2290 | ✓ | ✗ | ✓ | 0.80 | ✓ | – | – | – | ✗ | 24.83 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.50 | 0.50 | 0.50 | 1.00 | 5305 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | – | – | ✗ | 24.82 |
| q085 | Jak zmienia się wygląd siniaków Dominiki w kolejnych scenach? | 0.20 | 0.40 | 0.40 | 1.00 | 7300 | ✓ | ✗ | ✓ | 0.40 | ✓ | 1.00 | 0.40 | 0.57 | ✗ | 29.52 |
| q086 | Co dzieje się z nagraniem spowiedzi Ojca Dominiki — od oglądania do próby nagrania go ponownie? | 0.33 | 0.33 | 0.33 | 1.00 | 5657 | ✓ | ✗ | ✓ | 0.33 | ✓ | – | – | – | ✗ | 23.79 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 1.00 | 2641 | ✓ | ✗ | ✓ | 0.50 | ✓ | 1.00 | 0.50 | 0.67 | ✗ | 22.23 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.50 | 1.00 | 1.00 | 1.00 | 7168 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | – | – | ✗ | 33.92 |
| q089 | Jak zmienia się rana lub wygląd twarzy Filipa po bójkach — w których scenach? | 0.20 | 0.60 | 0.80 | 1.00 | 4377 | ✓ | ✗ | ✓ | 0.60 | ✓ | 1.00 | 0.20 | 0.33 | ✗ | 21.22 |
| q090 | Jakiego koloru są czapki-kominiarki ministrantów — czy scenariusz jest tu spójny? | 0.50 | 1.00 | 1.00 | 1.00 | 9698 | ✓ | ✗ | ✓ | 0.50 | ✓ | – | – | – | ✗ | 27.83 |
| **średnia** | 20 pytań | **0.36** | **0.64** | **0.72** | **0.95** | **5060** | **1.00** | **0.00** | **0.95** | **0.60** | **1.00** | **0.76** | **0.51** | **0.57** | **0.00** | **23.26** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ciaglosc_przedmiotu | 20 | 0.36 | 0.64 | 0.72 | 0.95 | 5060 | 1.00 | 0.00 | 0.95 | 0.60 | 1.00 | 0.76 | 0.51 | 0.57 | 0.00 | 23.26 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | citation_hit | cited_recall | inline_cited | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| srednie | 5 | 0.60 | 0.80 | 0.80 | 0.80 | 5260 | 1.00 | 0.00 | 0.80 | 0.70 | 1.00 | 0.75 | 0.75 | 0.75 | 0.00 | 18.75 |
| trudne | 15 | 0.28 | 0.59 | 0.69 | 1.00 | 4994 | 1.00 | 0.00 | 1.00 | 0.57 | 1.00 | 0.76 | 0.42 | 0.49 | 0.00 | 24.77 |
