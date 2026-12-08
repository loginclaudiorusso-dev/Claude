"""3.5: Teilnehmerliste direkt aus dem Cubes-Pivot (kompakte Form: Name → Maßnahme → TN-Nr. untereinander).
Erfundene Namen und Nummern."""

from datetime import date

import openpyxl
import pytest

from modern import teilnehmer_kern as tk

H = date(2026, 12, 8)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _pivot(p):
    wb = openpyxl.Workbook()
    ws = wb.active
    for z in (["Standort", "GS"], [], ["Zeilenbeschriftungen"], ["Beispielmann, Jona"], ["GS BFS 190227"], [100001],
              ["Fiktiv, Lea"], ["GS EMR ASS 261109"], [100002], ["GS EMR ASS 261123"], [100002],
              ["Muster, Sam"], ["GS CNC 2001"], [100003], ["GS IBTZ 2501"], [100003], ["GS INN ASS 260601"], [100003],
              ["Demo, Ada"], ["Bauhelfer/-in für Geflüchtete und Zugewanderte"], [100004],
              ["Ohne, Nummer"], ["GS RVL 261001"], ["(Leer)"], ["Gesamtergebnis"]):
        ws.append(z)
    wb.save(p)


def test_beginn_aus_kennung():
    assert tk.beginn_aus_massnahme("GS EMR ASS 261109") == "2026-11-09"
    assert tk.beginn_aus_massnahme("GS CNC 2001") == "2020-01-01"
    assert tk.beginn_aus_massnahme("Bauhelfer/-in für Geflüchtete") == ""
    assert tk.beginn_aus_massnahme("GS X 261399") == ""                    # kein gültiges Datum


def test_cubes_pivot_lesen_und_finden(ordner):
    p = ordner / "cubes.xlsx"
    _pivot(p)
    ps = tk.lesen(p)
    assert [(x.name, x.massnahme, x.tn) for x in ps] == [
        ("Beispielmann, Jona", "GS BFS 190227", "100001"),
        ("Fiktiv, Lea", "GS EMR ASS 261109", "100002"), ("Fiktiv, Lea", "GS EMR ASS 261123", "100002"),
        ("Muster, Sam", "GS CNC 2001", "100003"), ("Muster, Sam", "GS IBTZ 2501", "100003"),
        ("Muster, Sam", "GS INN ASS 260601", "100003"),
        ("Demo, Ada", "Bauhelfer/-in für Geflüchtete und Zugewanderte", "100004"),
        ("Ohne, Nummer", "GS RVL 261001", "")]
    text = tk.einlesen(p, "cubes.xlsx", H)
    # 2019 und 2020 liegen über 2½ Jahre zurück → nicht übernommen; ohne Datum bleibt
    assert text == "Teilnehmerliste eingelesen: 4 Personen mit 6 Maßnahmen – 2 lange zurückliegende Maßnahmen nicht übernommen"
    assert [x.name for x in tk.finden("100001", H)] == []
    sam = tk.finden("100003", H)
    assert len(sam) == 1 and sam[0].massnahme == "GS INN ASS 260601"      # jüngste Maßnahme
    assert tk.finden("Lea Fiktiv", H)[0].massnahme == "GS EMR ASS 261123"
