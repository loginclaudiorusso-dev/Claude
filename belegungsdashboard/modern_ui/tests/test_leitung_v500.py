"""5.0: Kennzahlen der Unternehmensleitung (alle sechs, Zeiträume, Trends, „keine Daten“) und strikte Rollentrennung."""

from datetime import date
from decimal import Decimal as D

import pytest

from modern import benutzer_kern as bk
from modern import leitung_kern as lk
from modern import rechte_kern as rk
from modern import register, seite_leitung, seitenmenue as sm
from modern.leitung_kern import Monat
from modern.tarife_kern import Aufenthalt

HEUTE = date(2027, 5, 10)


def _k(laufend=100, grund=50, wasser=20, sonder=30, abzuege=0, malus=0):
    return {k: D(v) for k, v in dict(laufend=laufend, grund=grund, wasser=wasser, sonder=sonder, abzuege=abzuege, malus=malus).items()}


def _m(monat, tage, nutzbar, internat, gaeste, erloes, kosten=None, faelle=0, **k):
    return Monat(monat, tage, nutzbar, internat, gaeste, None if erloes is None else D(erloes), kosten=kosten, malus_faelle=faelle, **k)


JAN = _m("2027-01", 31, 31 * 120, 31 * 80, 31 * 20, 10000, _k(malus=-25), 2)
FEB = _m("2027-02", 28, 28 * 120, 28 * 90, 28 * 15, 12000, _k(sonder=0, abzuege=-10))


def test_die_sechs_kennzahlen():
    k, v = lk.zusammen([FEB], HEUTE), lk.zusammen([JAN], HEUTE)
    assert k.quote == pytest.approx(87.5) and lk.trend_punkte(k, v) == 4.2                                   # 1: 100/120 → 105/120
    assert (k.belegt, k.nutzbar, k.internat, k.gaeste, k.nutzbar - k.belegt) == (105, 120, 90, 15, 15)       # 2
    assert k.erloes == 12000 and lk.trend_prozent(k, v) == 20.0                                              # 3
    assert k.kosten_summe == 160 and k.kosten["laufend"] == 100 and k.kosten["wasser"] == 20                 # 4
    assert k.ergebnis == 11840 and k.kostenquote == pytest.approx(1.3333, abs=.001)                          # 5
    assert v.kosten["malus"] == -25 and v.malus_faelle == 2 and v.kosten_summe == 175                        # 6


def test_zeitraum_wird_nach_naechten_gewichtet():
    k = lk.zusammen([JAN, FEB], HEUTE)
    assert k.quote == pytest.approx(100 * (31 * 100 + 28 * 105) / (59 * 120))
    assert k.erloes == 22000 and k.kosten_summe == 335 and k.malus_faelle == 2
    assert (k.belegt, k.nutzbar) == (k.internat + k.gaeste, 120)


def test_keine_daten_statt_null_und_kein_falscher_trend():
    leer = lk.zusammen([Monat("2026-01")], HEUTE)
    assert leer.quote is None and leer.belegt is None and leer.erloes is None and leer.kosten_summe is None
    assert leer.ergebnis is None and leer.kostenquote is None and lk.trend_punkte(lk.zusammen([JAN], HEUTE), leer) is None
    laeuft = lk.zusammen([_m("2027-05", 9, 9 * 120, 9 * 100, 0, 3000, _k())], HEUTE)
    assert laeuft.laeuft and lk.trend_prozent(laeuft, lk.zusammen([JAN], HEUTE)) is None                     # halber gegen ganzen Monat
    luecke = lk.zusammen([_m("2027-02", 28, 3360, 2800, 0, 9000, ohne_preis=12)], HEUTE)
    assert lk.trend_prozent(luecke, lk.zusammen([JAN], HEUTE)) is None                                       # Preise fehlen
    assert lk.zusammen([_m("2027-02", 28, 3360, 0, 0, 0, _k())], HEUTE).kostenquote is None                  # nicht durch 0 teilen


def test_quote_ohne_gesperrte_zimmer_und_ohne_abreisetag():
    von, bis = date(2027, 2, 1), date(2027, 3, 1)
    auf = [Aufenthalt("a", "Z1", "Muster, Mia", "Reha", date(2027, 2, 1), date(2027, 2, 11)),                # 10 Nächte
           Aufenthalt("b", "Z2", "Beispiel, Bo", "Reha", date(2027, 1, 1), date(2027, 6, 1)),
           Aufenthalt("c", "Z2", "Probe, Pia", "Reha", date(2027, 1, 1), date(2027, 6, 1)),                  # Doppelzimmer zählt einmal
           Aufenthalt("g", "Z1", "Gast, Gil", "Gast", date(2027, 2, 11), date(2027, 2, 15))]
    sperre = {"Z3": [(date(2027, 1, 1), date(2027, 2, 14))], "Z2": [(date(2027, 2, 1), date(2027, 2, 28))]}
    n, nutzbar, internat, gaeste = lk.zimmernaechte(auf, {"Z1": 1, "Z2": 2, "Z3": 1}, sperre, ["Z1", "Z2", "Z3"], von, bis, HEUTE)
    assert (n, internat, gaeste) == (28, 38, 4)
    assert nutzbar == 28 + 28 + 14                                    # Z3 nur 14 Tage nutzbar; Z2 trotz Sperre bewohnt
    assert lk.zimmernaechte(auf, {}, {}, ["Z1"], date(2027, 6, 1), date(2027, 7, 1), HEUTE) == (0, 0, 0, 0)


def test_zeitraeume():
    assert lk.monate_von("quartal", "2027-05") == ["2027-04", "2027-05", "2027-06"]
    assert len(lk.monate_von("jahr", "2027-05")) == 12 and lk.davor(["2027-01"], 2) == ["2026-11", "2026-12"]


def test_verlauf_hat_sechs_monate_und_zwei_reihen():
    farben = dict.fromkeys(("text", "text2", "text3", "rand2", "akzent"), "#000")
    o = seite_leitung.verlauf_option([JAN, FEB, Monat("2027-03")], farben)
    assert [s["type"] for s in o["series"]] == ["line", "bar"] and o["series"][0]["data"] == [83.3, 87.5, None]
    assert o["series"][1]["data"] == [175, 160, None] and o["xAxis"][0]["data"][0] == "Jan 27"


# ---- Rollentrennung --------------------------------------------------------------------------------------------------

def _konto(rolle, rechte=None):
    return bk.Konto("kim", "Kim Probe", rolle, ["GS"], rechte=rechte)


CHEF, NUTZER, VORG, ADMIN = (_konto(r) for r in ("leitung", "mitarbeiter", "vorgesetzt", "admin"))


def test_leitung_sieht_nur_die_kennzahlen():
    assert rk.von_konto(CHEF) == set() and not any(rk.darf(k, CHEF) for k in rk.KEYS) and not rk.darf(None, CHEF)
    assert [s for s in register.SEITEN if rk.seite_erlaubt(s, konto=CHEF)] == ["leitung"]
    assert rk.bereiche(CHEF) == set() and not rk.verwaltung_sichtbar(CHEF)
    assert [p.key for p in sm.menue(CHEF)] == ["kennzahlen"] and sm.programme(CHEF) == []
    with pytest.raises(ValueError):
        rk.pruefen("zuteilen", CHEF)
    from modern import gr_zugriff as gz

    assert gz.rolle(CHEF) is None


def test_andere_rollen_kommen_nicht_an_die_kennzahlen(monkeypatch):
    for k in (NUTZER, _konto("mitarbeiter", list(rk.KEYS))):
        assert not rk.seite_erlaubt("leitung", konto=k) and not rk.darf("leitung", k)
        assert "kennzahlen" not in {p.key for p in sm.programme(k)}
    assert rk.seite_erlaubt("leitung", konto=ADMIN) and rk.seite_erlaubt("leitung", konto=VORG)      # 5.2: Strategisch auch
    monkeypatch.setattr(bk, "aktuell", lambda: NUTZER)
    with pytest.raises(ValueError):                                   # auch die Daten selbst sind geschützt, nicht nur das Menü
        lk.bericht("monat", "2027-01", ["GS"], HEUTE)


def test_leitung_bekommt_keine_mails_und_keine_meldungen(monkeypatch):
    from modern import melder, postfach_kern

    monkeypatch.setattr(bk, "aktuell", lambda: CHEF)
    monkeypatch.setattr(melder.sys, "platform", "win32")
    assert postfach_kern.laden().mails == [] and melder.windows_zeigen("a", "b") is False


def test_rolle_laesst_sich_speichern():
    assert "leitung" in bk.ROLLEN and bk.ROLLEN["leitung"].startswith("Unternehmensleitung")
