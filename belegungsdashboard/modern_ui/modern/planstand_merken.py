"""3.3: Planstand wiederverwenden, solange sich keine seiner Dateien geändert hat.

Bisher wurde nach JEDER Änderung (Haken im Datenabgleich, QR-Meldung, Mangel …) der ganze Planstand neu gelesen und
gebaut – ein neues Objekt, also auch alle daran gemerkten Berechnungen (Zuteil-Zeilen, Vorschläge, „nach Planung“) neu.
Mit echten Daten über das Netzlaufwerk dauerte das 3–4,5 s. Jetzt merkt sich ``laden`` beim Bauen, welche Dateien
``zimmerplan.laden`` liest (alle über ``speicher.lesen``), und prüft beim nächsten Mal nur deren Änderungszeit und Größe.
Unverändert → derselbe Planstand (samt gemerkten Berechnungen). Geändert oder neuer Tag → neu laden wie bisher.
"""

from __future__ import annotations

import os
import threading

_LOKAL = threading.local()
_SPERRE = threading.Lock()
_GEMERKT: dict = {"stand": None, "dateien": (), "stempel": None}
_AN = {"ok": False}


def _einhaken() -> None:
    """``speicher.lesen`` mitschreiben lassen, welche Dateien gelesen werden (nur während ``laden`` in diesem Thread)."""
    if _AN["ok"]:
        return
    from belegung import speicher

    orig = speicher.lesen

    def lesen(name, standard, ordner=None):
        rec = getattr(_LOKAL, "rec", None)
        if rec is not None:              # Stempel VOR dem Lesen: ändert sich die Datei danach, wird neu geladen
            try:
                p = str(speicher.pfad(name, ordner))
                rec.setdefault(p, stempel([p])[0])
            except Exception:                       # noqa: BLE001 – Mitschreiben darf nie stören
                pass
        return orig(name, standard, ordner)

    lesen.__wrapped__ = orig
    speicher.lesen = lesen
    _AN["ok"] = True


def stempel(dateien) -> tuple:
    """(Änderungszeit, Größe) je Datei – fehlt sie, ``None``. Rein bis auf ``os.stat``."""
    erg = []
    for p in dateien:
        try:
            s = os.stat(p)
            erg.append((s.st_mtime_ns, s.st_size))
        except OSError:
            erg.append(None)
    return tuple(erg)


def laden():
    """Planstand – gemerkt, solange sich keine gelesene Datei geändert hat (und Datenordner gleich)."""
    from belegung import speicher
    from belegung import zimmerplan as zp

    _einhaken()
    ordner = str(speicher.datenordner())
    with _SPERRE:
        g = dict(_GEMERKT)
    if (g["stand"] is not None and g["dateien"] and g.get("ordner") == ordner and g.get("fn") is zp.laden
            and stempel(g["dateien"]) == g["stempel"]):
        return g["stand"]
    _LOKAL.rec = {}
    try:
        stand = zp.laden()
        rec = _LOKAL.rec
    finally:
        _LOKAL.rec = None
    dateien = tuple(sorted(rec))
    st = tuple(rec[p] for p in dateien)
    with _SPERRE:
        _GEMERKT.update(stand=stand, dateien=dateien, stempel=st, ordner=ordner, fn=zp.laden)
    return stand


def vergessen() -> None:
    with _SPERRE:
        _GEMERKT.update(stand=None, dateien=(), stempel=None)
