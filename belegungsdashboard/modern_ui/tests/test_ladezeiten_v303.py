"""3.3: Planstand wird wiederverwendet, solange seine Dateien unverändert sind; Zuteil-Zeilen werden je Planstand
wirklich gemerkt; Prognose-Überschrift wieder mit 80-%-Grenze; Pivot-Stand sichtbar. Erfundene Daten."""

import os
from datetime import date
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from modern import planstand_merken as pm

M = Path(__file__).resolve().parents[1] / "modern"


@pytest.fixture
def ordner(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    pm.vergessen()
    yield tmp_path
    pm.vergessen()


def test_planstand_gemerkt_bis_datei_sich_aendert(ordner, monkeypatch):
    from belegung import speicher
    from belegung import zimmerplan as zp

    speicher.schreiben("x.json", {"a": 1})
    zaehler = []

    def laden():
        zaehler.append(1)
        speicher.lesen("x.json", {})
        speicher.lesen("fehlt.json", {})
        return NS(nr=len(zaehler))

    monkeypatch.setattr(zp, "laden", laden)
    a, b = pm.laden(), pm.laden()
    assert a is b and len(zaehler) == 1
    speicher.schreiben("x.json", {"a": 22})                         # Plan-Datei geändert → neu
    st = os.stat(ordner / "x.json")
    os.utime(ordner / "x.json", ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
    assert pm.laden() is not a and len(zaehler) == 2
    speicher.schreiben("fehlt.json", {})                            # eine bisher fehlende Datei taucht auf → neu
    assert pm.laden().nr == 3
    speicher.schreiben("anderes.json", {"q": 1})                    # nicht gelesen (z. B. QR-Meldung) → gemerkt
    assert pm.laden().nr == 3


def test_ohne_gelesene_dateien_nicht_merken(ordner, monkeypatch):
    from belegung import zimmerplan as zp

    monkeypatch.setattr(zp, "laden", lambda: NS())
    assert pm.laden() is not pm.laden()


def test_zeilen_wirklich_gemerkt(monkeypatch):
    from belegung import zimmerplan as zp

    from modern import kern

    zaehler = []
    monkeypatch.setattr(kern, "zeilen", lambda st, k, h=None: zaehler.append(k) or [k])
    st = zp.Planstand(None, {}, [], None, [], [], None)
    assert kern.zeilen_gemerkt(st, "2026-12-07", date(2026, 12, 7)) == ["2026-12-07"]
    kern.zeilen_gemerkt(st, "2026-12-07", date(2026, 12, 7))
    assert zaehler == ["2026-12-07"]


def test_prognose_titel_mit_80_prozent():
    from modern import blick_kern as bk

    ms = [date(2026, m, 1) for m in range(1, 13)] + [date(2027, m, 1) for m in range(1, 13)]
    werte = [200.0] * 12 + [210.0 + i for i in range(12)]
    ist = [True] * 12 + [False] * 12
    g = bk.gf(ms, werte, ist, date(2026, 12, 15), 400, [w - 10 for w in werte], [w + 15 for w in werte], None, 9.0)
    assert "mit 80 % Wahrscheinlichkeit höchstens 236" in g.titel
    assert g.zahlen[1].zusatz.startswith("mit 80 % Wahrscheinlichkeit zwischen")


def test_pivot_stand():
    from modern.seite_prognose import pivot_stand_text

    assert pivot_stand_text(date(2026, 11, 13), None, date(2026, 12, 7)) == ("Pivot 13.11.2026", True)
    assert pivot_stand_text(None, date(2026, 12, 7), date(2026, 12, 7)) == ("Pivot 07.12.2026", False)
    assert "_haken(a, z, zeile, b)" in (M / "seite_anreisen.py").read_text(encoding="utf-8")
