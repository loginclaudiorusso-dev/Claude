"""3.0: QR-Meldungen mit Ampel – grün (neu), orange ab 3 Tagen, rot nach 5 Arbeitstagen, solange nicht beantwortet;
Haken „beantwortet“; erneute Meldung zur selben Sache zählt ab der ersten; „Schon einmal gemeldet?“ aus dem Formular."""

from datetime import date

import pytest

from modern import qr_meldungen_kern as qm

MO = date(2026, 12, 7)          # Montag


@pytest.fixture
def leer(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _m(zeit, **k):
    art = k.pop("art", "moebel")                       # 3.1: keine Notfall-Art (Heizung wäre Notfall)
    return qm.Meldung(k.pop("id", "x"), zeit, "2-101", "GS-2-101", "Möbel", "Schrank klemmt", art, **k)


def test_arbeitstage_und_stufen():
    assert qm.arbeitstage(date(2026, 12, 4), MO) == 1                       # (Hilfsfunktion bleibt)
    assert qm.ampel(_m("2026-12-06T10:00"), MO, {}) == "normal"
    assert qm.ampel(_m("2026-12-04T10:00"), MO, {}) == "bald"               # 3 Tage
    assert qm.ampel(_m("2026-12-02T10:00"), MO, {}) == "dringend"           # 5 Tage
    assert qm.ampel(_m("2026-11-30T10:00"), MO, {}) == "ueberfaellig"       # 7 Tage
    assert qm.ampel(_m("2026-11-30T10:00", beantwortet="2026-12-01"), MO, {}) == ""
    assert qm.ampel(_m("2026-11-30T10:00", status="verworfen"), MO, {}) == ""
    assert qm.ampel(_m("2026-12-06T10:00", art="heizung"), MO, {}) == "dringend"     # Notfall-Art: ab Tag 1
    assert qm.alter_text(_m("2026-12-04T10:00"), MO) == "3 Tage"


def test_wiederholung_zaehlt_ab_der_ersten():
    alt = {"id": "a", "zeit": "2026-11-27T09:00", "zimmer": "GS-2-101", "art": "heizung", "nr": 12,
           "beantwortet": "2026-11-30"}
    neu = {"id": "b", "zeit": "2026-12-07T08:00", "zimmer": "GS-2-101", "art": "heizung", "nr": 15}
    anders = {"id": "c", "zeit": "2026-12-07T08:30", "zimmer": "GS-3-201", "art": "heizung", "nr": 16, "erneut": "Ja"}
    assert qm.wiederholungen_markieren([alt, neu, anders], ["b", "c"]) == 2
    assert neu["wiederholt"] == 12 and neu["seit"] == "2026-11-27T09:00"
    assert "erneut gemeldet – zuerst Nr. 12 vom 27.11." in neu["hinweis"] and "als beantwortet abgehakt" in neu["hinweis"]
    assert "wiederholt" not in anders and "laut Formular schon einmal gemeldet" in anders["hinweis"]
    m = qm.Meldung("b", neu["zeit"], "2-101", "GS-2-101", "", "", "heizung", wiederholt=12, seit=neu["seit"])
    assert qm.ampel(m, MO, {}) == "ueberfaellig"                             # neu eingegangen – aber schon überfällig


def test_beantworten_und_formularspalte(leer):
    from belegung import speicher

    speicher.schreiben(qm.DATEI, {"meldungen": [qm.asdict(_m("2026-12-01T10:00", id="m1", nr=1))]})
    qm.beantworten("m1", True, MO)
    assert qm.meldungen()[0].beantwortet == "2026-12-07"
    qm.beantworten("m1", False, MO)
    assert qm.meldungen()[0].beantwortet == ""
    sp = qm.spalten_finden(["ID", "Startzeit", "Fertigstellungszeit", "Zimmer", "Haben Sie das schon einmal gemeldet?",
                            "Was ist passiert?"])
    assert sp["erneut"] == 4 and sp["text"] == 5
    r = qm.mail_parsen("INNTERNAT-QR", "INNTERNAT-QR\nID: 7\nZimmer: 2-101\nBeschreibung: kalt\nSchon gemeldet: Ja\nENDE")
    assert r is not None and r.erneut == "Ja"


def test_prognose_verdichten_und_fenster():
    from types import SimpleNamespace as NS

    from modern import prognose_diagramm as pd_

    zs = [NS(monat=date(2026, m, 1), art="ist" if m < 12 else "laufend", erwartet=100.0 + m, lo80=None, hi80=None,
             lo95=None, hi95=None) for m in range(1, 13)]
    werte = [100.0 + m for m in range(1, 13)]
    ist = [m < 12 for m in range(1, 13)]
    q, w, i = pd_.verdichten(zs, werte, ist, "quartal")
    assert [x.monat.month for x in q] == [1, 4, 7, 10] and w[0] == 102.0 and i == [True, True, True, False]
    assert pd_.periode_text(q[3].monat, "quartal") == "Q4 2026" and pd_.periode_text(q[3].monat, "jahr") == "2026"
    assert pd_.gf_fenster(q, i, date(2026, 12, 7), 0, 1, "quartal") == (0, 3, 4)       # 0 = alles
    assert pd_.gf_fenster(zs, ist, date(2026, 12, 7), 3, 12) == (8, 11, 12)
