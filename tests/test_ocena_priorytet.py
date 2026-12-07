"""Testy skróconego arkusza oceny (`scripts/ocena_priorytet.py`): fragmenty scen i `merge`."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("ocena", ROOT / "scripts" / "ocena_priorytet.py")
ocena = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ocena)

HEADER = ["id", "pytanie", "ocena_auto", "ocena", "przyczyna_bledu", "uwagi"]


def test_excerpt_around_phrase():
    text = "A" * 1000 + " Filip mówi: Bóg jest po naszej stronie. " + "B" * 1000
    out = ocena.excerpt(text, "bóg jest po naszej", chars=20)
    assert "Bóg jest po naszej stronie" in out
    assert out.startswith("…") and out.endswith("…") and len(out) < 120


def test_excerpt_without_phrase_takes_start():
    assert ocena.excerpt("Scena 1\nFILIP  wchodzi.", None) == "Scena 1 FILIP wchodzi."
    assert ocena.excerpt("Scena 1 tekst", "nie ma takiej frazy") == "Scena 1 tekst"


def test_fragments_per_expected_scene():
    q = {"zrodla": [{"scena": "12", "fraza": "kot"}, {"scena": "99"}]}
    out = ocena.fragments(q, {"12": "Pies i kot.", "13": "inna"})
    assert out == "[s12] Pies i kot."  # sceny spoza indeksu pomijamy
    assert ocena.fragments({"zrodla": []}, {}) == "(pytanie bez oczekiwanych scen)"


def test_merge_writes_grades_back(tmp_path):
    ocena.write_sheet(
        tmp_path / "E5_ocena.csv",
        HEADER,
        [
            {"id": "q001", "pytanie": "a", "ocena_auto": "", "ocena": "", "przyczyna_bledu": "", "uwagi": ""},
            {"id": "q002", "pytanie": "b", "ocena_auto": "", "ocena": "poprawna", "przyczyna_bledu": "", "uwagi": ""},
            {"id": "q003", "pytanie": "c", "ocena_auto": "", "ocena": "", "przyczyna_bledu": "", "uwagi": ""},
        ],
    )  # fmt: skip
    short = tmp_path / "ocena_priorytet.csv"
    ocena.write_sheet(
        short,
        ["pomiar", "id", "ocena", "przyczyna_bledu", "uwagi"],
        [
            {"pomiar": "E5", "id": "q001", "ocena": "bledna", "przyczyna_bledu": "zla_odmowa", "uwagi": "x"},
            {"pomiar": "E5", "id": "q002", "ocena": "bledna", "przyczyna_bledu": "", "uwagi": ""},
            {"pomiar": "E5", "id": "q003", "ocena": "", "przyczyna_bledu": "", "uwagi": ""},
        ],
    )  # fmt: skip

    assert ocena.merge(short, tmp_path) == {"E5": 1}
    header, rows = ocena.read_sheet(tmp_path / "E5_ocena.csv")
    assert header == HEADER  # format pełnego arkusza bez zmian
    by_id = {r["id"]: r for r in rows}
    assert (by_id["q001"]["ocena"], by_id["q001"]["przyczyna_bledu"]) == ("bledna", "zla_odmowa")
    assert by_id["q002"]["ocena"] == "poprawna"  # istniejąca ocena nie jest nadpisana
    assert by_id["q003"]["ocena"] == ""  # pusta ocena w skróconym arkuszu = bez zmian

    assert ocena.merge(short, tmp_path, force=True) == {"E5": 2}
    assert ocena.read_sheet(tmp_path / "E5_ocena.csv")[1][1]["ocena"] == "bledna"


def test_priority_list_has_no_duplicates():
    keys = [(m, q) for _, m, q, _ in ocena.PRIORITY]
    assert len(keys) == len(set(keys))
