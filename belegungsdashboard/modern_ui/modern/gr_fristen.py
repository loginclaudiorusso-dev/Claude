"""4.8: Fristen (SLA) der Gebäudereinigung – gerechnet in Service- bzw. Notfallzeit. Rein, ohne Oberfläche.

**Stufen** (die bisherige Dringlichkeit eines Tickets):

=============  =====================  ==========  ===========  ==========  ============
Dringlichkeit  Stufe                  Reaktion    Erledigung   Nachfrist   Kalender
=============  =====================  ==========  ===========  ==========  ============
kritisch       Hygiene-Notfall        1 h         4 h          2 h         Notfall
hoch           Dringend               2 h         8 h          4 h         Service
mittel         Normal                 1 WT        2 WT         1 WT        Service
niedrig        Planbar                2 WT        5 WT         2 WT        Service
=============  =====================  ==========  ===========  ==========  ============

**Kalender**: Eine Frist läuft nur in den Zeitfenstern ihres Kalenders und pausiert außerhalb.

* *Service*: Mo–Fr 06:00–18:00, ohne gesetzliche Feiertage (Bundesland einstellbar, Standard Niedersachsen).
* *Notfall*: alle 7 Tage 07:00–20:00, auch an Feiertagen – im Internat wohnt auch am Wochenende jemand.
  Beispiel: Meldung um 19:00, Frist 4 h → 1 h heute, 3 h morgen → fällig 10:00.

**Einheiten**: „h“ = Stunden im Kalender, „WT“ = Werktage = so viele volle Kalendertage (Service: je 12 h).
Beispiel: „2 WT“ ab Freitag 17:00 → 1 h Fr + 12 h Mo + 11 h Di → Dienstag 17:00.

Alle Werte sind in den Einstellungen änderbar (Admin). Die Werte sind übliche Richtwerte – was im Vertrag mit der
Reinigungsfirma steht, geht vor.
"""

from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta

STUFEN = {"kritisch": "Hygiene-Notfall", "hoch": "Dringend", "mittel": "Normal", "niedrig": "Planbar"}
ARTEN = ("reaktion", "erledigung", "nachfrist")
ART_TEXT = {"reaktion": "Reaktion", "erledigung": "Erledigung", "nachfrist": "Nachbesserung"}
KALENDER_TEXT = {"service": "Servicezeit", "notfall": "Notfallzeit"}
WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

STANDARD_FRISTEN = {
    "kritisch": {"reaktion": "1 h", "erledigung": "4 h", "nachfrist": "2 h", "kalender": "notfall"},
    "hoch": {"reaktion": "2 h", "erledigung": "8 h", "nachfrist": "4 h", "kalender": "service"},
    "mittel": {"reaktion": "1 WT", "erledigung": "2 WT", "nachfrist": "1 WT", "kalender": "service"},
    "niedrig": {"reaktion": "2 WT", "erledigung": "5 WT", "nachfrist": "2 WT", "kalender": "service"},
}
STANDARD_KALENDER = {
    "service": {"tage": [0, 1, 2, 3, 4], "von": "06:00", "bis": "18:00", "feiertage": True},
    "notfall": {"tage": [0, 1, 2, 3, 4, 5, 6], "von": "07:00", "bis": "20:00", "feiertage": False},
}
STANDARD_LAND = "NI"
# Raumgruppen, in denen ein Ticket standardmäßig ein Hygiene-Notfall ist
SANITAER = re.compile(r"sanit|wc|toilett|dusch|\bbad\b|bäder|waschraum|umkleide", re.I)


# ---- Werte lesen und prüfen ------------------------------------------------------------------------------------------

def dauer(text) -> tuple[float, str]:
    """„4 h“, „4h“, „2 WT“, „2,5 h“ → (Wert, „h“|„wt“). ValueError bei Unsinn. Rein."""
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(h|std|stunden?|wt|werktage?|tage?)?\s*", str(text or ""), re.I)
    if not m:
        raise ValueError(f"„{text}“ ist keine gültige Frist (z. B. „4 h“ oder „2 WT“).")
    wert = float(m.group(1).replace(",", "."))
    einheit = "wt" if (m.group(2) or "h").lower().startswith(("wt", "werk", "tag")) else "h"
    if wert <= 0 or (einheit == "h" and wert > 2000) or (einheit == "wt" and wert > 60):
        raise ValueError(f"„{text}“: Frist muss größer 0 sein (höchstens 2000 h bzw. 60 WT).")
    return wert, einheit


def dauer_text(text) -> str:
    w, e = dauer(text)
    zahl = f"{w:g}".replace(".", ",")
    return f"{zahl} h" if e == "h" else f"{zahl} WT"


def _uhr(t: str) -> time:
    m = re.fullmatch(r"\s*(\d{1,2})(?::(\d{2}))?\s*", str(t or ""))
    if not m or int(m.group(1)) > 24 or int(m.group(2) or 0) > 59:
        raise ValueError(f"„{t}“ ist keine Uhrzeit (z. B. 06:00).")
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    return time(23, 59, 59) if h == 24 else time(h, mi)


def kalender_norm(k: dict | None, standard: dict) -> dict:
    """Kalender prüfen und vervollständigen. ValueError bei Unsinn. Rein."""
    k = {**standard, **(k or {})}
    tage = sorted({int(t) for t in k.get("tage") or []})
    if not tage or any(not 0 <= t <= 6 for t in tage):
        raise ValueError("Bitte mindestens einen Wochentag wählen.")
    von, bis = _uhr(k["von"]), _uhr(k["bis"])
    if von >= bis:
        raise ValueError("Die Zeit „von“ muss vor „bis“ liegen.")
    return {"tage": tage, "von": f"{von:%H:%M}", "bis": "24:00" if bis == time(23, 59, 59) else f"{bis:%H:%M}",
            "feiertage": bool(k.get("feiertage"))}


def fristen_norm(f: dict | None) -> dict:
    """Fristen je Stufe prüfen und vervollständigen. ValueError bei Unsinn. Rein."""
    erg = {}
    for stufe, std in STANDARD_FRISTEN.items():
        x = {**std, **((f or {}).get(stufe) or {})}
        if x["kalender"] not in KALENDER_TEXT:
            raise ValueError("Unbekannter Kalender.")
        erg[stufe] = {a: dauer_text(x[a]) for a in ARTEN} | {"kalender": x["kalender"]}
        w = {a: _stunden(dauer(erg[stufe][a])) for a in ARTEN}
        if w["reaktion"] > w["erledigung"]:
            raise ValueError(f"{STUFEN[stufe]}: Die Reaktion darf nicht länger dauern als die Erledigung.")
    return erg


def _stunden(d: tuple[float, str], tageslaenge: float = 12.0) -> float:
    return d[0] if d[1] == "h" else d[0] * tageslaenge


def einstellungen(e: dict) -> tuple[dict, dict, str]:
    """(Fristen, Kalender, Bundesland) aus den Einstellungen der Gebäudereinigung – mit Standardwerten. Rein."""
    fr = fristen_norm(e.get("fristen"))
    kal = {n: kalender_norm((e.get("kalender") or {}).get(n), s) for n, s in STANDARD_KALENDER.items()}
    return fr, kal, str(e.get("bundesland") or STANDARD_LAND)


# ---- Rechnen ---------------------------------------------------------------------------------------------------------

def _fenster(kal: dict, tag: date, frei: set[date]) -> tuple[datetime, datetime] | None:
    if tag.weekday() not in kal["tage"] or (kal["feiertage"] and tag in frei):
        return None
    von = datetime.combine(tag, _uhr(kal["von"]))
    bis = datetime.combine(tag, time(0)) + timedelta(days=1) if kal["bis"] == "24:00" else \
        datetime.combine(tag, _uhr(kal["bis"]))
    return von, bis


def tageslaenge(kal: dict) -> float:
    von = _uhr(kal["von"])
    bis = 24.0 if kal["bis"] == "24:00" else _uhr(kal["bis"]).hour + _uhr(kal["bis"]).minute / 60
    return bis - (von.hour + von.minute / 60)


def ende(start: datetime, d: tuple[float, str], kal: dict, frei: set[date] | None = None) -> datetime:
    """Zeitpunkt, an dem die Frist ``d`` ab ``start`` im Kalender abläuft (außerhalb der Fenster pausiert sie). Rein."""
    frei = frei or set()
    rest = timedelta(hours=_stunden(d, tageslaenge(kal)))
    tag = start.date()
    for _ in range(800):                                   # reicht für 60 WT mit vielen Feiertagen
        f = _fenster(kal, tag, frei)
        if f is not None:
            beginn = max(f[0], start)
            if beginn < f[1]:
                verfuegbar = f[1] - beginn
                if rest <= verfuegbar:
                    return (beginn + rest).replace(microsecond=0)
                rest -= verfuegbar
        tag += timedelta(days=1)
    raise ValueError("Frist nicht berechenbar – im Kalender ist kein Tag eingetragen.")


def verstrichen(von: datetime, bis: datetime, kal: dict, frei: set[date] | None = None) -> float:
    """Stunden im Kalender zwischen ``von`` und ``bis`` (z. B. Reaktions- oder Erledigungszeit). Rein."""
    if bis <= von:
        return 0.0
    frei = frei or set()
    summe = timedelta()
    tag = von.date()
    while tag <= bis.date():
        f = _fenster(kal, tag, frei)
        if f is not None:
            a, b = max(f[0], von), min(f[1], bis)
            if b > a:
                summe += b - a
        tag += timedelta(days=1)
    return round(summe.total_seconds() / 3600, 2)


def feiertage_um(start: datetime, land: str, jahre: int = 1) -> set[date]:
    """Gesetzliche Feiertage im Jahr von ``start`` und den folgenden Jahren."""
    from . import feiertage_kern

    erg: set[date] = set()
    for j in range(start.year, start.year + jahre + 1):
        try:
            erg |= set(feiertage_kern.feiertage(j, land))
        except Exception:                               # noqa: BLE001 – unbekanntes Land: ohne Feiertage
            pass
    return erg


def frist(e: dict, stufe: str, art: str, start: datetime, frei: set[date] | None = None) -> datetime:
    """Ablauf der Frist ``art`` (reaktion|erledigung|nachfrist) für die Stufe – nach den Einstellungen ``e``."""
    fr, kal, land = einstellungen(e)
    x = fr.get(stufe) or fr["mittel"]
    k = kal[x["kalender"]]
    if frei is None:
        frei = feiertage_um(start, land) if k["feiertage"] else set()
    return ende(start, dauer(x[art]), k, frei)


def termin_ende(e: dict, tag: date) -> datetime:
    """Wunschtermin (planbare Sonderreinigung): Ende der Servicezeit an diesem Tag."""
    _fr, kal, _land = einstellungen(e)
    return datetime.combine(tag, time(0)) + timedelta(days=1) if kal["service"]["bis"] == "24:00" else \
        datetime.combine(tag, _uhr(kal["service"]["bis"]))


def stufe_vorschlag(raum: dict | None, raumgruppen: dict | None = None) -> str:
    """Sanitär (Raumgruppe/Bezeichnung) → „kritisch“ (Hygiene-Notfall), sonst „mittel“. Rein."""
    if not raum:
        return "mittel"
    rg = (raumgruppen or {}).get(raum.get("raumgruppe") or "", "")
    rg_text = rg.get("bezeichnung", "") if isinstance(rg, dict) else str(rg or "")
    text = " ".join(str(x or "") for x in (raum.get("bezeichnung"), raum.get("raumgruppe"), rg_text))
    return "kritisch" if SANITAER.search(text) else "mittel"


def beschreibung(e: dict) -> list[str]:
    """Kurztexte je Stufe für Anzeige/Hilfe. Rein."""
    fr, kal, _land = einstellungen(e)
    erg = []
    for s, x in fr.items():
        k = kal[x["kalender"]]
        tage = "Mo–So" if len(k["tage"]) == 7 else "–".join((WOCHENTAGE[k["tage"][0]], WOCHENTAGE[k["tage"][-1]])) \
            if k["tage"] == list(range(k["tage"][0], k["tage"][-1] + 1)) else ", ".join(WOCHENTAGE[t] for t in k["tage"])
        erg.append(f"{STUFEN[s]}: Reaktion {x['reaktion']}, Erledigung {x['erledigung']}, Nachbesserung "
                   f"{x['nachfrist']} · {KALENDER_TEXT[x['kalender']]} {tage} {k['von']}–{k['bis']}"
                   + (", ohne Feiertage" if k["feiertage"] else ""))
    return erg
