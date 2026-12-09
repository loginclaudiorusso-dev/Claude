"""3.9: Angereiste Personen mit geplantem Zimmer zählen als belegt (auch ohne neuen Gebäudeplan); Zuteil-Zeilen
überall aus dem gemeinsamen Zwischenspeicher; Cockpit-Meldungen außerhalb des Cockpits im Hintergrund."""

import inspect
from datetime import date

from belegung import zimmerplan as zp

from modern import zimmer_kern as zk

H = date(2026, 12, 9)


def _b(von, art="geplant", name="Beispiel, Jona"):
    return zp.Belegung("GS-3.2-113", von, date(2027, 1, 30), art, name, "GS IK", person="name:x")


def test_angereist():
    assert zk.angereist("geplant", [_b(date(2026, 12, 1))], H) == "belegt"
    assert zk.angereist("geplant", [_b(date(2026, 12, 9))], H) == "belegt"            # Anreisetag selbst
    assert zk.angereist("geplant", [_b(date(2026, 12, 10))], H) == "geplant"           # morgen
    assert zk.angereist("geplant", [_b(date(2026, 12, 1)), _b(date(2026, 12, 12), name="Fiktiv, Lea")], H) == "geplant"
    assert zk.angereist("frei", [], H) == "frei"
    fehlen = zk.nicht_im_plan([_b(date(2026, 12, 1)), _b(date(2026, 12, 1), "belegt", "Muster, Sam")], H)
    assert [b.name for b in fehlen] == ["Beispiel, Jona"]


def test_gemeinsamer_zwischenspeicher_und_hintergrund():
    from modern import anreisen_kern, oberflaeche

    assert "zeilen_gemerkt as zeilen" in inspect.getsource(anreisen_kern.personen_liste)
    q = inspect.getsource(oberflaeche.Ansicht._voll_laden)
    assert "_karten_spaeter" in q and 'self.seite != "heute"' in q
    assert "self.stand is not stand" in inspect.getsource(oberflaeche.Ansicht._karten_nachrechnen)
