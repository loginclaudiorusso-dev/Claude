"""1.81: Teilnehmer-Akte – je Teilnehmer/in ein Ordner für Dateianhänge (Anmeldung, Kostenzusage, Schriftverkehr …).

* Ordner im Datenordner des Standorts: ``Teilnehmer-Akten\\TN<Kennung>_<Nachname>``. Kennung ist die TN-ID; ohne
  TN-ID eine kurze, feste Prüfsumme aus Name und Anreise (der Ordner wird über die Kennung gefunden).
* Dieselbe Ablage wie die Mieter-Akte (``mieter_akte``): gleiche Dateinamen bekommen „ (2)“, Entfernen verschiebt in
  ``_Papierkorb`` – nichts wird endgültig gelöscht. Unerlaubte Dateitypen und Dateien über 50 MB werden abgelehnt.
* Eigenes Recht „Teilnehmer-Akte“ (``rechte_kern``). Bitte keine Gesundheitsdaten ablegen – wer den Ordner sehen darf,
  regeln die Ordnerrechte im Netzwerk.
Rein bis auf das Lesen und Schreiben der Dateien.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import mieter_akte as ma

ORDNER = "Teilnehmer-Akten"
PRAEFIX = "TN"


def kennung(schluessel: str) -> str:
    """TN-ID (``id:…``) oder sonst eine feste Kurz-Prüfsumme des Personen-Schlüssels."""
    s = (schluessel or "").strip()
    if s.startswith("id:") and s[3:].strip():
        return ma._sauber(s[3:].strip())
    return "x" + hashlib.sha1(s.lower().encode("utf-8")).hexdigest()[:8]


def nachname(name: str) -> str:
    n = (name or "").strip()
    return (n.split(",")[0] if "," in n else (n.split()[-1] if n.split() else "")).strip()


def titel(schluessel: str) -> str:
    return f"Teilnehmer-Akte TN {kennung(schluessel)}"


def ordner(schluessel: str, name: str = "", anlegen: bool = False) -> Path | None:
    return ma.ordner(kennung(schluessel), nachname(name), anlegen, ORDNER, PRAEFIX)


def dateien(schluessel: str) -> list[ma.Datei]:
    return ma.dateien(kennung(schluessel), ORDNER, PRAEFIX)


def anzahl(schluessel: str) -> int:
    return ma.anzahl(kennung(schluessel), ORDNER, PRAEFIX)


def ablegen(schluessel: str, name: str, dateiname: str, inhalt: bytes) -> str:
    return ma.ablegen(kennung(schluessel), nachname(name), dateiname, inhalt, ORDNER, PRAEFIX, titel(schluessel))


def entfernen(schluessel: str, dateiname: str) -> str:
    return ma.entfernen(kennung(schluessel), dateiname, ORDNER, PRAEFIX, titel(schluessel))


ablegen.ohne_rueckgaengig = True
entfernen.ohne_rueckgaengig = True
