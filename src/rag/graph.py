"""Graf scenariusza z samych metadanych scen (GraphRAG, etap 1 – bez LLM).

Scenariusz to już dane z jawną strukturą: nagłówek sceny (miejsce, pora), etykiety kwestii
(kto mówi) i kolejność scen. Etap 1 zamienia tę strukturę w graf, bez czytania treści przez LLM.
Model grafu opiera się na pracach o sieciach postaci w tekstach fabularnych:

- **jednostka narracyjna = scena** – w dramacie i scenariuszu interakcje liczy się w obrębie
  sceny (Labatut i Bost 2019, przegląd metod; Weng i in. 2009, RoleNet – postacie połączone,
  gdy występują w tej samej scenie);
- **interakcja = kwestia mówiona** – sieć z dialogów, jak u Morettiego (2011, „Hamlet”):
  krawędź `MOWI_W` z wagą = liczba kwestii postaci w scenie;
- **graf heterogeniczny zamiast samej sieci postaci** – węzły `scena`, `postac`, `miejsce`, żeby
  z grafu dało się wrócić do tekstu (sceny to chunki w Qdrancie) jak w GraphRAG (Edge i in. 2024);
- **czas fabuły** – krawędzie `NASTEPNA` między kolejnymi scenami (sieć dynamiczna u Labatut
  i Bost; łańcuch scen u Gorinskiego i Lapaty 2015).

Węzły: `scena:<numer>` (kolejność, obiekt, pora, wn_pl, strona), `postac:<NAZWA>` (po scaleniu
wariantów – `characters.py`), `miejsce:<NAZWA>`. Krawędzie (`rel`):
`postac –MOWI_W→ scena` (`kwestie`), `scena –DZIEJE_SIE_W→ miejsce`, `scena –NASTEPNA→ scena`.
Sieć postaci (kto z kim dzieli sceny) wyliczamy z grafu: `co_occurrence`.

Ograniczenie etapu 1: postać, która w scenie nic nie mówi, nie ma krawędzi do tej sceny
(48 ze 140 scen nie ma żadnej kwestii). Opis i propozycja: docs/przeplyw_danych.md.
"""

from __future__ import annotations

import re
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

import networkx as nx

from rag.characters import canonical_characters, canonical_name
from rag.config import Settings
from rag.ingest import build_chunks
from rag.scene_tools import scene_sort_key
from rag.screenplay import character_names

MOWI_W = "MOWI_W"
DZIEJE_SIE_W = "DZIEJE_SIE_W"
NASTEPNA = "NASTEPNA"

# Kwestia w tekście chunka: `ETYKIETA: tekst` (etykieta wielkimi literami, z dopiskami jak O.S.).
CUE_LINE_RE = re.compile(r"^([A-ZĄĆĘŁŃÓŚŹŻ0-9][A-ZĄĆĘŁŃÓŚŹŻ0-9 ./*]*):\s")
# Obiekt z nagłówka: „KOŚCIÓŁ. ZAKRYSTIA” (część obiektu), „MIESZKANIE FILIPA/KUCHNIA” (scena
# przechodzi z miejsca do miejsca) – każdy człon to osobny węzeł miejsca.
PLACE_SPLIT_RE = re.compile(r"\s*[./]\s*")


def scene_node(number: str) -> str:
    """Id węzła sceny."""
    return f"scena:{number}"


def character_node(name: str) -> str:
    """Id węzła postaci (nazwa kanoniczna)."""
    return f"postac:{canonical_name(name)}"


def place_node(name: str) -> str:
    """Id węzła miejsca."""
    return f"miejsce:{name.upper().strip()}"


def place_names(obiekt: str) -> list[str]:
    """Miejsca sceny z pola `obiekt`: człony rozdzielone kropką albo ukośnikiem."""
    return [p for p in PLACE_SPLIT_RE.split(obiekt.upper().strip()) if p]


def count_lines(text: str, scene: str) -> Counter[str]:
    """Liczba kwestii każdej postaci w tekście sceny (po scaleniu wariantów imion)."""
    counts: Counter[str] = Counter()
    for line in text.splitlines():
        m = CUE_LINE_RE.match(line)
        if m:
            for name in canonical_characters(character_names(m.group(1)), scene):
                counts[name] += 1
    return counts


def build_graph(scenes: list[dict[str, Any]]) -> nx.MultiDiGraph:
    """Graf z listy scen: `{"scena", "obiekt", "pora", "wn_pl", "strona", "postacie", "tekst"}`.

    Części długiej sceny (ten sam numer) są łączone w jeden węzeł.
    """
    merged: dict[str, dict[str, Any]] = {}
    for s in scenes:
        if s["scena"] in merged:
            prev = merged[s["scena"]]
            prev["postacie"] = [*prev["postacie"], *s.get("postacie", [])]
            prev["tekst"] = f"{prev['tekst']}\n{s.get('tekst', '')}"
        else:
            merged[s["scena"]] = {**s, "postacie": list(s.get("postacie", []))}

    g = nx.MultiDiGraph()
    ordered = sorted(merged.values(), key=lambda s: scene_sort_key(s["scena"]))
    for order, s in enumerate(ordered):
        number = s["scena"]
        g.add_node(
            scene_node(number),
            typ="scena",
            numer=number,
            kolejnosc=order,
            obiekt=s.get("obiekt", ""),
            pora=s.get("pora", ""),
            wn_pl=s.get("wn_pl", ""),
            strona=s.get("strona"),
        )
        lines = count_lines(s.get("tekst", ""), number)
        for name in canonical_characters(s["postacie"], number):
            g.add_node(f"postac:{name}", typ="postac", nazwa=name)
            g.add_edge(f"postac:{name}", scene_node(number), key=MOWI_W, kwestie=lines[name])
        for place in place_names(s.get("obiekt", "")):
            g.add_node(place_node(place), typ="miejsce", nazwa=place)
            g.add_edge(scene_node(number), place_node(place), key=DZIEJE_SIE_W)
    for prev, nxt in zip(ordered, ordered[1:], strict=False):
        g.add_edge(scene_node(prev["scena"]), scene_node(nxt["scena"]), key=NASTEPNA)
    return g


def load_graph(settings: Settings) -> nx.MultiDiGraph:
    """Graf z chunków w `DATA_DIR` (`chunks.jsonl` z `prepare_data.py`), bez Qdranta i sieci."""
    scenes = [
        {**chunk.metadata, "tekst": chunk.page_content}
        for chunk in build_chunks([Path(settings.data_dir)])
        if "scena" in chunk.metadata
    ]
    if not scenes:
        raise RuntimeError(
            f"Brak chunków scen w DATA_DIR={settings.data_dir!r}. "
            "Zbuduj chunks.jsonl skryptem prepare_data.py."
        )
    return build_graph(scenes)


# --------------------------------------------------------------------------- zapytania


def _nodes(g: nx.MultiDiGraph, typ: str) -> list[str]:
    return [n for n, d in g.nodes(data=True) if d["typ"] == typ]


def _in_story_order(g: nx.MultiDiGraph, scene_nodes: list[str]) -> list[str]:
    return [g.nodes[n]["numer"] for n in sorted(scene_nodes, key=lambda n: g.nodes[n]["kolejnosc"])]


def find_character(g: nx.MultiDiGraph, name: str) -> str:
    """Węzeł postaci dla nazwy z pytania (dowolna wielkość liter, warianty imion)."""
    node = character_node(name)
    if node not in g:
        known = ", ".join(sorted(g.nodes[n]["nazwa"] for n in _nodes(g, "postac")))
        raise ValueError(f"Nie ma postaci {name!r} w grafie. Znane postacie: {known}.")
    return node


def find_place(g: nx.MultiDiGraph, name: str) -> str:
    """Węzeł miejsca dla nazwy z pytania."""
    node = place_node(name)
    if node not in g:
        known = ", ".join(sorted(g.nodes[n]["nazwa"] for n in _nodes(g, "miejsce")))
        raise ValueError(f"Nie ma miejsca {name!r} w grafie. Znane miejsca: {known}.")
    return node


def character_scenes(g: nx.MultiDiGraph, name: str) -> list[str]:
    """Sceny, w których postać mówi, w kolejności fabuły."""
    node = find_character(g, name)
    return _in_story_order(g, [v for _, v, k in g.out_edges(node, keys=True) if k == MOWI_W])


def character_places(g: nx.MultiDiGraph, name: str) -> Counter[str]:
    """Gdzie bywa postać: miejsce → liczba scen (tylko sceny, w których mówi)."""
    places: Counter[str] = Counter()
    for number in character_scenes(g, name):
        for _, place, k in g.out_edges(scene_node(number), keys=True):
            if k == DZIEJE_SIE_W:
                places[g.nodes[place]["nazwa"]] += 1
    return places


def place_scenes(g: nx.MultiDiGraph, name: str) -> list[str]:
    """Sceny w danym miejscu, w kolejności fabuły."""
    node = find_place(g, name)
    return _in_story_order(g, [u for u, _, k in g.in_edges(node, keys=True) if k == DZIEJE_SIE_W])


def scene_characters(g: nx.MultiDiGraph, number: str) -> list[str]:
    """Mówiące postacie sceny (nazwy kanoniczne)."""
    node = scene_node(number)
    return sorted(g.nodes[u]["nazwa"] for u, _, k in g.in_edges(node, keys=True) if k == MOWI_W)


def co_occurrence(g: nx.MultiDiGraph) -> Counter[tuple[str, str]]:
    """Sieć postaci: para postaci → liczba scen, w których obie mówią (RoleNet, Weng i in. 2009)."""
    pairs: Counter[tuple[str, str]] = Counter()
    for scene in _nodes(g, "scena"):
        for a, b in combinations(scene_characters(g, g.nodes[scene]["numer"]), 2):
            pairs[(a, b)] += 1
    return pairs


def graph_stats(g: nx.MultiDiGraph) -> dict[str, Any]:
    """Liczby węzłów i krawędzi oraz postacie z największą liczbą scen."""
    edges = Counter(k for _, _, k in g.edges(keys=True))
    scenes = _nodes(g, "scena")
    silent = [g.nodes[n]["numer"] for n in scenes if not scene_characters(g, g.nodes[n]["numer"])]
    top = Counter({g.nodes[n]["nazwa"]: g.out_degree(n) for n in _nodes(g, "postac")}).most_common(
        10
    )
    return {
        "sceny": len(scenes),
        "postacie": len(_nodes(g, "postac")),
        "miejsca": len(_nodes(g, "miejsce")),
        "krawedzie": dict(edges),
        "sceny_bez_kwestii": _in_story_order(g, [scene_node(n) for n in silent]),
        "najwiecej_scen": top,
    }


# --------------------------------------------------------------------------- eksport


def export_graphml(g: nx.MultiDiGraph, path: Path) -> Path:
    """Zapisuje graf jako GraphML (do obejrzenia w Gephi albo yEd).

    GraphML przyjmuje tylko proste typy atrybutów, więc puste wartości (`None`) pomijamy,
    a typ krawędzi (klucz multigrafu) zapisujemy jawnie w atrybucie `rel`, żeby był widoczny
    w programie do wizualizacji. Do pliku trafia też `label` węzła (numer sceny albo nazwa).
    """
    out = nx.MultiDiGraph()
    for node, data in g.nodes(data=True):
        attrs = {k: v for k, v in data.items() if v is not None}
        out.add_node(node, label=str(data.get("numer") or data.get("nazwa") or node), **attrs)
    for u, v, key, data in g.edges(keys=True, data=True):
        out.add_edge(u, v, key=key, rel=key, **{k: x for k, x in data.items() if x is not None})
    path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(out, path)
    return path
