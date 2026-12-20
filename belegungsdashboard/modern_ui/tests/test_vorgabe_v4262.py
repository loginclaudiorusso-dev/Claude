"""4.26.2: Kostensätze aus einer Vorgabe-Datei im Paket – nur leere Sätze, einmalig, nie überschreiben. Erfundene Werte."""

import json

import pytest

from modern import gr_zugriff as gz
from modern import reinigungskosten_kern as rk


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path


def _vorgabe(tmp_path, vid="v1"):
    p = tmp_path / "vorgabe.json"
    p.write_text(json.dumps({"id": vid, "grundreinigung": {"saetze": {"einzel": "17.375", "doppel": "17.375",
                                                                       "gaeste": "26.5"}},
                             "wasserhygiene": {"stundensatz": "40.50", "minuten": 5},
                             "unterhalt": {"satz": "3.1234"}}), encoding="utf-8")
    return p


def test_vorgabe_fuellt_leere_saetze_einmalig(ordner):
    p = _vorgabe(ordner)
    assert "Grundreinigung Einzelzimmer" in rk.vorgabe_uebernehmen(p)
    s = rk.saetze()
    assert s["grundreinigung"]["saetze"] == {"einzel": "17.375", "doppel": "17.375", "gaeste": "26.50", "mieter": ""}
    assert s["wasserhygiene"]["preis"] == "3.375" and s["wasserhygiene"]["minuten"] == 5
    assert s["unterhalt"]["satz"] == "3.1234"
    assert rk.vorgabe_uebernehmen(p) == ""                          # nur einmal


def test_vorgabe_ueberschreibt_nichts_und_bleibt_nach_dem_speichern_erledigt(ordner, monkeypatch):
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    rk.saetze_setzen({"grundreinigung": {"saetze": {"einzel": "50", "doppel": "", "gaeste": "", "mieter": "9"},
                                         "zaehlweise": "zimmer_tag"}})
    p = _vorgabe(ordner)
    rk.vorgabe_uebernehmen(p)
    gs = rk.saetze()["grundreinigung"]["saetze"]
    assert gs["einzel"] == "50.00" and gs["doppel"] == "17.375" and gs["mieter"] == "9.00"
    rk.saetze_setzen({"unterhalt": {"satz": ""}})                    # bewusst geleert
    assert rk.vorgabe_uebernehmen(p) == "" and rk.saetze()["unterhalt"]["satz"] == ""
    assert "Unterhalt" in rk.vorgabe_uebernehmen(_vorgabe(ordner, "v2"))   # neue Vorgabe → wieder einmal


def test_ohne_oder_kaputte_vorgabe_nichts(ordner):
    assert rk.vorgabe_uebernehmen(ordner / "fehlt.json") == ""
    (ordner / "kaputt.json").write_text("{", encoding="utf-8")
    assert rk.vorgabe_uebernehmen(ordner / "kaputt.json") == ""
    assert not rk._pfad().exists()
