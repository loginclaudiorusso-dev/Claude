"""4.3: Neu etikettierte Geräte per Handy erfassen („Was ist das?“, Raum, alte Inventar-Nr.) und Antworten eines
Google-Formulars über das Apps-Script abholen. Erfundene Daten."""

from datetime import date

import pytest

from modern import hilfsmittel_handy as hh
from modern import hilfsmittel_kern as hk
from modern import hilfsmittel_uebersicht as hu

H = date(2026, 12, 11)
KOPF = ["Zeitstempel", "E-Mail-Adresse", "Gerät (bitte nicht ändern)", "Code (bitte nicht ändern)",
        "Was möchtest du tun?", "Was ist das?", "Alte Inventar-Nr.", "Name oder TN-Nummer", "Raum", "Notiz"]


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    hh._STAND.update(mtime=None, pfad="", gelesen=None, fehler="", neu=0)
    monkeypatch.setattr(hh, "_internat_personen", lambda heute: [])
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_hilfen():
    assert hh.aktion_aus("Erfassen") == "erfassen" and hh.aktion_aus("Rückgabe") == "rueckgabe"
    assert hh.ort_aus("11/309") == ("11", "309") and hh.ort_aus("Haus 8 Raum 204") == ("8", "204")
    assert hh.ort_aus("Lager") == ("", "Lager") and hh.ort_aus("Raum 115") == ("", "115")
    sp = hh.spalten(KOPF)
    assert sp["alt_nr"] == 6 and sp["nr"] == 2 and sp["was"] == 5 and sp["aktion"] == 4


def test_google_tabelle_lesen():
    zeilen, fehler = hh.aus_tabelle([KOPF, ["11.12.2026 10:15:00", "a@example.org", "HM-0001", "ABCDE", "Erfassen",
                                            "Stuhl Wellpoint", "", "", "11/309", ""]], google=True)
    assert fehler == "" and zeilen[0]["aktion"] == "erfassen" and zeilen[0]["was"] == "Stuhl Wellpoint"
    assert zeilen[0]["zeit"] == "2026-12-11T10:15" and zeilen[0]["wer"] == "a@example.org"
    assert hh.aus_tabelle([["Spalte"], ["x"]], google=True)[1].startswith("Im Antwortblatt fehlt")


def test_erfassen_ende_zu_ende(ordner, monkeypatch):
    hk.geraet_anlegen("Stuhl Interstuhl", heute=H)                              # HM-0001: aus der alten Liste
    hk.laden()
    d = hk.laden()
    d["geraete"][0]["inv_alt"] = "122442"
    hk._speichern(d)
    hk.geraet_anlegen(hh.NEU_ART, ort="Lager", anzahl=3, heute=H)               # HM-0002 … HM-0004: neue Etiketten
    hh.link_setzen("https://docs.google.com/forms/d/e/X/viewform?usp=pp_url&entry.1=NR&entry.2=CODE")
    g = hh.geheim()
    c = {n: hh.code(n, g) for n in ("HM-0002", "HM-0003", "HM-0004")}
    antworten = [KOPF,
                 ["11.12.2026 10:15:00", "", "HM-0002", c["HM-0002"], "Erfassen", "Stuhl Wellpoint", "", "", "11/309", ""],
                 ["11.12.2026 10:16:00", "", "HM-0003", c["HM-0003"], "Erfassen", "Tisch elektrisch höhenverstellbar",
                  "122442", "", "Lager", ""],                                     # alte Nr. gibt es schon
                 ["11.12.2026 10:17:00", "", "HM-0004", c["HM-0004"], "Erfassen", "Sonstiges (bitte in der Notiz)",
                  "", "", "", "Lampe"]]
    monkeypatch.setattr(hu, "webapp", lambda: "https://script.google.com/macros/s/X/exec")
    monkeypatch.setattr(hh, "_holen", lambda url, s: antworten)
    assert hh.einlesen("", True, H) == (3, "")
    gs = {x.nr: x for x in hk.geraete()}
    assert (gs["HM-0002"].art, gs["HM-0002"].haus, gs["HM-0002"].raum) == ("Stuhl Wellpoint", "11", "309")
    assert gs["HM-0003"].art == "Tisch elektrisch höhenverstellbar" and gs["HM-0003"].inv_alt == "122442"
    assert gs["HM-0004"].art == "Sonstiges" and gs["HM-0004"].bezeichnung == "Lampe"
    bs = list(reversed(hh.buchungen()))
    assert [b["status"] for b in bs] == ["ok", "pruefen", "ok"] and "doppelt erfasst" in bs[1]["grund"]
    assert bs[0]["text"] == "erfasst als Stuhl Wellpoint · Haus 11 · Raum 309"
    assert hh.einlesen("", True, H) == (0, "")                                   # nichts doppelt


def test_skript_schuetzt_antwortblatt():
    s = hu.APPS_SCRIPT
    assert "getSheetByName('Übersicht')" in s and "doGet" in s and "getSheets()[0];\n  sh.clearContents" not in s
