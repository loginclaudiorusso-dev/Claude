"""4.23: Gespräche der Schnellauskunft (KI-Assistent) – angepinnt, Verlauf, Suche.

Gespeichert **nur auf diesem PC** (``<lokaler Ordner>/assistent_verlauf.json``), getrennt je angemeldetem Konto –
nicht im gemeinsamen Datenordner, weil Antworten Zahlen und Namen enthalten können. Höchstens
:data:`MAX_GESPRAECHE` Gespräche (angeheftete zählen mit, werden aber zuletzt verdrängt) mit je
:data:`MAX_NACHRICHTEN` Nachrichten.

Gespräch: {id, titel, angeheftet, erstellt, geaendert, nachrichten: [{rolle "nutzer"|"assistent", text, quelle,
tabelle, vorschlaege, zeit}]}. Die Funktionen oben sind rein; Lesen/Schreiben unten.
"""

from __future__ import annotations

import json
import threading
import uuid
from datetime import date, datetime, timedelta

DATEI = "assistent_verlauf.json"
MAX_GESPRAECHE = 50
MAX_NACHRICHTEN = 40
TITEL_LAENGE = 48
_LOCK = threading.Lock()


# ---- rein ------------------------------------------------------------------------------------------------------------

def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def titel_aus(frage: str) -> str:
    """Erste Frage → kurzer Titel (ohne Fragezeichen am Ende, höchstens 48 Zeichen). Rein."""
    t = " ".join((frage or "").split()).rstrip("?!. ")
    if len(t) > TITEL_LAENGE:
        t = t[:TITEL_LAENGE - 1].rsplit(" ", 1)[0] + " …"
    return t or "Neues Gespräch"


def neu(frage: str, jetzt: datetime) -> dict:
    return {"id": uuid.uuid4().hex[:12], "titel": titel_aus(frage), "angeheftet": False, "erstellt": _iso(jetzt),
            "geaendert": _iso(jetzt), "nachrichten": []}


def anhaengen(g: dict, rolle: str, text: str, jetzt: datetime, quelle: str = "", tabelle: list | None = None,
              vorschlaege: list | None = None) -> dict:
    """Nachricht anhängen (die ältesten fallen über :data:`MAX_NACHRICHTEN` weg). Ändert ``g``. Rein."""
    g["nachrichten"].append({"rolle": rolle, "text": text, "quelle": quelle, "tabelle": tabelle or [],
                             "vorschlaege": list(vorschlaege or [])[:4], "zeit": _iso(jetzt)})
    g["nachrichten"] = g["nachrichten"][-MAX_NACHRICHTEN:]
    g["geaendert"] = _iso(jetzt)
    return g


def einfuegen(liste: list[dict], g: dict) -> list[dict]:
    """Gespräch neu oder ersetzt nach vorn; über der Grenze fallen die ältesten nicht angehefteten weg. Rein."""
    rest = [x for x in liste if x["id"] != g["id"]]
    erg = [g] + rest
    while len(erg) > MAX_GESPRAECHE:
        alt = [x for x in erg if not x.get("angeheftet")] or erg
        erg.remove(min(alt, key=lambda x: x.get("geaendert", "")))
    return erg


def sortiert(liste: list[dict]) -> list[dict]:
    return sorted(liste, key=lambda x: x.get("geaendert", ""), reverse=True)


def gruppieren(liste: list[dict], heute: date) -> list[tuple[str, list[dict]]]:
    """[("Angepinnt", …), ("Heute", …), ("Gestern", …), ("Diese Woche", …), ("Älter", …)] – leere Gruppen fehlen.
    Rein."""
    gruppen: dict[str, list[dict]] = {"Angepinnt": [], "Heute": [], "Gestern": [], "Diese Woche": [], "Älter": []}
    for g in sortiert(liste):
        if g.get("angeheftet"):
            gruppen["Angepinnt"].append(g)
            continue
        try:
            tag = datetime.fromisoformat(g.get("geaendert", "")).date()
        except ValueError:
            tag = date.min
        if tag == heute:
            gruppen["Heute"].append(g)
        elif tag == heute - timedelta(days=1):
            gruppen["Gestern"].append(g)
        elif tag > heute - timedelta(days=7):
            gruppen["Diese Woche"].append(g)
        else:
            gruppen["Älter"].append(g)
    return [(k, v) for k, v in gruppen.items() if v]


def suchen(liste: list[dict], text: str) -> list[dict]:
    """Titel und Nachrichten durchsuchen (alle Wörter müssen vorkommen, Groß-/Kleinschreibung egal). Rein."""
    worte = (text or "").lower().split()
    if not worte:
        return liste

    def passt(g):
        heu = (g.get("titel", "") + " " + " ".join(n.get("text", "") for n in g.get("nachrichten", []))).lower()
        return all(w in heu for w in worte)
    return [g for g in liste if passt(g)]


def fuer_ki(g: dict) -> list[tuple[str, str]]:
    """Verlauf für die (lokale) KI: [("user"|"assistant", Text)]. Rein."""
    return [("user" if n["rolle"] == "nutzer" else "assistant", n["text"]) for n in g.get("nachrichten", [])]


# ---- Lesen/Schreiben (dieser PC, je Konto) ---------------------------------------------------------------------------

def _pfad():
    from . import netz_kern

    return netz_kern.lokal_ordner() / DATEI


def _konto() -> str:
    try:
        from . import benutzer_kern as bk

        k = bk.aktuell()
        return f"konto:{k.kennung}" if k is not None else "pc"
    except Exception:                                  # noqa: BLE001
        return "pc"


def _alles() -> dict:
    try:
        p = _pfad()
        d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _schreiben(d: dict) -> None:
    import os
    import tempfile

    p = _pfad()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, p)
    except BaseException:
        from pathlib import Path

        Path(tmp).unlink(missing_ok=True)
        raise


def alle() -> list[dict]:
    liste = _alles().get(_konto()) or []
    return sortiert([g for g in liste if isinstance(g, dict) and g.get("id")])


def _aendern(fn) -> list[dict]:
    with _LOCK:
        d = _alles()
        k = _konto()
        d[k] = fn(list(d.get(k) or []))
        _schreiben(d)
        return d[k]


def ablegen(g: dict) -> None:
    _aendern(lambda liste: einfuegen(liste, g))


def gespraech(gid: str) -> dict | None:
    return next((g for g in alle() if g["id"] == gid), None)


def anheften(gid: str, an: bool) -> None:
    def f(liste):
        for g in liste:
            if g["id"] == gid:
                g["angeheftet"] = bool(an)
        return liste
    _aendern(f)


def umbenennen(gid: str, titel: str) -> None:
    t = " ".join((titel or "").split())[:80]
    if not t:
        raise ValueError("Bitte einen Namen eingeben.")

    def f(liste):
        for g in liste:
            if g["id"] == gid:
                g["titel"] = t
        return liste
    _aendern(f)


def loeschen(gid: str) -> None:
    _aendern(lambda liste: [g for g in liste if g["id"] != gid])
