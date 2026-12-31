"""Testy audytu danych osobowych w `prepare_data.py` (skrypt w katalogu głównym repo).

Audyt sprawdza WYNIK (chunki trafiające do indeksu): e-maile, telefony, kody pocztowe, adresy,
linki, numery mieszkań. Trafienie = kod wyjścia 1, żeby `prepare_data.py` nie przeszedł po cichu.
Parsowanie PDF zastępujemy atrapą – testy nie potrzebują scenariusza.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("prepare_data", ROOT / "prepare_data.py")
prepare_data = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prepare_data)


def chunk(text: str, meta: dict | None = None, cid: str = "scenariusz-1") -> dict:
    return {"id": cid, "dokument": "scenariusz", "tekst": text, "meta": meta or {}}


@pytest.mark.parametrize(
    "text, kind, value",
    [
        ("Pisz na jan.kowalski@example.com.", "e-mail", "jan.kowalski@example.com"),
        ("Dzwoń: 601 234 567 po południu.", "telefon", "601 234 567"),
        ("Tel. +48 601-234-567.", "telefon", "+48 601-234-567"),
        ("Mieszka w 00-950 Warszawa.", "kod pocztowy", "00-950"),
        ("Plan przy ul. Długiej.", "adres (ul./al./os.)", "ul. D"),
        ("Zdjęcia na os. Ruda.", "adres (ul./al./os.)", "os. R"),
        ("Strona: https://ministranci.pl", "link", "https://"),
        ("Patrz www.example.org", "link", "www."),
        ("Zdjęcia: mieszkanie nr 12.", "numer mieszkania", "mieszkanie nr 12"),
    ],
)
def test_audit_finds_personal_data(text, kind, value):
    hits = prepare_data.audit([chunk(text)])
    # e-mail na końcu zdania łapie też kropkę – w raporcie to nie przeszkadza
    assert any(cid == "scenariusz-1" and k == kind and value in v for cid, k, v in hits), hits


def test_audit_checks_metadata_too():
    hits = prepare_data.audit([chunk("Czysty tekst.", {"obiekt": "MIESZKANIE, ul. Polna"})])
    assert [h[1] for h in hits] == ["adres (ul./al./os.)"]


@pytest.mark.parametrize(
    "text",
    [
        # typowe fragmenty scenariusza, które NIE są danymi osobowymi
        "40A. WN. POKÓJ FILIPA – NOC\nFILIP: Ile? Sto złotych.",
        "Sceny 43–46, s. 46-48, 117* i 117**.",
        "Godzina 21:30, rok 2024, 3 razy po 100 zł.",
        "Mieszkanie Filipa, kuchnia.",
        "GUCCI (szeptem): Ul. nie, ulica.",  # „Ul.” bez wielkiej litery po kropce
    ],
)
def test_audit_no_false_positives(text):
    assert prepare_data.audit([chunk(text)]) == []


def test_audit_reports_every_chunk():
    hits = prepare_data.audit(
        [
            chunk("a@b.pl", cid="scenariusz-1"),
            chunk("ok", cid="scenariusz-2"),
            chunk("c@d.pl", cid="scenariusz-3"),
        ]
    )
    assert [h[0] for h in hits] == ["scenariusz-1", "scenariusz-3"]


# --------------------------------------------------------------- main(): pliki i kod wyjścia


def run_main(monkeypatch, tmp_path, chunks: list[dict]) -> tuple[int, Path]:
    indir, outdir = tmp_path / "in", tmp_path / "out"
    indir.mkdir()
    (indir / "scenariusz.pdf").write_bytes(b"%PDF atrapa")
    scenes = [SimpleNamespace(number=str(i), removed=False) for i in range(1, len(chunks) + 1)]
    monkeypatch.setattr(prepare_data, "parse_screenplay", lambda path: scenes)
    monkeypatch.setattr(prepare_data, "scene_chunks", lambda scenes, name: chunks)
    monkeypatch.setattr(sys, "argv", ["prepare_data.py", "--in", str(indir), "--out", str(outdir)])
    with pytest.raises(SystemExit) as exc:
        prepare_data.main()
    return exc.value.code, outdir


def test_main_clean_data_exits_0(monkeypatch, tmp_path, capsys):
    code, out = run_main(monkeypatch, tmp_path, [chunk("FILIP wchodzi.")])
    assert code == 0
    rows = [json.loads(line) for line in (out / "chunks.jsonl").read_text("utf-8").splitlines()]
    assert rows == [chunk("FILIP wchodzi.")]
    assert "AUDYT (e-mail, telefon, adres, link): 0 trafien" in (out / "raport.txt").read_text()


def test_main_personal_data_exits_1_and_reports(monkeypatch, tmp_path, capsys):
    code, out = run_main(monkeypatch, tmp_path, [chunk("Kontakt: a@b.pl", cid="scenariusz-7")])
    assert code == 1
    report = (out / "raport.txt").read_text("utf-8")
    assert "1 trafien" in report and "[scenariusz-7] e-mail: a@b.pl" in report
    assert "[scenariusz-7] e-mail" in capsys.readouterr().out


def test_missing_screenplay_explains(tmp_path):
    with pytest.raises(SystemExit, match="nie znaleziono pliku"):
        prepare_data.find_file(tmp_path, r"scenariusz")
