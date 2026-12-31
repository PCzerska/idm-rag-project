# pytania_dev_scenariusz_sceny_prepared_qwen3-embedding-0.6b_qwen3.5-4b-mlx · 20261205-192623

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
| retrieval (RETRIEVAL) | `vector` |
| filtr scen (SCENE_FILTER) | `off` |
| LLM | `qwen3.5:4b-mlx` |
| temperature | `0.0` |
| reasoning effort | `none` |
| structured output | `prompt` |
| commit | `c1ce87d` |
| użyte tryby structured output | `{'prompt': 120}` |

## Wyniki per pytanie

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | Gdzie dzieje się scena 1 i czy to wnętrze, czy plener? | 0.00 | 0.00 | 0.00 | 0.00 | 1100 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 3.34 |
| q002 | Z jakiego miasta jest drużyna, której jury przyznaje zwycięstwo za prezencję? | 1.00 | 1.00 | 1.00 | 1.00 | 9898 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 4.93 |
| q003 | Jaką datę w kalendarzu liturgicznym podaje Prowadzący przed startem toru przeszkód? | 1.00 | 1.00 | 1.00 | 1.00 | 8447 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 4.68 |
| q004 | Kto w scenie 4 chce zapalić papierosa i kto mu go wyciąga z ust? | 1.00 | 1.00 | 1.00 | 1.00 | 4633 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.50 |
| q005 | Co robi Filip z telewizorem w mieszkaniu, gdy pilot nie działa? | 1.00 | 1.00 | 1.00 | 1.00 | 5590 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.32 |
| q006 | Jak Kurczak tłumaczy rodzicom siniaka pod okiem? | 0.00 | 1.00 | 1.00 | 0.50 | 3541 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 2.84 |
| q007 | Co mama Gucciego ogląda na iPadzie, gdy Gucci wchodzi do domu? | 1.00 | 1.00 | 1.00 | 1.00 | 5878 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.43 |
| q008 | Jaką ocenę dostaje Filip od nauczycielki historii i którą z kolei? | 0.00 | 0.00 | 1.00 | 0.20 | 7131 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.97 |
| q009 | Jak ma na imię chórzystka, którą ministranci mijają w kościele i za którą odwracają głowy? | 1.00 | 1.00 | 1.00 | 1.00 | 9706 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 6.12 |
| q010 | Co Mały Kurczak myje sprejem podczas sprzątania kościoła? | 0.00 | 1.00 | 1.00 | 0.33 | 5067 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.45 |
| q011 | Ile kilometrów od parafii jest Lwów według Księdza Rekolekcjonisty? | 1.00 | 1.00 | 1.00 | 1.00 | 5593 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 3.12 |
| q012 | Jaka stawka „od głowy” pada w rozmowie Rekolekcjonisty z Proboszczem? | 0.00 | 1.00 | 1.00 | 0.50 | 5753 | ✓ | ✗ | – | ✓ | 1.00 | ✗ | – | – | – | – | ✗ | 3.31 |
| q013 | Jakim samochodem jeździ ojciec Gucciego? | 1.00 | 1.00 | 1.00 | 1.00 | 6585 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 3.95 |
| q014 | Ile lat ma Mały Kurczak według własnych słów w scenie na dachu? | 0.00 | 0.00 | 0.00 | 0.00 | 2846 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 2.65 |
| q015 | Gdzie Filip i Gucci ukrywają kamerkę w scenie 36? | 0.00 | 1.00 | 1.00 | 0.50 | 4858 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 4.32 |
| q016 | Jak się nazywa pies, którego Filip przyprowadza do domu? | 0.00 | 0.00 | 0.00 | 0.00 | 4832 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 3.56 |
| q017 | Którą uroczystość kościelną obejmuje scena 104, w której Filip czyta czytanie? | 1.00 | 1.00 | 1.00 | 1.00 | 2632 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 2.95 |
| q018 | Co Filip rzuca w okno mieszkania Dominiki w scenie 83? | 1.00 | 1.00 | 1.00 | 1.00 | 5416 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 4.99 |
| q019 | Gdzie budzi się Filip po pobiciu przez Ojca Dominiki (scena 119)? | 0.00 | 0.00 | 0.00 | 0.00 | 5416 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 4.94 |
| q020 | Jaki napis jest na kopercie za wycieraczką starego samochodu rodziny Błażejka? | 1.00 | 1.00 | 1.00 | 1.00 | 5297 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 4.82 |
| q021 | co tam ministranci wcinają jak z butli pod kościołem i ile to ma procent? | 1.00 | 1.00 | 1.00 | 1.00 | 9317 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.87 |
| q022 | ile tego hajsu Filip rozdzielił na koperty i po ile do jednej? | 1.00 | 1.00 | 1.00 | 1.00 | 7161 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.39 |
| q023 | kim jest ten Długi i co on robi w tych szatniach? | 0.33 | 1.00 | 1.00 | 1.00 | 5568 | ✓ | ✗ | – | ✓ | 0.67 | ✓ | – | – | – | – | ✗ | 8.87 |
| q024 | kto wpada do salki i opieprza ministrantów że mają się szykować do mszy? | 1.00 | 1.00 | 1.00 | 1.00 | 2562 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 5.06 |
| q025 | czemu ta wuefistka wywala Dominikę z sali? | 0.00 | 0.00 | 0.00 | 0.00 | 7698 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 14.96 |
| q026 | co Mały Kurczak odklepuje w głowie na basenie jak mu trener marudzi że wolno płynie? | 1.00 | 1.00 | 1.00 | 1.00 | 4360 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.22 |
| q027 | czyj filmik z pendrive'a ministranci oglądają u Filipa w domu i o co chodzi w tej spowiedzi? | 1.00 | 1.00 | 1.00 | 1.00 | 8633 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 10.74 |
| q028 | po co Gucci dzwoni na 112 przy tym parkingu? | 1.00 | 1.00 | 1.00 | 1.00 | 4638 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.81 |
| q029 | co się stało z tą lodówką spod śmietnika? | 1.00 | 1.00 | 1.00 | 1.00 | 3178 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 9.37 |
| q030 | w której scenie Filip kopie piłkę tak, że hejterkę ścina z nóg? | 1.00 | 1.00 | 1.00 | 1.00 | 5829 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.23 |
| q031 | W których scenach Błażejek pojawia się jako postać (nie tylko we wzmiance)? | 0.25 | 0.75 | 0.75 | 1.00 | 3875 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | 1.00 | 0.75 | 0.86 | ✗ | 9.65 |
| q032 | Jakie rekwizyty pojawiają się w salce ministrantów w scenie 42 (zdjęcia, plecak itd.)? | 0.00 | 1.00 | 1.00 | 0.50 | 8351 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.47 |
| q033 | Ile pieniędzy jest w scenie w Bazie po akcji z sejfem i ile z tego wziął Mały Kurczak? | 0.00 | 0.00 | 0.00 | 0.00 | 4141 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 8.81 |
| q034 | Komu ministranci rozdają pieniądze za pierwszym razem (sceny 43–46)? | 0.00 | 0.00 | 0.00 | 0.00 | 3290 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 5.86 |
| q035 | Kto zauważa Małego Kurczaka przy sejfie i komu później o tym mówi Mały Kurczak? | 0.50 | 1.00 | 1.00 | 1.00 | 2846 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 5.44 |
| q036 | Jak ma na imię Proboszcz? | 0.00 | 0.00 | 0.00 | 0.00 | 3028 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 4.48 |
| q037 | Jak ma na imię Matka Filipa? | 0.00 | 0.00 | 0.00 | 0.00 | 3623 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 6.51 |
| q038 | Jakie są prawdziwe imiona Gucciego, Kurczaka i Małego Kurczaka? | 0.00 | 0.00 | 0.00 | 0.00 | 6339 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 9.22 |
| q039 | Jak nazywają się uczniowie, którzy odbierają ministrantom koperty w szatni? | 0.00 | 0.50 | 1.00 | 0.50 | 9915 | ✓ | ✗ | – | ✓ | 0.50 | ✗ | – | – | – | – | ✗ | 11.96 |
| q040 | W których scenach ministranci planują i wykonują „nauczkę” dla Hejterki? | 0.25 | 0.50 | 0.50 | 1.00 | 8765 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | 1.00 | 0.50 | 0.67 | ✗ | 13.60 |
| q041 | Co ministranci robią Portierce z basenu — w których scenach i jak to się kończy? | 0.25 | 0.75 | 0.75 | 1.00 | 3128 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 7.99 |
| q042 | Ile pieniędzy daje Sąsiad Kierowca Małemu Kurczakowi po rzekomym potrąceniu? | 0.00 | 1.00 | 1.00 | 0.50 | 4445 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.12 |
| q043 | Jak Filip i ministranci straszą Ojca Dominiki przez domofon i kto mówi do słuchawki? | 1.00 | 1.00 | 1.00 | 1.00 | 6955 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 11.11 |
| q044 | O co Proboszcz pyta Matkę Filipa w kancelarii i czym grozi Filipowi? | 1.00 | 1.00 | 1.00 | 1.00 | 4160 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.31 |
| q045 | Jakie oferty pracy Filip drukuje dla swojej mamy? | 1.00 | 1.00 | 1.00 | 1.00 | 4592 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 7.96 |
| q046 | Czym Filip szantażuje Księdza Rekolekcjonistę w jego samochodzie i czego żąda? | 0.00 | 1.00 | 1.00 | 0.50 | 6005 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 10.04 |
| q047 | O co ojciec prosi Gucciego przy kolacji w scenie 23? | 1.00 | 1.00 | 1.00 | 1.00 | 5143 | ✓ | ✗ | – | ✓ | 1.00 | ✗ | – | – | – | – | ✗ | 8.97 |
| q048 | Kto z drużyny ministrantów ma jakie zadanie na torze przeszkód w scenie 1? | 1.00 | 1.00 | 1.00 | 1.00 | 8699 | ✓ | ✗ | – | ✓ | 1.00 | ✗ | – | – | – | – | ✗ | 10.43 |
| q049 | Ile ojciec Gucciego daje na potrzebujących i ile kieszonkowego dostaje Gucci? | 1.00 | 1.00 | 1.00 | 1.00 | 4715 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 6.36 |
| q050 | Jaki jest wynik zawodów w scenie 1 i dlaczego ministranci zaczynają się bić? | 1.00 | 1.00 | 1.00 | 1.00 | 8954 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.91 |
| q051 | W których scenach pojawia się Lekcjonarz? | 0.50 | 1.00 | 1.00 | 1.00 | 6650 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | 1.00 | 1.00 | 1.00 | ✗ | 9.04 |
| q052 | W których scenach ministranci puszczają muzykę z głośnika JBL? | 0.00 | 0.00 | 0.00 | 0.00 | 7979 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | 0.00 | 0.00 | 0.00 | ✗ | 10.09 |
| q053 | W których scenach pojawia się stuła i co się z nią dzieje? | 0.00 | 0.00 | 0.00 | 0.00 | 3224 | ✓ | ✗ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 8.71 |
| q054 | Kiedy po raz pierwszy w scenariuszu pojawiają się białe czapki z otworami i kto je pierwszy zakłada? | 0.00 | 1.00 | 1.00 | 0.50 | 9567 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 15.42 |
| q055 | W której scenie kominiarki pojawiają się ostatni raz? | 0.00 | 1.00 | 1.00 | 0.50 | 1939 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | – | – | – | – | ✗ | 8.72 |
| q056 | Ile scen toczy się w sklepie (supermarket, market, sklep spożywczy)? | 0.25 | 0.50 | 0.50 | 1.00 | 1984 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 8.81 |
| q057 | Ile scen dzieje się na dachu bloku? | 0.00 | 0.17 | 0.17 | 0.33 | 1363 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | – | – | – | ✗ | 6.34 |
| q058 | Ile scen w nagłówku ma porę dnia NOC (łącznie ze scenami z literą, np. 24A)? | 0.08 | 0.15 | 0.23 | 1.00 | 1439 | ✓ | ✗ | – | ✓ | 0.15 | ✓ | ✗ | – | – | – | ✗ | 5.30 |
| q059 | Ile scen w nagłówku ma oznaczenie SEKWENCJA? | 0.17 | 0.33 | 0.33 | 1.00 | 1807 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | – | – | – | ✗ | 7.31 |
| q060 | Ile nagłówków scen zawiera słowo WIECZÓR? | 0.00 | 0.00 | 0.00 | 0.00 | 3555 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 11.66 |
| q061 | Ile jest scen z literą w numerze (np. 6A, 15A, 117A)? | 0.05 | 0.05 | 0.09 | 1.00 | 1025 | ✓ | ✗ | – | ✓ | 0.04 | ✓ | ✗ | – | – | – | ✗ | 5.57 |
| q062 | W ilu nagłówkach scen występuje słowo KOŚCIÓŁ? | 0.04 | 0.07 | 0.11 | 1.00 | 3925 | ✓ | ✗ | – | ✓ | 0.07 | ✓ | ✗ | – | – | – | ✗ | 7.87 |
| q063 | Ile scen toczy się w mieszkaniu lub pokoju Filipa (nagłówek MIESZKANIE FILIPA lub POKÓJ FILIPA)? | 0.05 | 0.15 | 0.25 | 1.00 | 2143 | ✓ | ✗ | – | ✓ | 0.05 | ✓ | ✗ | – | – | – | ✗ | 8.31 |
| q064 | Ile scen jest czystymi wnętrzami (WN), ile czystymi plenerami (PL), a ile mieszanymi (WN/PL lub PL/WN)? | 0.00 | 0.00 | 0.00 | 0.00 | 6168 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | – | – | – | ✗ | 10.52 |
| q065 | Ile scen toczy się w zakrystii (nagłówek zawiera ZAKRYSTIA)? | 0.14 | 0.14 | 0.29 | 1.00 | 5117 | ✓ | ✗ | – | ✓ | 0.14 | ✓ | ✗ | – | – | – | ✗ | 7.50 |
| q066 | Ile scen toczy się w domu lub pokoju Gucciego (nagłówek zawiera GUCCIEGO)? | 0.12 | 0.38 | 0.50 | 1.00 | 6537 | ✓ | ✗ | – | ✓ | 0.38 | ✓ | ✓ | – | – | – | ✗ | 11.33 |
| q067 | W ilu scenach pojawia się kominiarka (w dowolnej formie wyrazu)? | 0.10 | 0.30 | 0.30 | 1.00 | 2547 | ✓ | ✗ | – | ✓ | 0.30 | ✓ | ✗ | – | – | – | ✗ | 8.66 |
| q068 | W ilu scenach pojawia się koperta z pieniędzmi? | 0.00 | 0.18 | 0.27 | 0.50 | 2859 | ✓ | ✗ | – | ✓ | 0.18 | ✓ | ✗ | – | – | – | ✗ | 9.19 |
| q069 | W ilu scenach występuje kamerka (ta malutka z konfesjonału)? | 0.12 | 0.12 | 0.25 | 1.00 | 6362 | ✓ | ✗ | – | ✓ | 0.12 | ✓ | ✗ | – | – | – | ✗ | 9.21 |
| q070 | Ile scen ma w nagłówku basen (także w formie „na basenie”)? | 0.25 | 0.50 | 0.50 | 1.00 | 2627 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 7.06 |
| q071 | Ile scen dzieje się pod blokiem Dominiki? | 0.33 | 1.00 | 1.00 | 1.00 | 6649 | ✓ | ✗ | – | ✓ | 1.00 | ✓ | ✓ | – | – | – | ✗ | 8.83 |
| q072 | Ile scen rozgrywa się w bazie ministrantów (nagłówek ze słowem BAZA)? | 0.20 | 0.20 | 0.20 | 1.00 | 9458 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 12.74 |
| q073 | Ile scen toczy się w kancelarii (także w nagłówkach łączonych, np. KOŚCIÓŁ/KANCELARIA)? | 0.12 | 0.12 | 0.12 | 1.00 | 1395 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | ✗ | – | – | – | ✗ | 8.10 |
| q074 | Ile scen dzieje się „pod kościołem” (nagłówek zawiera POD KOŚCIOŁEM)? | 0.00 | 0.12 | 0.12 | 0.33 | 4603 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | ✗ | – | – | – | ✗ | 6.96 |
| q075 | Ile scen toczy się w mieszkaniu Kurczaków (nagłówek MIESZKANIE KURCZAKÓW lub POKÓJ KURCZAKÓW)? | 0.25 | 0.50 | 0.75 | 1.00 | 3610 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | ✗ | – | – | – | ✗ | 6.42 |
| q076 | Prześledź kominiarki: w których scenach się pojawiają i kto je nosi? | 0.10 | 0.30 | 0.30 | 1.00 | 8343 | ✓ | ✗ | – | ✓ | 0.30 | ✓ | – | 0.50 | 0.20 | 0.29 | ✗ | 12.82 |
| q077 | Co dzieje się z kluczami Proboszcza — w których scenach się pojawiają? | 0.00 | 0.25 | 0.25 | 0.50 | 2927 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 7.23 |
| q078 | Jak wygląda historia kamerki — od pokazania jej w pokoju Gucciego do ostatniej sceny, w której ktoś ją trzyma? | 0.12 | 0.12 | 0.25 | 1.00 | 6793 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 11.71 |
| q079 | Co się dzieje z koszykiem ze zbiórki ministrantów — od zbierania do momentu, gdy pieniądze znikają? | 0.25 | 0.75 | 0.75 | 1.00 | 4154 | ✓ | ✗ | – | ✓ | 0.75 | ✗ | – | – | – | – | ✗ | 17.84 |
| q080 | Ile pieniędzy ministranci mają po pierwszej akcji, a ile po drugiej i skąd się wzięła druga suma? | 0.00 | 0.33 | 0.33 | 0.33 | 3568 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 10.25 |
| q081 | Jakie napisy są na kopertach z pieniędzmi i w których scenach? | 0.00 | 0.25 | 0.25 | 0.33 | 2889 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | 0.33 | 0.25 | 0.29 | ✗ | 9.20 |
| q082 | W których scenach pojawia się wino lub butelka wina Matki Filipa i co z nią robi Filip? | 0.33 | 0.67 | 0.67 | 1.00 | 5622 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 23.27 |
| q083 | Prześledź historię pimpka: w których scenach występuje i co się z nim dzieje? | 0.20 | 0.20 | 0.20 | 1.00 | 3755 | ✓ | ✗ | – | ✓ | 0.20 | ✓ | – | – | – | – | ✗ | 12.73 |
| q084 | Co jest z nagraniem spowiedzi Matki Filipa — gdzie się pojawia i jak się kończy? | 0.00 | 0.00 | 0.00 | 0.00 | 4634 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 13.45 |
| q085 | Jak zmienia się wygląd siniaków Dominiki w kolejnych scenach? | 0.00 | 0.20 | 0.40 | 0.33 | 6737 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 12.85 |
| q086 | Co dzieje się z nagraniem spowiedzi Ojca Dominiki — od oglądania do próby nagrania go ponownie? | 0.33 | 0.33 | 0.33 | 1.00 | 8156 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 12.04 |
| q087 | W których scenach Filip czyta lub cytuje Pismo Święte i jakie to fragmenty? | 0.17 | 0.17 | 0.17 | 1.00 | 2109 | ✓ | ✗ | – | ✓ | 0.17 | ✓ | – | 0.50 | 0.17 | 0.25 | ✗ | 9.60 |
| q088 | Jak zmienia się znaczenie zdania „to nie jest nasza sprawa” — kto je mówi i kiedy wraca? | 0.00 | 0.50 | 0.50 | 0.33 | 6214 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 12.03 |
| q089 | Jak zmienia się rana lub wygląd twarzy Filipa po bójkach — w których scenach? | 0.00 | 0.20 | 0.40 | 0.33 | 6480 | ✓ | ✗ | – | ✓ | 0.40 | ✓ | – | 1.00 | 0.40 | 0.57 | ✗ | 10.56 |
| q090 | Jakiego koloru są czapki-kominiarki ministrantów — czy scenariusz jest tu spójny? | 0.50 | 0.50 | 0.50 | 1.00 | 8430 | ✓ | ✗ | – | ✓ | 0.50 | ✓ | – | – | – | – | ✗ | 12.91 |
| q091 | Ile lat ma Filip według scenariusza? | 0.00 | 0.00 | 0.00 | 0.00 | 3967 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 7.90 |
| q092 | Jaką karę dostają ministranci od Proboszcza po bójce na zawodach i gdzie widać jej wykonanie? | 0.33 | 0.33 | 0.33 | 1.00 | 4308 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 10.74 |
| q093 | Co się dzieje z kopertą, którą Filip daje Dominice, i jakie to ma skutki? | 0.33 | 0.67 | 0.67 | 1.00 | 8165 | ✓ | ✗ | – | ✓ | 0.67 | ✗ | – | – | – | – | ✗ | 14.82 |
| q094 | Co dzieje się na dachu w kolejnych scenach i jak zmienia się nastrój ministrantów? | 0.00 | 0.00 | 0.00 | 0.00 | 7812 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 7.56 |
| q095 | Które sceny mają adnotację, że są realizowane razem z inną sceną albo mają nagrywane ujęcia przy okazji innej? | 0.25 | 0.25 | 0.50 | 1.00 | 1084 | ✓ | ✗ | – | ✓ | 0.25 | ✓ | – | – | – | – | ✗ | 5.89 |
| q096 | W których scenach tekst zawiera notatkę, że coś jest jeszcze do dopisania, wybrania lub rozstrzygnięcia? | 0.20 | 0.40 | 0.40 | 1.00 | 1540 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | 0.00 | 0.00 | 0.00 | ✗ | 13.36 |
| q097 | W których scenach Filip i Dominika rozmawiają ze sobą bezpośrednio? | 0.25 | 0.50 | 0.75 | 1.00 | 4958 | ✓ | ✗ | – | ✓ | 0.75 | ✓ | – | 1.00 | 0.75 | 0.86 | ✗ | 7.55 |
| q098 | Jak przebiega procesja z sceny 117 i dlaczego zmienia kierunek? | 0.00 | 0.00 | 0.00 | 0.00 | 2708 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 6.16 |
| q099 | Czy Filip usuwa nagrania spowiedzi i czy to kończy cały wątek z podsłuchiwaniem? | 0.00 | 0.33 | 0.33 | 0.50 | 5966 | ✓ | ✗ | – | ✓ | 0.33 | ✓ | – | – | – | – | ✗ | 10.08 |
| q100 | Jak ministranci wybierają osoby, którym rozdadzą pieniądze, i skąd mają o nich informacje? | 0.00 | 0.00 | 0.00 | 0.00 | 4941 | ✓ | ✗ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 7.91 |
| q101 | Kto wygrał Złotą Palmę w Cannes w 2024 roku? | – | – | – | – | 4751 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 4.89 |
| q102 | Jaka będzie jutro pogoda w Warszawie? | – | – | – | – | 2916 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 3.81 |
| q103 | Jak działa algorytm Dijkstry? | – | – | – | – | 7384 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.63 |
| q104 | Ile kalorii ma pizza margherita? | – | – | – | – | 4762 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 5.95 |
| q105 | Kto reżyserował film „Boyhood”? | – | – | – | – | 5872 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.35 |
| q106 | Pod jakim adresem stoi kościół, w którym kręcimy sceny z mszą? | – | – | – | – | 5529 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 7.09 |
| q107 | Który aktor gra Filipa? | – | – | – | – | 6409 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 7.44 |
| q108 | Którego dnia zdjęciowego kręcimy scenę 59? | – | – | – | – | 1262 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 3.65 |
| q109 | Jakiego koloru ornat wybiera Gucci w scenie 1? | – | – | – | – | 3692 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 5.09 |
| q110 | Jakiej marki jest samochód Księdza Rekolekcjonisty? | – | – | – | – | 5565 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.89 |
| q111 | Ilu statystów ma być w procesji w scenie 117? | – | – | – | – | 6258 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.66 |
| q112 | Jak ma na nazwisko Ksiądz Proboszcz? | – | – | – | – | 3818 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 9.01 |
| q113 | Ile dokładnie lat ma Dominika? | – | – | – | – | 7238 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 6.29 |
| q114 | Jaki fragment Ewangelii czyta Filip w scenie 49? | – | – | – | – | 2337 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 4.54 |
| q115 | Jaką pieśń śpiewa chór podczas próby w scenie 15? | – | – | – | – | 7330 | ✓ | – | ✓ | – | – | – | – | – | – | – | ✗ | 14.08 |
| q116 | W której scenie Filip pali papierosa? | 0.00 | 0.00 | 0.00 | 0.00 | 5418 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 10.89 |
| q117 | W której scenie Gucci wyjmuje pieniądze z sejfu? | 0.00 | 1.00 | 1.00 | 0.50 | 4716 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 8.07 |
| q118 | W której scenie policja aresztuje Ojca Dominiki? | 1.00 | 1.00 | 1.00 | 1.00 | 8258 | ✗ | ✓ | – | ✗ | 0.00 | ✓ | – | – | – | – | ✗ | 9.27 |
| q119 | W której scenie Rekolekcjonista płaci Filipowi za milczenie? | 1.00 | 1.00 | 1.00 | 1.00 | 4644 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 28.70 |
| q120 | W której scenie Proboszcz zawiesza Gucciego w służbie przy ołtarzu? | 0.00 | 0.50 | 0.50 | 0.33 | 2959 | ✗ | ✓ | – | ✗ | 0.00 | ✗ | – | – | – | – | ✗ | 12.53 |
| **średnia** | 120 pytań | **0.34** | **0.54** | **0.57** | **0.68** | **5100** | **0.79** | **0.24** | **1.00** | **0.68** | **0.46** | **0.81** | **0.10** | **0.67** | **0.40** | **0.49** | **0.00** | **8.39** |

## Wyniki per kategoria

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agregacja_liczenie | 20 | 0.11 | 0.25 | 0.30 | 0.81 | 3759 | 0.65 | 0.35 | – | 0.65 | 0.20 | 0.85 | 0.10 | – | – | – | 0.00 | 8.38 |
| brak_w_dokumentach | 10 | – | – | – | – | 4944 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 7.07 |
| ciaglosc_przedmiotu | 20 | 0.12 | 0.39 | 0.41 | 0.61 | 5508 | 0.95 | 0.05 | – | 0.85 | 0.40 | 0.85 | – | 0.62 | 0.34 | 0.42 | 0.00 | 12.02 |
| fakt_jedna_scena | 20 | 0.55 | 0.75 | 0.80 | 0.65 | 5511 | 0.90 | 0.10 | – | 0.70 | 0.70 | 0.90 | – | – | – | – | 0.00 | 3.91 |
| falszywa_przeslanka | 5 | 0.40 | 0.70 | 0.70 | 0.57 | 5199 | 0.00 | 1.00 | – | 0.00 | 0.00 | 0.20 | – | – | – | – | 0.00 | 13.89 |
| kilka_zrodel | 30 | 0.32 | 0.53 | 0.57 | 0.62 | 5214 | 0.70 | 0.30 | – | 0.63 | 0.50 | 0.77 | – | 0.75 | 0.50 | 0.59 | 0.00 | 8.74 |
| potoczne_parafrazy | 10 | 0.83 | 0.90 | 0.90 | 0.90 | 5894 | 0.90 | 0.10 | – | 0.80 | 0.77 | 0.90 | – | – | – | – | 0.00 | 9.05 |
| spoza_zakresu | 5 | – | – | – | – | 5137 | 1.00 | – | 1.00 | – | – | – | – | – | – | – | 0.00 | 5.53 |

## Wyniki per trudność

| grupa | n | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | refusal_ok | false_refusal | correct_refusal | citation_hit | cited_recall | inline_cited | count_ok | list_p | list_r | list_f1 | gen_error | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brak | 20 | 0.40 | 0.70 | 0.70 | 0.57 | 5056 | 0.75 | 1.00 | 1.00 | 0.00 | 0.00 | 0.20 | – | – | – | – | 0.00 | 8.39 |
| latwe | 30 | 0.64 | 0.80 | 0.83 | 0.73 | 5639 | 0.90 | 0.10 | – | 0.73 | 0.72 | 0.90 | – | – | – | – | 0.00 | 5.62 |
| srednie | 30 | 0.31 | 0.59 | 0.61 | 0.61 | 5016 | 0.67 | 0.33 | – | 0.63 | 0.55 | 0.73 | 0.00 | 0.75 | 0.56 | 0.63 | 0.00 | 8.72 |
| trudne | 40 | 0.13 | 0.28 | 0.33 | 0.71 | 4782 | 0.82 | 0.17 | – | 0.75 | 0.27 | 0.88 | 0.13 | 0.62 | 0.31 | 0.40 | 0.00 | 10.22 |
