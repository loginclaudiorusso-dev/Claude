"""2.6: Gäste-Zimmerabnahme ist immer eine Dringend-Meldung (Vortag und Anreisetag); die übrigen Punkte kommen als
normale Meldung (bald) – Stammblätter vorn."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

from modern import anreise_checkliste as ac
from modern import kern

H = date(2026, 12, 5)


def _b(s, gruppe, tage):
    return NS(schluessel=s, name=f"Muster, {s}", gruppe=gruppe, von=H + timedelta(days=tage))


def test_gaeste_eigene_meldung(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    es = ac.eintraege([_b("g1", "Gast", 1), _b("g2", "Gast", 0), _b("u1", "UWT", 1)], lambda p: "", H, "GS")
    gs = ac.gaeste_offen(es)
    assert {e.person for e in gs} == {"g1", "g2"}
    assert ac.gaeste_titel(gs, H) == "Gästezimmer abnehmen: 1 heute, 1 morgen"
    assert "0 von 10 geprüft" in ac.gaeste_text(gs, H) and "noch kein Zimmer" in ac.gaeste_text(gs, H)
    rest = ac.uebrige_offen(es)
    assert ac.erinnerung_titel(rest, "morgen").startswith("Stammblätter für 1 UWT-Anreise")
    assert "Zimmerabnahme" not in ac.erinnerung_text(rest)


def test_karten_stufen(monkeypatch):
    e_gast = ac.Eintrag("g|x", "g", "Gast, Pia", "Gast", H + timedelta(days=1), "",
                        ac.punkte("Gast", "GS", None, "", ""))
    e_reha = ac.Eintrag("r|x", "r", "Reha, Ida", "Reha", H, "", ac.punkte("Reha", "GS", None, "", ""))
    monkeypatch.setattr(ac, "aus_stand", lambda *a, **k: [e_gast, e_reha])
    ks = {k.id: k for k in kern.checkliste_karten(object(), H)}
    assert ks["checkliste_gast"].stufe == "dringend"                 # schon am Vortag dringend
    assert ks["checkliste"].stufe == "bald"                          # übrige: auch am Anreisetag nicht rot
    assert "heute und morgen" in ks["checkliste"].titel
