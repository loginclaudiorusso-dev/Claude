"""4.10: Gebäudereinigung – Rollen Nutzer/Vorgesetzte/Admin, geprüft in den Datenfunktionen: volle Matrix
(erlaubt und verboten), Standorte, gefilterte Sichten, feste Kennungen System/Formular, Übernahme der bisherigen
Rechte, Menüband/Programme. Erfundene Daten."""

from datetime import date, datetime

import pytest

from modern import benutzer_kern as bk
from modern import gebaeudereinigung_kern as gr
from modern import gr_malus as gm
from modern import gr_zugriff as gz
from modern import rechte_kern as rk

MO = datetime(2026, 12, 14, 10, 0)
RAUM = "GS|Haus 9|001"


def konto(rechte, standorte=("GS",), name="Kim Probehaus", rolle="mitarbeiter"):
    return bk.Konto(name.split()[0].lower(), name, rolle, list(standorte), rechte=list(rechte))


NUTZER = konto(["operativ", "gr_nutzer"])
VORGESETZT = konto(["operativ", "gr_vorgesetzt"], name="Vera Vorgesetzt")
ADMIN = konto(["operativ", "gr_admin"], standorte=("GS", "BP", "WE"), name="Ada Admin")
OHNE = konto(["operativ"], name="Otto Ohne")


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    gr._schreiben(gr.RAUMBUCH, {"raumgruppen": {"SA": {"code": "SA", "bezeichnung": "Sanitär"}},
                                "raeume": [{"id": RAUM, "standort": "GS", "gebaeude": "Haus 9", "raumgruppe": "SA",
                                            "raum_nr": "001", "bezeichnung": "WC", "flaeche": 20, "lkz_uhr": 100,
                                            "tage_jahr": 250, "svs": 30, "status": "aktiv"},
                                           {"id": "BP|Z|101", "standort": "BP", "gebaeude": "Z", "raumgruppe": "SA",
                                            "raum_nr": "101", "bezeichnung": "WC", "flaeche": 10, "lkz_uhr": 100,
                                            "tage_jahr": 250, "status": "aktiv"}],
                                "praefixe": {"Goslar": "GS"}})
    yield tmp_path
    bk.setzen(None)


def als(k):
    bk.setzen(k)


def _grund():
    """Ein Ticket, eine Reklamation, ein Malus-Vorschlag – angelegt ohne Konto (wie bisher: alles erlaubt)."""
    bk.setzen(None)
    gr.ticket_anlegen("GS", RAUM, "Spiegel putzen", "mittel", "45", jetzt=MO)
    gr.reklamation_anlegen("GS", RAUM, "Boden klebt", 24, jetzt=MO)
    gm.vorschlagen("GS", RAUM, "SAN", "WC nicht gereinigt am Montag", jetzt=MO)


# ---- Rollen ermitteln ------------------------------------------------------------------------------------------------

def test_rollen_und_hierarchie():
    assert gz.rolle(None) == "admin"                                      # ohne Konten wie bisher
    assert gz.rolle(konto([], rolle="admin")) == "admin"                  # INNternat-Administrator
    assert [gz.rolle(k) for k in (NUTZER, VORGESETZT, ADMIN, OHNE)] == ["nutzer", "vorgesetzt", "admin", None]
    assert {"gr_nutzer"} <= rk.von_konto(VORGESETZT) and {"gr_nutzer", "gr_vorgesetzt"} <= rk.von_konto(ADMIN)
    assert rk.darf("gr_nutzer", ADMIN) and not rk.darf("gr_vorgesetzt", NUTZER)


def test_alte_rechte_werden_uebernommen():
    alt = konto(["operativ", "gr_bearbeiten", "gr_kosten"])
    assert gz.rolle(alt) == "vorgesetzt" and rk.darf("gr_kosten", alt)   # Alias: gr_kosten = gr_vorgesetzt
    assert gz.rolle(konto(["gr_raumbuch"])) == "admin"
    assert rk.bereinigt(["gr_bearbeiten", "mieter"]) == ["mieter", "gr_nutzer"] or \
        set(rk.bereinigt(["gr_bearbeiten", "mieter"])) == {"mieter", "gr_nutzer"}
    assert "gr_nutzer" in rk.vorlage("mitarbeiter") and "gr_admin" not in rk.vorlage("mitarbeiter")
    assert "gr_vorgesetzt" in rk.vorlage("leitung") and rk.passende_vorlage(["operativ", "gr_nutzer"]) == "gr_nutzer"


# ---- Matrix: erlaubt / verboten ---------------------------------------------------------------------------------------

AKTIONEN = {   # Name → (Mindestrolle, Aufruf)
    "Ticket anlegen": ("nutzer", lambda: gr.ticket_anlegen("GS", RAUM, "Glas innen", "hoch", jetzt=MO)),
    "Ticket-Status": ("nutzer", lambda: gr.ticket_status("T-0001", "erledigt", MO)),
    "Notiz": ("nutzer", lambda: gr.notiz("T-0001", "Rückfrage an Firma", MO)),
    "Reklamation anlegen": ("nutzer", lambda: gr.reklamation_anlegen("GS", RAUM, "Staub", 24, jetzt=MO)),
    "Malus vorschlagen": ("nutzer", lambda: gm.vorschlagen("GS", RAUM, "MAT", "Seife leer im WC", jetzt=MO)),
    "Auftragswert": ("vorgesetzt", lambda: gr.ticket_preis("T-0001", "50")),
    "Frist verlegen": ("vorgesetzt", lambda: gr.ticket_frist_setzen("T-0001", datetime(2026, 12, 20, 9, 0), "Termin")),
    "Reklamation abschließen": ("vorgesetzt", lambda: gr.reklamation_abschliessen("R-0001", "erfuellt", MO)),
    "Malus prüfen": ("vorgesetzt", lambda: gm.pruefen("M-0001", True, jetzt=MO)),
    "Abrechnung": ("vorgesetzt", lambda: gr.abrechnung(2026, 12, ["GS"])),
    "Einstellungen": ("admin", lambda: gr.einstellungen_speichern({"svs": "31"})),
    "Turnus": ("admin", lambda: gr.turnus_setzen([RAUM], "frei", None, [], "1x wöchentlich", 50)),
    "Raumstatus": ("admin", lambda: gr.raum_status(RAUM, "aktiv")),
    "Gebäude zuordnen": ("admin", lambda: gr.praefix_setzen("Testort", "GS")),
}


@pytest.mark.parametrize("name", list(AKTIONEN))
@pytest.mark.parametrize("wer", ["nutzer", "vorgesetzt", "admin", "ohne"])
def test_matrix(ordner, name, wer):
    _grund()
    mind, aufruf = AKTIONEN[name]
    k = {"nutzer": NUTZER, "vorgesetzt": VORGESETZT, "admin": ADMIN, "ohne": OHNE}[wer]
    als(k)
    darf = wer != "ohne" and gz.STUFE[wer] >= gz.STUFE[mind]
    if darf:
        aufruf()
    else:
        with pytest.raises(ValueError, match="Gebäudereinigung"):
            aufruf()


def test_verboten_aendert_nichts(ordner):
    _grund()
    vorher = gr.vorgaenge()
    als(NUTZER)
    with pytest.raises(ValueError):
        gm.pruefen("M-0001", True)
    with pytest.raises(ValueError, match="Auftragswerte"):
        gr.ticket_anlegen("GS", RAUM, "mit Preis", "mittel", "99", jetzt=MO)
    assert gr.vorgaenge() == vorher


def test_standorte(ordner):
    _grund()
    bk.setzen(None)
    gr.ticket_anlegen("BP", "BP|Z|101", "Pyrmont-Ticket", "mittel", jetzt=MO)       # T-0002 in Bad Pyrmont
    als(VORGESETZT)                                                                # nur GS
    with pytest.raises(ValueError, match="Standort"):
        gr.ticket_status("T-0002", "in_bearbeitung", MO)
    with pytest.raises(ValueError, match="Standort"):
        gr.ticket_anlegen("BP", "", "fremder Standort", "mittel", jetzt=MO)
    with pytest.raises(ValueError, match="Standort"):
        gm.vorschlagen("BP", "", "MAT", "fremder Standort Malus")
    s = gz.sicht(gr.vorgaenge())
    assert [t["id"] for t in s["tickets"]] == ["T-0001"]
    assert [r["id"] for r in gz.raumbuch_sicht(gr.raumbuch())["raeume"]] == [RAUM]
    als(ADMIN)
    gr.ticket_status("T-0002", "in_bearbeitung", MO)


# ---- Sichten ---------------------------------------------------------------------------------------------------------

def test_sicht_nutzer_ohne_betraege(ordner):
    _grund()
    bk.setzen(None)
    gr.reklamation_anlegen("GS", RAUM, "Reinigung ausgefallen", 48, "unterhalt", anzahl=2, jetzt=MO)
    als(NUTZER)
    gm.vorschlagen("GS", RAUM, "MAT", "Papier leer im WC", jetzt=MO)              # eigener Vorschlag
    v = gz.sicht(gr.vorgaenge())
    assert v["tickets"][0]["preis"] == "" and gr.vorgaenge()["tickets"][0]["preis"] == "45.00"   # Original bleibt
    assert all(r["abzug"] == "" and r["snapshot"] == {} for r in v["reklamationen"])
    assert [m["id"] for m in v["malus"]] == ["M-0002"] and v["malus"][0]["betrag"] == ""
    rb = gz.raumbuch_sicht(gr.raumbuch())
    assert "svs" not in rb["raeume"][0] and "lkz_uhr" not in rb["raeume"][0] and rb["raeume"][0]["bezeichnung"] == "WC"
    e = gz.einstellungen_sicht(gr.einstellungen())
    assert e["svs"] == "" and all(k["wert"] == "" for k in e["malus_katalog"])
    als(VORGESETZT)
    v = gz.sicht(gr.vorgaenge())
    assert v["tickets"][0]["preis"] == "45.00" and len(v["malus"]) == 2
    als(OHNE)
    assert gz.sicht(gr.vorgaenge())["tickets"] == []


def test_ansichten():
    assert [a for a in gz.ANSICHT_ROLLE if gz.ansicht_erlaubt(a, NUTZER)] == ["start", "tickets", "reklamationen",
                                                                             "malus"]
    assert gz.ansicht_erlaubt("abrechnung", VORGESETZT) and gz.ansicht_erlaubt("einstellungen", VORGESETZT)
    assert not rk.seite_erlaubt("gebaeudereinigung", "abrechnung", konto=NUTZER)
    assert rk.seite_erlaubt("gebaeudereinigung", "tickets", konto=NUTZER)
    assert not rk.seite_erlaubt("gebaeudereinigung", konto=OHNE)


def test_menueband_und_programme(ordner):
    from modern import menueband as mb
    from modern import menueband_ui as mui

    als(NUTZER)
    r = next(r for r in mb.reiter(mui._ansichten()) if r.key == "gebaeudereinigung")
    sichtbar = [p.text for g in r.gruppen for p in g.punkte if mui._punkt_erlaubt(p)]
    assert "Abrechnung" not in sichtbar and "Auswertung" not in sichtbar and "Tickets" in sichtbar \
        and "Malus" in sichtbar and "Raumbuch" not in sichtbar
    assert any(p[0] == "gebaeudereinigung" for p in mui.programme_sichtbar({"operativ"}))
    als(OHNE)
    assert not any(p[0] == "gebaeudereinigung" for p in mui.programme_sichtbar({"operativ"}))
    p = mb.Punkt("Abrechnung", "x", mb.S("gebaeudereinigung", "abrechnung"))
    als(NUTZER)
    assert not mui._punkt_erlaubt(p)
    als(VORGESETZT)
    assert mui._punkt_erlaubt(p)


# ---- feste Kennungen ------------------------------------------------------------------------------------------------

def test_system_und_formular(ordner):
    _grund()
    als(OHNE)                                                     # angemeldet ohne Rolle
    with gz.als(gz.SYSTEM):
        gr.ticket_frist_setzen("T-0001", datetime(2026, 12, 22, 9, 0), "System darf")
    with gz.als(gz.FORMULAR):
        gr.notiz("T-0001", "Antwort per Formular", MO)            # erlaubt
        gr.ticket_status("T-0001", "in_bearbeitung", MO)
        with pytest.raises(ValueError):
            gr.ticket_preis("T-0001", "1")                        # nicht erlaubt
        with pytest.raises(ValueError):
            gm.pruefen("M-0001", True)
        with pytest.raises(ValueError):
            gr.ticket_anlegen("GS", "", "per Formular anlegen", "mittel")
    with pytest.raises(ValueError):
        gz.als("Jemand").__enter__()
    assert gz.kennung() is None


def test_eskalation_laeuft_fuer_alle(ordner):
    _grund()
    als(NUTZER)
    gr.eskalieren(datetime(2026, 12, 30, 9, 0))                   # Automatik ist an keine Rolle gebunden
    assert gr.vorgaenge()["reklamationen"][0]["status"] == "abgelaufen"
    assert date(2026, 12, 30)
