"""2.2: Maßnahmen-Seiten entschachtelt – keine zweite Ansichtswahl in der Seite (die Knöpfe stehen im Menüband), die
Ansicht im Seitentitel, EIN Suchfeld, Seltenes unter „Mehr“, Jahreswerte mit eigener Überschrift, Sichten nach dem
Inhalt benannt."""

from pathlib import Path
from types import SimpleNamespace

from modern import bestand_prognose_ui as bpu
from modern import menueband_ui as mbu
from modern import seite_massnahmen as sm

MOD = Path(sm.__file__).parent


def _a(mn):
    return SimpleNamespace(seite="auswertung", mn_ansicht=mn, ansicht_von=lambda s, d: "massnahmen")


def test_ansicht_steht_im_titel():
    assert mbu.seitentitel(_a("neu"), "Auswertung") == "Steuerung · Maßnahmenprognose"     # 2.7
    assert mbu.seitentitel(_a("prognose"), "Auswertung") == "Steuerung · Teilnehmer-Prognose"
    assert mbu.seitentitel(_a("rechnung"), "Auswertung").endswith("Berechnung")
    assert mbu.seitentitel(_a("bestand"), "Auswertung").endswith("Prüfbericht")


def test_keine_zweite_ansichtswahl_und_ein_suchfeld():
    src = (MOD / "seite_massnahmen.py").read_text(encoding="utf-8")
    assert "lambda v: ansicht_wechseln(a, v)" not in src            # kein Umschalter mehr in der Seite
    assert "def _schnellwahl" not in src and 'label="Maßnahmen (leer = alle)"' not in src
    assert src.count("Maßnahme ansehen – tippen, z. B. KBM") == 1
    assert '"Mehr", None, "leise m-kz-mehr"' in src and "Geplante Plätze …" in src and "Maßnahmen aufräumen …" in src


def test_jahreswerte_klar_benannt():
    src = (MOD / "seite_massnahmen.py").read_text(encoding="utf-8")
    assert "Aufs Jahr gesehen" in src and "Erwartet im ganzen Jahr" in src
    assert "12 Mon. zum Vorjahr" not in src and "letzte 12 Monate" in sm.TREND
    assert "je Startwelle (Halbjahr)" in src


def test_sichten_nach_inhalt():
    assert bpu.SICHTEN == {"planung": "Planwerte (Tabelle)", "leitung": "Verlauf mit Spanne"}
    assert "Leitungssicht" not in (MOD / "bestand_prognose_ui.py").read_text(encoding="utf-8")


def test_wahl_text():
    assert sm._wahl_text({"reihen": {"A": 1, "B": 2}, "auswahl": []}) == "alle 2 Maßnahmen"
    assert sm._wahl_text({"reihen": {"GS KBM": 1}, "auswahl": ["GS KBM"]}) == "GS KBM"
