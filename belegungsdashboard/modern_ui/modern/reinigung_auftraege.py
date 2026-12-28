"""5.0: Auftragsbuch der Reinigungen – jede fällige Reinigung bekommt genau einmal eine feste Nummer.

Die Reinigungen werden aus der Belegung gerechnet und bis in den Vormonat immer wieder neu. Damit die Anzahl der
beauftragten Reinigungen trotzdem nachprüfbar bleibt, trägt :func:`fortschreiben` jede Reinigung ein, sobald ihr Tag
da ist. Entfällt sie später (Belegung geändert), verschwindet sie nicht, sondern wird ``storniert``; kommt sie wieder,
gilt der alte Eintrag weiter. Künftige Reinigungen stehen nicht drin.

Je Standort eine Datei im gemeinsamen Ordner: ``austausch_reinigung/auftraege_<ST>.json`` {kennung: {...}}. Ohne Namen
und ohne Preise – die Beträge kommen aus ``reinigungskosten_kern``."""

from __future__ import annotations

import json
from datetime import date, datetime

from . import reinigung_austausch as ra

DATEI = "auftraege_{st}.json"
KUERZEL = {"grundreinigung": "GR", "wasserhygiene": "WH", "unterhalt": "UH"}
FELDER = ("art", "datum", "zimmer", "zimmer_kurz", "kategorie", "menge", "ausloeser")


def ausloeser(p: dict) -> str:
    """Warum es die Reinigung gibt (Planleistung aus ``internat_reinigung.plan_posten``). Rein."""
    if p["art"] == "grundreinigung":
        return p.get("grund") or "Auszug"
    if p["art"] == "wasserhygiene":
        s = p.get("leer_seit") or ""
        return "Leerstand" + (f" seit {s[8:10]}.{s[5:7]}.{s[:4]}" if s else "")
    return "bewohnte Woche"


def fortschreiben(buch: dict, posten: list[dict], monate: set[str], standort: str, heute: date,
                  jetzt: datetime | None = None) -> tuple[dict, bool]:
    """Neuen Stand der Planleistungen eintragen. ``monate``: die neu gerechneten Monate – nur dort kann etwas
    entfallen sein. Rückgabe (Buch, geändert). Rein."""
    zeit = ra.jetzt_iso(jetzt)
    da = {p["id"]: p for p in posten if p["datum"] <= heute.isoformat() and p["art"] in KUERZEL}
    neu, geaendert = {k: dict(v) for k, v in buch.items()}, False
    zaehler: dict[tuple, int] = {}
    for e in neu.values():
        teile = e["nr"].split("-")
        k = (teile[0], teile[2])
        zaehler[k] = max(zaehler.get(k, 0), int(teile[3]))
    for kennung, p in sorted(da.items(), key=lambda x: (x[1]["datum"], x[0])):
        werte = {f: p.get(f, "") for f in FELDER if f != "ausloeser"} | {"menge": int(p.get("menge") or 1),
                                                                        "ausloeser": ausloeser(p)}
        e = neu.get(kennung)
        if e is None:
            k = (KUERZEL[p["art"]], p["datum"][:4])
            zaehler[k] = zaehler.get(k, 0) + 1
            neu[kennung] = {"nr": f"{k[0]}-{standort}-{k[1]}-{zaehler[k]:05d}", "erfasst": zeit, "storniert": ""} | werte
            geaendert = True
        elif e.get("storniert") or any(e.get(f) != w for f, w in werte.items()):
            e.update(werte, storniert="")
            geaendert = True
    for kennung, e in neu.items():
        if e["datum"][:7] in monate and kennung not in da and not e.get("storniert"):
            e["storniert"] = zeit
            geaendert = True
    return neu, geaendert


def laden(standort: str) -> dict:
    """{kennung: Eintrag} – fehlt die Datei: leer. Unlesbar → ValueError (sonst würden Nummern doppelt vergeben)."""
    p = ra.gemeinsam(DATEI.format(st=standort))
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d["auftraege"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"Das Auftragsbuch {standort} ist gerade nicht lesbar.") from exc


def eintragen(posten: list[dict], monate, standort: str, heute: date, jetzt: datetime | None = None) -> int:
    """Unter der Schreibsperre fortschreiben. Rückgabe: Anzahl gültiger Aufträge."""
    from . import netz_kern

    with netz_kern.sperre():
        buch, geaendert = fortschreiben(laden(standort), posten, set(monate), standort, heute, jetzt)
        if geaendert:
            ra._atomar(ra.gemeinsam(DATEI.format(st=standort)), {"standort": standort, "auftraege": buch})
    return sum(1 for e in buch.values() if not e["storniert"])
