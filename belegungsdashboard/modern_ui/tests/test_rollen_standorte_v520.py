"""5.2: Vier Rollen und strikte Standorttrennung – wer für einen Standort freigegeben ist, kommt an keinen anderen."""

import asyncio
import inspect
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from belegung import konfig
from belegung.assistent.verstehen import Anfrage
from modern import benutzer_kern as bk
from modern import daten_kern, leitung_kern, netz_kern, standort_kern
from modern import rechte_kern as rk
from modern import seitenmenue as sm
from modern import standort_schutz as ss

ALLE = ["GS", "BP", "WE"]


@pytest.fixture
def ordner(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setattr(netz_kern, "basis", lambda: tmp_path / "daten")
    (tmp_path / "daten").mkdir()
    return tmp_path / "daten"


def _k(rolle="mitarbeiter", orte=("BP",), rechte=None):
    return bk.Konto("kim", "Kim Probe", rolle, list(orte), rechte=rechte)


# ---- Standort --------------------------------------------------------------------------------------------------------

def test_fremder_standort_ist_ueberall_zu(ordner):
    bk.setzen(_k())
    assert standort_kern.aktiv().kurz == "BP"                       # sofort nach der Anmeldung, nicht erst beim Neuladen
    for fremd in ("GS", "WE"):
        with pytest.raises(ValueError, match="nicht freigegeben"):
            standort_kern.waehlen(fremd)
    assert standort_kern.aktiv().kurz == "BP" and standort_kern.datenordner().name == "BP"
    assert ss.nur(ALLE) == ["BP"] and ss.namen(mit_alle=True) == {"BP": "Bad Pyrmont"}


def test_auswertung_zeigt_nur_den_eigenen_standort(ordner):
    bk.setzen(_k())
    assert list(ss.auswertung_standorte()) == ["BFW BP"]
    for start in (konfig.GESAMT, "BFW GS", "BFW BP", None):
        a = NS(aw_standort=start)
        ss.auswertung_richten(a)
        assert a.aw_standort == "BFW BP"
    bk.setzen(_k("admin", ()))
    a = NS(aw_standort=konfig.GESAMT)
    ss.auswertung_richten(a)
    assert a.aw_standort == konfig.GESAMT and len(ss.auswertung_standorte()) == 4


def test_seiten_ueber_alle_standorte_nur_mit_allen(ordner):
    eng, weit = _k("vorgesetzt", ["GS"]), _k("vorgesetzt", ALLE)
    for s, x in (("auswertung", "prognose"), ("auswertung", "massnahmen"), ("steuerung", "finanzen")):
        assert not rk.seite_erlaubt(s, x, eng) and rk.seite_erlaubt(s, x, weit)
        assert not rk.seite_erlaubt(s, x, _k(rechte=list(rk.KEYS)))     # auch nicht über Ausnahme-Häkchen
    assert rk.seite_erlaubt("reinigung", "kosten", eng) and rk.seite_erlaubt("leitung", None, eng)


def test_kosten_und_kennzahlen_nur_freigegebene_standorte(ordner):
    from modern import reinigungskosten_ui as ru

    bk.setzen(_k("vorgesetzt", ["BP", "WE"]))
    assert ru._standorte(NS(rk_standort="alle")) == ["BP", "WE"] and ru._standorte(NS(rk_standort="GS")) == ["BP"]
    with pytest.raises(ValueError, match="nicht freigegeben"):
        leitung_kern.bericht("monat", "2027-01", ALLE)


def test_gemeinsame_quellen_aendert_kein_anwender(ordner):
    bk.setzen(_k(orte=ALLE))
    for fn, args in ((daten_kern.kapazitaeten_speichern, ({},)), (daten_kern.pivot_vom_server, ()),
                     (daten_kern.manuell_loeschen, (0,)), (daten_kern.statistik_loeschen, ("x",))):
        with pytest.raises(ValueError, match="alle Standorte"):
            fn(*args)
    bk.setzen(_k("vorgesetzt", ["GS"]))
    assert not ss.gemeinsam_darf()
    bk.setzen(_k("vorgesetzt", ALLE))
    assert ss.gemeinsam_darf()


def test_schnellauskunft_bleibt_am_standort(ordner):
    bk.setzen(_k())
    fremd = Anfrage("x", "belegung", ["BFW GS"])
    assert "Bad Pyrmont" in ss.frage_eingrenzen(fremd)
    for absicht in ("mieter", "anreisen", "haeuser", "belegung", "ueberblick", "vergleich"):
        for start in (Anfrage("x", absicht), Anfrage("x", absicht, [], True), Anfrage("x", absicht, [konfig.GESAMT])):
            assert ss.frage_eingrenzen(start) == "" and start.standorte == ["BFW BP"] and not start.alle_standorte
            assert start.absicht != "ueberblick"                    # zeigt sonst immer alle drei
    assert ss.frage_eingrenzen(Anfrage("x", "prognose")) and ss.frage_eingrenzen(Anfrage("x", "unbekannt"))
    assert not ss.frage_passt("Belegung in Goslar?") and not ss.frage_passt("Vergleich der Standorte")
    assert ss.frage_passt("Belegung in Bad Pyrmont?")


@pytest.fixture(scope="module")
def datenstand():
    """Echter Datenstand mit erfundenen Zahlen für alle drei Standorte (wie in den Tests des Hauptprogramms)."""
    import importlib.util
    from datetime import date, timedelta

    from belegung import pivot, prognose
    from belegung.datenstand import Datenstand, Eintrag

    sp = importlib.util.spec_from_file_location("alt_conftest", Path(konfig.__file__).parent.parent / "tests" / "conftest.py")
    alt = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(alt)
    h = date.today()
    d = pivot.parse_matrix(alt.pivot_matrix(date(h.year - 3, 1, 1), h + timedelta(days=200), h), pivot.PivotProfil())
    d.abrufdatum = h
    t = timedelta
    eintraege = [Eintrag("Mieter", o, h - t(90), h + t(200), n, f"Firma {o[-2:]}", "mieten") for o, n in
                 (("BFW GS", 5), ("BFW BP", 2), ("BFW WE", 3))]
    eintraege += [Eintrag("Anreise", o, h + t(8), h + t(200), n, f"Kurs {o[-2:]}", "anreisen") for o, n in
                  (("BFW GS", 7), ("BFW BP", 4), ("BFW WE", 6))]
    ds = Datenstand(pivot=d, eintraege=eintraege, kapazitaeten={x: {"netto": 90, "brutto": 100} for x in ("BFW GS", "BFW BP", "BFW WE")})
    ds.prognose = prognose.berechne(d.reha, ds.anreise_bestand(), ds.stichtag)
    return ds


FRAGEN = ["Wie viele Mieter haben wir?", "Vergleich der Standorte", "Vergleiche Januar mit März", "Anreisen nächste Woche",
          "Anreisen nächste 4 Wochen", "Wie ist die Belegung heute?", "Belegung in Goslar heute?", "Belegung in Weser-Ems im März",
          "Welches Haus ist am vollsten?", "Lage an allen Standorten", "Überblick", "Wie ist die Lage?", "Auslastung insgesamt",
          "Freie Plätze je Standort", "Wie viele Plätze sind frei?", "Kapazität", "Prognose für März", "Prognose nächste 6 Monate",
          "Wie gut ist die Prognose?", "Bestand im Januar", "Personentage im Januar", "Wie hat sich Weser-Ems entwickelt?",
          "Wie hat sich die Belegung in den letzten 6 Monaten entwickelt?", "Wann war die höchste Belegung?", "Gäste heute",
          "Vergleich Goslar und Bad Pyrmont", "alle Standorte", "Hilfe", "Wer wird Millionär?"]


def test_echte_antworten_bleiben_am_standort(ordner, datenstand, monkeypatch):
    from modern import auswertung_kern, seite_assistenz

    monkeypatch.setattr(auswertung_kern, "datenstand", lambda neu=False: (datenstand, ""))
    bk.setzen(_k())
    gut = 0
    for frage in FRAGEN:
        text, quelle, tab, vor = seite_assistenz._antwort(frage, [])
        ganz = " ".join([text, *(str(z) for x in tab for z in x), *vor])
        assert not re.search("Goslar|Weser|[Gg]esamt|(Firma|Kurs) (GS|WE)", ganz), (frage, ganz)
        assert "Fehler" not in text and "enthält Daten anderer" not in text, (frage, text)       # die Endkontrolle greift nie
        gut += quelle == "aus den Daten berechnet"
    assert gut >= 14, gut                                           # die eigenen Fragen werden weiter beantwortet
    bk.setzen(_k("vorgesetzt", ALLE))
    text, _q, tab, _v = seite_assistenz._antwort("Vergleich der Standorte", [])
    assert "Goslar" in str(tab) and "Weser-Ems" in str(tab)


def test_endkontrolle_der_antwort(ordner):
    bk.setzen(_k())
    assert ss.antwort_pruefen("Bad Pyrmont: 40", []) and not ss.antwort_pruefen("x", [["Goslar", 3]])
    assert not ss.antwort_pruefen("Insgesamt 200", [])


# ---- Anmeldung -------------------------------------------------------------------------------------------------------

def test_vor_der_anmeldung_ist_nichts_erlaubt(ordner):
    bk.ersten_admin_anlegen("chef", "Admin Probe", "geheim-123", "geheim-123")
    bk.abmelden()
    assert bk.gesperrt() and not bk.ist_admin() and rk.bereiche() == set() and not rk.verwaltung_sichtbar()
    assert not any(rk.darf(x) for x in (*rk.KEYS, None, "leitung", "admin"))
    for z in sm.alle_ziele() - {z for z in sm.alle_ziele() if z[0] == "aktion"}:
        assert not rk.seite_erlaubt(*z), z
    assert sm.menue() == []


def test_oberflaeche_fragt_die_sperre():
    from modern import oberflaeche as o

    for fn in (o.Ansicht.laden, o.Ansicht.oeffnen, o.Ansicht.pruefen, o.Ansicht._taste, o.Ansicht.center_umschalten):
        assert "_gesperrt()" in inspect.getsource(fn), fn
    q = inspect.getsource(o.startseite)
    assert q.index("bk.sperren()") < q.index("a.aufbauen()")
    assert "_anmeldung_fehlt" in inspect.getsource(o._melde_takt)
    a = NS()
    asyncio.run(asyncio.sleep(0))
    bk.sperren()
    asyncio.run(o.Ansicht.oeffnen(a, "zimmer"))
    assert not vars(a)                                               # nichts passiert


def test_abgebrochene_anmeldung_meldet_niemanden_an(ordner):
    """Gefunden beim Durchklicken: Anmeldeseite neu geladen → altes Fenster lieferte „None“ → alles war offen (seit 1.33)."""
    from modern import benutzer_ui

    bk.ersten_admin_anlegen("chef", "Admin Probe", "geheim-123", "geheim-123")
    bk.abmelden()
    with pytest.raises(ValueError, match="Nicht angemeldet"):
        bk.angemeldet(None)
    assert bk.gesperrt() and not bk.ist_admin()
    assert "if k is None" in inspect.getsource(benutzer_ui.anmelden)
    for f in Path(standort_kern.__file__).parent.glob("*.py"):       # „niemand“ setzt nur abmelden/sperren
        assert not re.search(r"(bk|benutzer_kern)\.setzen\(", f.read_text(encoding="utf-8")), f


def test_abmelden_waehrend_des_auffrischens(ordner, monkeypatch):
    bk.ersten_admin_anlegen("chef", "Admin Probe", "geheim-123", "geheim-123")
    bk.anlegen("kim", "Kim Probe", "mitarbeiter", ["GS"], "", "start-12345")
    k = bk.finden("kim")
    k.standorte = ["BP"]
    bk.setzen(k)
    echt = bk.finden

    def finden(x):                                                   # genau dazwischen meldet sich die Person ab
        neu = echt(x)
        bk.abmelden()
        return neu
    monkeypatch.setattr(bk, "finden", finden)
    assert not bk.auffrischen() and bk.aktuell() is None and bk.gesperrt()


def test_aenderung_am_konto_gilt_sofort(ordner):
    bk.ersten_admin_anlegen("chef", "Admin Probe", "geheim-123", "geheim-123")
    admin = bk.aktuell()
    bk.anlegen("kim", "Kim Probe", "mitarbeiter", ["GS"], "", "start-12345")
    bk.setzen(bk.finden("kim"))
    assert not bk.auffrischen()
    kim = bk.aktuell()
    bk.setzen(admin)
    bk.bearbeiten("kim", "Kim Probe", "mitarbeiter", ["WE"], "", True)
    bk.setzen(kim)
    assert bk.auffrischen() and bk.erlaubte_standorte() == ["WE"] and standort_kern.aktiv().kurz == "WE"
    kim = bk.aktuell()
    bk.setzen(admin)
    bk.bearbeiten("kim", "Kim Probe", "mitarbeiter", ["WE"], "", False)
    bk.setzen(kim)
    assert bk.auffrischen() and bk.aktuell() is None and bk.gesperrt()


# ---- Rollen ----------------------------------------------------------------------------------------------------------

def test_rechte_je_rolle():
    nutzer, strat, chef = _k(), _k("vorgesetzt", ALLE), _k("leitung", ALLE)
    for r in ("zuteilen", "anreisen", "mieter", "reinigung", "maengel", "inventar", "gr_nutzer", "daten", "teilnehmer_akte"):
        assert rk.darf(r, nutzer) and rk.darf(r, strat) and not rk.darf(r, chef)
    for r in ("strategisch", "auswertung", "planung", "einstellungen", "gr_vorgesetzt", "leitung"):
        assert not rk.darf(r, nutzer) and rk.darf(r, strat)
    for k in (nutzer, strat, chef):
        assert not rk.darf("admin", k) and not rk.seite_erlaubt("einstellungen", "benutzer", k)
        assert not rk.seite_erlaubt("einstellungen", "stammdaten", k)
    assert "kennzahlen" in {p.key for p in sm.programme(strat)} and [p.key for p in sm.programme(nutzer)] == ["hilfsmittel"]
    assert not sm._ziel_erlaubt(("aktion", "zimmerkosten"), nutzer) and sm._ziel_erlaubt(("aktion", "zimmerkosten"), strat)
    assert set(bk.ROLLEN) == set(bk.ROLLEN_TEXT) and len(bk.ROLLEN) == 4


# ---- Mehrere anlegen -------------------------------------------------------------------------------------------------

def test_anmeldename_aus_dem_namen():
    assert bk.kennung_aus_name("Dr. Maja Müller-Beispiel") == "maja.mueller-beispiel"
    assert bk.kennung_aus_name("Größe, Zoë") == "zoe.groesse" and bk.kennung_aus_name("Kim") == "kim"


def test_mehrere_anlegen(ordner):
    bk.ersten_admin_anlegen("chef", "Admin Probe", "geheim-123", "geheim-123")
    zeilen = bk.liste_lesen("Name;Standort;Rolle;Windows\nMuster, Kim; Goslar; Anwender; FIRMA\\kmuster\nAlex Beispiel\tBad Pyrmont\n"
                            "Robin Probe;;Strategisch\nMuster, Kim; Goslar\nToni Test; Mond\nUlli Unklar; GS; Admin\nOhne Ort;;Anwender")
    assert [z.fehler == "" for z in zeilen] == [True, True, True, False, False, False, False]
    assert (zeilen[0].kennung, zeilen[0].standorte, zeilen[0].windows) == ("kim.muster", ["GS"], "kmuster")
    assert zeilen[1].rolle == "mitarbeiter" and zeilen[1].standorte == ["BP"] and zeilen[2].standorte == ALLE
    fertig = bk.liste_anlegen(zeilen)
    assert len(fertig) == 3 and len(bk.konten()) == 4 and all(z.passwort for z in fertig)
    k = bk.anmelden("alex.beispiel", fertig[1].passwort)
    assert k.muss_aendern and k.erlaubt() == ["BP"]
    assert fertig[1].passwort not in (ordner / bk.DATEI).read_text(encoding="utf-8")
    bk.setzen(k)
    with pytest.raises(ValueError, match="Administrator"):
        bk.liste_anlegen(zeilen)


# ---- Wächter für die Zukunft -----------------------------------------------------------------------------------------

def test_niemand_oeffnet_fremde_ordner_an_der_pruefung_vorbei():
    """Der Ordner eines anderen Standorts wird nur an den bekannten, geprüften Stellen geöffnet."""
    ordner_ = Path(standort_kern.__file__).parent
    treffer = {p.name for p in ordner_.glob("*.py")
               if re.search(r"_lokal\.ordner|(?:standort_kern|sk)\.ordner\(|_zustand\[.aktiv.\] =", p.read_text(encoding="utf-8"))}
    assert treffer <= {"standort_kern.py", "leitung_kern.py", "gebaeudeplan_pruefung.py", "netz_kern.py"}, treffer
    auswahl = {p.name for p in ordner_.glob("seite_auswertung.py") if "segmente(ak.STANDORTE" in p.read_text(encoding="utf-8")}
    assert not auswahl
