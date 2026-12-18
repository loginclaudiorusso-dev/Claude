"""4.26: Kostensätze aus der Kalkulationsmappe – Grundreinigung je Auszug, Gästezimmer mit Betten beziehen und
Service-Zimmer, Wasserhygiene nach Stunde × Minuten, Unterhaltsreinigung als Ø je Teilnehmerzimmer des Standorts
(„keine Reinigung“ zählt nicht); Sätze mit bis zu 4 Nachkommastellen, kaufmännisch gerundet. Erfundene Mappe."""

from decimal import Decimal

import openpyxl
import pytest

from modern import internat_reinigung as ir
from modern import kalkulation_import as ki
from modern import reinigungskosten_kern as rk
from modern.gebaeudereinigung_kern import COL


def _raum(rg, flaeche, lkz=100, svs="30", status=""):
    z = [None] * 20
    z[COL["rg"] - 1], z[COL["flaeche"] - 1], z[COL["lkz_uhr"] - 1] = rg, flaeche, lkz
    z[COL["svs"] - 1], z[COL["status"] - 1] = svs, status or None
    return z


def mappe(p):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for blatt, ort, grund in (("Sonderleistungen Los 01", "Beispielstadt Süd", "30"),
                              ("Sonderleistungen Los 02", "Goslar", "20.125")):
        ws = wb.create_sheet(blatt)
        ws.append([None, f"Sonderleistungen Los {blatt[-2:]} {ort}"])
        ws.append([None, "Leistung", "Anzahl", "Preis pro Ausführung [€]"])
        ws.append([None, "Internats- und Gästezimmer bei Auszug / vor Einzug (Wohnheimzimmer)", 100, grund])
        ws.append([None, "Betten beziehen (Gästezimmer)", 10, "4"])
        ws.append([None, "Service-Zimmer (Zimmer für Gäste einrichten)", 10, "5.5"])
        ws.append([None, "Wasserhygiene (1x wöchentlich auf nicht belegten Internatszimmern)", 10, "36"])
    ws = wb.create_sheet("Goslar Gebäude 2 R")
    for z in (_raum("B1-W", 10), _raum("B1-W", 20), _raum("B1-HT-W", 15), _raum("B1-W", 50, status="keine Reinigung"),
              _raum("FL-2", 80)):
        ws.append(z)
    ws = wb.create_sheet("Beispielstadt Gebäude A R")
    ws.append(_raum("B1-W", 99))
    wb.save(p)
    return p


def test_lesen(tmp_path):
    k = ki.lesen(mappe(tmp_path / "k.xlsx"), "GS")
    assert (k.grund, k.betten, k.service, k.wh_stunde) == ("20.125", "4.00", "5.50", "36.00")
    assert k.quelle["grund"] == "Sonderleistungen Los 02"              # eigener Standort zuerst
    assert k.gaeste == "29.625"
    assert k.zimmer == 3 and k.ohne_reinigung == 1                     # Flur und „keine Reinigung“ zählen nicht
    assert k.uhr_satz == "4.50" and k.flaeche_schnitt == "15.00"      # (10+20+15)/100×30 ÷ 3
    assert k.fehlt == []


def test_falsche_datei(tmp_path):
    p = tmp_path / "x.xlsx"
    openpyxl.Workbook().save(p)
    with pytest.raises(ValueError, match="Sonderleistungen"):
        ki.lesen(p)
    (tmp_path / "kaputt.xlsx").write_bytes(b"kein excel")
    with pytest.raises(ValueError, match="Excel"):
        ki.lesen(tmp_path / "kaputt.xlsx")


def test_saetze_werte_und_speichern(tmp_path, monkeypatch):
    from modern import gr_zugriff as gz

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "d"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "l"))
    monkeypatch.setattr(gz, "rolle", lambda konto=None: "admin")
    rk.saetze_setzen({"grundreinigung": {"saetze": {"mieter": "70"}, "zaehlweise": "zimmer_tag"}})
    k = ki.lesen(mappe(tmp_path / "k.xlsx"), "GS")
    rk.saetze_setzen(ki.saetze_werte(k, rk.saetze(), 5))
    s = rk.saetze()
    assert s["grundreinigung"]["saetze"] == {"einzel": "20.125", "doppel": "20.125", "gaeste": "29.625",
                                             "mieter": "70.00"}
    assert s["wasserhygiene"]["stundensatz"] == "36.00" and s["wasserhygiene"]["minuten"] == 5
    assert s["wasserhygiene"]["preis"] == "3.00"                       # 36 €/h × 5 min
    assert s["unterhalt"]["satz"] == "4.50"


def test_betrag_und_rundung():
    assert ir._betrag("23,625") == "23.625" and ir._betrag("12,5") == "12.50" and ir._betrag("5,2511") == "5.2511"
    assert ir._betrag("1,123456") == "1.1235"
    assert rk.r2(Decimal("23.625")) == Decimal("23.63")                 # kaufmännisch, nicht 23,62
    w = ir.wh_norm({"stundensatz": "33,75", "minuten": 5})
    assert w["preis"] == "2.8125"
    with pytest.raises(ValueError):
        ir.wh_norm({"minuten": 500})
