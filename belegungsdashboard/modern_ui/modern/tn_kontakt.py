"""4.20: E-Mail-Adresse von Teilnehmenden (bisher nirgends in INNternat) – je Person (Personen-Schlüssel) in
``importe/modern_tn_kontakt.json``; geprüft wie bei Mietern (``mieter_kontakt.email_pruefen``)."""

from __future__ import annotations

from belegung import speicher

DATEI = f"{speicher.IMPORT_ORDNER}/modern_tn_kontakt.json"


def alle() -> dict[str, dict]:
    try:
        d = speicher.lesen(DATEI, {}) or {}
    except Exception:                                  # noqa: BLE001
        return {}
    return {str(k): dict(v) for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def email(schluessel: str) -> str:
    return str(alle().get(schluessel, {}).get("email", ""))


def email_setzen(schluessel: str, wert: str) -> str:
    from . import mieter_kontakt, netz_kern

    w = mieter_kontakt.email_pruefen(wert)
    with netz_kern.sperre():
        d = alle()
        if w:
            d.setdefault(schluessel, {})["email"] = w
        else:
            d.pop(schluessel, None)
        speicher.schreiben(DATEI, d)
    return f"E-Mail-Adresse gespeichert: {w}" if w else "E-Mail-Adresse entfernt"


email_setzen.recht = "anreisen"
email_setzen.ohne_rueckgaengig = True
