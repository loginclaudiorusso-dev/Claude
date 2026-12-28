"""1.92/1.93: Hilfsmittel als eigenes Programm (Reinigung des Internats bleibt Registerkarte) (über „Programme“); Hilfsmittelverwaltung mit Einzelgeräten.
Nur erfundene Namen."""

import json
from datetime import date, timedelta

import pytest

from modern import hilfsmittel_kern as hk
from modern import menueband as mb
from modern import menueband_ui as mbu

H = date(2026, 12, 2)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def test_programme_und_module():
    assert [k for k, *_r in mb.PROGRAMME] == ["", "hilfsmittel", "gebaeudereinigung", "kennzahlen"]       # 1.95
    assert mb.modul_von("hilfsmittel") == "hilfsmittel" and mb.modul_von("reinigung") == ""
    assert mb.modul_von("zimmer") == "" and mb.modul_von("heute") == ""
    rs = {r.key: r for r in mb.reiter(mbu._ansichten())}
    assert rs["reinigung"].modul == "" and rs["reinigung"].bereich == "operativ"      # 1.93: bleibt im INNternat
    assert rs["hilfsmittel"].modul == "hilfsmittel" and rs["gebaeudereinigung"].modul == "gebaeudereinigung"
    assert all(not r.modul for k, r in rs.items() if k not in ("hilfsmittel", "gebaeudereinigung"))
    ziele = {z[1:3] for g in rs["hilfsmittel"].gruppen for p in g.punkte for z in [p.ziel] if z[0] == "seite"}
    assert ziele == {("hilfsmittel", "uebersicht"), ("hilfsmittel", "geraete"), ("hilfsmittel", "ausgaben"),
                     ("hilfsmittel", "bedarf"), ("hilfsmittel", "handy")}                 # 3.4
    assert [p[0] for p in mbu.programme_sichtbar({"operativ"})] == ["", "hilfsmittel", "gebaeudereinigung", "kennzahlen"]
    assert [p[0] for p in mbu.programme_sichtbar({"strategisch"})] == [""]          # nur Steuerung: kein Knopf


def test_geraete_ausgabe_rueckgabe_aufbereitung(ordner):
    assert "HM-0001 bis HM-0003" in hk.geraet_anlegen("Rollator", "faltbar", "Keller", H + timedelta(days=20),
                                                      anzahl=3, heute=H)
    hk.geraet_anlegen("Duschhocker", heute=H)
    assert hk.verfuegbar()["Rollator"] == (3, 0, 3)
    t = hk.ausgeben("Rollator", "Beispiel, Erika", "GS-2-101", H, H + timedelta(days=10), gruppe="Internat")
    assert "HM-0001" in t                                            # niedrigste freie Nummer
    g3 = next(g for g in hk.geraete() if g.nr == "HM-0003")
    assert "HM-0003" in hk.ausgeben("Rollator", "Muster, Kim", heute=H, geraet=g3.id, gruppe="Pendler")
    with pytest.raises(ValueError):
        hk.ausgeben("Rollator", "Probe, Sam", heute=H, geraet=g3.id)          # schon ausgegeben
    assert hk.verfuegbar()["Rollator"] == (3, 2, 1)
    kz = hk.kennzahlen(H)
    assert kz["ausgegeben"] == 2 and kz["verfuegbar"] == 2 and kz["pruefung"] == 3   # Prüfung in 20 Tagen: bald fällig
    aid = next(a.id for a in hk.ausgaben() if a.name == "Beispiel, Erika")
    assert "Aufbereitung" in hk.zuruecknehmen(aid, H + timedelta(days=12))
    o = hk.offen_je_geraet()
    g1 = next(g for g in hk.geraete() if g.nr == "HM-0001")
    assert hk.status(g1, o) == "aufbereitung" and hk.verfuegbar()["Rollator"] == (3, 1, 1)
    with pytest.raises(ValueError):
        hk.zustand_setzen(g3.id, "defekt")                                   # ausgegeben → erst zurück
    hk.zustand_setzen(g1.id, "verfuegbar")
    assert hk.verfuegbar()["Rollator"] == (3, 1, 2)
    assert [x.name for x in hk.historie(g1.id)] == ["Beispiel, Erika"]
    hk.geprueft(g1.id, H + timedelta(days=365))
    assert len(hk.pruefung_faellig(H)) == 2
    hk.zustand_setzen(g1.id, "ausgesondert")
    assert hk.verfuegbar()["Rollator"] == (2, 1, 1)
    # Beleg und Liste
    aid2 = next(a.id for a in hk.ausgaben() if a.name == "Muster, Kim")
    html = hk.quittung_html(aid2, "Hilfsmittel · Teststandort")
    assert "HM-0003" in html and "Muster, Kim" in html and "Unterschrift" in html
    csv = hk.geraete_csv()
    assert csv.splitlines()[0].startswith("Nr;Art") and "HM-0003;Rollator" in csv and "Muster, Kim" in csv


def test_reservierung_und_ueberfaellig(ordner):
    hk.geraet_anlegen("Rollstuhl", heute=H)
    hk.anfrage_anlegen("Rollstuhl", "Probe, Sam", H + timedelta(days=3), H + timedelta(days=10), "Pendler")
    with pytest.raises(ValueError):
        hk.anfrage_anlegen("Rollstuhl", "Probe, Sam", H, H - timedelta(days=1))
    f = hk.anfragen()[0]
    assert f.offen and hk.kennzahlen(H)["reservierungen"] == 1
    hk.ausgeben("Rollstuhl", "Probe, Sam", heute=H + timedelta(days=3), bis=H + timedelta(days=10), gruppe="Pendler",
                anfrage=f.id)
    assert not hk.anfragen()[0].offen                                         # Reservierung erledigt
    assert [a.name for a in hk.ueberfaellig(H + timedelta(days=11))] == ["Probe, Sam"]
    aid = hk.ausgaben()[0].id
    hk.verlaengern(aid, H + timedelta(days=20))
    assert hk.ueberfaellig(H + timedelta(days=11)) == []
    hk.zuruecknehmen(aid, H + timedelta(days=15), "defekt")
    assert hk.kennzahlen(H)["defekt"] == 1


def test_alter_bestand_wird_zu_geraeten(ordner):
    p = ordner / "importe" / "modern_hilfsmittel.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"bestand": {"Duschhocker": 2, "Rollator": 1}, "ausgaben": []}), encoding="utf-8")
    gs = hk.geraete()
    assert [(g.nr, g.art) for g in gs] == [("HM-0001", "Duschhocker"), ("HM-0002", "Duschhocker"),
                                           ("HM-0003", "Rollator")]
    hk.bestand_setzen("Duschhocker", 1)                                       # überzähliges verfügbares aussondern
    assert hk.verfuegbar()["Duschhocker"] == (1, 0, 1)
    hk.bestand_setzen("Rollator", 3)
    assert hk.verfuegbar()["Rollator"] == (3, 0, 3) and hk.geraete()[-1].nr == "HM-0005"
