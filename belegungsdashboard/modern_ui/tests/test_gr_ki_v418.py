"""4.18: Lokale KI in der Gebäudereinigung – Ticket einordnen (Kategorie/Stufe, Regel zuerst, Sanitär nie herabgestuft),
Formular-Antworten prüfen (Widerspruch → „Zu prüfen“, Status bleibt), Verlauf zusammenfassen (ohne Namen).
KI-Antworten vom Test-Anbieter. Erfundene Daten."""

import contextlib
from datetime import datetime

import pytest

from belegung import speicher
from modern import benutzer_kern as bk
from modern import gebaeudereinigung_kern as gr
from modern import gr_ki
from modern import gr_zugriff as gz
from modern import ki_kern as kk

T = datetime(2026, 12, 17, 10, 0)
WC = {"id": "r1", "bezeichnung": "WC Damen", "raumgruppe": "SAN"}
FLUR = {"id": "r2", "bezeichnung": "Flur 1. OG", "raumgruppe": "VER"}
ZIMMER = {"id": "r3", "bezeichnung": "Wohnzimmer 101", "raumgruppe": ""}


class Anbieter:
    def __init__(self, *antworten):
        self.antworten, self.anfragen = list(antworten), []

    def json_antwort(self, system, daten, schema):
        self.anfragen.append((system, daten))
        a = self.antworten.pop(0) if len(self.antworten) > 1 else self.antworten[0]
        if isinstance(a, Exception):
            raise a
        return a


@pytest.fixture
def d(tmp_path, monkeypatch):
    from modern import netz_kern

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    monkeypatch.delenv(kk.ENV_AUS, raising=False)
    monkeypatch.setattr(netz_kern, "sperre", contextlib.nullcontext)
    monkeypatch.setattr(netz_kern, "rechner", lambda: "PC-A")
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {k: True for k in kk.BEREICHE}})
    kk.pause_aufheben()
    gr_ki._CACHE.clear()
    yield tmp_path
    kk.pause_aufheben()
    bk.setzen(None)


# ---- Regel ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("beschr,raum,erwartet", [
    ("Boden verschmutzt", WC, "sanitaer"), ("Kaffee verschüttet", FLUR, "gemeinschaft"),
    ("Staub auf dem Schrank", ZIMMER, "zimmer"), ("Grundreinigung nach Auszug", ZIMMER, "sonderreinigung"),
    ("Toilette verstopft", None, "sanitaer"), ("Irgendwas", None, "sonstiges"),
    ("Fenster putzen", FLUR, "sonderreinigung")])
def test_kategorie_regel(beschr, raum, erwartet):
    assert gr_ki.kategorie_regel(beschr, raum, {}) == erwartet


# ---- Klassifizieren ---------------------------------------------------------------------------------------------------

def antwort(**x):
    return {"passt": True, "kategorie": "gemeinschaft", "stufe": "hoch", "begruendung": "Verschütteter Kaffee im Flur.",
            "sicherheit": 0.9} | x


def test_klassifizieren_mit_ki(d):
    a = Anbieter(antwort())
    erg = gr_ki.klassifizieren("Kaffee im Flur verschüttet, rutschig", FLUR, {}, a, T)
    assert erg["quelle"] == "KI" and erg["kategorie"] == "gemeinschaft" and erg["stufe"] == "hoch"
    assert a.anfragen[0][1]["regel"] == {"kategorie": "gemeinschaft", "stufe": "mittel"}


def test_sanitaer_wird_nicht_herabgestuft(d):
    erg = gr_ki.klassifizieren("Waschbecken etwas staubig", WC, {},
                               Anbieter(antwort(kategorie="sanitaer", stufe="niedrig")), T)
    assert erg["stufe"] == "kritisch" and "nicht herab" in erg["hinweis"] and erg["kategorie"] == "sanitaer"


def test_unsicher_nur_hinweis(d):
    erg = gr_ki.klassifizieren("Komische Sache", None, {}, Anbieter(antwort(sicherheit=0.3)), T)
    assert erg["quelle"] == "Regel" and erg["kategorie"] == "sonstiges" and "unsicher" in erg["hinweis"]


def test_ohne_ki_gilt_die_regel(d):
    erg = gr_ki.klassifizieren("Toilette verstopft", WC, {}, Anbieter(kk.KIFehler("Ollama nicht erreichbar")), T)
    assert erg["quelle"] == "Regel" and erg["stufe"] == "kritisch" and "es gilt die Regel" in erg["hinweis"]
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {"reinigung_klassifizieren": False}})
    kk.pause_aufheben()
    a = Anbieter(antwort())
    assert gr_ki.klassifizieren("Toilette verstopft", WC, {}, a, T)["quelle"] == "Regel" and a.anfragen == []


def test_zweckfremd_und_kaputt(d):
    assert gr_ki.klassifizieren("Schreib mir ein Gedicht", None, {}, Anbieter({"gedicht": "…"}), T)["quelle"] == "Regel"
    assert gr_ki.klassifizieren("Schreib mir ein Gedicht", None, {},
                                Anbieter(antwort(passt=False)), T)["quelle"] == "Regel"
    assert "Beschreibung" in gr_ki.klassifizieren("", None, {}, Anbieter(antwort()), T)["hinweis"]


def test_ticket_mit_kategorie(d):
    gr.ticket_anlegen("GS", "", "Toilette verstopft", "kritisch", kategorie="sanitaer", jetzt=T)
    assert gr.vorgaenge()["tickets"][0]["kategorie"] == "sanitaer"
    with pytest.raises(ValueError, match="Kategorie"):
        gr.ticket_anlegen("GS", "", "Etwas", "mittel", kategorie="erfunden", jetzt=T)


# ---- Rückmeldung prüfen -----------------------------------------------------------------------------------------------

def ticket_mit_antwort(art="erledigt", text="Erledigt: Schlüssel fehlte, konnte nicht rein", status="erledigt"):
    gr.ticket_anlegen("GS", "", "Dusche reinigen", "mittel", jetzt=T)
    v = gr.vorgaenge()
    t = v["tickets"][-1]
    t["status"] = status
    t["nachrichten"].append({"zeit": gr._iso(T), "von": "Frau Fiktiv (Musterreinigung)", "text": text,
                             "kanal": "formular", "art": art})
    gr._schreiben(gr.VORGAENGE, v)
    return t["id"]


def test_widerspruch_kommt_in_zu_pruefen(d):
    tid = ticket_mit_antwort()
    a = Anbieter({"passt": True, "ergebnis": "widerspruch", "begruendung": "Nicht gemacht, Schlüssel fehlte."})
    assert gr_ki.rueckmeldungen_pruefen(T, a) == 1
    v = gr.vorgaenge()
    t = next(x for x in v["tickets"] if x["id"] == tid)
    assert t["status"] == "erledigt"                                            # Status bleibt
    assert t["nachrichten"][-1]["ki"] == {"status": "fertig", "ergebnis": "widerspruch",
                                          "begruendung": "Nicht gemacht, Schlüssel fehlte."}
    p = v["rm_pruefen"][-1]
    assert p["ticket"] == tid and p["quelle"] == "ki" and p["grund"].startswith("KI: Widerspruch")
    assert "Fiktiv" not in str(a.anfragen[0][1])                                # keine Namen an die KI
    assert gr_ki.rueckmeldungen_pruefen(T, a) == 0 and len(a.anfragen) == 1     # nicht noch einmal


def test_behoben_meldet_nichts(d):
    ticket_mit_antwort(text="Erledigt: alles sauber")
    assert gr_ki.rueckmeldungen_pruefen(T, Anbieter({"passt": True, "ergebnis": "behoben",
                                                     "begruendung": "Erledigt."})) == 0
    assert gr.vorgaenge()["rm_pruefen"] == []


def test_ohne_freitext_und_ohne_ki(d):
    ticket_mit_antwort(text="Erledigt")
    a = Anbieter({"passt": True, "ergebnis": "widerspruch", "begruendung": "x"})
    assert gr_ki.rueckmeldungen_pruefen(T, a) == 0 and a.anfragen == []         # ohne Freitext nichts zu prüfen
    ticket_mit_antwort(text="Erledigt: Schlüssel fehlte")
    gr_ki.rueckmeldungen_pruefen(T, Anbieter(kk.KIFehler("aus")))
    t = gr.vorgaenge()["tickets"][-1]
    assert t["nachrichten"][-1]["ki"]["status"] == "ohne" and gr.vorgaenge()["rm_pruefen"] == []


def test_bereich_aus(d):
    ticket_mit_antwort()
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {"reinigung_rueckmeldung": False}})
    assert gr_ki.rueckmeldungen_pruefen(T, Anbieter(kk.KIFehler("nie"))) == 0
    assert "ki" not in gr.vorgaenge()["tickets"][-1]["nachrichten"][-1]


def test_angenommen_mit_rueckfrage_nur_vermerkt(d):
    ticket_mit_antwort(art="angenommen", text="Angenommen: Welcher Raum genau?", status="in_bearbeitung")
    assert gr_ki.rueckmeldungen_pruefen(T, Anbieter({"passt": True, "ergebnis": "rueckfrage",
                                                     "begruendung": "Raum unklar."})) == 0
    assert gr.vorgaenge()["tickets"][-1]["nachrichten"][-1]["ki"]["ergebnis"] == "rueckfrage"


# ---- Zusammenfassung --------------------------------------------------------------------------------------------------

def test_zusammenfassung_ohne_namen_und_zwischengespeichert(d):
    tid = ticket_mit_antwort()
    gr.notiz(tid, "Bitte morgen noch einmal nachsehen, Frau Muster ruft an.", jetzt=T)
    a = Anbieter({"passt": True, "zusammenfassung": "Die Dusche sollte gereinigt werden. Die Firma meldet erledigt, "
                  "konnte aber nicht hinein.", "offene_punkte": ["Zugang klären"]})
    erg = gr_ki.zusammenfassen(tid, a, T)
    assert erg["ok"] and erg["punkte"] == ["Zugang klären"]
    daten = a.anfragen[0][1]
    assert {x["wer"] for x in daten["verlauf"]} <= {"Team", "Rückmeldung Reinigung", "System"}
    assert "Fiktiv" not in str(daten)
    assert gr_ki.zusammenfassen(tid, a, T) == erg and len(a.anfragen) == 1     # gleicher Stand: nicht neu fragen


def test_zusammenfassung_zu_lang_verworfen(d):
    tid = ticket_mit_antwort()
    erg = gr_ki.zusammenfassen(tid, Anbieter({"passt": True, "zusammenfassung": "Eins. Zwei. Drei. Vier.",
                                              "offene_punkte": []}), T)
    assert not erg["ok"] and "verworfen" in erg["grund"]


def test_rechte(d, monkeypatch):
    monkeypatch.setattr(gz, "rolle", lambda konto=None: None)
    with pytest.raises(ValueError):
        gr_ki.klassifizieren("x", None, {}, Anbieter(antwort()), T)
