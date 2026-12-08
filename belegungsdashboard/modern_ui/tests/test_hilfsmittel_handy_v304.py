"""3.4: Hilfsmittel per Handy (QR-Etikett → Forms → INNternat), Inventarliste mit Haus/Raum/Benutzer/Zustand,
Teilnehmerliste (z. B. aus den Cubes) zum Abgleich. Alles mit erfundenen Daten."""

from datetime import date, datetime
from pathlib import Path

import openpyxl
import pytest

from modern import hilfsmittel_handy as hh
from modern import hilfsmittel_kern as hk
from modern import teilnehmer_kern as tk

H = date(2026, 12, 8)
LINK = "https://forms.office.com/Pages/ResponsePage.aspx?id=abc&r1=NR&r2=CODE"


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    hh._STAND.update(mtime=None, pfad="", gelesen=None, fehler="", neu=0)
    monkeypatch.setattr(hh, "_internat_personen", lambda heute: [])
    yield tmp_path
    aenderungen.verlauf_leeren()


def _inventar(p: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Inventar-Nr.", "Hilfsmittel", "Modell / Variante", "Anzahl", "Haus", "Raum", "Lagerort", "Zustand",
               "Benutzer (laut Liste)", "Bemerkung"])
    ws.append(["900001", "Stuhl Wellpoint", "", 1, "11", "309", "Haus 11 · Raum 309", "in Ordnung", "Fr. Beispiel", ""])
    ws.append(["900002", "Stuhl Wellpoint", "", 1, "11", "309", "Haus 11 · Raum 309", "Mängel", "", "Armlehne lose"])
    ws.append(["", "Stehpult", "mit Rollen", 2, "8", "204", "", "", "Raumausstattung", ""])
    wb.save(p)


def test_inventar_mit_haus_raum_benutzer_zustand(ordner):
    p = ordner / "inv.xlsx"
    _inventar(p)
    li = hk.liste_lesen(p)
    assert li["spalten"]["haus"] == "Haus" and li["spalten"]["raum"] == "Raum" and li["spalten"]["benutzer"].startswith("Benutzer")
    assert li["zeilen"][2]["ort"] == "Haus 8 · Raum 204"                         # ohne Lagerort: aus Haus/Raum
    zuord = {z["art"]: z["art"] for z in li["zeilen"]}
    text = hk.liste_einlesen(li["zeilen"], zuord, H)
    assert "4 Geräte neu" in text and "1 am Arbeitsplatz ausgegeben" in text
    gs = {g.nr: g for g in hk.geraete()}
    assert gs["900001"].haus == "11" and gs["900001"].raum == "309" and gs["900002"].zustand == "defekt"
    assert "Zustand laut Liste: Mängel" in gs["900002"].notiz
    o = hk.offen_je_geraet()
    assert o[gs["900001"].id].name == "Fr. Beispiel" and o[gs["900001"].id].gruppe == hk.KURS
    assert hk.status(gs["900001"], o) == "ausgegeben"
    assert sum(1 for g in gs.values() if g.art == "Stehpult" and g.id not in o) == 2     # Raumausstattung ≠ Person
    # zweites Einlesen: aktualisiert, keine doppelte Ausgabe
    hk.liste_einlesen(li["zeilen"][:1], zuord, H)
    assert sum(1 for a in hk.ausgaben() if a.offen) == 1
    assert hk.benutzer_aus("freier Platz") == "" and hk.benutzer_aus("Hr. Muster") == "Hr. Muster"


def _tn_liste(p: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Export Kursteilnehmende (Beispiel)"])
    ws.append(["Nachname", "Vorname", "TN-Nr.", "Maßnahme", "Beginn", "Ende", "Telefon"])
    ws.append(["Beispielmann", "Jona", "T-1001", "IK 2601", datetime(2026, 9, 1), datetime(2027, 2, 26), "0000"])
    ws.append(["Mustermann", "Lea", "T-1002", "RVL 2602", "01.10.2026", "30.06.2027", ""])
    ws.append(["Mustermann", "Lea", "T-0700", "RVL 2501", "01.01.2025", "31.03.2025", ""])     # lange vorbei
    ws.append(["Fiktiv", "Sam", "", "EMR", "", "", ""])
    wb.save(p)


def test_teilnehmerliste_lesen_aufbewahren_finden(ordner):
    p = ordner / "tn.xlsx"
    _tn_liste(p)
    ps = tk.lesen(p)
    assert [x.name for x in ps][:2] == ["Beispielmann, Jona", "Mustermann, Lea"] and ps[0].bis == "2027-02-26"
    assert ps[1].von == "2026-10-01"
    text = tk.einlesen(p, "tn.xlsx", H)
    assert "3 Personen" in text and "1 lange zurückliegende Maßnahme nicht" in text
    gespeichert = tk.laden()["personen"][0]
    assert set(gespeichert) == {"name", "tn", "massnahme", "von", "bis"}           # nur das Nötige (keine Telefonnr.)
    assert [x.name for x in tk.finden("t-1001", H)] == ["Beispielmann, Jona"]
    assert [x.name for x in tk.finden("Jona Beispielmann", H)] == ["Beispielmann, Jona"]   # Reihenfolge egal
    assert [x.name for x in tk.finden("Jona Beispielman", H)] == ["Beispielmann, Jona"]    # ein Buchstabe fehlt
    assert tk.finden("Unbekannt Niemand", H) == []


def test_link_code_und_etiketten(ordner):
    with pytest.raises(ValueError, match="NR"):
        hh.link_setzen("https://forms.office.com/x?r1=ZIMMER")
    assert hh.link_setzen("https://forms.office.com/x?id=1&r1=nr&r2=code") == "Formular-Link gespeichert"
    assert hh.link() == "https://forms.office.com/x?id=1&r1=NR&r2=CODE"           # Platzhalter vereinheitlicht
    g = hk.Geraet("g1", "900001", "Stuhl Wellpoint", haus="11", raum="309")
    c = hh.code("900001", "geheim")
    assert len(c) == 5 and hh.code("900001", "geheim") == c != hh.code("900002", "geheim")
    assert hh.geraet_link(LINK, "900 001", c).endswith(f"r1=900%20001&r2={c}")
    html = hh.etiketten_html(LINK, [g], "geheim")
    assert "900001" in html and "Stuhl Wellpoint" in html and "Haus 11 · Raum 309" in html and "<svg" in html
    with pytest.raises(ValueError, match="Formular-Link"):
        hh.etiketten_html("", [g])


def test_spalten_und_aktion():
    kopf = ["ID", "Startzeit", "Fertigstellungszeit", "E-Mail", "Name", "Gerät (bitte nicht ändern)",
            "Code (bitte nicht ändern)", "Was möchtest du tun?", "Name oder TN-Nummer", "Raum", "Notiz"]
    sp = hh.spalten(kopf)
    assert sp == {"id": 0, "start": 1, "ende": 2, "email": 3, "wer": 4, "nr": 5, "code": 6, "aktion": 7, "person": 8,
                  "raum": 9, "notiz": 10}
    assert [hh.aktion_aus(t) for t in ("Ausgabe", "Rückgabe", "Defekt melden", "Raum gewechselt", "?")] == \
        ["ausgabe", "rueckgabe", "defekt", "raum", ""]


def _antworten(p: Path, zeilen):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["ID", "Startzeit", "Fertigstellungszeit", "E-Mail", "Name", "Gerät (bitte nicht ändern)",
               "Code (bitte nicht ändern)", "Was möchtest du tun?", "Name oder TN-Nummer", "Raum", "Notiz"])
    for i, z in enumerate(zeilen, 1):
        t = datetime(2026, 12, 8, 9, i)
        ws.append([i, t, t, "mitarbeiterin@example.org", "Mia Muster", *z])
    wb.save(p)


def test_handy_buchungen_ende_zu_ende(ordner):
    _tn_liste(ordner / "tn.xlsx")
    tk.einlesen(ordner / "tn.xlsx", "", H)
    hk.geraet_anlegen("Stuhl Wellpoint", heute=H)                                   # HM-0001
    hk.geraet_anlegen("Stehpult", heute=H)                                          # HM-0002
    hh.link_setzen(LINK)
    g = hh.geheim()
    c1, c2 = hh.code("HM-0001", g), hh.code("HM-0002", g)
    p = ordner / "antworten.xlsx"
    _antworten(p, [
        ["HM-0001", c1, "Ausgabe", "T-1001", "11/309", ""],                         # eindeutig per TN-Nr.
        ["HM-0001", c1, "Ausgabe", "Lea Mustermann", "", ""],                       # weitergegeben → erste zurück
        ["HM-0002", "XXXXX", "Defekt melden", "", "", "Rolle ab"],                  # Code passt nicht → prüfen
        ["HM-0009", "", "Rückgabe", "", "", ""],                                    # unbekanntes Gerät
        ["HM-0001", c1, "Rückgabe", "", "", ""],
        ["HM-0002", c2, "Raum gewechselt", "", "8/204", ""],
        ["HM-0002", c2, "Ausgabe", "Niemand Bekannt", "", ""],                      # Name unbekannt → trotzdem gebucht
    ])
    n, fehler = hh.einlesen(str(p), True, H)
    assert (n, fehler) == (7, "")
    bs = list(reversed(hh.buchungen()))
    assert [b["status"] for b in bs] == ["ok", "ok", "pruefen", "pruefen", "ok", "ok", "pruefen"]
    assert bs[0]["text"] == "an Beispielmann, Jona ausgegeben, zurück bis 26.02.2027"
    assert "Code passt nicht" in bs[2]["grund"] and "unbekannt" in bs[3]["grund"]
    assert bs[6]["grund"] == "Name nicht in der Teilnehmerliste"
    aus = hk.ausgaben()
    erste, zweite = [a for a in aus if a.art == "Stuhl Wellpoint"]
    assert erste.name == "Beispielmann, Jona" and erste.zurueck == "2026-12-08" and erste.bis == "2027-02-26"
    assert zweite.name == "Mustermann, Lea" and zweite.zurueck == "2026-12-08"
    gs = {x.nr: x for x in hk.geraete()}
    assert gs["HM-0001"].raum == "11/309" and gs["HM-0002"].raum == "8/204" and gs["HM-0002"].zustand == "defekt"
    assert "Rolle ab" in gs["HM-0002"].notiz
    assert hk.offen_je_geraet()[gs["HM-0002"].id].name == "Niemand Bekannt"
    # nichts doppelt: gleiche Datei noch einmal
    assert hh.einlesen(str(p), True, H) == (0, "")
    assert len(hh.zu_pruefen()) == 3
    hh.erledigen(bs[2]["id"], H)
    assert len(hh.zu_pruefen()) == 2
