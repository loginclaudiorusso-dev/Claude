"""1.95: Gebäudereinigung (gesamt) als eigenes Programm in INNternat – Rechenregeln wie in der Web-App
„Reinigungsmanagement“, Raumbuch-Import aus einer (erfundenen) Kalkulationsmappe, Tickets, Reklamationen mit
Verwarnung/Malus, Abrechnung. Keine echten Daten."""

from datetime import date, datetime, timedelta
from decimal import Decimal

import openpyxl
import pytest

from modern import gebaeudereinigung_kern as gr

J = datetime(2026, 12, 2, 9, 0)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    return tmp_path


def _mappe(pfad, extra_zeile=None):
    wb = openpyxl.Workbook()
    rg = wb.active
    rg.title = "Raumgruppen_Bezeichnungen"
    rg.append([]), rg.append([])
    rg.append([None, 1, "TZ", "Teilnehmerzimmer", "1x wöchentlich", 45])
    rg.append([None, 2, "BU", "Büro", "2x wöchentlich", 100])
    for name, geb, zeilen in (("Goslar Haus 9 R", "Goslar Haus 9", [("001", "Zimmer", "TZ", 20, 100, 45, None),
                                                                     ("002", "Büro", "BU", 15, 150, 100, 32)]),
                              ("Bad Pyrmont Gebäude Z R", "Bad Pyrmont Gebäude Z", [("101", "Zimmer", "TZ", 10, 200, 45, None)]),
                              ("Testort Halle R", "Testort Halle", [("1", "Halle", "TZ", 50, 100, 12, None)]),
                              ("Raumliste Gesamt R", "egal", [("9", "nie", "TZ", 1, 1, 1, None)])):
        ws = wb.create_sheet(name)
        for _ in range(4):
            ws.append([])
        for nr, bez, code, fl, lkz, tage, svs in zeilen:
            ws.append([None, "HH1", geb, "A", "EG", nr, bez, code, None, None, "PVC", fl, None, None,
                       "1x wöchentlich", tage, lkz, 80, svs])
        ws.append([None, None, None, None, None, None, "Summe", None, None, None, None, 999])       # Summenzeile
    wb.save(pfad)


def test_rechenregeln_wie_in_der_web_app():
    # Fläche 20 m², LKZ 100 m²/h, 30 €/h → 6,00 € je Reinigung; 45 Tage/Jahr → 270 € jährlich, 22,50 € monatlich
    assert gr.r2(gr.kosten_pro_reinigung(20, 100, 30)) == Decimal("6.00")
    assert gr.kosten_pro_reinigung(20, 0, 30) == 0 and gr.kosten_pro_reinigung(20, None, 30) == 0
    assert gr.r2(gr.kosten_basis(20, 100, 30, 45, "jaehrlich")) == Decimal("270.00")
    assert gr.r2(gr.kosten_basis(20, 100, 30, 45, "monatlich")) == Decimal("22.50")
    assert gr.malus_betrag(20, 100, 30, 45, "pro_reinigung", 10) == Decimal("0.60")
    assert gr.malus_betrag(23.57, 140, 29.84, 45, "pro_reinigung", 10) == Decimal("0.50")      # 0,5024 → 0,50
    assert gr.lkz_von({"nur_muell": True, "lkz_uhr": 100, "lkz_muell": 400}) == 400
    assert gr.eur(Decimal("1234.5")) == "1.234,50 €"
    assert gr.standort_von("Bad Pyrmont Gebäude A", gr.PRAEFIXE) == "BP" and gr.standort_von("X", gr.PRAEFIXE) is None


def test_import_turnus_status(ordner):
    p = ordner / "mappe.xlsx"
    _mappe(p)
    t = gr.raumbuch_importieren(p, date(2026, 12, 1))
    assert "3 neu" in t and "Testort Halle (1)" in t
    rb = gr.raumbuch()
    assert [r["raum_nr"] for r in rb["raeume"]] == ["101", "001", "002"] and set(rb["raumgruppen"]) == {"TZ", "BU"}
    r1 = next(r for r in rb["raeume"] if r["raum_nr"] == "001")
    assert r1["standort"] == "GS" and r1["status"] == "aktiv" and r1["tage_jahr"] == 45
    # Turnus pflegen – bleibt beim erneuten Import erhalten
    with pytest.raises(ValueError, match="genau 2"):
        gr.turnus_setzen([r1["id"]], "woechentlich", 2, ["MO"], "", 90)
    assert "2x wöchentlich (Montag, Donnerstag)" in gr.turnus_setzen([r1["id"]], "woechentlich", 2, ["DO", "MO"], "", 90)
    gr.raum_status(r1["id"], "temp_inaktiv", date(2026, 12, 24))
    gr.praefix_setzen("Testort", "WE")
    assert "1 neu, 3 aktualisiert" in gr.raumbuch_importieren(p)
    r1 = next(r for r in gr.raumbuch()["raeume"] if r["raum_nr"] == "001")
    assert r1["intervall"].startswith("2x") and r1["tage_jahr"] == 90 and r1["status"] == "temp_inaktiv"
    assert r1["inaktiv_bis"] == "2026-12-24"
    k = gr.kosten_uebersicht(["GS"])
    assert k["zeilen"][0]["raeume"] == 1                         # 001 inaktiv, nur 002 zählt
    assert k["zeilen"][0]["monat"] == gr.r2(gr.kosten_basis(15, 150, 32, 100, "monatlich"))      # eigener Satz 32 €/h
    assert len(gr.raeume_filtern(gr.raumbuch()["raeume"], {"GS"}, suche="büro")) == 1


def test_tickets_reklamationen_eskalation_abrechnung(ordner):
    p = ordner / "mappe.xlsx"
    _mappe(p)
    gr.raumbuch_importieren(p)
    raum = next(r for r in gr.raumbuch()["raeume"] if r["raum_nr"] == "001")
    assert "T-0001" in gr.ticket_anlegen("GS", raum["id"], "Fenster Sonderreinigung", "hoch", "120,50", J)
    gr.ticket_anlegen("GS", "", "Teppich", "mittel", "", J)
    with pytest.raises(ValueError):
        gr.ticket_anlegen("GS", "", "x")
    gr.ticket_status("T-0001", "erledigt", J + timedelta(hours=5))
    # Reklamationen
    gr.reklamation_anlegen("GS", raum["id"], "Staub auf Fensterbank", 24, jetzt=J)
    gr.reklamation_anlegen("GS", raum["id"], "Reinigung ausgefallen", 48, "unterhalt", anzahl=2,
                           leistungsdatum=date(2026, 12, 1), jetzt=J)
    gr.reklamation_anlegen("GS", raum["id"], "Fenster nicht gemacht", 24, "ticket", "T-0001", jetzt=J)
    with pytest.raises(ValueError, match="kein Preis"):
        gr.reklamation_anlegen("GS", raum["id"], "Teppich nicht", 24, "ticket", "T-0002", jetzt=J)
    rs = {r["id"]: r for r in gr.vorgaenge()["reklamationen"]}
    assert rs["R-0002"]["abzug"] == "12.00" and rs["R-0003"]["abzug"] == "120.50"      # 2 × 6,00 €; Ticketpreis
    einst = gr.einstellungen()
    assert einst["malus_malus"] == "10"
    # 4.9: Frist abgelaufen → „abgelaufen“ + Malus-Vorschlag (kein Malus ohne Freigabe durch Vorgesetzte)
    n = gr.eskalieren(J + timedelta(hours=23))
    assert {k: n[k] for k in ("verwarnt", "malus", "archiviert", "vorschlaege")} == \
        {"verwarnt": 0, "malus": 0, "archiviert": 0, "vorschlaege": 0}
    n = gr.eskalieren(J + timedelta(hours=25))
    assert n["abgelaufen"] == 2 and n["vorschlaege"] == 2 and n["malus"] == 0
    assert gr.eskalieren(J + timedelta(hours=26))["vorschlaege"] == 0                     # idempotent
    n = gr.eskalieren(J + timedelta(hours=50))
    assert n["vorschlaege"] == 1 and n["malus"] == 0
    from modern import gr_malus

    ms = {m["reklamation"]: m for m in gr.vorgaenge()["malus"]}
    assert ms["R-0001"]["status"] == "zu_pruefen" and ms["R-0001"]["betrag"] == "0.60"    # QUAL: 10 % je Reinigung
    assert ms["R-0001"]["berechnung"]["kosten_pro_reinigung"] == "6.00"
    gr_malus.pruefen(ms["R-0001"]["id"], True, jetzt=J + timedelta(hours=51))
    gr_malus.pruefen(ms["R-0003"]["id"], True, jetzt=J + timedelta(hours=51))
    rs = {r["id"]: r for r in gr.vorgaenge()["reklamationen"]}
    assert rs["R-0001"]["status"] == "malus" and rs["R-0001"]["malus_betrag"] == "0.60"
    gr.reklamation_abschliessen("R-0002", "erfuellt", J + timedelta(hours=51))          # Abzug entfällt
    assert {m["reklamation"]: m for m in gr.vorgaenge()["malus"]}["R-0002"]["status"] == "verworfen"
    with pytest.raises(ValueError):
        gr.reklamation_abschliessen("R-0002", "storniert")
    k = gr.kennzahlen(["GS"], J + timedelta(hours=51))
    assert k["rek_malus"] == 2 and k["tickets_offen"] == 1
    # Abrechnung Dezember: Turnus + Ticket 120,50 − Abzug Ticket 120,50 − Malus 2 × 0,60
    a = gr.abrechnung(2026, 12, ["GS"])
    z = a["zeilen"][0]
    assert z["tickets"] == Decimal("120.50") and z["abzuege"] == Decimal("120.50") and z["malus"] == Decimal("1.20")
    assert z["netto"] == z["turnus"] - Decimal("1.20")
    # Archiv nach 30 Tagen, Notiz
    assert gr.eskalieren(J + timedelta(days=31))["archiviert"] == 1
    gr.notiz("T-0002", "Termin mit Firma vereinbart", J)
    assert gr.vorgaenge()["tickets"][1]["nachrichten"][-1]["text"] == "Termin mit Firma vereinbart"


def test_einstellungen(ordner):
    assert gr.einstellungen()["svs"] == "30.00"
    gr.einstellungen_speichern({"svs": "31,5", "malus_malus": "12", "kosten_basis": "monatlich", "nachfrist_stunden": 48})
    e = gr.einstellungen()
    assert e["svs"] == "31.5" and e["malus_malus"] == "12" and e["kosten_basis"] == "monatlich"
    with pytest.raises(ValueError):
        gr.einstellungen_speichern({"malus_malus": "150"})
