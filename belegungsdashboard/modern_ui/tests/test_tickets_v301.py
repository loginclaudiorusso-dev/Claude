"""3.1: Ticketsystem als Arbeitsübersicht – Stufen 3/5/7 (Notfall schneller, einstellbar), Bearbeiter mit Verlauf,
Status abgeleitet, Notiz; „Übernehmen“ macht zuständig; alte Daten bleiben gültig."""

from datetime import date

import pytest

from modern import qr_meldungen_kern as qm

MO = date(2026, 12, 7)


@pytest.fixture
def leer(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _speichern(*ms):
    from belegung import speicher

    speicher.schreiben(qm.DATEI, {"meldungen": list(ms)})


def test_alte_daten_ohne_neue_felder(leer):
    _speichern({"id": "a", "zeit": "2026-12-01T10:00", "zimmer_text": "2-101", "zimmer": "GS-2-101", "art_text": "",
                "text": "x", "art": "moebel", "status": "neu", "nr": 7})
    m = qm.meldungen()[0]
    assert m.nr == 7 and m.bearbeiter == "" and m.verlauf == [] and qm.status(m, {}) == "neu"


def test_zuweisen_wechsel_und_verlauf(leer, monkeypatch):
    monkeypatch.setattr(qm, "bearbeiter_liste", lambda: [("m.muster", "Mia Muster"), ("t.test", "Tom Test"),
                                                         (qm.FM, "FM / Hausmeister")])
    _speichern({"id": "a", "zeit": "2026-12-01T10:00", "zimmer": "GS-2-101", "art": "moebel", "status": "neu", "nr": 1})
    qm.zuweisen("a", "m.muster")
    qm.zuweisen("a", "t.test")
    qm.notiz_setzen("a", "FM kommt Donnerstag")
    m = qm.meldungen()[0]
    assert m.bearbeiter == "t.test" and m.bearbeiter_name == "Tom Test" and m.notiz == "FM kommt Donnerstag"
    was = [v["was"] for v in m.verlauf]
    assert was == ["zugewiesen an Mia Muster", "Bearbeiter gewechselt: Mia Muster → Tom Test", "Notiz: FM kommt Donnerstag"]
    assert all(v["zeit"] for v in m.verlauf)
    assert qm.status(m, {}) == "zugewiesen"
    with pytest.raises(ValueError):
        qm.zuweisen("a", "gibt.es.nicht")


def test_uebernehmen_macht_zustaendig(leer, monkeypatch):
    monkeypatch.setattr(qm, "ich", lambda: ("m.muster", "Mia Muster"))
    _speichern({"id": "a", "zeit": "2026-12-01T10:00", "zimmer": "GS-2-101", "art": "moebel", "status": "neu", "nr": 1})
    qm.uebernehmen("a", "moebel", "GS-2-101", MO)
    m = qm.meldungen()[0]
    assert m.bearbeiter == "m.muster" and qm.status(m) == "arbeit"
    assert [v["was"] for v in m.verlauf][-1] == "zuständig: Mia Muster (hat übernommen)"


def test_fristen_einstellbar_und_fortschritt(leer):
    m = qm.Meldung("a", "2026-12-03T10:00", "", "GS-2-101", "", "", "moebel")
    assert qm.prioritaet(m, MO, {}) == "bald"                                # 4 Tage
    qm.fristen_setzen({"bald": 2, "dringend": 4, "ueberfaellig": 6, "notfall_dringend": 1, "notfall_ueberfaellig": 2})
    assert qm.prioritaet(m, MO, {}, qm.fristen()) == "dringend"
    with pytest.raises(ValueError):
        qm.fristen_setzen({"bald": 5, "dringend": 4, "ueberfaellig": 6, "notfall_dringend": 1, "notfall_ueberfaellig": 2})
    assert qm.fortschritt(m, MO, qm.fristen()) == pytest.approx(4 / 6)
    assert qm.initialen("Mia Muster") == "MM" and qm.initialen("Muster, Mia") == "MM" and qm.initialen("") == "?"
