"""4.14: Archiv für Meldungen im Cockpit – automatisch (Tage, „gültig bis“) und von Hand, Wiederherstellen,
Aufbewahrung, Einstellungen nur für Administratoren. Erfundene Daten."""

import contextlib
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from belegung import neuigkeiten as nkh
from belegung import speicher
from modern import benutzer_kern as bk
from modern import kern
from modern import meldungen_archiv as ma
from modern import nachrichten_kern as nk

H = date(2026, 12, 17)
ADA = bk.Konto("ada", "Ada Admin", "admin", [])
GINA = bk.Konto("gina", "Gina Goslar", "mitarbeiter", ["GS"])


@pytest.fixture
def d(tmp_path, monkeypatch):
    from modern import netz_kern

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setattr(netz_kern, "sperre", contextlib.nullcontext)
    monkeypatch.setattr(netz_kern, "notieren", lambda *a, **k: None)
    wer = {"name": "Anna"}
    monkeypatch.setattr(nk, "ich", lambda: wer["name"])
    yield SimpleNamespace(pfad=tmp_path, wer=wer)
    bk.setzen(None)


def nachricht(zeit: datetime, betreff="Hallo", gelesen=("Anna", "Ben"), gueltig_bis="", erledigt=""):
    return nk.Nachricht("n" + betreff[:3], zeit.isoformat(timespec="minutes"), "Anna", betreff, "Text", [],
                        list(gelesen), erledigt, "", gueltig_bis)


# ---- Regel (rein) -----------------------------------------------------------------------------------------------------

def test_auto_tage_grenze():
    t = datetime(2026, 12, 1, 9, 0)
    assert ma.auto_seit(t, date(2026, 12, 14), 14) is None                        # 13 Tage: noch aktiv
    assert ma.auto_seit(t, date(2026, 12, 15), 14) == (date(2026, 12, 15), "automatisch nach 14 Tagen")
    assert ma.auto_seit(t, date(2026, 12, 30), 14)[0] == date(2026, 12, 15)       # seit wann: fest
    assert ma.auto_seit(t, date(2027, 6, 1), 0) is None                            # 0 = aus


def test_gueltig_bis():
    t = datetime(2026, 12, 16, 9, 0)
    assert ma.auto_seit(t, H, 14, gueltig_bis=date(2026, 12, 17)) is None         # heute noch gültig
    assert ma.auto_seit(t, H, 14, gueltig_bis=date(2026, 12, 18)) is None
    assert ma.auto_seit(t, H, 14, gueltig_bis=date(2026, 12, 16)) == (H, "gültig bis 16.12.2026")
    # beides: das frühere gilt
    alt = datetime(2026, 11, 1)
    assert ma.auto_seit(alt, H, 14, gueltig_bis=date(2026, 12, 10))[0] == date(2026, 11, 15)


def test_ungelesen_bleibt():
    assert ma.auto_seit(datetime(2026, 1, 1), H, 14, gueltig_bis=date(2026, 2, 1), ungelesen=True) is None


# ---- Nachrichten ------------------------------------------------------------------------------------------------------

def test_nachrichten_automatisch_und_von_hand(d, monkeypatch):
    alt = nachricht(datetime.now() - timedelta(days=20), "Alt")
    neu = nachricht(datetime.now() - timedelta(days=2), "Neu")
    ungelesen = nachricht(datetime.now() - timedelta(days=40), "Ungelesen", gelesen=("Anna",))
    abgelaufen = nachricht(datetime.now() - timedelta(days=1), "Gültig", gueltig_bis=(date.today() - timedelta(days=1))
                           .isoformat())
    nk._schreiben([alt, neu, ungelesen, abgelaufen], "Test")
    assert {n.betreff for n in nk.offene()} == {"Neu", "Ungelesen"}
    assert {e.titel for e in ma.archiv()} == {"Alt", "Gültig"}
    gruende = {e.titel: e.grund for e in ma.archiv()}
    assert gruende["Alt"] == "automatisch nach 14 Tagen" and gruende["Gültig"].startswith("gültig bis")
    # von Hand
    ma.archivieren("nachricht", neu.id)
    assert {n.betreff for n in nk.offene()} == {"Ungelesen"}
    e = next(e for e in ma.archiv() if e.titel == "Neu")
    assert e.grund == "von Hand (Anna)" and e.am == date.today()


def test_wiederherstellen_haelt_aktiv(d):
    alt = nachricht(datetime.now() - timedelta(days=20), "Alt")
    nk._schreiben([alt], "Test")
    assert nk.offene() == []
    ma.wiederherstellen("nachricht", alt.id)
    assert [n.betreff for n in nk.offene()] == ["Alt"]                             # trotz Auto-Regel aktiv
    ma.archivieren("nachricht", alt.id)                                            # wieder von Hand ins Archiv
    assert nk.offene() == []


def test_antwort_setzt_zeit_zurueck(d):
    alt = nachricht(datetime.now() - timedelta(days=20), "Alt")
    nk._schreiben([alt], "Test")
    d.wer["name"] = "Ben"
    nk.antworten(alt.id, "Noch aktuell?")
    assert [n.betreff for n in nk.offene()] == ["Alt"]


def test_auto_aus(d):
    speicher.einstellung_setzen(ma.EINSTELLUNG, {"auto_tage": 0, "aufheben_tage": 90})
    nk._schreiben([nachricht(datetime.now() - timedelta(days=400), "Uralt")], "Test")
    assert [n.betreff for n in nk.offene()] == ["Uralt"]


def test_neue_nachricht_gueltig_bis(d):
    with pytest.raises(ValueError, match="Vergangenheit"):
        nk.schreiben("Test", "Text", date.today() - timedelta(days=1))
    nk.schreiben("Aushang", "Bis Freitag", date.today() + timedelta(days=3))
    assert nk.offene()[0].gueltig_bis == (date.today() + timedelta(days=3)).isoformat()


def test_aufbewahrung_nachrichten(d):
    speicher.einstellung_setzen(ma.EINSTELLUNG, {"auto_tage": 14, "aufheben_tage": 30})
    sehr_alt = nachricht(datetime.now() - timedelta(days=60), "Sehr alt")   # seit 46 Tagen im Archiv → weg
    alt = nachricht(datetime.now() - timedelta(days=20), "Alt")             # seit 6 Tagen im Archiv → bleibt
    nk._schreiben([sehr_alt, alt], "Test")
    assert {n.betreff for n in nk.alle()} == {"Alt"}


# ---- Neuigkeiten (Datei des Hauptprogramms bleibt unverändert) --------------------------------------------------------

def test_neuigkeiten_archivieren(d):
    nkh.hinzufuegen("Reinigung offen", "info")
    nkh.hinzufuegen("Termin heute", "warnung")
    vorher = speicher.pfad(nkh.DATEI).read_text(encoding="utf-8")
    liste, ungelesen = kern.neuigkeiten()
    assert len(liste) == 2 and ungelesen == 2
    nid = next(n.id for n in liste if n.text == "Termin heute")
    ma.archivieren("neuigkeit", nid)
    assert speicher.pfad(nkh.DATEI).read_text(encoding="utf-8") == vorher          # Hauptprogramm-Datei unverändert
    liste, ungelesen = kern.neuigkeiten()
    assert [n.text for n in liste] == ["Reinigung offen"] and ungelesen == 1
    assert [e.titel for e in ma.archiv(quelle="neuigkeit")] == ["Termin heute"]
    ma.wiederherstellen("neuigkeit", nid)
    assert len(kern.neuigkeiten()[0]) == 2
    with pytest.raises(ValueError):
        ma.archivieren("neuigkeit", "gibtsnicht")


def test_neuigkeiten_automatisch_und_aufraeumen(d):
    nkh.hinzufuegen("Alte Meldung", "info")
    alle = nkh.laden()
    alle[0].zeit = datetime.now() - timedelta(days=200)
    nkh._schreiben(alle)
    nkh.hinzufuegen("Frisch", "info")
    assert [n.text for n in kern.neuigkeiten()[0]] == ["Frisch"]
    assert ma.aufraeumen() == 1                                                    # 186 Tage im Archiv > 90
    assert [n.text for n in nkh.laden()] == ["Frisch"]


def test_archiv_filter(d):
    nk._schreiben([nachricht(datetime.now() - timedelta(days=20), "Heizung defekt"),
                   nachricht(datetime.now() - timedelta(days=30), "Schlüssel")], "Test")
    nkh.hinzufuegen("Alte Neuigkeit", "info")
    nid = nkh.laden()[0].id
    ma.archivieren("neuigkeit", nid)
    assert len(ma.archiv()) == 3
    assert [e.titel for e in ma.archiv(suche="heizung")] == ["Heizung defekt"]
    assert [e.quelle for e in ma.archiv(quelle="neuigkeit")] == ["neuigkeit"]
    assert [e.titel for e in ma.archiv(seit=date.today() - timedelta(days=10))] != []
    assert "Schlüssel" not in [e.titel for e in ma.archiv(seit=date.today() - timedelta(days=10))]


# ---- KI-Meldungen -----------------------------------------------------------------------------------------------------

def test_ki_meldungen_archiv(d, monkeypatch):
    from modern import ki_feed as kf
    from modern import ki_kern as kk

    monkeypatch.setattr(kk, "an", lambda: True)
    jetzt = datetime.now()
    e1 = kf.neu_eintrag("a", "belegung", "3 Planungen mit Konflikt", "Regel", jetzt=jetzt)
    e2 = kf.neu_eintrag("b", "belegung", "Alt", "Regel", jetzt=jetzt - timedelta(days=15))
    speicher.schreiben(kf.DATEI, [e1, e2])
    assert [e["titel"] for e in kf.sichtbar()] == ["3 Planungen mit Konflikt"]     # 15 Tage alt → Archiv
    ma.archivieren("ki", e1["id"])
    assert kf.sichtbar() == []
    assert {e.titel for e in ma.archiv(quelle="ki")} == {"3 Planungen mit Konflikt", "Alt"}
    ma.wiederherstellen("ki", e2["id"])
    assert [e["titel"] for e in kf.sichtbar()] == ["Alt"]


# ---- Einstellungen ----------------------------------------------------------------------------------------------------

def test_einstellungen_nur_admin(d, monkeypatch):
    monkeypatch.setattr(bk, "konten", lambda: [ADA, GINA])
    bk.setzen(GINA)
    with pytest.raises(ValueError, match="Administrator"):
        ma.einstellungen_setzen(7, 30)
    bk.setzen(ADA)
    with pytest.raises(ValueError):
        ma.einstellungen_setzen(-1, 30)
    with pytest.raises(ValueError):
        ma.einstellungen_setzen(7, 0)
    assert "7 Tagen" in ma.einstellungen_setzen(7, 30)
    assert ma.einstellungen() == {"auto_tage": 7, "aufheben_tage": 30}
    assert "aus" in ma.einstellungen_setzen(0, 30)


def test_einstellungen_standard_und_kaputt(d):
    assert ma.einstellungen() == ma.STANDARD
    speicher.einstellung_setzen(ma.EINSTELLUNG, {"auto_tage": "x", "aufheben_tage": -5})
    assert ma.einstellungen() == {"auto_tage": 14, "aufheben_tage": 1}
