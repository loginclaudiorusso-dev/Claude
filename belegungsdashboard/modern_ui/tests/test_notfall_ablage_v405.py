"""4.5: Notfallliste (Brandmeldeliste) nach Zeitplan automatisch in Ordner speichern. Erfundene Daten."""

from datetime import date, datetime, timedelta

import pytest

from modern import notfall_ablage as na

# Montag, 14.12.2026
MO = datetime(2026, 12, 14, 8, 0)


def test_einstellung_norm():
    e = na.einstellung_norm({"ordner": "C:\\A\n\n\"C:\\B\"\nC:\\A", "rhythmus": "quatsch", "wochentag": 9,
                             "uhrzeit": "6.30 Uhr", "behalten": "x"})
    assert e == {"ordner": ["C:\\A", "C:\\B"], "rhythmus": "woche", "wochentag": 2, "uhrzeit": "06:30",
                 "behalten": 4}
    assert na.einstellung_norm({"uhrzeit": "25:00"})["uhrzeit"] == "07:00"


def test_termine_woche_und_tag():
    e = {"ordner": ["x"], "rhythmus": "woche", "wochentag": 0, "uhrzeit": "07:00"}
    assert na.letzter_termin(MO, e) == datetime(2026, 12, 14, 7, 0)
    assert na.letzter_termin(MO.replace(hour=6), e) == datetime(2026, 12, 7, 7, 0)
    assert na.naechster_termin(MO, e) == datetime(2026, 12, 21, 7, 0)
    fr = {**e, "wochentag": 4}
    assert na.letzter_termin(MO, fr) == datetime(2026, 12, 11, 7, 0)
    tag = {**e, "rhythmus": "tag", "uhrzeit": "09:00"}
    assert na.letzter_termin(MO, tag) == datetime(2026, 12, 13, 9, 0)
    assert na.naechster_termin(MO, tag) == datetime(2026, 12, 14, 9, 0)


def test_faellig_mit_nachholen():
    e = {"ordner": ["x"], "rhythmus": "woche", "wochentag": 0, "uhrzeit": "07:00"}
    assert na.faellig(MO, e, None)                                          # noch nie gespeichert
    assert not na.faellig(MO, e, datetime(2026, 12, 14, 7, 3))              # heute schon erledigt
    assert na.faellig(MO, e, datetime(2026, 12, 7, 7, 1))                   # letzte Woche → fällig
    # PC war Montag aus: Mittwoch wird nachgeholt, danach bis zum nächsten Montag nicht mehr
    mi = datetime(2026, 12, 16, 10, 0)
    assert na.faellig(mi, e, datetime(2026, 12, 7, 7, 1))
    assert not na.faellig(mi + timedelta(days=2), e, mi)
    assert not na.faellig(MO, {**e, "ordner": []}, None)                    # ohne Ordner: aus


def test_speichern_mehrere_ordner_und_aufraeumen(tmp_path):
    a, b = tmp_path / "Brandschutz", tmp_path / "OneDrive"
    a.mkdir()
    b.mkdir()
    fremd = a / "Notfallliste_GS_Kopie.html"                               # passt nicht zum Muster → bleibt
    fremd.write_text("x")
    for i in range(5):
        (a / na.dateiname("GS", date(2026, 11, 2) + timedelta(weeks=i), "html")).write_text("alt")   # Stände aus 4.5
    (a / na.dateiname("WE", date(2026, 11, 2))).write_text("anderer Standort")
    e = {"ordner": [str(a), str(b)], "behalten": 3}
    text = na.speichern(e, MO, "<html>Liste Muster, Anna</html>", "GS", pdf_fn=lambda h: b"%PDF-1.4 " + h.encode())
    assert text == "Notfallliste gespeichert in 2 Ordnern"
    ziel = a / "Notfallliste_GS_2026-12-14.pdf"
    assert ziel.read_bytes() == b"%PDF-1.4 <html>Liste Muster, Anna</html>"
    assert (b / ziel.name).exists()
    gs = sorted(p.name for p in a.glob("Notfallliste_GS_2*"))
    assert len(gs) == 3 and gs[-1] == ziel.name
    assert fremd.exists() and (a / na.dateiname("WE", date(2026, 11, 2))).exists()
    assert not list(a.glob("~nf_*"))


def test_speichern_ordner_fehlt(tmp_path):
    ok = tmp_path / "ok"
    ok.mkdir()
    text = na.speichern({"ordner": [str(tmp_path / "weg"), str(ok)]}, MO, "<p>x</p>", "GS", pdf_fn=lambda h: None)
    assert "nicht gespeichert" in text and "gespeichert in 1 weiteren Ordner" in text
    assert (ok / "Notfallliste_GS_2026-12-14.html").exists()                # ohne PDF: HTML wie in 4.5
    na._STAND["fehler"] = ""


@pytest.fixture
def pc(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    (tmp_path / "daten").mkdir()
    (tmp_path / "lokal").mkdir()
    na._STAND["fehler"] = ""
    yield tmp_path
    na._STAND["fehler"] = ""


def test_einstellen_und_takt(pc, monkeypatch):
    ziel = pc / "Brandschutz"
    with pytest.raises(ValueError):
        na.einstellen(str(ziel), "woche", 0, "07:00", 4)                    # Ordner gibt es (noch) nicht
    ziel.mkdir()
    assert na.einstellen(str(ziel), "woche", 0, "07:00", 4) == \
        "Notfallliste wird jeden Montag um 07:00 Uhr gespeichert"
    monkeypatch.setattr(na, "html_jetzt", lambda jetzt: "<p>Liste</p>")
    from modern import pdf_kern

    monkeypatch.setattr(pdf_kern, "html_zu_pdf", lambda html: None)        # ohne Browser → HTML
    assert na.pruefen(MO).startswith("Notfallliste gespeichert")
    assert na.zuletzt() == MO
    assert na.pruefen(MO + timedelta(minutes=5)) == ""                     # nicht alle 5 Minuten neu
    assert na.pruefen(MO + timedelta(days=7)).startswith("Notfallliste gespeichert")
    assert len(list(ziel.glob("Notfallliste_*.html"))) == 2
    assert "nächster Termin: Mo 28.12.2026 07:00" in na.stand_text(MO + timedelta(days=7))
    assert na.einstellen("", "woche", 0, "07:00", 4).endswith("ausgeschaltet")
    assert na.pruefen(MO + timedelta(days=30)) == ""


def test_html_aus_dem_plan(pc):
    html = na.html_jetzt(MO)
    assert "Notfallliste" in html and ("<table" in html or "niemand im Haus" in html)
