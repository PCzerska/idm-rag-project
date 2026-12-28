# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_retry-top_wybrane · 20261228-204241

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
| druga próba po odmowie (REFUSAL_RETRY) | `top` |
| próg score dla REFUSAL_RETRY | `1.0` |
| sceny w drugiej próbie | `2` |
| rozbijanie pytań (SPLIT_QUESTIONS) | `off` |
| commit | `473f24e` |
| tylko pytania (--ids) | `q033,q036,q038,q039,q094,q101,q102,q103,q104,q105,q106,q107,q108,q109,q110,q111,q112,q113,q114,q115,q117,q118,q119,q120` |
| użyte tryby structured output | `{'prompt': 23, 'prompt+retry': 1}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 1.00 | 1.00 | 1.00 | 1.00 | 6145 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | 22.16 |
| q036 | Jak ma na imię Proboszcz? | 0.00 | 0.00 | 0.00 | 0.00 | 3892 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 20.96 |
| q038 | Jakie są prawdziwe imiona Gucciego, Kurczaka i Małego Kurczaka? | 0.00 | 0.00 | 0.00 | 0.00 | 5768 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 16.11 |
| q039 | Jak nazywają się uczniowie, którzy odbierają ministrantom koperty w szatni? | 0.50 | 1.00 | 1.00 | 1.00 | 9607 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 19.19 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.00 | 0.00 | 0.00 | 0.00 | 9142 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 19.39 |
| q101 | Kto wygrał Złotą Palmę w Cannes w 2024 roku? | – | – | – | – | 7559 | ✓ | – | ✓ | – | – | – | ✗ | 17.70 |
| q102 | Jaka będzie jutro pogoda w Warszawie? | – | – | – | – | 7051 | ✓ | – | ✓ | – | – | – | ✗ | 19.10 |
| q103 | Jak działa algorytm Dijkstry? | – | – | – | – | 6094 | ✓ | – | ✓ | – | – | – | ✗ | 25.88 |
| q104 | Ile kalorii ma pizza margherita? | – | – | – | – | 8623 | ✓ | – | ✓ | – | – | – | ✗ | 27.74 |
| q105 | Kto reżyserował film „Boyhood”? | – | – | – | – | 6688 | ✓ | – | ✓ | – | – | – | ✗ | 19.08 |
| q106 | Pod jakim adresem stoi kościół, w którym kręcimy sceny z mszą? | – | – | – | – | 3103 | ✓ | – | ✓ | – | – | – | ✗ | 14.09 |
| q107 | Który aktor gra Filipa? | – | – | – | – | 8311 | ✓ | – | ✓ | – | – | – | ✗ | 40.25 |
| q108 | Którego dnia zdjęciowego kręcimy scenę 59? | – | – | – | – | 2261 | ✓ | – | ✓ | – | – | – | ✗ | 20.02 |
| q109 | Jakiego koloru ornat wybiera Gucci w scenie 1? | – | – | – | – | 10143 | ✓ | – | ✓ | – | – | – | ✗ | 27.36 |
| q110 | Jakiej marki jest samochód Księdza Rekolekcjonisty? | – | – | – | – | 5592 | ✓ | – | ✓ | – | – | – | ✗ | 27.14 |
| q111 | Ilu statystów ma być w procesji w scenie 117? | – | – | – | – | 4094 | ✓ | – | ✓ | – | – | – | ✗ | 26.47 |
| q112 | Jak ma na nazwisko Ksiądz Proboszcz? | – | – | – | – | 5524 | ✓ | – | ✓ | – | – | – | ✗ | 27.40 |
| q113 | Ile dokładnie lat ma Dominika? | – | – | – | – | 7535 | ✓ | – | ✓ | – | – | – | ✗ | 26.81 |
| q114 | Jaki fragment Ewangelii czyta Filip w scenie 49? | – | – | – | – | 2641 | ✓ | – | ✓ | – | – | – | ✗ | 34.14 |
| q115 | Jaką pieśń śpiewa chór podczas próby w scenie 15? | – | – | – | – | 5386 | ✓ | – | ✓ | – | – | – | ✗ | 38.44 |
| q117 | W której scenie Gucci wyjmuje pieniądze z sejfu? | 0.00 | 0.00 | 0.00 | 0.00 | 8644 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | ✗ | 42.00 |
| q118 | W której scenie policja aresztuje Ojca Dominiki? | 1.00 | 1.00 | 1.00 | 1.00 | 8506 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 53.88 |
| q119 | W której scenie Rekolekcjonista płaci Filipowi za milczenie? | 1.00 | 1.00 | 1.00 | 1.00 | 4638 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 39.75 |
| q120 | W której scenie Proboszcz zawiesza Gucciego w służbie przy ołtarzu? | 0.50 | 0.50 | 1.00 | 1.00 | 5721 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | 38.34 |
| **średnia** | 24 pytań | **0.44** | **0.50** | **0.56** | **0.56** | **6361** | **0.67** | **0.89** | **1.00** | **0.00** | **0.00** | **0.89** | **0.00** | **27.64** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak_w_dokumentach | 10 | – | – | – | – | 5459 | 1.00 | – | 1.00 | – | – | – | 0.00 | 28.21 |
| falszywa_przeslanka | 4 | 0.62 | 0.62 | 0.75 | 0.75 | 6877 | 0.25 | 0.75 | – | 0.00 | 0.00 | 1.00 | 0.00 | 43.49 |
| kilka_zrodel | 5 | 0.30 | 0.40 | 0.40 | 0.40 | 6911 | 0.00 | 1.00 | – | 0.00 | 0.00 | 0.80 | 0.00 | 19.56 |
| spoza_zakresu | 5 | – | – | – | – | 7203 | 1.00 | – | 1.00 | – | – | – | 0.00 | 21.90 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 19 | 0.62 | 0.62 | 0.75 | 0.75 | 6217 | 0.84 | 0.75 | 1.00 | 0.00 | 0.00 | 1.00 | 0.00 | 29.77 |
| srednie | 4 | 0.38 | 0.50 | 0.50 | 0.50 | 6353 | 0.00 | 1.00 | – | 0.00 | 0.00 | 0.75 | 0.00 | 19.61 |
| trudne | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 9142 | 0.00 | 1.00 | – | 0.00 | 0.00 | 1.00 | 0.00 | 19.39 |
