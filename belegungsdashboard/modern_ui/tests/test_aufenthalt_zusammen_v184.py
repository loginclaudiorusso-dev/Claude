"""1.84: Lückenlos anschließende RIOS-Buchungen derselben Person im selben Zimmer = ein Aufenthalt. Erfundene Namen."""

from datetime import date, timedelta

import pytest

from modern import aufenthalt_zusammen as az


def _b(zimmer, name, von, bis, art="belegt", person="", umzug="", massnahme="GS IK 2506"):
    from belegung.gebaeudeplan import Belegung

    return Belegung(zimmer, von, bis, art, name, massnahme, person=person, umzug=umzug)


D = date


def test_drei_buchungen_werden_eins_luecke_und_andere_nicht():
    bs = [_b("Z", "Beispiel, Erika", D(2026, 1, 21), D(2026, 9, 30)),
          _b("Z", "Beispiel, Erika", D(2026, 10, 1), D(2027, 3, 31)),
          _b("Z", "Beispiel, Erika", D(2027, 4, 1), D(2027, 6, 24), massnahme="GS IK 2604")]
    neu, info = az.zusammenlegen(bs)
    assert len(neu) == 1 and (neu[0].von, neu[0].bis) == (D(2026, 1, 21), D(2027, 6, 24))
    assert neu[0].massnahme == "GS IK 2604" and len(info[0][1]) == 3
    # Lücke von 10 Tagen (Praktikum außer Haus) → getrennt; andere Person / Umzugsteil / andere Art → getrennt
    for weitere in ([_b("Z", "Beispiel, Erika", D(2026, 10, 11), D(2027, 3, 31))],
                    [_b("Z", "Muster, Kim", D(2026, 10, 1), D(2027, 3, 31))],
                    [_b("Z", "Beispiel, Erika", D(2026, 10, 1), D(2027, 3, 31), umzug="u1")],
                    [_b("Z", "Beispiel, Erika", D(2026, 10, 1), D(2027, 3, 31), art="geplant")]):
        assert len(az.zusammenlegen(bs[:1] + weitere)[0]) == 2
    # überlappend (RIOS doppelt gebucht) → auch eins; Schreibweise „Erika Beispiel“ = gleiche Namensteile
    neu, _ = az.zusammenlegen([bs[0], _b("Z", "Erika Beispiel", D(2026, 9, 20), D(2026, 12, 31))])
    assert len(neu) == 1 and neu[0].bis == D(2026, 12, 31)


@pytest.fixture
def haus(tmp_path, monkeypatch):
    from belegung import aenderungen, gebaeudeplan
    from belegung import zimmerplan as zp

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    h = date.today()
    teile = [(h - timedelta(days=100), h + timedelta(days=5)), (h + timedelta(days=6), h + timedelta(days=60)),
             (h + timedelta(days=61), h + timedelta(days=120))]
    plan = gebaeudeplan.Gebaeudeplan("rios.docx", h, zp.mitgelieferte_zimmer(),
                                     [_b("GS-2-305", "Beispiel, Erika", v, b) for v, b in teile])
    gebaeudeplan.speichern(plan)
    yield h, teile
    aenderungen.verlauf_leeren()


def test_keine_abreise_an_der_nahtstelle_und_zimmerkarte(haus):
    from belegung import zimmerplan as zp
    from modern import abreise_kern, zimmer_kern as zk

    h, teile = haus
    st = zp.laden()
    eigene = [b for b in st.lage.belegungen["GS-2-305"] if b.name == "Beispiel, Erika"]
    assert len(eigene) == 1 and (eigene[0].von, eigene[0].bis) == (teile[0][0], teile[2][1])
    nahtstelle = abreise_kern.abreisen(st, teile[0][1], teile[1][1], personen=[])
    assert not [a for a in nahtstelle if a.zimmer == "GS-2-305"]          # vorher: zwei falsche Abreisen
    karte = zk.karte(st, "GS-2-305", h)
    assert any("ein Aufenthalt aus 3 Buchungen" in t for _z, t, _a in karte.belegungen)
    assert len([p for p in karte.personen if "Beispiel" in p.name]) == 1
    # RIOS selbst bleibt unverändert (3 Buchungen gespeichert)
    from belegung import gebaeudeplan

    assert len([b for b in gebaeudeplan.laden()[0].belegungen if b.name == "Beispiel, Erika"]) == 3
