"""1.77: Erinnerung per Outlook mit Eckdaten der Anreisen (Namen, Maßnahme, Zimmer, offen/vorbereiten) und
Reinigungsliste – im Text und als Anhang. Erfundene Daten."""

from datetime import date, datetime, timedelta

import pytest

from modern import anreise_eckdaten as ae


@pytest.fixture
def leer(tmp_path, monkeypatch):
    from belegung import aenderungen

    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _anreise(heute):
    from belegung import anreiseliste

    an = heute + timedelta(days=1)
    anreiseliste.speichern([anreiseliste.Person("Erfunden, Erna", "GS RVL 2611", an, True, tn_id="801",
                                                abreise=an + timedelta(days=200), bemerkung="Rollator"),
                            anreiseliste.Person("Beispiel, Bodo", "GS IK 2611", an, True, tn_id="802",
                                                abreise=an + timedelta(days=90))], {})


def _eck():
    h = date(2026, 11, 30)
    p1 = ae.Person("Beispiel, Bodo", "GS IK 2611", "2-101", True, "", ["Rollator bereitstellen (2-101)"], date(2027, 3, 1))
    p2 = ae.Person("Erfunden, Erna", "GS RVL 2611", "", False, "noch kein Zimmer")
    p3 = ae.Person("Probehaus, Kim", "GS IK 2611", "2-102", True)
    r = ae.Reinigung("2-102", "Endreinigung", "bis 01.12.", "Probehaus, Kim 01.12.", "dringend – Anreise morgen", 1)
    return ae.Eckdaten(h, [ae.AnreiseTag(h + timedelta(days=1), [p1, p2, p3])], [r])


def test_text_und_blatt():
    e = _eck()
    t = e.tage[0]
    assert t.je_massnahme == [("GS IK 2611", 2), ("GS RVL 2611", 1)] and t.bereit == 2 and e.personen == 3
    txt = ae.text(e)
    assert "Dienstag, 01.12.2026 (morgen): 3 Personen, 2 bezugsfertig" in txt
    assert "Erfunden, Erna – GS RVL 2611 – Zimmer noch keins – OFFEN: noch kein Zimmer" in txt
    assert "vorbereiten: Rollator bereitstellen (2-101)" in txt and "REINIGUNG / PRÜFEN (1 offen)" in txt
    h = ae.html(e, "Internat Musterhoff")
    assert h.count("<tr class=") == 3 and "offen" in h and "Endreinigung" in h and "01.03.27" in h
    assert "<script" not in ae.html(ae.Eckdaten(e.heute, [ae.AnreiseTag(e.heute, [ae.Person("<script>", "", "", True)])],
                                                []), "")


def test_anhang_ohne_edge(tmp_path, monkeypatch):
    from modern import mieter_kern

    monkeypatch.setattr(mieter_kern, "html_als_pdf", lambda h: None)
    p = ae.anhang(_eck(), "Internat Musterhoff", tmp_path)
    assert p.suffix == ".html" and "Anreisen und Reinigung" in p.read_text(encoding="utf-8")
    monkeypatch.setattr(mieter_kern, "html_als_pdf", lambda h: b"%PDF-1.4 erfunden")
    p = ae.anhang(_eck(), "", tmp_path)
    assert p.suffix == ".pdf" and p.read_bytes().startswith(b"%PDF")


def test_briefing_mit_eckdaten_und_anhang(leer, monkeypatch):
    from belegung import zimmerplan as zp
    from modern import briefing_kern as bk

    heute = date.today()
    _anreise(heute)
    assert bk.details()                                          # Standard: an
    b = bk.erstellen(zp.laden(), heute)
    assert "ANREISEN – ECKDATEN" in b.text and "Erfunden, Erna – GS RVL 2611" in b.text and "Beispiel, Bodo" in b.text
    assert "REINIGUNG / PRÜFEN" in b.text and b.anhang == ""     # Vorschau: ohne Anhang
    monkeypatch.setattr(ae, "anhang", lambda e, s="", o=None: leer / "Anreisen.pdf")
    gesendet = []
    bk.senden(zp.laden(), datetime.combine(heute, datetime.min.time()).replace(hour=9), art="mail", test=True,
              sender=lambda art, b, j: gesendet.append(b))
    assert gesendet[0].anhang.endswith("Anreisen.pdf") and "Im Anhang" in gesendet[0].text
    bk.details_setzen(False)
    b = bk.erstellen(zp.laden(), heute)
    assert "Erfunden" not in b.text and not b.anhang
