"""4.14: Archiv für Meldungen im Cockpit – Nachrichten am Standort, Neuigkeiten (Glocke) und KI-Meldungen.

* **Von Hand:** „Archivieren“ je Meldung (bei Nachrichten und KI-Meldungen ist das das bisherige „Erledigt“).
* **Automatisch** (beim Lesen berechnet, kein Schreiben nötig): wenn „gültig bis“ vorbei ist oder die letzte
  Aktivität mindestens ``auto_tage`` Tage zurückliegt. Nachrichten, die außer dem Absender noch niemand gelesen hat,
  bleiben stehen. „Wiederherstellen“ holt eine Meldung zurück und hält sie trotz Auto-Regel aktiv.
* Das Archiv gilt gemeinsam für den Standort. Nach ``aufheben_tage`` im Archiv wird ein Eintrag endgültig gelöscht.
* Neuigkeiten gehören zum Hauptprogramm – ihr Archivzustand liegt deshalb in einer eigenen Datei
  (``importe/modern_meldungen_archiv.json``); die Datei des Hauptprogramms bleibt unverändert.

Rein bis auf Lesen/Schreiben, ohne NiceGUI.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

DATEI = "importe/modern_meldungen_archiv.json"
EINSTELLUNG = "modern_archiv"
STANDARD = {"auto_tage": 14, "aufheben_tage": 90}
QUELLEN = {"nachricht": "Nachricht", "neuigkeit": "Neuigkeit", "ki": "KI-Meldung"}


# ---- Einstellungen ----------------------------------------------------------------------------------------------------

def einstellungen() -> dict:
    from belegung import speicher

    try:
        roh = speicher.einstellungen().get(EINSTELLUNG) or {}
    except Exception:                                  # noqa: BLE001
        roh = {}
    erg = dict(STANDARD)
    for k in STANDARD:
        try:
            erg[k] = max(0, int(roh.get(k, STANDARD[k])))
        except (TypeError, ValueError):
            pass
    erg["aufheben_tage"] = max(erg["aufheben_tage"], 1)
    return erg


def einstellungen_setzen(auto_tage: int, aufheben_tage: int) -> str:
    from belegung import speicher

    from .benutzer_kern import admin_pruefen
    from .kern import _schritt

    admin_pruefen("Die Archivierung einstellen")
    try:
        a, h = int(auto_tage), int(aufheben_tage)
    except (TypeError, ValueError) as exc:
        raise ValueError("Bitte ganze Tage eingeben.") from exc
    if not (0 <= a <= 365) or not (1 <= h <= 3650):
        raise ValueError("Automatisch: 0–365 Tage (0 = aus); Aufbewahren: 1–3650 Tage.")
    _schritt("Archivierung", lambda: speicher.einstellung_setzen(EINSTELLUNG, {"auto_tage": a, "aufheben_tage": h}),
             [speicher.EINSTELLUNGEN])
    return (f"Meldungen werden nach {a} Tagen archiviert" if a else "Automatische Archivierung aus") + \
        f" – im Archiv {h} Tage aufbewahrt"


# ---- Regel (rein) -----------------------------------------------------------------------------------------------------

def auto_seit(letzte: datetime | None, heute: date, auto_tage: int, gueltig_bis: date | None = None,
              ungelesen: bool = False) -> tuple[date, str] | None:
    """Ab wann und warum eine Meldung automatisch archiviert ist – oder None (bleibt aktiv). Rein.

    „gültig bis“ gilt einschließlich dieses Tages; ``auto_tage`` zählt ab dem Tag der letzten Aktivität
    (Meldung vom 01. mit 14 Tagen → ab dem 15. im Archiv). Ungelesene bleiben stehen."""
    if ungelesen:
        return None
    kandidaten = []
    if gueltig_bis is not None and gueltig_bis < heute:
        kandidaten.append((gueltig_bis + timedelta(days=1), f"gültig bis {gueltig_bis:%d.%m.%Y}"))
    if auto_tage > 0 and letzte is not None and (heute - letzte.date()).days >= auto_tage:
        kandidaten.append((letzte.date() + timedelta(days=auto_tage), f"automatisch nach {auto_tage} Tagen"))
    return min(kandidaten) if kandidaten else None


def _datum(s) -> date | None:
    try:
        return date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def _zeit(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s)) if s else None
    except ValueError:
        return None


# ---- Zusatzdatei (Neuigkeiten; „aktiv halten“ für alle Quellen) -------------------------------------------------------

def _lesen() -> dict:
    from belegung import speicher

    try:
        d = speicher.lesen(DATEI, {}) or {}
    except Exception:                                  # noqa: BLE001
        return {}
    return d if isinstance(d, dict) else {}


def _schreiben(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def zustand(quelle: str, mid: str, d: dict | None = None) -> dict:
    return dict((_lesen() if d is None else d).get(f"{quelle}:{mid}") or {})


def _wer() -> str:
    try:
        from . import nachrichten_kern

        return nachrichten_kern.ich()
    except Exception:                                  # noqa: BLE001
        return ""


def _setzen(quelle: str, mid: str, wert: dict | None) -> None:
    from . import netz_kern

    with netz_kern.sperre():
        d = _lesen()
        if wert is None:
            d.pop(f"{quelle}:{mid}", None)
        else:
            d[f"{quelle}:{mid}"] = wert
        _schreiben(d)


# ---- Einheitliche Sicht -----------------------------------------------------------------------------------------------

@dataclass
class Eintrag:
    quelle: str
    id: str
    zeit: datetime | None
    titel: str
    text: str
    archiviert: bool
    am: date | None = None            # seit wann im Archiv
    grund: str = ""                   # „von Hand (Name)“, „automatisch nach 14 Tagen“, „gültig bis …“


def _eintrag(quelle: str, mid: str, zeit, titel: str, text: str, *, hand_am=None, hand_von: str = "",
             gueltig_bis=None, ungelesen: bool = False, heute: date, einst: dict, z: dict) -> Eintrag:
    if hand_am:
        return Eintrag(quelle, mid, zeit, titel, text, True, _datum(hand_am),
                       "von Hand" + (f" ({hand_von})" if hand_von else ""))
    if z.get("zurueck"):
        return Eintrag(quelle, mid, zeit, titel, text, False)
    a = auto_seit(zeit, heute, einst["auto_tage"], gueltig_bis, ungelesen)
    if a is None:
        return Eintrag(quelle, mid, zeit, titel, text, False)
    return Eintrag(quelle, mid, zeit, titel, text, True, a[0], a[1])


def nachricht_eintrag(n, heute: date, einst: dict, d: dict) -> Eintrag:
    return _eintrag("nachricht", n.id, _zeit(n.letzte), n.betreff, n.text, hand_am=n.erledigt,
                    hand_von=n.erledigt_von, gueltig_bis=_datum(getattr(n, "gueltig_bis", "")),
                    ungelesen=not [g for g in n.gelesen if g != n.von], heute=heute, einst=einst,
                    z=zustand("nachricht", n.id, d))


def neuigkeit_eintrag(n, heute: date, einst: dict, d: dict) -> Eintrag:
    z = zustand("neuigkeit", n.id, d)
    hand = None if z.get("zurueck") else z.get("am")
    return _eintrag("neuigkeit", n.id, n.zeit, n.text, "", hand_am=hand, hand_von=z.get("von", ""),
                    heute=heute, einst=einst, z=z)


def ki_eintrag(e: dict, heute: date, einst: dict, d: dict) -> Eintrag:
    hand = e.get("status") in ("erledigt", "verworfen")
    return _eintrag("ki", e["id"], _zeit(e.get("zeit")), e.get("titel", ""), e.get("ki_text") or e.get("text", ""),
                    hand_am=(e.get("archiv_am") or e.get("zeit")) if hand else None,
                    hand_von={"erledigt": "erledigt", "verworfen": "verworfen"}.get(e.get("status"), ""),
                    heute=heute, einst=einst, z=zustand("ki", e["id"], d))


def ist_archiviert(quelle: str, obj, heute: date | None = None, einst: dict | None = None,
                   d: dict | None = None) -> bool:
    heute, einst = heute or date.today(), einst or einstellungen()
    d = _lesen() if d is None else d
    fn = {"nachricht": nachricht_eintrag, "neuigkeit": neuigkeit_eintrag, "ki": ki_eintrag}[quelle]
    return fn(obj, heute, einst, d).archiviert


def alle(heute: date | None = None) -> list[Eintrag]:
    """Alle Meldungen (aktiv und archiviert), die man hier sehen darf – neueste zuerst."""
    from belegung import neuigkeiten as nkh

    from . import ki_feed, ki_kern
    from . import nachrichten_kern as nk

    heute, einst, d = heute or date.today(), einstellungen(), _lesen()
    erg = [nachricht_eintrag(n, heute, einst, d) for n in nk.alle()]
    try:
        erg += [neuigkeit_eintrag(n, heute, einst, d) for n in nkh.laden()]
    except Exception:                                  # noqa: BLE001 – Datei des Hauptprogramms beschädigt
        pass
    if ki_kern.an():
        erg += [ki_eintrag(e, heute, einst, d) for e in ki_feed.sichtbar(alle=True, archiv=False)]
    erg.sort(key=lambda e: e.zeit or datetime.min, reverse=True)
    return erg


def archiv(heute: date | None = None, quelle: str = "", suche: str = "", seit: date | None = None) -> list[Eintrag]:
    """Das Archiv mit Filtern: Quelle, Suchtext (Titel/Text), archiviert ab Datum."""
    s = (suche or "").strip().lower()
    return [e for e in alle(heute) if e.archiviert and (not quelle or e.quelle == quelle)
            and (not s or s in e.titel.lower() or s in e.text.lower())
            and (seit is None or (e.am or date.min) >= seit)]


# ---- Archivieren / Wiederherstellen -----------------------------------------------------------------------------------

def archivieren(quelle: str, mid: str) -> str:
    if quelle == "nachricht":
        from . import nachrichten_kern as nk

        nk.erledigen(mid, True)
        _setzen("nachricht", mid, None)
    elif quelle == "neuigkeit":
        from belegung import neuigkeiten as nkh

        if not any(n.id == mid for n in nkh.laden()):
            raise ValueError("Diese Neuigkeit gibt es nicht mehr.")
        _setzen("neuigkeit", mid, {"am": date.today().isoformat(), "von": _wer()})
    elif quelle == "ki":
        from . import ki_feed

        ki_feed.erledigt(mid)
        _setzen("ki", mid, None)
    else:
        raise ValueError("Unbekannte Art von Meldung.")
    return f"{QUELLEN[quelle]} archiviert – zu finden unter „Archiv“"


def wiederherstellen(quelle: str, mid: str) -> str:
    """Zurück in die aktive Ansicht – und dort halten, auch wenn die Auto-Regel greifen würde."""
    if quelle == "nachricht":
        from . import nachrichten_kern as nk

        nk.erledigen(mid, False)
    elif quelle == "ki":
        from . import ki_feed

        ki_feed.wiederherstellen(mid)
    elif quelle != "neuigkeit":
        raise ValueError("Unbekannte Art von Meldung.")
    _setzen(quelle, mid, {"zurueck": True, "zurueck_am": date.today().isoformat(), "von": _wer()})
    return f"{QUELLEN[quelle]} wiederhergestellt"


for _f in (archivieren, wiederherstellen, einstellungen_setzen):
    _f.ohne_rueckgaengig = True


def aufraeumen(heute: date | None = None) -> int:
    """Neuigkeiten, die länger als ``aufheben_tage`` im Archiv liegen, endgültig löschen; Einträge der Zusatzdatei
    entfernen, deren Meldung weg ist oder die so lange im Archiv liegen. Rückgabe: Anzahl entfernter Einträge.
    (Nachrichten räumt ``nachrichten_kern`` beim Schreiben auf, KI-Meldungen ``ki_feed``.)"""
    from belegung import neuigkeiten as nkh

    from . import ki_feed, netz_kern
    from . import nachrichten_kern as nk

    heute, einst = heute or date.today(), einstellungen()
    da = {f"nachricht:{n.id}" for n in nk.alle()} | {f"ki:{e['id']}" for e in ki_feed.laden()}
    try:
        neu = nkh.laden()
    except Exception:                                  # noqa: BLE001
        return 0
    d0 = _lesen()
    alt = [n.id for n in neu if (e := neuigkeit_eintrag(n, heute, einst, d0)).archiviert and e.am is not None
           and (heute - e.am).days > einst["aufheben_tage"]]
    for nid in alt:                                    # Neuigkeit endgültig löschen (Funktion des Hauptprogramms)
        nkh.entfernen(nid)
    da |= {f"neuigkeit:{n.id}" for n in neu if n.id not in alt}
    with netz_kern.sperre():
        d = _lesen()
        weg = [k for k, v in d.items() if k not in da or
               (not v.get("zurueck") and (_datum(v.get("am")) or heute) + timedelta(days=einst["aufheben_tage"]) < heute)]
        for k in weg:
            d.pop(k, None)
        if weg:
            _schreiben(d)
    return len(weg) + len(alt)
