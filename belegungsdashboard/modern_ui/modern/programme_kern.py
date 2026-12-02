"""1.94: Externe Programme unter „Programme“ starten (z. B. die Gebäudereinigung für das ganze Unternehmen).

Der Pfad zur Programmdatei (.exe, .bat, .cmd, .lnk) wird **nicht** im Code hinterlegt, sondern als Einstellung:
* je PC (``einstellungen_lokal.json`` – z. B. ein Pfad im eigenen Dokumente-Ordner) – hat Vorrang,
* oder für alle PCs (``importe/modern_programme.json`` im Datenordner – z. B. ein Netzwerkpfad).
Gestartet wird im Ordner der Datei (wichtig für ``starten.bat``, die relative Pfade nutzt).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# 1.95: Die Gebäudereinigung ist jetzt eingebaut (Programme → Gebäudereinigung) – hier stehen nur noch externe
# Programme, die jemand zusätzlich einträgt. Leer: kein externer Eintrag im Menü.
EXTERN: dict[str, tuple[str, str]] = {}
ENDUNGEN = (".exe", ".bat", ".cmd", ".lnk")
DATEI = "importe/modern_programme.json"
LOKAL_KEY = "programm_pfade"


def _gemeinsam() -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, {}) or {}
    return d if isinstance(d, dict) else {}


def _lokal() -> dict:
    from . import netz_kern

    d = netz_kern.lokal_lesen().get(LOKAL_KEY) or {}
    return d if isinstance(d, dict) else {}


def pfad(key: str) -> tuple[str, str]:
    """(Pfad, Herkunft „PC“ | „alle“ | „“)."""
    if p := (_lokal().get(key) or "").strip():
        return p, "PC"
    if p := (_gemeinsam().get(key) or "").strip():
        return p, "alle"
    return "", ""


def pruefen(p: str) -> str:
    """Pfad säubern und prüfen (Anführungszeichen aus „Als Pfad kopieren“ weg). ValueError mit Text."""
    p = (p or "").strip().strip('"').strip()
    if not p:
        return ""
    if Path(p).suffix.lower() not in ENDUNGEN:
        raise ValueError("Bitte den Pfad zu einer Programmdatei angeben (.exe, .bat, .cmd oder Verknüpfung .lnk).")
    return p


def setzen(key: str, p: str, fuer_alle: bool = False) -> str:
    """Pfad speichern (leer = entfernen). ``fuer_alle``: im Datenordner für alle PCs, sonst nur für diesen PC."""
    if key not in EXTERN:
        raise ValueError("Unbekanntes Programm.")
    p = pruefen(p)
    name = EXTERN[key][0]
    if fuer_alle:
        from belegung import speicher

        d = _gemeinsam()
        d[key] = p
        speicher.schreiben(DATEI, d)
    else:
        from . import netz_kern

        lok = netz_kern.lokal_lesen()
        pf = dict(lok.get(LOKAL_KEY) or {})
        pf[key] = p
        lok[LOKAL_KEY] = pf
        netz_kern.lokal_schreiben(lok)
    if not p:
        return f"Pfad für {name} entfernt"
    return f"{name}: Pfad gespeichert ({'alle PCs' if fuer_alle else 'dieser PC'})"


def starten(key: str, _start=None) -> str:
    """Programm starten (Windows). ValueError mit verständlichem Text, wenn es nicht geht."""
    name = EXTERN[key][0]
    p, _her = pfad(key)
    if not p:
        raise ValueError(f"Für {name} ist noch kein Pfad hinterlegt.")
    if not Path(p).exists():
        raise ValueError(f"{name} nicht gefunden: {p} – Pfad prüfen (auf diesem PC vorhanden? Netzlaufwerk verbunden?).")
    start = _start or getattr(os, "startfile", None)
    if start is None or (sys.platform != "win32" and _start is None):
        raise ValueError(f"{name} lässt sich nur unter Windows starten.")
    start(p, cwd=str(Path(p).parent))
    return f"{name} wird gestartet …"
