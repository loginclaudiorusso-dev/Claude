"""4.22: Schnittstelle Internat ↔ Gebäudereinigung (JSON-Austauschordner) und die zusammengeführte Monatsaufstellung
unter Reinigung → Reinigungskosten: Übergabe der Planleistungen, Rückmeldung (bestätigt, Turnus, Sonderreinigung,
Abzüge, nur freigegebener Malus), exakte Monatssummen, Fallback ohne/mit alter Synchronisation, Monatsabschluss mit
Nachtrag; dazu Gästegruppen in der Anreiseliste. Erfundene Daten."""

import json
from datetime import date, datetime
from decimal import Decimal

import pytest

from modern import gebaeudereinigung_kern as gr
from modern import gr_austausch as ga
from modern import internat_reinigung as ir
from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk

HEUTE = date(2027, 3, 15)
JETZT = datetime(2027, 3, 15, 10, 0)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    from modern import benutzer_kern as bk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path
    bk.setzen(None)


SAETZE = {"wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7, "preis": "4.50", "flurbad_ausnehmen": True},
          "grundreinigung": {"saetze": {"einzel": "40.00", "doppel": "55.00", "gaeste": "35.00", "mieter": ""},
                             "zaehlweise": "zimmer_tag"},
          "sonder": {"standard": "25.00", "je_kategorie": {"sanitaer": "30.00", "gemeinschaft": "", "zimmer": "",
                                                           "sonderreinigung": "", "sonstiges": ""}},
          "nur_bestaetigt": True, "sonder_nach_abnahme": True}


def _sz(**anders):
    return json.loads(json.dumps({**SAETZE, **anders}))


def _monat_dict():
    """Wie internat_reinigung.berechnen(...) als dict: 2 Spülungen in E05, 1 Grundreinigung (doppel, 2 Personen)."""
    return {"wh": [{"zimmer": "GS-3.1-E05", "leer_seit": "2027-02-20", "leer_bis": "2027-03-31",
                    "termine": ["2027-03-06", "2027-03-27"], "ist": 1, "prognose": 1, "laeuft": True}],
            "gr": [{"tag": "2027-03-10", "zimmer": "GS-2-501", "kategorie": "doppel", "anzahl": 1, "satz": "55.00",
                    "betrag": "55.00", "ist": True},
                   {"tag": "2027-03-12", "zimmer": "GS-2-502", "kategorie": "einzel", "anzahl": 1, "satz": "40.00",
                    "betrag": "40.00", "ist": True},
                   {"tag": "2027-03-12", "zimmer": "GS-6-101", "kategorie": "mieter", "anzahl": 1, "satz": "",
                    "betrag": "", "ist": True}]}


def _plan():
    posten = ir.plan_posten(_monat_dict(), "GS", HEUTE)
    return ra.Gelesen({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "2027-03-15T09:55:00",
                       "posten": posten}, "2027-03-15T09:55:00", "aktuell")


def _rueck(erzeugt="2027-03-15T09:58:00", **teile):
    d = {"schema": ra.RUECK_SCHEMA, "erzeugt": erzeugt, "erledigt": [], "turnus": {}, "sonder": [], "abzuege": [],
         "malus": [], **teile}
    return ra.Gelesen(d, erzeugt, "aktuell")


# ---- Internat → Gebäudereinigung ---------------------------------------------------------------------------------------

def test_plan_posten_feste_kennung_ohne_namen():
    ps = ir.plan_posten(_monat_dict(), "GS", HEUTE)
    assert [p["art"] for p in ps] == ["wasserhygiene", "wasserhygiene", "grundreinigung", "grundreinigung",
                                      "grundreinigung"]
    assert ps[0]["id"] == "WH|GS|GS-3.1-E05|2027-03-06" and ps[1]["prognose"] is True and ps[0]["prognose"] is False
    assert ps[2]["id"] == "GR|GS|GS-2-501|2027-03-10" and ps[2]["kategorie"] == "doppel"
    assert not any(k in json.dumps(ps) for k in ("name", "person", "satz", "betrag"))
    assert ir.plan_posten(_monat_dict(), "GS", HEUTE) == ps                       # gleich bei jedem Neurechnen
    assert ra.pruefen_plan({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "x", "posten": ps}) == ""


def test_plan_ablegen_lesen_und_historie(ordner):
    n = ir.plan_ablegen({"2027-03": _monat_dict()}, "GS", HEUTE, JETZT)
    assert n == 5
    g = ra.lesen(ra.PLAN.format(st="GS"), ra.pruefen_plan)
    assert g.quelle == "aktuell" and g.erzeugt == "2027-03-15T10:00:00" and len(g.daten["posten"]) == 5
    # April neu gerechnet: März bleibt erhalten (vergangene Monate bleiben abrechenbar)
    april = {"wh": [], "gr": [{"tag": "2027-04-02", "zimmer": "GS-2-503", "kategorie": "einzel", "anzahl": 1,
                               "satz": "", "betrag": "", "ist": False}]}
    ir.plan_ablegen({"2027-04": april}, "GS", date(2027, 4, 1), JETZT)
    ids = [p["id"] for p in ra.lesen(ra.PLAN.format(st="GS"), ra.pruefen_plan).daten["posten"]]
    assert "GR|GS|GS-2-501|2027-03-10" in ids and "GR|GS|GS-2-503|2027-04-02" in ids
    # die Gebäudereinigung sieht die Planleistungen
    posten, gelesen = ga.planleistungen(["GS", "BP"])
    assert len(posten) == 6 and gelesen["BP"].daten is None and all(p["bestaetigung"] == {} for p in posten)


def test_pruefen_plan_lehnt_ab():
    assert "schema" in ra.pruefen_plan({"schema": "anders"})
    assert "ungültige Planleistung" in ra.pruefen_plan({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "x",
                                                        "posten": [{"id": "1", "art": "putzen", "datum": "2027-03-01"}]})
    assert "Menge" in ra.pruefen_plan({"schema": ra.PLAN_SCHEMA, "standort": "GS", "erzeugt": "x",
                                       "posten": [{"id": "1", "art": "wasserhygiene", "datum": "2027-03-01",
                                                   "menge": 0}]})


# ---- Gebäudereinigung → Internat ---------------------------------------------------------------------------------------

def _gr_daten():
    """Tickets, Reklamationen, Malus (freigegeben, zu prüfen, verworfen) direkt in den Vorgängen."""
    v = gr.vorgaenge()
    v["tickets"] = [
        {"id": "T-0001", "standort": "GS", "raum": "", "beschreibung": "Grundreinigung Küche", "status": "erledigt",
         "erledigt": "2027-03-03T12:00:00", "abnahme": "ok", "preis": "120.00", "kategorie": "gemeinschaft"},
        {"id": "T-0002", "standort": "GS", "raum": "", "beschreibung": "WC verstopft", "status": "erledigt",
         "erledigt": "2027-03-05T09:00:00", "abnahme": "ok", "preis": "", "kategorie": "sanitaer"},
        {"id": "T-0003", "standort": "GS", "raum": "", "beschreibung": "Fenster", "status": "erledigt",
         "erledigt": "2027-03-08T09:00:00", "abnahme": "", "preis": "80.00", "kategorie": "zimmer"},
        {"id": "T-0004", "standort": "GS", "raum": "", "beschreibung": "Flur", "status": "erledigt",
         "erledigt": "2027-03-09T09:00:00", "abnahme": "ok", "preis": "", "kategorie": ""},
        {"id": "T-0005", "standort": "GS", "raum": "", "beschreibung": "offen", "status": "offen", "erledigt": "",
         "abnahme": "", "preis": "99.00", "kategorie": ""}]
    v["reklamationen"] = [
        {"id": "R-0001", "standort": "GS", "raum": "", "art": "unterhalt", "abzug": "15.00", "status": "offen",
         "leistungsdatum": "2027-03-04", "ticket": "", "beschreibung": "Flur nicht gewischt"},
        {"id": "R-0002", "standort": "GS", "raum": "", "art": "mangel", "abzug": "50.00", "status": "offen",
         "leistungsdatum": "2027-03-04", "ticket": "", "beschreibung": "Mangel – kein Abzug"}]
    v["malus"] = [
        {"id": "M-0001", "standort": "GS", "raum": "", "status": "freigegeben", "betrag": "22.50",
         "geprueft_am": "2027-03-10T08:00:00", "abrechnungsmonat": "2027-03", "text": "Frist überschritten",
         "begruendung": "zweimal", "reklamation": "R-0001", "ticket": ""},
        {"id": "M-0002", "standort": "GS", "raum": "", "status": "zu_pruefen", "betrag": "500.00",
         "geprueft_am": "", "abrechnungsmonat": "", "text": "Vorschlag", "begruendung": "x", "reklamation": ""},
        {"id": "M-0003", "standort": "GS", "raum": "", "status": "verworfen", "betrag": "300.00",
         "geprueft_am": "2027-03-11T08:00:00", "abrechnungsmonat": "", "text": "aufgehoben", "begruendung": "x",
         "reklamation": ""},
        {"id": "M-0004", "standort": "GS", "raum": "", "status": "freigegeben", "betrag": "10.00",
         "geprueft_am": "2027-02-10T08:00:00", "abrechnungsmonat": "2027-02", "text": "Februar",
         "begruendung": "x", "reklamation": ""}]
    gr._schreiben(gr.VORGAENGE, v)


def test_rueckmeldung_nur_freigegebener_malus(ordner):
    _gr_daten()
    d = ga.rueckmeldung_bauen(gr.vorgaenge(), gr.raumbuch(), gr.einstellungen(), HEUTE, JETZT)
    assert ra.pruefen_rueck(d) == ""
    assert [m["id"] for m in d["malus"]] == ["M-0004", "M-0001"]               # zu prüfen/verworfen fehlen ganz
    assert all(m["status"] == "freigegeben" for m in d["malus"])
    assert [t["id"] for t in d["sonder"]] == ["T-0001", "T-0002", "T-0003", "T-0004"]   # nur erledigte
    assert [x["id"] for x in d["abzuege"]] == ["R-0001"]                       # Mangel ohne Abzug
    # eine Datei mit nicht freigegebenem Malus wird abgelehnt
    d["malus"].append({"id": "M-0002", "standort": "GS", "betrag": "500", "status": "zu_pruefen"})
    assert "nicht freigegeben" in ra.pruefen_rueck(d)


def test_planleistung_bestaetigen_schreibt_rueckmeldung(ordner):
    ir.plan_ablegen({"2027-03": _monat_dict()}, "GS", HEUTE, JETZT)
    assert "2 Planleistungen als erledigt" in ga.planleistung_setzen(
        ["GR|GS|GS-2-501|2027-03-10", "WH|GS|GS-3.1-E05|2027-03-06"], "erledigt", JETZT)
    ga.planleistung_setzen(["GR|GS|GS-2-502|2027-03-12"], "entfallen", JETZT)
    g = ra.lesen(ra.RUECK, ra.pruefen_rueck)
    assert g.quelle == "aktuell"
    st = {x["posten_id"]: x["status"] for x in g.daten["erledigt"]}
    assert st == {"GR|GS|GS-2-501|2027-03-10": "erledigt", "WH|GS|GS-3.1-E05|2027-03-06": "erledigt",
                  "GR|GS|GS-2-502|2027-03-12": "entfallen"}
    ga.planleistung_setzen(["GR|GS|GS-2-502|2027-03-12"], "", JETZT)          # zurücknehmen
    assert len(ra.lesen(ra.RUECK, ra.pruefen_rueck).daten["erledigt"]) == 2
    with pytest.raises(ValueError):
        ga.planleistung_setzen(["x"], "fertig", JETZT)


def test_planleistung_nur_mit_recht(ordner):
    from modern import benutzer_kern as bk

    bk.setzen(bk.Konto("x", "Ohne Recht", "mitarbeiter", ["GS"], rechte=["operativ"]))
    with pytest.raises(ValueError):
        ga.planleistung_setzen(["GR|GS|GS-2-501|2027-03-10"], "erledigt", JETZT)


# ---- Monatsaufstellung (exakt) -----------------------------------------------------------------------------------------

def _voll():
    return _rueck(
        erledigt=[{"posten_id": "GR|GS|GS-2-501|2027-03-10", "status": "erledigt", "am": "2027-03-11T08:00:00"},
                  {"posten_id": "GR|GS|GS-6-101|2027-03-12", "status": "erledigt", "am": "2027-03-12T08:00:00"},
                  {"posten_id": "WH|GS|GS-3.1-E05|2027-03-06", "status": "erledigt", "am": "2027-03-06T08:00:00"},
                  {"posten_id": "GR|GS|GS-2-502|2027-03-12", "status": "entfallen", "am": "2027-03-12T09:00:00"}],
        turnus={"2027-03": {"GS": {"betrag": "1234.56", "raeume": 3,
                                   "gebaeude": [{"name": "Haus 2", "raeume": 2, "betrag": "1000.00"},
                                                {"name": "Haus 3", "raeume": 1, "betrag": "234.56"}]}}},
        sonder=[{"id": "T-0001", "standort": "GS", "raum": "", "kategorie": "gemeinschaft", "beschreibung": "Küche",
                 "erledigt": "2027-03-03T12:00:00", "abnahme": "ok", "preis": "120.00"},
                {"id": "T-0002", "standort": "GS", "raum": "", "kategorie": "sanitaer", "beschreibung": "WC",
                 "erledigt": "2027-03-05T09:00:00", "abnahme": "ok", "preis": ""},
                {"id": "T-0003", "standort": "GS", "raum": "", "kategorie": "zimmer", "beschreibung": "Fenster",
                 "erledigt": "2027-03-08T09:00:00", "abnahme": "", "preis": "80.00"},
                {"id": "T-0004", "standort": "GS", "raum": "", "kategorie": "", "beschreibung": "Flur",
                 "erledigt": "2027-03-09T09:00:00", "abnahme": "ok", "preis": ""},
                {"id": "T-0009", "standort": "GS", "raum": "", "kategorie": "", "beschreibung": "Februar",
                 "erledigt": "2027-02-27T09:00:00", "abnahme": "ok", "preis": "999.00"}],
        abzuege=[{"id": "R-0001", "standort": "GS", "leistungsdatum": "2027-03-04", "betrag": "15.00", "ticket": ""}],
        malus=[{"id": "M-0001", "standort": "GS", "betrag": "22.50", "freigegeben_am": "2027-03-10T08:00:00",
                "abrechnungsmonat": "2027-03", "status": "freigegeben", "text": "Frist", "reklamation": "R-0001"},
               {"id": "M-0004", "standort": "GS", "betrag": "10.00", "freigegeben_am": "2027-02-10T08:00:00",
                "abrechnungsmonat": "2027-02", "status": "freigegeben", "text": "Februar"}])


def test_monatssumme_exakt():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _voll(), _sz(), HEUTE, jetzt=JETZT)
    s = {k: Decimal(v) for k, v in a.summen.items()}
    assert s["turnus"] == Decimal("1234.56")
    assert s["grundreinigung"] == Decimal("55.00")             # 501 bestätigt; 502 entfallen; Mieter: Satz fehlt
    assert s["wasserhygiene"] == Decimal("4.50")               # 06.03. bestätigt, 27.03. Prognose
    assert s["sonder"] == Decimal("175.00")                    # 120 (Preis) + 30 (Sanitär) + 25 (Standard); T-0003 ohne Abnahme
    assert s["abzuege"] == Decimal("15.00") and s["malus"] == Decimal("22.50")
    assert Decimal(a.gesamt) == Decimal("1234.56") + 55 + Decimal("4.50") + 175 - 15 - Decimal("22.50")
    assert Decimal(a.gesamt) == Decimal("1431.56")
    assert Decimal(a.offen["sonder"]) == Decimal("80.00") and Decimal(a.prognose["wasserhygiene"]) == Decimal("4.50")
    assert a.fehlt["grundreinigung"] == 1 and any("Kostensatz" in h for h in a.hinweise)
    st = {z.kennung: z.status for z in a.zeilen}
    assert st["GR|GS|GS-2-502|2027-03-12"] == "entfallen" and st["GR|GS|GS-6-101|2027-03-12"] == "satz_fehlt"
    assert st["T-0003"] == "abnahme" and "T-0009" not in st and "M-0004" not in st
    z = next(z for z in a.zeilen if z.kennung == "T-0002")
    assert z.satz == "30.00" and "Pauschalsatz" in z.quelle
    turnus = [z for z in a.zeilen if z.block == "turnus"]
    assert [z.ort for z in turnus] == ["Haus 2", "Haus 3"]


def test_regeln_abschaltbar():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _voll(), _sz(nur_bestaetigt=False, sonder_nach_abnahme=False),
                   HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["grundreinigung"]) == Decimal("55.00")      # 502 bleibt entfallen
    assert Decimal(a.summen["sonder"]) == Decimal("255.00")             # + T-0003 (80) ohne Abnahme


def test_unbestaetigt_ist_offen_nicht_gezaehlt():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), _sz(wh_laut_plan=False), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["grundreinigung"]) == 0 and Decimal(a.offen["grundreinigung"]) == Decimal("95.00")
    assert Decimal(a.offen["wasserhygiene"]) == Decimal("4.50") and Decimal(a.gesamt) == 0


def test_malus_nur_freigegeben_auch_wenn_direkt_uebergeben():
    r = _voll()
    r.daten["malus"] += [{"id": "M-0002", "standort": "GS", "betrag": "500.00", "abrechnungsmonat": "2027-03",
                          "status": "zu_pruefen"},
                         {"id": "M-0003", "standort": "GS", "betrag": "300.00", "abrechnungsmonat": "2027-03",
                          "status": "verworfen"}]
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, r, _sz(), HEUTE, jetzt=JETZT)
    assert Decimal(a.summen["malus"]) == Decimal("22.50")
    assert {z.kennung for z in a.zeilen if z.block == "malus"} == {"M-0001"}


def test_ganzer_weg_bis_zur_aufstellung(ordner):
    """Integration: Internat legt Plan ab, Gebäudereinigung bestätigt und meldet zurück, Internat rechnet."""
    ir.plan_ablegen({"2027-03": _monat_dict()}, "GS", HEUTE, JETZT)
    _gr_daten()
    ga.planleistung_setzen(["GR|GS|GS-2-501|2027-03-10"], "erledigt", JETZT)
    rk.saetze_setzen(_sz())
    a = rk.aufstellung("2027-03", ["GS"], HEUTE)
    assert a.reinigung_da and Decimal(a.summen["grundreinigung"]) == Decimal("55.00")
    assert Decimal(a.summen["malus"]) == Decimal("22.50") and Decimal(a.summen["abzuege"]) == Decimal("15.00")
    assert Decimal(a.summen["sonder"]) == Decimal("175.00")


# ---- Fallback ----------------------------------------------------------------------------------------------------------

def test_ohne_gebaeudereinigung_nur_interne_kosten():
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, ra.Gelesen(None, fehler="noch keine Datei"),
                   _sz(nur_bestaetigt=False), HEUTE, jetzt=JETZT)
    assert not a.reinigung_da and "Noch keine Daten aus der Gebäudereinigung" in a.hinweise[0]
    assert a.stand_reinigung == "noch keine Daten"
    assert Decimal(a.summen["grundreinigung"]) == Decimal("95.00") and Decimal(a.summen["turnus"]) == 0
    assert Decimal(a.gesamt) == Decimal("99.50")


def test_alte_synchronisation_wird_gemeldet():
    alt = _rueck(erzeugt="2027-03-13T09:00:00")
    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, alt, _sz(), HEUTE, jetzt=JETZT)
    assert any("älter als 24 Stunden" in h for h in a.hinweise) and "Stand 13.03.2027 09:00" in a.stand_reinigung
    frisch = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _rueck(), _sz(), HEUTE, jetzt=JETZT)
    assert not any("älter" in h for h in frisch.hinweise)


def test_kaputte_datei_nimmt_letzte_kopie(ordner):
    _gr_daten()
    ga.rueckmeldung_ablegen(JETZT)
    p = ra.gemeinsam(ra.RUECK)
    p.write_text("{kaputt", encoding="utf-8")
    g = ra.lesen(ra.RUECK, ra.pruefen_rueck)
    assert g.quelle == "kopie" and g.daten["schema"] == ra.RUECK_SCHEMA and "nicht lesbar" in g.fehler
    assert "letzte Kopie auf diesem PC" in ra.alter_text(g, JETZT)
    p.unlink()
    ra.lokal(ra.RUECK).unlink()
    g = ra.lesen(ra.RUECK, ra.pruefen_rueck)
    assert g.daten is None and g.quelle == "" and g.fehler == "noch keine Datei"


def test_aufstellung_ohne_irgendwelche_dateien(ordner):
    a = rk.aufstellung("2027-03", ["GS", "BP"], HEUTE)
    assert Decimal(a.gesamt) == 0 and not a.reinigung_da
    assert any("BP: noch keine Planleistungen" in h for h in a.hinweise)


# ---- Abschluss, Nachtrag, Sätze, Excel ---------------------------------------------------------------------------------

def test_abschluss_friert_ein_und_nachtrag(ordner):
    ir.plan_ablegen({"2027-02": {"wh": [], "gr": [{"tag": "2027-02-20", "zimmer": "GS-2-501", "kategorie": "einzel",
                                                    "anzahl": 1, "satz": "", "betrag": "", "ist": True}]}},
                    "GS", HEUTE, JETZT)
    rk.saetze_setzen(_sz())
    _gr_daten()
    ga.rueckmeldung_ablegen(JETZT)
    with pytest.raises(ValueError, match="vorbei"):
        rk.abschliessen("2027-03", ["GS"], HEUTE)
    assert "abgeschlossen" in rk.abschliessen("2027-02", ["GS"], HEUTE)
    with pytest.raises(ValueError, match="schon abgeschlossen"):
        rk.abschliessen("2027-02", ["GS"], HEUTE)
    feb = rk.aufstellung("2027-02", ["GS"], HEUTE)
    assert feb.abgeschlossen and Decimal(feb.summen["malus"]) == Decimal("10.00")
    assert Decimal(feb.summen["grundreinigung"]) == 0                 # damals unbestätigt
    # später bestätigt → Februar bleibt, im laufenden Monat als Nachtrag
    ga.planleistung_setzen(["GR|GS|GS-2-501|2027-02-20"], "erledigt", JETZT)
    assert Decimal(rk.aufstellung("2027-02", ["GS"], HEUTE).summen["grundreinigung"]) == 0
    mrz = rk.aufstellung("2027-03", ["GS"], HEUTE)
    nach = [z for z in mrz.zeilen if z.status == "nachtrag"]
    assert [z.kennung for z in nach] == ["GR|GS|GS-2-501|2027-02-20"] and "Nachtrag 02/2027" in nach[0].text
    assert Decimal(mrz.summen["grundreinigung"]) == Decimal("40.00")
    assert "aufgehoben" in rk.abschluss_aufheben("2027-02", "GS")
    assert not rk.aufstellung("2027-02", ["GS"], HEUTE).abgeschlossen


def test_saetze_pruefen_und_migration(ordner, monkeypatch):
    from modern import gr_zugriff as gz

    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    gr.einstellungen_speichern({"wasserhygiene": {"schwelle_tage": 5, "intervall_tage": 5, "preis": "3,10"},
                                "grundreinigung": {"saetze": {"einzel": "41"}}})
    s = rk.saetze()                                                    # ohne eigene Datei: aus 4.16 übernommen
    assert s["wasserhygiene"]["preis"] == "3.10" and s["grundreinigung"]["saetze"]["einzel"] == "41.00"
    rk.saetze_setzen({"sonder": {"standard": "19,90", "je_kategorie": {"sanitaer": "33"}}, "nur_bestaetigt": False})
    s = rk.saetze()
    assert s["sonder"]["standard"] == "19.90" and s["sonder"]["je_kategorie"]["sanitaer"] == "33.00"
    assert s["nur_bestaetigt"] is False and s["wasserhygiene"]["preis"] == "3.10"
    assert ir.einstellungen()[0]["preis"] == "3.10"                    # das Internat rechnet mit denselben Sätzen
    with pytest.raises(ValueError):
        rk.saetze_setzen({"sonder": {"standard": "abc"}})
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "vorgesetzt")
    with pytest.raises(ValueError):
        rk.saetze_setzen({"nur_bestaetigt": True})


def test_excel(tmp_path):
    import openpyxl

    a = rk.rechnen("2027-03", ["GS"], {"GS": _plan()}, _voll(), _sz(), HEUTE, jetzt=JETZT)
    p = tmp_path / "k.xlsx"
    rk.excel(p, a)
    wb = openpyxl.load_workbook(p)
    zeilen = list(wb["Übersicht"].values)
    assert any(z[0] == "= Gesamt" and abs(z[1] - 1431.56) < 0.001 for z in zeilen)
    pos = list(wb["Positionen"].values)
    assert len(pos) == len(a.zeilen) + 1 and any(z[4] == "M-0001" for z in pos)


def test_monate_zurueck():
    m = ra.monate_zurueck(date(2027, 1, 5), 3)
    assert m == ["2026-11", "2026-12", "2027-01", "2027-02"]


# ---- Gästegruppe in der Anreiseliste -----------------------------------------------------------------------------------

def test_gaestegruppe_in_den_anreisen_und_auf_der_liste(monkeypatch, tmp_path):
    from belegung import aenderungen
    from belegung import zimmerplan as zp
    from modern import anreisen_kern as ank
    from modern import gruppen_kern as gg
    from modern import kern, standort_kern

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    standort_kern.waehlen("GS", merken_=False)
    von, bis = date(2027, 5, 3), date(2027, 5, 7)
    gg.anlegen("Chor Süd", von, bis, 4)
    g = gg.laden()[0]
    st = zp.laden()
    tage = {a.tag: a for a in kern.anreisen(st, date(2027, 5, 1))}
    assert von in tage and "Gästegruppe Chor Süd" in tage[von].titel
    assert tage[von].personen == 4 and tage[von].zugeteilt == 4
    html = ank.anreise_druck(st, von.isoformat(), "anreise", tage[von].titel)
    assert html.count("Name folgt") == 4 and "Gästegruppe Chor Süd" in html
    # zwei Namen eingetragen: die stehen als Personen in der Anreise, zwei Plätze bleiben „Name folgt“
    gg.namen_uebernehmen(g.id, gg.namen_parsen("Sängerin, Ida; w\nSänger, Tom; m"))
    st = zp.laden()
    a = next(a for a in kern.anreisen(st, date(2027, 5, 1)) if a.tag == von)
    assert a.personen == 4 and a.zugeteilt == 4
    html = ank.anreise_druck(st, von.isoformat(), "anreise", a.titel)
    assert html.count("Name folgt") == 2 and "Sängerin, Ida" in html and "Sänger, Tom" in html
    assert "Name folgt" in ank.anreise_druck(st, von.isoformat(), "schluessel", a.titel)
    aenderungen.verlauf_leeren()


def test_gruppen_anreisen_rein():
    from modern import gruppen_kern as gg
    from modern import kern

    g = gg.Gruppe("g1", "Seminar", date(2027, 6, 1), date(2027, 6, 3), 3,
                  plaetze=[gg.Platz(1, "Z1", "s1", "A, B"), gg.Platz(2, "Z2"), gg.Platz(3, "Z3")])
    alt = gg.Gruppe("g0", "Vorbei", date(2027, 1, 1), date(2027, 1, 3), 2, plaetze=[gg.Platz(1, "Z1")])
    vorhanden = [kern.Anreise("2027-06-01", date(2027, 6, 1), "Gast", 1, 1)]
    erg = kern.gruppen_anreisen(vorhanden, date(2027, 5, 1), [g, alt])
    assert len(erg) == 1 and erg[0].personen == 3 and erg[0].zugeteilt == 3
    assert erg[0].titel == "Gast, Gästegruppe Seminar"
    erg = kern.gruppen_anreisen([], date(2027, 5, 1), [g])
    assert erg[0].kennung == "2027-06-01" and erg[0].personen == 2 and erg[0].titel == "Gästegruppe Seminar"

