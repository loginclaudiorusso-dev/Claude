"""3.8: Inventarliste im Ordner „Pivot“ – automatisch bereinigt (Kurznamen, Mengen, Sammelzeilen, Nummern, Haus,
Zustand, Benutzer) und bei jeder Änderung abgeglichen, ohne Dubletten und ohne Handy-Buchungen zu überschreiben.
Erfundene Namen und Nummern."""

import os
from datetime import date

import openpyxl
import pytest

from modern import hilfsmittel_kern as hk
from modern import inventar_abgleich as ia
from modern import pivot_ordner as po

H = date(2026, 12, 8)
KOPF = ["Inventar-Nr.", "Möbel", "Haus", "Raum", "Benutzer", "Zustand (+/-/~)", "Sonstiges / Anmerkungen"]
ZEILEN = [
    ["900001", "Wellpoint", "11", "309", "Fr. Beispiel", "+", None],
    [None, "2 Stehpulte", "11", "115", "Raumzubehör", "+", None],
    ["ohne", "el. Tisch", "11", "103", "Hr. Muster", "+", None],
    ["%", "XXL + Kopfst.", "8", "204", "Raumintern (HM AD)", None, None],
    ["900002", "Interstuhl", "11", "201", "Hr. Fiktiv", "-", "bei Armlehne def."],
    ["900003", "Wellpoint", "11", "103", None, "+", None],
    ["900003", "Wellpoint", "8", "204", None, None, None],                       # Nummer doppelt
    ["900004+900005", "Wellpoint", "8", "304", None, None, None],               # zwei Nummern
    ["900006", "Wellpoint / Fußstütze grau", "11", "115", "> linke Reihe", "+", None],
    ["900007", "Stehpult ohne", "HS 7", "10.3", None, "+", None],
    [None, "Pezzi rot 75", "8", "302", None, None, None],
    [None, "75 grün", "11", "305", None, None, None],
    ["196", "erg. Maus re.", "11", "102", "Fr. TN-Platz", "+", None],
]


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _liste(p, zeilen=ZEILEN):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Inventarliste - Möbel"])
    ws.append(KOPF)
    for z in zeilen:
        ws.append(z)
    wb.save(p)


def test_einordnen():
    assert ia.einordnen("Wellpoint ohne")[:2] == ("Stuhl Wellpoint", "ohne")
    assert ia.einordnen("2 Stehpulte")[:3] == ("Stehpult", "", 2)
    assert ia.einordnen("Stehpult + Rollen")[:2] == ("Stehpult", "mit Rollen")
    assert ia.einordnen("Pezzi hellgrün 65")[:2] == ("Sitzball (Pezzi)", "hellgrün, 65 cm")
    assert ia.einordnen("75 grün")[:2] == ("Sitzball (Pezzi)", "grün, 75 cm")
    assert ia.einordnen("el. Tisch")[0] == ia.einordnen("Tisch elektrisch höhenverstellbar")[0]   # schon bereinigt
    assert ia.einordnen("Dusch-Hocker")[0] == "Duschhocker"                     # Internats-Hilfsmittel wie bisher
    assert ia.nummern("122962+124969")[0] == ["122962", "124969"] and ia.nummern("%")[0] == [""]
    assert ia.haus_norm("HS 7") == "7" and ia.zustand_norm("~")[0] == "eingeschränkt"


def test_abgleich_ohne_dubletten(ordner):
    p = ordner / "inv.xlsx"
    _liste(p)
    zeilen = hk.liste_lesen(p)["zeilen"]
    text = ia.abgleichen(zeilen, "inv.xlsx", H)
    assert text.startswith("Inventarliste: 16 neu, 0 aktualisiert, 3 am Arbeitsplatz ausgegeben")
    gs = hk.geraete()
    nrs = {g.nr: g for g in gs}
    assert nrs["900002"].zustand == "defekt" and nrs["900004"].haus == "8" and nrs["900005"].raum == "304"
    assert nrs["900007"].haus == "7" and nrs["900007"].bezeichnung == "ohne"
    assert sum(1 for g in gs if g.art == "Stehpult") == 3 and sum(1 for g in gs if g.art == "Fußstütze") == 1
    assert sum(1 for g in gs if g.nr == "900003") == 1                            # doppelt → einmal mit Nummer
    o = hk.offen_je_geraet()
    assert sorted(a.name for a in o.values()) == ["Fr. Beispiel", "Hr. Fiktiv", "Hr. Muster"]   # „> linke Reihe“ ≠ Person
    assert "Zu klären" in nrs["900003"].notiz
    # noch einmal dieselbe Liste: nichts neu, nichts doppelt
    assert ia.abgleichen(zeilen, "inv.xlsx", H).startswith("Inventarliste: 0 neu, 16 aktualisiert")
    assert len(hk.geraete()) == 16 and sum(1 for a in hk.ausgaben() if a.offen) == 3


def test_liste_geaendert_aber_handy_buchung_bleibt(ordner):
    p = ordner / "inv.xlsx"
    _liste(p)
    ia.abgleichen(hk.liste_lesen(p)["zeilen"], "", H)
    g6 = next(g for g in hk.geraete() if g.nr == "900003")
    hk.ausgeben(g6.art, "Per Handy, Person", heute=H, geraet=g6.id, gruppe=hk.KURS)    # inzwischen gebucht
    neu = [list(z) for z in ZEILEN]
    neu[0][4] = "Hr. Nachfolger"                                                 # Liste: Platz neu besetzt
    neu[4][5], neu[4][6] = "+", None                                             # Liste: repariert
    _liste(p, neu)
    text = ia.abgleichen(hk.liste_lesen(p)["zeilen"], "", H)
    assert "1 am Arbeitsplatz ausgegeben" in text and "1 laut Liste zurück" in text
    o = {g.nr: o_.name for g in hk.geraete() for gid, o_ in hk.offen_je_geraet().items() if gid == g.id}
    assert o["900001"] == "Hr. Nachfolger" and o["900003"] == "Per Handy, Person"   # Handy-Buchung bleibt
    assert next(g for g in hk.geraete() if g.nr == "900002").zustand == "verfuegbar"
    _liste(p, neu[1:])                                                           # Zeile entfernt
    assert "1 stehen nicht mehr in der Liste (nicht gelöscht)" in ia.abgleichen(hk.liste_lesen(p)["zeilen"], "", H)


def test_ordner_erkennt_inventarliste(ordner):
    (ordner / "Pivot").mkdir()
    _liste(ordner / "Pivot" / "Inventarliste.xlsx")
    wb = openpyxl.Workbook()
    wb.active.append(["irgendwas", "anderes"])
    wb.save(ordner / "Pivot" / "notizen.xlsx")
    text = po.pruefen(heute=H)
    assert "Inventarliste.xlsx: Inventarliste: 16 neu" in text and "notizen.xlsx: nicht erkannt" in text
    assert po.pruefen(heute=H) == ""                                             # unverändert
    p = ordner / "Pivot" / "Inventarliste.xlsx"
    st = os.stat(p)
    os.utime(p, (st.st_atime + 5, st.st_mtime + 5))
    assert "0 neu, 16 aktualisiert" in po.pruefen(heute=H)
    assert po.stand()["je_datei"]["Inventarliste.xlsx"]["text"].startswith("Inventarliste:")
