"""4.12: Chat – Standort-Kanäle nur für den eigenen Standort, private Chats nur für die beiden, Löschen (eigene
Beiträge, ganzer Chat), Reaktionen und Antworten; Rolle Vorgesetzte/r (alles am eigenen Standort). Erfundene Namen."""

import contextlib
from datetime import datetime

import pytest

from modern import benutzer_kern as bk
from modern import chat_kern as ck
from modern import rechte_kern as rk

T = datetime(2026, 12, 15, 9, 0)
ADA = bk.Konto("ada", "Ada Admin", "admin", [])
VERA = bk.Konto("vera", "Vera Vorgesetzt", "vorgesetzt", ["GS"])
GINA = bk.Konto("gina", "Gina Goslar", "mitarbeiter", ["GS"])
BEN = bk.Konto("ben", "Ben Pyrmont", "mitarbeiter", ["BP"])
ALLE_KONTEN = [ADA, VERA, GINA, BEN]


@pytest.fixture
def ordner(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from modern import netz_kern, standort_kern

    monkeypatch.setattr(netz_kern, "basis", lambda: tmp_path)
    monkeypatch.setattr(netz_kern, "sperre", contextlib.nullcontext)
    monkeypatch.setattr(standort_kern, "aktiv", lambda: SimpleNamespace(kurz="GS", name="Goslar"))
    gemerkt = {}
    monkeypatch.setattr(netz_kern, "persoenlich", lambda name, standard=None, **k: gemerkt.get(name, standard))
    monkeypatch.setattr(netz_kern, "persoenlich_setzen", lambda name, wert, **k: gemerkt.__setitem__(name, wert))
    monkeypatch.setattr(bk, "konten", lambda: list(ALLE_KONTEN))
    yield tmp_path
    bk.setzen(None)


def als(k):
    bk.setzen(k)


def test_standort_kanaele(ordner):
    als(GINA)
    assert list(ck.kanaele()) == ["alle", "GS"]
    ck.senden("GS", "Nur Goslar", jetzt=T)
    als(BEN)
    assert list(ck.kanaele()) == ["alle", "BP"]
    with pytest.raises(ValueError, match="nicht sehen"):
        ck.beitraege("GS")
    with pytest.raises(ValueError, match="nicht sehen"):
        ck.senden("GS", "rein ins Goslar-Chat", jetzt=T)
    assert "GS" not in ck.ungelesen()
    als(ADA)
    assert list(ck.kanaele())[:4] == ["alle", "GS", "BP", "WE"]
    assert [b.text for b in ck.beitraege("GS")] == ["Nur Goslar"]


def test_privat_nur_fuer_die_beiden(ordner):
    als(VERA)
    assert ("gina", "Gina Goslar") in ck.partner() and ("ben", "Ben Pyrmont") not in ck.partner()  # anderer Standort
    k = ck.privat_kanal("vera", "gina")
    ck.senden(k, "Kurz unter uns", jetzt=T)
    assert ck.kanaele()[k] == "🔒 Gina Goslar"
    als(GINA)
    assert ck.kanaele()[k] == "🔒 Vera Vorgesetzt" and [b.text for b in ck.ungelesen()[k]] == ["Kurz unter uns"]
    ck.senden(k, "Gern", jetzt=T.replace(minute=1))
    for fremd in (ADA, BEN):                                           # auch der Administrator liest nicht mit
        als(fremd)
        assert k not in ck.kanaele()
        with pytest.raises(ValueError):
            ck.beitraege(k)
    als(BEN)
    with pytest.raises(ValueError):
        ck.senden(ck.privat_kanal("ben", "gina"), "Hallo Goslar")       # kein gemeinsamer Standort
    assert ("ada", "Ada Admin") in ck.partner()                         # den Administrator erreicht jeder
    als(None)
    assert ck.partner() == [] and ck.ich_id() == ""                     # ohne Konto keine privaten Chats


def test_loeschen(ordner):
    als(GINA)
    b1 = ck.senden("GS", "eigene Nachricht", jetzt=T)
    als(VERA)
    b2 = ck.senden("GS", "von Vera", jetzt=T.replace(minute=1))
    b3 = ck.senden("alle", "an alle", jetzt=T.replace(minute=2))
    als(GINA)
    with pytest.raises(ValueError, match="Fremde"):
        ck.loeschen(b2.id)
    ck.loeschen(b1.id)                                                  # eigene immer
    assert [b.text for b in ck.beitraege("GS")] == ["von Vera"]
    with pytest.raises(ValueError):
        ck.verlauf_loeschen("GS")
    als(VERA)                                                           # Vorgesetzte: eigener Standort
    assert ck.darf_verwalten("GS") and not ck.darf_verwalten("alle") and not ck.darf_verwalten("BP")
    assert ck.verlauf_loeschen("GS") == "Chat gelöscht (1 Beiträge)" and ck.beitraege("GS") == []
    with pytest.raises(ValueError):
        ck.verlauf_loeschen("alle")
    als(ADA)
    ck.loeschen(b3.id)
    assert ck.beitraege("alle") == []
    # privat: jede der beiden Personen löscht den ganzen Chat
    als(GINA)
    k = ck.privat_kanal("gina", "vera")
    ck.senden(k, "privat 1", jetzt=T)
    als(VERA)
    ck.senden(k, "privat 2", jetzt=T)
    als(GINA)
    assert ck.verlauf_loeschen(k) == "Chat gelöscht (2 Beiträge)"
    als(VERA)
    assert k not in ck.kanaele()


def test_reaktionen_und_antworten(ordner):
    als(GINA)
    frage = ck.senden("GS", "Wer hat Dienst?", jetzt=T)
    als(VERA)
    antwort = ck.senden("GS", "Ich", jetzt=T.replace(minute=1), antwort=frage.id)
    ck.reagieren(frage.id, "👍")
    als(GINA)
    ck.reagieren(frage.id, "👍")
    ck.reagieren(antwort.id, "✅")
    bs = {b.id: b for b in ck.beitraege("GS")}
    assert bs[antwort.id].antwort == frage.id and sorted(bs[frage.id].reaktionen["👍"]) == ["gina", "vera"]
    ck.reagieren(frage.id, "👍")                                         # zweites Mal: zurücknehmen
    assert ck.beitraege("GS")[0].reaktionen == {"👍": ["vera"]}
    with pytest.raises(ValueError):
        ck.reagieren(frage.id, "🤡")
    als(BEN)
    with pytest.raises(ValueError):
        ck.reagieren(frage.id, "👍")                                     # fremder Standort
    als(GINA)
    assert ck.senden("GS", "Antwort ins Leere", jetzt=T, antwort="gibtsnicht").antwort == ""


def test_eigen_und_alte_beitraege(ordner):
    alt = ck.Beitrag("1", "2026-12-15T08:00:00", "Gina Goslar", "GS", "von früher")      # vor 4.12: ohne Kennung
    assert ck.ist_eigen(alt, "Gina Goslar", "gina") and not ck.ist_eigen(alt, "Vera", "vera")
    neu = ck.Beitrag("2", "2026-12-15T08:00:00", "Gina Goslar", "GS", "x", von_id="gina")
    assert ck.ist_eigen(neu, "anderer Name", "gina")


def test_rolle_vorgesetzt(monkeypatch):
    assert "vorgesetzt" in bk.ROLLEN and bk.ROLLEN["mitarbeiter"] == "Anwender/in"
    r = rk.von_konto(VERA)
    assert set(rk.KEYS) - {"gr_admin"} <= r and "gr_admin" not in r         # alles am Standort, außer GR-Admin
    assert VERA.erlaubt() == ["GS"] and not VERA.admin
    assert rk.verwaltung_sichtbar(VERA) and rk.darf("strategisch", VERA)
    from modern import gr_zugriff as gz

    assert gz.rolle(VERA) == "vorgesetzt" and gz.standorte(VERA) == ["GS"]
    monkeypatch.setattr(bk, "eingerichtet", lambda: True)
    bk.setzen(VERA)
    with pytest.raises(ValueError, match="Administrator"):                   # heikle Aufgaben bleiben beim Admin
        bk._admin_noetig()
    with pytest.raises(ValueError, match="Administrator"):
        bk.admin_pruefen("Die Sicherung zurückspielen")
    bk.setzen(None)
