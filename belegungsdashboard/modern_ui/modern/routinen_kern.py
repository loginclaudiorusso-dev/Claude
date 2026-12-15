"""4.7: Wiederkehrende Erinnerungen („Routinen“) – ohne KI, nach festen Regeln, damit nichts vergessen wird.

Beispiele: „FM-Liste an FM schicken“ jeden Montag 9:00, „Abreisen morgen vorbereiten“ werktags 14:00. Ist ein Termin
erreicht und die Routine seitdem nicht erledigt, steht sie im Aufgaben-Center (Karte mit „Erledigt“ und Knopf zur
passenden Seite), in der Glocke und – einmal je Termin – als Windows-Meldung. Erledigt gilt bis zum nächsten Termin.
Ist ein weiterer Termin verstrichen, wird die Karte rot.

Art „abreisen“: erinnert nur, wenn am nächsten Tag (freitags: bis Montag) wirklich jemand abreist, und nennt die Zahl.

Gespeichert im Datenordner des Standorts (``importe/modern_routinen.json``) – gilt für alle PCs und alle im Team:
Wer erledigt, erledigt für alle. Rein bis auf Laden/Speichern und ``abreisen_zahl``.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime, time, timedelta

DATEI = "importe/modern_routinen.json"
RHYTHMEN = {"tag": "täglich", "werktag": "werktags (Mo–Fr)", "woche": "wöchentlich", "monat": "monatlich"}
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
ZIELE = {"": "–", "zimmer/maengel": "Defekte Zimmer (FM-Liste)", "anreisen/abreisen": "Abreisen",
         "anreisen": "Anreisen", "reinigung": "Reinigung", "hilfsmittel": "Hilfsmittel", "termine": "Kalender",
         "zimmer": "Zimmerübersicht"}


@dataclass
class Routine:
    id: str
    titel: str
    text: str = ""
    rhythmus: str = "woche"
    wochentag: int = 0          # bei „woche“
    monatstag: int = 1          # bei „monat“ (gibt es den Tag nicht, zählt der Monatsletzte)
    uhrzeit: str = "09:00"
    ziel: str = ""              # Seite/Ansicht für den zweiten Knopf
    art: str = ""               # "" | "abreisen" (nur, wenn jemand abreist)
    aktiv: bool = True
    seit: str = ""              # angelegt/eingeschaltet (ISO) – frühere Termine zählen nicht


VORLAGEN = [
    Routine("fm_liste", "FM-Liste an FM schicken", "Defekte Zimmer durchgehen und die Liste an FM mailen.", "woche", 0,
            uhrzeit="09:00", ziel="zimmer/maengel"),
    Routine("abreisen", "Abreisen morgen vorbereiten", "Zimmerabnahme, Schlüssel und Endreinigung planen.", "werktag",
            uhrzeit="14:00", ziel="anreisen/abreisen", art="abreisen"),
    Routine("hilfsmittel", "Hilfsmittel-Rückgaben prüfen", "Überfällige und bald endende Ausgaben durchgehen.", "woche",
            3, uhrzeit="10:00", ziel="hilfsmittel"),
]


def _uhr(t: str) -> time:
    teile = str(t or "").lower().replace("uhr", "").replace(".", ":").strip().split(":")
    try:
        return time(int(teile[0]), int(teile[1]) if len(teile) > 1 and teile[1] else 0)
    except (TypeError, ValueError):
        return time(9, 0)


def _monatstag(jahr: int, monat: int, tag: int) -> date:
    import calendar

    return date(jahr, monat, min(max(1, tag), calendar.monthrange(jahr, monat)[1]))


def letzter_termin(r: Routine, jetzt: datetime) -> datetime:
    """Der jüngste Termin, der nicht in der Zukunft liegt. Rein."""
    u = _uhr(r.uhrzeit)
    if r.rhythmus == "monat":
        t = datetime.combine(_monatstag(jetzt.year, jetzt.month, r.monatstag), u)
        if t > jetzt:
            vor = jetzt.replace(day=1) - timedelta(days=1)
            t = datetime.combine(_monatstag(vor.year, vor.month, r.monatstag), u)
        return t
    t = datetime.combine(jetzt.date(), u)
    if r.rhythmus == "woche":
        t -= timedelta(days=(jetzt.weekday() - r.wochentag) % 7)
        return t if t <= jetzt else t - timedelta(days=7)
    if t > jetzt:
        t -= timedelta(days=1)
    while r.rhythmus == "werktag" and t.weekday() >= 5:
        t -= timedelta(days=1)
    return t


def naechster_termin(r: Routine, jetzt: datetime) -> datetime:
    """Der nächste Termin nach ``jetzt``. Rein."""
    t = letzter_termin(r, jetzt)
    for tage in range(0, 40):                          # erster Tag mit einem jüngeren „letzten Termin“
        k = letzter_termin(r, datetime.combine((t + timedelta(days=tage)).date(), time(23, 59)))
        if k > t:
            return k
    return t + timedelta(days=1)


def offen(r: Routine, jetzt: datetime, erledigt: datetime | None) -> tuple[datetime, bool] | None:
    """(Termin, überfällig) wenn fällig und seit dem Termin nicht erledigt, sonst ``None``. Überfällig: der Termin davor
    ist auch schon verstrichen, ohne dass erledigt wurde. Rein."""
    if not r.aktiv:
        return None
    t = letzter_termin(r, jetzt)
    if erledigt is not None and erledigt >= t:
        return None
    try:
        if r.seit and t < datetime.fromisoformat(r.seit):
            return None                                 # Termin lag vor dem Anlegen
    except ValueError:
        pass
    davor = letzter_termin(r, t - timedelta(minutes=1))
    return t, erledigt is not None and erledigt < davor


def abreise_tage(heute: date) -> tuple[date, date]:
    """„Morgen“ – freitags bis Montag (Wochenende mit). Rein."""
    bis = heute + timedelta(days=3 if heute.weekday() == 4 else 1)
    return heute + timedelta(days=1), bis


# ---- Laden/Speichern ---------------------------------------------------------------------------------------------------

def _roh() -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, None)
    if not isinstance(d, dict):                         # erstes Mal: Vorlagen ab jetzt (nicht rückwirkend)
        from .netz_kern import sperre

        jetzt = datetime.now().isoformat(timespec="seconds")
        d = {"routinen": [{**asdict(r), "seit": jetzt} for r in VORLAGEN], "erledigt": {}, "gemeldet": {}}
        try:
            with sperre():
                if not isinstance(speicher.lesen(DATEI, None), dict):
                    speicher.schreiben(DATEI, d)
                d = speicher.lesen(DATEI, d)
        except Exception:                               # noqa: BLE001 – ohne Schreibrecht: nur anzeigen
            pass
    d.setdefault("routinen", [])
    d.setdefault("erledigt", {})
    d.setdefault("gemeldet", {})
    return d


def _speichern(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def alle(d: dict | None = None) -> list[Routine]:
    d = _roh() if d is None else d
    namen = {f.name for f in fields(Routine)}
    return [Routine(**{k: v for k, v in x.items() if k in namen}) for x in d["routinen"] if isinstance(x, dict)]


def _zeit(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s) if s else None
    except (TypeError, ValueError):
        return None


@dataclass
class Faellig:
    routine: Routine
    termin: datetime
    ueberfaellig: bool
    text: str


def abreisen_zahl(heute: date) -> int:
    from . import abreise_kern, planstand_merken

    von, bis = abreise_tage(heute)
    return len(abreise_kern.abreisen(planstand_merken.laden(), von, bis))


def faellige(jetzt: datetime, d: dict | None = None, abreisen=None) -> list[Faellig]:
    """Alle offenen Routinen. ``abreisen``: Funktion Tag → Zahl (Standard: aus dem Plan)."""
    d = _roh() if d is None else d
    erg = []
    for r in alle(d):
        o = offen(r, jetzt, _zeit(d["erledigt"].get(r.id)))
        if o is None:
            continue
        text = r.text
        if r.art == "abreisen":
            try:
                n = (abreisen or abreisen_zahl)(o[0].date())
            except Exception:                           # noqa: BLE001 – ohne Plan: lieber erinnern
                n = -1
            if n == 0:
                continue
            von, bis = abreise_tage(o[0].date())
            wann = f"{von:%d.%m.}" if von == bis else f"{von:%d.%m.}–{bis:%d.%m.}"
            text = (f"{n} Abreise{'n' if n != 1 else ''} am {wann}. " if n > 0 else "") + r.text
        erg.append(Faellig(r, o[0], o[1], text))
    return sorted(erg, key=lambda f: (not f.ueberfaellig, f.termin))


def erledigt(rid: str, jetzt: datetime | None = None) -> str:
    from .kern import _schritt

    jetzt = jetzt or datetime.now()
    titel = {r.id: r.titel for r in alle()}.get(rid, "Erinnerung")

    def tun():
        d = _roh()
        d["erledigt"][rid] = jetzt.isoformat(timespec="seconds")
        _speichern(d)
    _schritt(f"Erledigt: {titel}", tun, [DATEI])
    return f"„{titel}“ erledigt"


def speichern_routine(r: Routine) -> str:
    from .kern import _schritt

    r.titel = " ".join((r.titel or "").split())
    if not r.titel:
        raise ValueError("Bitte einen Titel eingeben.")
    if r.rhythmus not in RHYTHMEN:
        raise ValueError("Unbekannter Rhythmus.")
    r.uhrzeit = f"{_uhr(r.uhrzeit):%H:%M}"
    r.id = r.id or uuid.uuid4().hex[:10]

    def tun():
        d = _roh()
        alt = next((x for x in d["routinen"] if x.get("id") == r.id), None)
        if alt is None or (r.aktiv and not alt.get("aktiv", True)) or alt.get("seit") is None:
            r.seit = datetime.now().isoformat(timespec="seconds")        # neu oder wieder eingeschaltet
        else:
            r.seit = alt.get("seit", "")
        d["routinen"] = [x for x in d["routinen"] if x.get("id") != r.id] + [asdict(r)]
        _speichern(d)
    _schritt(f"Erinnerung gespeichert: {r.titel}", tun, [DATEI])
    return f"„{r.titel}“ gespeichert – {plan_text(r)}"


def loeschen(rid: str) -> str:
    from .kern import _schritt

    def tun():
        d = _roh()
        d["routinen"] = [x for x in d["routinen"] if x.get("id") != rid]
        d["erledigt"].pop(rid, None)
        _speichern(d)
    _schritt("Erinnerung gelöscht", tun, [DATEI])
    return "Erinnerung gelöscht"


def plan_text(r: Routine) -> str:
    if r.rhythmus == "woche":
        return f"jeden {WOCHENTAGE[r.wochentag % 7]} um {r.uhrzeit} Uhr"
    if r.rhythmus == "monat":
        return f"monatlich am {r.monatstag}. um {r.uhrzeit} Uhr"
    return f"{RHYTHMEN[r.rhythmus]} um {r.uhrzeit} Uhr"


def zu_melden(jetzt: datetime, d: dict | None = None, abreisen=None) -> list[Faellig]:
    """Fällige, die für ihren Termin noch nicht gemeldet wurden – und gleich als gemeldet merken."""
    from .netz_kern import sperre

    probe = _roh() if d is None else d
    if all(probe["gemeldet"].get(f.routine.id) == f.termin.isoformat() for f in faellige(jetzt, probe, abreisen)):
        return []                                     # nichts Neues – ohne Sperre
    with sperre():
        d = _roh() if d is None else d
        neu = [f for f in faellige(jetzt, d, abreisen) if d["gemeldet"].get(f.routine.id) != f.termin.isoformat()]
        if neu:
            for f in neu:
                d["gemeldet"][f.routine.id] = f.termin.isoformat()
            _speichern(d)
    return neu
