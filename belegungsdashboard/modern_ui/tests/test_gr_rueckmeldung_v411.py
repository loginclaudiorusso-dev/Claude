"""4.11: Gebäudereinigung – Rückmeldung per Microsoft Forms (persönliche Links mit Prüfcode, Einlesen genau einmal,
erlaubte Statuswechsel, „Zu prüfen“), Mail-Benachrichtigung mit Verlauf (einmal senden, Wiederholung bei Fehler).
Erfundene Daten und Adressen."""

from datetime import datetime, timedelta

import openpyxl
import pytest

from modern import benutzer_kern as bk
from modern import gebaeudereinigung_kern as gr
from modern import gr_rueckmeldung as grm
from modern import gr_zugriff as gz

MO = datetime(2026, 12, 14, 10, 0)
LINK = "https://forms.office.com/Pages/ResponsePage.aspx?id=X&rabc=NR&rdef=CODE"
FIRMA = {"name": "Musterreinigung", "mail": "auftrag@musterreinigung.example", "art": "firma", "standorte": ["GS"]}
HAUSMEISTER = {"name": "Hr. Beispiel", "mail": "hausmeister@innternat.example", "art": "intern", "standorte": []}
KOPF = ["ID", "Startzeit", "Fertigstellungszeit", "E-Mail", "Name", "Ticket-Nr. (bitte nicht ändern)",
        "Code (bitte nicht ändern)", "Ihr Name", "Was möchten Sie melden?", "Termin", "Nachricht"]


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    grm.speichern({"link": LINK, "empfaenger": [FIRMA, HAUSMEISTER]})
    yield tmp_path
    bk.setzen(None)


def _rm():
    return grm.einstellung()


def _eid(name):
    return next(x["id"] for x in _rm()["empfaenger"] if x["name"] == name)


def _t(tid="T-0001"):
    return next(t for t in gr.vorgaenge()["tickets"] if t["id"] == tid)


def _zeile(i, nr, code_, aktion, text="", termin="", name="Frau Fiktiv", minuten=0):
    z = MO + timedelta(minutes=minuten)
    return [i, z, z, "anonymous", "", nr, code_, name, aktion, termin, text]


def _datei(p, zeilen):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(KOPF)
    for z in zeilen:
        ws.append(z)
    wb.save(p)
    return p


# ---- rein -------------------------------------------------------------------------------------------------------------

def test_link_und_empfaenger_pruefen():
    assert grm.link_pruefen(LINK.replace("=NR", "=nr")) == LINK
    for falsch in ("forms.office.com/x", "https://forms.office.com/x?a=NR"):
        with pytest.raises(ValueError):
            grm.link_pruefen(falsch)
    e = grm.empfaenger_norm([FIRMA, {"name": "", "mail": ""}])
    assert len(e) == 1 and e[0]["mail"] == FIRMA["mail"] and e[0]["id"]
    with pytest.raises(ValueError, match="gültige"):
        grm.empfaenger_norm([{"name": "x", "mail": "keine-adresse"}])
    with pytest.raises(ValueError, match="doppelt"):
        grm.empfaenger_norm([FIRMA, {**FIRMA, "name": "nochmal"}])
    assert grm.ticket_nr("t 12") == "T-0012" and grm.ticket_nr("T-0003") == "T-0003"
    assert grm.aktion_aus("Nicht möglich") == "nicht_moeglich" and grm.aktion_aus("Erledigt") == "erledigt"
    assert grm.aktion_aus("Terminvorschlag") == "termin" and grm.aktion_aus("Rückfrage") == "rueckfrage"


def test_persoenliche_codes(ordner):
    rm = _rm()
    f, h = _eid("Musterreinigung"), _eid("Hr. Beispiel")
    cf, ch = grm.code("T-0001", f, rm["geheim"]), grm.code("T-0001", h, rm["geheim"])
    assert cf != ch and cf != grm.code("T-0002", f, rm["geheim"])
    link = grm.persoenlicher_link(rm["link"], "T-0001", f, rm["geheim"])
    assert "rabc=T-0001" in link and f"rdef={cf}" in link
    assert grm.wer_hat_geantwortet("T-0001", cf.lower(), rm)["name"] == "Musterreinigung"
    assert grm.wer_hat_geantwortet("T-0002", cf, rm) is None                       # fremdes Ticket
    assert grm.wer_hat_geantwortet("T-0001", "XXXXX", rm) is None


def test_standard_empfaenger(ordner):
    e = gr.einstellungen()
    assert grm.empfaenger_pruefen(e, "GS", None) == [_eid("Musterreinigung")]     # Firma des Standorts
    assert grm.empfaenger_pruefen(e, "BP", None) == []
    assert grm.empfaenger_pruefen(e, "GS", [_eid("Hr. Beispiel"), "gibtsnicht"]) == [_eid("Hr. Beispiel")]


# ---- Einlesen und Verbuchen -------------------------------------------------------------------------------------------

def test_einlesen_statuswechsel_und_verlauf(ordner):
    gr.ticket_anlegen("GS", "", "Glas Eingang innen", "hoch", jetzt=MO, empfaenger=[_eid("Musterreinigung"),
                                                                                  _eid("Hr. Beispiel")])
    rm = _rm()
    cf = grm.code("T-0001", _eid("Musterreinigung"), rm["geheim"])
    ch = grm.code("T-0001", _eid("Hr. Beispiel"), rm["geheim"])
    p = _datei(ordner / "antworten.xlsx", [
        _zeile(1, "T-0001", cf, "Angenommen", "Kommen um 13 Uhr", minuten=5),
        _zeile(2, "T-0001", ch, "Rückfrage", "Welcher Eingang?", name="Hr. Beispiel", minuten=6),
        _zeile(3, "T-0001", "FALSCH", "Erledigt", minuten=7),                     # falscher Code → zu prüfen
        _zeile(4, "T-0099", cf, "Erledigt", minuten=8),                           # unbekanntes Ticket
        _zeile(5, "T-0001", cf, "Terminvorschlag", termin="16.12.2026", minuten=9),
        _zeile(6, "T-0001", cf, "Erledigt", "Fertig", minuten=60)])
    assert grm.einlesen(str(p), MO + timedelta(hours=2)) == (6, "")
    t = _t()
    assert t["status"] == "erledigt" and t["angenommen"] == "2026-12-14T10:05:00" and t["abnahme"] == ""
    formular = [n for n in t["nachrichten"] if n.get("kanal") == "formular"]
    assert [n["art"] for n in formular] == ["angenommen", "rueckfrage", "termin", "erledigt"]
    assert formular[0]["von"] == "Frau Fiktiv (Musterreinigung)" and formular[1]["von"] == "Hr. Beispiel"
    pr = gr.vorgaenge()["rm_pruefen"]
    assert [x["grund"][:14] for x in pr] == ["Code passt nic", "Ticket „T-0099", "Musterreinigun"]
    assert gr.kennzahlen(["GS"])["rm_zu_pruefen"] == 3
    # genau einmal
    assert grm.einlesen(str(p), MO + timedelta(hours=3)) == (0, "")
    assert len([n for n in _t()["nachrichten"] if n.get("kanal") == "formular"]) == 4
    # Formular-Antwort darf nicht abnehmen/stornieren: „Angenommen“ zu erledigtem Ticket → nur Hinweis
    p2 = _datei(ordner / "antworten2.xlsx", [_zeile(7, "T-0001", cf, "Angenommen", minuten=90)])
    grm.einlesen(str(p2), MO + timedelta(hours=3))
    assert _t()["status"] == "erledigt" and "Status erledigt" in gr.vorgaenge()["rm_pruefen"][-1]["grund"]
    # geprüft markieren – nur Vorgesetzte
    pid = gr.vorgaenge()["rm_pruefen"][0]["id"]
    bk.setzen(bk.Konto("n", "Nina Nutzer", "mitarbeiter", ["GS"], rechte=["operativ", "gr_nutzer"]))
    with pytest.raises(ValueError):
        grm.pruefen_erledigt(pid)
    bk.setzen(None)
    grm.pruefen_erledigt(pid)
    assert gr.kennzahlen(["GS"])["rm_zu_pruefen"] == 3


def test_falsche_datei(ordner):
    p = ordner / "falsch.xlsx"
    wb = openpyxl.Workbook()
    wb.active.append(["ID", "Startzeit", "Irgendwas"])
    wb.save(p)
    n, fehler = grm.einlesen(str(p))
    assert n == 0 and "Ticket-Nr." in fehler
    assert grm.einlesen(str(ordner / "gibtsnicht.xlsx"))[1].startswith("Antwortdatei nicht gefunden")


# ---- Mails ------------------------------------------------------------------------------------------------------------

def test_mailtext_mit_verlauf_und_link(ordner):
    gr.ticket_anlegen("GS", "", "WC 2. OG verstopft", "kritisch", jetzt=MO)
    gr.notiz("T-0001", "Bitte auch Waschbecken prüfen", MO + timedelta(minutes=3))
    [m] = grm.mails_faellig(gr.vorgaenge(), gr.einstellungen())
    assert m["an"] == FIRMA["mail"] and m["betreff"].startswith("[INNternat T-0001] WC 2. OG verstopft")
    assert "Hygiene-Notfall" in m["text"] and "Bitte auch Waschbecken prüfen" in m["text"]
    assert "rabc=T-0001" in m["text"] and "Bitte nicht direkt auf diese Mail antworten" in m["text"]


def test_mails_senden_einmal_und_wiederholen(ordner):
    gr.ticket_anlegen("GS", "", "Flur wischen", "mittel", jetzt=MO, empfaenger=[_eid("Musterreinigung"),
                                                                              _eid("Hr. Beispiel")])
    gesendet = []
    assert grm.mails_senden(lambda *a: gesendet.append(a) or "") == (0, "")       # automatisch senden ist aus
    grm.speichern({"auto_mail": True})
    assert grm.mails_senden(lambda an, b, t, v: gesendet.append(an) or "", MO) == (2, "")
    assert sorted(gesendet) == sorted([FIRMA["mail"], HAUSMEISTER["mail"]]) and not _t()["mail_offen"]
    assert grm.mails_senden(lambda *a: gesendet.append(a) or "") == (0, "")       # nichts doppelt
    # neue interne Nachricht → wieder fällig; Outlook-Fehler → bleibt offen
    gr.notiz("T-0001", "Termin passt?", MO)
    n, fehler = grm.mails_senden(lambda an, b, t, v: "Outlook ist nicht geöffnet" if "hausmeister" in an else "", MO)
    assert n == 1 and "Outlook" in fehler and _t()["mail_offen"]
    assert [m["ok"] for m in _t()["mails"]][-2:] in ([True, False], [False, True])
    assert grm.mails_senden(lambda *a: "", MO)[0] == 2 and not _t()["mail_offen"]


def test_reklamation_und_status_benachrichtigen(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO)
    grm.als_gesendet("T-0001")
    assert not _t()["mail_offen"]
    gr.eskalieren(MO + timedelta(hours=9))                                         # Frist → Reklamation
    assert _t()["mail_offen"]
    grm.als_gesendet("T-0001")
    gr.ticket_status("T-0001", "erledigt", MO + timedelta(hours=10))
    assert _t()["mail_offen"]


def test_empfaenger_und_rechte(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO, empfaenger=[])
    assert _t()["empfaenger"] == [] and not _t()["mail_offen"]
    grm.empfaenger_setzen("T-0001", [_eid("Hr. Beispiel")])
    assert _t()["empfaenger"] == [_eid("Hr. Beispiel")] and _t()["mail_offen"]
    bk.setzen(bk.Konto("v", "Vera", "mitarbeiter", ["GS"], rechte=["operativ", "gr_vorgesetzt"]))
    with pytest.raises(ValueError, match="Admin"):
        grm.speichern({"auto_mail": True})
    grm.antwortdatei_setzen("")                                                   # Vorgesetzte dürfen (je PC)
    bk.setzen(bk.Konto("n", "Nina", "mitarbeiter", ["GS"], rechte=["operativ", "gr_nutzer"]))
    with pytest.raises(ValueError):
        grm.antwortdatei_setzen("")
    assert gz.sicht(gr.vorgaenge())["rm_pruefen"] == []
