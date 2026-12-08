"""3.7: Cubes-Pivot automatisch aus dem Ordner „Pivot“ – einmal je neuer/geänderter Datei, Maßnahmen-Prognose und
Teilnehmerliste aus derselben Datei. Erfundene Daten."""

import os
from datetime import date, datetime, timedelta

import openpyxl
import pytest

from modern import pivot_ordner as po
from modern import teilnehmer_kern as tk

H = date(2026, 12, 8)
TAGE = [datetime(2026, 11, 1) + timedelta(days=i) for i in range(40)]


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _z(t, a, b):
    return [t] + [1 if a <= i <= b else None for i in range(40)] + [b - a + 1]


def _pivot(p, ende=39):
    wb = openpyxl.Workbook()
    ws = wb.active
    for z in (["Anzahl", "Spaltenbeschriftungen"], ["Zeilenbeschriftungen", *TAGE, "Gesamtergebnis"],
              _z("Beispielmann, Jona", 0, 20), _z("GS EMR ASS 261101", 0, 20), _z(100001, 0, 20),
              _z("Fiktiv, Lea", 5, ende), _z("GS IK 261106", 5, ende), _z(100002, 5, ende), ["Gesamtergebnis"]):
        ws.append(z)
    wb.save(p)


def test_ordner_einmal_je_datei(ordner):
    assert po.ordner() == ordner / "Pivot" and po.datei() is None and po.pruefen() == ""
    (ordner / "Pivot").mkdir()
    (ordner / "Pivot" / "~$offen.xlsx").write_bytes(b"x")                 # Excel-Sperrdatei zählt nicht
    p = ordner / "Pivot" / "cubes.xlsx"
    _pivot(p)
    text = po.pruefen(heute=H)
    assert "Maßnahmen-Prognose:" in text and "nicht gelesen" not in text and "Teilnehmerliste eingelesen: 2 Personen" in text
    assert [x.name for x in tk.finden("100002", H)] == ["Fiktiv, Lea"]
    from modern import massnahmen_kern as mk

    assert mk.stand()["pivot"]["kurse"] == 2
    assert po.pruefen(heute=H) == ""                                       # unverändert → nichts
    _pivot(p, ende=30)
    st = os.stat(p)
    os.utime(p, (st.st_atime + 5, st.st_mtime + 5))
    assert "Teilnehmerliste eingelesen" in po.pruefen(heute=H)             # geändert → neu
    assert tk.finden("100002", H)[0].bis == "2026-12-01"
    assert po.stand()["zuletzt"]["datei"] == "cubes.xlsx"


def test_anderer_ordner(ordner):
    with pytest.raises(ValueError, match="gibt es nicht"):
        po.ordner_setzen(str(ordner / "fehlt"))
    (ordner / "Ablage").mkdir()
    po.ordner_setzen(str(ordner / "Ablage"))
    assert po.ordner() == ordner / "Ablage" and po.stand()["eigen"]
