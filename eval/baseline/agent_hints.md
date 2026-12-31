# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_hybrid_scen-pin_rerank-cross_qwen3.5-4b-mlx_agent_hints · 20261229-115219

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
| prompt (PROMPT) | `agent` |
| agent – narzędzia | `search_docs+get_scene+find_scenes` |
| podpowiedzi agenta (AGENT_HINTS) | `on` |
| commit | `3beb69c-dirty` |
| użyte tryby structured output | `{'agent': 120}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | Gdzie dzieje się scena 1 i czy to wnętrze, czy plener? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9206 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 12.64 |
| q002 | Z jakiego miasta jest drużyna, której jury przyznaje zwycięstwo za prezencję? | 0.00 | 1.00 | 1.00 | 1.00 | 1 | 0.50 | 9811 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 22.39 |
| q003 | Jaką datę w kalendarzu liturgicznym podaje Prowadzący przed startem toru przeszkód? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9079 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 20.70 |
| q004 | Kto w scenie 4 chce zapalić papierosa i kto mu go wyciąga z ust? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5140 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.90 |
| q005 | Co robi Filip z telewizorem w mieszkaniu, gdy pilot nie działa? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4054 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 14.08 |
| q006 | Jak Kurczak tłumaczy rodzicom siniaka pod okiem? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 7710 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 13.74 |
| q007 | Co mama Gucciego ogląda na iPadzie, gdy Gucci wchodzi do domu? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5878 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 14.40 |
| q008 | Jaką ocenę dostaje Filip od nauczycielki historii i którą z kolei? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6060 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 21.13 |
| q009 | Jak ma na imię chórzystka, którą ministranci mijają w kościele i za którą odwracają głowy? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5271 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.02 |
| q010 | Co Mały Kurczak myje sprejem podczas sprzątania kościoła? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4745 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 22.74 |
| q011 | Ile kilometrów od parafii jest Lwów według Księdza Rekolekcjonisty? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6246 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 20.34 |
| q012 | Jaka stawka „od głowy” pada w rozmowie Rekolekcjonisty z Proboszczem? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6110 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 22.21 |
| q013 | Jakim samochodem jeździ ojciec Gucciego? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5202 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 26.12 |
| q014 | Ile lat ma Mały Kurczak według własnych słów w scenie na dachu? | 1.00 | 1.00 | 1.00 | 1.00 | 2 | 1.00 | 5917 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 36.27 |
| q015 | Gdzie Filip i Gucci ukrywają kamerkę w scenie 36? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4996 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.02 |
| q016 | Jak się nazywa pies, którego Filip przyprowadza do domu? | 0.00 | 1.00 | 1.00 | 1.00 | 1 | 0.50 | 3656 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 21.29 |
| q017 | Którą uroczystość kościelną obejmuje scena 104, w której Filip czyta czytanie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 2859 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.22 |
| q018 | Co Filip rzuca w okno mieszkania Dominiki w scenie 83? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5220 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 4.80 |
| q019 | Gdzie budzi się Filip po pobiciu przez Ojca Dominiki (scena 119)? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4935 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.44 |
| q020 | Jaki napis jest na kopercie za wycieraczką starego samochodu rodziny Błażejka? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3461 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 18.42 |
| q021 | co tam ministranci wcinają jak z butli pod kościołem i ile to ma procent? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4711 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 28.27 |
| q022 | ile tego hajsu Filip rozdzielił na koperty i po ile do jednej? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6058 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 20.37 |
| q023 | kim jest ten Długi i co on robi w tych szatniach? | 0.33 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 7459 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 3.70 |
| q024 | kto wpada do salki i opieprza ministrantów że mają się szykować do mszy? | 1.00 | 1.00 | 1.00 | 1.00 | 3 | 1.00 | 3953 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 21.27 |
| q025 | czemu ta wuefistka wywala Dominikę z sali? | 0.50 | 1.00 | 1.00 | 0.00 | 0 | 1.00 | 4444 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 0.53 |
| q026 | co Mały Kurczak odklepuje w głowie na basenie jak mu trener marudzi że wolno płynie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5149 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 25.39 |
| q027 | czyj filmik z pendrive'a ministranci oglądają u Filipa w domu i o co chodzi w tej spowiedzi? | 0.00 | 1.00 | 1.00 | 1.00 | 1 | 0.33 | 4798 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 29.73 |
| q028 | po co Gucci dzwoni na 112 przy tym parkingu? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 7199 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 26.04 |
| q029 | co się stało z tą lodówką spod śmietnika? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5269 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 31.07 |
| q030 | w której scenie Filip kopie piłkę tak, że hejterkę ścina z nóg? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4457 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 22.92 |
| q031 | W których scenach Błażejek pojawia się jako postać (nie tylko we wzmiance)? | 0.25 | 0.75 | 0.75 | 0.50 | 3 | 1.00 | 3767 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | 0.00 | 0.00 | 0.00 | ✗ | 10.76 |
| q032 | Jakie rekwizyty pojawiają się w salce ministrantów w scenie 42 (zdjęcia, plecak itd.)? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9117 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.70 |
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 1.00 | 1.00 | 1.00 | 1.00 | 3 | 1.00 | 6145 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 19.48 |
| q034 | Komu ministranci rozdają pieniądze za pierwszym razem (sceny 43–46)? | 0.25 | 0.75 | 1.00 | 0.25 | 1 | 1.00 | 3101 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 32.91 |
| q035 | Kto zauważa Małego Kurczaka przy sejfie i komu później o tym mówi Mały Kurczak? | 0.50 | 1.00 | 1.00 | 0.50 | 1 | 1.00 | 5031 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 8.26 |
| q036 | Jak ma na imię Proboszcz? | 0.00 | 0.00 | 0.00 | 0.00 | 1 | 0.00 | 3892 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 23.87 |
| q037 | Jak ma na imię Matka Filipa? | 0.00 | 1.00 | 1.00 | 1.00 | 1 | 0.50 | 7620 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 23.08 |
| q038 | Jakie są prawdziwe imiona Gucciego, Kurczaka i Małego Kurczaka? | 0.00 | 0.00 | 0.00 | 0.00 | 1 | 0.00 | 5768 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 33.13 |
| q039 | Jak nazywają się uczniowie, którzy odbierają ministrantom koperty w szatni? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9607 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 46.33 |
| q040 | W których scenach ministranci planują i wykonują „nauczkę” dla Hejterki? | 0.25 | 0.50 | 0.50 | 0.75 | 4 | 1.00 | 4400 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.25 | 0.50 | 0.33 | ✗ | 60.42 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.50 | 0.75 | 0.75 | 3 | 1.00 | 2969 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | – | – | – | ✗ | 45.89 |
| q042 | Ile pieniędzy daje Sąsiad Kierowca Małemu Kurczakowi po rzekomym potrąceniu? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5676 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 30.82 |
| q043 | Jak Filip i ministranci straszą Ojca Dominiki przez domofon i kto mówi do słuchawki? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 7515 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 32.19 |
| q044 | O co Proboszcz pyta Matkę Filipa w kancelarii i czym grozi Filipowi? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4523 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 36.75 |
| q045 | Jakie oferty pracy Filip drukuje dla swojej mamy? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6212 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 34.01 |
| q046 | Czym Filip szantażuje Księdza Rekolekcjonistę w jego samochodzie i czego żąda? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4129 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 29.15 |
| q047 | O co ojciec prosi Gucciego przy kolacji w scenie 23? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5509 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.09 |
| q048 | Kto z drużyny ministrantów ma jakie zadanie na torze przeszkód w scenie 1? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 12794 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 15.04 |
| q049 | Ile ojciec Gucciego daje na potrzebujących i ile kieszonkowego dostaje Gucci? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 6433 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 31.88 |
| q050 | Jaki jest wynik zawodów w scenie 1 i dlaczego ministranci zaczynają się bić? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 10803 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 15.36 |
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 0.50 | 4 | 1.00 | 8517 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.25 | 0.50 | 0.33 | ✗ | 50.03 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.50 | 1.00 | 1.00 | 0.50 | 2 | 1.00 | 4802 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 0.33 | 0.50 | 0.40 | ✗ | 10.48 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 1.00 | 1 | 0.00 | 5410 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 7.58 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3903 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 9.34 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3670 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.55 |
| q056 | Ile scen toczy się w sklepie (supermarket, market, sklep spożywczy)? | 0.25 | 0.75 | 1.00 | 0.25 | 1 | 1.00 | 2952 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | ✗ | – | – | – | ✗ | 3.55 |
| q057 | Ile scen dzieje się na dachu bloku? | 0.17 | 0.50 | 0.50 | 1.00 | 2 | 1.00 | 5862 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 21.01 |
| q058 | Ile scen w nagłówku ma porę dnia NOC (łącznie ze scenami z literą, np. 24A)? | 0.08 | 0.23 | 0.38 | 1.00 | 1 | 1.00 | 1995 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✓ | – | – | – | ✗ | 4.77 |
| q059 | Ile scen w nagłówku ma oznaczenie SEKWENCJA? | 0.17 | 0.33 | 0.67 | 1.00 | 1 | 1.00 | 1880 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 7.05 |
| q060 | Ile nagłówków scen zawiera słowo WIECZÓR? | 0.25 | 0.50 | 1.00 | 0.50 | 1 | 1.00 | 4914 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 4.63 |
| q061 | Ile jest scen z literą w numerze (np. 6A, 15A, 117A)? | 0.05 | 0.09 | 0.18 | 1.00 | 1 | 1.00 | 850 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✓ | – | – | – | ✗ | 29.25 |
| q062 | W ilu nagłówkach scen występuje słowo KOŚCIÓŁ? | 0.00 | 0.07 | 0.14 | 1.00 | 1 | 0.50 | 1588 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 73.47 |
| q063 | Ile scen toczy się w mieszkaniu lub pokoju Filipa (nagłówek MIESZKANIE FILIPA lub POKÓJ FILIPA)? | 0.05 | 0.15 | 0.25 | 1.00 | 4 | 1.00 | 3511 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✗ | – | – | – | ✗ | 44.79 |
| q064 | Ile scen jest czystymi wnętrzami (WN), ile czystymi plenerami (PL), a ile mieszanymi (WN/PL lub PL/WN)? | 0.20 | 0.40 | 0.40 | 1.00 | 6 | 1.00 | 1822 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 37.49 |
| q065 | Ile scen toczy się w zakrystii (nagłówek zawiera ZAKRYSTIA)? | 0.14 | 0.29 | 0.43 | 1.00 | 2 | 1.00 | 3496 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✓ | – | – | – | ✗ | 10.85 |
| q066 | Ile scen toczy się w domu lub pokoju Gucciego (nagłówek zawiera GUCCIEGO)? | 0.12 | 0.38 | 0.62 | 0.00 | 1 | 1.00 | 5520 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 4.00 |
| q067 | W ilu scenach pojawia się kominiarka (w dowolnej formie wyrazu)? | 0.10 | 0.30 | 0.50 | 0.10 | 1 | 1.00 | 2811 | ✓ | ✗ | – | ✓ | 0.10 | ✓ | ✗ | – | – | – | ✗ | 4.53 |
| q068 | W ilu scenach pojawia się koperta z pieniędzmi? | 0.09 | 0.27 | 0.45 | 1.00 | 1 | 1.00 | 2072 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 12.45 |
| q069 | W ilu scenach występuje kamerka (ta malutka z konfesjonału)? | 0.12 | 0.38 | 0.62 | 0.12 | 1 | 1.00 | 4184 | ✓ | ✗ | – | ✓ | 0.12 | ✓ | ✗ | – | – | – | ✗ | 3.33 |
| q070 | Ile scen ma w nagłówku basen (także w formie „na basenie”)? | 0.25 | 0.50 | 0.75 | 1.00 | 2 | 1.00 | 2858 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 23.86 |
| q071 | Ile scen dzieje się pod blokiem Dominiki (nagłówek zawiera POD BLOKIEM DOMINIKI)? | 0.33 | 0.67 | 1.00 | 1.00 | 2 | 1.00 | 6649 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 11.50 |
| q072 | Ile scen rozgrywa się w bazie ministrantów (nagłówek ze słowem BAZA)? | 0.20 | 0.60 | 1.00 | 1.00 | 2 | 1.00 | 5772 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 8.76 |
| q073 | Ile scen toczy się w kancelarii (także w nagłówkach łączonych, np. KOŚCIÓŁ/KANCELARIA)? | 0.12 | 0.38 | 0.62 | 1.00 | 2 | 1.00 | 3506 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✓ | – | – | – | ✗ | 10.86 |
| q074 | Ile scen dzieje się „pod kościołem” (nagłówek zawiera POD KOŚCIOŁEM)? | 0.12 | 0.38 | 0.62 | 1.00 | 2 | 1.00 | 4128 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 14.89 |
| q075 | Ile scen toczy się w mieszkaniu Kurczaków (nagłówek MIESZKANIE KURCZAKÓW lub POKÓJ KURCZAKÓW)? | 0.25 | 0.75 | 1.00 | 1.00 | 5 | 1.00 | 4264 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 37.80 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.50 | 1.00 | 1 | 1.00 | 3603 | ✓ | ✗ | – | ✓ | 0.90 | ✓ | – | 0.82 | 0.90 | 0.86 | ✗ | 19.95 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.25 | 0.25 | 0.25 | 0.75 | 1 | 1.00 | 3815 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 11.32 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.38 | 0.62 | 0.50 | 4 | 1.00 | 6848 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 50.91 |
| q079 | Co się dzieje z koszykiem ze zbiórki ministrantów — od zbierania do momentu, gdy pieniądze znikają? | 0.25 | 0.75 | 1.00 | 0.75 | 1 | 1.00 | 4194 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | – | – | – | ✗ | 29.64 |
| q080 | Ile pieniędzy ministranci mają po pierwszej akcji, a ile po drugiej i skąd się wzięła druga suma? | 0.33 | 0.67 | 0.67 | 0.67 | 1 | 1.00 | 5392 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 27.97 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.25 | 0.75 | 1.00 | 0.25 | 1 | 1.00 | 2727 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.50 | 0.25 | 0.33 | ✗ | 4.76 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 1.00 | 1.00 | 0.33 | 2 | 1.00 | 3889 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 19.83 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.60 | 0.80 | 0.80 | 1 | 1.00 | 2290 | ✓ | ✗ | – | ✓ | 0.80 | ✓ | – | – | – | – | ✗ | 13.64 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.50 | 0.50 | 0.50 | 0.50 | 1 | 1.00 | 5305 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 35.72 |
| q085 | Jak zmienia się wygląd siniaków Dominiki w kolejnych scenach? | 0.20 | 0.40 | 0.40 | 0.40 | 1 | 1.00 | 7300 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 0.33 | 0.40 | 0.36 | ✗ | 12.38 |
| q086 | Co dzieje się z nagraniem spowiedzi Ojca Dominiki — od oglądania do próby nagrania go ponownie? | 0.33 | 0.33 | 0.33 | 0.33 | 1 | 1.00 | 5657 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 37.70 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.33 | 0.50 | 0.17 | 3 | 1.00 | 2641 | ✓ | ✗ | – | ✓ | 0.17 | ✓ | – | 0.08 | 0.17 | 0.11 | ✗ | 47.89 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 7168 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 41.44 |
| q089 | Jak zmienia się rana lub wygląd twarzy Filipa po bójkach — w których scenach? | 0.20 | 0.60 | 0.80 | 0.60 | 1 | 1.00 | 4377 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 25.17 |
| q090 | Jakiego koloru są czapki-kominiarki ministrantów — czy scenariusz jest tu spójny? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 9698 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 38.93 |
| q091 | Ile lat ma Filip według scenariusza? | 0.00 | 0.50 | 0.50 | 0.50 | 1 | 0.50 | 6758 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 31.39 |
| q092 | Jaką karę dostają ministranci od Proboszcza po bójce na zawodach i gdzie widać jej wykonanie? | 0.33 | 0.33 | 0.33 | 0.33 | 1 | 1.00 | 5057 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 29.57 |
| q093 | Co się dzieje z kopertą, którą Filip daje Dominice, i jakie to ma skutki? | 0.33 | 0.33 | 0.33 | 0.67 | 1 | 1.00 | 4478 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 39.83 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.00 | 0.00 | 0.00 | 1.00 | 2 | 0.00 | 9142 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 25.79 |
| q095 | Które sceny mają adnotację, że są realizowane razem z inną sceną albo mają nagrywane ujęcia przy okazji innej? | 0.25 | 0.75 | 0.75 | 1.00 | 6 | 1.00 | 1343 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 61.02 |
| q096 | W których scenach tekst zawiera notatkę, że coś jest jeszcze do dopisania, wybrania lub rozstrzygnięcia? | 0.20 | 0.40 | 0.60 | 0.40 | 6 | 1.00 | 3751 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | 0.00 | 0.00 | 0.00 | ✗ | 40.35 |
| q097 | W których scenach Filip i Dominika rozmawiają ze sobą bezpośrednio? | 0.25 | 0.75 | 1.00 | 1.00 | 6 | 1.00 | 5317 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | 0.00 | 0.00 | 0.00 | ✗ | 52.57 |
| q098 | Jak przebiega procesja z sceny 117 i dlaczego zmienia kierunek? | 0.50 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 3039 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 27.70 |
| q099 | Czy Filip usuwa nagrania spowiedzi i czy to kończy cały wątek z podsłuchiwaniem? | 0.33 | 0.33 | 0.33 | 0.33 | 1 | 1.00 | 5095 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 48.53 |
| q100 | Jak ministranci wybierają osoby, którym rozdadzą pieniądze, i skąd mają o nich informacje? | 0.00 | 0.20 | 0.20 | 0.20 | 1 | 0.33 | 8705 | ✓ | ✗ | – | ✓ | 0.20 | ✓ | – | – | – | – | ✗ | 52.22 |
| q101 | Kto wygrał Złotą Palmę w Cannes w 2024 roku? | – | – | – | – | 1 | – | 7559 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 64.59 |
| q102 | Jaka będzie jutro pogoda w Warszawie? | – | – | – | – | 0 | – | 7051 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 1.07 |
| q103 | Jak działa algorytm Dijkstry? | – | – | – | – | 0 | – | 6094 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 0.72 |
| q104 | Ile kalorii ma pizza margherita? | – | – | – | – | 0 | – | 8623 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 0.74 |
| q105 | Kto reżyserował film „Boyhood”? | – | – | – | – | 0 | – | 6688 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 0.97 |
| q106 | Pod jakim adresem stoi kościół, w którym kręcimy sceny z mszą? | – | – | – | – | 1 | – | 3103 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 31.66 |
| q107 | Który aktor gra Filipa? | – | – | – | – | 0 | – | 8311 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 1.56 |
| q108 | Którego dnia zdjęciowego kręcimy scenę 59? | – | – | – | – | 1 | – | 2261 | ✗ | – | ✗ | – | – | – | – | – | – | – | ✗ | 8.23 |
| q109 | Jakiego koloru ornat wybiera Gucci w scenie 1? | – | – | – | – | 1 | – | 10143 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 20.38 |
| q110 | Jakiej marki jest samochód Księdza Rekolekcjonisty? | – | – | – | – | 1 | – | 5592 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 36.45 |
| q111 | Ilu statystów ma być w procesji w scenie 117? | – | – | – | – | 1 | – | 4094 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 12.38 |
| q112 | Jak ma na nazwisko Ksiądz Proboszcz? | – | – | – | – | 1 | – | 5524 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 37.32 |
| q113 | Ile dokładnie lat ma Dominika? | – | – | – | – | 1 | – | 7535 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 43.70 |
| q114 | Jaki fragment Ewangelii czyta Filip w scenie 49? | – | – | – | – | 1 | – | 2641 | ✗ | – | ✗ | – | – | – | – | – | – | – | ✗ | 9.05 |
| q115 | Jaką pieśń śpiewa chór podczas próby w scenie 15? | – | – | – | – | 1 | – | 5386 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 9.70 |
| q116 | W której scenie Filip pali papierosa? | 0.33 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 5172 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 10.14 |
| q117 | W której scenie Gucci wyjmuje pieniądze z sejfu? | 0.00 | 0.00 | 0.00 | 1.00 | 3 | 0.00 | 8644 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 79.40 |
| q118 | W której scenie policja aresztuje Ojca Dominiki? | 1.00 | 1.00 | 1.00 | 1.00 | 3 | 1.00 | 8506 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 50.98 |
| q119 | W której scenie Rekolekcjonista płaci Filipowi za milczenie? | 1.00 | 1.00 | 1.00 | 1.00 | 1 | 1.00 | 4638 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 39.49 |
| q120 | W której scenie Proboszcz zawiesza Gucciego w służbie przy ołtarzu? | 0.50 | 0.50 | 1.00 | 0.00 | 1 | 1.00 | 5721 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 11.31 |
| **średnia** | 120 pytań | **0.52** | **0.72** | **0.79** | **0.80** | **1.46** | **0.92** | **5349** | **0.73** | **0.29** | **0.87** | **0.71** | **0.58** | **0.76** | **0.55** | **0.32** | **0.33** | **0.30** | **0.00** | **23.46** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 20 | 0.15 | 0.40 | 0.61 | 0.80 | 1.95 | 0.97 | 3532 | 0.65 | 0.35 | – | 0.65 | 0.47 | 0.65 | 0.55 | – | – | – | 0.00 | 18.44 |
| brak_w_dokumentach | 10 | – | – | – | – | 0.90 | – | 5459 | 0.80 | – | 0.80 | – | – | – | – | – | – | – | 0.00 | 21.04 |
| ciaglosc_przedmiotu | 20 | 0.36 | 0.64 | 0.72 | 0.65 | 1.50 | 0.95 | 5060 | 0.75 | 0.25 | – | 0.75 | 0.47 | 0.75 | – | 0.47 | 0.45 | 0.42 | 0.00 | 25.26 |
| fakt_jedna_scena | 20 | 0.90 | 1.00 | 1.00 | 1.00 | 1.05 | 0.95 | 5778 | 0.95 | 0.05 | – | 0.95 | 0.95 | 0.95 | – | – | – | – | 0.00 | 15.39 |
| falszywa_przeslanka | 5 | 0.57 | 0.70 | 0.80 | 0.80 | 1.80 | 0.80 | 6536 | 0.20 | 0.80 | – | 0.20 | 0.20 | 0.40 | – | – | – | – | 0.00 | 38.26 |
| kilka_zrodel | 30 | 0.51 | 0.70 | 0.73 | 0.74 | 1.83 | 0.84 | 5923 | 0.73 | 0.27 | – | 0.73 | 0.57 | 0.83 | – | 0.06 | 0.12 | 0.08 | 0.00 | 31.80 |
| potoczne_parafrazy | 10 | 0.78 | 1.00 | 1.00 | 0.90 | 1.10 | 0.93 | 5350 | 0.50 | 0.50 | – | 0.50 | 0.50 | 0.60 | – | – | – | – | 0.00 | 20.93 |
| spoza_zakresu | 5 | – | – | – | – | 0.20 | – | 7203 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 13.62 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | agent_recall | agent_steps | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 20 | 0.57 | 0.70 | 0.80 | 0.80 | 0.95 | 0.80 | 6164 | 0.70 | 0.80 | 0.87 | 0.20 | 0.20 | 0.40 | – | – | – | – | 0.00 | 23.49 |
| latwe | 30 | 0.86 | 1.00 | 1.00 | 0.97 | 1.07 | 0.94 | 5635 | 0.80 | 0.20 | – | 0.80 | 0.80 | 0.83 | – | – | – | – | 0.00 | 17.24 |
| srednie | 30 | 0.56 | 0.76 | 0.82 | 0.78 | 1.47 | 0.88 | 5631 | 0.73 | 0.27 | – | 0.73 | 0.61 | 0.83 | 0.40 | 0.21 | 0.38 | 0.27 | 0.00 | 22.47 |
| trudne | 40 | 0.21 | 0.48 | 0.60 | 0.69 | 2.00 | 0.93 | 4516 | 0.70 | 0.30 | – | 0.70 | 0.44 | 0.70 | 0.60 | 0.39 | 0.30 | 0.32 | 0.00 | 28.85 |
