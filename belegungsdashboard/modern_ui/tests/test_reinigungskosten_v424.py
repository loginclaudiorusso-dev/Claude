"""4.24: Reinigungskosten – Grundreinigung zählt, sobald sie in der Reinigungsliste des Internats abgehakt ist;
von Hand eingetragene und Vorbereiten-Reinigungen zählen mit; Wasserhygiene laut Plan (vergangene Spültermine),
eigener Preis für Gästezimmer; Standort-Auswahl. Erfundene Daten."""

import json
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

from modern import internat_reinigung as ir
from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk

HEUTE = date(2027, 3, 15)
JETZT = datetime(2027, 3, 15, 10, 0)
SAETZE = {"wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7, "preis": "4.50", "flurbad_ausnehmen": True,
                            "preis_gaeste": "6.00"},
          "grundreinigung": {"saetze": {"einzel": "40.00", "doppel": "55.00", "gaeste": "35.00", "mieter": "70.00"},
                             "zaehlweise": "zimmer_tag"},
          "sonder": {"standard": "", "je_kategorie": {}}, "nur_bestaetigt": True, "sonder_nach_abnahme": True,
          "wh_laut_plan": True}


def _sz(**anders):
    return json.loads(json.dumps({**SAETZE, **anders}))


def _monat():
    return {"wh": [{"zimmer": "GS-3.1-E05", "leer_seit": "2027-02-20", "termine": ["2027-03-06", "2027-03-27"],
                    "kategorie": ""},
                   {"zimmer": "GS-2-601", "leer_seit": "2027-02-25", "termine": ["2027-03-04"], "kategorie": "gaeste"}],
            "gr": [{"tag": "2027-03-10", "zimmer": "GS-2-501", "kategorie": "doppel", "anzahl": 1, "grund": "Auszug"},
                   {"tag": "2027-03-11", "zimmer": "GS-2-502", "kategorie": "einzel", "anzahl": 1,
                    "grund": "Zwischenreinigung"},
                   {"tag": "2027-03-12", "zimmer": "GS-2-603", "kategorie": "gaeste", "anzahl": 1, "grund": "Auszug"},
                   {"tag": "2027-03-20", "zimmer": "GS-2-504", "kategorie": "einzel", "anzahl": 1, "grund": "Auszug"}]}


def _plan(erl=None, seit=""):
    posten = ir.plan_posten(_monat(), "GS", HEUTE, erl or {}, seit)
    return ra.Gelesen({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "2027-03-15T09:55:00",
                       "posten": posten}, "2027-03-15T09:55:00", "aktuell")


def _rueck(**teile):
    d = {"schema": ra.RUECK_SCHEMA, "erzeugt": "2027-03-15T09:58:00", "erledigt": [], "turnus": {}, "sonder": [],
         "abzuege": [], "malus": [], **teile}
    return ra.Gelesen(d, d["erzeugt"], "aktuell")


def test_reinigungsliste_abgehakt_zaehlt():
    erl = {"GS-2-501|2027-03-10": "2027-03-10T14:00", "GS-2-502|2027-03-11": "2027-03-11T15:00"}
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan(erl)}, _rueck(), _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["grundreinigung"]) == Decimal("95.00")        # 55 (Doppel) + 40 (Zwischenreinigung)
    assert Decimal(a.offen["grundreinigung"]) == Decimal("35.00")         # Gästezimmer 12.03. nicht abgehakt
    assert Decimal(a.prognose["grundreinigung"]) == Decimal("40.00")      # 20.03. kommt noch
    z = {x.kennung: x for x in a.zeilen}
    assert "in der Reinigungsliste abgehakt" in z["GR|GS|GS-2-501|2027-03-10"].text
    assert "Zwischenreinigung" in z["GR|GS|GS-2-502|2027-03-11"].text


def test_gebaeudereinigung_entfallen_geht_vor():
    erl = {"GS-2-501|2027-03-10": "2027-03-10T14:00"}
    r = _rueck(erledigt=[{"posten_id": "GR|GS|GS-2-501|2027-03-10", "status": "entfallen", "am": "2027-03-10T15:00"},
                         {"posten_id": "GR|GS|GS-2-603|2027-03-12", "status": "erledigt", "am": "2027-03-12T15:00"}])
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan(erl)}, r, _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["grundreinigung"]) == Decimal("35.00")


def test_wasserhygiene_laut_plan_mit_gaestepreis():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["wasserhygiene"]) == Decimal("10.50")         # 4,50 (06.03.) + 6,00 Gästezimmer (04.03.)
    assert Decimal(a.prognose["wasserhygiene"]) == Decimal("4.50")        # 27.03. noch Prognose
    assert any(z.text.startswith("Spülung Gästezimmer") and z.satz == "6.00" for z in a.zeilen)
    ohne = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), _sz(wh_laut_plan=False), HEUTE, jetzt=JETZT)
    assert Decimal(ohne.summen["wasserhygiene"]) == 0 and Decimal(ohne.offen["wasserhygiene"]) == Decimal("10.50")
    leer = _sz()
    leer["wasserhygiene"]["preis_gaeste"] = ""
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), leer, HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["wasserhygiene"]) == Decimal("9.00")          # Gästezimmer wie alle


def test_ohne_gebaeudereinigung_trotzdem_interne_kosten():
    erl = {"GS-2-501|2027-03-10": "2027-03-10T14:00"}
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan(erl)}, ra.Gelesen(None, fehler="noch keine Datei"), _sz(), HEUTE,
                   jetzt=JETZT)
    assert Decimal(a.summen["grundreinigung"]) == Decimal("55.00") and Decimal(a.summen["wasserhygiene"]) == Decimal(
        "10.50")
    assert Decimal(a.gesamt) == Decimal("65.50")


def test_vor_start_der_reinigungsliste_gilt_als_erledigt():
    assert ir._internat_erledigt("Z1", "2027-01-05", {}, "2027-02-01") == "2027-01-05T00:00"
    assert ir._internat_erledigt("Z1", "2027-01-05", {"!Z1|2027-01-05": "offen"}, "2027-02-01") == ""
    assert ir._internat_erledigt("Z1", "2027-03-05", {}, "2027-02-01") == ""
    assert ir._internat_erledigt("Z1", "2027-03-05", {"Z1|2027-03-05": "2027-03-05T10:00"}, "") == "2027-03-05T10:00"


def test_grundreinigung_zeilen_mit_hand_und_vorbereiten():
    z = lambda zid, betten=1: SimpleNamespace(id=zid, haus="2", betten=betten, gaeste=False)   # noqa: E731
    rs = [SimpleNamespace(tag=date(2027, 3, 3), zimmer=z("A"), auszug=[], manuell="Zwischenreinigung",
                          vorbereiten=False),
          SimpleNamespace(tag=date(2027, 3, 4), zimmer=z("B"), auszug=[], manuell="", vorbereiten=True),
          SimpleNamespace(tag=date(2027, 3, 5), zimmer=z("C"), auszug=[SimpleNamespace(person="kontingent:x")],
                          manuell="", vorbereiten=False)]
    zs = ir.grundreinigung_zeilen(rs, 2027, 3, {"einzel": "40"}, "person", date(2027, 3, 15), set())
    assert [(x.zimmer, x.grund, x.anzahl) for x in zs] == [("A", "Zwischenreinigung", 1), ("B", "Vorbereiten", 1)]


def test_saetze_neue_felder(monkeypatch, tmp_path):
    from modern import gr_zugriff as gz

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "d"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "l"))
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    s = rk.saetze()
    assert s["wh_laut_plan"] is True and s["wasserhygiene"]["preis_gaeste"] == ""
    rk.saetze_setzen({"wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7, "preis": "4,50",
                                        "preis_gaeste": "6"}, "wh_laut_plan": False})
    s = rk.saetze()
    assert s["wasserhygiene"]["preis_gaeste"] == "6.00" and s["wh_laut_plan"] is False


def test_standort_auswahl():
    from modern import reinigungskosten_ui as rku
    from modern import standort_kern

    a = SimpleNamespace()
    assert rku._standorte(a) == [standort_kern.aktiv().kurz]
    a.rk_standort = "BP"
    assert rku._standorte(a) == ["BP"]
    a.rk_standort = "alle"
    assert rku._standorte(a) == list(standort_kern.STANDORTE)
