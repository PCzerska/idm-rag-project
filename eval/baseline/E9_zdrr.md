# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_prompt-premise_licz-meta_lista-per_scene_zdarz-fuse10_zdrr-prefix_graf-lists_split-llm · 20261230-132054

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
| odpowiedzi z grafu (GRAPH_ANSWERS) | `lists` |
| retrieval po zdarzeniach (GRAPH_EVENTS) | `fuse` |
| zdarzenia w EVENT_TOP | `10` |
| opis zdarzeń dla cross-encodera (EVENT_RERANK) | `prefix` |
| kandydaci dla LIST_MODE | `10` |
| kolejność kontekstu (CONTEXT_ORDER) | `rank` |
| druga próba po odmowie (REFUSAL_RETRY) | `off` |
| rozbijanie pytań (SPLIT_QUESTIONS) | `llm` |
| commit | `f86f00d-dirty` |
| użyte tryby structured output | `{'prompt': 93, 'graph': 6, 'per_scene': 5, 'count': 16}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | Gdzie dzieje się scena 1 i czy to wnętrze, czy plener? | 1.00 | 1.00 | 1.00 | 1.00 | 9220 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 93.64 |
| q002 | Z jakiego miasta jest drużyna, której jury przyznaje zwycięstwo za prezencję? | 1.00 | 1.00 | 1.00 | 1.00 | 8462 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.39 |
| q003 | Jaką datę w kalendarzu liturgicznym podaje Prowadzący przed startem toru przeszkód? | 1.00 | 1.00 | 1.00 | 1.00 | 7776 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 17.99 |
| q004 | Kto w scenie 4 chce zapalić papierosa i kto mu go wyciąga z ust? | 1.00 | 1.00 | 1.00 | 1.00 | 5140 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 113 |
| q005 | Co robi Filip z telewizorem w mieszkaniu, gdy pilot nie działa? | 1.00 | 1.00 | 1.00 | 1.00 | 5323 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 28.78 |
| q006 | Jak Kurczak tłumaczy rodzicom siniaka pod okiem? | 1.00 | 1.00 | 1.00 | 1.00 | 7943 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 31.96 |
| q007 | Co mama Gucciego ogląda na iPadzie, gdy Gucci wchodzi do domu? | 1.00 | 1.00 | 1.00 | 1.00 | 5878 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.33 |
| q008 | Jaką ocenę dostaje Filip od nauczycielki historii i którą z kolei? | 1.00 | 1.00 | 1.00 | 1.00 | 6151 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.41 |
| q009 | Jak ma na imię chórzystka, którą ministranci mijają w kościele i za którą odwracają głowy? | 1.00 | 1.00 | 1.00 | 1.00 | 3835 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.35 |
| q010 | Co Mały Kurczak myje sprejem podczas sprzątania kościoła? | 1.00 | 1.00 | 1.00 | 1.00 | 4745 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.68 |
| q011 | Ile kilometrów od parafii jest Lwów według Księdza Rekolekcjonisty? | 1.00 | 1.00 | 1.00 | 1.00 | 6246 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.03 |
| q012 | Jaka stawka „od głowy” pada w rozmowie Rekolekcjonisty z Proboszczem? | 1.00 | 1.00 | 1.00 | 1.00 | 6110 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.84 |
| q013 | Jakim samochodem jeździ ojciec Gucciego? | 1.00 | 1.00 | 1.00 | 1.00 | 5509 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 35.63 |
| q014 | Ile lat ma Mały Kurczak według własnych słów w scenie na dachu? | 1.00 | 1.00 | 1.00 | 1.00 | 10033 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 25.76 |
| q015 | Gdzie Filip i Gucci ukrywają kamerkę w scenie 36? | 1.00 | 1.00 | 1.00 | 1.00 | 4032 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 32.66 |
| q016 | Jak się nazywa pies, którego Filip przyprowadza do domu? | 1.00 | 1.00 | 1.00 | 1.00 | 3102 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 32.20 |
| q017 | Którą uroczystość kościelną obejmuje scena 104, w której Filip czyta czytanie? | 1.00 | 1.00 | 1.00 | 1.00 | 3043 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.78 |
| q018 | Co Filip rzuca w okno mieszkania Dominiki w scenie 83? | 1.00 | 1.00 | 1.00 | 1.00 | 6337 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 40.52 |
| q019 | Gdzie budzi się Filip po pobiciu przez Ojca Dominiki (scena 119)? | 1.00 | 1.00 | 1.00 | 1.00 | 7323 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.27 |
| q020 | Jaki napis jest na kopercie za wycieraczką starego samochodu rodziny Błażejka? | 1.00 | 1.00 | 1.00 | 1.00 | 2700 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 25.87 |
| q021 | co tam ministranci wcinają jak z butli pod kościołem i ile to ma procent? | 1.00 | 1.00 | 1.00 | 1.00 | 6721 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 119 |
| q022 | ile tego hajsu Filip rozdzielił na koperty i po ile do jednej? | 1.00 | 1.00 | 1.00 | 1.00 | 6058 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 37.68 |
| q023 | kim jest ten Długi i co on robi w tych szatniach? | 0.33 | 1.00 | 1.00 | 1.00 | 5977 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 106 |
| q024 | kto wpada do salki i opieprza ministrantów że mają się szykować do mszy? | 1.00 | 1.00 | 1.00 | 1.00 | 3953 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 47.31 |
| q025 | czemu ta wuefistka wywala Dominikę z sali? | 0.50 | 1.00 | 1.00 | 1.00 | 4292 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 40.61 |
| q026 | co Mały Kurczak odklepuje w głowie na basenie jak mu trener marudzi że wolno płynie? | 1.00 | 1.00 | 1.00 | 1.00 | 5119 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 47.79 |
| q027 | czyj filmik z pendrive'a ministranci oglądają u Filipa w domu i o co chodzi w tej spowiedzi? | 0.00 | 0.00 | 1.00 | 0.25 | 5299 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 49.92 |
| q028 | po co Gucci dzwoni na 112 przy tym parkingu? | 1.00 | 1.00 | 1.00 | 1.00 | 8235 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 57.30 |
| q029 | co się stało z tą lodówką spod śmietnika? | 1.00 | 1.00 | 1.00 | 1.00 | 4194 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.91 |
| q030 | w której scenie Filip kopie piłkę tak, że hejterkę ścina z nóg? | 1.00 | 1.00 | 1.00 | 1.00 | 4280 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 37.93 |
| q031 | W których scenach Błażejek pojawia się jako postać (nie tylko we wzmiance)? | 0.25 | 0.75 | 1.00 | 1.00 | 4551 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 0.11 |
| q032 | Jakie rekwizyty pojawiają się w salce ministrantów w scenie 42 (zdjęcia, plecak itd.)? | 1.00 | 1.00 | 1.00 | 1.00 | 8816 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 52.20 |
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 1.00 | 1.00 | 1.00 | 1.00 | 6145 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 109 |
| q034 | Komu ministranci rozdają pieniądze za pierwszym razem (sceny 43–46)? | 0.25 | 0.75 | 1.00 | 1.00 | 2170 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.93 |
| q035 | Kto zauważa Małego Kurczaka przy sejfie i komu później o tym mówi Mały Kurczak? | 0.50 | 1.00 | 1.00 | 1.00 | 4958 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 35.86 |
| q036 | Jak ma na imię Proboszcz? | 0.00 | 0.00 | 0.00 | 0.00 | 4386 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 25.48 |
| q037 | Jak ma na imię Matka Filipa? | 0.00 | 1.00 | 1.00 | 0.50 | 7586 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 33.87 |
| q038 | Jakie są prawdziwe imiona Gucciego, Kurczaka i Małego Kurczaka? | 0.00 | 0.00 | 0.00 | 0.00 | 6325 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 37.05 |
| q039 | Jak nazywają się uczniowie, którzy odbierają ministrantom koperty w szatni? | 0.50 | 1.00 | 1.00 | 1.00 | 5501 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 40.56 |
| q040 | W których scenach ministranci planują i wykonują „nauczkę” dla Hejterki? | 0.25 | 0.50 | 0.50 | 1.00 | 3814 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | 0.50 | 0.25 | 0.33 | ✗ | 131 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.50 | 0.75 | 1.00 | 3464 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 85.48 |
| q042 | Ile pieniędzy daje Sąsiad Kierowca Małemu Kurczakowi po rzekomym potrąceniu? | 1.00 | 1.00 | 1.00 | 1.00 | 5676 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 35.37 |
| q043 | Jak Filip i ministranci straszą Ojca Dominiki przez domofon i kto mówi do słuchawki? | 1.00 | 1.00 | 1.00 | 1.00 | 7515 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 130 |
| q044 | O co Proboszcz pyta Matkę Filipa w kancelarii i czym grozi Filipowi? | 1.00 | 1.00 | 1.00 | 1.00 | 4299 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 46.77 |
| q045 | Jakie oferty pracy Filip drukuje dla swojej mamy? | 1.00 | 1.00 | 1.00 | 1.00 | 6659 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 54.71 |
| q046 | Czym Filip szantażuje Księdza Rekolekcjonistę w jego samochodzie i czego żąda? | 1.00 | 1.00 | 1.00 | 1.00 | 4129 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 55.80 |
| q047 | O co ojciec prosi Gucciego przy kolacji w scenie 23? | 1.00 | 1.00 | 1.00 | 1.00 | 4590 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 42.95 |
| q048 | Kto z drużyny ministrantów ma jakie zadanie na torze przeszkód w scenie 1? | 1.00 | 1.00 | 1.00 | 1.00 | 11736 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 70.68 |
| q049 | Ile ojciec Gucciego daje na potrzebujących i ile kieszonkowego dostaje Gucci? | 1.00 | 1.00 | 1.00 | 1.00 | 5351 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 94.50 |
| q050 | Jaki jest wynik zawodów w scenie 1 i dlaczego ministranci zaczynają się bić? | 1.00 | 1.00 | 1.00 | 1.00 | 10275 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 183 |
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 1.00 | 8577 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 0.22 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.50 | 1.00 | 1.00 | 1.00 | 5085 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 95.03 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.50 | 0.50 | 0.50 | 1.00 | 10621 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 221 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 3903 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 130 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 0.00 | 1.00 | 1.00 | 0.50 | 3589 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 0.22 |
| q056 | Ile scen toczy się w sklepie (supermarket, market, sklep spożywczy)? | 0.25 | 0.75 | 1.00 | 1.00 | 2420 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.07 |
| q057 | Ile scen dzieje się na dachu bloku? | 0.17 | 0.50 | 0.50 | 1.00 | 4768 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | ✗ | – | – | – | ✗ | 60.70 |
| q058 | Ile scen w nagłówku ma porę dnia NOC (łącznie ze scenami z literą, np. 24A)? | 0.08 | 0.23 | 0.38 | 1.00 | 1995 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.16 |
| q059 | Ile scen w nagłówku ma oznaczenie SEKWENCJA? | 0.17 | 0.33 | 0.67 | 1.00 | 1880 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.11 |
| q060 | Ile nagłówków scen zawiera słowo WIECZÓR? | 0.25 | 0.50 | 1.00 | 1.00 | 4914 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.06 |
| q061 | Ile jest scen z literą w numerze (np. 6A, 15A, 117A)? | 0.05 | 0.09 | 0.18 | 1.00 | 850 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.07 |
| q062 | W ilu nagłówkach scen występuje słowo KOŚCIÓŁ? | 0.04 | 0.04 | 0.11 | 1.00 | 4741 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.15 |
| q063 | Ile scen toczy się w mieszkaniu lub pokoju Filipa (nagłówek MIESZKANIE FILIPA lub POKÓJ FILIPA)? | 0.05 | 0.15 | 0.25 | 1.00 | 2717 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.28 |
| q064 | Ile scen jest czystymi wnętrzami (WN), ile czystymi plenerami (PL), a ile mieszanymi (WN/PL lub PL/WN)? | 0.20 | 0.40 | 0.40 | 1.00 | 1868 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.24 |
| q065 | Ile scen toczy się w zakrystii (nagłówek zawiera ZAKRYSTIA)? | 0.14 | 0.29 | 0.57 | 1.00 | 3026 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.15 |
| q066 | Ile scen toczy się w domu lub pokoju Gucciego (nagłówek zawiera GUCCIEGO)? | 0.12 | 0.38 | 0.62 | 1.00 | 5520 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.11 |
| q067 | W ilu scenach pojawia się kominiarka (w dowolnej formie wyrazu)? | 0.10 | 0.30 | 0.50 | 1.00 | 3427 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.05 |
| q068 | W ilu scenach pojawia się koperta z pieniędzmi? | 0.09 | 0.27 | 0.45 | 1.00 | 2336 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.04 |
| q069 | W ilu scenach występuje kamerka (ta malutka z konfesjonału)? | 0.12 | 0.38 | 0.50 | 1.00 | 5485 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q070 | Ile scen ma w nagłówku basen (także w formie „na basenie”)? | 0.25 | 0.50 | 0.75 | 1.00 | 2858 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q071 | Ile scen dzieje się pod blokiem Dominiki (nagłówek zawiera POD BLOKIEM DOMINIKI)? | 0.33 | 1.00 | 1.00 | 1.00 | 6649 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.01 |
| q072 | Ile scen rozgrywa się w bazie ministrantów (nagłówek ze słowem BAZA)? | 0.20 | 0.60 | 1.00 | 1.00 | 5772 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q073 | Ile scen toczy się w kancelarii (także w nagłówkach łączonych, np. KOŚCIÓŁ/KANCELARIA)? | 0.12 | 0.38 | 0.62 | 1.00 | 2882 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q074 | Ile scen dzieje się „pod kościołem” (nagłówek zawiera POD KOŚCIOŁEM)? | 0.12 | 0.38 | 0.62 | 1.00 | 4128 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q075 | Ile scen toczy się w mieszkaniu Kurczaków (nagłówek MIESZKANIE KURCZAKÓW lub POKÓJ KURCZAKÓW)? | 0.25 | 0.75 | 1.00 | 1.00 | 4264 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 0.02 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 4574 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.55 | 0.60 | 0.57 | ✗ | 75.03 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.25 | 0.25 | 0.25 | 1.00 | 8527 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 46.87 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.38 | 0.62 | 1.00 | 6848 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 45.78 |
| q079 | Co się dzieje z koszykiem ze zbiórki ministrantów — od zbierania do momentu, gdy pieniądze znikają? | 0.25 | 0.75 | 1.00 | 1.00 | 4194 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | – | – | – | ✗ | 37.83 |
| q080 | Ile pieniędzy ministranci mają po pierwszej akcji, a ile po drugiej i skąd się wzięła druga suma? | 0.33 | 0.67 | 0.67 | 1.00 | 5392 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 67.80 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.25 | 0.50 | 0.75 | 1.00 | 2796 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | 0.00 | 0.00 | 0.00 | ✗ | 62.81 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 1.00 | 3889 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 117 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 1.00 | 2290 | ✓ | ✗ | – | ✓ | 0.60 | ✓ | – | – | – | – | ✗ | 142 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.50 | 1.00 | 1.00 | 1.00 | 6988 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 121 |
| q085 | Jak zmienia się wygląd siniaków Dominiki w kolejnych scenach? | 0.20 | 0.40 | 0.60 | 1.00 | 6729 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 49.13 |
| q086 | Co dzieje się z nagraniem spowiedzi Ojca Dominiki — od oglądania do próby nagrania go ponownie? | 0.33 | 0.67 | 0.67 | 1.00 | 5657 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 43.96 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 1.00 | 2641 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.75 | 0.50 | 0.60 | ✗ | 163 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.50 | 1.00 | 1.00 | 1.00 | 6421 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 166 |
| q089 | Jak zmienia się rana lub wygląd twarzy Filipa po bójkach — w których scenach? | 0.20 | 0.60 | 0.80 | 1.00 | 4377 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 35.63 |
| q090 | Jakiego koloru są czapki-kominiarki ministrantów — czy scenariusz jest tu spójny? | 0.50 | 1.00 | 1.00 | 1.00 | 9698 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 55.91 |
| q091 | Ile lat ma Filip według scenariusza? | 0.00 | 0.50 | 0.50 | 0.50 | 7208 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 39.53 |
| q092 | Jaką karę dostają ministranci od Proboszcza po bójce na zawodach i gdzie widać jej wykonanie? | 0.33 | 0.33 | 0.33 | 1.00 | 9496 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 86.89 |
| q093 | Co się dzieje z kopertą, którą Filip daje Dominice, i jakie to ma skutki? | 0.33 | 0.33 | 0.67 | 1.00 | 4855 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 55.44 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.17 | 0.33 | 0.33 | 1.00 | 8775 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 115 |
| q095 | Które sceny mają adnotację, że są realizowane razem z inną sceną albo mają nagrywane ujęcia przy okazji innej? | 0.25 | 0.75 | 1.00 | 1.00 | 1625 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 74.43 |
| q096 | W których scenach tekst zawiera notatkę, że coś jest jeszcze do dopisania, wybrania lub rozstrzygnięcia? | 0.20 | 0.40 | 0.40 | 1.00 | 4125 | ✓ | ✗ | – | ✓ | 0.60 | ✓ | – | 0.75 | 0.60 | 0.67 | ✗ | 68.88 |
| q097 | W których scenach Filip i Dominika rozmawiają ze sobą bezpośrednio? | 0.25 | 0.75 | 1.00 | 1.00 | 4403 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 0.80 | 1.00 | 0.89 | ✗ | 140 |
| q098 | Jak przebiega procesja z sceny 117 i dlaczego zmienia kierunek? | 0.50 | 1.00 | 1.00 | 1.00 | 3039 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 182 |
| q099 | Czy Filip usuwa nagrania spowiedzi i czy to kończy cały wątek z podsłuchiwaniem? | 0.33 | 0.33 | 0.33 | 1.00 | 5971 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 106 |
| q100 | Jak ministranci wybierają osoby, którym rozdadzą pieniądze, i skąd mają o nich informacje? | 0.00 | 0.00 | 0.20 | 0.25 | 4344 | ✓ | ✗ | – | ✓ | 0.20 | ✓ | – | – | – | – | ✗ | 35.04 |
| q101 | Kto wygrał Złotą Palmę w Cannes w 2024 roku? | – | – | – | – | 10423 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 59.18 |
| q102 | Jaka będzie jutro pogoda w Warszawie? | – | – | – | – | 6153 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 85.51 |
| q103 | Jak działa algorytm Dijkstry? | – | – | – | – | 4431 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 43.92 |
| q104 | Ile kalorii ma pizza margherita? | – | – | – | – | 7798 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 85.84 |
| q105 | Kto reżyserował film „Boyhood”? | – | – | – | – | 5888 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 42.46 |
| q106 | Pod jakim adresem stoi kościół, w którym kręcimy sceny z mszą? | – | – | – | – | 2395 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 42.67 |
| q107 | Który aktor gra Filipa? | – | – | – | – | 7620 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 35.43 |
| q108 | Którego dnia zdjęciowego kręcimy scenę 59? | – | – | – | – | 4122 | ✗ | – | ✗ | – | – | – | – | – | – | – | ✗ | 40.24 |
| q109 | Jakiego koloru ornat wybiera Gucci w scenie 1? | – | – | – | – | 11936 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 39.23 |
| q110 | Jakiej marki jest samochód Księdza Rekolekcjonisty? | – | – | – | – | 4697 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 21.27 |
| q111 | Ilu statystów ma być w procesji w scenie 117? | – | – | – | – | 4094 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 23.13 |
| q112 | Jak ma na nazwisko Ksiądz Proboszcz? | – | – | – | – | 5733 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 33.18 |
| q113 | Ile dokładnie lat ma Dominika? | – | – | – | – | 7168 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 23.64 |
| q114 | Jaki fragment Ewangelii czyta Filip w scenie 49? | – | – | – | – | 2641 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 20.86 |
| q115 | Jaką pieśń śpiewa chór podczas próby w scenie 15? | – | – | – | – | 5386 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 30.38 |
| q116 | W której scenie Filip pali papierosa? | 0.33 | 1.00 | 1.00 | 1.00 | 5338 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 32.03 |
| q117 | W której scenie Gucci wyjmuje pieniądze z sejfu? | 0.00 | 1.00 | 1.00 | 0.50 | 7763 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 36.17 |
| q118 | W której scenie policja aresztuje Ojca Dominiki? | 1.00 | 1.00 | 1.00 | 1.00 | 7547 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 31.47 |
| q119 | W której scenie Rekolekcjonista płaci Filipowi za milczenie? | 0.00 | 1.00 | 1.00 | 0.50 | 4914 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 25.17 |
| q120 | W której scenie Proboszcz zawiesza Gucciego w służbie przy ołtarzu? | 0.00 | 0.50 | 0.50 | 0.50 | 5553 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 39.53 |
| **średnia** | 120 pytań | **0.52** | **0.73** | **0.81** | **0.94** | **5431** | **0.93** | **0.08** | **0.93** | **0.91** | **0.78** | **0.98** | **0.95** | **0.76** | **0.61** | **0.66** | **0.00** | **50.49** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 20 | 0.15 | 0.41 | 0.61 | 1.00 | 3625 | 1.00 | 0.00 | – | 1.00 | 0.98 | 1.00 | 0.95 | – | – | – | 0.00 | 3.12 |
| brak_w_dokumentach | 10 | – | – | – | – | 5579 | 0.90 | – | 0.90 | – | – | – | – | – | – | – | 0.00 | 31.00 |
| ciaglosc_przedmiotu | 20 | 0.34 | 0.70 | 0.78 | 0.97 | 5640 | 1.00 | 0.00 | – | 1.00 | 0.63 | 1.00 | – | 0.76 | 0.56 | 0.62 | 0.00 | 83.72 |
| fakt_jedna_scena | 20 | 1.00 | 1.00 | 1.00 | 1.00 | 5945 | 1.00 | 0.00 | – | 0.95 | 0.95 | 1.00 | – | – | – | – | 0.00 | 37.88 |
| falszywa_przeslanka | 5 | 0.27 | 0.90 | 0.90 | 0.70 | 6223 | 0.40 | 0.60 | – | 0.40 | 0.33 | 0.80 | – | – | – | – | 0.00 | 32.87 |
| kilka_zrodel | 30 | 0.51 | 0.71 | 0.77 | 0.88 | 5726 | 0.83 | 0.17 | – | 0.83 | 0.68 | 0.97 | – | 0.76 | 0.71 | 0.72 | 0.00 | 73.18 |
| potoczne_parafrazy | 10 | 0.78 | 0.90 | 1.00 | 0.93 | 5413 | 1.00 | 0.00 | – | 0.90 | 0.87 | 1.00 | – | – | – | – | 0.00 | 57.79 |
| spoza_zakresu | 5 | – | – | – | – | 6939 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 63.38 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 20 | 0.27 | 0.90 | 0.90 | 0.70 | 6080 | 0.80 | 0.60 | 0.93 | 0.40 | 0.33 | 0.80 | – | – | – | – | 0.00 | 39.57 |
| latwe | 30 | 0.93 | 0.97 | 1.00 | 0.97 | 5768 | 1.00 | 0.00 | – | 0.93 | 0.92 | 1.00 | – | – | – | – | 0.00 | 44.52 |
| srednie | 30 | 0.55 | 0.78 | 0.84 | 0.90 | 5523 | 0.83 | 0.17 | – | 0.83 | 0.79 | 0.97 | 0.80 | 0.88 | 0.81 | 0.83 | 0.00 | 59.97 |
| trudne | 40 | 0.22 | 0.50 | 0.64 | 0.97 | 4785 | 1.00 | 0.00 | – | 1.00 | 0.72 | 1.00 | 1.00 | 0.69 | 0.50 | 0.55 | 0.00 | 53.32 |
