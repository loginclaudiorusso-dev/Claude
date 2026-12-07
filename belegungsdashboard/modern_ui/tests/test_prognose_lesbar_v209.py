"""2.9: Belegungsprognose (Leitungsansicht) lesbarer – Vorjahr durchgezogen über den ganzen Zeitraum mit Beschriftung,
Heute-Linie mit Datum, Ergebnis am Kurvenende, Tooltip mit Veränderung zum Vorjahr, Kennzahl „Gegenüber Vorjahr“;
Menü „Diagramm“ nur, wo es wirkt; keine doppelte „Berechnung“."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace as NS

from modern import menueband_ui as mbu
from modern import prognose_diagramm as pd_


def test_vorjahr_zahl():
    m = [date(2025, 11, 1), date(2026, 6, 1), date(2026, 11, 1), date(2026, 12, 1)]
    z = pd_.vorjahr_zahl(m, [200.0, 180.0, 230.0, 300.0], [True, True, True, False], date(2026, 12, 6))
    assert z.titel == "Gegenüber Vorjahr" and z.wert == "+30" and z.einheit == "Plätze · +15,0 %"
    assert "November: 230 statt 200" in z.zusatz                     # 3.0: letzter abgeschlossener Monat
    assert pd_.vorjahr_zahl(m[1:], [180.0, 230.0, 300.0], [True, True, False], date(2026, 12, 6)) is None


def test_diagramm_menue_nur_wo_es_wirkt(monkeypatch):
    from modern import diagramm_karte

    monkeypatch.setattr(diagramm_karte, "modus", lambda: "einfach")
    assert mbu.diagramm_ohne_wirkung(NS(dg_details=False), "prognose", "Diagramm")
    assert not mbu.diagramm_ohne_wirkung(NS(dg_details=True), "prognose", "Diagramm")      # Details offen: wirkt
    assert not mbu.diagramm_ohne_wirkung(NS(dg_details=False), "diagramm", "Diagramm")
    monkeypatch.setattr(diagramm_karte, "modus", lambda: "karte")
    assert not mbu.diagramm_ohne_wirkung(NS(dg_details=False), "prognose", "Diagramm")


def test_quelltext():
    src = Path(pd_.__file__).read_text(encoding="utf-8")
    assert '"endLabel": {"show": True, "formatter": "Vorjahr"' in src and 'f"Heute · {stichtag:%d.%m.%Y}"' in src
    assert "' · <b>' + (df >= 0 ? '+' : '−')" in src                  # Tooltip: Veränderung zum Vorjahr
    sp = (Path(pd_.__file__).parent / "seite_prognose.py").read_text(encoding="utf-8")
    assert "if not _mbu.band_sichtbar(a):   # 2.9" in sp


def test_ladezeiten_und_cockpit():
    from modern import oberflaeche as o
    from modern import seite_heute as sh

    assert o.WIEDER_S >= 600                           # Seitenwechsel lädt nicht mehr jede Minute alles neu
    assert sh.LISTE_JE_STUFE == 15
    src = Path(sh.__file__).read_text(encoding="utf-8")
    assert "zeilen_el[alt].classes(remove=\"an\")" in src           # Klick: nur rechts neu aufbauen


def test_vorwaermen_wartet_auf_ruhe(monkeypatch):
    import time

    from modern import oberflaeche as o

    schlaf = []
    monkeypatch.setattr(time, "sleep", lambda s: schlaf.append(s) or o._AKTIV.update(t=time.monotonic() - 100))
    o._AKTIV["t"] = time.monotonic()                     # gerade geklickt
    lauf = []
    o._vorwaermen_ruhig(lambda: lauf.append(1), ruhe=20.0)
    assert lauf == [1] and schlaf[0] == 20.0


def test_checkliste_offen_zahl_und_umschalter():
    from modern import anreise_checkliste_ui as clu

    es = [NS(pflicht_offen=[1]), NS(pflicht_offen=[]), NS(pflicht_offen=[1, 2])]
    assert clu.offen_zahl(es) == 2
