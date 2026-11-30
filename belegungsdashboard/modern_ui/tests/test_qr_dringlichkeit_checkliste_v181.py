"""1.81: Mängel-Formular mit Kategorie und Dringlichkeit; Checkliste mit „nicht nötig“ und optionalem
Übergabeprotokoll; Teilnehmer-Akte. Erfundene Daten."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

import pytest

from modern import mieter_checkliste as mc
from modern import qr_meldungen_kern as qm


def test_dringlichkeit_und_kategorie():
    assert qm.dringlichkeit_stufe(qm.DRINGLICHKEIT["sofort"]) == "sofort"
    assert qm.dringlichkeit_stufe("Bald – in den nächsten Tagen") == "bald"
    assert qm.dringlichkeit_stufe("Kann warten") == "warten" and qm.dringlichkeit_stufe("nicht eilig") == "warten"
    assert qm.dringlichkeit_stufe("") == ""
    assert qm.kategorie_art("Wasser / Sanitär (Dusche, WC, Waschbecken)") == "bad"
    assert qm.kategorie_art("Heizung") == "heizung" and qm.kategorie_art("Quatsch") == ""
    assert qm.art_aus("Wasser / Sanitär (Dusche, WC, Waschbecken)", "Toilette verstopft") == "abfluss"   # Text genauer
    assert qm.art_aus("Fenster / Rollo", "") == "fenster" and qm.art_aus("Sonstiges", "") == "sonstiges"


def test_dringend_nach_angabe():
    m = qm.Meldung("1", "2026-11-30T09:00", "2-101", "GS-2-101", "Heizung", "kalt", "heizung")
    assert m.dringend                                          # ohne Angabe: wie bisher (Heizung = dringend)
    m.dringlichkeit = "Kann warten"
    assert not m.dringend and m.eile == "warten"
    m.art, m.dringlichkeit = "moebel", qm.DRINGLICHKEIT["sofort"]
    assert m.dringend
    m.art, m.dringlichkeit = "rauchmelder", "Kann warten"
    assert m.dringend                                          # Rauchmelder immer


def test_mail_und_excel_spalten():
    r = qm.mail_parsen("QR", "INNTERNAT-QR\nID: 7\nZimmer: 2-101\nArt: [\"Heizung\"]\nDringlichkeit: [\"Kann warten\"]\n"
                             "Beschreibung: kalt\nENDE")
    assert r.dringlichkeit == "Kann warten" and r.art_text == "Heizung"
    sp = qm.spalten_finden(["ID", "Startzeit", "Fertigstellungszeit", "Zimmer", "Code (bitte nicht ändern)",
                            "Was ist betroffen?", "Wie dringend?", "Beschreibung"])
    assert (sp["art"], sp["dringlichkeit"], sp["text"]) == (5, 6, 7)
    d = {}
    neu = qm.zusammenfuehren(d, [qm.Roh("a|1", "2026-11-30T09:00", "2-101", "Heizung", "", "", "Sofort – es geht nicht mehr")],
                             lambda t: "GS-2-101")
    assert neu[0].art == "heizung" and neu[0].eile == "sofort" and d["meldungen"][0]["dringlichkeit"].startswith("Sofort")


H = date(2026, 11, 30)


def _mv():
    return NS(nr="26-001", von=H - timedelta(days=20), bis=H + timedelta(days=300), kaution=False)


def test_checkliste_nicht_noetig_und_optional(monkeypatch):
    daten = {}
    monkeypatch.setattr(mc, "laden", lambda: daten)
    monkeypatch.setattr(mc, "_speichern", lambda d: None)
    monkeypatch.setattr("modern.kern._schritt", lambda t, fn, dateien: fn())
    mv = _mv()
    ps = mc.punkte(mv, H, daten)
    assert any(p.optional for p in ps if p.id == "uebergabe_ein")
    assert mc.stand(mv, H, daten) == (0, 5)                    # Übergabeprotokoll zählt nicht mit
    for pid in ("vertrag", "sepa", "wohnungsgeber", "hausordnung"):
        mc.setzen(mv.nr, pid, True)
    assert "gespeichert" in mc.setzen(mv.nr, "schluessel_aus", True, True)    # „nicht nötig“
    assert mc.stand(mv, H, daten) == (5, 5)
    p = next(p for p in mc.punkte(mv, H, daten) if p.id == "schluessel_aus")
    assert p.entfaellt and p.erledigt
    assert mc.offen_im_cockpit([mv], H, daten) == []           # nichts offen – Übergabeprotokoll löst nichts aus


# ---- 1.81: Teilnehmer-Akte (Dateianhänge je Teilnehmer/in) ----------------------------------------------------------

def _ta_daten(monkeypatch, tmp_path):
    from belegung import protokoll, speicher

    eintraege = []
    monkeypatch.setattr(speicher, "pfad", lambda name: tmp_path / name)
    monkeypatch.setattr(protokoll, "eintragen", lambda e, *a, **k: eintraege.extend(e))
    return eintraege


def test_teilnehmer_akte_ablage_kennung_papierkorb(monkeypatch, tmp_path):
    from modern import mieter_akte as ma
    from modern import teilnehmer_akte as ta

    log = _ta_daten(monkeypatch, tmp_path)
    assert ta.kennung("id:TN-4711") == "TN-4711"
    k = ta.kennung("name:beispiel, erika|2026-12-01")
    assert k.startswith("x") and len(k) == 9 and k == ta.kennung("name:Beispiel, Erika|2026-12-01")
    assert ta.dateien("id:TN-4711") == [] and ta.anzahl("id:TN-4711") == 0
    ta.ablegen("id:TN-4711", "Beispiel, Erika", "Kostenzusage.pdf", b"%PDF-1")
    ta.ablegen("id:TN-4711", "Beispiel, Erika", "Kostenzusage.pdf", b"%PDF-2")
    o = ta.ordner("id:TN-4711")
    assert o.parent.name == "Teilnehmer-Akten" and o.name == "TNTN-4711_Beispiel"
    assert ta.anzahl("id:TN-4711") == 2
    ta.entfernen("id:TN-4711", "Kostenzusage.pdf")
    assert [d.name for d in ta.dateien("id:TN-4711")] == ["Kostenzusage (2).pdf"]
    assert (o / ma.PAPIERKORB / "Kostenzusage.pdf").exists()
    assert log[0]["aktion"] == "Datei in Teilnehmer-Akte" and log[-1]["aktion"] == "Datei aus Teilnehmer-Akte entfernt"
    assert not (tmp_path / "Mieter-Akten").exists()                       # Mieter-Akten bleiben getrennt
    # Name ohne Komma: Nachname ist das letzte Wort
    ta.ablegen("name:kim muster|2026-12-02", "Kim Muster", "Foto.jpg", b"\xff\xd8")
    assert ta.ordner("name:kim muster|2026-12-02").name.endswith("_Muster")
    with pytest.raises(ValueError):
        ta.ablegen("id:TN-4711", "Beispiel, Erika", "boese.exe", b"MZ")


def test_teilnehmer_akte_recht_und_mieter_akte_unveraendert(monkeypatch, tmp_path):
    from modern import mieter_akte as ma
    from modern import rechte_kern as rk
    from modern import teilnehmer_akte as ta

    log = _ta_daten(monkeypatch, tmp_path)
    assert "teilnehmer_akte" in rk.KEYS and "teilnehmer_akte" in rk.vorlage("empfang")
    assert rk.recht_fuer(ta.ablegen) == "teilnehmer_akte" and rk.recht_fuer(ta.entfernen) == "teilnehmer_akte"
    assert rk.recht_fuer(ma.ablegen) == "mieter_akte"
    ma.ablegen("26-001", "Beispiel", "Vertrag.pdf", b"%PDF")
    assert ma.ordner("26-001").name == "MV26-001_Beispiel"
    assert log[0]["aktion"] == "Datei in Mieter-Akte" and log[0]["person"] == "mv:26-001"
    assert log[0]["quelle"] == "Mieter-Akte MV 26-001"
