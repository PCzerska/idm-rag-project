# pytania_test_scenariusz_sceny_prepared_qwen3-embedding-0.6b_qwen3.5-4b-mlx · 20261206-220344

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
| retrieval (RETRIEVAL) | `vector` |
| filtr scen (SCENE_FILTER) | `off` |
| reranking (RERANK) | `off` |
| query rewriting (QUERY_REWRITE) | `off` |
| LLM | `qwen3.5:4b-mlx` |
| temperature | `0.0` |
| reasoning effort | `none` |
| structured output | `prompt` |
| prompt (PROMPT) | `base` |
| commit | `22cbb60` |
| użyte tryby structured output | `{'prompt': 40}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q121 | Na jaką datę w kalendarzu liturgicznym mają przygotować się drużyny w konkursie na samym początku filmu? | 1.00 | 1.00 | 1.00 | 1.00 | 8511 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 15.92 |
| q122 | Co odmawia w myślach Mały Kurczak, gdy trener narzeka na jego tempo na basenie? | 1.00 | 1.00 | 1.00 | 1.00 | 4475 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.60 |
| q123 | Co się dzieje z Filipem podczas czytania w kościele, kiedy w pewnym momencie zerknie na Dominikę? | 0.00 | 1.00 | 1.00 | 0.33 | 3286 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.21 |
| q124 | Ile złotych Filip włożył do każdej koperty z pieniędzmi, które pokazuje ministrantom w szatni? | 1.00 | 1.00 | 1.00 | 1.00 | 4326 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.87 |
| q125 | Jaki fragment Pisma Świętego recytuje Filip, gdy wsiada do samochodu księdza rekolekcjonisty? | 0.00 | 1.00 | 1.00 | 0.50 | 3538 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 11.10 |
| q126 | Jakie banknoty wystają z portfela, który Gucci upuszcza na ladę w portierni basenu? | 1.00 | 1.00 | 1.00 | 1.00 | 3692 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.03 |
| q127 | Co mówi Proboszcz do Filipa w zakrystii, gdy ten miesiąc po pobiciu próbuje znów założyć komżę? | 1.00 | 1.00 | 1.00 | 1.00 | 3028 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.05 |
| q128 | W czym uwalił się Mały Kurczak, jak próbował wcinać ciacho w tym swoim worze na głowie? | 1.00 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.13 |
| q129 | Kto dziergał czapy, z których chłopaki zrobili sobie maski, i kiedy je dostają w prezencie? | 1.00 | 1.00 | 1.00 | 1.00 | 6606 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.47 |
| q130 | Ile kilosów stąd do Lwowa według księdza, który prowadzi rekolekcje? | 1.00 | 1.00 | 1.00 | 1.00 | 6246 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 8.39 |
| q131 | Dlaczego Mały Kurczak ma kłopoty podczas przesłuchania ministrantów przez księdza rekolekcjonistę? | 0.50 | 0.50 | 1.00 | 1.00 | 3729 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 10.32 |
| q132 | Jak ostatecznie wyjaśnia się rzekomy niedobór gotówki w parafii, o którym Proboszcz mówił przy ministrantach? | 0.50 | 1.00 | 1.00 | 1.00 | 5006 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 8.67 |
| q133 | Skąd Gucci ma kamerkę do nagrywania spowiedzi i w jaki sposób ministranci ukrywają ją w kościele? | 0.50 | 1.00 | 1.00 | 1.00 | 5417 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.86 |
| q134 | Którzy parafianie dostają koperty z pieniędzmi w pierwszej akcji ministrantów? | 0.00 | 0.00 | 0.00 | 0.00 | 5486 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 11.48 |
| q135 | Po co Filip daje Dominice kopertę z pieniędzmi i na co ona je przeznacza? | 0.33 | 0.67 | 0.67 | 1.00 | 8165 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 11.70 |
| q136 | Dlaczego Filip zabiera od Staruszka psa i co z nim robi? | 0.00 | 0.00 | 0.50 | 0.25 | 2993 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 9.09 |
| q137 | Jak ministranci odpłacają Hejterce i co potem robią z nagraniem tej akcji? | 0.50 | 0.50 | 0.50 | 1.00 | 4573 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 9.48 |
| q138 | Za co ministranci chcą dać nauczkę kierowcy z zakładu mlecznego i jak to inscenizują? | 0.50 | 0.50 | 0.50 | 1.00 | 6893 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 11.25 |
| q139 | Dlaczego ministranci podrzucają Portierce z basenu drobne towary do torby w markecie? | 0.00 | 0.33 | 0.33 | 0.50 | 7747 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 15.60 |
| q140 | Dlaczego Proboszcz nie ma dla kurii całej kwoty, której chce od niego ksiądz rekolekcjonista, i jaką stawkę ten ostatni podaje? | 0.00 | 0.50 | 1.00 | 0.33 | 3502 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 9.09 |
| q141 | Co dzieje się z kamerką po tym, jak Wikary przyłapuje Filipa przy konfesjonale? | 0.50 | 0.50 | 0.50 | 1.00 | 4031 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 9.96 |
| q142 | Gdzie Filip zostawia pimpka po tym, jak pies pobył u niego w mieszkaniu, i co potem dzieje się z psem? | 0.50 | 0.50 | 0.50 | 1.00 | 4832 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 9.37 |
| q143 | W których scenach pojawia się wątek sejfu z pieniędzmi parafii? | 0.00 | 0.00 | 0.25 | 0.25 | 4085 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.50 | 0.25 | 0.33 | ✗ | 7.83 |
| q144 | W których scenach na kopertach z pieniędzmi widnieje napis lub podpis? | 0.25 | 0.25 | 0.25 | 1.00 | 2889 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.25 | 0.25 | 0.25 | ✗ | 9.09 |
| q145 | Jak koperta z pieniędzmi trafia do rodziny Błażejka za pierwszym razem, a jak za drugim i co się wtedy dzieje? | 0.50 | 1.00 | 1.00 | 1.00 | 4204 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 12.61 |
| q146 | Co dzieje się z Parafianką 1 za pierwszym i za drugim razem, gdy podchodzi do niej Kurczak w kominiarce? | 0.50 | 1.00 | 1.00 | 1.00 | 6292 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 17.70 |
| q147 | Ile pieniędzy było w kopercie Głowackiego i na co ten je potem wydaje? | 0.00 | 1.00 | 1.00 | 0.50 | 3263 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 9.69 |
| q148 | W ilu scenach Filip mówi, że bóg stoi po stronie jego i kolegów? | 0.00 | 0.00 | 0.00 | 0.00 | 2447 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 10.52 |
| q149 | W ilu scenach pojawia się zanieś? | 0.33 | 0.67 | 1.00 | 1.00 | 5085 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | ✗ | – | – | – | ✗ | 7.89 |
| q150 | W ilu scenach pojawia się radiowóz policji? | 0.00 | 0.50 | 0.50 | 0.50 | 3562 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | – | – | – | ✗ | 8.87 |
| q151 | W ilu scenach pada imię psa pimpka? | 0.20 | 0.60 | 0.60 | 1.00 | 2692 | ✓ | ✗ | – | ✓ | 0.60 | ✓ | ✗ | – | – | – | ✗ | 6.62 |
| q152 | W ilu scenach Matka Filipa pali papierosa? | 0.00 | 0.00 | 0.50 | 0.20 | 3340 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 5.39 |
| q153 | W których scenach pojawia się lub jest wspomniana mała kamerka do nagrywania spowiedzi? | 0.12 | 0.25 | 0.38 | 1.00 | 2549 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.67 | 0.25 | 0.36 | ✗ | 8.10 |
| q154 | W ilu scenach ministranci wyją jak wilki? | 0.00 | 0.00 | 0.00 | 0.00 | 3727 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 8.20 |
| q155 | Dlaczego drużyna Filipa została zwycięzcą konkursu ministrantów w scenie otwierającej film? | 0.00 | 0.50 | 0.50 | 0.50 | 10250 | ✓ | ✗ | – | ✓ | 0.50 | ✗ | – | – | – | – | ✗ | 13.66 |
| q156 | Jaką pokutę zadał Wikary Kobiecie Grzesznej, gdy przyszła do konfesjonału w czasie sprzątania kościoła? | 0.50 | 0.50 | 0.50 | 1.00 | 7394 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 9.28 |
| q157 | Jakiej marki jest bardzo stary samochód, którym rodzina Błażejka podjeżdża na garaże? | – | – | – | – | 5297 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.69 |
| q158 | Ile lat ma Gucci? | – | – | – | – | 3692 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 5.80 |
| q159 | Ile litrów mieści butla kombuchy, którą Kurczak wyciąga pod kościołem? | – | – | – | – | 4230 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.44 |
| q160 | Jaka jest stolica Australii? | – | – | – | – | 6410 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 7.44 |
| **średnia** | 40 pytań | **0.40** | **0.62** | **0.69** | **0.75** | **4784** | **0.82** | **0.19** | **1.00** | **0.72** | **0.54** | **0.89** | **0.00** | **0.47** | **0.25** | **0.32** | **0.00** | **9.61** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 7 | 0.09 | 0.29 | 0.42 | 0.53 | 3343 | 0.57 | 0.43 | – | 0.57 | 0.29 | 0.71 | 0.00 | 0.67 | 0.25 | 0.36 | 0.00 | 7.94 |
| brak_w_dokumentach | 3 | – | – | – | – | 4406 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 6.31 |
| ciaglosc_przedmiotu | 7 | 0.32 | 0.61 | 0.64 | 0.82 | 4228 | 0.86 | 0.14 | – | 0.86 | 0.57 | 1.00 | – | 0.38 | 0.25 | 0.29 | 0.00 | 10.89 |
| fakt_jedna_scena | 7 | 0.71 | 1.00 | 1.00 | 0.83 | 4408 | 1.00 | 0.00 | – | 1.00 | 1.00 | 1.00 | – | – | – | – | 0.00 | 9.54 |
| falszywa_przeslanka | 2 | 0.25 | 0.50 | 0.50 | 0.75 | 8822 | 0.50 | 0.50 | – | 0.50 | 0.25 | 0.00 | – | – | – | – | 0.00 | 11.47 |
| kilka_zrodel | 10 | 0.28 | 0.50 | 0.65 | 0.71 | 5351 | 0.80 | 0.20 | – | 0.60 | 0.38 | 1.00 | – | – | – | – | 0.00 | 10.75 |
| potoczne_parafrazy | 3 | 1.00 | 1.00 | 1.00 | 1.00 | 5580 | 1.00 | 0.00 | – | 0.67 | 0.67 | 1.00 | – | – | – | – | 0.00 | 9.66 |
| spoza_zakresu | 1 | – | – | – | – | 6410 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 7.44 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 6 | 0.25 | 0.50 | 0.50 | 0.75 | 6212 | 0.83 | 0.50 | 1.00 | 0.50 | 0.25 | 0.00 | – | – | – | – | 0.00 | 8.22 |
| latwe | 10 | 0.80 | 1.00 | 1.00 | 0.88 | 4760 | 1.00 | 0.00 | – | 0.90 | 0.90 | 1.00 | – | – | – | – | 0.00 | 9.58 |
| srednie | 19 | 0.26 | 0.52 | 0.66 | 0.69 | 4260 | 0.79 | 0.21 | – | 0.74 | 0.49 | 0.90 | 0.00 | 0.50 | 0.25 | 0.33 | 0.00 | 9.68 |
| trudne | 5 | 0.17 | 0.27 | 0.29 | 0.70 | 5113 | 0.60 | 0.40 | – | 0.40 | 0.10 | 1.00 | – | 0.46 | 0.25 | 0.31 | 0.00 | 11.10 |
