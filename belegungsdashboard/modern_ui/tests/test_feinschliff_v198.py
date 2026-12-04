"""1.98: natürliche Sortierung, Kostenermittlung, Gebäude vor Raum, Einstellungen unter Datei, QR-Meldungen in der
Übersicht, Facility-Checks „Nächste 3 Monate“. Erfundene Daten."""

from datetime import date
from decimal import Decimal

from modern import gebaeudereinigung_kern as gr
from modern import menueband as mb
from modern import menueband_ui as mbu
from modern import seiten_kern as sk


def test_natuerliche_reihenfolge():
    namen = ["Goslar Gebäude 10", "Goslar Gebäude 2", "Goslar Gebäude 1", "Goslar Gebäude 1a"]
    assert sorted(namen, key=gr.nat) == ["Goslar Gebäude 1", "Goslar Gebäude 1a", "Goslar Gebäude 2", "Goslar Gebäude 10"]
    rs = [{"gebaeude": "G 10", "raum_nr": "E2"}, {"gebaeude": "G 2", "raum_nr": "E10"}, {"gebaeude": "G 2", "raum_nr": "E9"}]
    assert [(r["gebaeude"], r["raum_nr"]) for r in gr.raeume_filtern(rs)] == [("G 2", "E9"), ("G 2", "E10"), ("G 10", "E2")]


def test_kostenermittlung_je_gebaeude():
    e = dict(gr.STANDARD)
    rs = [{"gebaeude": "G 2", "raumgruppe": "TZ", "flaeche": 20, "lkz_uhr": 100, "tage_jahr": 45, "status": "aktiv"},
          {"gebaeude": "G 2", "raumgruppe": "BU", "flaeche": 30, "lkz_uhr": None, "tage_jahr": 90, "status": "aktiv"},
          {"gebaeude": "G 10", "raumgruppe": "TZ", "flaeche": 50, "lkz_uhr": 100, "tage_jahr": 45, "status": "inaktiv"}]
    z = gr.kostenermittlung(rs, e)
    assert [x["name"] for x in z] == ["G 2"]                                        # inaktiv zählt nicht
    assert z[0]["raeume"] == 2 and z[0]["ohne_lkz"] == 1 and z[0]["flaeche"] == Decimal(50)
    assert gr.r2(z[0]["stunden"]) == Decimal("0.75") and gr.r2(z[0]["kosten"]) == Decimal("22.50")  # 20÷100×45÷12 h × 30 €


def test_menues():
    rs = {r.key: r for r in mb.reiter(mbu._ansichten())}
    gr_punkte = [p.ziel for g in rs["gebaeudereinigung"].gruppen for p in g.punkte]
    assert ("seite", "gebaeudereinigung", "kosten", {}) in gr_punkte or any(z[2] == "kosten" for z in gr_punkte)
    assert not any(len(z) > 2 and z[2] == "einstellungen" for z in gr_punkte)          # → Datei
    assert any(p.ziel[2] == "einstellungen" for p in mb.MODUL_DATEI["gebaeudereinigung"])
    ueb = [p.text for g in rs["uebersicht"].gruppen for p in g.punkte]
    assert "QR-Meldungen" in ueb and "Nachrichten" not in ueb
    assert "QR-Meldungen" not in [p.text for g in rs["zimmer"].gruppen for p in g.punkte]


def test_facility_drei_monate():
    h = date(2026, 12, 4)
    assert sk.fc_zeitraum("drei", h) == (date(2026, 11, 20), date(2027, 3, 6))
    assert "drei" in sk.FC_ZEITRAUM
