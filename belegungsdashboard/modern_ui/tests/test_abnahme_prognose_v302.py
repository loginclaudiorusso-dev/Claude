"""3.2: Zimmerabnahme zur Selbstkontrolle – Freigabe geht auch mit offenen Punkten (Warnung, offene Punkte werden
festgehalten); Belegungsprognose: Vorjahr nur auf Wunsch, „Standorte einzeln“ zeichnet Linien, „Backtest“ heißt so."""

from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from modern import anreise_checkliste as ac
from modern import prognose_diagramm as pd_

H = date(2026, 12, 5)
M = Path(__file__).resolve().parents[1] / "modern"


@pytest.fixture
def leer(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_freigabe_mit_offenen_punkten(leer):
    bedarf = [NS(schluessel="g1", name="Muster, Gina", gruppe="Gast", von=H)]
    k = ac.schluessel("g1", H)
    for tid, _t in ac.ABNAHME[:7]:
        ac.teil_setzen(k, "abnahme", tid, True)
    ab = lambda: {p.id: p for p in ac.eintraege(bedarf, lambda p: "", H, "GS")[0].punkte}["abnahme"]  # noqa: E731
    assert not ab().erledigt and ab().hinweis == "7 von 10 geprüft"
    offen = [t for _i, t, am, _w in ab().teile if not am]
    assert ac.freigeben(k, "abnahme", offen, "Gina") == "Gina: freigegeben – 3 nicht abgehakt"
    p = ab()
    assert p.erledigt and p.vorbehalt == offen and p.hinweis == "freigegeben – 3 Punkte nicht abgehakt"
    assert ac.laden()[k]["haken"]["abnahme"]["offen"] == offen                 # festgehalten (bei Beschwerde)
    ac.setzen(k, "abnahme", False)                                              # Freigabe zurücknehmen
    assert not ab().erledigt and ab().vorbehalt == []


def test_abnahme_texte():
    t = dict(ac.ABNAHME)
    assert t["kuehlschrank"].endswith("(falls vorhanden)") and "Fernbedienung" not in t["technik"]


def _zs(n=24, start=date(2025, 12, 1), ist_bis=12):
    zs, m = [], start
    for i in range(n):
        zs.append(NS(monat=m, art="ist" if i < ist_bis else "prognose", ist=100.0 + i, erwartet=100.0 + i,
                     lo80=90.0 + i, hi80=110.0 + i, lo95=85.0 + i, hi95=115.0 + i))
        m = (m.replace(day=28) + timedelta(days=4)).replace(day=1)
    return zs


def test_standort_reihe():
    zs = _zs(4)
    verlauf = [(zs[0].monat, 10, True), (zs[1].monat, 12, True), (zs[2].monat, 14, False), (zs[3].monat, 16, False)]
    ist, prog = pd_.standort_reihe(verlauf, zs)
    assert ist == [10, 12, None, None] and prog == [None, 12, 14, 16]          # lückenloser Übergang
    ist_q, prog_q = pd_.standort_reihe(verlauf, zs, "jahr")
    assert len(ist_q) == 4


def test_vorjahr_nur_auf_wunsch_und_standortlinien():
    assert pd_.vorjahr_an(NS(aw_chart="jahr")) and not pd_.vorjahr_an(NS(aw_chart="trend"))
    zs = _zs()
    werte, ist = [z.erwartet for z in zs], [z.art == "ist" for z in zs]
    g = NS(warn=None, marken=[])
    stich = zs[12].monat + timedelta(days=5)
    o = pd_._gf_option(zs, werte, ist, g, 200, stich, vorjahr=False)
    vj = next(r for r in o["series"] if r["name"] == pd_.GF_LEGENDE["vorjahr"])
    assert vj["data"] == []
    o = pd_._gf_option(zs, werte, ist, g, 200, stich, vorjahr=True)
    assert any(v is not None for v in next(r for r in o["series"] if r["name"] == pd_.GF_LEGENDE["vorjahr"])["data"])
    from belegung import konfig

    sv = [NS(standort=konfig.STANDORTE[0], name="Goslar", verlauf=[(z.monat, 50.0, z.art == "ist") for z in zs])]
    o = pd_._gf_option(zs, werte, ist, g, 200, stich, vorjahr=False, standorte=sv)
    assert {"Goslar", "Goslar (Prognose)"} <= {r["name"] for r in o["series"]}
    html = pd_.gf_legende_html(True, False, False, False, False, False, sv)
    assert "Goslar" in html and "Vorjahr" not in html


def test_backtest_heisst_so():
    q = (M / "prognose_diagramm.py").read_text(encoding="utf-8")
    assert "Backtest: Wie genau war die Prognose?" in q and "Rückblick: so lag die Vorhersage" not in q
    assert "Backtest (Prognosegenauigkeit)" in (M / "menueband.py").read_text(encoding="utf-8")
    mu = (M / "menueband_ui.py").read_text(encoding="utf-8")
    assert 'wert == "jahr" and a.aw_chart == "jahr"' in mu and 'neu["aw_standort"] = konfig.GESAMT' in mu
