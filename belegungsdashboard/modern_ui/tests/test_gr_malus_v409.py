"""4.9: Gebäudereinigung – Malus-Katalog, Malus-Vorschlag mit Prüfung/Freigabe durch Vorgesetzte (alle
Statuswechsel), Vier-Augen-Prinzip, Abrechnung im Monat der Freigabe, Übernahme alter Malus-Fälle, Auswertung und
Excel. Erfundene Daten."""

from datetime import datetime, timedelta
from decimal import Decimal

import openpyxl
import pytest

from modern import gebaeudereinigung_kern as gr
from modern import gr_malus as gm

MO = datetime(2026, 12, 14, 10, 0)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    return tmp_path


def _raumbuch():
    gr._schreiben(gr.RAUMBUCH, {"raumgruppen": {"SA": {"code": "SA", "bezeichnung": "Sanitär"}},
                                "raeume": [{"id": "GS|Haus 9|001", "standort": "GS", "gebaeude": "Haus 9",
                                            "raumgruppe": "SA", "raum_nr": "001", "bezeichnung": "WC",
                                            "flaeche": 20, "lkz_uhr": 100, "tage_jahr": 250, "status": "aktiv"}],
                                "praefixe": {"Goslar": "GS"}})
    return "GS|Haus 9|001"


def _m(mid: str) -> dict:
    return next(m for m in gr.vorgaenge()["malus"] if m["id"] == mid)


# ---- rein ------------------------------------------------------------------------------------------------------------

def test_katalog_pruefen():
    k = gm.katalog_norm([{"code": " san ", "text": "Sanitär", "kategorie": "Hygiene", "art": "fix", "wert": "25"},
                         {"code": "", "text": ""},                                     # leere Zeile
                         {"code": "q", "text": "Qualität", "art": "prozent", "wert": "7.5"}])
    assert [x["code"] for x in k] == ["SAN", "Q"] and k[0]["wert"] == "25.00" and k[1]["wert"] == "7.5"
    for falsch in ([{"code": "A", "text": "x", "art": "fix", "wert": "1"}, {"code": "a", "text": "y", "art": "fix",
                                                                            "wert": "1"}],
                   [{"code": "A", "text": "", "art": "fix", "wert": "1"}],
                   [{"code": "A", "text": "x", "art": "prozent", "wert": "120"}],
                   [{"code": "A", "text": "x", "art": "anders", "wert": "1"}], []):
        with pytest.raises(ValueError):
            gm.katalog_norm(falsch)


def test_berechnen_und_standard_code():
    e = dict(gr.STANDARD)
    raum = {"flaeche": 20, "lkz_uhr": 100, "tage_jahr": 250}
    assert gm.berechnen({"art": "fix", "wert": "25.00"}, None, e)[0] == "25.00"
    betrag, b = gm.berechnen({"art": "prozent", "wert": "10"}, raum, e)
    assert betrag == "0.60" and b["kosten_pro_reinigung"] == "6.00"                # 20 ÷ 100 × 30 € × 10 %
    assert gm.berechnen({"art": "prozent", "wert": "10"}, None, e)[0] == "0.00"
    assert gm.standard_code({"quelle": "frist", "stufe": "kritisch"}) == "HYG"
    assert gm.standard_code({"quelle": "abnahme", "stufe": "mittel"}) == "FRIST"
    assert gm.standard_code({"quelle": "", "art": "unterhalt"}) == "UNT"
    assert gm.standard_code({"quelle": "", "art": "mangel"}) == "QUAL"


# ---- Statuswechsel ---------------------------------------------------------------------------------------------------

def test_automatisch_vorschlag_dann_freigabe(ordner):
    raum = _raumbuch()
    gr.ticket_anlegen("GS", raum, "WC verstopft", "kritisch", jetzt=MO)              # 4 h Notfallzeit → 14:00
    gr.eskalieren(MO + timedelta(hours=4, minutes=1))                                 # → Reklamation, Nachfrist 2 h
    n = gr.eskalieren(MO + timedelta(hours=6, minutes=2))                             # → abgelaufen + Vorschlag
    assert n["abgelaufen"] == 1 and n["vorschlaege"] == 1 and n["malus"] == 0
    m = gr.vorgaenge()["malus"][0]
    assert (m["id"], m["status"], m["code"], m["betrag"], m["quelle"]) == ("M-0001", "zu_pruefen", "HYG", "50.00",
                                                                             "eskalation")
    assert m["reklamation"] == "R-0001" and m["ticket"] == "T-0001" and m["leistungsmonat"] == "2026-12"
    assert gr.eskalieren(MO + timedelta(days=1))["vorschlaege"] == 0                  # nur einmal
    assert gr.kennzahlen(["GS"], MO)["malus_zu_pruefen"] == 1
    # noch nicht in der Abrechnung
    assert gr.abrechnung(2026, 12, ["GS"])["summe"]["malus"] == Decimal("0.00")
    # Betrag ändern ohne Begründung → abgelehnt
    with pytest.raises(ValueError, match="begründen"):
        gm.pruefen("M-0001", True, "", "40", jetzt=MO + timedelta(days=1))
    assert "freigegeben – 40,00 €" in gm.pruefen("M-0001", True, "Teilweise erledigt", "40,00",
                                                 jetzt=datetime(2027, 1, 4, 9, 0))
    m = _m("M-0001")
    assert m["status"] == "freigegeben" and m["abrechnungsmonat"] == "2027-01" and m["berechnung"]["angepasst_von"] == "50.00"
    r = gr.vorgaenge()["reklamationen"][0]
    assert r["status"] == "malus" and r["malus_betrag"] == "40.00"
    # zählt im Monat der Freigabe, nicht im Leistungsmonat
    assert gr.abrechnung(2026, 12, ["GS"])["summe"]["malus"] == Decimal("0.00")
    ab = gr.abrechnung(2027, 1, ["GS"])
    assert ab["summe"]["malus"] == Decimal("40.00") and ab["malus"][0]["id"] == "M-0001"
    with pytest.raises(ValueError, match="schon freigegeben"):
        gm.pruefen("M-0001", False, "doch nicht")
    with pytest.raises(ValueError, match="Malus aufheben"):
        gr.reklamation_abschliessen("R-0001", "erfuellt")
    # aufheben nur im laufenden Abrechnungsmonat
    with pytest.raises(ValueError, match="abgeschlossen"):
        gm.aufheben("M-0001", "Firma hat nachgewiesen", jetzt=datetime(2027, 2, 1, 9, 0))
    gm.aufheben("M-0001", "Firma hat nachgewiesen", jetzt=datetime(2027, 1, 20, 9, 0))
    assert _m("M-0001")["status"] == "verworfen" and gr.abrechnung(2027, 1, ["GS"])["summe"]["malus"] == 0
    assert gr.vorgaenge()["reklamationen"][0]["status"] == "abgelaufen"


def test_verwerfen_und_vier_augen(ordner, monkeypatch):
    raum = _raumbuch()
    assert "M-0001 vorgeschlagen" in gm.vorschlagen("GS", raum, "SAN", "WC am 14.12. nicht gereinigt", jetzt=MO)
    with pytest.raises(ValueError, match="begründen"):
        gm.vorschlagen("GS", raum, "SAN", "x")
    with pytest.raises(ValueError, match="gibt es nicht"):
        gm.vorschlagen("GS", raum, "GIBTSNICHT", "Begründung lang genug")
    with pytest.raises(ValueError, match="verworfen wird"):
        gm.pruefen("M-0001", False, "")
    gm.pruefen("M-0001", False, "Firma war nicht beauftragt", jetzt=MO)
    assert _m("M-0001")["status"] == "verworfen"
    # Vier-Augen: wer vorschlägt, gibt nicht selbst frei
    gr.einstellungen_speichern({"malus_vier_augen": True})
    monkeypatch.setattr(gr, "_wer", lambda: "Fr. Muster")
    gm.vorschlagen("GS", raum, "MAT", "Seife leer im WC 001", jetzt=MO)
    with pytest.raises(ValueError, match="Vier-Augen"):
        gm.pruefen("M-0002", True)
    monkeypatch.setattr(gr, "_wer", lambda: "Hr. Beispiel")
    gm.pruefen("M-0002", True, jetzt=MO)
    m = _m("M-0002")
    assert m["status"] == "freigegeben" and m["geprueft_von"] == "Hr. Beispiel" and m["betrag"] == "10.00"
    # ausgeschalteter Katalog-Eintrag
    kat = gm.katalog()
    kat[0]["aktiv"] = False
    gr.einstellungen_speichern({"malus_katalog": kat})
    with pytest.raises(ValueError, match="ausgeschaltet"):
        gm.vorschlagen("GS", raum, kat[0]["code"], "Begründung lang genug")


def test_vorschlag_zu_reklamation_und_abschluss(ordner):
    raum = _raumbuch()
    gr.reklamation_anlegen("GS", raum, "Spiegel verschmiert", 24, jetzt=MO)
    gm.vorschlagen("GS", "", "QUAL", "Mangel nicht behoben", reklamation="R-0001", jetzt=MO)
    assert _m("M-0001")["raum"] == raum and _m("M-0001")["betrag"] == "0.60"
    with pytest.raises(ValueError, match="schon einen Malus"):
        gm.vorschlagen("GS", "", "QUAL", "noch einer dazu", reklamation="R-0001")
    gr.reklamation_abschliessen("R-0001", "erfuellt", MO + timedelta(hours=2))      # offener Vorschlag entfällt mit
    assert _m("M-0001")["status"] == "verworfen" and "erfüllt" in _m("M-0001")["pruef_grund"]
    # ohne Raum und Prozent: 0 € → Freigabe nur mit Betrag
    gm.vorschlagen("GS", "", "FRIST", "Frist mehrfach überschritten", jetzt=MO)
    with pytest.raises(ValueError, match="über 0"):
        gm.pruefen("M-0002", True)
    gm.pruefen("M-0002", True, "pauschal laut Vertrag", "15", jetzt=MO)
    assert _m("M-0002")["betrag"] == "15.00"


def test_verwarnstufe_von_hand(ordner):
    raum = _raumbuch()
    gr.einstellungen_speichern({"verwarnstufe": True})
    gr.reklamation_anlegen("GS", raum, "Boden klebt", 24, jetzt=MO)
    n = gr.eskalieren(MO + timedelta(hours=25))
    assert n["verwarnt"] == 1 and n["vorschlaege"] == 0
    n = gr.eskalieren(MO + timedelta(hours=50))                                       # Nachfrist 24 h vorbei
    assert n["abgelaufen"] == 1 and n["vorschlaege"] == 1
    assert gr.vorgaenge()["reklamationen"][0]["status"] == "abgelaufen"


def test_alte_malus_faelle_uebernehmen(ordner):
    v = gr.vorgaenge()
    v["reklamationen"].append({"id": "R-0001", "standort": "GS", "raum": "", "art": "mangel", "ticket": "",
                               "anzahl": 1, "leistungsdatum": "", "abzug": "", "beschreibung": "alt", "frist": 24,
                               "frist_ablauf": "2026-11-01T09:00:00", "nachfrist_ablauf": "2026-11-02T09:00:00",
                               "status": "malus", "verwarnt_am": "", "malus_am": "2026-11-02T09:00:00",
                               "erledigt_am": "", "erledigt_von": "", "snapshot": {}, "malus_betrag": "3.20",
                               "erstellt": "2026-10-31T09:00:00", "von": "x", "nachrichten": []})
    v["zaehler"]["R"] = 1
    gr._schreiben(gr.VORGAENGE, v)
    assert gr.abrechnung(2026, 11, ["GS"])["summe"]["malus"] == Decimal("3.20")       # vor der Übernahme
    assert gr.eskalieren(MO)["migriert"] == 1
    m = gr.vorgaenge()["malus"][0]
    assert (m["status"], m["quelle"], m["abrechnungsmonat"], m["betrag"]) == ("freigegeben", "migriert", "2026-11",
                                                                              "3.20")
    assert gr.abrechnung(2026, 11, ["GS"])["summe"]["malus"] == Decimal("3.20")       # gleich – nicht doppelt
    assert gr.eskalieren(MO)["migriert"] == 0


def test_auswertung_und_excel(ordner, tmp_path):
    raum = _raumbuch()
    gm.vorschlagen("GS", raum, "SAN", "WC nicht gereinigt", jetzt=MO)
    gm.vorschlagen("GS", raum, "MAT", "Papier leer", jetzt=MO)
    gm.vorschlagen("GS", raum, "MAT", "Seife leer", jetzt=MO)
    gm.pruefen("M-0001", True, jetzt=MO)
    gm.pruefen("M-0002", True, jetzt=MO)
    gm.pruefen("M-0003", False, "doppelt gemeldet", jetzt=MO)
    gr.ticket_anlegen("GS", raum, "Glas", "hoch", jetzt=MO)
    gr.ticket_status("T-0001", "in_bearbeitung", MO + timedelta(hours=1))
    gr.ticket_status("T-0001", "erledigt", MO + timedelta(hours=5))
    aw = gm.auswertung("2026-11", "2026-12", ["GS"])
    assert aw["anzahl"] == 2 and aw["summe"] == Decimal("35.00") and aw["verworfen"] == 1
    assert aw["je_monat"]["2026-12|GS"] == Decimal("35.00") and aw["je_monat"]["2026-11|GS"] == 0
    assert aw["je_kategorie"] == {"Hygiene": (1, Decimal("25.00")), "Material": (1, Decimal("10.00"))}
    assert aw["je_raumgruppe"] == {"Sanitär": (2, Decimal("35.00"))}
    assert (aw["tickets"], aw["reaktion_h"], aw["erledigung_h"]) == (1, 1.0, 5.0)
    p = tmp_path / "a.xlsx"
    gm.excel(p, aw)
    wb = openpyxl.load_workbook(p)
    assert wb.sheetnames == ["Übersicht", "Je Monat", "Kategorien", "Raumgruppen", "Einzelfälle"]
    assert wb["Einzelfälle"].max_row == 3 and wb["Je Monat"]["B3"].value == 35.0


def test_rechte_attribute():
    from modern import rechte_kern as rk

    assert rk.recht_fuer(gm.pruefen) == "gr_vorgesetzt" and rk.recht_fuer(gm.aufheben) == "gr_vorgesetzt"
    assert rk.recht_fuer(gm.vorschlagen) == "gr_nutzer"
