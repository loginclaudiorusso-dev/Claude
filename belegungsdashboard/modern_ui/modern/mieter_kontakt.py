"""4.15: Kontaktdaten der Mieter – E-Mail (Feld am Vertrag, wie bisher) und Telefon (neu, eigene Datei der neuen
Oberfläche, damit das Datenformat des Hauptprogramms unverändert bleibt). Prüfung beim Speichern und Links zum
direkten Kontakt (``mailto:``/``tel:``). Rein bis auf Lesen/Schreiben, ohne NiceGUI."""

from __future__ import annotations

import re

from belegung import speicher

DATEI = f"{speicher.IMPORT_ORDNER}/modern_mieter_kontakt.json"
LAND = "+49"                                       # Vorwahl, wenn die Nummer mit 0 beginnt

_MAIL = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
                   r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}$")
_TEL_ZEICHEN = re.compile(r"^\+?[0-9 /()\-.]+$")


def email_pruefen(wert: str) -> str:
    """Leer bleibt leer; sonst eine gültige Adresse (ohne Leerzeichen, genau ein @, Domain mit Punkt). Rein."""
    w = (wert or "").strip()
    if not w:
        return ""
    if len(w) > 120 or w.count("@") != 1 or ".." in w or not _MAIL.match(w):
        raise ValueError(f"Die E-Mail-Adresse „{w}“ ist ungültig (Beispiel: name@beispiel.de).")
    return w


def ziffern(wert: str) -> str:
    return re.sub(r"\D", "", wert or "")


def telefon_pruefen(wert: str) -> str:
    """Leer bleibt leer; erlaubt sind Ziffern, Leerzeichen und + / - ( ) . – 6 bis 20 Ziffern, „+“ nur vorne. Die
    Schreibweise bleibt, wie sie eingegeben wurde (nur Leerraum vereinheitlicht). Rein."""
    w = " ".join((wert or "").split())
    if not w:
        return ""
    if not _TEL_ZEICHEN.match(w) or "+" in w[1:]:
        raise ValueError(f"Die Telefonnummer „{w}“ enthält ungültige Zeichen (erlaubt: Ziffern, Leerzeichen, + / - ( )).")
    n = len(ziffern(w))
    if not 6 <= n <= 20:
        raise ValueError(f"Die Telefonnummer „{w}“ hat {n} Ziffern – erwartet sind 6 bis 20.")
    return w


def tel_link(wert: str) -> str:
    """``tel:``-Link: internationale Form ohne Trennzeichen (0 vorne → +49, 00 → +). Leer bei leerer Nummer. Rein."""
    w = (wert or "").strip()
    if not w:
        return ""
    z = ziffern(w)
    if w.startswith("+"):
        nummer = "+" + z
    elif z.startswith("00"):
        nummer = "+" + z[2:]
    elif z.startswith("0"):
        nummer = LAND + z[1:]
    else:
        nummer = z
    return f"tel:{nummer}"


def mail_link(wert: str) -> str:
    w = (wert or "").strip()
    return f"mailto:{w}" if w else ""


# ---- Speicher ---------------------------------------------------------------------------------------------------------

def alle() -> dict[str, dict]:
    try:
        d = speicher.lesen(DATEI, {}) or {}
    except Exception:                              # noqa: BLE001
        return {}
    return {str(k): dict(v) for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def telefon(nr: str) -> str:
    return str(alle().get(nr, {}).get("telefon", ""))


def telefon_setzen(nr: str, text: str) -> None:
    """Ohne Prüfung und ohne Sperre – nur innerhalb eines Schritts (``kern._schritt``) aufrufen."""
    d = alle()
    if text:
        d.setdefault(nr, {})["telefon"] = text
    else:
        d.pop(nr, None)
    speicher.schreiben(DATEI, d)


def umbenennen(alt: str, neu: str) -> None:
    """Vertragsnummer geändert: Kontakt mitnehmen."""
    d = alle()
    if alt in d and alt != neu:
        d[neu] = d.pop(alt)
        speicher.schreiben(DATEI, d)
