"""1.83: RIOS-Abgleich – Person in RIOS in einem anderen Zimmer als in INNternat. Erfundene Namen."""

from datetime import date, datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from modern import rios_abgleich_kern as rk


def _b(zimmer, name, von, bis, art="belegt", person="", umzug=""):
    from belegung.gebaeudeplan import Belegung

    return Belegung(zimmer, von, bis, art, name, person=person, umzug=umzug)


@pytest.fixture
def leer_daten(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    return date(2026, 12, 1)


def _stand(rios, eigene, zuw, abgleich=()):
    lage = NS(belegungen={"x": list(eigene)}, abgleich=list(abgleich))
    return NS(plan=NS(belegungen=list(rios)), lage=lage, zuweisungen=list(zuw))


def test_eingezogen_in_anderem_zimmer_wird_gemeldet(leer_daten):
    h = leer_daten
    rios = [_b("GS-2-105", "Beispiel, Erika", h - timedelta(days=20), h + timedelta(days=60))]
    eigene = [_b("GS-2-101", "Beispiel, Erika", h - timedelta(days=20), h + timedelta(days=60), person="id:7")]
    zuw = [{"person": "id:7", "name": "Beispiel, Erika", "zimmer": "GS-2-101", "von": "2026-11-11", "bis": "2027-01-30",
            "status": "belegt", "belegt_am": "2026-12-01T09:00:00"}]
    abw = rk.vergleichen(_stand(rios, eigene, zuw), h)
    assert len(abw) == 1 and abw[0].grund == "eingezogen"
    assert (abw[0].rios_zimmer, abw[0].inn_zimmer) == ("GS-2-105", "GS-2-101")
    assert "RIOS 2-105, INNternat 2-101" in abw[0].text()
    # gleiches Zimmer → kein Unterschied; nur in RIOS (keine eigene Planung) → auch keiner
    assert rk.vergleichen(_stand(rios, [_b("GS-2-105", "Beispiel, Erika", h, h + timedelta(days=9), person="id:7")],
                                 zuw), h) == []
    assert rk.vergleichen(_stand(rios, [], []), h) == []
    # vergangen → nicht mehr gemeldet
    alt = [_b("GS-2-105", "Beispiel, Erika", h - timedelta(days=90), h - timedelta(days=30))]
    assert rk.vergleichen(_stand(alt, eigene, zuw), h) == []


def test_aehnlicher_name_umzug_planung_und_rios_gilt(leer_daten):
    h = leer_daten
    von, bis = h - timedelta(days=5), h + timedelta(days=30)
    rios = [_b("GS-3-201", "Mueller, Kim Lea", von, bis), _b("GS-3-202", "Probe, Alex", von, bis),
            _b("GS-3-203", "Muster, Paula", von, bis)]
    eigene = [_b("GS-3-210", "Müler, Kim", von, bis, person="id:1"),                    # Tippfehler + 2. Vorname
              _b("GS-3-211", "Probe, Alex", h + timedelta(days=3), bis, person="id:2", umzug="u1"),
              _b("GS-3-212", "Muster, Paula", von, bis, person="id:3")]
    zuw = [{"person": "id:1", "name": "Müler, Kim", "zimmer": "GS-3-210", "von": von.isoformat(), "bis": bis.isoformat()},
           {"person": "id:2", "name": "Probe, Alex", "zimmer": "GS-3-202", "von": von.isoformat(), "bis": bis.isoformat()},
           {"person": "id:3", "name": "Muster, Paula", "zimmer": "GS-3-212", "von": von.isoformat(), "bis": bis.isoformat(),
            "vorrang": "planung"},
           {"person": "id:4", "name": "Weiss, Nora", "zimmer": "GS-3-220", "von": von.isoformat(), "bis": bis.isoformat()}]
    abgleich = [NS(art="anders", person="id:4", name="Weiss, Nora", geplant="GS-3-220", gebucht="GS-3-221")]
    abw = {a.name: a for a in rk.vergleichen(_stand(rios, eigene, zuw, abgleich), h)}
    assert abw["Müler, Kim"].grund == "name" and abw["Müler, Kim"].rios_name == "Mueller, Kim Lea"
    assert abw["Probe, Alex"].grund == "umzug"
    assert abw["Muster, Paula"].grund == "planung"
    assert abw["Weiss, Nora"].grund == "rios_gilt" and abw["Weiss, Nora"].rios_zimmer == "GS-3-221"
    # „Andere Person“ und „in RIOS ändern“-Vermerk
    k = abw["Müler, Kim"].kennung
    daten = {"rios_aendern": {abw["Muster, Paula"].kennung: "2026-12-01T10:00:00"}, "andere": [k]}
    abw2 = rk.vergleichen(_stand(rios, eigene, zuw, abgleich), h, daten=daten)
    assert "Müler, Kim" not in {a.name for a in abw2}
    assert abw2[-1].name == "Muster, Paula" and abw2[-1].vermerkt                 # vermerkte zuletzt
    assert "Muster, Paula\t3-203\t3-212" in rk.kopiertext([abw2[-1]])
    # Namensvetter in RIOS (gleicher Name, anderer Zeitraum) → nur die besser passende Buchung zählt
    namensvetter = _b("GS-3-299", "Probe, Alex", von - timedelta(days=2), bis + timedelta(days=40))
    abw3 = [x for x in rk.vergleichen(_stand(rios + [namensvetter], eigene, zuw, abgleich), h) if x.name == "Probe, Alex"]
    assert [x.rios_zimmer for x in abw3] == ["GS-3-202"]
    # ganz andere Person mit gleichem Nachnamen → nichts
    assert rk.vergleichen(_stand([_b("GS-3-230", "Probe, Bernd", von, bis)], eigene[1:2], zuw[1:2]), h) == []


@pytest.fixture
def haus(tmp_path, monkeypatch):
    from belegung import aenderungen, anreiseliste, gebaeudeplan, speicher
    from belegung import zimmerplan as zp

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    heute = date.today()
    anreiseliste.speichern([anreiseliste.Person("Beispiel, Erika", "GS RVL", heute - timedelta(days=10), True, tn_id="11",
                                                abreise=heute + timedelta(days=60))], {})
    plan = gebaeudeplan.Gebaeudeplan("rios.docx", heute, zp.mitgelieferte_zimmer(),
                                     [_b("GS-2-305", "Beispiel, Erika", heute - timedelta(days=10), heute + timedelta(days=60))])
    gebaeudeplan.speichern(plan)
    st = zp.laden()
    zp.zuweisungen_speichern([zp.Zuteilung(st.bedarf[0], st.lage.zimmer["GS-2-301"])])
    alle = zp.zuweisungen_laden()
    for z in alle:                                     # „eingezogen“ – mit Uhrzeit, später am Tag des RIOS-Stands
        z["status"], z["belegt_am"] = "belegt", datetime.now().isoformat(timespec="seconds")
    speicher.schreiben(zp.ZUWEISUNGEN, {"zuweisungen": alle})
    yield heute
    aenderungen.verlauf_leeren()


def test_still_ueberschriebener_fall_wird_sichtbar_und_klaerbar(haus):
    from belegung import zimmerplan as zp
    from modern import kern

    st = zp.laden()
    # das Hauptprogramm zeigt die Person still im INNternat-Zimmer – ohne Hinweis
    assert not [x for x in st.lage.abgleich if x.art == "anders"]
    abw = rk.offen(st, haus)
    assert len(abw) == 1 and abw[0].grund == "eingezogen" and abw[0].rios_zimmer == "GS-2-305"
    karten = kern.karten(st, haus, [])
    assert any(k.id == "rios" and "anderem Zimmer" in k.titel for k in karten)
    # INNternat stimmt → Vermerk „in RIOS ändern“, keine Karte mehr
    rk.innternat_stimmt(abw[0].kennung, haus)
    st = zp.laden()
    assert rk.offen(st, haus) == [] and rk.vergleichen(st, haus)[0].vermerkt
    assert not any(k.id == "rios" for k in kern.karten(st, haus, []))
    assert rk.aufraeumen(st, haus) == 0                     # RIOS zeigt noch das alte Zimmer → Vermerk bleibt
    kern.rueckgaengig()
    # RIOS stimmt → eigene Planung auf 2-305
    rk.rios_stimmt(rk.offen(zp.laden(), haus)[0].kennung, haus)
    st = zp.laden()
    assert next(z for z in st.zuweisungen)["zimmer"] == "GS-2-305" and rk.offen(st, haus) == []
    with pytest.raises(ValueError):
        rk.andere_person("gibt-es-nicht", haus)


def test_recht_und_erinnerung():
    from modern import rechte_kern as rech

    assert rech.recht_fuer(rk.rios_stimmt) == "zuteilen" and rech.recht_fuer(rk.innternat_stimmt) == "zuteilen"
