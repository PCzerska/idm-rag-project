# pytania_test_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_agent · 20261228-152837

## Eksperyment

| parametr | wartość |
|---|---|
| złoty zbiór | `eval/pytania.jsonl` |
| część zbioru | `test` |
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
| prompt (PROMPT) | `agent` |
| agent – narzędzia | `search_docs+get_scene+find_scenes` |
| commit | `f1e42da` |
| użyte tryby structured output | `{'agent': 40}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q121 | Na jaką datę w kalendarzu liturgicznym mają przygotować się drużyny w konkursie na samym początku filmu? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9705 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 80.14 |
| q122 | Co odmawia w myślach Mały Kurczak, gdy trener narzeka na jego tempo na basenie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4686 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 159 |
| q123 | Co się dzieje z Filipem podczas czytania w kościele, kiedy w pewnym momencie zerknie na Dominikę? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3410 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 49.92 |
| q124 | Ile złotych Filip włożył do każdej koperty z pieniędzmi, które pokazuje ministrantom w szatni? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5808 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 28.70 |
| q125 | Jaki fragment Pisma Świętego recytuje Filip, gdy wsiada do samochodu księdza rekolekcjonisty? | 1.00 | 1.00 | 1.00 | 1.00 | 2 | 1.00 | 3932 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.10 |
| q126 | Jakie banknoty wystają z portfela, który Gucci upuszcza na ladę w portierni basenu? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4384 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 26.54 |
| q127 | Co mówi Proboszcz do Filipa w zakrystii, gdy ten miesiąc po pobiciu próbuje znów założyć komżę? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3800 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 34.02 |
| q128 | W czym uwalił się Mały Kurczak, jak próbował wcinać ciacho w tym swoim worze na głowie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4763 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 26.86 |
| q129 | Kto dziergał czapy, z których chłopaki zrobili sobie maski, i kiedy je dostają w prezencie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6801 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.91 |
| q130 | Ile kilosów stąd do Lwowa według księdza, który prowadzi rekolekcje? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6246 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.99 |
| q131 | Dlaczego Mały Kurczak ma kłopoty podczas przesłuchania ministrantów przez księdza rekolekcjonistę? | 0.50 | 0.50 | 0.50 | 0.50 | 1 | 1.00 | 4933 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 41.24 |
| q132 | Jak ostatecznie wyjaśnia się rzekomy niedobór gotówki w parafii, o którym Proboszcz mówił przy ministrantach? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5065 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 28.91 |
| q133 | Skąd Gucci ma kamerkę do nagrywania spowiedzi i w jaki sposób ministranci ukrywają ją w kościele? | 0.50 | 1.00 | 1.00 | 0.50 | 1 | 1.00 | 5791 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 31.49 |
| q134 | Którzy parafianie dostają koperty z pieniędzmi w pierwszej akcji ministrantów? | 0.00 | 0.00 | 0.00 | 1.00 | 1 | 0.00 | 5722 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 13.11 |
| q135 | Po co Filip daje Dominice kopertę z pieniędzmi i na co ona je przeznacza? | 0.33 | 0.33 | 0.67 | 0.67 | 1 | 1.00 | 5240 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 100 |
| q136 | Dlaczego Filip zabiera od Staruszka psa i co z nim robi? | 0.00 | 0.50 | 1.00 | 0.50 | 1 | 0.50 | 3102 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 48.86 |
| q137 | Jak ministranci odpłacają Hejterce i co potem robią z nagraniem tej akcji? | 0.50 | 0.50 | 1.00 | 0.50 | 1 | 1.00 | 5487 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 65.32 |
| q138 | Za co ministranci chcą dać nauczkę kierowcy z zakładu mlecznego i jak to inscenizują? | 0.50 | 0.50 | 0.50 | 0.50 | 2 | 1.00 | 5045 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 126 |
| q139 | Dlaczego ministranci podrzucają Portierce z basenu drobne towary do torby w markecie? | 0.00 | 0.33 | 0.67 | 0.67 | 1 | 0.50 | 3471 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 47.23 |
| q140 | Dlaczego Proboszcz nie ma dla kurii całej kwoty, której chce od niego ksiądz rekolekcjonista, i jaką stawkę ten ostatni podaje? | 0.50 | 0.50 | 1.00 | 0.50 | 1 | 1.00 | 4780 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 42.60 |
| q141 | Co dzieje się z kamerką po tym, jak Wikary przyłapuje Filipa przy konfesjonale? | 0.50 | 0.50 | 0.50 | 0.50 | 1 | 1.00 | 4286 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 52.19 |
| q142 | Gdzie Filip zostawia pimpka po tym, jak pies pobył u niego w mieszkaniu, i co potem dzieje się z psem? | 0.00 | 0.00 | 0.50 | 0.50 | 1 | 0.25 | 3102 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 42.99 |
| q143 | W których scenach pojawia się wątek sejfu z pieniędzmi parafii? | 0.25 | 0.50 | 0.50 | 1.00 | 1 | 1.00 | 5346 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 0.50 | 1.00 | 0.67 | ✗ | 17.22 |
| q144 | W których scenach na kopertach z pieniędzmi widnieje napis lub podpis? | 0.25 | 0.75 | 1.00 | 0.25 | 1 | 1.00 | 2003 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.50 | 0.25 | 0.33 | ✗ | 9.25 |
| q145 | Jak koperta z pieniędzmi trafia do rodziny Błażejka za pierwszym razem, a jak za drugim i co się wtedy dzieje? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4836 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 62.37 |
| q146 | Co dzieje się z Parafianką 1 za pierwszym i za drugim razem, gdy podchodzi do niej Kurczak w kominiarce? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3618 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 81.58 |
| q147 | Ile pieniędzy było w kopercie Głowackiego i na co ten je potem wydaje? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3263 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 69.14 |
| q148 | W ilu scenach Filip mówi, że bóg stoi po stronie jego i kolegów? | 0.33 | 0.33 | 0.33 | 1.00 | 1 | 1.00 | 5632 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✗ | – | – | – | ✗ | 29.04 |
| q149 | W ilu scenach pojawia się zanieś? | 0.33 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5198 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | ✓ | – | – | – | ✗ | 20.96 |
| q150 | W ilu scenach pojawia się radiowóz policji? | 0.00 | 0.00 | 0.00 | 0.50 | 1 | 0.00 | 2556 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 6.31 |
| q151 | W ilu scenach pada imię psa pimpka? | 0.20 | 0.60 | 1.00 | 0.80 | 1 | 1.00 | 2402 | ✓ | ✗ | – | ✓ | 0.80 | ✓ | ✗ | – | – | – | ✗ | 12.00 |
| q152 | W ilu scenach Matka Filipa pali papierosa? | 0.50 | 1.00 | 1.00 | 0.50 | 1 | 1.00 | 5172 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 5.75 |
| q153 | W których scenach pojawia się lub jest wspomniana mała kamerka do nagrywania spowiedzi? | 0.12 | 0.25 | 0.38 | 0.00 | 1 | 1.00 | 3719 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | 0.00 | 0.00 | 0.00 | ✗ | 8.30 |
| q154 | W ilu scenach ministranci wyją jak wilki? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3754 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 7.01 |
| q155 | Dlaczego drużyna Filipa została zwycięzcą konkursu ministrantów w scenie otwierającej film? | 0.00 | 0.50 | 0.50 | 0.50 | 1 | 0.50 | 10552 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 120 |
| q156 | Jaką pokutę zadał Wikary Kobiecie Grzesznej, gdy przyszła do konfesjonału w czasie sprzątania kościoła? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6789 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 87.62 |
| q157 | Jakiej marki jest bardzo stary samochód, którym rodzina Błażejka podjeżdża na garaże? | – | – | – | – | 1 | – | 4382 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 59.26 |
| q158 | Ile lat ma Gucci? | – | – | – | – | 1 | – | 7118 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 42.92 |
| q159 | Ile litrów mieści butla kombuchy, którą Kurczak wyciąga pod kościołem? | – | – | – | – | 1 | – | 5454 | ✗ | – | ✗ | – | – | – | – | – | – | – | ✗ | 46.45 |
| q160 | Jaka jest stolica Australii? | – | – | – | – | 0 | – | 6638 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 1.23 |
| **średnia** | 40 pytań | **0.51** | **0.71** | **0.81** | **0.78** | **1.02** | **0.88** | **4950** | **0.97** | **0.00** | **0.75** | **0.94** | **0.69** | **1.00** | **0.33** | **0.33** | **0.42** | **0.33** | **0.00** | **45.53** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 7 | 0.28 | 0.60 | 0.67 | 0.69 | 1.00 | 0.86 | 4062 | 1.00 | 0.00 | – | 0.71 | 0.54 | 1.00 | 0.33 | 0.00 | 0.00 | 0.00 | 0.00 | 12.77 |
| brak_w_dokumentach | 3 | – | – | – | – | 1.00 | – | 5651 | 0.67 | – | 0.67 | – | – | – | – | – | – | – | 0.00 | 49.54 |
| ciaglosc_przedmiotu | 7 | 0.36 | 0.68 | 0.79 | 0.75 | 1.00 | 0.89 | 3779 | 1.00 | 0.00 | – | 1.00 | 0.75 | 1.00 | – | 0.50 | 0.62 | 0.50 | 0.00 | 47.82 |
| fakt_jedna_scena | 7 | 1.00 | 1.00 | 1.00 | 1.00 | 1.14 | 1.00 | 5104 | 1.00 | 0.00 | – | 1.00 | 1.00 | 1.00 | – | – | – | – | 0.00 | 58.39 |
| falszywa_przeslanka | 2 | 0.25 | 0.75 | 0.75 | 0.75 | 1.00 | 0.75 | 8670 | 1.00 | 0.00 | – | 1.00 | 0.50 | 1.00 | – | – | – | – | 0.00 | 104 |
| kilka_zrodel | 10 | 0.33 | 0.52 | 0.73 | 0.63 | 1.10 | 0.80 | 4864 | 1.00 | 0.00 | – | 1.00 | 0.47 | 1.00 | – | – | – | – | 0.00 | 54.49 |
| potoczne_parafrazy | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 5937 | 1.00 | 0.00 | – | 1.00 | 1.00 | 1.00 | – | – | – | – | 0.00 | 28.59 |
| spoza_zakresu | 1 | – | – | – | – | 0.00 | – | 6638 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 1.23 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 6 | 0.25 | 0.75 | 0.75 | 0.75 | 0.83 | 0.75 | 6822 | 0.83 | 0.00 | 0.75 | 1.00 | 0.50 | 1.00 | – | – | – | – | 0.00 | 59.62 |
| latwe | 10 | 1.00 | 1.00 | 1.00 | 1.00 | 1.10 | 1.00 | 5354 | 1.00 | 0.00 | – | 1.00 | 1.00 | 1.00 | – | – | – | – | 0.00 | 49.45 |
| srednie | 19 | 0.37 | 0.65 | 0.79 | 0.73 | 1.00 | 0.88 | 4398 | 1.00 | 0.00 | – | 0.95 | 0.66 | 1.00 | 0.33 | 0.50 | 1.00 | 0.67 | 0.00 | 40.27 |
| trudne | 5 | 0.17 | 0.37 | 0.51 | 0.48 | 1.20 | 0.70 | 3992 | 1.00 | 0.00 | – | 0.80 | 0.27 | 1.00 | – | 0.25 | 0.12 | 0.17 | 0.00 | 40.80 |
