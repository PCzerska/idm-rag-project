# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_lista-per_scene · 20261228-180439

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
| kandydaci dla LIST_MODE | `10` |
| commit | `f1e42da-dirty` |
| użyte tryby structured output | `{'prompt': 94, 'per_scene': 10, 'count': 16}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | Gdzie dzieje się scena 1 i czy to wnętrze, czy plener? | 1.00 | 1.00 | 1.00 | 1.00 | 9206 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 105 |
| q002 | Z jakiego miasta jest drużyna, której jury przyznaje zwycięstwo za prezencję? | 0.00 | 1.00 | 1.00 | 0.50 | 9811 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 52.22 |
| q003 | Jaką datę w kalendarzu liturgicznym podaje Prowadzący przed startem toru przeszkód? | 1.00 | 1.00 | 1.00 | 1.00 | 9079 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 39.42 |
| q004 | Kto w scenie 4 chce zapalić papierosa i kto mu go wyciąga z ust? | 1.00 | 1.00 | 1.00 | 1.00 | 5140 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.57 |
| q005 | Co robi Filip z telewizorem w mieszkaniu, gdy pilot nie działa? | 1.00 | 1.00 | 1.00 | 1.00 | 4054 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.61 |
| q006 | Jak Kurczak tłumaczy rodzicom siniaka pod okiem? | 1.00 | 1.00 | 1.00 | 1.00 | 7710 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 35.49 |
| q007 | Co mama Gucciego ogląda na iPadzie, gdy Gucci wchodzi do domu? | 1.00 | 1.00 | 1.00 | 1.00 | 5878 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 31.63 |
| q008 | Jaką ocenę dostaje Filip od nauczycielki historii i którą z kolei? | 1.00 | 1.00 | 1.00 | 1.00 | 6060 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.63 |
| q009 | Jak ma na imię chórzystka, którą ministranci mijają w kościele i za którą odwracają głowy? | 1.00 | 1.00 | 1.00 | 1.00 | 5271 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.79 |
| q010 | Co Mały Kurczak myje sprejem podczas sprzątania kościoła? | 1.00 | 1.00 | 1.00 | 1.00 | 4745 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 34.65 |
| q011 | Ile kilometrów od parafii jest Lwów według Księdza Rekolekcjonisty? | 1.00 | 1.00 | 1.00 | 1.00 | 6246 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 42.26 |
| q012 | Jaka stawka „od głowy” pada w rozmowie Rekolekcjonisty z Proboszczem? | 1.00 | 1.00 | 1.00 | 1.00 | 6110 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.42 |
| q013 | Jakim samochodem jeździ ojciec Gucciego? | 1.00 | 1.00 | 1.00 | 1.00 | 5202 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.61 |
| q014 | Ile lat ma Mały Kurczak według własnych słów w scenie na dachu? | 1.00 | 1.00 | 1.00 | 1.00 | 5917 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 33.32 |
| q015 | Gdzie Filip i Gucci ukrywają kamerkę w scenie 36? | 1.00 | 1.00 | 1.00 | 1.00 | 4996 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 28.81 |
| q016 | Jak się nazywa pies, którego Filip przyprowadza do domu? | 0.00 | 1.00 | 1.00 | 0.50 | 3656 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.32 |
| q017 | Którą uroczystość kościelną obejmuje scena 104, w której Filip czyta czytanie? | 1.00 | 1.00 | 1.00 | 1.00 | 2859 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 35.26 |
| q018 | Co Filip rzuca w okno mieszkania Dominiki w scenie 83? | 1.00 | 1.00 | 1.00 | 1.00 | 5220 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 48.32 |
| q019 | Gdzie budzi się Filip po pobiciu przez Ojca Dominiki (scena 119)? | 1.00 | 1.00 | 1.00 | 1.00 | 4935 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 51.99 |
| q020 | Jaki napis jest na kopercie za wycieraczką starego samochodu rodziny Błażejka? | 1.00 | 1.00 | 1.00 | 1.00 | 3461 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 48.10 |
| q021 | co tam ministranci wcinają jak z butli pod kościołem i ile to ma procent? | 1.00 | 1.00 | 1.00 | 1.00 | 4711 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 57.73 |
| q022 | ile tego hajsu Filip rozdzielił na koperty i po ile do jednej? | 1.00 | 1.00 | 1.00 | 1.00 | 6058 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 52.16 |
| q023 | kim jest ten Długi i co on robi w tych szatniach? | 0.33 | 1.00 | 1.00 | 1.00 | 7459 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 67.36 |
| q024 | kto wpada do salki i opieprza ministrantów że mają się szykować do mszy? | 1.00 | 1.00 | 1.00 | 1.00 | 3953 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 51.41 |
| q025 | czemu ta wuefistka wywala Dominikę z sali? | 0.50 | 1.00 | 1.00 | 1.00 | 4444 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 50.38 |
| q026 | co Mały Kurczak odklepuje w głowie na basenie jak mu trener marudzi że wolno płynie? | 1.00 | 1.00 | 1.00 | 1.00 | 5149 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 51.08 |
| q027 | czyj filmik z pendrive'a ministranci oglądają u Filipa w domu i o co chodzi w tej spowiedzi? | 0.00 | 1.00 | 1.00 | 0.33 | 4798 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 79.70 |
| q028 | po co Gucci dzwoni na 112 przy tym parkingu? | 1.00 | 1.00 | 1.00 | 1.00 | 7199 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 57.98 |
| q029 | co się stało z tą lodówką spod śmietnika? | 1.00 | 1.00 | 1.00 | 1.00 | 4980 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 73.86 |
| q030 | w której scenie Filip kopie piłkę tak, że hejterkę ścina z nóg? | 1.00 | 1.00 | 1.00 | 1.00 | 4457 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 88.41 |
| q031 | W których scenach Błażejek pojawia się jako postać (nie tylko we wzmiance)? | 0.25 | 0.75 | 0.75 | 1.00 | 3767 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 1.00 | 0.50 | 0.67 | ✗ | 100 |
| q032 | Jakie rekwizyty pojawiają się w salce ministrantów w scenie 42 (zdjęcia, plecak itd.)? | 1.00 | 1.00 | 1.00 | 1.00 | 9117 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 59.61 |
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 1.00 | 1.00 | 1.00 | 1.00 | 6145 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 45.71 |
| q034 | Komu ministranci rozdają pieniądze za pierwszym razem (sceny 43–46)? | 0.25 | 0.75 | 1.00 | 1.00 | 3101 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | – | – | – | ✗ | 41.10 |
| q035 | Kto zauważa Małego Kurczaka przy sejfie i komu później o tym mówi Mały Kurczak? | 0.50 | 1.00 | 1.00 | 1.00 | 5031 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 57.53 |
| q036 | Jak ma na imię Proboszcz? | 0.00 | 0.00 | 0.00 | 0.00 | 3892 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 44.28 |
| q037 | Jak ma na imię Matka Filipa? | 0.00 | 1.00 | 1.00 | 0.50 | 7620 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 53.99 |
| q038 | Jakie są prawdziwe imiona Gucciego, Kurczaka i Małego Kurczaka? | 0.00 | 0.00 | 0.00 | 0.00 | 5768 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 44.89 |
| q039 | Jak nazywają się uczniowie, którzy odbierają ministrantom koperty w szatni? | 0.50 | 1.00 | 1.00 | 1.00 | 9607 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 62.17 |
| q040 | W których scenach ministranci planują i wykonują „nauczkę” dla Hejterki? | 0.25 | 0.50 | 0.50 | 1.00 | 4400 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.67 | 0.50 | 0.57 | ✗ | 169 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.50 | 0.75 | 1.00 | 2969 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 126 |
| q042 | Ile pieniędzy daje Sąsiad Kierowca Małemu Kurczakowi po rzekomym potrąceniu? | 1.00 | 1.00 | 1.00 | 1.00 | 5676 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 63.13 |
| q043 | Jak Filip i ministranci straszą Ojca Dominiki przez domofon i kto mówi do słuchawki? | 1.00 | 1.00 | 1.00 | 1.00 | 7515 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 47.73 |
| q044 | O co Proboszcz pyta Matkę Filipa w kancelarii i czym grozi Filipowi? | 1.00 | 1.00 | 1.00 | 1.00 | 4523 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 34.05 |
| q045 | Jakie oferty pracy Filip drukuje dla swojej mamy? | 1.00 | 1.00 | 1.00 | 1.00 | 6212 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 31.39 |
| q046 | Czym Filip szantażuje Księdza Rekolekcjonistę w jego samochodzie i czego żąda? | 1.00 | 1.00 | 1.00 | 1.00 | 4129 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.25 |
| q047 | O co ojciec prosi Gucciego przy kolacji w scenie 23? | 1.00 | 1.00 | 1.00 | 1.00 | 5509 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 41.35 |
| q048 | Kto z drużyny ministrantów ma jakie zadanie na torze przeszkód w scenie 1? | 1.00 | 1.00 | 1.00 | 1.00 | 12794 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 47.11 |
| q049 | Ile ojciec Gucciego daje na potrzebujących i ile kieszonkowego dostaje Gucci? | 1.00 | 1.00 | 1.00 | 1.00 | 6433 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 29.93 |
| q050 | Jaki jest wynik zawodów w scenie 1 i dlaczego ministranci zaczynają się bić? | 1.00 | 1.00 | 1.00 | 1.00 | 10803 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 52.06 |
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 1.00 | 8517 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 67.07 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.50 | 1.00 | 1.00 | 1.00 | 4802 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 56.71 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 0.00 | 5410 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 32.04 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 3903 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.02 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 1.00 | 1.00 | 1.00 | 1.00 | 3670 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 29.85 |
| q056 | Ile scen toczy się w sklepie (supermarket, market, sklep spożywczy)? | 0.25 | 0.75 | 1.00 | 1.00 | 2952 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.09 |
| q057 | Ile scen dzieje się na dachu bloku? | 0.17 | 0.50 | 0.50 | 1.00 | 5862 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 71.73 |
| q058 | Ile scen w nagłówku ma porę dnia NOC (łącznie ze scenami z literą, np. 24A)? | 0.08 | 0.23 | 0.38 | 1.00 | 1995 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.18 |
| q059 | Ile scen w nagłówku ma oznaczenie SEKWENCJA? | 0.17 | 0.33 | 0.67 | 1.00 | 1880 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.14 |
| q060 | Ile nagłówków scen zawiera słowo WIECZÓR? | 0.25 | 0.50 | 1.00 | 1.00 | 4914 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.10 |
| q061 | Ile jest scen z literą w numerze (np. 6A, 15A, 117A)? | 0.05 | 0.09 | 0.18 | 1.00 | 850 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.05 |
| q062 | W ilu nagłówkach scen występuje słowo KOŚCIÓŁ? | 0.00 | 0.07 | 0.14 | 0.50 | 1588 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.11 |
| q063 | Ile scen toczy się w mieszkaniu lub pokoju Filipa (nagłówek MIESZKANIE FILIPA lub POKÓJ FILIPA)? | 0.05 | 0.15 | 0.25 | 1.00 | 3511 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.08 |
| q064 | Ile scen jest czystymi wnętrzami (WN), ile czystymi plenerami (PL), a ile mieszanymi (WN/PL lub PL/WN)? | 0.20 | 0.40 | 0.40 | 1.00 | 1822 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.08 |
| q065 | Ile scen toczy się w zakrystii (nagłówek zawiera ZAKRYSTIA)? | 0.14 | 0.29 | 0.43 | 1.00 | 3496 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.08 |
| q066 | Ile scen toczy się w domu lub pokoju Gucciego (nagłówek zawiera GUCCIEGO)? | 0.12 | 0.38 | 0.62 | 1.00 | 5520 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.06 |
| q067 | W ilu scenach pojawia się kominiarka (w dowolnej formie wyrazu)? | 0.10 | 0.30 | 0.50 | 1.00 | 2811 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 66.53 |
| q068 | W ilu scenach pojawia się koperta z pieniędzmi? | 0.09 | 0.27 | 0.45 | 1.00 | 2072 | ✓ | ✗ | – | ✓ | 0.82 | ✓ | ✗ | – | – | – | ✗ | 64.85 |
| q069 | W ilu scenach występuje kamerka (ta malutka z konfesjonału)? | 0.12 | 0.38 | 0.62 | 1.00 | 4184 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | ✗ | – | – | – | ✗ | 74.50 |
| q070 | Ile scen ma w nagłówku basen (także w formie „na basenie”)? | 0.25 | 0.50 | 0.75 | 1.00 | 2858 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.17 |
| q071 | Ile scen dzieje się pod blokiem Dominiki (nagłówek zawiera POD BLOKIEM DOMINIKI)? | 0.33 | 0.67 | 1.00 | 1.00 | 6649 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.11 |
| q072 | Ile scen rozgrywa się w bazie ministrantów (nagłówek ze słowem BAZA)? | 0.20 | 0.60 | 1.00 | 1.00 | 5772 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.07 |
| q073 | Ile scen toczy się w kancelarii (także w nagłówkach łączonych, np. KOŚCIÓŁ/KANCELARIA)? | 0.12 | 0.38 | 0.62 | 1.00 | 3506 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.10 |
| q074 | Ile scen dzieje się „pod kościołem” (nagłówek zawiera POD KOŚCIOŁEM)? | 0.12 | 0.38 | 0.62 | 1.00 | 4128 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.07 |
| q075 | Ile scen toczy się w mieszkaniu Kurczaków (nagłówek MIESZKANIE KURCZAKÓW lub POKÓJ KURCZAKÓW)? | 0.25 | 0.75 | 1.00 | 1.00 | 4264 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.06 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 3603 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.60 | 0.60 | 0.60 | ✗ | 32.91 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.25 | 0.25 | 0.25 | 1.00 | 3815 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 32.25 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.38 | 0.62 | 1.00 | 6848 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 31.14 |
| q079 | Co się dzieje z koszykiem ze zbiórki ministrantów — od zbierania do momentu, gdy pieniądze znikają? | 0.25 | 0.75 | 1.00 | 1.00 | 4194 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 29.54 |
| q080 | Ile pieniędzy ministranci mają po pierwszej akcji, a ile po drugiej i skąd się wzięła druga suma? | 0.33 | 0.67 | 0.67 | 1.00 | 5392 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 27.65 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.25 | 0.75 | 1.00 | 1.00 | 2727 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 0.80 | 1.00 | 0.89 | ✗ | 25.20 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 61.72 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 1.00 | 2290 | ✓ | ✗ | – | ✓ | 0.60 | ✓ | – | – | – | – | ✗ | 48.94 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.50 | 0.50 | 0.50 | 1.00 | 5305 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 62.67 |
| q085 | Jak zmienia się wygląd siniaków Dominiki w kolejnych scenach? | 0.20 | 0.40 | 0.40 | 1.00 | 7300 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 54.10 |
| q086 | Co dzieje się z nagraniem spowiedzi Ojca Dominiki — od oglądania do próby nagrania go ponownie? | 0.33 | 0.33 | 0.33 | 1.00 | 5657 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 41.78 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 1.00 | 2641 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.43 | 0.50 | 0.46 | ✗ | 41.21 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.50 | 1.00 | 1.00 | 1.00 | 7168 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 61.28 |
| q089 | Jak zmienia się rana lub wygląd twarzy Filipa po bójkach — w których scenach? | 0.20 | 0.60 | 0.80 | 1.00 | 4377 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 57.14 |
| q090 | Jakiego koloru są czapki-kominiarki ministrantów — czy scenariusz jest tu spójny? | 0.50 | 1.00 | 1.00 | 1.00 | 9698 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 72.14 |
| q091 | Ile lat ma Filip według scenariusza? | 0.00 | 0.50 | 0.50 | 0.50 | 6758 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 50.84 |
| q092 | Jaką karę dostają ministranci od Proboszcza po bójce na zawodach i gdzie widać jej wykonanie? | 0.33 | 0.33 | 0.33 | 1.00 | 5057 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 49.05 |
| q093 | Co się dzieje z kopertą, którą Filip daje Dominice, i jakie to ma skutki? | 0.33 | 0.33 | 0.33 | 1.00 | 4478 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 58.80 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.00 | 0.00 | 0.00 | 0.00 | 9142 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 54.89 |
| q095 | Które sceny mają adnotację, że są realizowane razem z inną sceną albo mają nagrywane ujęcia przy okazji innej? | 0.25 | 0.75 | 0.75 | 1.00 | 1343 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 87.88 |
| q096 | W których scenach tekst zawiera notatkę, że coś jest jeszcze do dopisania, wybrania lub rozstrzygnięcia? | 0.20 | 0.40 | 0.60 | 1.00 | 3751 | ✓ | ✗ | – | ✓ | 0.60 | ✓ | – | 1.00 | 0.60 | 0.75 | ✗ | 70.29 |
| q097 | W których scenach Filip i Dominika rozmawiają ze sobą bezpośrednio? | 0.25 | 0.75 | 1.00 | 1.00 | 5317 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 0.80 | 1.00 | 0.89 | ✗ | 168 |
| q098 | Jak przebiega procesja z sceny 117 i dlaczego zmienia kierunek? | 0.50 | 1.00 | 1.00 | 1.00 | 3039 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 50.86 |
| q099 | Czy Filip usuwa nagrania spowiedzi i czy to kończy cały wątek z podsłuchiwaniem? | 0.33 | 0.33 | 0.33 | 1.00 | 5095 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 41.61 |
| q100 | Jak ministranci wybierają osoby, którym rozdadzą pieniądze, i skąd mają o nich informacje? | 0.00 | 0.20 | 0.20 | 0.33 | 8705 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 49.32 |
| q101 | Kto wygrał Złotą Palmę w Cannes w 2024 roku? | – | – | – | – | 7559 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 50.79 |
| q102 | Jaka będzie jutro pogoda w Warszawie? | – | – | – | – | 7051 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 46.29 |
| q103 | Jak działa algorytm Dijkstry? | – | – | – | – | 6094 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 50.47 |
| q104 | Ile kalorii ma pizza margherita? | – | – | – | – | 8623 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 56.83 |
| q105 | Kto reżyserował film „Boyhood”? | – | – | – | – | 6688 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 52.85 |
| q106 | Pod jakim adresem stoi kościół, w którym kręcimy sceny z mszą? | – | – | – | – | 3103 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 50.61 |
| q107 | Który aktor gra Filipa? | – | – | – | – | 8311 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 65.25 |
| q108 | Którego dnia zdjęciowego kręcimy scenę 59? | – | – | – | – | 2261 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 66.38 |
| q109 | Jakiego koloru ornat wybiera Gucci w scenie 1? | – | – | – | – | 10143 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 52.15 |
| q110 | Jakiej marki jest samochód Księdza Rekolekcjonisty? | – | – | – | – | 5592 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 45.73 |
| q111 | Ilu statystów ma być w procesji w scenie 117? | – | – | – | – | 4094 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 44.96 |
| q112 | Jak ma na nazwisko Ksiądz Proboszcz? | – | – | – | – | 5524 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 40.84 |
| q113 | Ile dokładnie lat ma Dominika? | – | – | – | – | 7535 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 45.89 |
| q114 | Jaki fragment Ewangelii czyta Filip w scenie 49? | – | – | – | – | 2641 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 50.15 |
| q115 | Jaką pieśń śpiewa chór podczas próby w scenie 15? | – | – | – | – | 5386 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 43.26 |
| q116 | W której scenie Filip pali papierosa? | 0.33 | 1.00 | 1.00 | 1.00 | 5172 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 48.08 |
| q117 | W której scenie Gucci wyjmuje pieniądze z sejfu? | 0.00 | 0.00 | 0.00 | 0.00 | 8644 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 54.57 |
| q118 | W której scenie policja aresztuje Ojca Dominiki? | 1.00 | 1.00 | 1.00 | 1.00 | 8506 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 59.30 |
| q119 | W której scenie Rekolekcjonista płaci Filipowi za milczenie? | 1.00 | 1.00 | 1.00 | 1.00 | 4638 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 121 |
| q120 | W której scenie Proboszcz zawiesza Gucciego w służbie przy ołtarzu? | 0.50 | 0.50 | 1.00 | 1.00 | 5721 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 40.39 |
| **średnia** | 120 pytań | **0.52** | **0.72** | **0.79** | **0.92** | **5347** | **0.93** | **0.09** | **1.00** | **0.85** | **0.71** | **0.99** | **0.85** | **0.84** | **0.68** | **0.72** | **0.00** | **46.33** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 20 | 0.15 | 0.40 | 0.61 | 0.97 | 3532 | 1.00 | 0.00 | – | 1.00 | 0.95 | 1.00 | 0.85 | – | – | – | 0.00 | 13.96 |
| brak_w_dokumentach | 10 | – | – | – | – | 5459 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 50.52 |
| ciaglosc_przedmiotu | 20 | 0.36 | 0.64 | 0.72 | 0.95 | 5060 | 1.00 | 0.00 | – | 0.90 | 0.54 | 1.00 | – | 0.83 | 0.70 | 0.73 | 0.00 | 44.92 |
| fakt_jedna_scena | 20 | 0.90 | 1.00 | 1.00 | 0.95 | 5778 | 1.00 | 0.00 | – | 0.90 | 0.90 | 1.00 | – | – | – | – | 0.00 | 40.30 |
| falszywa_przeslanka | 5 | 0.57 | 0.70 | 0.80 | 0.80 | 6536 | 0.20 | 0.80 | – | 0.20 | 0.07 | 1.00 | – | – | – | – | 0.00 | 64.71 |
| kilka_zrodel | 30 | 0.51 | 0.70 | 0.73 | 0.84 | 5923 | 0.83 | 0.17 | – | 0.77 | 0.62 | 0.97 | – | 0.87 | 0.65 | 0.72 | 0.00 | 62.00 |
| potoczne_parafrazy | 10 | 0.78 | 1.00 | 1.00 | 0.93 | 5321 | 1.00 | 0.00 | – | 0.90 | 0.82 | 1.00 | – | – | – | – | 0.00 | 63.01 |
| spoza_zakresu | 5 | – | – | – | – | 7203 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 51.45 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 20 | 0.57 | 0.70 | 0.80 | 0.80 | 6164 | 0.80 | 0.80 | 1.00 | 0.20 | 0.07 | 1.00 | – | – | – | – | 0.00 | 54.30 |
| latwe | 30 | 0.86 | 1.00 | 1.00 | 0.94 | 5625 | 1.00 | 0.00 | – | 0.90 | 0.87 | 1.00 | – | – | – | – | 0.00 | 47.87 |
| srednie | 30 | 0.56 | 0.76 | 0.82 | 0.88 | 5631 | 0.87 | 0.13 | – | 0.80 | 0.71 | 0.97 | 0.80 | 0.92 | 0.75 | 0.81 | 0.00 | 48.97 |
| trudne | 40 | 0.21 | 0.48 | 0.60 | 0.93 | 4516 | 0.97 | 0.03 | – | 0.93 | 0.68 | 1.00 | 0.87 | 0.80 | 0.64 | 0.68 | 0.00 | 39.21 |
