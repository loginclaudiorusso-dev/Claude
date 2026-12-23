"""4.28.1: Ein abgerechneter Abzug, der später entfällt, wird im nächsten offenen Monat gutgeschrieben. Erfunden."""

from datetime import date, datetime

import pytest

from modern import gebaeudereinigung_kern as gr
from modern import gr_austausch as ga
from modern import internat_reinigung as ir
from modern import reinigungskosten_kern as rk

HEUTE = date(2026, 12, 23)
JETZT = datetime(2026, 12, 23, 9)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    ir.plan_ablegen({m: {"wh": [], "gr": []} for m in ("2026-09", "2026-10", "2026-11", "2026-12")}, "GS", HEUTE, JETZT)
    yield tmp_path


def _reklamationen(*rs):
    v = gr.vorgaenge()
    v["reklamationen"] = [{"id": i, "standort": "GS", "raum": "", "art": "unterhalt", "abzug": b, "status": "offen",
                           "leistungsdatum": tag, "ticket": "", "beschreibung": "Flur"} for i, tag, b in rs]
    gr._schreiben(gr.VORGAENGE, v)
    ga.rueckmeldung_ablegen(JETZT)


def _ab(monat):
    return rk.aufstellung(monat, ["GS"], HEUTE)


def test_gutschrift_genau_einmal(ordner):
    _reklamationen(("R-1", "2026-10-05", "10.00"), ("R-2", "2026-10-06", "15.00"), ("R-3", "2026-11-04", "8.00"))
    rk.abschliessen("2026-10", ["GS"], HEUTE)
    gr.reklamation_abschliessen("R-1", "erfuellt", JETZT)
    gr.reklamation_abschliessen("R-3", "storniert", JETZT)               # November offen: Abzug entfällt einfach
    ga.rueckmeldung_ablegen(JETZT)
    assert _ab("2026-10").summen["abzuege"] == "25.00"
    nov = _ab("2026-11")
    assert nov.summen["abzuege"] == "-10.00" and nov.gesamt == "10.00"
    assert [z.kennung for z in nov.zeilen] == ["R-1|Gutschrift"] and "10/2026 entfällt (nachgeholt)" in nov.zeilen[0].text
    rk.abschliessen("2026-11", ["GS"], HEUTE)
    assert _ab("2026-11").summen["abzuege"] == "-10.00" and _ab("2026-12").zeilen == []
    with pytest.raises(ValueError, match="zuerst 11/2026"):
        rk.abschluss_aufheben("2026-10", "GS")
    rk.abschluss_aufheben("2026-11", "GS")
    rk.abschluss_aufheben("2026-10", "GS")
    assert _ab("2026-10").summen["abzuege"] == "15.00" and _ab("2026-11").zeilen == []


def test_nachgetragener_abzug_wird_nach_seinem_abschluss_gutgeschrieben(ordner):
    _reklamationen()
    rk.abschliessen("2026-10", ["GS"], HEUTE)
    _reklamationen(("R-1", "2026-10-05", "10.00"))
    rk.abschliessen("2026-11", ["GS"], HEUTE)                             # enthält R-1 als Nachtrag
    gr.reklamation_abschliessen("R-1", "storniert", JETZT)
    ga.rueckmeldung_ablegen(JETZT)
    dez = _ab("2026-12")
    assert [(z.kennung, z.betrag) for z in dez.zeilen] == [("R-1|Gutschrift", "-10.00")]
    assert "11/2026 entfällt (storniert)" in dez.zeilen[0].text


def test_nie_abgerechnet_keine_gutschrift(ordner):
    _reklamationen(("R-1", "2026-10-05", "10.00"))
    gr.reklamation_abschliessen("R-1", "erfuellt", JETZT)
    ga.rueckmeldung_ablegen(JETZT)
    rk.abschliessen("2026-10", ["GS"], HEUTE)
    assert _ab("2026-11").zeilen == [] and _ab("2026-10").summen["abzuege"] == "0.00"
