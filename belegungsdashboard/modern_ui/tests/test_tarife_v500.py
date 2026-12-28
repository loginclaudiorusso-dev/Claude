"""5.0: Preisliste mit „gültig ab“ und Erlös-Berechnung. Alle Preise erfunden."""

import json
from datetime import date
from decimal import Decimal as D

import pytest

from modern import tarife_kern as tk
from modern.tarife_kern import Aufenthalt, Ausnahme

LISTE = {"gast": {"nacht_ez": "50", "nacht_dz": "80", "monat_ez": "600", "monat_dz": "900", "ust": "7"},
         "teilnehmer": {"nacht_ez": "20", "monat_ez": "300", "ust": "0"},
         "teilnehmer_plus": {"nacht_ez": "25", "monat_ez": "350", "ust": "0"},
         "mitarbeiter": {"nacht_ez": "10", "monat_ez": "200"}, "beistellbett": {"nacht_ez": "15", "ust": "7"}}
RATEN = tk.aus_liste("2027-01-01", LISTE)
HEUTE = date(2028, 1, 1)


def _a(von, bis, zimmer="Z1", name="Muster, Mia", gruppe="Reha", **k):
    return Aufenthalt(tk.schluessel(name, von), zimmer, name, gruppe, von, bis, **k)


def _e(*auf, betten=None, raten=RATEN, von=date(2027, 1, 1), bis=date(2027, 4, 1), heute=HEUTE, **k):
    return tk.rechnen(list(auf), betten or {"Z1": 1, "Z2": 2}, raten, von, bis, heute, **k)


def test_naechte_monatspreis_als_obergrenze():
    e = _e(_a(date(2027, 1, 4), date(2027, 1, 7)))
    assert [(p.naechte, p.brutto, p.art) for p in e.posten] == [(3, D(60), "Teilnehmende – Standard")]
    assert _e(_a(date(2027, 1, 4), date(2027, 1, 24))).brutto == 300                 # 20 Nächte = 400 → Monatspreis
    ganz = _e(_a(date(2026, 12, 1), date(2027, 3, 3)))
    assert [(p.monat, p.naechte, p.brutto) for p in ganz.posten] == [("2027-01", 31, 300), ("2027-02", 28, 300), ("2027-03", 2, 40)]
    assert _e(_a(date(2027, 1, 4), date(2027, 1, 30)), heute=date(2027, 1, 6)).brutto == 40      # künftige Nächte nicht


def test_gueltig_ab_verfaelscht_alte_monate_nicht():
    neu = RATEN + tk.aus_liste("2027-02-01", {"teilnehmer": {"nacht_ez": "40", "monat_ez": "500", "ust": "0"}})
    e = _e(_a(date(2027, 1, 30), date(2027, 2, 3)), raten=neu)
    assert [(p.monat, p.brutto) for p in e.posten] == [("2027-01", 40), ("2027-02", 80)]
    davor = _e(_a(date(2026, 12, 20), date(2026, 12, 23)), von=date(2026, 12, 1), bis=date(2027, 1, 1))
    assert not davor.posten and davor.ohne_preis[0].naechte == 3                       # kein Preis ist nie 0 €


def test_doppelzimmer_ist_ein_zimmerpreis():
    allein = _e(_a(date(2027, 1, 4), date(2027, 1, 6), "Z2", gruppe="Gast"))
    assert allein.brutto == 160
    zu_zweit = _e(_a(date(2027, 1, 4), date(2027, 1, 6), "Z2", "A, A", "Gast"), _a(date(2027, 1, 4), date(2027, 1, 6), "Z2", "B, B", "Gast"))
    assert zu_zweit.brutto == 160 and len(zu_zweit.posten) == 2
    tn = _e(_a(date(2027, 1, 4), date(2027, 1, 6), "Z2", "A, A", "UWT"), _a(date(2027, 1, 4), date(2027, 1, 6), "Z2", "B, B", "UWT"))
    assert tn.brutto == 80                                                            # kein DZ-Preis: je Person


def test_netto_und_unbekannte_steuer():
    e = _e(_a(date(2027, 1, 4), date(2027, 1, 5), gruppe="Gast"))
    assert (e.brutto, e.netto, e.ust_unklar) == (50, D("46.73"), False)
    m = _e(_a(date(2027, 1, 4), date(2027, 1, 5)), ausnahmen={tk.schluessel("Muster, Mia", date(2027, 1, 4)): Ausnahme("mitarbeiter")})
    assert m.netto == 10 and m.ust_unklar and m.posten[0].art == "Mitarbeitende – volljährig"


def test_ausnahmen_customrate_und_nicht_abrechenbar():
    a = _a(date(2027, 1, 1), date(2027, 2, 3))
    s = a.schluessel
    assert _e(a, ausnahmen={s: Ausnahme(customRate="12.50")}).brutto == D("12.50") * 33
    mon = _e(a, ausnahmen={s: Ausnahme(customRate="280", unit="per_month")})
    assert [p.brutto for p in mon.posten] == [280, 20] and mon.posten[0].art == "eigener Preis"
    frei = _e(a, ausnahmen={s: Ausnahme(isBillable=False)})
    assert not frei.posten and not frei.ohne_preis and frei.nicht_abrechenbar == 33
    bett = _e(_a(date(2027, 1, 4), date(2027, 1, 5), gruppe="Gast"),
              ausnahmen={tk.schluessel("Muster, Mia", date(2027, 1, 4)): Ausnahme(beistellbett=True)})
    assert bett.brutto == 65


def test_miete_aus_dem_vertrag_nach_tagen():
    e = _e(_a(date(2027, 1, 16), date(2027, 2, 28), gruppe="Mieter", miete="310"))
    assert [(p.monat, p.brutto, p.art) for p in e.posten] == [("2027-01", 160, "Miete laut Vertrag"), ("2027-02", 310, "Miete laut Vertrag")]
    assert _e(_a(date(2027, 1, 16), date(2027, 2, 1), gruppe="Mieter")).ohne_preis[0].art == "Mieter ohne Mietvertrag"


def test_tierzimmer_zuschlag_erst_wenn_es_einen_gibt():
    a = _a(date(2027, 1, 4), date(2027, 1, 6), tier=True)
    assert _e(a).brutto == 40
    mit = RATEN + tk.aus_liste("2027-01-01", {"tier": {"nacht_ez": "5", "ust": "0"}})
    assert _e(a, raten=mit).brutto == 50 and _e(_a(date(2027, 1, 4), date(2027, 1, 6)), raten=mit).brutto == 40


def test_plus_zimmer_und_niemand_doppelt():
    a = _a(date(2027, 1, 4), date(2027, 1, 6))
    assert _e(a, plus={"Z1"}).brutto == 50
    geplant = _a(date(2027, 1, 4), date(2027, 1, 6), name="Muster, M.", fest=False)
    assert _e(geplant, a).brutto == 40                                                # ein Bett: Gebäudeplan geht vor


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    from modern import benutzer_kern as bk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path
    bk.setzen(None)


def test_preisliste_speichern_und_vorgabe(ordner, monkeypatch):
    assert "01.01.2027" in tk.liste_setzen("2027-01-01", {"gast": {"nacht_ez": "50,50", "nacht_dz": "80", "ust": "7"}})
    tk.liste_setzen("2028-01-01", {"gast": {"nacht_ez": "55"}})
    assert tk.staende() == ["2028-01-01", "2027-01-01"]
    assert tk.liste("2027-01-01")["gast"] == {"nacht_ez": "50.50", "nacht_dz": "80.00", "monat_ez": "", "monat_dz": "", "ust": "7.00"}
    for falsch in ({"gast": {"nacht_ez": "abc"}}, {"gast": {"nacht_ez": "5", "ust": "50"}}, {}):
        with pytest.raises(ValueError):
            tk.liste_setzen("2027-01-01", falsch)
    p = ordner / "v.json"
    p.write_text(json.dumps({"id": "v1", "listen": {"2027-01-01": {"gast": {"nacht_ez": "1"}},
                                                    "2026-01-01": {"gast": {"nacht_ez": "45"}}}}), encoding="utf-8")
    assert tk.vorgabe_uebernehmen(p) and tk.liste("2027-01-01")["gast"]["nacht_ez"] == "50.50"     # nichts überschrieben
    assert tk.liste("2026-01-01")["gast"]["nacht_ez"] == "45.00" and tk.vorgabe_uebernehmen(p) == ""
    tk.ausnahme_setzen("x|2027-01-01", Ausnahme(customRate="9,90"))
    assert tk.ausnahmen()["x|2027-01-01"].customRate == "9.90"
    tk.ausnahme_setzen("x|2027-01-01", Ausnahme())
    assert tk.ausnahmen() == {} and "gelöscht" in tk.liste_loeschen("2026-01-01")
    from modern import benutzer_kern as bk

    monkeypatch.setattr(bk, "eingerichtet", lambda: True)
    bk.setzen(bk.Konto("x", "X", "mitarbeiter", ["GS"]))
    for f, a in ((tk.liste_setzen, ("2027-01-01", LISTE)), (tk.ausnahme_setzen, ("x", Ausnahme(isBillable=False)))):
        with pytest.raises(ValueError):
            f(*a)
