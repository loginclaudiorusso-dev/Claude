"""4.22: Schnittstelle zwischen Internat und Gebäudereinigung – ein fester JSON-Austauschordner.

Ordner ``<gemeinsamer Datenordner>/austausch_reinigung/``; jede Seite schreibt nur ihre eigenen Dateien:

* ``plan_<Standort>.json`` – **Internat → Gebäudereinigung** (15-Minuten-Takt, je Standort): Planleistungen aus der
  Belegung – Grundreinigung nach Auszügen, Wasserhygiene (Spülungen bei Leerstand). Schema :data:`PLAN_SCHEMA`.
* ``rueckmeldung.json`` – **Gebäudereinigung → Internat** (5-Minuten-Takt): bestätigte Planleistungen, Turnus-Kosten
  (reguläre Reinigung), erledigte Sonderreinigungen (Tickets), Abzüge, **nur freigegebener Malus**.
  Schema :data:`RUECK_SCHEMA`.
* ``abschluss/<JJJJ-MM>.json`` – abgeschlossene Monate (Internat, eingefroren).

Jede Datei trägt ``schema`` (mit Versionsnummer), ``erzeugt`` und ``quelle``. Geschrieben wird atomar (Temp-Datei, dann
ersetzen). Beim Lesen wird geprüft (:func:`pruefen_plan`, :func:`pruefen_rueck`); eine gute Datei wird zusätzlich auf
dem PC abgelegt (``<lokaler Ordner>/austausch_reinigung/``). Ist der gemeinsame Ordner nicht erreichbar oder die Datei
kaputt, wird diese Kopie genommen – mit ihrem Zeitstempel (:class:`Gelesen`). Keine Namen von Personen in den Dateien.

Ohne NiceGUI, damit es testbar bleibt. Später kann dieselbe Struktur auch über eine REST-Schnittstelle kommen.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ORDNER = "austausch_reinigung"
PLAN_SCHEMA = "innternat.reinigung.plan/1"
RUECK_SCHEMA = "innternat.reinigung.rueckmeldung/1"
PLAN = "plan_{st}.json"
RUECK = "rueckmeldung.json"
ABSCHLUSS = "abschluss/{monat}.json"
VERALTET_STUNDEN = 24
PLAN_ARTEN = ("grundreinigung", "wasserhygiene", "unterhalt")      # 4.25: Unterhaltsreinigung je Zimmer/Woche
PLAN_STATUS = {"erledigt": "erledigt", "entfallen": "entfallen"}


# ---- Pfade, Schreiben, Lesen -----------------------------------------------------------------------------------------

def gemeinsam(name: str) -> Path:
    from . import netz_kern

    return netz_kern.basis() / ORDNER / name


def lokal(name: str) -> Path:
    from . import netz_kern

    return netz_kern.lokal_ordner() / ORDNER / name


def _atomar(p: Path, daten: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def schreiben(name: str, daten: dict) -> None:
    """In den gemeinsamen Ordner (atomar) und als Kopie auf diesen PC."""
    _atomar(gemeinsam(name), daten)
    try:
        _atomar(lokal(name), daten)
    except OSError:
        pass


@dataclass
class Gelesen:
    daten: dict | None
    erzeugt: str = ""                  # Zeitstempel der Gegenseite (ISO)
    quelle: str = ""                   # "aktuell" | "kopie" | "" (nichts da)
    fehler: str = ""

    def alter_stunden(self, jetzt: datetime | None = None) -> float | None:
        try:
            t = datetime.fromisoformat(self.erzeugt)
        except (TypeError, ValueError):
            return None
        return ((jetzt or datetime.now()) - t).total_seconds() / 3600

    def veraltet(self, jetzt: datetime | None = None, stunden: int = VERALTET_STUNDEN) -> bool:
        a = self.alter_stunden(jetzt)
        return a is None or a > stunden


def _json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def lesen(name: str, pruefer) -> Gelesen:
    """Gemeinsame Datei lesen und prüfen; geht das nicht, die letzte gute Kopie auf diesem PC. Nie eine Ausnahme."""
    fehler = ""
    p = gemeinsam(name)
    try:
        if p.exists():
            d = _json(p)
            fehler = pruefer(d)
            if not fehler:
                try:
                    _atomar(lokal(name), d)
                except OSError:
                    pass
                return Gelesen(d, str(d.get("erzeugt", "")), "aktuell")
        else:
            fehler = "noch keine Datei"
    except (OSError, ValueError) as exc:
        fehler = f"nicht lesbar ({type(exc).__name__})"
    try:
        lp = lokal(name)
        if lp.exists():
            d = _json(lp)
            if not pruefer(d):
                return Gelesen(d, str(d.get("erzeugt", "")), "kopie", fehler)
    except (OSError, ValueError):
        pass
    return Gelesen(None, "", "", fehler)


# ---- Prüfung (rein) --------------------------------------------------------------------------------------------------

def _betrag_ok(w) -> bool:
    if w in ("", None):
        return True
    try:
        Decimal(str(w))
        return True
    except InvalidOperation:
        return False


def _datum_ok(w) -> bool:
    try:
        datetime.fromisoformat(str(w)[:10])
        return True
    except ValueError:
        return False


def pruefen_plan(d) -> str:
    """"" = in Ordnung, sonst der erste Fehler. Rein."""
    if not isinstance(d, dict) or d.get("schema") != PLAN_SCHEMA:
        return "falsches oder unbekanntes Format (schema)"
    if not d.get("standort") or not d.get("erzeugt"):
        return "Standort oder Zeitstempel fehlt"
    posten = d.get("posten")
    if not isinstance(posten, list):
        return "posten fehlt"
    for p in posten:
        if not isinstance(p, dict) or not p.get("id") or p.get("art") not in PLAN_ARTEN or not _datum_ok(p.get("datum")):
            return f"ungültige Planleistung: {str(p)[:80]}"
        if not isinstance(p.get("menge", 1), int) or p.get("menge", 1) < 1:
            return f"ungültige Menge: {p.get('id')}"
    return ""


def pruefen_rueck(d) -> str:
    """"" = in Ordnung, sonst der erste Fehler. Malus muss „freigegeben“ sein. Rein."""
    if not isinstance(d, dict) or d.get("schema") != RUECK_SCHEMA:
        return "falsches oder unbekanntes Format (schema)"
    if not d.get("erzeugt"):
        return "Zeitstempel fehlt"
    for k in ("erledigt", "sonder", "abzuege", "malus"):
        if not isinstance(d.get(k, []), list):
            return f"{k} ist keine Liste"
    if not isinstance(d.get("turnus", {}), dict):
        return "turnus fehlt"
    for x in d.get("erledigt", []):
        if not x.get("posten_id") or x.get("status") not in PLAN_STATUS:
            return f"ungültige Bestätigung: {str(x)[:80]}"
    for k, feld in (("sonder", "preis"), ("abzuege", "betrag"), ("malus", "betrag")):
        for x in d.get(k, []):
            if not x.get("id") or not x.get("standort") or not _betrag_ok(x.get(feld)):
                return f"ungültiger Eintrag in {k}: {str(x)[:80]}"
    for m in d.get("malus", []):
        if m.get("status") != "freigegeben":
            return f"Malus {m.get('id')} ist nicht freigegeben – Datei abgelehnt"
    return ""


def posten_id(art: str, standort: str, zimmer: str, tag: str) -> str:
    """Feste Kennung einer Planleistung – gleich bei jedem Neurechnen. Rein."""
    kz = {"grundreinigung": "GR", "wasserhygiene": "WH", "unterhalt": "UH"}.get(art, "WH")
    return f"{kz}|{standort}|{zimmer}|{tag}"


def alter_text(g: Gelesen, jetzt: datetime | None = None) -> str:
    """„Stand 17.12.2026 11:05“ (+ „– Kopie auf diesem PC“/„veraltet“). Rein."""
    if g.daten is None:
        return "noch keine Daten"
    try:
        t = datetime.fromisoformat(g.erzeugt)
        s = f"Stand {t:%d.%m.%Y %H:%M}"
    except (TypeError, ValueError):
        s = "Stand unbekannt"
    if g.quelle == "kopie":
        s += " – letzte Kopie auf diesem PC (gemeinsamer Ordner: " + (g.fehler or "nicht erreichbar") + ")"
    if g.veraltet(jetzt):
        s += f" – älter als {VERALTET_STUNDEN} Stunden"
    return s


def jetzt_iso(jetzt: datetime | None = None) -> str:
    return (jetzt or datetime.now()).isoformat(timespec="seconds")


def monate_zurueck(heute, anzahl: int = 13) -> list[str]:
    """Die letzten ``anzahl`` Monate bis einschließlich des nächsten (JJJJ-MM), neueste zuletzt. Rein."""
    j, m = heute.year, heute.month + 1
    if m == 13:
        j, m = j + 1, 1
    erg = []
    for _ in range(anzahl + 1):
        erg.append(f"{j}-{m:02d}")
        m -= 1
        if m == 0:
            j, m = j - 1, 12
    return sorted(erg)

