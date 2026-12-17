"""4.17: KI-Meldungen aus dem Postfach (Rechen-PC liest Outlook, Regel + lokale KI) und zu Hilfsmitteln (Regel-Hinweise
zum Maßnahmeende, betroffene Ausgaben laut Mail). Outlook und KI sind durch Test-Doubles ersetzt. Erfundene Namen."""

import contextlib
import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from belegung import speicher
from modern import benutzer_kern as bk
from modern import ki_aktionen as ka
from modern import ki_feed as kf
from modern import ki_kern as kk
from modern import ki_postfach as kp
from modern import outlook_kern as ok

T = datetime(2026, 12, 17, 9, 0)
H = T.date()

MAILS = {
    "e1": ("Anmeldung Internat", "Sehr geehrte Damen und Herren,\nbitte reservieren Sie für Frau Erika Muster (TN-Nr. "
           "4711) vom 11.01.2027 bis 19.03.2027 ein Einzelzimmer. Rückfragen an kim.beispiel@beispiel.de oder "
           "05321 123456.\nMit freundlichen Grüßen\nKim Beispiel"),
    "e2": ("Abbruch Maßnahme", "Hallo,\nHerr Max Beispiel (TN 4712) hat die Maßnahme abgebrochen, letzter Tag ist der "
           "18.12.2026. Bitte den Rollator zurückholen.\nGruß"),
    "e3": ("Frage", "Wann ist die Kantine geöffnet?"),
    "e4": ("Kurze Info", "Die Dame aus dem Kurs, Lea Roth, kommt als Gast am 05.01.2027 bis 09.01.2027."),
}


class Anbieter:
    def __init__(self, *antworten):
        self.antworten, self.anfragen = list(antworten), []

    def json_antwort(self, system, daten, schema):
        self.anfragen.append((system, daten))
        a = self.antworten.pop(0) if len(self.antworten) > 1 else self.antworten[0]
        if isinstance(a, Exception):
            raise a
        return a


def postfach_ok(**x):
    return {"passt": True, "art": "anmeldung", "nachname": "Muster", "vorname": "Erika", "geschlecht": "w",
            "tn_id": "4711", "von": "2027-01-11", "bis": "2027-03-19", "massnahme": "",
            "zusammenfassung": "Einzelzimmer für Erika Muster reservieren.", "unsicher": []} | x


def mail(eid, alter_h=1):
    b, _t = MAILS[eid]
    return ok.Mail(T - timedelta(hours=alter_h), b, "Kim Beispiel", True, eid, "ST")


def inhalt(eid, ablage=""):
    b, t = MAILS[eid]
    return ok.Inhalt(b, "Kim Beispiel", "kim.beispiel@beispiel.de", "", "", "", t)


@pytest.fixture
def d(tmp_path, monkeypatch):
    from modern import netz_kern

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.delenv(kk.ENV_AUS, raising=False)
    monkeypatch.setattr(netz_kern, "sperre", contextlib.nullcontext)
    monkeypatch.setattr(netz_kern, "rechner", lambda: "PC-A")
    gemerkt = {}
    monkeypatch.setattr(netz_kern, "persoenlich", lambda name, standard=None, **k: gemerkt.get(name, standard))
    monkeypatch.setattr(netz_kern, "persoenlich_setzen", lambda name, wert, **k: gemerkt.__setitem__(name, wert))
    monkeypatch.setattr(kp, "_massnahmen", lambda: [])
    monkeypatch.setattr(kp, "_im_posteingang", lambda b, a: False)
    from modern import hilfsmittel_ende as he

    monkeypatch.setattr(he, "ausgaben_der_person", lambda name, tn="", d=None: [])
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {k: True for k in kk.BEREICHE}})
    kk.pause_aufheben()
    yield SimpleNamespace(pfad=tmp_path)
    kk.pause_aufheben()
    bk.setzen(None)


def lauf(ids, anbieter=None, jetzt=T):
    return kp.postfach_lauf(H, jetzt, lesen=lambda pfad, n: [mail(i) for i in ids], inhalt=inhalt, anbieter=anbieter)


# ---- Postfach ---------------------------------------------------------------------------------------------------------

def test_ohne_ki_regel_meldung(d):
    assert lauf(["e1", "e2", "e3"], Anbieter(kk.KIFehler("Ollama nicht erreichbar"))) == 2   # Frage bleibt draußen
    es = {e["eingabe"]["eintrag"]: e for e in kf.laden()}
    a = es["e1"]
    assert a["bereich"] == "postfach" and a["titel"].startswith("Anmeldung: Muster, Erika") and a["ki"] == "ohne"
    assert a["ziel"] == "mail:e1" and a["recht"] == "anreisen" and a["prioritaet"] == "mittel"
    assert es["e2"]["prioritaet"] == "hoch" and es["e2"]["titel"].startswith("Abbruch")
    roh = json.dumps(kf.laden())
    assert "Kantine" not in roh and "reservieren Sie" not in roh           # kein Mailtext im Feed


def test_mit_ki_ergaenzt(d):
    a = Anbieter(postfach_ok())
    lauf(["e1"], a)
    e = kf.laden()[0]
    assert e["ki"] == "fertig" and e["ki_text"] == "Einzelzimmer für Erika Muster reservieren."
    daten = a.anfragen[0][1]
    assert "@" not in daten["text"] and "123456" not in daten["text"]       # Mail/Telefon nicht an die KI
    assert daten["regel"]["art"] == "anmeldung"


def test_ki_erfindet_name_wird_verworfen(d):
    lauf(["e1"], Anbieter(postfach_ok(nachname="Erfunden")))
    e = kf.laden()[0]
    assert e["ki"] == "ohne" and "verworfen" in e["ki_grund"] and "Muster" in e["titel"]


def test_ki_findet_was_die_regel_nicht_erkennt(d):
    a = Anbieter(postfach_ok(art="gast", nachname="Roth", vorname="Lea", tn_id="", von="2027-01-05",
                             bis="2027-01-09", zusammenfassung="Gast Lea Roth vom 05.01. bis 09.01. unterbringen."))
    assert lauf(["e4"], a) == 1
    e = kf.laden()[0]
    assert e["titel"].startswith("Gästehaus: Roth, Lea") and e["ki"] == "fertig"
    assert e["text"].startswith("Regel: Unklar")                           # was die Regel allein erkannt hätte


def test_keine_doppelten_und_alte_mails(d):
    lauf(["e1"])
    assert lauf(["e1"]) == 0 and len(kf.laden()) == 1
    alt = kp.postfach_lauf(H, T, lesen=lambda p, n: [mail("e2", alter_h=24 * 5)], inhalt=inhalt)
    assert alt == 0


def test_schon_im_posteingang(d, monkeypatch):
    monkeypatch.setattr(kp, "_im_posteingang", lambda b, a: True)
    assert lauf(["e1"]) == 0


def test_outlook_zu(d):
    def kaputt(pfad, n):
        raise ValueError("Outlook ist nicht geöffnet")
    assert kp.postfach_lauf(H, T, lesen=kaputt, inhalt=inhalt) == 0


def test_bereiche_aus_liest_nicht(d):
    speicher.einstellung_setzen(kk.EINSTELLUNG, {"an": True, "bereiche": {"postfach": False, "hilfsmittel": False}})

    def nie(pfad, n):
        raise AssertionError("darf Outlook nicht lesen")
    assert kp.postfach_lauf(H, T, lesen=nie, inhalt=inhalt) == 0


def test_rechte_postfach(d, monkeypatch):
    lauf(["e1"])
    ohne = bk.Konto("otto", "Otto Ohne", "mitarbeiter", ["GS"], rechte=["operativ"])
    mit = bk.Konto("gina", "Gina Goslar", "mitarbeiter", ["GS"], rechte=["operativ", "anreisen"])
    monkeypatch.setattr(bk, "konten", lambda: [ohne, mit])
    bk.setzen(ohne)
    assert kf.sichtbar() == []
    bk.setzen(mit)
    assert len(kf.sichtbar()) == 1


def test_fachpruefung_postfach():
    daten = {"betreff": "x", "text": "Frau Erika Muster, TN 4711"}
    assert ka._postfach_fachlich(postfach_ok(), daten) == []
    assert ka._postfach_fachlich(postfach_ok(tn_id="9999"), daten)
    assert ka._postfach_fachlich(postfach_ok(von="11.01.2027"), daten)
    assert ka._postfach_fachlich(postfach_ok(bis="2027-02-30"), daten)


# ---- Hilfsmittel ------------------------------------------------------------------------------------------------------

def ausgabe(aid, art, bis=""):
    return SimpleNamespace(id=aid, art=art, aus="2026-11-01", bis=bis, name="Beispiel, Max", tn="4712")


def test_hilfsmittel_aus_abbruch_mail(d, monkeypatch):
    from modern import hilfsmittel_ende as he
    from modern import hilfsmittel_kern as hk

    ausg = [ausgabe("A-1", "Rollator", "2027-02-01"), ausgabe("A-2", "Duschhocker")]
    monkeypatch.setattr(he, "ausgaben_der_person", lambda name, tn="", d=None: ausg)
    monkeypatch.setattr(hk, "_speichern", lambda *x: (_ for _ in ()).throw(AssertionError("KI darf nichts ändern")))
    abbruch = postfach_ok(art="abbruch", nachname="Beispiel", vorname="Max", geschlecht="m", tn_id="4712", von="",
                          bis="2026-12-18", zusammenfassung="Abbruch zum 18.12.")
    hm = {"passt": True, "art": "abbruch", "bezug": ["a1"], "datum": "2026-12-18",
          "begruendung": "Der Rollator muss zum letzten Tag zurück."}
    a = Anbieter(abbruch, hm)
    assert lauf(["e2"], a) == 2
    h = next(e for e in kf.laden() if e["bereich"] == "hilfsmittel")
    assert h["titel"].startswith("Hilfsmittel: Beispiel, Max – 2 offen") and h["ziel"] == "seite:hilfsmittel"
    assert "Rollator (Rückgabe 01.02.)" in h["text"] and h["ki"] == "fertig"
    assert h["ki_schritt"] == "Betroffen: Rollator · Datum laut Mail: 18.12.2026"
    assert [x["id"] for x in a.anfragen[1][1]["ausgaben"]] == ["a1", "a2"]         # interne IDs gehen nicht raus


def test_hilfsmittel_ki_erfindet_ausgabe(d, monkeypatch):
    from modern import hilfsmittel_ende as he

    monkeypatch.setattr(he, "ausgaben_der_person", lambda name, tn="", d=None: [ausgabe("A-1", "Rollator")])
    a = Anbieter(kk.KIFehler("aus"))
    kk.pause_aufheben()
    lauf(["e2"], a)
    h = next(e for e in kf.laden() if e["bereich"] == "hilfsmittel")
    assert h["ki"] == "ohne" and h["text"].startswith("Laut Mail (abbruch)")
    daten, _zu = ka.hm_daten("b", "t", H, [ausgabe("A-1", "Rollator")])
    assert ka._hm_fachlich({"bezug": ["a7"], "datum": ""}, daten)
    assert ka._hm_fachlich({"bezug": ["a1"], "datum": "2031-01-01"}, daten)
    assert ka._hm_fachlich({"bezug": ["a1"], "datum": ""}, daten) == []


def test_hilfsmittel_nur_wenn_es_passt():
    e = SimpleNamespace(art="anmeldung")
    assert not ka.hm_betrifft(e, "Bitte ein Zimmer reservieren.")
    assert ka.hm_betrifft(e, "Sie bringt einen Rollstuhl mit.")
    assert ka.hm_betrifft(SimpleNamespace(art="storno"), "Absage")


def test_hilfsmittel_regel_hinweise(d, monkeypatch):
    from modern import hilfsmittel_ende as he
    from modern import teilnehmer_kern as tk

    a = SimpleNamespace(id="A-9", art="Rollstuhl", name="Muster, Erika", bis="")
    hinweis = SimpleNamespace(ausgabe=a, art="beendet", ende=H - timedelta(days=2),
                              text="Maßnahme beendet am 15.12.2026 – Rollstuhl bei Muster, Erika zurückholen")
    monkeypatch.setattr(tk, "personen", lambda: [object()])
    monkeypatch.setattr(he, "hinweise", lambda heute, dd, ps: [hinweis])
    from modern import hilfsmittel_kern as hk

    monkeypatch.setattr(hk, "laden", lambda: {"ausgaben": [], "geraete": []})
    kf.takt(stand=object(), heute=H, jetzt=T, karten=[])
    h = next(e for e in kf.laden() if e["bereich"] == "hilfsmittel")
    assert h["ki"] == "ohne" and h["prioritaet"] == "hoch" and h["recht"] == "operativ"
    assert "zurückholen" in h["titel"]
    # zurückgegeben → Hinweis weg → Meldung erledigt
    monkeypatch.setattr(he, "hinweise", lambda heute, dd, ps: [])
    kf.takt(stand=object(), heute=H, jetzt=T + timedelta(hours=1), karten=[])
    assert next(e for e in kf.laden() if e["bereich"] == "hilfsmittel")["status"] == "erledigt"


def test_datum_ist_kein_satzende_und_telefon_varianten():
    assert kk.saetze("Gast Lea Roth vom 05.01. bis 09.01. unterbringen.") == 1
    assert kk.saetze("Abreise am 18.12.") == 1 and kk.saetze("Eins. Zwei. Drei.") == 3
    t = kk.sauber("Tel +49 5321 12345, +49 (0)5321-12 34 56; 0151/2345678 – am 05.01.2027 in Zimmer 2-101, TN 4711")
    assert "[Telefon]" in t and "5321" not in t and "2345678" not in t
    assert "05.01.2027" in t and "2-101" in t and "4711" in t
