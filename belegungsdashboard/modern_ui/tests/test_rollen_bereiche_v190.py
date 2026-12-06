"""1.90: Bereiche Operativ/Strategisch über Rollen & Rechte statt Umschalter; Reiter „Belegung“ und „Steuerung“."""

from types import SimpleNamespace as NS

from modern import menueband as mb
from modern import menueband_ui as mu
from modern import rechte_kern as rk


def _punkte(key, leitung=True):
    r = {r.key: r for r in mb.reiter({}, leitung=leitung)}[key]
    return {g.titel: [p.text.replace("­", "") for p in g.punkte] for g in r.gruppen}


def test_kein_umschalter_mehr():
    assert not hasattr(mu, "bereich_setzen") and not hasattr(mu, "bereich_von")


def test_rechte_haben_bereiche_oben():
    gruppen = [r.gruppe for r in rk.RECHTE]
    assert [r.key for r in rk.RECHTE][:2] == ["operativ", "strategisch"] and gruppen[0] == "Bereiche"
    assert "strategisch" not in rk.vorlage("mitarbeiter") and "operativ" in rk.vorlage("mitarbeiter")
    assert {"operativ", "strategisch"} <= set(rk.vorlage("leitung"))
    assert rk.bereiche(NS(admin=False, rechte=rk.vorlage("haustechnik"))) == {"operativ"}


def test_tagesgeschaeft_und_steuerung():
    zimmer, belegung, steuerung = _punkte("zimmer"), _punkte("belegung"), _punkte("auswertung")
    assert zimmer["Termine"] == ["Kalender", "Feiertage"]                       # Feiertage operativ
    assert "Mieter" in _punkte("anreisen")["Gäste & Mieter"]                     # Mieter operativ
    assert belegung == {"Plan": ["Belegungsplan", "Gruppe blockieren"], "Kennzahlen": ["Belegung", "Zimmer-Engpässe"]}
    assert list(steuerung) == ["Prognose", "Maßnahmen", "Controlling"]            # 2.7
    assert steuerung["Maßnahmen"] == ["Maßnahmenprognose"]
    assert steuerung["Controlling"] == ["Kosten je Zimmer", "Renovierung & Budget"]
    assert "planung" not in {r.key for r in mb.reiter({}, leitung=True)}
    assert {r.key: r.titel for r in mb.reiter({})}["auswertung"] == "Steuerung"
