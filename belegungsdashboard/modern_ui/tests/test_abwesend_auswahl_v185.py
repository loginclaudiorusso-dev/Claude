"""1.85: Abwesenheit/Schlüssel – Name aus dem Plan wählen; „Person hinzufügen“ warnt, wenn die Person schon im Plan
steht (keine Doppelbelegung). Erfundene Namen."""

from datetime import date, timedelta

import pytest


@pytest.fixture
def haus(tmp_path, monkeypatch):
    from belegung import aenderungen, gebaeudeplan
    from belegung import zimmerplan as zp
    from belegung.gebaeudeplan import Belegung

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    h = date.today()
    bel = [Belegung("GS-2-305", h - timedelta(days=100), h + timedelta(days=5), "belegt", "Beispiel, Erika", "GS IK"),
           Belegung("GS-2-305", h + timedelta(days=6), h + timedelta(days=90), "belegt", "Beispiel, Erika", "GS IK"),
           Belegung("GS-2-306", h + timedelta(days=200), h + timedelta(days=300), "belegt", "Später, Sam", "GS IK"),
           Belegung("GS-2-307", h - timedelta(days=90), h - timedelta(days=10), "belegt", "Früher, Fritz", "GS IK")]
    gebaeudeplan.speichern(gebaeudeplan.Gebaeudeplan("rios.docx", h, zp.mitgelieferte_zimmer(), bel))
    yield h
    aenderungen.verlauf_leeren()


def test_bewohner_auswahl_fuer_abwesenheit(haus):
    from belegung import zimmerplan as zp
    from modern import haus_kern as hk

    aus = hk.bewohner_auswahl(zp.laden().lage, haus)
    assert [(n, z) for n, z, _v, _b in aus] == [("Beispiel, Erika", "GS-2-305")]      # einmal, nicht zweimal
    n, z, v, b = aus[0]
    assert v == haus - timedelta(days=100) and b == haus + timedelta(days=90)
    # Abwesenheit mit diesem Namen wird der Person zugeordnet – keine neue Belegung
    hk.abw_anlegen(n, z, haus, haus + timedelta(days=20), "praktikum")
    assert hk.abwesend_am(hk.abw_laden(), "Beispiel, Erika", "GS-2-305", haus + timedelta(days=3)) is not None
    st = zp.laden()
    assert len([x for x in st.lage.belegungen["GS-2-305"] if "Beispiel" in x.name]) == 1


def test_person_hinzufuegen_warnt_bei_dublette(haus):
    from belegung import anreiseliste
    from belegung import zimmerplan as zp
    from modern import anreisen_kern as ank

    da = ank.schon_im_plan(zp.laden(), "Beispiel, Erika", haus + timedelta(days=10), haus + timedelta(days=60))
    assert da and da[0][1] == "GS-2-305"
    assert ank.schon_im_plan(zp.laden(), "Beispel, Erika", haus, None)                  # Tippfehler: auch erkannt
    with pytest.raises(ValueError, match="steht schon im Plan"):
        ank.person_anlegen("Beispiel, Erika", "GS IK", haus + timedelta(days=10), haus + timedelta(days=60))
    assert anreiseliste.laden()[0] == []
    # bewusst andere Person mit gleichem Namen → mit „trotzdem“ möglich; ganz anderer Name → ohne Warnung
    ank.person_anlegen("Beispiel, Erika", "GS IK", haus + timedelta(days=10), haus + timedelta(days=60), trotzdem=True)
    ank.person_anlegen("Neu, Nina", "GS IK", haus + timedelta(days=10), haus + timedelta(days=60))
    assert len(anreiseliste.laden()[0]) == 2
    # wer erst viel später kommt, stört nicht
    assert ank.schon_im_plan(zp.laden(), "Später, Sam", haus, haus + timedelta(days=30)) == []
