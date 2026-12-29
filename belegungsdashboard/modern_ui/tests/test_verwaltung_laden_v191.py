"""1.91: Verwaltung für Mitarbeiter ausgeblendet; Ladevorgänge nacheinander statt gleichzeitig."""

import inspect
from types import SimpleNamespace as NS

from modern import oberflaeche as o
from modern import rechte_kern as rk


def _k(vorlage=None, admin=False, rechte=None):
    return NS(admin=admin, rechte=rk.vorlage(vorlage) if vorlage else rechte)


def test_verwaltung_nur_fuer_admin_und_datenpflege():
    assert rk.verwaltung_sichtbar(_k("mitarbeiter"))                   # 5.2: nur „Daten einlesen“ (eigener Standort)
    assert not rk.darf("einstellungen", _k(rechte=None)) and not rk.seite_erlaubt("einstellungen", "benutzer", _k(rechte=None))
    assert not rk.verwaltung_sichtbar(_k("leitung")) and not rk.verwaltung_sichtbar(_k("haustechnik"))
    assert rk.verwaltung_sichtbar(_k(admin=True, rechte=[]))
    assert rk.verwaltung_sichtbar(_k(rechte=["operativ", "daten"]))
    assert rk.verwaltung_sichtbar(_k(rechte=["operativ", "einstellungen"]))
    assert {"auswertung", "planung", "einstellungen", "strategisch"}.isdisjoint(rk.vorlage("mitarbeiter"))


def test_laden_nacheinander():
    quelle = inspect.getsource(o.Ansicht.laden)
    assert "_lade_sperre" in quelle and "_voll_start" in quelle
    pr = inspect.getsource(o.Ansicht.pruefen)
    assert "self.stand is None" in pr and "locked()" in pr                 # Start lädt selbst, nicht doppelt
    assert "_vorwaermen_ruhig" in inspect.getsource(o.Ansicht._laden_ohne_sperre)   # 2.9: wartet auf Ruhe
