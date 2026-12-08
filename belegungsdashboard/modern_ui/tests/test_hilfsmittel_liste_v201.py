"""2.1: Hilfsmittel – Inventarliste (Excel/CSV) einlesen, Namen vereinheitlichen. Erfundene Daten."""

from datetime import date

import openpyxl
import pytest

from modern import hilfsmittel_kern as hk

H = date(2026, 12, 4)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _xlsx(p):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Inventarliste Hilfsmittel (Beispiel)"])
    ws.append([])
    ws.append(["Lfd.", "Gegenstand", "Modell", "Anzahl", "Inv.-Nr.", "Lagerort", "Wartung", "Bemerkung"])
    ws.append([1, "Dusch-Hocker", "weiß", 3, None, "Keller", None, None])
    ws.append([2, "Rollator faltbar", "Leicht", 1, "R-17", "Keller", "01.03.2027", "neu"])
    ws.append([3, "Hocker Dusche", None, 2, None, "Lager 2", None, None])
    ws.append([4, "Badewannenbrett", None, 1, None, None, None, None])
    ws.append([None, "Summe", None, 7, None, None, None, None])
    wb.save(p)


def test_einheitliche_namen():
    assert hk.schluessel("Dusch-Hocker") == hk.schluessel("duschhocker") == "duschhocker"
    assert hk.vorschlag("Dusch-Hocker", {}, []) == "Duschhocker"                   # festes Muster
    assert hk.vorschlag("Rollator faltbar", {}, []) == "Rollator"
    assert hk.vorschlag("Rolator", {}, []) == "Rollator"                            # Tippfehler (sehr ähnlich)
    assert hk.vorschlag("Hocker Dusche", {}, []) == ""                              # unsicher → Mensch entscheidet
    assert hk.vorschlag("Hocker Dusche", {"hockerdusche": "Duschhocker"}, []) == "Duschhocker"   # gemerkt


def test_liste_einlesen_und_merken(ordner):
    p = ordner / "liste.xlsx"
    _xlsx(p)
    li = hk.liste_lesen(p)
    assert li["spalten"]["art"] == "Gegenstand" and li["spalten"]["nr"] == "Inv.-Nr." and li["spalten"]["pruef"] == "Wartung"
    assert len(li["zeilen"]) == 4                                                    # ohne Titel und Summe
    vs = {e["roh"]: e for e in hk.liste_vorschau(li["zeilen"])}
    assert vs["Dusch-Hocker"]["vorschlag"] == "Duschhocker" and vs["Hocker Dusche"]["vorschlag"] == ""
    zuord = {e: v["vorschlag"] for e, v in vs.items()}
    with pytest.raises(ValueError, match="einheitliche Bezeichnung"):
        hk.liste_einlesen(li["zeilen"], zuord, H)
    zuord.update({"Hocker Dusche": "Duschhocker", "Badewannenbrett": "Badewannenbrett"})
    assert "7 Geräte neu" in hk.liste_einlesen(li["zeilen"], zuord, H)
    arten = hk.arten_im_einsatz()
    assert arten == {"Badewannenbrett": 1, "Duschhocker": 5, "Rollator": 1}
    r = next(g for g in hk.geraete() if g.art == "Rollator")
    assert r.nr == "R-17" and r.pruef_bis == "2027-03-01" and r.ort == "Keller" and r.bezeichnung == "Leicht"
    # gemerkt: beim nächsten Mal sofort richtig; gleiche Inventarnummer wird aktualisiert, nicht doppelt angelegt
    vs2 = {e["roh"]: e["vorschlag"] for e in hk.liste_vorschau(li["zeilen"])}
    assert vs2["Hocker Dusche"] == "Duschhocker"
    hk.liste_einlesen([li["zeilen"][1]], {"Rollator faltbar": "Rollator"}, H)
    assert sum(1 for g in hk.geraete() if g.art == "Rollator") == 1
    # neue Eingabe von Hand wird vereinheitlicht
    hk.geraet_anlegen("Dusch-Hocker", heute=H)
    assert hk.arten_im_einsatz()["Duschhocker"] == 6


def test_zusammenfuehren_und_csv(ordner):
    hk.geraet_anlegen("Toilettenstuhl", heute=H)
    hk.geraet_anlegen("Toiletten-Stuhl mobil", heute=H)
    assert {frozenset(x) for x in hk.namen_aehnlich()} == {frozenset({"Toiletten-Stuhl mobil", "Toilettenstuhl"})}
    assert "1 Einträge" in hk.arten_zusammenfuehren("Toiletten-Stuhl mobil", "Toilettenstuhl")
    assert hk.arten_im_einsatz() == {"Toilettenstuhl": 2}
    assert hk.vorschlag("Toiletten-Stuhl mobil", hk.laden()["namen"], []) == "Toilettenstuhl"
    c = ordner / "liste.csv"
    c.write_text("Hilfsmittel;Menge;Lager\nToiletten-Stuhl mobil;2;Haus 2\n", encoding="cp1252")
    li = hk.liste_lesen(c)
    assert li["zeilen"] == [{"art": "Toiletten-Stuhl mobil", "bezeichnung": "", "anzahl": 2, "nr": "", "ort": "Haus 2",
                             "pruef": "", "notiz": "", "haus": "", "raum": "", "benutzer": "", "zustand": ""}]  # 3.4
    assert hk.liste_vorschau(li["zeilen"])[0]["vorschlag"] == "Toilettenstuhl"
