"""4.28: Turnus-Kosten mit „gültig ab“ (frühere Raumbuch-Stände), Abzüge nach dem Abschluss als Nachtrag. Erfunden."""

import json
from datetime import date, datetime
from decimal import Decimal

import pytest

from modern import gebaeudereinigung_kern as gr
from modern import gr_austausch as ga
from modern import internat_reinigung as ir
from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk

DEZ = date(2026, 12, 23)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path


def _raum(nr="1", svs=30, tage=120, rg="FL"):
    return {"id": f"GS|{nr}", "standort": "GS", "gebaeude": "Goslar Haus 9", "raumgruppe": rg, "raum_nr": nr,
            "bezeichnung": "Flur", "nur_muell": False, "flaeche": 100, "lkz_uhr": 100, "lkz_muell": None, "svs": svs,
            "intervall": "x", "tage_jahr": tage, "etage": "", "abschnitt": ""}


def _einlesen(monkeypatch, raeume, ab="", heute=DEZ):
    monkeypatch.setattr(gr, "raumbuch_lesen", lambda p, x=None: {
        "raumgruppen": {"FL": {"bezeichnung": "Flur"}}, "raeume": json.loads(json.dumps(raeume)), "unaufgeloest": []})
    return gr.raumbuch_importieren("x", heute, ab)


def _turnus(heute=DEZ):
    ga.rueckmeldung_ablegen(datetime(heute.year, heute.month, heute.day, 9))
    t = ra.lesen(ra.RUECK, ra.pruefen_rueck).daten["turnus"]
    return {m: t[m]["GS"]["betrag"] for m in t}


def test_neues_raumbuch_gilt_erst_ab_dem_monat(ordner, monkeypatch):
    _einlesen(monkeypatch, [_raum()], gr.BERICHTIGEN)                 # 100 m² ÷ 100 × 30 € × 120 ÷ 12 = 300 €
    assert "neu ab 01/2027" in _einlesen(monkeypatch, [_raum(svs=40)], "2027-01")
    t = _turnus()
    assert t["2026-11"] == t["2026-12"] == "300.00" and t["2027-01"] == "400.00"
    assert gr.abrechnung(2026, 12, ["GS"])["summe"]["turnus"] == Decimal("300.00")
    assert gr.abrechnung(2027, 1, ["GS"])["summe"]["turnus"] == Decimal("400.00")
    # dieselbe Mappe noch einmal berichtigt: der alte Stand bleibt
    _einlesen(monkeypatch, [_raum(svs=50)], gr.BERICHTIGEN)
    t = _turnus()
    assert t["2026-12"] == "300.00" and t["2027-01"] == "500.00"
    # doch schon ab Dezember
    _einlesen(monkeypatch, [_raum(svs=60)], "2026-12")
    t = _turnus()
    assert t["2026-11"] == "300.00" and t["2026-12"] == t["2027-01"] == "600.00"
    assert "gelöscht" in gr.raumbuch_stand_loeschen("2026-12")
    assert _turnus()["2026-11"] == "600.00"
    with pytest.raises(ValueError):
        _einlesen(monkeypatch, [_raum()], "2027-13")


def test_stand_dazwischen_und_unveraendertes_raumbuch(ordner, monkeypatch):
    _einlesen(monkeypatch, [_raum()], gr.BERICHTIGEN)
    _einlesen(monkeypatch, [_raum(svs=40)], "2026-09")
    _einlesen(monkeypatch, [_raum(svs=50)], "2026-12")
    t = _turnus()
    assert (t["2026-08"], t["2026-09"], t["2026-11"], t["2026-12"]) == ("300.00", "400.00", "400.00", "500.00")
    assert "davor gilt" not in _einlesen(monkeypatch, [_raum(svs=50)], "2026-10")       # nichts geändert
    _einlesen(monkeypatch, [_raum(svs=70)], "2026-11")                 # Oktober behält 40 €/h
    t = _turnus()
    assert (t["2026-08"], t["2026-10"], t["2026-11"], t["2026-12"]) == ("300.00", "400.00", "700.00", "700.00")
    assert "1 aktive Räume stehen nicht" in _einlesen(monkeypatch, [_raum("2")], "2026-12")


def test_aenderung_von_hand_ab_laufendem_monat(ordner, monkeypatch):
    heute = date.today()
    monat, vor = f"{heute:%Y-%m}", ra.monate_zurueck(heute)[-3]
    _einlesen(monkeypatch, [_raum(), _raum("2", svs=None)], gr.BERICHTIGEN, heute)       # Raum 2: Satz aus Einstellungen
    assert _turnus(heute)[vor] == "600.00"
    gr.raum_status("GS|1", "inaktiv")
    gr.einstellungen_speichern({"svs": "60"})
    gr.turnus_setzen(["GS|2"], "anderer", None, [], "monatlich", 60)
    t = _turnus(heute)
    assert t[vor] == "600.00" and t[monat] == "300.00"
    assert [x["ab"] for x in gr.raumbuch_staende()] == [monat]
    gr.einstellungen_speichern({"auftragnehmer": "Muster GmbH"})
    assert len(gr.raumbuch_staende()) == 1


def test_zimmer_je_stand_ausgenommen(ordner, monkeypatch):
    monkeypatch.setattr(gr, "raumbuch_lesen", lambda p, x=None: {
        "raumgruppen": {"FL": {"bezeichnung": "Flur"}, "TZ": {"bezeichnung": "Teilnehmerzimmer"}},
        "raeume": [_raum(), _raum("2", rg="TZ")], "unaufgeloest": []})
    gr.raumbuch_importieren("x", DEZ, gr.BERICHTIGEN)
    _einlesen(monkeypatch, [_raum(svs=40), _raum("2", svs=40, rg="TZ")], "2026-12")
    t = _turnus()
    assert t["2026-11"] == "300.00" and t["2026-12"] == "400.00"


def _rueck(*abzuege):
    ra.schreiben(ra.RUECK, {"schema": ra.RUECK_SCHEMA, "erzeugt": "2026-12-23T09:00:00", "monate": [], "turnus": {},
                            "erledigt": [], "sonder": [], "malus": [], "abzuege": [
        {"id": i, "standort": "GS", "leistungsdatum": tag, "betrag": b, "ticket": "", "beschreibung": "Flur"}
        for i, tag, b in abzuege]})


def test_spaeter_abzug_kommt_genau_einmal(ordner):
    ir.plan_ablegen({m: {"wh": [], "gr": []} for m in ("2026-10", "2026-11", "2026-12")}, "GS", DEZ,
                    datetime(2026, 12, 23, 9))
    _rueck(("R-1", "2026-10-05", "10.00"))
    rk.abschliessen("2026-10", ["GS"], DEZ)
    _rueck(("R-1", "2026-10-05", "10.00"), ("R-2", "2026-10-06", "15.00"), ("R-3", "2026-11-02", "4.00"))
    assert rk.aufstellung("2026-10", ["GS"], DEZ).summen["abzuege"] == "10.00"
    nov = rk.aufstellung("2026-11", ["GS"], DEZ)
    assert nov.summen["abzuege"] == "19.00" and nov.gesamt == "-19.00"
    assert {(z.kennung, z.status) for z in nov.zeilen} == {("R-3", "gezaehlt"), ("R-2", "nachtrag")}
    rk.abschliessen("2026-11", ["GS"], DEZ)
    assert rk.aufstellung("2026-12", ["GS"], DEZ).summen["abzuege"] == "0.00"


def test_tagessicherung_enthaelt_die_abschluesse(ordner):
    from modern import netz_kern

    ra._atomar(ra.gemeinsam("abschluss/2026-10_GS.json"), {"monat": "2026-10", "standorte": ["GS"]})
    (netz_kern.basis() / "termine.json").write_text("[]", encoding="utf-8")
    assert netz_kern.tagessicherung()
    assert len(list(netz_kern.basis().glob("Sicherungen/*/austausch_reinigung/abschluss/2026-10_GS.json"))) == 1
    p = ra.gemeinsam("abschluss/2026-10_GS.json")
    p.unlink()
    from belegung import datensicherung

    datensicherung.wiederherstellen(datensicherung.liste(netz_kern.basis())[0], netz_kern.basis())
    assert p.exists()
