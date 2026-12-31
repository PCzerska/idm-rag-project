"""Treść scen w grafie: kwestie i opisy akcji jako węzły (GraphRAG, etap 4 – bez LLM).

Etapy 1 i 2 zapisują w grafie tylko encje: kto i co jest w scenie. Tu dokładamy samą treść, żeby
graf był pełnym źródłem – z niego da się odtworzyć tekst każdej sceny (`scene_text`) bez chunków.
Treść dzielimy tak, jak zapisuje ją `screenplay.py`: akapit `ETYKIETA: tekst` to kwestia, każdy
inny akapit to opis akcji (kolejne opisy sklejamy w jeden fragment – to jeden „kawałek obrazu”).

Węzły (`typ`): `kwestia:<scena>:<poz>` (`etykieta` – jak w scenariuszu, `tekst` – sama
wypowiedź) i `akcja:<scena>:<poz>` (`tekst`); `poz` to pozycja fragmentu w scenie (od 0, wspólna
numeracja kwestii i akcji). Węzeł sceny dostaje cały tekst w atrybucie `tekst`. Krawędzie:

- `fragment –W_SCENIE→ scena` – każdy fragment należy do jednej sceny;
- `postac –MOWI→ kwestia` – kto wypowiada kwestię (po scaleniu wariantów imion, jak `MOWI_W`;
  kwestia „WSZYSCY” albo „TŁUM” nie ma krawędzi, zostaje tylko etykieta);
- `fragment –NASTEPNY→ fragment` – kolejność wewnątrz sceny (sceny łączy `NASTEPNA`).

Treść jest tą samą treścią co w chunkach – graf nie wie więcej, ale pozwala łączyć ją
z encjami, np. kwestie postaci tylko w scenach z danym przedmiotem (`character_lines`).
Opis: docs/przeplyw_danych.md.
"""

from __future__ import annotations

import re
from typing import Any

import networkx as nx

from rag.characters import canonical_characters
from rag.screenplay import character_names

W_SCENIE = "W_SCENIE"
MOWI = "MOWI"
NASTEPNY = "NASTEPNY"
FRAGMENT_TYPES = ("kwestia", "akcja")

# Ta sama reguła kwestii co w `graph.count_lines`: `ETYKIETA: tekst`, etykieta wielkimi literami.
CUE_RE = re.compile(r"^([A-ZĄĆĘŁŃÓŚŹŻ0-9][A-ZĄĆĘŁŃÓŚŹŻ0-9 ./*]*):\s(.*)$")
# Nagłówek chunka dopisany przez `screenplay.py` – metadane, nie treść sceny.
HEADER_RE = re.compile(r"^(Scena \S+ \| |Postacie: )")


def scene_body(text: str) -> str:
    """Tekst sceny bez linii nagłówka chunka („Scena 12 | …”, „Postacie: …”)."""
    return "\n".join(line for line in text.splitlines() if not HEADER_RE.match(line))


def split_fragments(body: str) -> list[dict[str, str]]:
    """Kwestie i opisy akcji w kolejności: `{"typ", "tekst"}` (+ `"etykieta"` dla kwestii)."""
    fragments: list[dict[str, str]] = []
    for line in body.splitlines():
        m = CUE_RE.match(line)
        if m:
            fragments.append({"typ": "kwestia", "etykieta": m.group(1), "tekst": m.group(2)})
        elif fragments and fragments[-1]["typ"] == "akcja":
            fragments[-1]["tekst"] += "\n" + line
        else:
            fragments.append({"typ": "akcja", "tekst": line})
    return fragments


def fragment_node(typ: str, scene: str, pos: int) -> str:
    """Id węzła fragmentu: `kwestia:12:3`, `akcja:12:4`."""
    return f"{typ}:{scene}:{pos}"


def add_scene_text(g: nx.MultiDiGraph, scene: str, text: str) -> None:
    """Dokłada do grafu treść jednej sceny (węzeł sceny musi już istnieć)."""
    from rag.graph import scene_node

    snode = scene_node(scene)
    body = scene_body(text)
    g.nodes[snode]["tekst"] = body
    prev: str | None = None
    for pos, frag in enumerate(split_fragments(body)):
        node = fragment_node(frag["typ"], scene, pos)
        g.add_node(node, scena=scene, poz=pos, **frag)
        g.add_edge(node, snode, key=W_SCENIE)
        if frag["typ"] == "kwestia":
            for name in canonical_characters(character_names(frag["etykieta"]), scene):
                g.add_node(f"postac:{name}", typ="postac", nazwa=name)
                g.add_edge(f"postac:{name}", node, key=MOWI)
        if prev:
            g.add_edge(prev, node, key=NASTEPNY)
        prev = node


def fragment_text(data: dict[str, Any]) -> str:
    """Fragment tak, jak stoi w scenariuszu (kwestia z etykietą)."""
    if data["typ"] == "kwestia":
        return f"{data['etykieta']}: {data['tekst']}"
    return data["tekst"]


def scene_fragments(g: nx.MultiDiGraph, scene: str) -> list[str]:
    """Węzły fragmentów sceny w kolejności tekstu."""
    from rag.graph import scene_node

    nodes = [
        u
        for u, _, k in g.in_edges(scene_node(scene), keys=True)
        if k == W_SCENIE and g.nodes[u]["typ"] in FRAGMENT_TYPES  # bez zdarzeń (`events.py`)
    ]
    return sorted(nodes, key=lambda n: g.nodes[n]["poz"])


def scene_text(g: nx.MultiDiGraph, scene: str) -> str:
    """Tekst sceny odtworzony z samych węzłów fragmentów (bez atrybutu `tekst` sceny)."""
    return "\n".join(fragment_text(g.nodes[n]) for n in scene_fragments(g, scene))


def character_lines(
    g: nx.MultiDiGraph, name: str, scenes: list[str] | None = None
) -> list[tuple[str, str]]:
    """Kwestie postaci w kolejności fabuły: `(scena, tekst)`; `scenes` zawęża do tych scen."""
    from rag.graph import find_character, scene_node

    node = find_character(g, name)
    lines = [v for _, v, k in g.out_edges(node, keys=True) if k == MOWI]
    if scenes is not None:
        allowed = set(scenes)
        lines = [n for n in lines if g.nodes[n]["scena"] in allowed]

    def order(n: str) -> tuple[int, int]:
        return g.nodes[scene_node(g.nodes[n]["scena"])]["kolejnosc"], g.nodes[n]["poz"]

    return [(g.nodes[n]["scena"], g.nodes[n]["tekst"]) for n in sorted(lines, key=order)]


def text_check(g: nx.MultiDiGraph, scenes: list[dict[str, Any]]) -> list[str]:
    """Sceny, których tekstu nie da się odtworzyć z grafu (pusta lista = graf ma całą treść)."""
    return [s["scena"] for s in scenes if scene_text(g, s["scena"]) != scene_body(s["tekst"])]
