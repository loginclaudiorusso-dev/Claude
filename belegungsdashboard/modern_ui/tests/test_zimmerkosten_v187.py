"""1.87: Kosten je Zimmer und Übernachtung – Abschreibung kalkulatorisch/bilanziell, Ergebnis je Gruppe.
Erfundene Zahlen."""

from datetime import date
from types import SimpleNamespace as NS

import pytest

from modern import zimmerkosten_kern as zk

P = {**zk.STANDARD, "baukosten_m2": 2000.0, "nebenkosten_prozent": 0.0, "m2_ez": 30.0, "m2_dz": 40.0, "nd_kalk": 50.0,
     "zins_prozent": 0.0, "instandhaltung_prozent": 0.0, "betriebskosten_m2": 0.0, "personal_jahr": 0.0,
     "gemeinkosten_prozent": 0.0, "variabel_nacht": 5.0, "moebel_ez": 0.0, "moebel_dz": 0.0}


def test_haeuser_aus_stammdaten():
    zs = [NS(haus="2", betten=1, aktiv=True), NS(haus="2", betten=2, aktiv=True), NS(haus="3.1", betten=1, aktiv=True),
          NS(haus="3.1", betten=1, aktiv=False)]
    assert zk.haeuser_aus(zs) == {"2": (1, 1, 3), "3.1": (1, 0, 1)}


def test_kalkulatorisch_von_hand_nachgerechnet():
    # 10 EZ × 30 m² = 300 m² × 2.000 € = 600.000 € → AfA 12.000 €/Jahr; 10 Betten, 50 % belegt = 1.825 Nächte
    e = zk.rechnen({"A": (10, 0, 10)}, P, naechte_je_gruppe={"UWT": 1825}, erloese={"UWT": 51.0},
                   heute=date(2026, 12, 1))
    assert e.bgf == 300 and e.wbw == 600_000 and e.fix == pytest.approx(12_000)
    assert e.auslastung == pytest.approx(0.5) and e.kosten_zimmer == pytest.approx(1_200)
    assert e.kosten_nacht == pytest.approx(12_000 / 1825 + 5)                    # ≈ 11,58 €
    g = e.gruppen[0]
    assert g.ergebnis == pytest.approx(51 - e.kosten_nacht) and g.jahr == pytest.approx(g.ergebnis * 1825)
    assert g.db == 46 and g.break_even == pytest.approx(1_200 / (365 * 46))
    assert "UWT" in zk.kurz_gesagt(e) and "Überschuss" in zk.kurz_gesagt(e)


def test_zinsen_gemeinkosten_auslastung_fest_und_unterdeckung():
    p = {**P, "zins_prozent": 4.0, "gemeinkosten_prozent": 10.0, "personal_jahr": 8_000.0, "auslastung_prozent": 25.0}
    e = zk.rechnen({"A": (10, 0, 10)}, p, erloese={"Gäste": 10.0})
    # AfA 12.000 + Zins 600.000/2·4 % = 12.000 + Personal 8.000 = 32.000 · 1,1 = 35.200
    assert e.fix == pytest.approx(35_200) and e.naechte == pytest.approx(912.5)
    assert e.gruppen[0].ergebnis < 0 and "Unterdeckung" in zk.kurz_gesagt(e)
    assert e.gruppen[0].break_even is not None and e.gruppen[0].break_even > 1          # nicht erreichbar


def test_bilanziell_voll_abgeschrieben_und_unbekannt():
    geb = {"A": {"ahk": 1_000_000, "baujahr": 1970}, "B": {"ahk": 2_000_000, "baujahr": 2000}}
    e = zk.rechnen({"A": (10, 0, 10), "B": (5, 5, 15)}, P, geb, {"Reha": 5000}, heute=date(2026, 12, 1))
    a, b = e.haeuser
    assert a.afa_bil == 0 and "voll abgeschrieben" in a.bil_text                      # 1970 + 50 < 2026
    assert b.afa_bil == pytest.approx(40_000) and "bis 2050" in b.bil_text
    assert e.afa_bil == pytest.approx(40_000) and e.kosten_nacht_bil is not None
    assert b.bgf == 5 * 30 + 5 * 40
    ohne = zk.rechnen({"A": (10, 0, 10)}, P, {}, {"Reha": 5000})
    assert ohne.haeuser[0].afa_bil is None and ohne.afa_bil is None                    # nichts erfunden


def test_speichern_und_laden(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    from modern import rechte_kern

    aenderungen.verlauf_leeren()
    zk.speichern({"baukosten_m2": 2500, "personal_jahr": 50_000}, {"2": {"ahk": 1_500_000, "baujahr": 1985}},
                 {"UWT": 51})
    d = zk.laden()
    assert d["p"]["baukosten_m2"] == 2500 and d["p"]["m2_ez"] == zk.STANDARD["m2_ez"]
    assert d["haeuser"]["2"] == {"ahk": 1_500_000.0, "baujahr": 1985} and d["erloese"] == {"UWT": 51.0}
    with pytest.raises(ValueError):
        zk.speichern({"nd_kalk": 0})
    with pytest.raises(ValueError):
        zk.speichern({"baukosten_m2": -1})
    assert rechte_kern.recht_fuer(zk.speichern) == "planung"
    aenderungen.verlauf_leeren()


def test_moebel_8_jahre_und_amortisation():
    # 10 EZ: Gebäude 600.000 €, Möbel 10 × 3.000 = 30.000 € über 8 Jahre = 3.750 €/Jahr
    p = {**P, "moebel_ez": 3000.0, "nd_moebel": 8.0}
    e = zk.rechnen({"A": (10, 0, 10)}, p, naechte_je_gruppe={"UWT": 1825}, erloese={"UWT": 51.0})
    assert e.moebel == 30_000 and dict(e.posten)["Abschreibung Möbel/Ausstattung"] == pytest.approx(3_750)
    assert e.fix == pytest.approx(12_000 + 3_750) and e.investition == 630_000
    # Rückfluss = Erlöse 1.825 × 51 − variable 1.825 × 5 = 83.950 € → 630.000 / 83.950 ≈ 7,5 Jahre
    assert e.erloes_jahr == pytest.approx(93_075) and e.rueckfluss == pytest.approx(83_950)
    assert e.amortisation == pytest.approx(630_000 / 83_950) and "zurückverdient" in zk.kurz_gesagt(e)
    # eine Gruppe ohne Erlös → keine Amortisation; Erlös zu klein → nie
    assert zk.rechnen({"A": (10, 0, 10)}, p, naechte_je_gruppe={"UWT": 1825, "Reha": 100},
                      erloese={"UWT": 51.0}).amortisation is None
    nie = zk.rechnen({"A": (10, 0, 10)}, p, naechte_je_gruppe={"UWT": 1825}, erloese={"UWT": 4.0})
    assert nie.amortisation is None and "nie zurückverdient" in zk.kurz_gesagt(nie)
