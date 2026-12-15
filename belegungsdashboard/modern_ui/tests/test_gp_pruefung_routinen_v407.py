"""4.7: Gebäudeplan prüfen (Zahl wie in RIOS?), robusteres Einlesen Bad Pyrmont, wiederkehrende Erinnerungen.
Erfundene Daten."""

from datetime import date, datetime

import pytest

from modern import gebaeudeplan_pruefung as gpp
from modern import routinen_kern as rk

T = date(2026, 12, 15)

BP = """A Gebäude
01. Etage
BP-A 101
2 Betten
Probe, Paula (BP KBM 2601)
01.10.2026 – 31.03.2027
Belegt
BP-A 102
2 Betten
Muster, Max (BP KBM 2601)
01.10.26 - 31.03.27 Belegt
Beispiel, Ben (BP KBM 2601)
01.12.2026 bis 31.01.2027
Belegt
BP-A 103a
1 Bett
Fiktiv, Fiona (BP KBM 2601)
01.11.2026 - 28.02.2027
Belegt
Gebäude B
Erdgeschoß
BP-B 0.01
1 Bett
Demo, Dana (BP RVL 2601)
01.12.2026 - 20.12.2026
Reserviert
BP-B 0.02
1 Bett
Frei
BP-B Ü-Zimmer
1 Bett
Frei""".split("\n")


@pytest.fixture
def bp(tmp_path, monkeypatch):
    from belegung import aenderungen

    from modern import standort_kern as sk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    (tmp_path / "lokal").mkdir()
    sk.installieren()
    sk.waehlen("BP", merken_=False)
    aenderungen.verlauf_leeren()
    yield tmp_path
    sk.waehlen("GS", merken_=False)
    aenderungen.verlauf_leeren()


def test_normalisieren():
    assert gpp.normalisieren(["01.10.26 – 31.3.27 Belegt", "1.12.2026 bis 31.01.2027", "Zimmerfreigabe 01.01.2027 - "
                              "05.01.2027", "Muster, Max (X)"]) == \
        ["01.10.2026 - 31.03.2027", "Belegt", "01.12.2026 - 31.01.2027", "Zimmerfreigabe 01.01.2027 - 05.01.2027",
         "Muster, Max (X)"]


def test_bad_pyrmont_lesen_und_zaehlen(bp):
    from belegung import gebaeudeplan

    plan = gebaeudeplan.parse_zeilen(BP, "bp.docx", T)
    ids = [z.id for z in plan.zimmer]
    assert ids == ["BP-A 101", "BP-A 102", "BP-A 103a", "BP-B 0.01", "BP-B 0.02"]      # 103a jetzt erkannt
    assert {z.haus for z in plan.zimmer} == {"A", "B"}
    z = gpp.zaehlen(plan, T)
    assert (z.personen, z.betten, z.betten_belegt) == (4, 7, 4)
    assert (z.zimmer_voll, z.zimmer_teilweise, z.zimmer_gesperrt, z.zimmer_frei) == (2, 1, 1, 1)
    r = gpp.roh(gpp.normalisieren(BP), plan, T)
    assert r.nicht_erkannt == ["BP-B Ü-Zimmer"]
    assert r.status == {"Belegt": 4, "Reserviert": 1} and r.status_am_tag["Reserviert"] == 1
    s = gpp.erklaerung(z, r, rios=5)
    assert s[0] == "RIOS: 5 · INNternat (Personen laut Gebäudeplan): 4 · Unterschied: +1."
    assert any("alle Betten belegt sind: 2" in x for x in s)
    assert any("1 Zimmer sind nur teilweise belegt" in x for x in s)
    assert any("Reserviert 1" in x for x in s)
    assert any("„BP-B Ü-Zimmer“" in x for x in s)


def test_bericht_aus_eingefuegtem_text(bp):
    from belegung import gebaeudeplan, speicher

    text = "\n".join(BP)
    plan = gebaeudeplan.aus_zwischenablage(text, "", T)
    speicher.schreiben(f"{speicher.IMPORT_ORDNER}/gebaeudeplan_eingefuegt.json", {"text": text, "html": ""})
    gebaeudeplan.speichern(plan, {"pfad": "Zwischenablage", "geaendert": 0})
    b = gpp.bericht(T, 4)
    assert b["quelle"] == "zuletzt eingefügter Text" and b["zaehlung"].personen == 4
    assert b["roh"].status_am_tag["Belegt"] == 4


# ---- Routinen -----------------------------------------------------------------------------------------------------

def R(**k):
    return rk.Routine(**{"id": "r1", "titel": "FM-Liste", **k})


def test_termine():
    mo = datetime(2026, 12, 14, 10, 0)                      # Montag
    assert rk.letzter_termin(R(rhythmus="woche", wochentag=0, uhrzeit="09:00"), mo) == datetime(2026, 12, 14, 9, 0)
    assert rk.letzter_termin(R(rhythmus="woche", wochentag=0, uhrzeit="11:00"), mo) == datetime(2026, 12, 7, 11, 0)
    assert rk.letzter_termin(R(rhythmus="werktag", uhrzeit="14:00"), mo) == datetime(2026, 12, 11, 14, 0)  # Fr davor
    assert rk.letzter_termin(R(rhythmus="tag", uhrzeit="08:00"), mo) == datetime(2026, 12, 14, 8, 0)
    assert rk.letzter_termin(R(rhythmus="monat", monatstag=31, uhrzeit="08:00"), mo) == datetime(2026, 11, 30, 8, 0)
    assert rk.naechster_termin(R(rhythmus="werktag", uhrzeit="14:00"), datetime(2026, 12, 18, 15, 0)) == \
        datetime(2026, 12, 21, 14, 0)                         # Fr nach dem Termin → Mo
    assert rk.naechster_termin(R(rhythmus="woche", wochentag=0, uhrzeit="09:00"), mo) == datetime(2026, 12, 21, 9, 0)
    assert rk.abreise_tage(date(2026, 12, 18)) == (date(2026, 12, 19), date(2026, 12, 21))


def test_offen_und_ueberfaellig():
    r = R(rhythmus="woche", wochentag=0, uhrzeit="09:00")
    mo = datetime(2026, 12, 14, 10, 0)
    assert rk.offen(r, mo, None) == (datetime(2026, 12, 14, 9, 0), False)
    assert rk.offen(r, mo, datetime(2026, 12, 14, 9, 30)) is None
    assert rk.offen(r, mo, datetime(2026, 12, 1, 9, 30)) == (datetime(2026, 12, 14, 9, 0), True)   # Woche verpasst
    assert rk.offen(R(aktiv=False), mo, None) is None


def test_faellige_abreisen_nur_wenn_jemand_abreist():
    d = {"routinen": [vars(R(id="ab", titel="Abreisen", rhythmus="werktag", uhrzeit="14:00", art="abreisen"))],
         "erledigt": {}, "gemeldet": {}}
    jetzt = datetime(2026, 12, 15, 15, 0)
    assert rk.faellige(jetzt, d, abreisen=lambda t: 0) == []
    [f] = rk.faellige(jetzt, d, abreisen=lambda t: 3)
    assert f.text.startswith("3 Abreisen am 16.12.")


@pytest.fixture
def daten(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    (tmp_path / "lokal").mkdir()
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_vorlagen_erledigt_melden_karten(daten):
    from modern import kern

    from belegung import speicher

    assert {r.id for r in rk.alle()} == {"fm_liste", "abreisen", "hilfsmittel"}
    d = speicher.lesen(rk.DATEI, {})
    assert all(x["seit"] for x in d["routinen"])                             # Vorlagen ab jetzt, nicht rückwirkend
    for x in d["routinen"]:
        x["seit"] = "2026-12-13T00:00:00"
    speicher.schreiben(rk.DATEI, d)
    mo = datetime(2026, 12, 14, 10, 0)
    neu = rk.zu_melden(mo, abreisen=lambda t: 0)
    assert [f.routine.id for f in neu] == ["fm_liste"]
    assert rk.zu_melden(mo, abreisen=lambda t: 0) == []                     # nur einmal je Termin
    assert rk.erledigt("fm_liste", mo) == "„FM-Liste an FM schicken“ erledigt"
    assert rk.faellige(mo, abreisen=lambda t: 0) == []
    kern.rueckgaengig()                                                     # Erledigt lässt sich zurücknehmen
    assert [f.routine.id for f in rk.faellige(mo, abreisen=lambda t: 0)] == ["fm_liste"]
    ks = kern.routinen_karten(None, date.today())
    assert all(k.id.startswith("routine:") and k.aktion.text == "Erledigt" for k in ks)
    rk.speichern_routine(rk.Routine("", "Notfallliste aushängen", rhythmus="monat", monatstag=1, uhrzeit="8"))
    assert any(r.titel == "Notfallliste aushängen" and r.uhrzeit == "08:00" for r in rk.alle())
    with pytest.raises(ValueError):
        rk.speichern_routine(rk.Routine("", "  "))


def test_neu_nicht_rueckwirkend():
    r = R(rhythmus="woche", wochentag=0, uhrzeit="09:00", seit="2026-12-14T09:30:00")
    assert rk.offen(r, datetime(2026, 12, 14, 10, 0), None) is None
    assert rk.offen(r, datetime(2026, 12, 21, 9, 5), None) == (datetime(2026, 12, 21, 9, 0), False)


def test_ausfuehren_routine(daten):
    from modern import kern

    assert kern.ausfuehren("routine:fm_liste") == "„FM-Liste an FM schicken“ erledigt"
    assert rk.faellige(datetime.now(), abreisen=lambda t: 0) == [] or \
        all(f.routine.id != "fm_liste" for f in rk.faellige(datetime.now(), abreisen=lambda t: 0))


def test_melder_routinen(daten, monkeypatch):
    from modern import melder

    monkeypatch.setattr(rk, "abreisen_zahl", lambda t: 0)
    ms = melder._routinen()
    assert all(m.titel.startswith("Erinnerung: ") for m in ms)
    assert melder._routinen() == []
