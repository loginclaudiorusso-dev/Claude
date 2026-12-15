"""4.10: Rollen und Rechte der Gebäudereinigung – geprüft in den Datenfunktionen, nicht nur in der Oberfläche.

Drei Rollen, jede schließt die vorige ein:

* **Nutzer** (Recht ``gr_nutzer``): Tickets und Reklamationen anlegen, sehen, kommentieren, Status setzen,
  abnehmen; Malus vorschlagen (ohne Beträge). Sieht keine Preise, Abzüge, Malus-Beträge, Kosten.
* **Vorgesetzte/r** (``gr_vorgesetzt``): zusätzlich Beträge, Reklamationen abschließen, Fristen verlegen,
  Auftragswerte, Malus prüfen/freigeben/verwerfen/aufheben, Kostenermittlung, Abrechnung, Auswertung, Raumbuch
  (lesen) und Einstellungen (lesen).
* **Admin** (``gr_admin``): zusätzlich Raumbuch einlesen und pflegen, Fristen, Malus-Katalog, Einstellungen.
  Benutzer und Rollen verwaltet der INNternat-Administrator (Konto-Rolle „Administrator“ – hat immer alles).

Dazu zwei feste Kennungen ohne Anmeldung (``als(...)``): ``System`` (Fristen/Eskalation) und ``Formular``
(Rückmeldung per Microsoft Forms, ab 4.11 – darf nur, was ``FORMULAR_DARF`` erlaubt).

Prüfung: ``braucht(rolle)`` an jeder schreibenden Datenfunktion (wirft ``ValueError`` mit verständlichem Text),
``standort(st)`` für Vorgänge eines Standorts, ``sicht(...)`` filtert gelesene Daten je Rolle (Standorte, Beträge).
Ohne eingerichtete Benutzerkonten ist – wie überall in INNternat – alles erlaubt.

Grenze: Das schützt das Programm. Die JSON-Dateien im Netzwerkordner schützt die Ordnerfreigabe (IT).
"""

from __future__ import annotations

import contextvars
import copy
import functools
from contextlib import contextmanager

ROLLEN = {"nutzer": "Nutzer", "vorgesetzt": "Vorgesetzte/r", "admin": "Admin"}
STUFE = {"nutzer": 1, "vorgesetzt": 2, "admin": 3}
RECHT = {"nutzer": "gr_nutzer", "vorgesetzt": "gr_vorgesetzt", "admin": "gr_admin"}
SYSTEM, FORMULAR = "System", "Formular"
FORMULAR_DARF = {"ticket_status", "notiz"}            # 4.11: Rückmeldung per Formular (zusätzlich eingeschränkt)

_ALS: contextvars.ContextVar = contextvars.ContextVar("gr_als", default=None)


# ---- wer handelt -------------------------------------------------------------------------------------------------------

def _konto():
    try:
        from . import benutzer_kern as bk

        return bk.aktuell()
    except Exception:                                   # noqa: BLE001
        return None


def rolle(konto=None) -> str | None:
    """Höchste Rolle des Kontos (``None`` = kein Zugriff). Ohne Konto/Anmeldung: „admin“ (wie bisher alles)."""
    from . import rechte_kern as rk

    k = konto if konto is not None else _konto()
    if k is None or getattr(k, "admin", False):
        return "admin"
    r = rk.von_konto(k)
    for name in ("admin", "vorgesetzt", "nutzer"):
        if RECHT[name] in r:
            return name
    return None


def kennung() -> str | None:
    """Feste Kennung, unter der gerade gehandelt wird (System/Formular) – sonst ``None``."""
    return _ALS.get()


@contextmanager
def als(wer: str):
    """``with als(SYSTEM):`` – Automatik handelt unter fester Kennung (unabhängig vom angemeldeten Konto)."""
    if wer not in (SYSTEM, FORMULAR):
        raise ValueError("Unbekannte Kennung.")
    t = _ALS.set(wer)
    try:
        yield
    finally:
        _ALS.reset(t)


def hat(mindestens: str, konto=None) -> bool:
    """Hat das Konto mindestens diese Rolle? (System gilt als Admin; Formular hat keine Rolle.)"""
    w = kennung()
    if w == SYSTEM:
        return True
    if w == FORMULAR:
        return False
    r = rolle(konto)
    return r is not None and STUFE[r] >= STUFE[mindestens]


def pruefen(mindestens: str, was: str = "", konto=None) -> None:
    if not hat(mindestens, konto):
        raise ValueError(f"Gebäudereinigung: {was or 'Das'} dürfen nur {ROLLEN[mindestens]}"
                         + ("" if mindestens == "admin" else " und höher") + ".")


def braucht(mindestens: str, was: str = "", formular: bool = False):
    """Dekorator für Datenfunktionen: Rolle prüfen, bevor etwas gelesen/geschrieben wird. ``formular``: auch die
    Kennung „Formular“ darf (nur für die Funktionen in ``FORMULAR_DARF``)."""
    def deko(fn):
        @functools.wraps(fn)
        def innen(*args, **kwargs):
            if not (formular and kennung() == FORMULAR and fn.__name__ in FORMULAR_DARF):
                pruefen(mindestens, was or fn.__name__, None)
            return fn(*args, **kwargs)
        for k in ("ohne_rueckgaengig",):
            if hasattr(fn, k):
                setattr(innen, k, getattr(fn, k))
        innen.recht = RECHT[mindestens]               # für rechte_kern.recht_fuer (Oberfläche)
        innen.rolle = mindestens
        return innen
    return deko


def standorte(konto=None) -> list[str]:
    """Standorte, deren Vorgänge das Konto sieht und bearbeitet."""
    from . import gebaeudereinigung_kern as gr

    if kennung() in (SYSTEM, FORMULAR):
        return list(gr.STANDORTE)
    k = konto if konto is not None else _konto()
    if k is None or getattr(k, "admin", False):
        return list(gr.STANDORTE)
    return [s for s in gr.STANDORTE if s in (k.erlaubt() if hasattr(k, "erlaubt") else [])]


def standort(st: str, konto=None) -> None:
    if st not in standorte(konto):
        raise ValueError("Gebäudereinigung: Für diesen Standort fehlt die Berechtigung.")


# ---- Sichten (Lesen) ---------------------------------------------------------------------------------------------------

_TICKET_BETRAG = ("preis",)
_REK_BETRAG = ("abzug", "malus_betrag", "snapshot")
_MALUS_BETRAG = ("betrag", "berechnung")


def sicht(v: dict, konto=None) -> dict:
    """Vorgänge so, wie die Rolle sie sehen darf: nur eigene Standorte; Nutzer ohne Beträge und nur eigene
    Malus-Vorschläge. Gibt eine Kopie zurück (das Original bleibt unverändert)."""
    r = rolle(konto) if kennung() is None else "admin"
    if r is None:
        return {"tickets": [], "reklamationen": [], "malus": [], "rueckmeldungen": [], "rm_pruefen": [],
                "zaehler": dict(v.get("zaehler") or {})}
    sts = set(standorte(konto))
    erg = {"tickets": [copy.deepcopy(t) for t in v["tickets"] if t["standort"] in sts],
           "reklamationen": [copy.deepcopy(x) for x in v["reklamationen"] if x["standort"] in sts],
           "malus": [copy.deepcopy(m) for m in v.get("malus", []) if m["standort"] in sts],
           "rueckmeldungen": list(v.get("rueckmeldungen") or []),
           "rm_pruefen": [copy.deepcopy(x) for x in v.get("rm_pruefen", [])
                          if not x.get("ticket") or x["ticket"] in {t["id"] for t in v["tickets"]
                                                                    if t["standort"] in sts}],
           "zaehler": dict(v.get("zaehler") or {})}
    if STUFE[r] >= STUFE["vorgesetzt"]:
        return erg
    erg["rm_pruefen"] = []
    from . import gebaeudereinigung_kern as gr

    ich = gr._wer()
    for t in erg["tickets"]:
        for k in _TICKET_BETRAG:
            t[k] = ""
    for x in erg["reklamationen"]:
        for k in _REK_BETRAG:
            x[k] = {} if k == "snapshot" else ""
    erg["malus"] = [m for m in erg["malus"] if m.get("vorgeschlagen_von") == ich]
    for m in erg["malus"]:
        for k in _MALUS_BETRAG:
            m[k] = {} if k == "berechnung" else ""
    return erg


_RAUM_KOSTEN = ("lkz_uhr", "lkz_muell", "svs", "tage_jahr", "hh_stelle")


def raumbuch_sicht(rb: dict, konto=None) -> dict:
    """Raumbuch: nur eigene Standorte; Nutzer ohne Kostenangaben (Leistungskennzahl, Stundensatz, Tage)."""
    r = rolle(konto)
    sts = set(standorte(konto))
    erg = {**rb, "raeume": [dict(x) for x in rb["raeume"] if x["standort"] in sts]}
    if r is None or STUFE[r] < STUFE["vorgesetzt"]:
        for x in erg["raeume"]:
            for k in _RAUM_KOSTEN:
                x.pop(k, None)
    return erg


def einstellungen_sicht(e: dict, konto=None) -> dict:
    """Einstellungen: Nutzer ohne Stundensatz und ohne Katalog-Werte (Texte bleiben – für „Malus vorschlagen“)."""
    r = rolle(konto)
    if r is not None and STUFE[r] >= STUFE["vorgesetzt"]:
        return e
    erg = dict(e)
    erg["svs"] = ""
    if isinstance(e.get("malus_katalog"), list):
        erg["malus_katalog"] = [{**k, "wert": ""} for k in e["malus_katalog"]]
    else:
        from . import gr_malus

        erg["malus_katalog"] = [{**k, "wert": ""} for k in gr_malus.STANDARD_KATALOG]
    return erg


# ---- Ansichten der Oberfläche ------------------------------------------------------------------------------------------

ANSICHT_ROLLE = {"start": "nutzer", "tickets": "nutzer", "reklamationen": "nutzer", "malus": "nutzer",
                 "raumbuch": "vorgesetzt", "kosten": "vorgesetzt", "abrechnung": "vorgesetzt",
                 "auswertung": "vorgesetzt", "einstellungen": "vorgesetzt"}


def ansicht_erlaubt(ansicht: str, konto=None) -> bool:
    return hat(ANSICHT_ROLLE.get(ansicht, "admin"), konto)
