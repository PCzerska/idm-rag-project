"""Zdarzenia z relacjami: kto, co, komu, czym i dlaczego (GraphRAG, etap 5 – adnotacja scen).

Etapy 1–4 dają w grafie encje i treść, ale nie to, co się w scenie dzieje. Etap 5 dokłada
zdarzenia: krótkie opisy akcji fabuły z rolami postaci, przedmiotami, fragmentem tekstu, z którego
wynikają, i związkami przyczynowymi między zdarzeniami (też przez wiele scen). To odpowiednik
grafu zdarzeń z prac o narracji (np. łańcuchy narracyjne Chambersa i Jurafsky'ego 2008) i jednostek
„entity–relation” z GraphRAG (Edge i in. 2024) – z tą różnicą, że ekstrakcji nie robi LLM w repo.

Źródło: `EVENTS_PATH` (`graph/zdarzenia_sceny.jsonl`), jeden wiersz na zdarzenie:
`{"id": "13A.3", "scena": "13A", "opis": "…", "kto": [...], "komu": [...], "przedmioty": [...],
"fragmenty": [9, 10, …], "dlaczego": "…" (opcjonalnie), "przyczyny": ["12.2", …]}`. Adnotację
zrobił Claude (Opus 5.5) przy czytaniu scen z numerami fragmentów (`graph_text.py`), jak etap 2
– nie generuj jej ponownie bez prośby; poprawki ręczne + `rag graph --sprawdz` (0 błędów).

- `kto` – postacie, które działają; `komu` – postacie, których zdarzenie dotyczy (też tylko
  wspomniane, np. ojciec, któremu ukradziono papierosy); nazwy kanoniczne jak w `characters.py`;
- `przedmioty` – nazwy jak w adnotacji etapu 2 (`encje_sceny.jsonl`), synonimy scala
  `entities.canonical_item`;
- `fragmenty` – pozycje kwestii i opisów akcji w scenie (`poz` z `graph_text.py`);
- `dlaczego` – powód podany w tekście (bez domysłów); `przyczyny` – wcześniejsze zdarzenia,
  bez których to by się nie wydarzyło (zawsze wcześniej w fabule).

Węzły `zdarzenie:<id>` (`opis`, `scena`, `dlaczego`). Krawędzie: `postac –ROBI→ zdarzenie`,
`zdarzenie –DOTYCZY→ postac | przedmiot`, `zdarzenie –W_SCENIE→ scena`,
`zdarzenie –OPISUJE→ kwestia | akcja`, `zdarzenie –POWODUJE→ zdarzenie` (przyczyna → skutek).
Opis: docs/przeplyw_danych.md.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx

from rag.characters import canonical_name
from rag.entities import canonical_item

EVENTS_PATH = Path("graph/zdarzenia_sceny.jsonl")
ROBI = "ROBI"
DOTYCZY = "DOTYCZY"
OPISUJE = "OPISUJE"
POWODUJE = "POWODUJE"
FIELDS = ("id", "scena", "opis", "kto", "komu", "przedmioty", "fragmenty", "przyczyny")


def load_events(path: Path = EVENTS_PATH) -> list[dict[str, Any]]:
    """Zdarzenia z pliku adnotacji (pusta lista, gdy pliku nie ma – graf bez etapu 5)."""
    if not path.exists():
        return []
    events = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        missing = [f for f in FIELDS if f not in row]
        if missing:
            raise ValueError(f"{path}:{no}: brak pól {missing}. Uzupełnij wiersz zdarzenia.")
        events.append(row)
    return events


def event_node(event_id: str) -> str:
    """Id węzła zdarzenia."""
    return f"zdarzenie:{event_id}"


def _fragment(g: nx.MultiDiGraph, scene: str, pos: int) -> str | None:
    for typ in ("kwestia", "akcja"):
        node = f"{typ}:{scene}:{pos}"
        if node in g:
            return node
    return None


def add_events(g: nx.MultiDiGraph, events: list[dict[str, Any]]) -> None:
    """Dokłada zdarzenia do grafu (sceny, postacie i fragmenty muszą już w nim być)."""
    from rag.graph import item_node, scene_node

    for e in events:
        node = event_node(e["id"])
        g.add_node(node, typ="zdarzenie", opis=e["opis"], scena=e["scena"], nr=_number(e["id"]))
        if e.get("dlaczego"):
            g.nodes[node]["dlaczego"] = e["dlaczego"]
        g.add_edge(node, scene_node(e["scena"]), key="W_SCENIE")
        for name in e["kto"]:
            g.add_node(f"postac:{name}", typ="postac", nazwa=name)
            g.add_edge(f"postac:{name}", node, key=ROBI)
        for name in e["komu"]:
            g.add_node(f"postac:{name}", typ="postac", nazwa=name)
            g.add_edge(node, f"postac:{name}", key=DOTYCZY)
        for item in e["przedmioty"]:
            name = canonical_item(item, e["scena"])
            g.add_node(item_node(name), typ="przedmiot", nazwa=name)
            g.add_edge(node, item_node(name), key=DOTYCZY)
        for pos in e["fragmenty"]:
            frag = _fragment(g, e["scena"], pos)
            if frag:
                g.add_edge(node, frag, key=OPISUJE)
    for e in events:
        for cause in e["przyczyny"]:
            g.add_edge(event_node(cause), event_node(e["id"]), key=POWODUJE)


def _number(event_id: str) -> int:
    return int(event_id.rsplit(".", 1)[1])


def event_order(g: nx.MultiDiGraph, node: str) -> tuple[int, int]:
    """Klucz kolejności fabuły: (kolejność sceny, numer zdarzenia w scenie)."""
    data = g.nodes[node]
    return g.nodes[f"scena:{data['scena']}"]["kolejnosc"], data["nr"]


def events_of(g: nx.MultiDiGraph, entity: str) -> list[str]:
    """Zdarzenia postaci (`ROBI` i `DOTYCZY`) albo przedmiotu (`DOTYCZY`), w kolejności fabuły."""
    done = [v for _, v, k in g.out_edges(entity, keys=True) if k == ROBI]
    about = [u for u, _, k in g.in_edges(entity, keys=True) if k == DOTYCZY]
    return sorted(set(done + about), key=lambda n: event_order(g, n))


def causes(g: nx.MultiDiGraph, event_id: str) -> list[str]:
    """Wszystkie wcześniejsze zdarzenia w łańcuchu przyczyn (po `POWODUJE`), w kolejności fabuły."""
    node = event_node(event_id)
    if node not in g:
        raise ValueError(f"Nie ma zdarzenia {event_id!r}. Id ma postać <scena>.<nr>, np. 13A.3.")
    sub = nx.DiGraph((u, v) for u, v, k in g.edges(keys=True) if k == POWODUJE)
    found = nx.ancestors(sub, node) if node in sub else set()
    return sorted(found, key=lambda n: event_order(g, n))


def check_events(
    g: nx.MultiDiGraph,
    events: list[dict[str, Any]],
    entities: dict[str, dict[str, list[str]]],
) -> dict[str, list[str]]:
    """Kontrola adnotacji zdarzeń: `{"bledy": [...], "do_przejrzenia": [...]}`.

    `g` – graf z treścią (`graph_text.py`), bez zdarzeń; `entities` – adnotacja etapu 2 z nazwami
    przedmiotów jak w pliku (`load_entities(merge_items=False)`).
    """
    from rag.graph import scene_characters

    errors: list[str] = []
    review: list[str] = []
    seen: dict[str, tuple[int, int]] = {}
    for e in events:
        eid, scene = e["id"], e["scena"]
        where = f"{eid}"
        if f"scena:{scene}" not in g:
            errors.append(f"{where}: nie ma sceny {scene!r}")
            continue
        if not eid.startswith(f"{scene}.") or not eid.rsplit(".", 1)[1].isdigit():
            errors.append(f"{where}: id musi mieć postać {scene}.<nr>")
            continue
        order = (g.nodes[f"scena:{scene}"]["kolejnosc"], _number(eid))
        if eid in seen:
            errors.append(f"{where}: powtórzone id")
        seen[eid] = order
        if not e["opis"].strip() or not e["kto"]:
            errors.append(f"{where}: pusty `opis` albo `kto`")
        if not e["fragmenty"]:
            errors.append(f"{where}: brak `fragmenty`")
        errors += [
            f"{where}: brak fragmentu {p}" for p in e["fragmenty"] if not _fragment(g, scene, p)
        ]
        for name in sorted(set(e["kto"]) & set(e["komu"])):
            review.append(f"{where}: {name} jednocześnie w `kto` i `komu`")
        row = entities.get(scene, {"obecne": [], "wspomniane": [], "przedmioty": []})
        present = set(row["obecne"]) | set(scene_characters(g, scene))
        for role, names in (("kto", e["kto"]), ("komu", e["komu"])):
            for name in names:
                if name != canonical_name(name, scene):
                    errors.append(f"{where}: niekanoniczna nazwa {name!r} w `{role}`")
                elif role == "kto" and name not in present:
                    review.append(f"{where}: {name} działa, a nie jest obecny w s{scene}")
                elif name not in present | set(row["wspomniane"]):
                    review.append(f"{where}: {name} w `komu`, a nie ma go w adnotacji s{scene}")
        scene_items = {canonical_item(i, scene) for i in row["przedmioty"]}
        for item in e["przedmioty"]:
            if canonical_item(item, scene) not in scene_items:
                review.append(f"{where}: przedmiotu {item!r} nie ma w adnotacji s{scene}")
    for e in events:
        for cause in e["przyczyny"]:
            if cause not in seen:
                errors.append(f"{e['id']}: nieznana przyczyna {cause!r}")
            elif e["id"] in seen and seen[cause] >= seen[e["id"]]:
                errors.append(f"{e['id']}: przyczyna {cause} nie jest wcześniej w fabule")
    return {"bledy": errors, "do_przejrzenia": review}
