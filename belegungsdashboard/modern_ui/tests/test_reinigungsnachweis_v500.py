"""5.0: Auftragsbuch (feste Nummern, Storno), exakte Anzahl = Einzelposten, Summen = Aufstellung, Export. Erfunden."""

import csv
import io
from datetime import date, datetime
from decimal import Decimal

import openpyxl
import pytest

from modern import internat_reinigung as ir
from modern import reinigung_auftraege as rau
from modern import reinigung_austausch as ra
from modern import reinigungskosten_bericht as rb
from modern import reinigungskosten_kern as rk
from modern.reinigungskosten_ui import weiter, zeitraum

HEUTE = date(2027, 3, 20)


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    from modern import benutzer_kern as bk

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    yield tmp_path
    bk.setzen(None)


def _monat(gr=(), wh=()):
    return {"gr": [{"tag": t, "zimmer": f"GS-2-{z}", "kategorie": k, "anzahl": 1, "satz": "", "betrag": "", "ist": True,
                    "grund": g} for t, z, k, g in gr],
            "wh": [{"zimmer": f"GS-2-{z}", "termine": [t], "leer_seit": "2027-02-20", "kategorie": ""} for t, z in wh]}


MRZ = _monat([("2027-03-02", 101, "einzel", "Auszug"), ("2027-03-05", 102, "einzel", "Vorbereiten"),
              ("2027-03-28", 103, "einzel", "Auszug")], [("2027-03-06", 110), ("2027-03-13", 110)])


def _saetze():
    rk.saetze_setzen({"grundreinigung": {"saetze": {"einzel": "20"}, "zaehlweise": "zimmer_tag"},
                      "wasserhygiene": {"schwelle_tage": 7, "intervall_tage": 7, "preis": "3", "flurbad_ausnehmen": True},
                      "nur_bestaetigt": False}, "anfang")


def _rueck(**teile):
    ra.schreiben(ra.RUECK, {"schema": ra.RUECK_SCHEMA, "erzeugt": "2027-03-20T09:00:00", "erledigt": [], "turnus": {},
                            "sonder": [], "abzuege": [], "malus": []} | teile)


def test_jede_reinigung_genau_eine_nummer_und_storno_statt_verschwinden(ordner):
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)
    buch = rau.laden("GS")
    nummern = {k: e["nr"] for k, e in buch.items()}
    assert sorted(nummern.values()) == ["GR-GS-2027-00001", "GR-GS-2027-00002", "WH-GS-2027-00001", "WH-GS-2027-00002"]
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)                       # Neurechnen ändert nichts
    assert rau.laden("GS") == buch
    ohne = _monat([("2027-03-02", 101, "einzel", "Auszug"), ("2027-03-10", 104, "einzel", "Auszug")], [("2027-03-06", 110)])
    ir.plan_ablegen({"2027-03": ohne}, "GS", HEUTE)
    neu = rau.laden("GS")
    assert {e["nr"] for e in neu.values() if e["storniert"]} == {"GR-GS-2027-00002", "WH-GS-2027-00002"}
    assert neu["GR|GS|GS-2-104|2027-03-10"]["nr"] == "GR-GS-2027-00003"    # Nummern werden nie neu vergeben
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)
    wieder = rau.laden("GS")
    assert not wieder["GR|GS|GS-2-102|2027-03-05"]["storniert"]
    assert wieder["GR|GS|GS-2-102|2027-03-05"]["nr"] == "GR-GS-2027-00002"
    assert not any(w in str(wieder) for w in ("name", "person"))


def test_anzahl_gleich_einzelposten_und_summe_gleich_aufstellung(ordner):
    _saetze()
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)
    ir.plan_ablegen({"2027-03": _monat([(t, z, "einzel", g) for t, z, g in (("2027-03-02", 101, "Auszug"),
                                       ("2027-03-28", 103, "Auszug"))], [("2027-03-06", 110), ("2027-03-13", 110)])},
                    "GS", HEUTE)
    _rueck(sonder=[{"id": "T-1", "standort": "GS", "erledigt": "2027-03-04T10:00:00", "abnahme": "ok", "preis": "50",
                    "beschreibung": "Küche"}],
           sonder_offen=[{"id": "T-2", "standort": "GS", "angelegt": "2027-03-08T08:00:00", "beschreibung": "Fenster"},
                         {"id": "T-3", "standort": "GS", "angelegt": "2027-02-08T08:00:00"},
                         {"id": "T-4", "standort": "GS", "angelegt": "2027-03-09T08:00:00", "storniert": True}],
           malus=[{"id": "M-1", "standort": "GS", "betrag": "7.50", "abrechnungsmonat": "2027-03", "status": "freigegeben",
                   "freigegeben_am": "2027-03-09"}],
           abzuege=[{"id": "R-1", "standort": "GS", "leistungsdatum": "2027-03-02", "betrag": "5.00"}])
    b = rb.laden("2027-03", "2027-03", ["GS"], HEUTE)
    assert (b.anzahl("grundreinigung"), b.anzahl("wasserhygiene"), b.anzahl("sonder")) == (1, 2, 2)
    assert b.storniert("grundreinigung") == 1 and b.storniert("sonder") == 1
    for art in rb.ARTEN:                                                  # jede gezählte Reinigung steht in der Liste
        assert b.anzahl(art) == sum(p.menge for p in b.posten if p.art == art and p.auftrag)
    assert b.summe() == Decimal(rk.aufstellung("2027-03", ["GS"], HEUTE).gesamt) == Decimal("63.50")
    gr = [(p.nr, p.status, p.ausloeser, p.einzel) for p in b.posten if p.art == "grundreinigung"]
    assert gr == [("GR-GS-2027-00001", "gezaehlt", "Auszug", "20.00"), ("GR-GS-2027-00002", "storniert", "Vorbereiten", ""),
                  ("", "prognose", "Auszug", "20.00")]
    assert next(p for p in b.posten if p.art == "wasserhygiene").ausloeser == "Leerstand seit 20.02.2027"
    z = rb.zusammenfassung(b)
    assert z[-1] == ("Endbetrag netto", None, Decimal("63.50")) and z[-2][1:] == (1, Decimal("-7.50"))
    f = rb.filtern(b, art="wasserhygiene")
    assert len(f.posten) == 2 and f.summe() == 6 and rb.zusammenfassung(f)[-1][2] == 6
    assert len(rb.filtern(b, suche="küche").posten) == 1 and len(rb.filtern(b, status="storniert").posten) == 2


def test_mehrere_monate_nachtrag_zaehlt_nicht_doppelt(ordner):
    _saetze()
    feb = _monat([("2027-02-10", 101, "einzel", "Auszug")])
    rk.saetze_setzen({"nur_bestaetigt": True})
    ir.plan_ablegen({"2027-02": feb, "2027-03": MRZ}, "GS", HEUTE)
    _rueck()
    rk.abschliessen("2027-02", ["GS"], HEUTE)
    _rueck(erledigt=[{"posten_id": "GR|GS|GS-2-101|2027-02-10", "status": "erledigt", "am": "2027-03-01T08:00:00"}])
    b = rb.laden("2027-02", "2027-03", ["GS"], HEUTE)
    assert b.anzahl("grundreinigung") == 3 and b.summe("grundreinigung") == 20
    mrz = rb.laden("2027-03", "2027-03", ["GS"], HEUTE)
    assert mrz.anzahl("grundreinigung") == 2 and mrz.summe("grundreinigung") == 20       # Betrag ja, Auftrag nein
    assert rb.monate("2026-11", "2027-02") == ["2026-11", "2026-12", "2027-01", "2027-02"]
    assert b.dateiname == "Reinigungskosten_2027-02_bis_2027-03" and mrz.dateiname == "Reinigungskosten_2027-03"


def test_export_excel_csv_pdf(ordner, monkeypatch):
    _saetze()
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)
    _rueck(sonder_offen=[{"id": "T-2", "standort": "GS", "angelegt": "2027-03-08T08:00:00", "beschreibung": "=1+1"}])
    b = rb.laden("2027-03", "2027-03", ["GS"], HEUTE)
    text, p = rb.export(b, "xlsx")
    assert p.name == "Reinigungskosten_2027-03.xlsx" and "Gespeichert" in text
    wb = openpyxl.load_workbook(p)
    z = {r[0]: r[1:3] for r in wb["Zusammenfassung"].iter_rows(min_row=5, values_only=True) if r[0]}
    assert z["Grundreinigung"] == (2, 40) and z["Endbetrag netto"][1] == 46
    zeilen = list(wb["Einzelposten"].iter_rows(min_row=2, values_only=True))
    assert len(zeilen) == len(b.posten) and sum(r[9] for r in zeilen) == 46
    _t, p = rb.export(rb.filtern(b, art="wasserhygiene"), "csv", "Wasserhygiene")
    roh = p.read_bytes()
    assert roh.startswith(b"\xef\xbb\xbf")
    reihen = list(csv.reader(io.StringIO(roh.decode("utf-8-sig")), delimiter=";"))
    assert ["Endbetrag netto", "", "6,00"] in reihen and sum(r[:1] == ["WH-GS-2027-00001"] for r in reihen) == 1
    assert "'=1+1" in rb.csv_text(b)
    druck = {}
    _t, p = rb.export(b, "pdf", pdf_fn=lambda h: druck.update(html=h) or b"%PDF-1.4")
    assert p.name == "Reinigungskosten_2027-03.pdf" and p.read_bytes().startswith(b"%PDF")
    assert "GR-GS-2027-00001" in druck["html"] and "Endbetrag netto" in druck["html"]
    text, p = rb.export(b, "pdf", pdf_fn=lambda h: None)
    assert p.suffix == ".html" and "als HTML" in text


def test_nur_vorgesetzte_exportieren(ordner):
    from modern import benutzer_kern as bk

    bk.setzen(bk.Konto("x", "Ohne Recht", "mitarbeiter", ["GS"], rechte=["operativ"]))
    with pytest.raises(ValueError):
        rb.export(rb.Bericht("2027-03", "2027-03", ["GS"]), "csv")


def test_zeitraeume():
    assert zeitraum("quartal", "2027-05") == ("2027-04", "2027-06") and zeitraum("jahr", "2027-05") == ("2027-01", "2027-12")
    assert weiter("quartal", "2026-11", 1) == "2027-02" and weiter("monat", "2027-01", -1) == "2026-12"


def test_kaputtes_auftragsbuch_vergibt_keine_nummern_neu(ordner):
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE)
    p = ra.gemeinsam("auftraege_GS.json")
    p.write_text("{kaputt", encoding="utf-8")
    ir.plan_ablegen({"2027-03": MRZ}, "GS", HEUTE, datetime(2027, 3, 20, 9))
    assert p.read_text(encoding="utf-8") == "{kaputt"
