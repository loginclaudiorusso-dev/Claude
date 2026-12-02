"""1.96: Programme wie Word/Excel – eigener Titel und Farbe, ohne INNternat-Suche/Chat/Glocke; Knöpfe in der Seite
statt in einer Zusatz-Registerkarte; Hilfsmittel-Symbole ohne Personen/Rollstuhl."""

import inspect

from modern import gebaeudereinigung_ui as gu
from modern import hilfsmittel_ui as hu
from modern import menueband_ui as mbu
from modern import piktogramme as pk
from modern import register


def test_knoepfe_in_der_seite():
    for modul in (gu, hu):
        quelle = inspect.getsource(modul.zeichnen)
        assert "a.werkzeuge" not in quelle and "segmente(" not in quelle
    assert "Raumbuch einlesen (Kalkulationsmappe)" in inspect.getsource(gu.zeichnen)


def test_eigener_rahmen_je_programm():
    q = inspect.getsource(mbu.fuellen)
    assert "_app_rahmen(a, modul" in q and "such.set_visibility(False)" in q and "glocke.set_visibility(False)" in q
    css = inspect.getsource(mbu)
    assert "body.lay-office.app-hilfsmittel" in css and "body.lay-office.app-gebaeudereinigung" in css


def test_hilfsmittel_ohne_personen_symbole():
    for k in ("hilfsmittel", "reiter_hilfsmittel"):
        assert "<circle" not in pk.SYMBOLE[k], k                   # vorher: Kopf einer Person im Rollstuhl
    assert dict((k, i) for k, _t, i, _g in register.NAV)["hilfsmittel"] != "accessible"
