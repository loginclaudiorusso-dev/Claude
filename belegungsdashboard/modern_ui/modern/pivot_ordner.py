"""3.7/3.8: Dateien automatisch aus einem Ordner einlesen – Inventarliste (Hilfsmittel) und Cubes-Pivot
(Maßnahmen-Prognose und Teilnehmerliste aus EINER Datei).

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
    d["zuletzt"], d["je_datei"] = {}, {}                # neuer Ordner → die Dateien dort einmal einlesen
    _schreiben(d)
    return f"Pivot-Ordner: {pfad or ordner(d)}"


def dateien(d: dict | None = None) -> list[Path]:
    """Excel-Dateien im Ordner (ohne Excel-Sperrdateien „~$…“), neueste zuerst."""
    o = ordner(d)
    try:
        ds = [p for p in list(o.glob("*.xlsx")) + list(o.glob("*.xlsm")) if not p.name.startswith("~$")]
    except OSError:
        return []
    return sorted(ds, key=lambda p: p.stat().st_mtime, reverse=True)


def datei(d: dict | None = None) -> Path | None:
    ds = dateien(d)
    return ds[0] if ds else None


def stand(d: dict | None = None) -> dict:
    """Für die Anzeige: Ordner, Dateien, je Datei das letzte Einlesen."""
    d = d if d is not None else _lesen()
    ds = dateien(d)
    return {"ordner": str(ordner(d)), "eigen": bool(d["ordner"]), "datei": ds[0].name if ds else "",
            "dateien": [p.name for p in ds], "zuletzt": d["zuletzt"], "je_datei": d.get("je_datei") or {}}


def dateiart(p: Path) -> str:
    """„inventar“ (Inventarliste), „cubes“ (Pivot mit „Zeilenbeschriftungen“) oder ""."""
    import openpyxl

    from .inventar_abgleich import ist_inventarliste
    from .teilnehmer_kern import PIVOT_KOPF, _zelle, falten

    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        roh = [list(z) for _i, z in zip(range(20), wb.worksheets[0].iter_rows(values_only=True))]
    finally:
        wb.close()
    if any(falten(_zelle(v)) in PIVOT_KOPF for z in roh for v in z):
        return "cubes"
    return "inventar" if ist_inventarliste(roh) else ""


def pruefen(immer: bool = False, heute: date | None = None) -> str:
    """Neue/geänderte Dateien im Ordner einlesen – je nach Art als Inventarliste (Hilfsmittel) oder als Cubes-Pivot
    (Maßnahmen-Prognose + Teilnehmerliste). Text oder ""."""
    from . import netz_kern

    texte = []
    for p in dateien():
        try:
            mt = int(p.stat().st_mtime)
        except OSError:
            continue
        with netz_kern.sperre():                        # vormerken: nur ein PC liest dieselbe Datei
            d = _lesen()
            je = d.setdefault("je_datei", {})
            z = je.get(p.name) or {}
            if not immer and z.get("mtime") == mt:
                continue
            je[p.name] = {"mtime": mt, "zeit": datetime.now().isoformat(timespec="minutes"), "text": "wird gelesen …"}
            _schreiben(d)
        text = einlesen(p, heute)
        texte.append(f"{p.name}: {text}")
        with netz_kern.sperre():
            d = _lesen()
            je = d.setdefault("je_datei", {})
            if (je.get(p.name) or {}).get("mtime") == mt:
                je[p.name]["text"] = text
                d["zuletzt"] = {"datei": p.name, **je[p.name]}
                _schreiben(d)
    return " · ".join(texte)


def _lesen() -> dict:
    from belegung import speicher

    roh = speicher.lesen(DATEI, {}) or {}
    return {"ordner": str(roh.get("ordner") or ""), "zuletzt": dict(roh.get("zuletzt") or {}),
            "je_datei": dict(roh.get("je_datei") or {})}


def einlesen(p: Path, heute: date | None = None) -> str:
    """Eine Datei nach ihrer Art einlesen. Fehler werden als Text zurückgegeben (das Programm läuft weiter)."""
    try:
        art = dateiart(p)
    except Exception as exc:                            # noqa: BLE001 – gesperrt, kaputt …
        return f"nicht lesbar ({exc})"
    if art == "inventar":
        from . import hilfsmittel_kern as hk
        from . import inventar_abgleich as ia

        try:
            return ia.abgleichen(hk.liste_lesen(p)["zeilen"], p.name, heute)
        except Exception as exc:                        # noqa: BLE001
            log.warning("Inventarliste aus dem Ordner: %s", exc)
            return f"Inventarliste nicht gelesen ({exc})"
    if art == "cubes":
        return _cubes(p, heute)
    return ("nicht erkannt – weder Inventarliste (Spalten „Inventar-Nr.“ und „Möbel“/„Hilfsmittel“) noch Cubes-Pivot "
            "(„Zeilenbeschriftungen“)")


def _cubes(p: Path, heute: date | None = None) -> str:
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
