"""1.89: Oberreiter Operativ/Strategisch, Reiter Reinigung und Hilfsmittel, Kalkulation Internat/Gesamt.
Erfundene Daten."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

import pytest

from modern import hilfsmittel_kern as hk
from modern import menueband as mb
from modern import zimmerkosten_kern as zk

P = {**zk.STANDARD, "baukosten_m2": 2000.0, "nebenkosten_prozent": 0.0, "m2_ez": 30.0, "zins_prozent": 0.0,
     "instandhaltung_prozent": 0.0, "betriebskosten_m2": 0.0, "gemeinkosten_prozent": 0.0, "variabel_nacht": 5.0,
     "moebel_ez": 0.0, "moebel_dz": 0.0}


def test_bereiche_ueber_rechte():
    """1.90: kein Umschalter – die Rechte „Bereich Operativ/Strategisch“ bestimmen die Registerkarten."""
    from modern import rechte_kern as rk

    rs = [r for r in mb.reiter({}) if not r.kontext]
    op = [r.titel for r in rs if mb.im_bereich(r, {"operativ"})]
    st = [r.titel for r in rs if mb.im_bereich(r, {"strategisch"})]
    beide = [r.titel for r in rs if mb.im_bereich(r, {"operativ", "strategisch"})]
    assert op == ["Übersicht", "Anreisen", "Zimmer & Haus", "Belegung", "Reinigung", "Hilfsmittel", "Gebäudereinigung",
                  "KI-Assistent", "Verwaltung"]
    assert st == ["Belegung", "Steuerung", "KI-Assistent", "Verwaltung"]
    assert beide == [r.titel for r in rs]
    konto = lambda rechte, admin=False: NS(admin=admin, rechte=rechte)          # noqa: E731
    assert rk.bereiche(konto(rk.vorlage("mitarbeiter"))) == {"operativ"}
    assert rk.bereiche(konto(rk.vorlage("leitung"))) == {"operativ", "strategisch"}
    assert rk.bereiche(konto(None)) == {"operativ"}                               # ohne gespeicherte Rechte: Mitarbeiter
    assert rk.bereiche(konto([], admin=True)) == {"operativ", "strategisch"}
    # Konten bis 1.89 (ohne Bereich-Häkchen): operativ, mit „Auswertung“ auch strategisch
    assert rk.bereiche(konto(["auswertung", "planung"])) == {"operativ", "strategisch"}
    assert rk.bereiche(konto(["reinigung"])) == {"operativ"}
    # Belegung und Engpässe ohne „sehen“-Recht erreichbar, Prognose nicht
    nur = konto(["operativ", "reinigung"])
    assert rk.seite_erlaubt("auswertung", "belegung", nur) and rk.seite_erlaubt("auswertung", "zimmer", nur)
    assert not rk.seite_erlaubt("auswertung", "prognose", nur)


def test_kostenbloecke_internat_und_gesamt():
    bl = zk.bloecke_mit([{"key": "internatsdienst", "menge": 2.0, "satz": 50000.0, "an": True},
                         {"key": "verpflegung", "menge": 8.0, "an": True},
                         {"key": "verwaltung", "menge": 0.5, "satz": 60000.0, "an": True}])
    i = zk.rechnen({"A": (10, 0, 10)}, P, naechte_je_gruppe={"UWT": 1825}, erloese={"UWT": 51.0}, bloecke=bl,
                   sicht="internat")
    g = zk.rechnen({"A": (10, 0, 10)}, P, naechte_je_gruppe={"UWT": 1825}, erloese={"UWT": 51.0}, bloecke=bl,
                   sicht="gesamt")
    # Internat: AfA 12.000 + 2 Stellen × 50.000 = 112.000; Gesamt zusätzlich 0,5 × 60.000 = 30.000 und 8 € je Nacht
    assert i.fix == pytest.approx(112_000) and g.fix == pytest.approx(142_000)
    assert i.kosten_nacht == pytest.approx(112_000 / 1825 + 5)
    assert g.kosten_nacht == pytest.approx(142_000 / 1825 + 5 + 8)
    assert ("Internatsdienst / Betreuung", 100_000) in i.posten and "Verwaltung und Leitung (Anteil)" not in dict(i.posten)
    assert dict(g.posten)["Verwaltung und Leitung (Anteil)"] == pytest.approx(30_000)
    aus = [dict(b, an=False) if b["key"] == "verwaltung" else b for b in bl]       # Block ausgeschaltet
    assert zk.rechnen({"A": (10, 0, 10)}, P, naechte_je_gruppe={"UWT": 1825}, bloecke=aus, sicht="gesamt").fix \
        == pytest.approx(112_000)


def test_kosten_speichern_je_sicht_und_altes_format(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen, speicher

    aenderungen.verlauf_leeren()
    speicher.schreiben(zk.DATEI, {"erloese": {"UWT": 51.0}})                  # Format bis 1.88
    d = zk.laden()
    assert d["sicht"] == "internat" and d["erloese"] == {"UWT": 51.0} and len(d["bloecke"]) == len(zk.BLOECKE)
    zk.speichern(erloese={"UWT": 51.0}, sicht="gesamt")
    zk.speichern(erloese={"UWT": 95.0})                                          # jetzt in der Sicht Gesamt
    d = zk.laden()
    assert d["sicht"] == "gesamt" and d["erloese"] == {"UWT": 95.0} and d["erloese_je_sicht"]["internat"] == {"UWT": 51.0}
    with pytest.raises(ValueError):
        zk.speichern(sicht="quatsch")
    aenderungen.verlauf_leeren()


def test_hilfsmittel_bedarf_ausgabe_bestand(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    h = date(2026, 12, 1)
    assert hk.arten_aus("benötigt Duschhocker und Rollator") == ["Duschhocker", "Rollator"]
    pers = [NS(name="Beispiel, Erika", schluessel="id:1", bemerkung="ev. Anr. braucht Duschhocker", anreise=h + timedelta(days=3),
               abreise=h + timedelta(days=40)),
            NS(name="Muster, Kim", schluessel="id:2", bemerkung="Rollator", anreise=h - timedelta(days=5), abreise=None),
            NS(name="Später, Sam", schluessel="id:3", bemerkung="Rollstuhl", anreise=h + timedelta(days=60), abreise=None),
            NS(name="Ohne, Olga", schluessel="id:4", bemerkung="Allergiker", anreise=h, abreise=None)]
    stand = NS(zugewiesen=lambda s: {"zimmer": "GS-2-101"} if s == "id:1" else None)
    b = hk.bedarf(stand, h, 14, pers)
    assert [x.name for x in b] == ["Muster, Kim", "Beispiel, Erika"] and b[0].im_haus and b[1].zimmer == "GS-2-101"
    hk.bestand_setzen("Duschhocker", 2)
    assert "ausgegeben" in hk.ausgeben("Duschhocker", "Beispiel, Erika", "GS-2-101", h, h + timedelta(days=40))
    assert "keins mehr frei" in hk.ausgeben("Rollator", "Muster, Kim", "", h - timedelta(days=5), h - timedelta(days=1))
    assert hk.verfuegbar()["Duschhocker"] == (2, 1, 1) and hk.verfuegbar()["Rollator"] == (0, 1, -1)
    b = hk.bedarf(stand, h, 14, pers)
    assert b[1].fehlt == [] and b[1].ausgegeben == ["Duschhocker"]
    assert [x.name for x in hk.ueberfaellig(h)] == ["Muster, Kim"]
    aid = next(x.id for x in hk.ausgaben() if x.name == "Muster, Kim")
    hk.zuruecknehmen(aid, h)
    assert hk.ueberfaellig(h) == [] and hk.verfuegbar()["Rollator"] == (0, 0, 0)
    with pytest.raises(ValueError):
        hk.zuruecknehmen(aid, h)
    with pytest.raises(ValueError):
        hk.ausgeben("", "Beispiel, Erika")
    aenderungen.verlauf_leeren()
