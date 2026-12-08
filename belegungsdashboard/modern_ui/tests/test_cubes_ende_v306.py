"""3.6: Maßnahmeende aus der Datumszeile des Cubes-Pivots (1 = in der Maßnahme; reicht die 1 bis zur letzten
Spalte, läuft sie noch) und Rückgabedatum für offene Hilfsmittel-Ausgaben nachtragen. Erfundene Daten."""

from datetime import date, datetime, timedelta

import openpyxl
import pytest

from modern import hilfsmittel_kern as hk
from modern import teilnehmer_kern as tk

H = date(2026, 12, 8)
TAGE = [datetime(2026, 12, 1) + timedelta(days=i) for i in range(10)]          # 01.–10.12.2026


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _zeile(text, von, bis):
    return [text] + [1 if von <= i <= bis else None for i in range(10)] + [bis - von + 1]


def _pivot(p, lea_bis=9):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Anzahl", "Spaltenbeschriftungen"])
    ws.append(["Zeilenbeschriftungen", *TAGE, "Gesamtergebnis"])
    ws.append(_zeile("Beispielmann, Jona", 0, 3))
    ws.append(_zeile("GS EMR ASS 261201", 0, 3))
    ws.append(_zeile(100001, 0, 3))
    ws.append(_zeile("Fiktiv, Lea", 2, lea_bis))
    ws.append(_zeile("GS IK 261203", 2, lea_bis))
    ws.append(_zeile(100002, 2, lea_bis))
    ws.append(["Gesamtergebnis"])
    wb.save(p)


def test_spalten_datum():
    assert tk.spalten_datum(datetime(2026, 12, 3)) == (date(2026, 12, 3), date(2026, 12, 3))
    assert tk.spalten_datum("03.12.2026") == (date(2026, 12, 3), date(2026, 12, 3))
    assert tk.spalten_datum(46359) == (date(2026, 12, 3), date(2026, 12, 3))            # Excel-Seriennummer
    assert tk.spalten_datum("Dez 2026") == (date(2026, 12, 1), date(2026, 12, 31))
    assert tk.spalten_datum("Februar 2027") == (date(2027, 2, 1), date(2027, 2, 28))
    assert tk.spalten_datum("11/2026") == tk.spalten_datum("2026-11") == (date(2026, 11, 1), date(2026, 11, 30))
    assert tk.spalten_datum("Gesamtergebnis") is None and tk.spalten_datum("Anzahl") is None


def test_beginn_und_ende_aus_der_datumszeile(ordner):
    p = ordner / "cubes.xlsx"
    _pivot(p)
    jona, lea = tk.lesen(p)
    assert (jona.name, jona.tn, jona.von, jona.bis) == ("Beispielmann, Jona", "100001", "2026-12-01", "2026-12-04")
    assert (lea.von, lea.bis) == ("2026-12-03", "")                    # 1 bis zur letzten Spalte → läuft noch
    assert not jona.aktiv(H) and lea.aktiv(H)


def test_rueckgabe_nachtragen(ordner):
    p = ordner / "cubes.xlsx"
    _pivot(p)
    tk.einlesen(p, "", H)
    hk.geraet_anlegen("Stuhl Wellpoint", heute=H)
    hk.ausgeben("Stuhl Wellpoint", "Fiktiv, Lea", heute=H, gruppe=hk.KURS)
    assert hk.ausgaben()[0].bis == ""
    _pivot(p, lea_bis=8)                                                # jetzt endet die 1 am 09.12.
    text = tk.einlesen(p, "", H)
    assert "bei 1 Hilfsmittel-Ausgabe(n) das Maßnahmeende als Rückgabe eingetragen" in text
    assert hk.ausgaben()[0].bis == "2026-12-09"
