"""4.1: Übersicht „Wer hat welches Hilfsmittel?“ als Excel für OneDrive/SharePoint – nur bei Änderungen geschrieben,
Namen standardmäßig gekürzt. Erfundene Daten."""

from datetime import date, datetime

import openpyxl
import pytest

from modern import hilfsmittel_kern as hk
from modern import hilfsmittel_uebersicht as hu

H = date(2026, 12, 9)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    (tmp_path / "daten").mkdir()
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    hu._STAND.update(hash="", pfad="", geschrieben=None, fehler="")
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_name_kurz():
    assert hu.name_kurz("Muster, Anna Lena") == "Muster, A."
    assert hu.name_kurz("Anna Muster") == "Muster, A."
    assert hu.name_kurz("Fr. Muster") == "Fr. Muster" and hu.name_kurz("") == ""


def test_schreiben_nur_bei_aenderung(ordner):
    hk.geraet_anlegen("Stuhl Wellpoint", heute=H)
    hk.geraet_anlegen("Stehpult", heute=H)
    hk.ausgeben("Stuhl Wellpoint", "Muster, Anna", heute=H, bis=date(2027, 2, 26), gruppe=hk.KURS)
    ziel = ordner / "OneDrive" / "Hilfsmittel"
    ziel.mkdir(parents=True)
    t = hu.schreiben(str(ziel), False, jetzt=datetime(2026, 12, 9, 10, 0))
    assert t == "Übersicht geschrieben: 2 Geräte"
    ws = openpyxl.load_workbook(ziel / hu.DATEINAME).active
    zeilen = [list(r) for r in ws.iter_rows(min_row=3, values_only=True)]
    assert ws["A1"].value.startswith("Hilfsmittel – Stand 09.12.2026 10:00")
    assert zeilen[0][:2] == ["HM-0001", "Stuhl Wellpoint"] and zeilen[0][6:9] == ["Muster, A.", "09.12.2026", "26.02.2027"]
    assert zeilen[1][5] == "verfügbar" and zeilen[1][6] is None
    assert hu.schreiben(str(ziel), False) == ""                                 # nichts geändert
    assert hu.schreiben(str(ziel), True).startswith("Übersicht geschrieben")     # volle Namen = andere Liste
    assert openpyxl.load_workbook(ziel / hu.DATEINAME).active["G3"].value == "Muster, Anna"
    assert not [p for p in ziel.iterdir() if p.name.startswith("~hm_")]          # keine Reste
    with pytest.raises(ValueError, match="gibt es auf diesem PC nicht"):
        hu.einstellen(str(ordner / "fehlt"))
