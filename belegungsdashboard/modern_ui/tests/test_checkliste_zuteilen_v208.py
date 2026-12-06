"""2.8: Checkliste in „Zuteilen“ – Umschalter „Zimmer zuteilen | Checkliste“, Standard „Diese Anreise“, Plakette je
Zeile, kein eigener Knopf im Menüband; „Zuteilen“ bleibt hervorgehoben; die Cockpit-Meldung öffnet „bis morgen“."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace as NS

from modern import anreise_checkliste_ui as clu
from modern import menueband as mb

MOD = Path(mb.__file__).parent


def test_zuteilen_bleibt_hervorgehoben():
    r = {r.key: r for r in mb.reiter({})}["anreisen"]
    zu = next(p for g in r.gruppen for p in g.punkte if p.text == "Zuteilen")
    assert mb.aktiv(zu, "anreisen", lambda s: "checkliste")
    assert clu.MODI == {"zuteilen": "Zimmer zuteilen", "checkliste": "Checkliste"}


def test_diese_anreise_standard(monkeypatch):
    gesehen = {}
    monkeypatch.setattr(clu.ac, "aus_stand", lambda stand, tag, tage=1: gesehen.update(tag=tag, tage=tage) or [])
    a = NS(stand=None, heute=date(2026, 12, 6), kennung="2026-12-14")
    clu.daten(a)
    assert gesehen == {"tag": date(2026, 12, 14), "tage": 0}
    a.cl_tage = 1
    clu.daten(a)
    assert gesehen == {"tag": date(2026, 12, 6), "tage": 1}


def test_verdrahtung():
    ans = (MOD / "ansicht_anreisen.py").read_text(encoding="utf-8")
    assert 'anreise_checkliste_ui.umschalter(self, "zuteilen",' in ans and "anreise_checkliste_ui.plakette(self, e)" in ans
    assert '{"cl_tage": 1} if ziel == "anreisen/checkliste"' in (MOD / "oberflaeche.py").read_text(encoding="utf-8")


def test_zeilen_je_stand_nur_einmal(monkeypatch):
    from modern import kern

    class Stand:                                     # schwach referenzierbar wie der echte Planstand
        pass
    n = {"x": 0}
    monkeypatch.setattr(kern, "zeilen", lambda s, k, h=None: n.update(x=n["x"] + 1) or [k])
    s1, s2 = Stand(), Stand()
    assert kern.zeilen_gemerkt(s1, "2026-12-07", date(2026, 12, 6)) == ["2026-12-07"]
    kern.zeilen_gemerkt(s1, "2026-12-07", date(2026, 12, 6))
    assert n["x"] == 1                                # gleicher Stand, gleicher Tag: nur einmal gerechnet
    kern.zeilen_gemerkt(s2, "2026-12-07", date(2026, 12, 6))
    assert n["x"] == 2                                # neuer Stand (nach jeder Änderung): neu gerechnet
