"""1.97: Anreise absagen (vor dem Anreisetag, auch für eine ganze Anreise) – übersteht Speichern und neues Einlesen;
Hilfsmittel aus dem INNternat-Inventar (auf Zimmer verteilt) erscheinen in der Hilfsmittelverwaltung. Erfundene Namen."""

from datetime import date, timedelta

import pytest

from belegung import aenderungen, anreiseliste
from belegung import zimmerplan as zp
from modern import absage_kern as ak
from modern import kern  # noqa: F401 – installiert die Schichten über der Anreiseliste


@pytest.fixture
def daten(tmp_path, monkeypatch):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    h = date.today()
    an = h + timedelta(days=10)
    p = [anreiseliste.Person("Absage, Anna", "GS KBM", an, True, tn_id="11", abreise=an + timedelta(days=30)),
         anreiseliste.Person("Absage, Bert", "GS KBM", an, True, tn_id="12", abreise=an + timedelta(days=30)),
         anreiseliste.Person("Bleibt, Clara", "GS KBM", an, True, tn_id="13", abreise=an + timedelta(days=30))]
    anreiseliste.speichern(p, {})
    yield h, an
    aenderungen.verlauf_leeren()


def test_ganze_anreise_absagen_und_zurueckholen(daten):
    h, an = daten
    st = zp.laden()
    b = {x.name.split(",")[1].strip(): x for x in st.bedarf}
    zp.zuweisungen_speichern([zp.Zuteilung(b["Anna"], st.lage.zimmer["GS-2-301"])])
    text = ak.absagen(["id:11", "id:12"], "Maßnahme abgesagt", h)                  # vor dem Anreisetag erlaubt
    assert "2 Personen abgesagt" in text and "2-301" in text and "Belegungssystem" in text
    namen = {p.name for p in anreiseliste.laden()[0]}
    assert namen == {"Bleibt, Clara"}
    st = zp.laden()
    assert st.zugewiesen("id:11") is None and {x.schluessel for x in st.bedarf} == {"id:13"}
    # Eine Änderung an einer anderen Person (liest + schreibt die Liste) löscht die Abgesagten nicht dauerhaft
    clara = next(p for p in anreiseliste.laden()[0] if p.tn_id == "13")
    clara.bemerkung = "Allergie"
    anreiseliste.person_speichern(clara, clara.schluessel)
    roh = anreiseliste.laden._orig()[0]
    assert {p.name for p in roh} == {"Absage, Anna", "Absage, Bert", "Bleibt, Clara"}
    assert ak.absagen_liste()["id:11"]["grund"] == "Maßnahme abgesagt"
    # Zurückholen
    assert "wieder in der Anreiseplanung" in ak.zuruecknehmen("id:12")
    assert {p.name for p in anreiseliste.laden()[0]} == {"Absage, Bert", "Bleibt, Clara"}
    with pytest.raises(ValueError):
        ak.zuruecknehmen("id:12")
    with pytest.raises(ValueError):
        ak.absagen([])


def test_neue_anreise_gleiche_person_erscheint_wieder(daten):
    h, an = daten
    ak.absagen(["id:11"], "", h)
    p = next(x for x in anreiseliste.laden._orig()[0] if x.tn_id == "11")
    p.anreise = an + timedelta(days=60)                                         # später neu angemeldet
    anreiseliste.person_speichern(p, "id:11")
    assert "Absage, Anna" in {x.name for x in anreiseliste.laden()[0]}


def test_hilfsmittel_aus_dem_inventar(tmp_path, monkeypatch):
    from belegung import inventar as iv
    from modern import hilfsmittel_kern as hk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    inv = iv.Inventar()
    dh = iv.Gegenstand("Duschhocker", "Bad", 4)
    gr = iv.Gegenstand("Haltegriff", "Hilfsmittel", None)
    st = iv.Gegenstand("Stuhl", "Möbel", 10)
    for g in (dh, gr, st):
        inv.gegenstand_speichern(g)
    inv.setzen("GS-2-101", dh.id, 1)
    inv.setzen("GS-2-102", dh.id, 1)
    inv.setzen("GS-2-102", gr.id, 2)
    inv.setzen("GS-2-101", st.id, 1)
    iv.speichern(inv)
    x = {e["name"]: e for e in hk.im_inventar()}
    assert set(x) == {"Duschhocker", "Haltegriff"}                     # Stuhl ist kein Hilfsmittel
    assert x["Duschhocker"]["art"] == "Duschhocker" and x["Duschhocker"]["verteilt"] == 2
    assert x["Haltegriff"]["zimmer"] == [("GS-2-102", 2)] and x["Haltegriff"]["bestand"] is None
    assert hk.inventar_je_art() == {"Duschhocker": 2, "Haltegriff": 2}
    assert hk.ist_hilfsmittel("Toilettensitzerhöhung weiß", "Bad") and not hk.ist_hilfsmittel("Lampe", "Elektro")
