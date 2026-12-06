"""1.82: Formeln in LaTeX → MathML (eigener Übersetzer, offline); jeder Rechenschritt mit Formel, Zahlen und Legende;
Teilnehmer-Prognose mit eigener Ansicht „Berechnung“. Erfundene Daten."""

import re

import pytest

from modern import formel_kern as fk

from test_berechnung_laien_v176 import ds  # noqa: F401 – Fixture (erfundener Pivot)


def _gueltig(xml: str) -> None:
    import xml.etree.ElementTree as ET

    ET.fromstring(xml)                                                   # wohlgeformt


@pytest.mark.parametrize("tex,erwartet", [
    (r"\frac{a}{b}", "<mfrac>"), (r"x_{t}^{2}", "<msubsup>"), (r"\sum_{j=1}^{H} \varphi^{j}", "<munderover>"),
    (r"\hat{y}", "ˆ"), (r"\sqrt{H}", "<msqrt>"), (r"\alpha + \beta", "α"), (r"\mathbb{E}[X]", "𝔼"),
    (r"\text{noch da am } t", "noch da am "), (r"\left(1 - \frac{d}{n}\right)", 'fence="true"'),
    (r"0,192 - 1", "<mn>0,192</mn><mo>−</mo>"), (r"\operatorname{median}_r X", "median"),
])
def test_latex_nach_mathml(tex, erwartet):
    m = fk.mathml(tex)
    _gueltig(m)
    assert erwartet in m and m.startswith("<math")


def test_unbekanntes_stuerzt_nie():
    for tex in (r"\unbekannt{x}", "{{{", "}", r"\frac{a}", "^_", "", r"\left( x"):
        _gueltig(fk.mathml(tex))


def test_belegungsprognose_jeder_schritt_mit_formel_und_legende(ds):  # noqa: F811
    from belegung import konfig
    from modern import rechenweg_kern as rk

    for st in (konfig.STANDORTE[0], konfig.GESAMT):
        w = [x for x in ds.prognose.werte[st] if x.art == "prognose"][2]
        sch = rk.rechenweg(ds, st, w.monat)
        mit = [s for s in sch if s.tex]
        assert len(mit) >= len(sch) - 1, [s.titel for s in sch if not s.tex]
        for s in mit:
            assert s.symbole, s.titel                                      # Legende der Zeichen
            for t in s.tex + s.tex_zahlen + [z for z, _ in s.symbole]:
                m = fk.mathml(t)
                _gueltig(m)
                assert "<mtext>\\" not in m, (s.titel, t)                    # kein unbekannter Befehl
        assert any(re.search(r"\d", " ".join(s.tex_zahlen)) for s in mit)


def test_teilnehmer_rechenweg_mit_formeln_und_ansicht():
    import test_teilnehmer_v094_kbm as t

    from modern import teilnehmer_berechnung_ui as tb
    from modern import teilnehmer_rechenweg_kern as tr

    _auf, erg = t._alles()
    e, md = erg["szenarien"]["basis"], erg["modell"]
    sch = tr.rechenweg(md, e, "Alle", 6)
    assert len(sch) == 7 and all(s.tex and s.symbole and s.kurz and s.einfach for s in sch)
    for s in sch:
        for x in s.tex + s.tex_zahlen + [z for z, _ in s.symbole]:
            m = fk.mathml(x)
            _gueltig(m)
            assert "<mtext>\\" not in m, (s.titel, x)
    ms = tb.monate(e, "Alle")
    assert len(ms) == 12 and all(lo <= plan <= hi for _k, _m, plan, lo, hi in ms)
    assert "rueckblick" in erg                                             # Backtest liegt vor


def test_massnahmen_ansichten_direkt_im_band():
    from modern import menueband as mb
    from modern import seite_massnahmen as sm

    aus = next(r for r in mb.reiter({}) if r.key == "auswertung")
    ziele = [q.ziel[3].get("mn_ansicht") for g in aus.gruppen for p in g.punkte for q in [p] + p.auswahl
             if q.ziel and q.ziel[0] == "seite" and q.ziel[3].get("mn_ansicht")]       # 2.0: + Auswahl „Details“
    assert ziele == ["neu"]                                                          # 2.7: Teilnehmer-Prognose ausgeblendet
    aus = mb.Reiter("auswertung", "Steuerung", [mb.Gruppe("x", mb._teilnehmer_punkte())])
    assert [k[0] for k in sm.ANSICHT_KNOEPFE] == ["neu", "prognose", "rechnung", "bestand"]
    p = next(q for g in aus.gruppen for pk in g.punkte for q in [pk] + pk.auswahl
             if q.ziel and q.ziel[0] == "seite" and q.ziel[3].get("mn_ansicht") == "rechnung")
    assert mb.aktiv(p, "auswertung", lambda s: "rechnung" if s == "mn_ansicht" else "massnahmen")
    assert not mb.aktiv(p, "auswertung", lambda s: "prognose" if s == "mn_ansicht" else "massnahmen")
