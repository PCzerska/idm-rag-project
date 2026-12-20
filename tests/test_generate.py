import pytest

from rag.generate import (
    SYSTEM_PROMPT,
    Answer,
    RagResult,
    best_quote,
    build_messages,
    inline_markers,
    is_refusal,
)
from rag.retrieve import Hit


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("[2], [3], [4]", [2, 3, 4]),
        ("2, 3", [2, 3]),
        (["[1]", "3"], [1, 3]),
        ([1, 2], [1, 2]),
        (4, [4]),
        (None, []),
        ("", []),
    ],
)
def test_repair_citations(raw, expected):
    assert Answer.model_validate({"answer": "x", "citations": raw}).citations == expected


def test_repair_from_json_string_like_qwen_returns():
    raw = '{"answer": "Tekst [2].", "citations": "[2], [3]"}'
    assert Answer.model_validate_json(raw).citations == [2, 3]


def test_inline_markers():
    assert inline_markers("A [2]. B [1], [2]. C [10].") == [2, 1, 10]


def _result(answer: str, citations: list[int], n_hits: int = 3) -> RagResult:
    hits = [
        Hit(text=f"chunk {i}", score=0.5, metadata={"source": f"f{i}.md"}) for i in range(n_hits)
    ]
    return RagResult("q", Answer(answer=answer, citations=citations), hits, "tool", 0.1, 1.0)


def test_cited_numbers_merge_inline_and_list_and_drop_invalid():
    r = _result("Coś [1]. Coś innego [7].", citations=[3])
    assert r.cited_numbers == [1, 3]
    assert r.has_inline_citations
    assert [i for i, _ in r.retrieved_only()] == [2]


def test_refusal_is_empty_citations():
    r = _result("W dokumentach nie ma tej informacji.", citations=[])
    assert not r.answered_from_context
    assert not r.has_inline_citations


# Przykłady z E1 (qwen3.5:4b, tryb prompt): odmowy z doklejonymi znacznikami i częściowe odpowiedzi.
@pytest.mark.parametrize(
    "text, refusal",
    [
        ("W podanym kontekście nie ma informacji o nazwisku Księdza Proboszcza [1][2][3].", True),
        ("W tekście nie ma informacji o nazwie pieśni [1].", True),
        ("W scenie 49 Filip czyta z Lekcjonarza, a konkretny fragment nie jest podany [5].", True),
        ("W podanym kontekście nie są podane prawdziwe imiona tych postaci [1].", True),
        ("Dokument nie zawiera informacji o tym. Inne zdanie [2].", True),
        ("Nie wiem.", True),
        # zastrzeżenie dopiero w drugim zdaniu = częściowa odpowiedź, nie odmowa
        (
            "Procesja pędzi przez osiedle [1]. Dokument nie zawiera informacji o zmianie kierunku.",
            False,
        ),
        ("Scena 84B ma adnotację [4]. W pozostałych scenach nie ma informacji o tym.", False),
        ("Filip rzuca kamieniami w okno [2].", False),
        ("Nie pali Filip, tylko Kurczak [1].", False),  # korekta fałszywej przesłanki
        # „nie jest określony / nie podaje” bez słowa o źródle = zwykły opis (E2, q080)
        (
            "Po pierwszej akcji suma pieniędzy nie jest określona liczbowo [1]. Po drugiej 7000 zł.",
            False,
        ),
        ("Filip nie podaje ręki Proboszczowi [2].", False),
        ("Kontekst nie wspomina o tym, kto zamyka kościół [1].", True),
        # E5 (prompt `premise`): odmowy bez słowa „informacja”
        (
            "W scenie 117 nie ma podanej liczby statystów; jest tylko szpaler ministrantów [1].",
            True,
        ),
        (
            "Gucci wybiera ornaty w odpowiednim kolorze, ale tekst nie precyzuje koloru [2].",
            True,
        ),
        ("Fragmenty nie wymieniają nazwiska Proboszcza [1].", True),
        # te same czasowniki bez słowa o źródle = opis sceny
        ("Ksiądz nie precyzuje, o którą godzinę chodzi [3].", False),
        ("Matka nie mówi nic, tylko zapala papierosa [2].", False),
        ("W scenie 50 Filip nie określa, ile pieniędzy wziął [1].", False),
    ],
)
def test_is_refusal(text, refusal):
    assert is_refusal(text) is refusal


def test_refusal_with_markers_is_not_an_answer():
    """Małe modele dopisują [1][2] do odmowy – nie liczy się to jako odpowiedź z kontekstu."""
    r = _result("W podanym kontekście nie ma informacji o tym [1][2].", citations=[1, 2])
    assert r.cited_numbers == [1, 2] and r.refused and not r.answered_from_context
    assert _result("Odpowiedź [1].", citations=[1]).answered_from_context


def test_best_quote_picks_overlapping_sentence():
    text = "Qdrant to baza wektorowa. Okno kontekstu ustawiamy na 8192 tokeny. Koniec."
    assert best_quote(text, "Okno kontekstu powinno mieć 8192 tokeny [1].") == (
        "Okno kontekstu ustawiamy na 8192 tokeny."
    )


def test_best_quote_joins_broken_lines_and_skips_headings():
    text = "## Fixed-size\n\nChunking fixed-size tnie tekst na kawałki o stałej\nliczbie znaków. Inne zdanie."
    assert best_quote(text, "fixed-size tnie tekst na kawałki [1]") == (
        "Chunking fixed-size tnie tekst na kawałki o stałej liczbie znaków."
    )


SCENE_CHUNK = (
    "Scena 46 | WN. MIESZKANIE FILIPA. NOC | scenariusz, s. 102-103\n"
    "Postacie: PROBOSZCZ, MATKA FILIPA, FILIP\n"
    "POKÓJ--\n"
    "Filip kończy odbieranie pliku. Matka stoi w drzwiach.\n"
    "MATKA FILIPA: Co ty tam robisz?"
)


@pytest.mark.parametrize(
    "answer, quote",
    [
        ("Filip kończy odbieranie pliku [1].", "Filip kończy odbieranie pliku."),
        # słowa z nagłówka i listy postaci nie wciągają ich do cytatu
        ("W scenie 46 Matka Filipa stoi w drzwiach [1].", "Matka stoi w drzwiach."),
    ],
)
def test_best_quote_skips_scene_header_and_cast(answer, quote):
    assert best_quote(SCENE_CHUNK, answer) == quote


def test_build_messages_base_prompt_is_starter_prompt():
    msgs = build_messages("Pytanie?", [Hit(text="tekst", score=1.0, metadata={"source": "a"})])
    assert msgs[0]["content"] == SYSTEM_PROMPT  # E1–E4 liczone na tym prompcie
    assert "[1] (a)\ntekst" in msgs[1]["content"]


def test_build_messages_strict_adds_rules_and_known_refusal():
    msgs = build_messages("Pytanie?", [], variant="strict")
    system = msgs[0]["content"]
    assert system.startswith(SYSTEM_PROMPT) and "konkretnego szczegółu" in system
    # formuła odmowy z promptu musi być rozpoznawana przez kod
    assert is_refusal("W dokumentach nie ma tej informacji.")


def test_prompt_variants_match_config_and_add_one_rule_each():
    from rag.config import PROMPT_VARIANTS as CONFIG_VARIANTS
    from rag.generate import PROMPT_VARIANTS, RULE_DETAIL, RULE_PARTIAL, RULE_PREMISE

    assert tuple(PROMPT_VARIANTS) == CONFIG_VARIANTS
    for name, rule in (
        ("detail", RULE_DETAIL),
        ("premise", RULE_PREMISE),
        ("partial", RULE_PARTIAL),
    ):
        assert PROMPT_VARIANTS[name] == SYSTEM_PROMPT + rule


def test_notes_come_before_answer_and_are_kept(monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    from rag import generate
    from rag.config import load_settings

    assert list(generate.NotedAnswer.model_json_schema()["properties"])[0] == "notes"
    prompt = generate.PROMPT_VARIANTS["notes"]
    assert prompt == SYSTEM_PROMPT + generate.RULE_PREMISE + generate.RULE_NOTES

    reply = '{"notes": ["[1] pasuje", "[2] nie"], "answer": "Tak [1].", "citations": "[1]"}'
    llm = SimpleNamespace(invoke=lambda messages: SimpleNamespace(text=reply))
    monkeypatch.setattr(generate, "chat_model", lambda settings, max_tokens=None: llm)
    monkeypatch.setattr(generate, "retrieve", lambda *a, **k: [Hit(text="a", score=1, metadata={})])
    settings = replace(load_settings(env_file=None), prompt="notes", structured_output="prompt")
    result = generate.answer_question("Pytanie?", settings)
    assert result.notes == ["[1] pasuje", "[2] nie"]
    assert result.answer == Answer(answer="Tak [1].", citations=[1])


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("[1] tak\n[2] nie", ["[1] tak", "[2] nie"]),
        ({"1": "tak"}, ["1: tak"]),
        ([{"nr": 1}], ["{'nr': 1}"]),
    ],
)
def test_repair_notes(raw, expected):
    from rag.generate import NotedAnswer

    assert NotedAnswer(notes=raw, answer="x").notes == expected
