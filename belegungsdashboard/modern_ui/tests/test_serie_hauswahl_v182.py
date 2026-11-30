"""1.82: Wiederkehrende Anreisen (Serie) und Hauswahl in der Zimmerübersicht. Erfundene Daten."""

from datetime import date
from types import SimpleNamespace as NS

import pytest

from modern import serien_kern as sk


@pytest.fixture
def daten(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    return tmp_path


def test_termine_wochen_monat_und_grenzen():
    assert sk.termine(date(2026, 12, 7), "w1", anzahl=3) == [date(2026, 12, 7), date(2026, 12, 14), date(2026, 12, 21)]
    assert sk.termine(date(2026, 12, 7), "w2", bis=date(2027, 1, 4)) == [date(2026, 12, 7), date(2026, 12, 21),
                                                                         date(2027, 1, 4)]
    # Monat: gleicher Tag, am Monatsende der letzte Tag
    assert sk.termine(date(2027, 1, 31), "m1", anzahl=3) == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]
    assert len(sk.termine(date(2026, 12, 7), "w1", anzahl=500)) == sk.MAX_TERMINE
    with pytest.raises(ValueError):
        sk.termine(date(2026, 12, 7), "w1")                         # weder Ende noch Anzahl
    with pytest.raises(ValueError):
        sk.termine(date(2026, 12, 7), "w1", bis=date(2026, 12, 1))


def test_namen_plaetze_und_pruefung():
    assert sk.namen("Kurs Elektro", "", 2) == ["Kurs Elektro, Platz 1", "Kurs Elektro, Platz 2"]
    assert sk.namen("Kurs", "Beispiel, Erika\n\n  Muster,  Kim ", 9) == ["Beispiel, Erika", "Muster, Kim"]
    for text in ("Ohne Komma", "Beispiel, Erika\nbeispiel, erika"):
        with pytest.raises(ValueError):
            sk.namen("Kurs", text)
    with pytest.raises(ValueError):
        sk.namen("Kurs", "", 0)
    p = sk.planen("Kurs", date(2026, 12, 7), "w1", anzahl_termine=4, anzahl_personen=3, dauer_tage=5)
    assert p.personen == 12 and "4 Termine" in p.text() and "je 5 Tage" in p.text()


def test_serie_anlegen_entfernen_rueckgaengig(daten):
    from belegung import anreiseliste

    from modern import kern

    msg = sk.serie_anlegen("Kurs Elektro", "GS Probe", date(2026, 12, 7), "w1", anzahl_termine=3, anzahl_personen=2,
                           dauer_tage=4)
    assert "6 Anreisen an 3 Terminen" in msg
    ps, _ = anreiseliste.laden()
    assert len(ps) == 6 and {p.anreise for p in ps} == {date(2026, 12, 7), date(2026, 12, 14), date(2026, 12, 21)}
    assert all(p.abreise == date(2026, 12, 11) for p in ps if p.anreise == date(2026, 12, 7))
    assert ps[0].massnahme == "GS Probe" and "[S-" in ps[0].bemerkung
    # noch einmal gleich anlegen → keine Doppelten
    assert "6 gab es schon" in sk.serie_anlegen("Kurs Elektro", "GS Probe", date(2026, 12, 7), "w1", anzahl_termine=3,
                                                anzahl_personen=2, dauer_tage=4)
    assert len(anreiseliste.laden()[0]) == 6
    ser = sk.serien()
    assert len(ser) == 1 and ser[0].bezeichnung == "Kurs Elektro" and len(ser[0].termine) == 3   # 2. Lauf: nichts neu
    s = ser[0]
    # künftige ab dem 14.12. entfernen – der erste Termin bleibt
    assert "4 künftige Anreisen" in sk.serie_entfernen(s.sid, date(2026, 12, 14))
    assert {p.anreise for p in anreiseliste.laden()[0]} == {date(2026, 12, 7)}
    with pytest.raises(ValueError):
        sk.serie_entfernen(s.sid, date(2026, 12, 14))
    kern.rueckgaengig()
    assert len(anreiseliste.laden()[0]) == 6
    with pytest.raises(ValueError):
        sk.serie_anlegen("", "GS Probe", date(2026, 12, 7), "w1", anzahl_termine=1, anzahl_personen=1)


def test_serie_recht_und_menue():
    from modern import menueband as mb
    from modern import rechte_kern as rk

    assert rk.recht_fuer(sk.serie_anlegen) == "anreisen" and rk.recht_fuer(sk.serie_entfernen) == "anreisen"
    punkte = [q for r in mb.reiter({}) if r.key == "anreisen" for g in r.gruppen for q in g.punkte]
    assert any(q.ziel == mb.A("serie") for q in punkte)


def test_uebersicht_hauswahl(monkeypatch):
    from modern import seite_zimmer, zimmer_kern as zk

    monkeypatch.setattr(zk, "uebersicht", lambda stand, tag: {"2": {"1. OG": []}, "3.1": {"EG": []}})
    a = NS(ansicht_von=lambda *_: "uebersicht", zl_haus="3.1", stand=None, zu_tag=date(2026, 12, 1))
    seite_zimmer.daten(a)
    assert list(a.daten["haeuser"]) == ["3.1"]
    a.zl_haus = ""                                                       # Alle Häuser
    seite_zimmer.daten(a)
    assert list(a.daten["haeuser"]) == ["2", "3.1"]
    a.zl_haus = "9"                                                      # unbekanntes Haus → alle zeigen
    seite_zimmer.daten(a)
    assert len(a.daten["haeuser"]) == 2
    assert [t for _d, t in seite_zimmer.TAG_SPRUENGE] == ["in 1 Woche", "in 2 Wochen", "in 4 Wochen"]
