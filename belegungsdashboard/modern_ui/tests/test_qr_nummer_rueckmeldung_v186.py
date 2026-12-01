"""1.86: QR-Meldungen mit laufender Nummer, Bearbeitungsstand und Rückmeldung (E-Mail freiwillig, Aushang, Zettel).
Erfundene Daten."""

from datetime import date
from types import SimpleNamespace as NS

import pytest

from modern import qr_meldungen_kern as qm


def _roh(i, zeit, kontakt=""):
    return qm.Roh(f"pa|{i}", zeit, "2-101", "Heizung", "Heizung kalt", "", "Bald – in den nächsten Tagen", kontakt)


def test_laufende_nummer_fest_und_nachnummeriert():
    d = {"meldungen": [{"id": "alt2", "zeit": "2026-11-02T10:00"}, {"id": "alt1", "zeit": "2026-11-01T10:00"}]}
    neu = qm.zusammenfuehren(d, [_roh(1, "2026-12-01T09:00"), _roh(2, "2026-12-01T08:00")], lambda t: "GS-2-101")
    nr = {x["id"]: x["nr"] for x in d["meldungen"]}
    assert nr == {"alt1": 1, "alt2": 2, "pa|1": 4, "pa|2": 3}          # alte zuerst, dann neue nach Eingang
    assert sorted(m.nr for m in neu) == [3, 4]
    # erneutes Einlesen: Nummern bleiben, neue zählen weiter
    qm.zusammenfuehren(d, [_roh(1, "2026-12-01T09:00"), _roh(3, "2026-11-01T00:00")], lambda t: "GS-2-101")
    assert {x["id"]: x["nr"] for x in d["meldungen"]}["pa|3"] == 5 and len(d["meldungen"]) == 5
    assert qm.Meldung("x", "", "", "", "", "", "", nr=42).nr_text == "Nr. 42"


def test_kontakt_aus_mail_und_excel():
    r = qm.mail_parsen("INNternat-QR | 2-101 | ABCDE", "INNTERNAT-QR\nID: 7\nZimmer: 2-101\nArt: Heizung\n"
                       "Kontakt: kim.muster@example.org\nBeschreibung: kalt\nENDE")
    assert r.kontakt == "kim.muster@example.org" and r.text == "kalt"
    assert qm.kontakt_norm("keine Adresse") == "" and qm.kontakt_norm("<a@b.de>") == "a@b.de"
    sp = qm.spalten_finden(["ID", "Startzeit", "Fertigstellungszeit", "E-Mail", "Name", "Zimmer", "Was ist betroffen?",
                            "Wie dringend?", "Rückmeldung an (E-Mail, freiwillig)", "Beschreibung"])
    assert sp["kontakt"] == 8 and sp["text"] == 9 and sp["art"] == 6 and sp["dringlichkeit"] == 7
    d = {}
    qm.zusammenfuehren(d, [_roh(1, "2026-12-01T09:00", "kein-mail")], lambda t: "GS-2-101")
    assert d["meldungen"][0]["kontakt"] == ""                             # ungültig → nicht gespeichert


def test_stand_und_rueckmeldung():
    m = qm.Meldung("a", "2026-12-01T09:00", "2-101", "GS-2-101", "Heizung", "kalt", "heizung", nr=7,
                   kontakt="kim.muster@example.org")
    assert qm.stand(m, {}) == "neu" and qm.rueckmeldung_offen(m, {}) == "neu"
    m.status = "uebernommen"
    offen = {"GS-2-101": [NS(art="heizung")]}
    assert qm.stand(m, offen) == "arbeit" and qm.stand(m, {}) == "erledigt"
    m.rueckmeldung = "erledigt|2026-12-03"
    assert qm.rueckmeldung_offen(m, {}) == "" and qm.rueckmeldung_offen(m, offen) == "arbeit"
    betreff, text = qm.rueckmeldung_text(m, "erledigt", telefon_="05321/000-0")
    assert betreff == "Ihre Meldung Nr. 7: erledigt" and "Nr. 7" in text and "2-101" in text and "Pforte" in text
    assert "kim" not in text.lower()                                      # keine Adresse/Namen im Text
    m.status = "verworfen"
    assert qm.stand(m, offen) == "verworfen"
    assert qm.rueckmeldung_offen(qm.Meldung("b", "", "", "", "", "", ""), {}) == ""   # ohne Kontakt nichts offen


def test_aushang_und_zettel_ohne_freitext():
    ms = [qm.Meldung("a", "2026-11-28T09:00", "2-101", "GS-2-101", "Heizung", "Privates Detail XY", "heizung",
                     status="uebernommen", nr=3),
          qm.Meldung("b", "2026-11-29T09:00", "2-102", "GS-2-102", "Fenster / Rollo", "", "fenster", nr=4),
          qm.Meldung("c", "2026-09-01T09:00", "2-103", "GS-2-103", "Möbel", "", "moebel", nr=1)]
    h = qm.aushang_html(ms, {}, heute=date(2026, 12, 1), telefon_="05321/000-0")
    assert "Nr." in h and ">3<" in h and ">4<" in h and ">1<" not in h        # nur letzte 30 Tage
    assert "erledigt" in h and "eingegangen" in h and "Privates Detail" not in h   # kein Freitext
    assert h.index(">4<") < h.index(">3<")                                  # neueste oben
    z = qm.zettel_html(ms[:1], {}, date(2026, 12, 1))
    assert "Nr. 3" in z and "erledigt" in z and "Privates Detail" not in z


def test_rueckmeldung_vermerken(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen, speicher

    aenderungen.verlauf_leeren()
    speicher.schreiben(qm.DATEI, {"meldungen": [{"id": "a", "zeit": "2026-12-01T09:00", "kontakt": "a@b.de"}]})
    assert qm.meldungen()[0].nr == 1                                        # beim Lesen nummeriert
    qm.rueckmeldung_vermerken("a", "neu", date(2026, 12, 1))
    m = qm.meldungen()[0]
    assert m.rueckmeldung == "neu|2026-12-01" and m.nr == 1
    with pytest.raises(ValueError):
        qm.rueckmeldung_vermerken("a", "quatsch")
    aenderungen.verlauf_leeren()
