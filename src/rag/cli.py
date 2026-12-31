"""Interfejs wiersza poleceń: `uv run rag <komenda>` (Makefile tylko to opakowuje)."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

from rich.console import Console
from rich.logging import RichHandler
from rich.markdown import Markdown
from rich.markup import escape
from rich.table import Table

from rag.config import get_settings

if TYPE_CHECKING:
    import networkx as nx

console = Console()


def cmd_ingest(args: argparse.Namespace) -> None:
    from rag.ingest import ingest

    stats = ingest(
        [Path(p) for p in (args.paths or [get_settings().data_dir])],
        get_settings(),
        collection=args.collection,
        recreate=args.recreate,
    )
    console.print(
        f"✅ Zaindeksowano {stats['chunks']} chunków z {stats['files']} plików do "
        f"kolekcji [bold]{stats['collection']}[/] w {stats['total_s']}s "
        f"(embedding: {stats['embed_s']}s)"
    )


def cmd_ask(args: argparse.Namespace) -> None:
    from rag.filters import parse_filters
    from rag.generate import answer_question, best_quote

    filters = parse_filters(args.filter)
    result = answer_question(
        args.question, get_settings(), k=args.k, collection=args.collection, filters=filters
    )
    if filters and not result.hits:
        console.print(
            f"[yellow]Żaden chunk nie spełnia filtra {filters} – sprawdź pole i wartość.[/]"
        )
    console.print(Markdown(result.answer.answer))
    if result.answered_from_context:
        console.print("\n[bold]Źródła cytowane:[/]")
        for n in result.cited_numbers:
            hit = result.hits[n - 1]
            quote = best_quote(hit.text, result.answer.answer)
            console.print(f"  [{n}] {hit.label()}  [dim](score {hit.score:.3f})[/]")
            console.print(f"      [italic]„{quote}”[/]")
        if not result.has_inline_citations:
            console.print("[yellow]Uwaga: brak znaczników \\[n] w tekście odpowiedzi.[/]")
    else:
        console.print(
            "\n[yellow]Model nie zacytował żadnego fragmentu – kontekst nie zawiera odpowiedzi.[/]"
        )
    if retrieved_only := result.retrieved_only():
        console.print("[bold]Pobrane (retrieved), niecytowane:[/]")
        for i, hit in retrieved_only:
            console.print(f"  [dim][{i}] {hit.label()}  (score {hit.score:.3f})[/]")
    console.print(
        f"[dim]retrieval {result.retrieve_s}s · generacja {result.generate_s}s · "
        f"structured output: {result.mode}[/]"
    )
    if args.show_context:
        for i, hit in enumerate(result.hits, start=1):
            console.rule(f"[{i}] {hit.label()}")
            console.print(hit.text)


def cmd_agent(args: argparse.Namespace) -> None:
    from rag.agent import AgentStep, run_agent

    def show(step: AgentStep) -> None:
        if step.kind == "tool_call":
            console.print(f"[cyan]🔧 {escape(str(step.arguments))}[/]")
            console.print(f"[dim]{escape(step.content[:300])}…[/]")
        else:
            console.print(Markdown(step.content))

    settings = get_settings()
    if args.question:
        run_agent(args.question, settings, on_step=show)
        return
    console.print("Tryb interaktywny agenta (pusta linia kończy).")
    while question := console.input("[bold]> [/]").strip():
        run_agent(question, settings, on_step=show)


# Krótkie nagłówki, żeby tabela mieściła się w wąskim terminalu (legenda pod tabelą).
SHORT_HEADERS = {
    "mrr": "MRR",
    "ctx_chars": "ctx",
    "refusal_ok": "odm.",
    "false_refusal": "fałsz.odm.",
    "correct_refusal": "popr.odm.",
    "citation_hit": "cyt.",
    "cited_recall": "cyt.R",
    "inline_cited": "[n]",
    "count_ok": "licz.",
    "list_p": "L-P",
    "list_r": "L-R",
    "list_f1": "L-F1",
    "gen_error": "bł.gen.",
    "answer_correctness": "popr.",
    "faithfulness": "wiern.",
    "latency_s": "t[s]",
}
# Tabela per pytanie ma tylko podstawowe kolumny; reszta jest w tabelach grup i w pliku .md.
ROW_METRICS = ("mrr", "ctx_chars", "refusal_ok", "citation_hit", "inline_cited", "latency_s")
GROUP_METRICS = (
    "mrr", "refusal_ok", "false_refusal", "correct_refusal", "citation_hit", "cited_recall",
    "count_ok", "list_f1", "gen_error", "answer_correctness", "faithfulness", "latency_s",
)  # fmt: skip


def _header(col: str) -> str:
    return escape(SHORT_HEADERS.get(col, col.replace("recall@", "R@")))


def print_group_table(title: str, groups: dict[str, dict]) -> None:
    """Średnie metryk osobno dla każdej grupy (kategorii albo trudności)."""
    from rag.eval import format_cell

    if not groups:
        return
    first = next(iter(groups.values()))
    recall_cols = [c for c in first if c.startswith("recall@")]
    cols = recall_cols[-1:] + [
        c for c in GROUP_METRICS if any(g.get(c) is not None for g in groups.values())
    ]
    table = Table(title=title)
    table.add_column("grupa", no_wrap=True)
    table.add_column("n", justify="right")
    for col in cols:
        table.add_column(_header(col), justify="right", no_wrap=True)
    for name, summary in groups.items():
        table.add_row(name, str(summary["questions"]), *(format_cell(summary.get(c)) for c in cols))
    console.print(table)


def cmd_eval(args: argparse.Namespace) -> None:
    from dataclasses import replace

    from rag.eval import (
        DEFAULT_KS,
        describe_experiment,
        evaluate,
        experiment_label,
        format_cell,
        load_golden,
        results_from_rows,
        save_results,
        structured_modes,
    )
    from rag.store import describe_collection, get_client

    if args.agent:
        args.generate = True  # agent zawsze generuje odpowiedzi
    if args.judge and not args.generate:
        raise ValueError("--judge ocenia odpowiedzi modelu, więc wymaga też --generate.")
    settings = get_settings()
    if args.collection:
        settings = replace(settings, collection=args.collection)
    items = load_golden(Path(args.golden), split=args.split)
    index = describe_collection(get_client(settings.qdrant_url), settings.collection)
    experiment = describe_experiment(
        settings,
        index,
        args.golden,
        split=args.split,
        generate=args.generate,
        agent=args.agent,
    )
    console.print(
        f"[dim]Kolekcja {settings.collection}: {index['points']} chunków · "
        f"chunking {experiment['chunking']} · embeddingi {experiment['index_embed_model']}[/]"
    )
    if args.ids:
        wanted = [i.strip() for i in args.ids.split(",") if i.strip()]
        missing = sorted(set(wanted) - {item.id for item in items})
        if missing:
            raise ValueError(
                f"Brak pytań {', '.join(missing)} w {args.golden}"
                + (f" (split={args.split})" if args.split else "")
                + " – sprawdź identyfikatory albo --split."
            )
        items = [item for item in items if item.id in set(wanted)]
        experiment["ids"] = ",".join(item.id for item in items)
        console.print(f"[yellow]Tylko wybrane pytania: {len(items)} (nie pełny pomiar).[/]")
    if args.sample and args.sample < len(items):
        # równomiernie rozłożona próbka (zbiór jest uporządkowany od łatwych do trudnych)
        step = len(items) / args.sample
        items = [items[int(i * step)] for i in range(args.sample)]
        console.print(
            f"[yellow]Próbka: {len(items)} pytań co ~{step:.1f}-te (nie pełny pomiar).[/]"
        )

    collected: list[dict] = []
    started = time.perf_counter()

    def progress(position: int, total: int, row: dict) -> None:
        collected.append(row)
        elapsed = time.perf_counter() - started
        eta = elapsed / position * (total - position)
        console.print(
            f"[dim]{position}/{total}[/] {row['id']} · pytanie {elapsed / position:.1f}s średnio · "
            f"minęło {elapsed / 60:.1f} min · zostało ~{eta / 60:.1f} min"
        )

    interrupted = False
    failure: Exception | None = None
    try:
        results = evaluate(
            items,
            settings,
            ks=DEFAULT_KS,
            generate=args.generate,
            collection=args.collection,
            on_row=progress,
            agent=args.agent,
        )
    except (KeyboardInterrupt, Exception) as err:
        # Ctrl+C albo awaria (np. Ollama przestała odpowiadać): zapisz to, co już policzone.
        if not collected:
            raise
        interrupted = True
        failure = None if isinstance(err, KeyboardInterrupt) else err
        reason = "Przerwano" if isinstance(err, KeyboardInterrupt) else f"Błąd ({err})"
        console.print(
            f"[yellow]{escape(reason)} po {len(collected)}/{len(items)} pytaniach – "
            "zapisuję wyniki częściowe.[/]"
        )
        results = results_from_rows(collected, DEFAULT_KS)
    experiment["structured_modes"] = structured_modes(results["rows"])
    summary = results["summary"]
    # Kolumny = metryki policzone w tym przebiegu (bez --generate nie ma metryk odpowiedzi).
    metric_cols = [
        c
        for c in summary
        if c != "questions"
        and summary[c] is not None
        and (c.startswith("recall@") or c in ROW_METRICS)
    ]
    table = Table(
        title=f"Eval: {args.golden} · {settings.collection} · {experiment['chunking']}"
        + (f" · {settings.llm_model}" if args.generate else "")
    )
    table.add_column("id", no_wrap=True, min_width=7)
    # Kolumna z pytaniem dostaje to, co zostaje po metrykach (pełne pytania są w pliku .md).
    question_width = max(10, min(50, console.width - 10 - 8 * len(metric_cols)))
    table.add_column("pytanie", width=question_width, no_wrap=True, overflow="ellipsis")
    for col in metric_cols:
        header = _header(col)
        # escape: „[n]” i „t[s]” rich wziąłby za znaczniki formatowania.
        table.add_column(header, justify="right", no_wrap=True, min_width=max(4, len(header)))
    for row in results["rows"]:
        table.add_row(row["id"], row["question"], *(format_cell(row.get(c)) for c in metric_cols))
    table.add_section()
    table.add_row(
        "ŚREDNIA",
        f"{summary['questions']} pytań",
        *(format_cell(summary.get(c)) for c in metric_cols),
    )
    console.print(table)
    print_group_table("Per kategoria", results.get("by_category", {}))
    print_group_table("Per trudność", results.get("by_difficulty", {}))
    legend = "R@k = recall@k · MRR = mean reciprocal rank · ctx = znaki kontekstu w top-k"
    if args.generate:
        legend += (
            " · odm. = poprawna odmowa/odpowiedź · fałsz.odm. = odmowa mimo odpowiedzi w dokumentach"
            " · popr.odm. = poprawna odmowa · cyt. = cytat z oczekiwanego źródła"
            " · cyt.R = część oczekiwanych źródeł zacytowana · [n] = znaczniki źródeł w tekście"
            " · licz. = oczekiwana liczba w odpowiedzi · L-P/R/F1 = numery scen na liście"
            " · bł.gen. = brak poprawnej odpowiedzi modelu (zepsuty JSON)"
        )
    console.print(f"[dim]{escape(legend)}[/]")

    label = experiment_label(experiment, args.golden)
    if args.sample:
        label += f"_probka{len(items)}"
    if interrupted:
        label += "_czesciowe"
    path = save_results(results, settings, Path("eval/results"), label, experiment)
    console.print(f"[dim]Zapisano: {path}[/]")
    if args.judge and not interrupted:
        # dopiero po zapisie: awaria sędziego nie kasuje odpowiedzi (można wznowić: rag rejudge)
        judge_file(path, Path(args.golden))
    if args.generate:
        console.print(
            f"[dim]Arkusz do oceny ręcznej: {path.with_name(path.stem + '_ocena.csv')} "
            "(uzupełnij `ocena`, potem: uv run rag grade <plik>)[/]"
        )
    errors = sum(bool(r.get("gen_error")) for r in results["rows"])
    if errors:
        console.print(
            f"[yellow]{errors} pytań bez poprawnej odpowiedzi modelu (gen_error) – liczone jako "
            "nieudane; szczegóły w polu `error` w pliku .json.[/]"
        )
    if failure is not None:
        raise failure


def cmd_rescore(args: argparse.Namespace) -> None:
    """Przelicza ocenę automatyczną (liczby, listy) na zapisanym przebiegu, bez pytania modelu."""
    import json

    from rag.eval import load_golden, rescore, to_markdown, write_grading_sheet

    path = Path(args.results)
    data = json.loads(path.read_text(encoding="utf-8"))
    new = rescore(data, load_golden(Path(args.golden)))
    stem = path.stem.removesuffix("_rescored")
    out = path.with_name(f"{stem}_rescored.json")
    experiment = data.get("experiment")
    head = {"experiment": experiment} if experiment else {}
    out.write_text(
        json.dumps({**head, "config": data.get("config", {}), **new}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    out.with_suffix(".md").write_text(to_markdown(new, out.stem, experiment), encoding="utf-8")
    sheet = out.with_name(f"{out.stem}_ocena.csv")
    top_k = (experiment or {}).get("top_k") or data.get("config", {}).get("top_k")
    write_grading_sheet(new, sheet, top_k)
    print_group_table("Per kategoria", new["by_category"])
    print_group_table("Per trudność", new["by_difficulty"])
    console.print(f"[dim]Zapisano: {out}\nNowy arkusz do oceny: {sheet}[/]")


def judge_file(path: Path, golden: Path, limit: int | None = None) -> None:
    """Ocenia odpowiedzi z zapisanego przebiegu sędzią (Ragas) i zapisuje `<wynik>_judged.json`."""
    import json

    from rag.eval import format_cell, load_golden, results_from_rows, to_markdown
    from rag.grade import load_sheet
    from rag.judge import append_progress, calibrate, judge_rows, load_progress

    settings = get_settings()
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["rows"][:limit]
    # wzorce z bieżącego złotego zbioru: w starym wyniku mogą być sprzed poprawki (np. q064)
    expected = {item.id: item.answer for item in load_golden(golden)}
    for row in rows:
        row["expected"] = expected.get(row["id"], row["expected"])
    judge_model = settings.judge_model or settings.llm_model
    stem = path.stem.removesuffix("_judged")
    # próbka ma osobny plik, żeby nie nadpisać pełnej oceny
    suffix = f"_judged_probka{len(rows)}" if limit else "_judged"
    out = path.with_name(f"{stem}{suffix}.json")
    # oceny po każdym pytaniu: przerwany przebieg wznawia to samo polecenie
    progress_file = out.with_name(f"{out.stem}_postep.jsonl")
    done = load_progress(progress_file, judge_model)
    console.print(f"[dim]Sędzia: {judge_model} · {len(rows)} pytań[/]")
    if done:
        console.print(f"[dim]Wznawiam: {len(done)} pytań już ocenionych ({progress_file.name}).[/]")

    def progress(position: int, total: int, row: dict) -> None:
        if row["id"] not in done:
            append_progress(progress_file, row, judge_model)
        scores = " · ".join(
            f"{SHORT_HEADERS[key]} {format_cell(row.get(key))}"
            for key in ("answer_correctness", "faithfulness")
        )
        console.print(f"[dim]{position}/{total}[/] {row['id']} · {scores}")

    try:
        judge_rows(rows, settings, on_row=progress, done=done)
    except KeyboardInterrupt:
        console.print(
            f"[yellow]Przerwano. Oceny zapisane w {progress_file} – uruchom to samo polecenie, "
            "żeby wznowić.[/]"
        )
        raise SystemExit(130) from None
    new = results_from_rows(rows)
    experiment = {**data.get("experiment", {}), "judge_model": judge_model}
    out.write_text(
        json.dumps(
            {"experiment": experiment, "config": data.get("config", {}), **new},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    out.with_suffix(".md").write_text(to_markdown(new, out.stem, experiment), encoding="utf-8")
    progress_file.unlink(missing_ok=True)  # pełny wynik zapisany – postęp już niepotrzebny
    print_group_table("Per kategoria", new["by_category"])
    summary = new["summary"]
    console.print(
        f"Poprawność (answer_correctness): {format_cell(summary['answer_correctness'])} · "
        f"wierność cytatom (faithfulness): {format_cell(summary['faithfulness'])}"
    )
    sheet = path.with_name(f"{stem}_ocena.csv")
    if sheet.exists() and (result := calibrate(rows, load_sheet(sheet))):
        console.print(
            f"Zgodność z oceną ręczną ({sheet.name}): {format_cell(result['agreement'])} "
            f"na {result['n']} odpowiedziach"
        )
        for (human, judge), count in sorted(result["matrix"].items()):
            console.print(f"  człowiek: {human}, sędzia: {judge} – {count}")
    console.print(f"[dim]Zapisano: {out}[/]")


def cmd_rejudge(args: argparse.Namespace) -> None:
    """Ocena sędzią na zapisanym przebiegu, bez ponownej generacji odpowiedzi."""
    judge_file(Path(args.results), Path(args.golden), args.limit)


def cmd_grade(args: argparse.Namespace) -> None:
    from rag.eval import format_cell
    from rag.grade import load_sheet, summarize_grades

    summary = summarize_grades(load_sheet(Path(args.sheet)), use_auto=args.use_auto)
    overall = summary["overall"]
    console.print(
        f"Ocenione: {overall['graded']}/{overall['n']} · poprawne: {overall['correct']} · "
        f"dokładność: {format_cell(overall['accuracy'])}"
    )
    if overall["graded"] < overall["n"]:
        console.print(
            f"[yellow]Bez oceny: {overall['n'] - overall['graded']} pytań "
            "(nie wchodzą do dokładności).[/]"
        )
    for title, key in (("Per kategoria", "by_category"), ("Per trudność", "by_difficulty")):
        table = Table(title=title)
        for header in ("grupa", "n", "ocenione", "poprawne", "dokładność"):
            table.add_column(header, justify="left" if header == "grupa" else "right")
        for name, s in summary[key].items():
            table.add_row(
                name, str(s["n"]), str(s["graded"]), str(s["correct"]), format_cell(s["accuracy"])
            )
        console.print(table)
    if summary["causes"] or summary["wrong_without_cause"]:
        console.print("[bold]Przyczyny błędów:[/]")
        for cause, count in sorted(summary["causes"].items(), key=lambda kv: -kv[1]):
            console.print(f"  {cause}: {count}")
        if summary["wrong_without_cause"]:
            console.print(f"  [yellow](bez przyczyny: {summary['wrong_without_cause']})[/]")
    console.print(f"[dim]Poprawne odmowy: {summary['correct_refusals']}[/]")


def cmd_check(_: argparse.Namespace) -> None:
    from rag.check import run_checks

    if not run_checks(get_settings()):
        sys.exit(1)


def cmd_graph(args: argparse.Namespace) -> None:
    """Graf scenariusza (GraphRAG): statystyki, proste zapytania i kontrola adnotacji scen."""
    from rag.characters import canonical_name
    from rag.events import causes, event_node, event_order, events_of
    from rag.graph import (
        MOWI_W,
        OBECNA_W,
        WSPOMNIANA_W,
        character_places,
        character_scenes,
        co_occurrence,
        export_graphml,
        find_character,
        find_item,
        graph_stats,
        item_scenes,
        load_graph,
        place_scenes,
    )
    from rag.graph_text import character_lines, scene_text

    if args.sprawdz:
        check_annotation()
        return
    g = load_graph(get_settings())
    if args.eksport:
        path = export_graphml(g, Path(args.eksport))
        console.print(f"Zapisano graf: {path} (GraphML – np. Gephi, yEd)")
        return
    if args.przyczyny:
        chain = [*causes(g, args.przyczyny), event_node(args.przyczyny)]
        console.print(
            f"[bold]Łańcuch przyczyn {args.przyczyny}[/] ({len(chain) - 1} wcześniejszych):"
        )
        print_events(g, chain)
        return
    if args.zdarzenia is not None:
        if args.zdarzenia:
            try:
                entity = find_character(g, args.zdarzenia)
            except ValueError:
                entity = find_item(g, args.zdarzenia)
            nodes = events_of(g, entity)
        elif args.scena:
            nodes = [n for n, d in g.nodes(data=True) if d["typ"] == "zdarzenie"]
            nodes = sorted(
                (n for n in nodes if g.nodes[n]["scena"] == args.scena),
                key=lambda n: event_order(g, n),
            )
        else:
            raise ValueError(
                "Podaj postać albo przedmiot (--zdarzenia FILIP) albo scenę (--scena 42)."
            )
        console.print(f"[bold]{args.zdarzenia or 's' + args.scena}[/]: {len(nodes)} zdarzeń")
        print_events(g, nodes)
        return
    if args.scena:
        if f"scena:{args.scena}" not in g:
            raise ValueError(f"Nie ma sceny {args.scena!r} w grafie. Podaj numer, np. 42 albo 13A.")
        console.print(scene_text(g, args.scena), markup=False, highlight=False)
        return
    if args.kwestie:
        scenes = None
        if args.przedmiot:
            scenes = item_scenes(g, args.przedmiot)
        elif args.miejsce:
            scenes = place_scenes(g, args.miejsce)
        lines = character_lines(g, args.kwestie, scenes)
        where = f" w scenach z {args.przedmiot or args.miejsce}" if scenes is not None else ""
        console.print(f"[bold]{canonical_name(args.kwestie)}[/]: {len(lines)} kwestii{where}")
        for scene, text in lines:
            console.print(f"  s{scene}: {text}", markup=False, highlight=False)
        return
    if args.postac:
        scenes = character_scenes(g, args.postac)
        console.print(
            f"[bold]{canonical_name(args.postac)}[/] mówi w {len(scenes)} scenach: {', '.join(scenes)}"
        )
        places = ", ".join(f"{p} ({n})" for p, n in character_places(g, args.postac).most_common())
        console.print(f"Miejsca: {places}")
        for rel, label in ((OBECNA_W, "obecna bez kwestii"), (WSPOMNIANA_W, "tylko wspomniana")):
            extra = character_scenes(g, args.postac, rels=(rel,))
            if extra:
                console.print(f"{label} (adnotacja): {len(extra)} scen: {', '.join(extra)}")
        both = character_scenes(g, args.postac, rels=(MOWI_W, OBECNA_W))
        console.print(f"Razem jest w {len(both)} scenach.")
        return
    if args.przedmiot:
        scenes = item_scenes(g, args.przedmiot)
        console.print(f"[bold]{args.przedmiot}[/]: {len(scenes)} scen: {', '.join(scenes)}")
        return
    if args.miejsce:
        scenes = place_scenes(g, args.miejsce)
        console.print(f"[bold]{args.miejsce.upper()}[/]: {len(scenes)} scen: {', '.join(scenes)}")
        return
    stats = graph_stats(g)
    console.print(
        f"Węzły: {stats['sceny']} scen, {stats['postacie']} postaci, {stats['miejsca']} miejsc · "
        f"krawędzie: {', '.join(f'{k} {v}' for k, v in stats['krawedzie'].items())}"
    )
    top = ", ".join(f"{name} ({n})" for name, n in stats["najwiecej_scen"])
    console.print(f"Najwięcej scen z kwestiami: {top}")
    console.print(
        f"Przedmioty: {stats['przedmioty']} · sceny bez kwestii: {len(stats['sceny_bez_kwestii'])}"
        f" · sceny bez żadnej obecnej postaci: {len(stats['sceny_bez_postaci'])}"
    )
    console.print(
        f"Treść: {stats['kwestie']} kwestii, {stats['akcje']} opisów akcji · "
        f"zdarzenia: {stats['zdarzenia']}"
    )
    if not stats["przedmioty"]:
        console.print("[dim]Bez adnotacji scen (etap 2): brak pliku graph/encje_sceny.jsonl[/]")
    pairs = ", ".join(f"{a}–{b} ({n})" for (a, b), n in co_occurrence(g).most_common(args.pary))
    console.print(f"Pary postaci dzielące najwięcej scen: {pairs}")


def print_events(g: nx.MultiDiGraph, nodes: list[str]) -> None:
    """Zdarzenia jako lista: id, opis, powód i bezpośrednie przyczyny."""
    from rag.events import POWODUJE

    for node in nodes:
        d = g.nodes[node]
        why = f" [dim]– dlaczego: {d['dlaczego']}[/]" if d.get("dlaczego") else ""
        cause = [u.split(":", 1)[1] for u, _, k in g.in_edges(node, keys=True) if k == POWODUJE]
        after = f" [dim](po {', '.join(cause)})[/]" if cause else ""
        console.print(f"  {node.split(':', 1)[1]}: {d['opis']}{why}{after}")


def check_annotation() -> None:
    """Kontrola adnotacji scen (`entities.check_entities`) i treści w grafie (`text_check`).

    Błędy kończą komendę kodem 1.
    """
    from rag.entities import ENTITIES_PATH, check_entities, load_entities
    from rag.events import EVENTS_PATH, check_events, load_events
    from rag.graph import build_graph, load_scenes, scene_characters
    from rag.graph_text import text_check

    entities = load_entities(merge_items=False)  # nazwy jak w adnotacji – porównujemy z tekstem
    if not entities:
        raise RuntimeError(f"Brak adnotacji scen: {ENTITIES_PATH}. Uruchom z katalogu repo.")
    scenes = load_scenes(get_settings())
    g = build_graph(scenes)
    speakers = {s["scena"]: scene_characters(g, s["scena"]) for s in scenes}
    result = check_entities(scenes, entities, speakers)
    console.print(f"Adnotacja: {ENTITIES_PATH} ({len(entities)} scen, chunków: {len(scenes)})")
    for line in result["do_przejrzenia"]:
        console.print(f"[yellow]do przejrzenia[/] {line}")
    for line in result["bledy"]:
        console.print(f"[red]błąd[/] {line}")
    broken = text_check(g, scenes)
    for scene in broken:
        console.print(f"[red]błąd[/] s{scene}: tekst odtworzony z grafu różni się od chunka")
    console.print(f"Treść w grafie: {len(scenes) - len(broken)}/{len(scenes)} scen odtwarzalnych")
    events = load_events()
    ev = check_events(build_graph(scenes, load_entities()), events, entities)
    covered = len({e["scena"] for e in events})
    console.print(f"Zdarzenia: {EVENTS_PATH} ({len(events)} zdarzeń, {covered} scen)")
    for line in ev["do_przejrzenia"]:
        console.print(f"[yellow]do przejrzenia[/] {line}")
    for line in ev["bledy"]:
        console.print(f"[red]błąd[/] {line}")
    if result["bledy"] or broken or ev["bledy"]:
        raise SystemExit(1)
    console.print("[green]Bez błędów.[/]")


def cmd_reset_cache(_: argparse.Namespace) -> None:
    from rag.structured import CACHE_PATH, reset_cache

    if reset_cache():
        console.print(f"Usunięto {CACHE_PATH} – tryb structured output zostanie wykryty od nowa.")
    else:
        console.print(f"Brak cache ({CACHE_PATH}).")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag", description="RAG „Ministranci” – kurs IDM (WEiTI PW)"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="więcej logów")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="zaindeksuj chunki scen (.jsonl)")
    p.add_argument("paths", nargs="*", help="pliki lub katalogi (domyślnie DATA_DIR z .env)")
    p.add_argument("--collection", help="nazwa kolekcji (domyślnie COLLECTION z .env)")
    p.add_argument("--recreate", action="store_true", help="usuń i utwórz kolekcję od nowa")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("ask", help="zadaj pytanie (RAG)")
    p.add_argument("question")
    p.add_argument("-k", type=int, help="liczba chunków w kontekście (domyślnie TOP_K)")
    p.add_argument("--collection")
    p.add_argument("--show-context", action="store_true", help="pokaż pełny tekst chunków")
    p.add_argument(
        "--filter",
        action="append",
        metavar="POLE=WARTOŚĆ",
        help="filtr metadanych (można kilka): scena=54, scena=43,44, postacie=Filip, "
        "strona=40..60, source=scenariusz",
    )
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("agent", help="agent z narzędziami search_docs, get_scene, find_scenes")
    p.add_argument("question", nargs="?")
    p.set_defaults(func=cmd_agent)

    p = sub.add_parser("eval", help="ewaluacja na złotym zbiorze")
    p.add_argument("--golden", default="eval/pytania.jsonl", help="złoty zbiór (JSONL)")
    p.add_argument("--split", help="tylko pytania z tej części zbioru (np. dev, test)")
    p.add_argument("--generate", action="store_true", help="oceniaj też odpowiedzi (wolniej)")
    p.add_argument(
        "--agent", action="store_true", help="odpowiedzi daje agent z narzędziami (E3, wolniej)"
    )
    p.add_argument(
        "--judge",
        action="store_true",
        help="oceń treść odpowiedzi sędzią LLM (Ragas; z --generate)",
    )
    p.add_argument("--sample", type=int, help="tylko N pytań (równomiernie), do szybkiej próby")
    p.add_argument("--ids", help="tylko pytania o podanych id, np. q031,q057 (pomiar częściowy)")
    p.add_argument("--collection")
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("rescore", help="przelicz ocenę automatyczną na zapisanym przebiegu (.json)")
    p.add_argument("results", help="plik eval/results/*.json z przebiegu z --generate")
    p.add_argument("--golden", default="eval/pytania.jsonl")
    p.set_defaults(func=cmd_rescore)

    p = sub.add_parser("rejudge", help="oceń sędzią LLM (Ragas) odpowiedzi z zapisanego przebiegu")
    p.add_argument("results", help="plik eval/results/*.json z przebiegu z --generate")
    p.add_argument("--golden", default="eval/pytania.jsonl", help="złoty zbiór (wzorce odpowiedzi)")
    p.add_argument("--limit", type=int, help="tylko pierwsze N pytań (szybka próba)")
    p.set_defaults(func=cmd_rejudge)

    p = sub.add_parser(
        "grade", help="podsumuj ręczną ocenę z arkusza CSV (eval/results/*_ocena.csv)"
    )
    p.add_argument("sheet", help="arkusz CSV z kolumną `ocena`")
    p.add_argument(
        "--use-auto", action="store_true", help="uzupełnij braki podpowiedzią ocena_auto"
    )
    p.set_defaults(func=cmd_grade)

    p = sub.add_parser("check", help="smoke test środowiska")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("graph", help="graf scenariusza: encje i treść scen (GraphRAG)")
    p.add_argument("--postac", help='sceny i miejsca postaci (np. FILIP, "ksiądz proboszcz")')
    p.add_argument("--miejsce", help="sceny w miejscu (np. KOŚCIÓŁ)")
    p.add_argument("--pary", type=int, default=10, help="ile par postaci pokazać (domyślnie 10)")
    p.add_argument("--eksport", metavar="PLIK", help="zapisz graf jako GraphML (np. graf.graphml)")
    p.add_argument("--przedmiot", help="sceny z przedmiotem (z adnotacji, np. kominiarka)")
    p.add_argument(
        "--sprawdz", action="store_true", help="kontrola spójności adnotacji scen (etap 2)"
    )
    p.add_argument("--scena", help="tekst sceny odtworzony z węzłów grafu (np. 42)")
    p.add_argument(
        "--zdarzenia",
        metavar="ENCJA",
        help="zdarzenia postaci albo przedmiotu (etap 5); z --scena: zdarzenia sceny",
        nargs="?",
        const="",
    )
    p.add_argument("--przyczyny", metavar="ID", help="łańcuch przyczyn zdarzenia (np. 13A.4)")
    p.add_argument(
        "--kwestie",
        metavar="POSTAC",
        help="kwestie postaci z grafu; z --przedmiot / --miejsce tylko w tych scenach",
    )
    p.set_defaults(func=cmd_graph)

    p = sub.add_parser("reset-cache", help="usuń cache wykrytego trybu structured output")
    p.set_defaults(func=cmd_reset_cache)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(message)s",
        handlers=[RichHandler(show_path=False, show_time=False)],
    )
    # Wykrycie trybu structured output pokazujemy zawsze (jedna linia na INFO) – to ważna
    # informacja dydaktyczna. Szczegóły każdej próby: `rag -v ...` (DEBUG).
    logging.getLogger("rag.structured").setLevel(logging.DEBUG if args.verbose else logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        args.func(args)
    except (RuntimeError, ValueError) as err:
        console.print(f"[red]Błąd:[/] {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
