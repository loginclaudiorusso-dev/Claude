"""4.23: KI-Assistent – Verläufe (nur dieser PC, je Konto), Anheften, Umbenennen, Löschen, Gruppen, Suche, Grenzen,
Schnellzugriff im Umfang des Assistenten, Hauptzahl. Erfundene Fragen."""

from datetime import date, datetime, timedelta

import pytest

from modern import assistent_ui as aui
from modern import assistent_verlauf as av

T = datetime(2026, 12, 17, 10, 0)


@pytest.fixture
def lokal(monkeypatch, tmp_path):
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    yield tmp_path


def test_titel():
    assert av.titel_aus("  Wie ist die Belegung heute?  ") == "Wie ist die Belegung heute"
    lang = av.titel_aus("Wie viele Plätze sind im kommenden Frühjahr in allen drei Häusern zusammen noch frei?")
    assert len(lang) <= av.TITEL_LAENGE and lang.endswith(" …")
    assert av.titel_aus("") == "Neues Gespräch"


def test_nachrichten_grenze_und_vorschlaege():
    g = av.neu("Frage", T)
    for i in range(av.MAX_NACHRICHTEN + 5):
        av.anhaengen(g, "nutzer", f"F{i}", T)
    assert len(g["nachrichten"]) == av.MAX_NACHRICHTEN and g["nachrichten"][0]["text"] == "F5"
    av.anhaengen(g, "assistent", "**12** frei", T, "aus den Daten berechnet", [["a"], [1]], ["a", "b", "c", "d", "e"])
    assert g["nachrichten"][-1]["vorschlaege"] == ["a", "b", "c", "d"]
    assert av.fuer_ki(g)[-1] == ("assistant", "**12** frei")


def test_grenze_verdraengt_aelteste_nicht_angeheftete():
    liste = []
    alt = av.neu("ganz alt", T - timedelta(days=100))
    alt["angeheftet"] = True
    liste = av.einfuegen(liste, alt)
    for i in range(av.MAX_GESPRAECHE):
        liste = av.einfuegen(liste, av.neu(f"F{i}", T + timedelta(minutes=i)))
    assert len(liste) == av.MAX_GESPRAECHE and any(g["id"] == alt["id"] for g in liste)
    assert not any(g["titel"] == "F0" for g in liste)


def test_gruppieren_und_suchen():
    def g(titel, tage, pin=False, text=""):
        x = av.neu(titel, T - timedelta(days=tage))
        x["angeheftet"] = pin
        if text:
            av.anhaengen(x, "assistent", text, T - timedelta(days=tage))
        return x
    liste = [g("heute", 0), g("gestern", 1), g("woche", 4), g("alt", 30), g("pin", 30, True, "Prognose März")]
    gr = av.gruppieren(liste, T.date())
    assert [k for k, _v in gr] == ["Angepinnt", "Heute", "Gestern", "Diese Woche", "Älter"]
    assert [x["titel"] for x in gr[0][1]] == ["pin"]
    assert [x["titel"] for x in av.suchen(liste, "prognose MÄRZ")] == ["pin"]
    assert av.suchen(liste, "") == liste


def test_speichern_anheften_umbenennen_loeschen(lokal):
    g = av.neu("Belegung heute", T)
    av.anhaengen(g, "nutzer", "Belegung heute", T)
    av.ablegen(g)
    av.ablegen(av.neu("Zweite", T + timedelta(minutes=1)))
    assert [x["titel"] for x in av.alle()] == ["Zweite", "Belegung heute"]
    av.anheften(g["id"], True)
    av.umbenennen(g["id"], "  Meine   Belegung ")
    x = av.gespraech(g["id"])
    assert x["angeheftet"] and x["titel"] == "Meine Belegung"
    with pytest.raises(ValueError):
        av.umbenennen(g["id"], "  ")
    av.loeschen(g["id"])
    assert av.gespraech(g["id"]) is None and len(av.alle()) == 1
    assert (lokal / "lokal" / av.DATEI).exists() and not (lokal / "daten" / av.DATEI).exists()   # nur dieser PC


def test_je_konto_getrennt(lokal):
    from modern import benutzer_kern as bk

    av.ablegen(av.neu("ohne Konto", T))
    bk.setzen(bk.Konto("k1", "Kim Probe", "mitarbeiter", ["GS"], rechte=["operativ"]))
    try:
        assert av.alle() == []
        av.ablegen(av.neu("mit Konto", T))
        assert [x["titel"] for x in av.alle()] == ["mit Konto"]
    finally:
        bk.setzen(None)
    assert [x["titel"] for x in av.alle()] == ["ohne Konto"]


def test_schnellzugriff_im_umfang():
    themen = aui.schnellzugriff("Bad Pyrmont", date(2026, 12, 17))
    fragen = [f for _t, _s, ps in themen for _b, f in ps]
    assert "Wie ist die Belegung heute in Bad Pyrmont?" in fragen and "Prognose für Januar in Bad Pyrmont" in fragen
    assert "Anreisen nächste 4 Wochen in Bad Pyrmont" in fragen
    assert "Wie hat sich Bad Pyrmont in den letzten 6 Monaten entwickelt?" in fragen
    ohne = [f for _t, _s, ps in aui.schnellzugriff("", date(2026, 12, 17)) for _b, f in ps]
    assert "Wie ist die Belegung heute?" in ohne and not any(" in ?" in f for f in ohne)


def test_hauptzahl_und_markdown():
    assert aui.hauptzahl("Prognose für März: **Ø 175** belegt (80 %-Spanne)")[0] == "Ø 175"
    assert aui.hauptzahl("**Prognose insgesamt** (Netto)")[0] == ""
    assert aui.md("<b>**x**</b>\nzwei") == "&lt;b&gt;<b>x</b>&lt;/b&gt;<br>zwei"
