"""2.5: Checkliste für Anreisen – Punkte je Art und Standort, Haken mit wer/wann, Zimmerabnahme mit Teilpunkten,
Defekt-Prüfung automatisch, Erinnerung am Vortag (bald) und Anreisetag (dringend), Stammblätter vorn."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

import pytest

from modern import anreise_checkliste as ac
from modern import menueband as mb

H = date(2026, 12, 5)


@pytest.fixture
def leer(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _b(s, gruppe, tage):
    return NS(schluessel=s, name=f"Muster, {s}", gruppe=gruppe, von=H + timedelta(days=tage))


def test_punkte_je_art_und_standort():
    ids = lambda art, ort: [v.id for v in ac.vorlagen_fuer(art, ort)]  # noqa: E731
    assert "stammblatt" in ids("UWT", "GS") and "stammblatt" not in ids("Gast", "GS")
    assert "abnahme" in ids("Gast", "GS") and "abnahme" not in ids("Reha", "GS")
    assert "pforte" in ids("Reha", "GS") and "pforte" not in ids("Reha", "BP")       # Pforte nur in Goslar
    assert ac.art_von("RVL") == "Reha" and ac.art_von("EMR") == ac.art_von("ASS") == "EMR/Assessment"


def test_defekt_automatisch():
    p = {x.id: x for x in ac.punkte("Reha", "GS", None, "6-101", "")}["defekt"]
    assert p.erledigt and p.auto
    p = {x.id: x for x in ac.punkte("Reha", "GS", None, "6-101", "Schloss")}["defekt"]
    assert not p.erledigt and "Schloss" in p.hinweis
    assert not {x.id: x for x in ac.punkte("Reha", "GS", None, "", "")}["defekt"].erledigt


def test_haken_abnahme_und_erinnerung(leer):
    bedarf = [_b("u1", "UWT", 1), _b("g1", "Gast", 0), _b("r1", "Reha", 1), _b("weit", "Reha", 9)]
    es = ac.eintraege(bedarf, lambda p: "", H, "GS")
    assert [e.person for e in es] == ["g1", "r1", "u1"]                     # 9 Tage voraus: nicht in der Liste
    heute, morgen = ac.faellig(es, H)
    assert [e.person for e in heute] == ["g1"] and {e.person for e in morgen} == {"r1", "u1"}
    assert ac.erinnerung_titel(morgen, "morgen") == "Stammblätter für 1 UWT-Anreise morgen noch nicht ausgedruckt"
    assert ac.erinnerung_text(morgen).startswith("1× Stammblätter ausgedruckt (UWT)")
    assert ac.gaeste_titel(ac.gaeste_offen(heute), H) == "Gästezimmer abnehmen: 1 heute"     # 2.6: eigene Meldung

    k = ac.schluessel("g1", H)
    ac.setzen(k, "zimmer", True)
    for tid, _t in ac.ABNAHME[:-1]:
        ac.teil_setzen(k, "abnahme", tid, True)
    e = ac.eintraege(bedarf, lambda p: "", H, "GS")[0]
    ab = {p.id: p for p in e.punkte}["abnahme"]
    assert not ab.erledigt and ab.hinweis == "9 von 10 geprüft"              # erst alle Teilpunkte = erledigt
    ac.teil_setzen(k, "abnahme", ac.ABNAHME[-1][0], True)
    e = ac.eintraege(bedarf, lambda p: "", H, "GS")[0]
    je = {p.id: p for p in e.punkte}
    assert je["abnahme"].erledigt and je["zimmer"].am and "abnahme" not in [p.id for p in e.pflicht_offen]
    ac.setzen(k, "pforte", True, entfaellt=True)
    e = ac.eintraege(bedarf, lambda p: "", H, "GS")[0]
    assert {p.id: p for p in e.punkte}["pforte"].erledigt


def test_menueband_und_rechte():
    from modern import rechte_kern as rk

    r = {r.key: r for r in mb.reiter({}, leitung=True)}["anreisen"]
    namen = [p.text.replace("\xad", "") for g in r.gruppen for p in g.punkte]
    assert "Checkliste" not in namen and "Zuteilen" in namen           # 2.8: Umschalter in „Zuteilen“
    assert rk.MODUL_RECHT["anreise_checkliste"] == "anreisen"
