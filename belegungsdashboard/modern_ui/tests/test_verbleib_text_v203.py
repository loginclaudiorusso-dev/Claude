"""2.3: „Verbleib und Übergänge“ in Alltagssprache; Suchfeld der Neuanmeldungen ohne „· Haupt“-Chip."""

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from modern import bestand_prognose_ui as bpu
from modern import seite_massnahmen as sm


def test_grundlage_und_abbruch():
    assert bpu.grundlage_text("Art", 214) == "aus 214 früheren Teilnahmen dieser Maßnahme"
    assert "Gruppe Sonstige" in bpu.grundlage_text("Gruppe Sonstige", 572)
    assert "aller Maßnahmen" in bpu.grundlage_text("alle", 900)
    assert bpu.abbruch_text(0.07) == "7 % gehen vorzeitig"
    assert "keine geplante Dauer" in bpu.abbruch_text(None)


def test_uebergang_als_satz():
    leer = SimpleNamespace(basis=0, quote=None, verzoegerung=np.array([]), ziele=Counter())
    assert bpu.uebergang_text("Assessment", leer) == "Assessment: noch keine Wechsel in eine weitere Maßnahme erkennbar."
    u = SimpleNamespace(basis=40, quote=0.3, verzoegerung=np.array([61.0, 91.0]), ziele=Counter({"KBM": 9, "FIAE": 3}))
    t = bpu.uebergang_text("Assessment", u)
    assert t.startswith("Assessment: 30 % von 40 Teilnehmenden wechselten") and "KBM (75 %)" in t and "Monaten" in t


def test_keine_fachkuerzel_mehr():
    src = Path(bpu.__file__).read_text(encoding="utf-8")
    assert "Kurve: {" not in src and "bis 0.85:" not in src and "nächste Stufe:" not in src


def test_suchfeld_ohne_chip():
    src = Path(sm.__file__).read_text(encoding="utf-8")
    assert "use-chips" not in src.split("Maßnahme ansehen – tippen")[1][:600]
    assert sm.KURZ["lang"] == "Hauptmaßnahme"
