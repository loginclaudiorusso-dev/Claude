"""4.21: Antworten der Reinigungsfirma direkt per Mail – Betreff → Ticket, Absender = Empfänger des Tickets, Zitat
abschneiden, Stichwort in der ersten Zeile setzt den Status (Grenzen wie beim Formular), „Zu prüfen“, jede Mail genau
einmal, eigene Mails übersprungen. Outlook ist durch Test-Funktionen ersetzt. Erfundene Daten und Adressen."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from modern import benutzer_kern as bk
from modern import gebaeudereinigung_kern as gr
from modern import gr_ki
from modern import gr_mail_antwort as gma
from modern import gr_rueckmeldung as grm

MO = datetime(2026, 12, 14, 10, 0)
FIRMA = {"name": "Musterreinigung", "mail": "auftrag@musterreinigung.example", "art": "firma", "standorte": ["GS"]}
HAUSMEISTER = {"name": "Hr. Beispiel", "mail": "hausmeister@innternat.example", "art": "intern", "standorte": []}
GRUPPE = "reinigung@innternat.example"


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    grm.speichern({"empfaenger": [FIRMA, HAUSMEISTER], "mail_antwort": True, "absender": GRUPPE})
    yield tmp_path
    bk.setzen(None)


def _eid(name):
    return next(x["id"] for x in grm.einstellung()["empfaenger"] if x["name"] == name)


def _t(tid="T-0001"):
    return next(t for t in gr.vorgaenge()["tickets"] if t["id"] == tid)


class Postfach:
    """Ersatz für Outlook: Mails mit EntryID, Betreff, Absender, Text."""

    def __init__(self):
        self.mails = {}

    def neu(self, eid, betreff, adresse, text, minuten=0, von=""):
        self.mails[eid] = SimpleNamespace(eintrag=eid, ablage="", betreff=betreff, zeit=MO + timedelta(minutes=minuten),
                                          adresse=adresse, von=von, text=text)

    def lesen(self, pfad, anzahl):
        return list(self.mails.values())

    def inhalt(self, eintrag, ablage):
        m = self.mails[eintrag]
        return SimpleNamespace(betreff=m.betreff, adresse=m.adresse, von=m.von, text=m.text)


ZITAT = ("\n\n-----Ursprüngliche Nachricht-----\nVon: INNternat <reinigung@innternat.example>\n"
         "Gesendet: Montag\nBetreff: [INNternat T-0001] Glas Eingang\n\nGuten Tag Musterreinigung, ...")


# ---- rein -------------------------------------------------------------------------------------------------------------

def test_ticket_aus_betreff():
    assert gma.ticket_aus_betreff("AW: [INNternat T-0012] Flur – offen") == "T-0012"
    assert gma.ticket_aus_betreff("RE: RE: [innternat t-7] x") == "T-0007"
    assert gma.ticket_aus_betreff("Rechnung Dezember") == ""
    assert gma.ticket_aus_betreff("T-0012 ohne Klammer") == ""


def test_zitat_abschneiden():
    assert gma.antwort_text("Erledigt, alles sauber." + ZITAT) == "Erledigt, alles sauber."
    assert gma.antwort_text("Kommen morgen.\n\nAm 14.12.2026 um 10:00 schrieb INNternat:\n> alt\n> alt") == \
        "Kommen morgen."
    assert gma.antwort_text("Neu\n> zitiert\nnoch neu\n\nFrom: x@y.example\nalt") == "Neu\nnoch neu"
    assert gma.antwort_text("Text\n________________________________\nVon: alt") == "Text"
    assert gma.antwort_text("x" * 3000).endswith(" …")


def test_aktion_erste_zeile():
    assert gma.aktion_und_text("Erledigt.\nBitte abnehmen") == ("erledigt", "Bitte abnehmen")
    assert gma.aktion_und_text("angenommen – kommen um 13 Uhr") == ("angenommen", "kommen um 13 Uhr")
    assert gma.aktion_und_text("Nicht möglich, Raum verschlossen") == ("nicht_moeglich", "Raum verschlossen")
    assert gma.aktion_und_text("Hallo,\nist das erledigt?") == ("antwort", "Hallo,\nist das erledigt?")
    assert gma.aktion_und_text("") == ("antwort", "")


def test_mailtext_sagt_einfach_antworten(ordner):
    gr.ticket_anlegen("GS", "", "Glas Eingang innen", "hoch", jetzt=MO)
    [m] = grm.mails_faellig(gr.vorgaenge(), gr.einstellungen())
    assert "direkt auf diese Mail antworten" in m["text"] and "Bitte nicht direkt" not in m["text"]
    grm.speichern({"mail_antwort": False})
    [m] = grm.mails_faellig(gr.vorgaenge(), gr.einstellungen())
    assert "direkt auf diese Mail antworten" not in m["text"]


# ---- Einlesen ---------------------------------------------------------------------------------------------------------

def test_einlesen_status_verlauf_und_pruefen(ordner):
    gr.ticket_anlegen("GS", "", "Glas Eingang innen", "hoch", jetzt=MO, empfaenger=[_eid("Musterreinigung")])
    gr.ticket_anlegen("GS", "", "Flur wischen", "mittel", jetzt=MO, empfaenger=[_eid("Musterreinigung")])
    pf = Postfach()
    pf.neu("a1", "AW: [INNternat T-0001] Glas Eingang innen – offen", "Auftrag@Musterreinigung.example",
           "Angenommen, kommen um 13 Uhr" + ZITAT, 5, von="Frau Fiktiv")
    pf.neu("a2", "AW: [INNternat T-0001] Glas", "hausmeister@innternat.example", "Mach ich auch", 6)   # nicht am Ticket
    pf.neu("a3", "AW: [INNternat T-0001] Glas", "fremd@irgendwo.example", "Erledigt", 7)               # fremd
    pf.neu("a4", "AW: [INNternat T-0099] Weg", FIRMA["mail"], "Erledigt", 8)                           # kein Ticket
    pf.neu("a5", "[INNternat T-0001] Glas – in Bearbeitung", GRUPPE, "Guten Tag …", 9)                # eigene Mail
    pf.neu("a6", "Newsletter", FIRMA["mail"], "Erledigt", 10)                                         # kein Bezug
    pf.neu("a7", "AW: [INNternat T-0002] Flur", FIRMA["mail"], "Termin: Donnerstag 8 Uhr", 11)
    pf.neu("a8", "AW: [INNternat T-0001] Glas", FIRMA["mail"], "Erledigt.\nScheiben innen und außen", 60)
    pf.neu("alt", "AW: [INNternat T-0001] Glas", FIRMA["mail"], "Erledigt", -60 * 24 * 20)            # zu alt
    jetzt = MO + timedelta(hours=2)
    assert gma.einlesen(jetzt, pf.lesen, pf.inhalt) == (6, "")
    t = _t()
    assert t["status"] == "erledigt" and t["angenommen"] == "2026-12-14T10:05:00"
    mail = [n for n in t["nachrichten"] if n.get("kanal") == "mail"]
    assert [n["art"] for n in mail] == ["angenommen", "erledigt"]
    assert mail[0]["von"] == "Frau Fiktiv (Musterreinigung)" and mail[0]["text"] == "Angenommen: kommen um 13 Uhr"
    assert "Ursprüngliche" not in mail[0]["text"] and mail[1]["text"] == "Erledigt: Scheiben innen und außen"
    pr = gr.vorgaenge()["rm_pruefen"]
    assert [x["ticket"] for x in pr] == ["T-0001", "T-0001", "T-0099", "T-0002"]
    assert "bekommt dieses Ticket nicht" in pr[0]["grund"] and "kein eingetragener Empfänger" in pr[1]["grund"]
    assert "gibt es nicht" in pr[2]["grund"] and pr[3]["grund"].startswith("Musterreinigung: Terminvorschlag")
    assert _t("T-0002")["status"] == "offen"
    # genau einmal
    assert gma.einlesen(jetzt + timedelta(minutes=5), pf.lesen, pf.inhalt) == (0, "")
    assert len([n for n in _t()["nachrichten"] if n.get("kanal") == "mail"]) == 2


def test_mail_darf_nicht_abnehmen(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO, empfaenger=[_eid("Musterreinigung")])
    pf = Postfach()
    pf.neu("b1", "AW: [INNternat T-0001] Glas", FIRMA["mail"], "Erledigt", 5)
    gma.einlesen(MO + timedelta(hours=1), pf.lesen, pf.inhalt)
    pf.neu("b2", "AW: [INNternat T-0001] Glas", FIRMA["mail"], "Angenommen", 30)
    gma.einlesen(MO + timedelta(hours=1), pf.lesen, pf.inhalt)
    assert _t()["status"] == "erledigt" and "Status erledigt" in gr.vorgaenge()["rm_pruefen"][-1]["grund"]


def test_nur_zitat_und_ohne_ordner(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO, empfaenger=[_eid("Musterreinigung")])
    pf = Postfach()
    pf.neu("c1", "AW: [INNternat T-0001] Glas", FIRMA["mail"], ZITAT.strip(), 5)
    assert gma.einlesen(MO + timedelta(hours=1), pf.lesen, pf.inhalt) == (1, "")
    assert not [n for n in _t()["nachrichten"] if n.get("kanal") == "mail"] and not gr.vorgaenge()["rm_pruefen"]
    assert gma.einlesen(MO) == (0, "")                 # kein Ordner eingestellt → nichts


def test_outlook_zu(ordner):
    def zu(pfad, anzahl):
        raise ValueError("Outlook ist nicht geöffnet.")
    assert gma.einlesen(MO, zu, None) == (0, "Outlook ist nicht geöffnet.")


def test_ordner_nur_vorgesetzte(ordner):
    bk.setzen(bk.Konto("n", "Nina Nutzer", "mitarbeiter", ["GS"], rechte=["operativ", "gr_nutzer"]))
    with pytest.raises(ValueError):
        gma.ordner_setzen("Posteingang")
    bk.setzen(None)
    assert "Posteingang" in gma.ordner_setzen("Posteingang") and gma.ordner() == "Posteingang"


def test_ki_prueft_auch_mail_antworten(ordner):
    gr.ticket_anlegen("GS", "", "Glas", "hoch", jetzt=MO, empfaenger=[_eid("Musterreinigung")])
    pf = Postfach()
    pf.neu("d1", "AW: [INNternat T-0001] Glas", FIRMA["mail"], "Erledigt, aber Leiter fehlte", 5)
    gma.einlesen(MO + timedelta(hours=1), pf.lesen, pf.inhalt)
    offen = gr_ki._offene_antworten(gr.vorgaenge(), MO + timedelta(hours=1))
    assert [n["art"] for _t_, n in offen] == ["erledigt"]
    assert gr_ki._rolle(offen[0][1]) == "Rückmeldung Reinigung"
