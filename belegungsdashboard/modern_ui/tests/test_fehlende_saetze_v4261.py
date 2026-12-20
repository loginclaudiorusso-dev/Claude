"""4.26.1: Die Reinigungskosten nennen, welche Kostensätze fehlen (statt nur „ohne Satz“). Erfundene Werte."""

from datetime import date

from modern import reinigung_austausch as ra
from modern import reinigungskosten_kern as rk


def _sz(**ueber):
    s = {"wasserhygiene": {"preis": "", "preis_gaeste": ""},
         "grundreinigung": {"saetze": {"einzel": "", "doppel": "", "gaeste": "", "mieter": ""}},
         "sonder": {"standard": "", "je_kategorie": {k: "" for k in rk.SONDER_KATEGORIEN}},
         "unterhalt": {"satz": ""}, "nur_bestaetigt": True, "wh_laut_plan": True, "sonder_nach_abnahme": False}
    for k, v in ueber.items():
        s[k] = v
    return s


def _plan():
    posten = [{"id": "UH|1", "art": "unterhalt", "datum": "2026-11-02", "menge": 1, "kategorie": "einzel"},
              {"id": "UH|2", "art": "unterhalt", "datum": "2026-11-09", "menge": 1, "kategorie": "einzel"},
              {"id": "GR|1", "art": "grundreinigung", "datum": "2026-11-03", "menge": 1, "kategorie": "einzel",
               "internat_erledigt": True},
              {"id": "GR|2", "art": "grundreinigung", "datum": "2026-11-04", "menge": 2, "kategorie": "mieter",
               "internat_erledigt": True},
              {"id": "WH|1", "art": "wasserhygiene", "datum": "2026-11-05", "menge": 1, "kategorie": ""}]
    return {"posten": posten}


def _rechnen(sz):
    return rk.rechnen("2026-11", ["GS"], {"GS": ra.Gelesen(_plan())}, ra.Gelesen(None), sz, date(2026, 12, 20))


def test_alle_fehlenden_saetze_benannt():
    a = _rechnen(_sz())
    f = dict(rk.fehlende_saetze(a))
    assert f == {"Unterhaltsreinigung Zimmer – € je Zimmer und Woche": 2, "Grundreinigung Einzelzimmer": 1,
                 "Grundreinigung Mieter-Apartment": 2, "Wasserhygiene – € je Spülung": 1}
    assert a.fehlt["unterhalt"] == 2 and a.fehlt["grundreinigung"] == 3 and a.fehlt["wasserhygiene"] == 1


def test_nach_dem_eintragen_fehlt_nur_noch_mieter():
    a = _rechnen(_sz(unterhalt={"satz": "3.10"}, wasserhygiene={"preis": "2.50", "preis_gaeste": ""},
                     grundreinigung={"saetze": {"einzel": "17.375", "doppel": "17.375", "gaeste": "", "mieter": ""}}))
    assert rk.fehlende_saetze(a) == [("Grundreinigung Mieter-Apartment", 2)]
    assert a.summen["unterhalt"] == "6.20" and a.summen["grundreinigung"] == "17.38"


def test_alter_abschluss_ohne_kategorie_bleibt_lesbar():
    d = _rechnen(_sz()).zu_dict()
    for z in d["zeilen"]:
        z.pop("kategorie")
    a = rk.Aufstellung.aus_dict(d)
    assert ("Grundreinigung (Zimmerart unbekannt)", 3) in rk.fehlende_saetze(a)
