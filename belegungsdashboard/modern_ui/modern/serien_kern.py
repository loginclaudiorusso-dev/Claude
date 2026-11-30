"""1.82: Wiederkehrende Anreisen – Personen oder Gruppen, die in festen Abständen kommen, von Hand als Serie eintragen.

* Eine Serie legt für jeden Termin die Personen in der Anreiseliste an (wie „Person hinzufügen“) – sie erscheinen unter
  ihrem Anreisetag zum Zuteilen, in Prognose, Briefing und Reinigung wie alle anderen.
* Personen: Namen (je Zeile „Nachname, Vorname“) oder – wenn die Namen noch fehlen – nur eine Anzahl; dann heißen sie
  „<Bezeichnung>, Platz 1 …“ und lassen sich später einzeln umbenennen.
* Abstand: jede Woche, alle 2/3/4 Wochen oder jeden Monat (gleicher Tag); Ende über ein Datum oder eine Anzahl Termine
  (höchstens 60). Aufenthaltsdauer in Tagen (0 = ohne Abreise).
* Kennzeichen in der Bemerkung („Serie … [S-xxxxxx]“): ``serien`` zeigt alle Serien, ``serie_entfernen`` nimmt die
  künftigen Termine einer Serie wieder heraus (vergangene bleiben). Beides ist ein Schritt – „Rückgängig“ geht.
Rein bis auf das Lesen und Schreiben der Anreiseliste (über ``belegung.anreiseliste``).
"""

from __future__ import annotations

import calendar
import re
import uuid
from dataclasses import dataclass, field
from datetime import date, timedelta

INTERVALLE = {"w1": "jede Woche", "w2": "alle 2 Wochen", "w3": "alle 3 Wochen", "w4": "alle 4 Wochen",
              "m1": "jeden Monat (gleicher Tag)"}
MAX_TERMINE = 60
MAX_PERSONEN = 80
_MARKE = re.compile(r"\[S-([0-9a-f]{6})\]")


def _monat_plus(d: date, n: int) -> date:
    j, m = divmod(d.month - 1 + n, 12)
    jahr, monat = d.year + j, m + 1
    return date(jahr, monat, min(d.day, calendar.monthrange(jahr, monat)[1]))


def termine(start: date, intervall: str, bis: date | None = None, anzahl: int | None = None) -> list[date]:
    """Anreisetage der Serie ab ``start`` – bis einschließlich ``bis`` oder ``anzahl`` Termine (höchstens 60)."""
    if intervall not in INTERVALLE:
        raise ValueError("Bitte einen Abstand wählen.")
    if bis is None and not anzahl:
        raise ValueError("Bitte ein Enddatum oder die Anzahl der Termine angeben.")
    if bis is not None and bis < start:
        raise ValueError("Das Ende liegt vor dem ersten Termin.")
    grenze = min(anzahl or MAX_TERMINE, MAX_TERMINE)
    erg: list[date] = []
    i = 0
    while len(erg) < grenze:
        d = _monat_plus(start, i) if intervall == "m1" else start + timedelta(weeks=int(intervall[1:]) * i)
        if bis is not None and d > bis:
            break
        erg.append(d)
        i += 1
    return erg


def namen(bezeichnung: str, namen_text: str = "", anzahl: int = 0) -> list[str]:
    """Namen je Zeile („Nachname, Vorname“) – sonst ``anzahl`` Plätze „<Bezeichnung>, Platz n“."""
    zeilen = [" ".join(z.split()) for z in (namen_text or "").splitlines() if z.strip()]
    if zeilen:
        falsch = [z for z in zeilen if "," not in z]
        if falsch:
            raise ValueError(f"Bitte Namen als „Nachname, Vorname“ – nicht so: „{falsch[0]}“.")
        if len(zeilen) > MAX_PERSONEN:
            raise ValueError(f"Höchstens {MAX_PERSONEN} Personen je Termin.")
        if len({z.lower() for z in zeilen}) != len(zeilen):
            raise ValueError("Ein Name steht doppelt in der Liste.")
        return zeilen
    if not anzahl or anzahl < 1:
        raise ValueError("Bitte Namen eintragen oder die Anzahl der Personen angeben.")
    if anzahl > MAX_PERSONEN:
        raise ValueError(f"Höchstens {MAX_PERSONEN} Personen je Termin.")
    b = " ".join((bezeichnung or "").split()).replace(",", " ") or "Gruppe"
    return [f"{b}, Platz {i}" for i in range(1, anzahl + 1)]


@dataclass
class Plan:
    """Was eine Serie anlegen würde (für die Vorschau im Panel)."""
    termine: list[date]
    namen: list[str]
    dauer: int

    @property
    def personen(self) -> int:
        return len(self.termine) * len(self.namen)

    def text(self) -> str:
        if not self.termine:
            return "Keine Termine."
        t = ", ".join(f"{d:%d.%m.%Y}" for d in self.termine[:6]) + (" …" if len(self.termine) > 6 else "")
        return (f"{len(self.termine)} Termine ({t}) × {len(self.namen)} Personen = {self.personen} Anreisen"
                + (f", Aufenthalt je {self.dauer} Tage" if self.dauer else ", ohne Abreise"))


def planen(bezeichnung: str, erste_anreise: date, intervall: str, bis: date | None = None, anzahl_termine: int | None = None,
           namen_text: str = "", anzahl_personen: int = 0, dauer_tage: int = 0) -> Plan:
    if dauer_tage < 0 or dauer_tage > 730:
        raise ValueError("Die Aufenthaltsdauer muss zwischen 0 und 730 Tagen liegen.")
    return Plan(termine(erste_anreise, intervall, bis, anzahl_termine), namen(bezeichnung, namen_text, anzahl_personen),
                dauer_tage)


def _abreise(anreise: date, dauer: int) -> date | None:
    return anreise + timedelta(days=dauer) if dauer > 0 else None


def serie_anlegen(bezeichnung: str, massnahme: str, erste_anreise: date, intervall: str, bis: date | None = None,
                  anzahl_termine: int | None = None, namen_text: str = "", anzahl_personen: int = 0,
                  dauer_tage: int = 0, geschlecht: str = "") -> str:
    from belegung import anreiseliste

    from .kern import _schritt

    bez = " ".join((bezeichnung or "").split())
    if len(bez) < 2:
        raise ValueError("Bitte eine Bezeichnung angeben (z. B. „Kurs Elektro“).")
    if not (massnahme or "").strip():
        raise ValueError("Bitte eine Maßnahme angeben (z. B. „GS RVL“).")
    plan = planen(bez, erste_anreise, intervall, bis, anzahl_termine, namen_text, anzahl_personen, dauer_tage)
    sid = uuid.uuid4().hex[:6]
    n = len(plan.termine)
    neu = [anreiseliste.Person(name, massnahme.strip(), d, True, abreise=_abreise(d, plan.dauer), geschlecht=geschlecht,
                               bemerkung=f"Serie „{bez}“ ({INTERVALLE[intervall]}), Termin {i}/{n} [S-{sid}]",
                               abreise_quelle="hand" if plan.dauer else "")
           for i, d in enumerate(plan.termine, 1) for name in plan.namen]
    zaehler = {"neu": 0, "da": 0}

    def aktion():
        personen, listen = anreiseliste.laden()
        da = {p.schluessel for p in personen}
        dazu = [p for p in neu if p.schluessel not in da]
        zaehler["neu"], zaehler["da"] = len(dazu), len(neu) - len(dazu)
        anreiseliste.speichern(sorted(personen + dazu, key=lambda p: (p.anreise, p.name.lower())), listen)

    _schritt(f"Serie „{bez}“ angelegt", aktion, [anreiseliste.DATEI])
    extra = f" ({zaehler['da']} gab es schon)" if zaehler["da"] else ""
    return (f"Serie „{bez}“: {zaehler['neu']} Anreisen an {n} Terminen angelegt{extra} – "
            f"erster Termin {plan.termine[0]:%d.%m.%Y}, letzter {plan.termine[-1]:%d.%m.%Y}")


@dataclass
class Serie:
    sid: str
    bezeichnung: str
    massnahme: str
    termine: list[date] = field(default_factory=list)
    personen: int = 0

    def kuenftig(self, heute: date) -> list[date]:
        return [d for d in self.termine if d >= heute]


def serie_von(bemerkung: str) -> str:
    m = _MARKE.search(bemerkung or "")
    return m.group(1) if m else ""


def serien(personen=None) -> list[Serie]:
    if personen is None:
        from belegung import anreiseliste

        personen, _ = anreiseliste.laden()
    erg: dict[str, Serie] = {}
    for p in personen:
        sid = serie_von(p.bemerkung)
        if not sid:
            continue
        m = re.search(r"Serie „(.*?)“", p.bemerkung)
        s = erg.setdefault(sid, Serie(sid, m.group(1) if m else sid, p.massnahme))
        s.personen += 1
        if p.anreise not in s.termine:
            s.termine.append(p.anreise)
    for s in erg.values():
        s.termine.sort()
    return sorted(erg.values(), key=lambda s: (s.termine[0] if s.termine else date.max, s.bezeichnung.lower()))


def serie_entfernen(sid: str, ab: date) -> str:
    """Künftige Termine (Anreise ab ``ab``) einer Serie aus der Anreiseliste nehmen; vergangene bleiben stehen."""
    from belegung import anreiseliste
    from belegung import zimmerplan as zp

    from .kern import _schritt

    personen, _ = anreiseliste.laden()
    weg = [p for p in personen if serie_von(p.bemerkung) == sid and p.anreise >= ab]
    if not weg:
        raise ValueError("Diese Serie hat keine künftigen Termine mehr.")
    m = re.search(r"Serie „(.*?)“", weg[0].bemerkung)
    bez = m.group(1) if m else sid

    def aktion():
        ps, listen = anreiseliste.laden()
        schl = {p.schluessel for p in weg}
        anreiseliste.speichern([p for p in ps if p.schluessel not in schl], listen)
        zp.zuweisungen_entfernen(schl, "Serie entfernt")          # Zimmer der entfernten Termine werden frei

    _schritt(f"Serie „{bez}“ entfernt", aktion, [anreiseliste.DATEI])
    return f"Serie „{bez}“: {len(weg)} künftige Anreisen ab {ab:%d.%m.%Y} entfernt"
