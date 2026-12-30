"""Odpowiedzi z grafu scenariusza (`GRAPH_ANSWERS=lists|expand`, GraphRAG etap 3).

Pytania o to, w których scenach jest postać albo przedmiot, mają w grafie gotową odpowiedź:
krawędzie `MOWI_W` / `OBECNA_W` (postać) i `POJAWIA_SIE_W` (przedmiot) z etapów 1–2 obejmują
WSZYSTKIE sceny, a retrieval top-k widzi ich tylko kilka. Kroki:

1. `match_entities` – postacie i przedmioty z grafu nazwane w pytaniu (rdzeń + odmiana polska),
2. `plan_answer` – rodzaj pytania i sceny z grafu w kolejności fabuły (`GraphPlan`),
3. `answer_from_graph` – odpowiedź:
   - **lista** (`lists` i `expand`): „W których scenach / W ilu scenach / Ile scen … X?” –
     listę i liczbę składa kod, bez retrievalu i LLM (`RagResult.mode` = `graph`);
     „W której scenie X pojawia się pierwszy / ostatni raz?” – jedna scena;
   - **kontekst** (tylko `expand`): pytania o przebieg („Prześledź…”, „historia…”, „w których
     scenach … i co się dzieje”) – sceny z grafu zastępują retrieval, odpowiada model
     (`mode` = `graph+<tryb structured output>`).

Zasada jak w `scene_count.py`: lepiej nie odpowiedzieć z grafu, niż odpowiedzieć na inne pytanie.
Lista z kodu tylko wtedy, gdy w pytaniu jest dokładnie jedna encja, a każde inne słowo jest
zrozumiane (`_FILLER`) – „W których scenach ministranci puszczają muzykę z głośnika JBL?”
ma warunek, którego graf nie zna, więc idzie zwykłą ścieżką. Kontekst z grafu – gdy pytanie
pyta o przebieg i scen jest najwyżej `MAX_CONTEXT_SCENES`. Inaczej `None` i zwykły RAG.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

import networkx as nx

from rag.characters import ALIASES
from rag.config import Settings
from rag.entities import ITEM_ALIASES, stem
from rag.graph import (
    MOWI_W,
    OBECNA_W,
    POJAWIA_SIE_W,
    WSPOMNIANA_W,
    _in_story_order,
    item_node,
    load_graph,
)
from rag.retrieve import Hit
from rag.scene_list import is_scene_list_question, scenes_word

MAX_CONTEXT_SCENES = 12  # więcej scen naraz model 4b gubi (q151 w E5: wymienił 3 z 5)

_FOLD = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
_PARENS = re.compile(r"\([^)]*\)")  # dopowiedzenie w nawiasie: „(w dowolnej formie wyrazu)”
# Słowa pytania o listę scen, które nie zmieniają warunku (bez polskich znaków, małe litery).
# Celowo NIE ma tu „nie”, „bez”, „poza”, „tylko”, czasowników akcji („puszczaja”, „planuja”).
_FILLER = frozenset(
    "w we ktorych jakich ktorej jakiej scenach scenie scen sceny ilu ile jest sa pojawia pojawiaja "
    "sie wystepuje wystepuja widac jako postac ma maja scenariuszu scenariusza po raz pierwszy "
    "pierwszej ostatni ostatniej mowi mowia".split()
)
_SPEAKS = frozenset({"mowi", "mowia"})
_FIRST = frozenset({"pierwszy", "pierwszej"})
_LAST = frozenset({"ostatni", "ostatniej"})
# Pytania o przebieg: wtedy sceny z grafu są kontekstem dla modelu (`expand`).
# Bez „w której scenie…”: pytania o jedną scenę (fakt) lepiej obsługuje retrieval.
_TRACKING = re.compile(
    r"\b(?:w\s+(?:ktorych|jakich)\s+scen\w*|przesledz\w*|histori\w+"
    r"|(?:po\s+)?raz\s+pierwszy|pierwszy\s+raz|ostatni\s+raz)\b",
    re.IGNORECASE,
)


@dataclass
class Match:
    """Encja z grafu nazwana w pytaniu: węzeł, typ i pozycje słów pytania, które ją nazywają."""

    node: str
    kind: str  # postac | przedmiot
    name: str
    words: frozenset[int]
    score: int  # suma długości wspólnych początków słów (wyższa = dokładniejsze dopasowanie)


@dataclass
class GraphPlan:
    """Plan odpowiedzi z grafu: rodzaj (`lista` | `kontekst`), sceny w kolejności fabuły, encje."""

    kind: str
    scenes: list[str]
    entities: list[Match] = field(default_factory=list)
    relation: str = ""  # opis źródła scen do odpowiedzi, np. „jest w scenie (z kwestią lub bez)”


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.translate(_FOLD).lower())


def _common_prefix(a: str, b: str) -> int:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


def _word_matches(name_word: str, question_word: str) -> int:
    """Długość wspólnego początku, gdy słowo pytania może być odmianą słowa nazwy, inaczej 0.

    Rdzeń jak w kontroli adnotacji (`entities.stem`), a wspólny początek obejmuje słowo nazwy
    bez najwyżej 3 ostatnich liter: „kominiarki” ~ „kominiarka”, „pimpka” ~ „pimpek”. Wspólne
    muszą być co najmniej 4 litery (albo całe krótkie słowo nazwy: „koc” ~ „kocem”), inaczej
    „notatkę” pasowałaby do „notes”. Słowa z `_FILLER` („pojawia”) nigdy nie są nazwą encji.
    """
    if question_word in _FILLER:
        return 0
    n = _common_prefix(name_word, question_word)
    if n < len(stem(name_word)) or n < len(name_word) - 3:
        return 0
    return n if n >= 4 or n == len(name_word) else 0


def _names(g: nx.MultiDiGraph) -> list[tuple[str, str, str]]:
    """(węzeł, typ, nazwa) dla postaci i przedmiotów; dla postaci też warianty z `ALIASES`."""
    # tylko encje – węzły scen, miejsc i fragmentów treści (`graph_text.py`) nie mają tu znaczenia
    entity_types = ("postac", "przedmiot")
    out = [(n, d["typ"], d["nazwa"]) for n, d in g.nodes(data=True) if d["typ"] in entity_types]
    nodes = {n for n, _, _ in out}
    out += [(f"postac:{c}", "postac", v) for v, c in ALIASES.items() if f"postac:{c}" in nodes]
    out += [
        (item_node(c), "przedmiot", v) for v, c in ITEM_ALIASES.items() if item_node(c) in nodes
    ]
    return out


def match_entities(question: str, g: nx.MultiDiGraph) -> list[Match]:
    """Postacie i przedmioty nazwane w pytaniu (bez treści nawiasów), w kolejności w pytaniu.

    Każde słowo pytania należy do najwyżej jednej encji: wygrywa ta, która obejmuje więcej słów
    („Ojca Dominiki” → OJCIEC DOMINIKI, nie DOMINIKA), a przy remisie dokładniejsza („kamerki” →
    kamerka, nie kamera). Encja zaraz po „z” za inną encją to jej opis, nie osobny warunek:
    „koperta z pieniędzmi” → koperta.
    """
    words = _words(_PARENS.sub(" ", question))
    candidates: list[Match] = []
    for node, kind, name in _names(g):
        positions: list[int] = []
        score = 0
        for name_word in _words(name):
            best = max(
                (
                    (_word_matches(name_word, w), i)
                    for i, w in enumerate(words)
                    if i not in positions
                ),
                default=(0, -1),
            )
            if not best[0]:
                break
            positions.append(best[1])
            score += best[0]
        else:
            if positions:
                canonical = g.nodes[node]["nazwa"]  # wariant z tabeli → nazwa węzła
                candidates.append(Match(node, kind, canonical, frozenset(positions), score))
    accepted: list[Match] = []
    for m in sorted(candidates, key=lambda m: (-len(m.words), -m.score)):
        if all(not (m.words & a.words) and m.node != a.node for a in accepted):
            accepted.append(m)
    accepted.sort(key=lambda m: min(m.words))
    taken = {i for m in accepted for i in m.words}
    return [
        m
        for m in accepted
        if not (min(m.words) >= 2 and words[min(m.words) - 1] == "z" and min(m.words) - 2 in taken)
    ]


def _qualifier_positions(question: str, matches: list[Match]) -> set[int]:
    """Pozycje słów „z …” opisujących encję (np. „z pieniędzmi” po „koperta”)."""
    words = _words(_PARENS.sub(" ", question))
    taken = {i for m in matches for i in m.words}
    out: set[int] = set()
    for i in range(1, len(words) - 1):
        if words[i] == "z" and i - 1 in taken and i + 1 not in taken:
            out |= {i, i + 1}
    return out


def entity_scenes(g: nx.MultiDiGraph, match: Match, rels: tuple[str, ...]) -> list[str]:
    """Sceny encji po wybranych krawędziach, w kolejności fabuły."""
    return _in_story_order(g, [v for _, v, k in g.out_edges(match.node, keys=True) if k in rels])


def plan_answer(question: str, g: nx.MultiDiGraph, mode: str) -> GraphPlan | None:
    """Plan odpowiedzi z grafu albo `None` (zwykła ścieżka). `mode` = `lists` | `expand`."""
    matches = match_entities(question, g)
    if not matches:
        return None
    words = _words(_PARENS.sub(" ", question))
    taken = {i for m in matches for i in m.words} | _qualifier_positions(question, matches)
    rest = [w for i, w in enumerate(words) if i not in taken]
    folded = question.translate(_FOLD)

    first_last = bool(set(rest) & (_FIRST | _LAST)) and "raz" in rest
    pure = is_scene_list_question(question) or (
        first_last and re.match(r"^\W*w\s+(?:ktorej|jakiej)\s+scenie", folded, re.IGNORECASE)
    )
    if pure and len(matches) == 1 and all(w in _FILLER for w in rest):
        match = matches[0]
        if match.kind == "przedmiot":
            rels, relation = (POJAWIA_SIE_W,), f"przedmiot „{match.name}” w scenie"
        elif set(rest) & _SPEAKS:
            rels, relation = (MOWI_W,), f"{match.name} ma w scenie kwestię"
        else:
            rels, relation = (MOWI_W, OBECNA_W), f"{match.name} jest w scenie (z kwestią lub bez)"
        scenes = entity_scenes(g, match, rels)
        if first_last and scenes:
            scenes = [scenes[0]] if set(rest) & _FIRST else [scenes[-1]]
        return GraphPlan("lista", scenes, [match], relation) if scenes else None

    if mode != "expand" or not _TRACKING.search(folded):
        return None
    items = [m for m in matches if m.kind == "przedmiot"]
    if items:  # przedmiot (albo kilka: „wino lub butelka wina”); postacie to właściciele
        chosen, rels = items, (POJAWIA_SIE_W,)
    elif len(matches) == 1:  # postać: sceny obecności i wzmianek (q083: Staruszek szuka pimpka)
        chosen, rels = matches, (MOWI_W, OBECNA_W, WSPOMNIANA_W)
    else:
        return None  # kilka postaci naraz – graf nie wie, o którą relację chodzi
    scenes = sorted(
        {s for m in chosen for s in entity_scenes(g, m, rels)},
        key=lambda s: g.nodes[f"scena:{s}"]["kolejnosc"],
    )
    if not scenes or len(scenes) > MAX_CONTEXT_SCENES:
        return None
    return GraphPlan("kontekst", scenes, chosen)


def format_list(plan: GraphPlan, hits: list[Hit]) -> tuple[str, list[int]]:
    """Tekst odpowiedzi-listy i numery cytowań; pierwsza linia jak w `scene_list.format_answer`.

    W pierwszej linii jest tylko liczba i numery scen (czytają ją `count_ok` i `list_f1`),
    dalej źródło odpowiedzi bez żadnych liczb.
    """
    listed = ", ".join(f"{h.metadata['scena']} [{i}]" for i, h in enumerate(hits, start=1))
    lines = [
        f"Odpowiedź: {len(hits)} {scenes_word(len(hits))}. Sceny: {listed}.",
        f"(Z grafu scenariusza: {plan.relation}; wszystkie sceny, nie tylko z retrievalu.)",
    ]
    return "\n".join(lines), list(range(1, len(hits) + 1))


_GRAPHS: dict[tuple[str, float], nx.MultiDiGraph] = {}


def graph_for(settings: Settings) -> nx.MultiDiGraph:
    """Graf dla `DATA_DIR` (budowany raz na proces; przebudowa po zmianie pliku adnotacji)."""
    from rag.entities import ENTITIES_PATH

    key = (settings.data_dir, ENTITIES_PATH.stat().st_mtime if ENTITIES_PATH.exists() else 0.0)
    if key not in _GRAPHS:
        _GRAPHS[key] = load_graph(settings)
    return _GRAPHS[key]


def scene_hits(scenes: list[str], all_hits: list[Hit]) -> list[Hit]:
    """Chunki podanych scen w podanej kolejności (wszystkie części długiej sceny)."""
    by_scene: dict[str, list[Hit]] = {}
    for h in all_hits:
        by_scene.setdefault(str(h.metadata.get("scena")), []).append(h)
    return [h for s in scenes for h in by_scene.get(s, [])]


def answer_from_graph(
    question: str, settings: Settings, collection: str | None = None
) -> tuple[GraphPlan, list[Hit], float] | None:
    """Plan i chunki scen z grafu (z Qdranta, jak w `scene_count`) albo `None` (zwykły RAG).

    Dla listy `hits` to po jednym chunku na scenę (cytowania 1:1 ze scenami), dla kontekstu –
    wszystkie części scen. Trzeci element to czas planowania i pobrania scen (s).
    """
    from rag.scene_count import all_scenes
    from rag.store import get_client

    t0 = time.perf_counter()
    plan = plan_answer(question, graph_for(settings), settings.graph_answers)
    if plan is None:
        return None
    hits = all_scenes(get_client(settings.qdrant_url), collection or settings.collection)
    chosen = scene_hits(plan.scenes, hits)
    if plan.kind == "lista":
        seen: set[str] = set()
        chosen = [
            h for h in chosen if not (h.metadata["scena"] in seen or seen.add(h.metadata["scena"]))
        ]
    if not chosen:
        return None  # kolekcja bez tych scen (np. inna kolekcja) – zwykła ścieżka
    return plan, chosen, round(time.perf_counter() - t0, 2)
