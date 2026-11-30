"""1.80: Zimmer-Aushang – Standard nur „Etwas kaputt?“ + Internatsordnung (2 QR-Codes, größer); Hausordnung im Flur."""

import pytest

from modern import hausordnung_kern as hk
from modern import qr_meldungen_kern as qm

LINKS = {"hausordnung": "https://example.org/ho", "internatsordnung": "https://example.org/io"}
FORM = "https://forms.example/r?Zimmer=ZIMMER"


@pytest.fixture
def leer(monkeypatch):
    daten = {}
    monkeypatch.setattr(hk, "_lesen", lambda: dict(daten))
    monkeypatch.setattr(hk, "_schreiben", lambda d: (daten.clear(), daten.update(d)))
    monkeypatch.setattr(qm, "_lesen", lambda: {})
    monkeypatch.setattr("modern.kern._schritt", lambda t, fn, dateien: fn())
    return daten


def test_standard_nur_internatsordnung(leer):
    assert hk.zimmer_ordnungen() == ["internatsordnung"]
    h = hk.zimmer_aushang_html(FORM, [("GS-6-406", "6-406")], LINKS)
    assert "Internatsordnung" in h and "Hausordnung" not in h and h.count("<svg") == 2
    assert "width:60mm" in h                                           # zwei Codes → größer


def test_auswahl_gespeichert(leer):
    hk.zimmer_ordnungen_setzen(["hausordnung", "internatsordnung", "x"])
    assert hk.zimmer_ordnungen() == ["hausordnung", "internatsordnung"]
    assert hk.zimmer_aushang_html(FORM, [("GS-6-406", "6-406")], LINKS).count("<svg") == 3
    hk.zimmer_ordnungen_setzen([])
    h = hk.zimmer_aushang_html(FORM, [("GS-6-406", "6-406")], LINKS)
    assert h.count("<svg") == 1 and "width:70mm" in h
    assert "Hausordnung" in hk.aushang_html(LINKS) and "Internatsordnung" in hk.aushang_html(LINKS)   # Flur: beide
