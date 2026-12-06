"""2.7: „Neuanmeldungen“ heißt „Maßnahmenprognose“; die Teilnehmer-Prognose ist ausgeblendet (Code bleibt, Schalter
``TEILNEHMER_PROGNOSE``); die Abbruchquoten stehen in der Maßnahmenprognose."""

from pathlib import Path
from types import SimpleNamespace as NS

from modern import bestand_prognose_ui as bpu
from modern import menueband as mb
from modern import seite_massnahmen as sm


def test_menue_nur_massnahmenprognose():
    assert mb.TEILNEHMER_PROGNOSE is False
    st = {r.key: r for r in mb.reiter({}, leitung=True)}["auswertung"]
    namen = [p.text.replace("\xad", "") for g in st.gruppen for p in g.punkte]
    assert "Maßnahmenprognose" in namen and "Teilnehmer-Prognose" not in namen and "Details" not in namen
    assert [p.text for p in mb._teilnehmer_punkte()] == ["Teilnehmer-Prognose", "Details"]     # Code bleibt
    assert sm.ANSICHT_NAMEN["neu"] == "Maßnahmenprognose"


def test_versteckte_ansicht_faellt_auf_massnahmenprognose(monkeypatch):
    a = NS(mn_ansicht="prognose")
    monkeypatch.setattr(sm, "mk", NS(_roh=lambda: (_ for _ in ()).throw(RuntimeError("weiter"))))
    try:
        sm.daten(a)
    except RuntimeError:
        pass
    assert a.mn_ansicht == "neu"


def test_abbruch_zeilen():
    kv = NS(n=214)
    md = NS(arten=["Hauptmaßnahme KBM", "Assessment"], soll={"Hauptmaßnahme KBM": 730, "Assessment": None},
            kurve_quelle={"Hauptmaßnahme KBM": "Art", "Assessment": "Art"}, kurven={"Hauptmaßnahme KBM": kv, "Assessment": kv})
    from modern import bestand_prognose as bp

    orig = bp.abgangsquote
    bp.abgangsquote = lambda m, a: 0.07 if a == "Hauptmaßnahme KBM" else None
    try:
        z = bpu.abbruch_zeilen(md)
    finally:
        bp.abgangsquote = orig
    assert z[0] == ("KBM", "ca. 24 Monate", "7 %", "aus 214 früheren Teilnahmen dieser Maßnahme")
    assert z[1][1:3] == ("unbekannt", "unbekannt")


def test_links_zur_teilnehmer_prognose_ausgeblendet():
    src = (Path(sm.__file__).parent / "seite_prognose.py").read_text(encoding="utf-8")
    assert src.count("if TEILNEHMER_PROGNOSE:") == 2
