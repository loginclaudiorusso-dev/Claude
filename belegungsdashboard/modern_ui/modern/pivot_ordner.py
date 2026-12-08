"""3.7: Cubes-Pivot automatisch aus einem Ordner einlesen – Maßnahmen-Prognose und Teilnehmerliste aus EINER Datei.

Bisher musste der Maßnahmen-Pivot unter „Daten & Import“ hochgeladen werden, die Teilnehmerliste zusätzlich unter
„Hilfsmittel → Handy & Etiketten“. Jetzt reicht es, die Datei in den Ordner zu legen (Standard: ``Pivot`` im
Datenordner, änderbar). INNternat schaut alle paar Minuten nach (zusammen mit den QR-Meldungen); ist dort eine neue
oder geänderte Excel-Datei, liest es sie einmal ein – auf genau einem PC (unter der Schreibsperre vorgemerkt).
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

log = logging.getLogger(__name__)
DATEI = "importe/modern_pivot_ordner.json"
STANDARD = "Pivot"


def _lesen() -> dict:
    from belegung import speicher

    roh = speicher.lesen(DATEI, {}) or {}
    return {"ordner": str(roh.get("ordner") or ""), "zuletzt": dict(roh.get("zuletzt") or {})}


def _schreiben(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def ordner(d: dict | None = None) -> Path:
    from belegung import speicher

    eigen = (d if d is not None else _lesen())["ordner"]
    return Path(eigen) if eigen else speicher.datenordner() / STANDARD


def ordner_setzen(pfad: str) -> str:
    pfad = (pfad or "").strip().strip('"')
    if pfad and not Path(pfad).is_dir():
        raise ValueError(f"Den Ordner gibt es nicht: {pfad}")
    d = _lesen()
    d["ordner"] = pfad
    d["zuletzt"] = {}                                   # neuer Ordner → die Datei dort einmal einlesen
    _schreiben(d)
    return f"Pivot-Ordner: {pfad or ordner(d)}"


def datei(d: dict | None = None) -> Path | None:
    """Neueste Excel-Datei im Ordner (ohne Excel-Sperrdateien „~$…“)."""
    o = ordner(d)
    try:
        ds = [p for p in list(o.glob("*.xlsx")) + list(o.glob("*.xlsm")) if not p.name.startswith("~$")]
    except OSError:
        return None
    return max(ds, key=lambda p: p.stat().st_mtime) if ds else None


def stand(d: dict | None = None) -> dict:
    """Für die Anzeige: Ordner, gefundene Datei, letztes Einlesen."""
    d = d if d is not None else _lesen()
    p = datei(d)
    return {"ordner": str(ordner(d)), "eigen": bool(d["ordner"]), "datei": p.name if p else "",
            "zuletzt": d["zuletzt"]}


def pruefen(immer: bool = False, heute: date | None = None) -> str:
    """Neue/geänderte Datei im Ordner? Dann Maßnahmen-Pivot und Teilnehmerliste daraus einlesen. Text oder ""."""
    from . import netz_kern

    p = datei()
    if p is None:
        return ""
    try:
        mt = int(p.stat().st_mtime)
    except OSError:
        return ""
    with netz_kern.sperre():                            # vormerken: nur ein PC liest dieselbe Datei
        d = _lesen()
        z = d["zuletzt"]
        if not immer and z.get("datei") == p.name and z.get("mtime") == mt:
            return ""
        d["zuletzt"] = {"datei": p.name, "mtime": mt, "zeit": datetime.now().isoformat(timespec="minutes"),
                        "text": "wird gelesen …"}
        _schreiben(d)
    text = einlesen(p, heute)
    with netz_kern.sperre():
        d = _lesen()
        if d["zuletzt"].get("datei") == p.name and d["zuletzt"].get("mtime") == mt:
            d["zuletzt"]["text"] = text
            _schreiben(d)
    return text


def einlesen(p: Path, heute: date | None = None) -> str:
    """Eine Cubes-Datei: Maßnahmen-Pivot (Prognose, nur Nummern) und Teilnehmerliste (Hilfsmittel). Fehler einzeln."""
    from . import massnahmen_import as mi
    from . import teilnehmer_kern as tk

    teile = []
    try:
        erg = mi.pivot_lesen(p)
        mi.pivot_schritt(erg, p.name)
        teile.append(f"Maßnahmen-Prognose: {erg.text}")
    except Exception as exc:                            # noqa: BLE001 – das andere soll trotzdem klappen
        log.warning("Maßnahmen-Pivot aus dem Ordner: %s", exc)
        teile.append(f"Maßnahmen-Prognose: nicht gelesen ({exc})")
    try:
        teile.append(tk.einlesen(p, p.name, heute))
    except Exception as exc:                            # noqa: BLE001
        log.warning("Teilnehmerliste aus dem Ordner: %s", exc)
        teile.append(f"Teilnehmerliste: nicht gelesen ({exc})")
    return " · ".join(teile)
