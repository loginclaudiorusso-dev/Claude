"""4.27: Monatsabschluss je Standort, Nachträge genau einmal, Preise mit „gültig ab“. Erfundene Werte."""

import json
from datetime import date, datetime
from decimal import Decimal

import pytest

from modern import internat_reinigung as ir
from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk

FEB, MRZ, APR = date(2027, 2, 15), date(2027, 3, 15), date(2027, 4, 15)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path


def _gr(tag, st):
    return {"tag": tag, "zimmer": f"{st}-1-101", "kategorie": "einzel", "anzahl": 1, "satz": "", "betrag": "",
            "ist": True}


def _plan(st, *tage, heute=APR):
    monate = {m: {"wh": [], "gr": [_gr(t, st) for t in tage if t[:7] == m]} for m in ("2027-02", "2027-03", "2027-04")}
    ir.plan_ablegen(monate, st, heute, datetime(2027, 4, 15, 9))


def _preis(einzel, ab=""):
    return rk.saetze_setzen({"grundreinigung": {"saetze": {"einzel": einzel}, "zaehlweise": "zimmer_tag"}}, ab)


def _bestaetigen(*ids):
    ra.schreiben(ra.RUECK, {"schema": ra.RUECK_SCHEMA, "erzeugt": "2027-04-15T09:00:00", "monate": [], "turnus": {},
                            "erledigt": [{"posten_id": i, "status": "erledigt", "am": "2027-04-01T08:00:00"}
                                         for i in ids], "sonder": [], "abzuege": [], "malus": []})


def test_jeder_standort_wird_fuer_sich_abgeschlossen(ordner):
    _preis("20", "anfang")
    _plan("GS", "2027-02-10")
    _plan("BP", "2027-02-11")
    _bestaetigen("GR|GS|GS-1-101|2027-02-10", "GR|BP|BP-1-101|2027-02-11")
    rk.abschliessen("2027-02", ["GS"], MRZ)
    _preis("50", "anfang")                                            # Goslar bleibt eingefroren, BP rechnet neu
    a = rk.aufstellung("2027-02", ["GS", "BP"], MRZ)
    assert a.gesamt == "70.00" and list(a.geschlossen) == ["GS"] and not a.abgeschlossen
    assert "BP" in rk.abschliessen("2027-02", ["GS", "BP"], MRZ)
    _preis("99", "anfang")
    a = rk.aufstellung("2027-02", ["GS", "BP"], MRZ)
    assert a.gesamt == "70.00" and a.abgeschlossen and set(a.geschlossen) == {"GS", "BP"}
    with pytest.raises(ValueError, match="schon abgeschlossen"):
        rk.abschliessen("2027-02", ["GS", "BP"], MRZ)
    rk.abschluss_aufheben("2027-02", "BP")
    assert rk.aufstellung("2027-02", ["GS", "BP"], MRZ).gesamt == "119.00"


def test_ohne_planleistungen_bleibt_offen(ordner):
    _plan("GS", "2027-02-10")
    assert "offen bleibt WE" in rk.abschliessen("2027-02", ["GS", "WE"], MRZ)
    with pytest.raises(ValueError, match="keine Planleistungen"):
        rk.abschliessen("2027-02", ["WE"], MRZ)


def test_nachtrag_genau_einmal_und_nur_am_abgeschlossenen_standort(ordner):
    _preis("20", "anfang")
    _plan("GS", "2027-02-10")
    _plan("BP", "2027-02-11")
    _bestaetigen()
    rk.abschliessen("2027-02", ["GS"], MRZ)
    _bestaetigen("GR|GS|GS-1-101|2027-02-10", "GR|BP|BP-1-101|2027-02-11")
    nach = lambda m, heute: [z.kennung for z in rk.aufstellung(m, ["GS", "BP"], heute).zeilen   # noqa: E731
                             if z.status == "nachtrag"]
    assert nach("2027-03", MRZ) == ["GR|GS|GS-1-101|2027-02-10"]      # BP ist offen: dort kein Nachtrag
    assert nach("2027-03", APR) == ["GR|GS|GS-1-101|2027-02-10"] and nach("2027-04", APR) == []
    rk.abschliessen("2027-03", ["GS"], APR)
    assert rk.aufstellung("2027-03", ["GS"], APR).gesamt == "20.00"   # mit abgeschlossen …
    assert nach("2027-04", APR) == []                                 # … und nicht noch einmal
    with pytest.raises(ValueError, match="zuerst 03/2027"):
        rk.abschluss_aufheben("2027-02", "GS")


def test_alter_gemeinsamer_abschluss_gilt_weiter(ordner):
    _preis("20", "anfang")
    _plan("GS", "2027-02-10")
    _plan("BP", "2027-02-11")
    _bestaetigen("GR|GS|GS-1-101|2027-02-10", "GR|BP|BP-1-101|2027-02-11")
    alt = rk.aufstellung("2027-02", ["GS", "BP"], MRZ)
    alt.abgeschlossen = {"am": "2027-03-01T08:00:00", "von": "Test"}
    d = alt.zu_dict()
    d.pop("geschlossen")
    p = ra.gemeinsam("abschluss/2027-02.json")
    ra._atomar(p, d)
    _preis("50", "anfang")
    assert rk.aufstellung("2027-02", ["GS"], MRZ).gesamt == "20.00"
    assert rk.aufstellung("2027-02", ["GS", "BP"], MRZ).gesamt == "40.00"
    rk.abschluss_aufheben("2027-02", "GS")
    assert not p.exists() and list(p.parent.glob("2027-02_aufgehoben_*.bak"))
    assert rk.aufstellung("2027-02", ["GS", "BP"], MRZ).gesamt == "70.00"        # BP bleibt abgeschlossen
    assert "BP" in rk.abschluesse()["2027-02"] and "GS" not in rk.abschluesse()["2027-02"]


def test_neuer_preis_gilt_erst_ab_dem_monat(ordner):
    _preis("20", "anfang")
    assert "ab 03/2027" in _preis("30", "2027-03")
    _plan("GS", "2027-02-10", "2027-03-10")
    _bestaetigen("GR|GS|GS-1-101|2027-02-10", "GR|GS|GS-1-101|2027-03-10")
    assert rk.aufstellung("2027-02", ["GS"], APR).gesamt == "20.00"
    assert rk.aufstellung("2027-03", ["GS"], APR).gesamt == "30.00"
    assert rk.preisstaende() == ["anfang", "2027-03"] and rk.saetze("2027-04")["ab"] == "2027-03"
    assert ir.einstellungen(monat="2027-02")[1]["saetze"]["einzel"] == "20.00"
    # Nachtrag: Preis des Leistungsmonats
    _bestaetigen()
    rk.abschliessen("2027-02", ["GS"], MRZ)
    _bestaetigen("GR|GS|GS-1-101|2027-02-10")
    assert [z.betrag for z in rk.aufstellung("2027-03", ["GS"], MRZ).zeilen if z.status == "nachtrag"] == ["20.00"]
    assert "gelöscht" in rk.preisstand_loeschen("2027-03")
    assert rk.saetze("2027-04")["grundreinigung"]["saetze"]["einzel"] == "20.00"


def test_regeln_gelten_immer_und_gleiche_preise_legen_keinen_stand_an(ordner):
    _preis("20", "anfang")
    rk.saetze_setzen({"wh_laut_plan": False}, "2027-03")
    assert rk.preisstaende() == ["anfang"] and rk.saetze("2027-01")["wh_laut_plan"] is False
    _preis("30", "2027-03")
    rk.saetze_setzen({"nur_bestaetigt": False}, "2027-03")
    assert rk.saetze("2027-02")["nur_bestaetigt"] is False
    assert rk.saetze("2027-02")["grundreinigung"]["saetze"]["einzel"] == "20.00"
    with pytest.raises(ValueError):
        _preis("30", "2027-13")


def test_vorgabe_behaelt_preisstaende(ordner):
    _preis("30", "2027-03")
    p = ordner / "v.json"
    p.write_text(json.dumps({"id": "v1", "grundreinigung": {"saetze": {"einzel": "21"}}}), encoding="utf-8")
    assert rk.vorgabe_uebernehmen(p)
    assert Decimal(rk.saetze("2027-02")["grundreinigung"]["saetze"]["einzel"]) == 21
    assert Decimal(rk.saetze("2027-03")["grundreinigung"]["saetze"]["einzel"]) == 30
    _preis("31", "2027-03")
    assert rk.vorgabe_uebernehmen(p) == ""


def test_kaputte_saetze_datei_wird_nie_ueberschrieben(ordner):
    _preis("20", "anfang")
    rk._pfad().write_text("{kaputt", encoding="utf-8")
    with pytest.raises(ValueError, match="nicht lesbar"):
        _preis("30", "2027-03")
    assert rk._pfad().read_text(encoding="utf-8") == "{kaputt"
