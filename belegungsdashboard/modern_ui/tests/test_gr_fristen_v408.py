"""4.8: Gebäudereinigung – Fristen (SLA) in Service-/Notfallzeit mit Wochenenden und Feiertagen, Abnahme,
automatische Reklamation bei Fristablauf, Nachfrist → „abgelaufen“ (kein Malus ohne Prüfung). Erfundene Daten."""

from datetime import date, datetime, timedelta

import pytest

from modern import gebaeudereinigung_kern as gr
from modern import gr_fristen as gf

SERVICE = gf.STANDARD_KALENDER["service"]
NOTFALL = gf.STANDARD_KALENDER["notfall"]
FR = datetime(2026, 12, 11, 17, 0)          # Freitag
MO = datetime(2026, 12, 14, 10, 0)          # Montag


# ---- reine Rechnung ---------------------------------------------------------------------------------------------------

def test_dauer_lesen():
    assert gf.dauer("4 h") == (4.0, "h") and gf.dauer("2WT") == (2.0, "wt") and gf.dauer("2,5 Stunden") == (2.5, "h")
    assert gf.dauer_text("3 werktage") == "3 WT" and gf.dauer_text("1.5h") == "1,5 h"
    for falsch in ("", "0 h", "-1 h", "vier", "61 WT"):
        with pytest.raises(ValueError):
            gf.dauer(falsch)


def test_service_pausiert_am_wochenende():
    assert gf.ende(MO, (4, "h"), SERVICE) == datetime(2026, 12, 14, 14, 0)
    assert gf.ende(FR, (8, "h"), SERVICE) == datetime(2026, 12, 14, 13, 0)      # 1 h Fr, 7 h Mo
    assert gf.ende(FR, (2, "wt"), SERVICE) == datetime(2026, 12, 15, 17, 0)     # 1 + 12 + 11 h → Di 17:00
    sa = datetime(2026, 12, 12, 11, 0)                                           # Meldung am Samstag
    assert gf.ende(sa, (1, "wt"), SERVICE) == datetime(2026, 12, 14, 18, 0)     # Uhr startet Mo 06:00
    nachts = datetime(2026, 12, 14, 3, 0)
    assert gf.ende(nachts, (2, "h"), SERVICE) == datetime(2026, 12, 14, 8, 0)


def test_notfall_laeuft_auch_am_wochenende():
    sa = datetime(2026, 12, 12, 10, 0)
    assert gf.ende(sa, (4, "h"), NOTFALL) == datetime(2026, 12, 12, 14, 0)      # am selben Tag
    abends = datetime(2026, 12, 13, 19, 0)                                       # So 19:00 → 1 h + 3 h → Mo 10:00
    assert gf.ende(abends, (4, "h"), NOTFALL) == datetime(2026, 12, 14, 10, 0)
    assert gf.ende(datetime(2026, 12, 12, 22, 0), (4, "h"), NOTFALL) == datetime(2026, 12, 13, 11, 0)


def test_feiertage():
    heiligabend = datetime(2026, 12, 23, 17, 0)                                  # Mi; 25./26.12. Fr/Sa frei
    frei = gf.feiertage_um(heiligabend, "NI")
    assert date(2026, 12, 25) in frei and date(2026, 12, 26) in frei
    # 1 h Mi, 12 h Do (24.12. ist kein gesetzlicher Feiertag), 11 h Mo 28.12.
    assert gf.ende(heiligabend, (2, "wt"), SERVICE, frei) == datetime(2026, 12, 28, 17, 0)
    # Notfall zählt Feiertage mit
    assert gf.ende(datetime(2026, 12, 25, 8, 0), (4, "h"), NOTFALL, frei) == datetime(2026, 12, 25, 12, 0)


def test_verstrichen_zaehlt_nur_kalenderzeit():
    assert gf.verstrichen(FR, datetime(2026, 12, 14, 8, 0), SERVICE) == 3.0     # 1 h Fr + 2 h Mo
    assert gf.verstrichen(MO, MO, SERVICE) == 0.0


def test_einstellungen_pruefen():
    fr, kal, land = gf.einstellungen({})
    assert fr["kritisch"] == {"reaktion": "1 h", "erledigung": "4 h", "nachfrist": "2 h", "kalender": "notfall"}
    assert kal["service"]["tage"] == [0, 1, 2, 3, 4] and land == "NI"
    with pytest.raises(ValueError, match="Reaktion"):
        gf.fristen_norm({"hoch": {"reaktion": "10 h", "erledigung": "8 h"}})
    with pytest.raises(ValueError):
        gf.kalender_norm({"tage": [], "von": "06:00", "bis": "18:00"}, SERVICE)
    with pytest.raises(ValueError):
        gf.kalender_norm({"tage": [0], "von": "18:00", "bis": "06:00"}, SERVICE)
    assert gf.kalender_norm({"tage": [0], "von": "0", "bis": "24:00"}, SERVICE)["bis"] == "24:00"
    assert gf.ende(datetime(2026, 12, 14, 22, 0), (4, "h"),
                   gf.kalender_norm({"tage": list(range(7)), "von": "0:00", "bis": "24:00"}, SERVICE)) == \
        datetime(2026, 12, 15, 2, 0)


def test_stufe_vorschlag():
    rg = {"SA": {"bezeichnung": "Sanitärbereich"}, "TZ": {"bezeichnung": "Teilnehmerzimmer"}}
    assert gf.stufe_vorschlag({"raumgruppe": "SA", "bezeichnung": "Raum 12"}, rg) == "kritisch"
    assert gf.stufe_vorschlag({"raumgruppe": "TZ", "bezeichnung": "WC Damen"}, rg) == "kritisch"
    assert gf.stufe_vorschlag({"raumgruppe": "TZ", "bezeichnung": "Zimmer"}, rg) == "mittel"
    assert gf.stufe_vorschlag(None) == "mittel"


# ---- mit Daten ------------------------------------------------------------------------------------------------------

@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    return tmp_path


def _t(tid: str) -> dict:
    return next(t for t in gr.vorgaenge()["tickets"] if t["id"] == tid)


def _r(rid: str) -> dict:
    return next(r for r in gr.vorgaenge()["reklamationen"] if r["id"] == rid)


def test_ticket_fristen_und_automatische_reklamation(ordner):
    assert "zu erledigen bis 12.12. 14:00" in gr.ticket_anlegen("GS", "", "WC verstopft", "kritisch", jetzt=
                                                                 datetime(2026, 12, 12, 10, 0))   # Samstag, Notfall
    gr.ticket_anlegen("GS", "", "Flur nass wischen", "mittel", jetzt=FR)
    t2 = _t("T-0002")
    assert t2["reaktion_bis"] == "2026-12-14T17:00:00" and t2["frist_bis"] == "2026-12-15T17:00:00"
    # Reaktion: in Bearbeitung setzt „angenommen“
    gr.ticket_status("T-0002", "in_bearbeitung", datetime(2026, 12, 14, 9, 0))
    assert _t("T-0002")["angenommen"] == "2026-12-14T09:00:00"
    # vor Ablauf: nichts
    assert gr.eskalieren(datetime(2026, 12, 12, 13, 59))["reklamiert"] == 0
    # Notfall abgelaufen → Reklamation, Ticket „reklamiert“, Nachfrist 2 h Notfallzeit
    n = gr.eskalieren(datetime(2026, 12, 12, 14, 1))
    assert n["reklamiert"] == 1
    r = _r("R-0001")
    assert (r["quelle"], r["art"], r["ticket"], r["status"]) == ("frist", "frist", "T-0001", "offen")
    assert r["frist_ablauf"] == "2026-12-12T16:01:00" and _t("T-0001")["status"] == "reklamiert"
    assert gr.eskalieren(datetime(2026, 12, 12, 14, 5))["reklamiert"] == 0               # nur einmal
    # Nachfrist abgelaufen → „abgelaufen“ – kein Malus ohne Prüfung
    n = gr.eskalieren(datetime(2026, 12, 12, 16, 2))
    assert n["abgelaufen"] == 1 and n["malus"] == 0
    assert _r("R-0001")["status"] == "abgelaufen" and not _r("R-0001")["malus_betrag"]
    # T-0002 (Dienstag 17:00) läuft weiter
    assert gr.eskalieren(datetime(2026, 12, 15, 17, 0))["reklamiert"] == 0
    assert gr.eskalieren(datetime(2026, 12, 15, 17, 1))["reklamiert"] == 1
    assert gr.eskalieren(datetime(2026, 12, 15, 17, 1, 30))["abgelaufen"] == 0
    k = gr.kennzahlen(["GS"], datetime(2026, 12, 15, 17, 2))
    assert k["tickets_reklamiert"] == 2 and k["rek_abgelaufen"] == 1


def test_rechtzeitig_nachgeholt_erfuellt(ordner):
    gr.ticket_anlegen("GS", "", "Glas innen", "hoch", jetzt=MO)                           # 8 h → Mo 18:00
    gr.eskalieren(datetime(2026, 12, 14, 18, 1))
    gr.ticket_status("T-0001", "erledigt", datetime(2026, 12, 15, 7, 0))                 # Nachfrist 4 h → Di 09:01
    assert _r("R-0001")["status"] == "erfuellt" and _t("T-0001")["status"] == "erledigt"


def test_abnahme_nachbesserung(ordner):
    gr.ticket_anlegen("GS", "", "Teppich shampoonieren", "niedrig", jetzt=MO, termin=date(2026, 12, 17))
    assert _t("T-0001")["frist_bis"] == "2026-12-17T18:00:00" and _t("T-0001")["termin"] == "2026-12-17"
    with pytest.raises(ValueError, match="erledigtes"):
        gr.ticket_abnahme("T-0001", True)
    gr.ticket_status("T-0001", "erledigt", datetime(2026, 12, 16, 12, 0))
    with pytest.raises(ValueError, match="nachgebessert"):
        gr.ticket_abnahme("T-0001", False, "")
    txt = gr.ticket_abnahme("T-0001", False, "Flecken vor Fenster noch da", datetime(2026, 12, 16, 15, 0))
    assert "Reklamation R-0001" in txt
    t, r = _t("T-0001"), _r("R-0001")
    assert t["status"] == "reklamiert" and t["abnahme"] == "nachbesserung" and r["quelle"] == "abnahme"
    assert r["frist_ablauf"] == "2026-12-18T15:00:00"                                    # 2 WT ab Mi 15:00
    # Frist des Tickets liegt in der Vergangenheit – trotzdem keine zweite (Frist-)Reklamation
    gr.ticket_status("T-0001", "in_bearbeitung", datetime(2026, 12, 18, 9, 0))
    assert gr.eskalieren(datetime(2026, 12, 18, 10, 0))["reklamiert"] == 0
    gr.ticket_status("T-0001", "erledigt", datetime(2026, 12, 18, 11, 0))
    assert _t("T-0001")["abnahme"] == ""                                                 # neue Abnahme nötig
    gr.ticket_abnahme("T-0001", True, jetzt=datetime(2026, 12, 18, 12, 0))
    assert _r("R-0001")["status"] == "erfuellt" and _t("T-0001")["abnahme"] == "ok"
    with pytest.raises(ValueError, match="schon abgenommen"):
        gr.ticket_abnahme("T-0001", True)


def test_alte_tickets_nicht_rueckwirkend(ordner):
    v = {"tickets": [{"id": "T-0001", "standort": "GS", "raum": "", "beschreibung": "alt", "dringlichkeit": "kritisch",
                      "status": "offen", "preis": "", "erstellt": "2026-01-05T08:00:00", "von": "x", "erledigt": "",
                      "archiviert": "", "nachrichten": []}], "reklamationen": [], "zaehler": {"T": 1, "R": 0}}
    gr._schreiben(gr.VORGAENGE, v)
    n = gr.eskalieren(MO)
    assert n["fristen"] == 1 and n["reklamiert"] == 0
    t = _t("T-0001")
    assert t["frist_ab_einfuehrung"] and t["frist_bis"] == "2026-12-14T14:00:00"


def test_frist_verlegen_und_einstellungen(ordner):
    gr.ticket_anlegen("GS", "", "Fenster", "mittel", jetzt=MO)
    with pytest.raises(ValueError, match="Grund"):
        gr.ticket_frist_setzen("T-0001", datetime(2026, 12, 22, 12, 0), "")
    gr.ticket_frist_setzen("T-0001", datetime(2026, 12, 22, 12, 0), "Termin mit Firma")
    assert _t("T-0001")["frist_bis"] == "2026-12-22T12:00:00"
    assert gr.eskalieren(datetime(2026, 12, 21, 9, 0))["reklamiert"] == 0
    assert gr.ticket_frist_setzen.recht == "gr_vorgesetzt"
    gr.einstellungen_speichern({"fristen": {"mittel": {"erledigung": "1 WT"}},
                                "kalender": {"service": {"tage": [0, 1, 2, 3, 4, 5], "von": "07:00", "bis": "17:00"}},
                                "bundesland": "BY"})
    fr, kal, land = gf.einstellungen(gr.einstellungen())
    assert fr["mittel"]["erledigung"] == "1 WT" and fr["hoch"]["erledigung"] == "8 h"
    assert kal["service"]["tage"] == [0, 1, 2, 3, 4, 5] and land == "BY"
    gr.ticket_anlegen("GS", "", "Sa-Ticket", "mittel", jetzt=datetime(2026, 12, 19, 8, 0))   # Samstag jetzt Servicetag
    assert _t("T-0002")["frist_bis"] == "2026-12-21T08:00:00"                          # 9 h Sa + 1 h Mo
    with pytest.raises(ValueError):
        gr.einstellungen_speichern({"fristen": {"mittel": {"erledigung": "x"}}})
    with pytest.raises(ValueError):
        gr.einstellungen_speichern({"bundesland": "XX"})


def test_archiv_wartet_auf_nachbesserung(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO)
    gr.ticket_status("T-0001", "erledigt", datetime(2026, 12, 14, 12, 0))
    assert gr.kennzahlen(["GS"], datetime(2026, 12, 14, 13, 0))["abnahme_offen"] == 1
    assert gr.eskalieren(MO + timedelta(days=40))["archiviert"] == 1
