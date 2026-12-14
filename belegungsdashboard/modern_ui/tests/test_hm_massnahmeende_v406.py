"""4.6: Hilfsmittel zurückholen, wenn die Maßnahme endet (Cubes) oder abgebrochen wird (Mail); Notfallliste als PDF.
Erfundene Daten."""

import os
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from modern import hilfsmittel_ende as he
from modern import hilfsmittel_kern as hk
from modern import teilnehmer_kern as tk

H = date(2026, 12, 14)


def P(name, tn, von, bis=""):
    return tk.Person(name, tn, "GS RVL", von, bis)


def A(**k):
    return hk.Ausgabe(**{"id": "a1", "art": "Stuhl Wellpoint", "name": "Muster, Anna", "aus": "2026-10-01", **k})


def test_ende_ueber_tn_und_folgemassnahme():
    ps = [P("Muster, Anna", "100001", "2026-09-01", "2026-12-18"),
          P("Muster, Anna", "100001", "2026-12-21", "2027-03-31"),          # schließt an (≤ 7 Tage Lücke)
          P("Muster, Anna", "100001", "2028-01-10", "2028-02-01")]          # viel später – zählt nicht
    assert he.massnahme_ende(A(tn="100001"), ps) == date(2027, 3, 31)
    assert he.massnahme_ende(A(tn="100001"), ps[:1]) == date(2026, 12, 18)
    laeuft = [ps[0], P("Muster, Anna", "100001", "2026-12-19")]
    assert he.massnahme_ende(A(tn="100001"), laeuft) is None                # Folgemaßnahme läuft noch
    assert he.massnahme_ende(A(name_geprueft="kein_tn"), ps) is None        # Mitarbeitende
    zwei = [P("Muster, Anna", "1", "2026-09-01", "2026-12-01"), P("Muster, Anna", "2", "2026-09-01", "2026-12-05")]
    assert he.massnahme_ende(A(), zwei) is None                             # Name nicht eindeutig
    assert he.massnahme_ende(A(tn="2"), zwei) == date(2026, 12, 5)


def _d(*ausgaben):
    return {"geraete": [{"id": "g1", "nr": "HM-0012"}], "ausgaben": [dict(vars(x)) for x in ausgaben]}


def test_bis_abgleichen_und_hinweise():
    ps = [P("Muster, Anna", "100001", "2026-09-01", "2026-12-10"),
          P("Beispiel, Ben", "100002", "2026-09-01", "2026-12-20"),
          P("Fiktiv, Lea", "100003", "2026-09-01", "2026-12-16")]
    d = _d(A(id="a1", tn="100001", geraet="g1"),                            # ohne Datum → Maßnahmeende
           A(id="a2", name="Beispiel, Ben", bis="2026-12-31", bis_quelle="massnahme"),   # Cubes geändert → mitziehen
           A(id="a3", name="Fiktiv, Lea", bis="2027-01-31"),                # von Hand – bleibt, Hinweis „früher“
           A(id="a4", name="Ohne, Person"))
    assert he.bis_abgleichen(d, ps) == 2
    bis = {x["id"]: (x["bis"], x.get("bis_quelle", "")) for x in d["ausgaben"]}
    assert bis == {"a1": ("2026-12-10", "massnahme"), "a2": ("2026-12-20", "massnahme"),
                   "a3": ("2027-01-31", ""), "a4": ("", "")}
    hs = he.hinweise(H, d, ps)
    assert [(h.ausgabe.id, h.art) for h in hs] == [("a1", "beendet"), ("a3", "frueher"), ("a2", "endet")]
    assert hs[0].text == "Maßnahme beendet am 10.12.2026 – Stuhl Wellpoint HM-0012 bei Muster, Anna zurückholen"
    assert hs[0].kurz == "Maßnahme beendet 10.12. – zurückholen"
    assert "Rückgabe steht auf 31.01.2027" in hs[1].text
    assert set(he.je_geraet(H, d, ps)) == {"g1"}


def test_zu_melden_einmal_je_stufe():
    ps = [P("Muster, Anna", "100001", "2026-09-01", "2026-12-18")]
    d = _d(A(tn="100001", bis="2026-12-18", bis_quelle="massnahme"))
    assert he.zu_melden(H - timedelta(days=8), d, ps) == []                 # mehr als 7 Tage vorher: noch nicht
    [(h, stufe)] = he.zu_melden(H, d, ps)
    assert stufe == "bald" and h.art == "endet"
    d["ausgaben"][0]["ende_gemeldet"] = "bald:2026-12-18"
    assert he.zu_melden(H, d, ps) == []
    [(h, stufe)] = he.zu_melden(date(2026, 12, 19), d, ps)
    assert stufe == "beendet"


@pytest.fixture
def ordner(monkeypatch, tmp_path):
    monkeypatch.setenv("BELEGUNG_DATEN", str(tmp_path))
    monkeypatch.setenv("INNTERNAT_LOKAL", str(tmp_path / "lokal"))
    (tmp_path / "lokal").mkdir()
    from belegung import aenderungen

    aenderungen.verlauf_leeren()
    yield tmp_path
    aenderungen.verlauf_leeren()


def _tn_speichern(ps):
    from dataclasses import asdict

    from belegung import speicher

    speicher.schreiben(tk.DATEI, {"stand": H.isoformat(), "quelle": "", "personen": [asdict(p) for p in ps]})


def test_pruefen_takt_glocke(ordner, monkeypatch):
    from belegung import neuigkeiten

    from modern import melder

    gezeigt = []
    monkeypatch.setattr(melder, "windows_zeigen", lambda t, x: gezeigt.append((t, x)) or True)
    hk.geraet_anlegen("Rollator", heute=H)
    hk.ausgeben("Rollator", "Muster, Anna", heute=date(2026, 11, 2))
    _tn_speichern([P("Muster, Anna", "100001", "2026-09-01", "2026-12-12")])
    assert he.pruefen(H) == "bei 1 Ausgabe(n) Rückgabe aus dem Maßnahmeende, 1 Meldung(en) zum Maßnahmeende"
    x = hk.ausgaben()[0]
    assert (x.bis, x.bis_quelle, x.ende_gemeldet) == ("2026-12-12", "massnahme", "beendet:2026-12-12")
    assert any("Maßnahme beendet am 12.12.2026 – Rollator" in n.text for n in neuigkeiten.laden())
    assert gezeigt and gezeigt[0][0] == "Hilfsmittel zurückholen"
    assert he.pruefen(H) == ""                                              # nur einmal
    # von Hand verlängert → wird nicht mehr aus den Cubes überschrieben
    hk.verlaengern(x.id, date(2027, 1, 15))
    assert hk.ausgaben()[0].bis_quelle == ""
    he.pruefen(H)
    assert hk.ausgaben()[0].bis == "2027-01-15"


def test_handy_uebersicht_hinweis(ordner):
    from modern import hilfsmittel_uebersicht as hu

    hk.geraet_anlegen("Rollator", heute=H)
    hk.ausgeben("Rollator", "Muster, Anna", heute=date(2026, 11, 2))
    _tn_speichern([P("Muster, Anna", "100001", "2026-09-01", "2026-12-12")])
    he.pruefen(H)
    [z] = hu.zeilen(heute=H)
    assert hu.KOPF[-1] == "Hinweis" and z[-1] == "Maßnahme beendet 12.12. – zurückholen"


def test_abbruch_mail(ordner):
    from belegung import mails

    from modern import mail_kern

    hk.geraet_anlegen("Rollator", heute=H)
    hk.ausgeben("Rollator", "Muster, Anna", heute=date(2026, 11, 2), bis=date(2027, 3, 31))
    e = mails.Erkannt(art="abbruch", name="Muster, Anna", bis=date(2026, 12, 16))
    [s] = mail_kern.hilfsmittel_schritte(e, None)
    assert s.art == "hilfsmittel" and "Rollator – Rückgabe auf 16.12.2026 setzen" in s.text
    assert he.mail_abbruch(s.daten["name"], "", date.fromisoformat(s.daten["bis"])) == ["Rollator HM-0001"]
    x = hk.ausgaben()[0]
    assert (x.bis, x.bis_quelle) == ("2026-12-16", "mail")
    _tn_speichern([P("Muster, Anna", "100001", "2026-09-01", "2027-03-31")])
    he.bis_abgleichen(d := hk.laden(), tk.personen())                       # Mail gilt vor den Cubes
    assert d["ausgaben"][0]["bis"] == "2026-12-16"
    [h] = he.hinweise(H, d, tk.personen())
    assert h.art == "endet" and h.quelle == "mail"
    assert mail_kern.hilfsmittel_schritte(mails.Erkannt(art="abbruch", name="Niemand, Nora", bis=H), None) == []


CHROME = "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"


def test_pdf_befehl():
    from modern import pdf_kern

    b = pdf_kern.befehl("msedge.exe", Path("/t/liste.html"), Path("/t/liste.pdf"), Path("/t/profil"))
    assert "--headless" in b and "--print-to-pdf=/t/liste.pdf" in b and "--user-data-dir=/t/profil" in b
    assert b[-1] == "file:///t/liste.html"
    assert pdf_kern.html_zu_pdf("<p>x</p>", browser="/gibt/es/nicht") is None


@pytest.mark.skipif(not os.path.exists(CHROME), reason="kein Chromium in dieser Umgebung")
def test_notfallliste_als_pdf(tmp_path):
    from modern import notfall_ablage as na
    from modern import notfall_kern as nk
    from modern import pdf_kern

    html = nk.druck_html([nk.NZeile("2", "1. OG", "2-101", "Muster, Anna", "RVL", None, "im_haus", ""),
                          nk.NZeile("3.1", "EG", "3.1-E01", "Beispiel, Ben", "UWT", None, "im_haus", "")],
                         datetime(2026, 12, 14, 7, 0), "Goslar")
    text = na.speichern({"ordner": [str(tmp_path)]}, datetime(2026, 12, 14, 7, 0), html, "GS",
                        pdf_fn=lambda h: pdf_kern.html_zu_pdf(h, CHROME))
    assert text == "Notfallliste gespeichert in 1 Ordner"
    from pypdf import PdfReader

    r = PdfReader(tmp_path / "Notfallliste_GS_2026-12-14.pdf")
    assert len(r.pages) == 2                                                # je Haus eine Seite
    assert "Muster, Anna" in r.pages[0].extract_text() and "Beispiel, Ben" in r.pages[1].extract_text()
