"""4.25: Unterhaltsreinigung getrennt – Zimmer 1× pro Woche, wenn an mindestens einem Tag der Woche bewohnt (eine
Woche mit Grundreinigung zählt nicht), ein Satz je Zimmer und Woche; Liegenschaft aus dem Raumbuch ohne die Zimmer;
leere Zimmer bekommen Wasserhygiene. Erfundene Daten."""

from datetime import date, datetime
from decimal import Decimal

from modern import gebaeudereinigung_kern as gr
from modern import gr_austausch as ga
from modern import internat_reinigung as ir
from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk

HEUTE = date(2027, 3, 15)            # Montag
JETZT = datetime(2027, 3, 15, 10, 0)


def test_wochen_bewohnt_und_grundreinigung_ersetzt():
    # März 2027: Montage 1., 8., 15., 22., 29.
    belegt = [(date(2027, 2, 20), date(2027, 3, 9)),          # Wochen ab 1.3. und 8.3. (8.–9. bewohnt)
              (date(2027, 3, 28), date(2027, 4, 10))]         # Woche ab 22.3. (So 28.) und ab 29.3.
    w = ir.unterhalt_wochen(belegt, 2027, 3, set(), HEUTE)
    assert [m for m, _ist in w] == [date(2027, 3, 1), date(2027, 3, 8), date(2027, 3, 22), date(2027, 3, 29)]
    assert [ist for _m, ist in w] == [True, True, False, False]
    # Auszug/Grundreinigung am 9.3. → die Woche ab 8.3. zählt nicht
    w = ir.unterhalt_wochen(belegt, 2027, 3, {date(2027, 3, 9)}, HEUTE)
    assert date(2027, 3, 8) not in [m for m, _ist in w]
    assert ir.unterhalt_wochen([], 2027, 3, set(), HEUTE) == []                   # leer → keine Unterhaltsreinigung


def test_woche_gehoert_zum_monat_ihres_montags():
    # Woche Mo 26.4. – So 2.5.: gehört zum April, nicht zum Mai
    belegt = [(date(2027, 5, 1), date(2027, 5, 2))]
    assert [m for m, _i in ir.unterhalt_wochen(belegt, 2027, 4, set(), HEUTE)] == [date(2027, 4, 26)]
    assert ir.unterhalt_wochen(belegt, 2027, 5, set(), HEUTE) == []


def _plan():
    m = {"wh": [], "gr": [{"tag": "2027-03-09", "zimmer": "GS-2-501", "kategorie": "einzel", "anzahl": 1}],
         "uh": [{"zimmer": "GS-2-501", "woche_ab": "2027-03-01", "ist": True, "kategorie": "einzel"},
                {"zimmer": "GS-2-502", "woche_ab": "2027-03-01", "ist": True, "kategorie": "doppel"},
                {"zimmer": "GS-2-502", "woche_ab": "2027-03-08", "ist": True, "kategorie": "doppel"},
                {"zimmer": "GS-2-502", "woche_ab": "2027-03-22", "ist": False, "kategorie": "doppel"}]}
    posten = ir.plan_posten(m, "GS", HEUTE)
    assert ra.pruefen_plan({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "x", "posten": posten}) == ""
    return ra.Gelesen({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "2027-03-15T09:55:00",
                       "posten": posten}, "2027-03-15T09:55:00", "aktuell")


def _sz(satz="18.00"):
    return {"wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7, "preis": "", "flurbad_ausnehmen": True,
                              "preis_gaeste": ""},
            "grundreinigung": {"saetze": {"einzel": "40.00"}, "zaehlweise": "zimmer_tag"},
            "sonder": {"standard": "", "je_kategorie": {}}, "unterhalt": {"satz": satz},
            "nur_bestaetigt": True, "sonder_nach_abnahme": True, "wh_laut_plan": True}


def _rueck(**teile):
    d = {"schema": ra.RUECK_SCHEMA, "erzeugt": "2027-03-15T09:58:00", "erledigt": [], "turnus": {}, "sonder": [],
         "abzuege": [], "malus": [], **teile}
    return ra.Gelesen(d, d["erzeugt"], "aktuell")


def test_unterhalt_in_der_aufstellung():
    turnus = {"2027-03": {"GS": {"betrag": "800.00", "raeume": 10, "ohne_zimmer": 4,
                                 "gebaeude": [{"name": "Haus 2", "raeume": 10, "betrag": "800.00", "ohne_zimmer": 4}]}}}
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(turnus=turnus), _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["unterhalt"]) == Decimal("54.00")          # 3 vergangene Wochen × 18 €
    assert Decimal(a.prognose["unterhalt"]) == Decimal("18.00")        # Woche ab 22.03.
    assert Decimal(a.summen["turnus"]) == Decimal("800.00")
    t = next(z for z in a.zeilen if z.block == "turnus")
    assert "(ohne 4 Zimmer)" in t.text
    u = next(z for z in a.zeilen if z.kennung == "UH|GS|GS-2-502|2027-03-08")
    assert u.text.startswith("Woche ab 08.03.") and u.satz == "18.00"
    assert Decimal(a.gesamt) == Decimal("854.00")                       # Grundreinigung 09.03. nicht abgehakt
    assert list(rk.BLOECKE)[:2] == ["turnus", "unterhalt"]


def test_unterhalt_ohne_satz_und_entfallen():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), _sz(""), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["unterhalt"]) == 0 and a.fehlt["unterhalt"] == 4
    r = _rueck(erledigt=[{"posten_id": "UH|GS|GS-2-501|2027-03-01", "status": "entfallen", "am": "2027-03-02"}])
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, r, _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["unterhalt"]) == Decimal("36.00")


def test_zimmer_raumgruppen_erkannt_und_einstellbar():
    rgs = {"TZ": {"bezeichnung": "Teilnehmerzimmer"}, "FL": {"bezeichnung": "Flur"},
           "SR": {"bezeichnung": "Seminarraum"}, "WR": {"bezeichnung": "Wohnraum Mieter"}}
    assert rk.zimmer_raumgruppen(rgs) == {"TZ", "WR"}
    assert rk.zimmer_raumgruppen(rgs, {"zimmer_raumgruppen": ["TZ"]}) == {"TZ"}
    assert rk.zimmer_raumgruppen(rgs, {"zimmer_raumgruppen": []}) == set()


def test_liegenschaft_ohne_zimmer_in_der_rueckmeldung():
    rb = {"raumgruppen": {"TZ": {"bezeichnung": "Teilnehmerzimmer"}, "FL": {"bezeichnung": "Flur"}},
          "raeume": [{"id": f"r{i}", "standort": "GS", "gebaeude": "Haus 2", "raumgruppe": rg, "flaeche": 20,
                      "tage_jahr": 52, "lkz_uhr": 100, "status": "aktiv"}
                     for i, rg in enumerate(["TZ", "TZ", "TZ", "FL"])]}
    einst = dict(gr.STANDARD)
    v = {"tickets": [], "reklamationen": [], "malus": [], "planleistungen": {}}
    mit = ga.rueckmeldung_bauen(v, rb, einst, HEUTE, JETZT)
    ohne = ga.rueckmeldung_bauen(v, rb, einst, HEUTE, JETZT, zimmer_rg={"TZ"})
    t_mit, t_ohne = mit["turnus"]["2027-03"]["GS"], ohne["turnus"]["2027-03"]["GS"]
    assert t_mit["raeume"] == 4 and t_ohne["raeume"] == 1 and t_ohne["ohne_zimmer"] == 3
    assert Decimal(t_ohne["betrag"]) * 4 == Decimal(t_mit["betrag"])
    assert t_ohne["gebaeude"][0]["ohne_zimmer"] == 3


def test_saetze_unterhalt(monkeypatch, tmp_path):
    from modern import gr_zugriff as gz

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "d"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "l"))
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    s = rk.saetze()
    assert s["unterhalt"] == {"satz": ""} and s["zimmer_raumgruppen"] is None
    rk.saetze_setzen({"unterhalt": {"satz": "17,50"}, "zimmer_raumgruppen": ["TZ", "TZ"]})
    s = rk.saetze()
    assert s["unterhalt"]["satz"] == "17.50" and s["zimmer_raumgruppen"] == ["TZ"]


# ---- 4.25.1: Mieter reinigen selbst ------------------------------------------------------------------------------------

def test_mieter_zaehlen_nicht():
    from types import SimpleNamespace

    def bel(massnahme, von, bis, art="belegt"):
        return SimpleNamespace(art=art, von=von, bis=bis, massnahme=massnahme, name="X", person="", grund="")
    lage = SimpleNamespace(belegungen={
        "Z1": [bel("Miete Goslar", date(2027, 3, 1), date(2027, 3, 31))],                 # nur Mieter
        "Z2": [bel("Miete Goslar", date(2027, 3, 1), date(2027, 3, 31)),
               bel("GS UWT CUA26", date(2027, 3, 8), date(2027, 3, 12))]})               # Mieter + Teilnehmer
    assert ir._ohne_mieter(lage, "Z1") == []
    assert ir._ohne_mieter(lage, "Z2") == [(date(2027, 3, 8), date(2027, 3, 12))]
    assert [m for m, _i in ir.unterhalt_wochen(ir._ohne_mieter(lage, "Z2"), 2027, 3, set(), HEUTE)] == [
        date(2027, 3, 8)]
