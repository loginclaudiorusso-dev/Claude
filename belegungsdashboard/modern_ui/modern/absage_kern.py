"""1.97: Absagen vor der Anreise – Personen aus der Anreiseliste, die abgesagt haben, verschwinden aus der Planung.

Eigene Schicht über der Anreiseliste (wie die Nichtanreise, 0.90): ``installieren`` hängt sich in
``anreiseliste.laden`` und lässt abgesagte Personen weg. Ein neu eingelesener Anreiselisten-Import bringt sie deshalb
**nicht** zurück (Schlüssel = TN-ID bzw. Name + Anreise; eine neue Anreise ist ein neuer Schlüssel und erscheint wieder).
Eine Zimmerzuteilung entfällt. „Doch anreisen“ nimmt die Absage zurück. Rein, ohne NiceGUI.
"""

from __future__ import annotations

import sys
from datetime import date

DATEI = "modern_absagen.json"
ROH_LESER = {"anreiseliste", "serien_kern"}          # Module, die die Anreiseliste lesen UND zurückschreiben


def unter_sperre(fn):
    """Lesen, Prüfen und Speichern unter derselben Schreibsperre (wie ``kern.unter_sperre`` – ohne Import von kern,
    weil kern dieses Modul beim Start einbindet)."""
    import functools

    @functools.wraps(fn)
    def mit(*args, **kwargs):
        from . import netz_kern

        with netz_kern.sperre():
            return fn(*args, **kwargs)
    mit.unter_sperre = True
    return mit


def absagen_liste() -> dict[str, dict]:
    from belegung import speicher

    roh = speicher.lesen(DATEI, {}) or {}
    return {k: v for k, v in roh.items() if isinstance(v, dict)} if isinstance(roh, dict) else {}


def _passt(p, eintrag: dict) -> bool:
    return eintrag.get("anreise") == p.anreise.isoformat()


def installieren() -> None:
    from belegung import anreiseliste

    if getattr(anreiseliste.laden, "_absage", False):
        return
    orig = anreiseliste.laden

    def laden():
        personen, listen = orig()
        # Lesen-Ändern-Schreiben der Anreiseliste selbst (Import, Person speichern/löschen, Serien) bekommt alle
        # Personen – sonst würden Abgesagte beim nächsten Speichern dauerhaft gelöscht.
        if sys._getframe(1).f_globals.get("__name__", "").rsplit(".", 1)[-1] in ROH_LESER:
            return personen, listen
        ab = absagen_liste()
        if ab:
            personen = [p for p in personen if not (p.schluessel in ab and _passt(p, ab[p.schluessel]))]
        return personen, listen
    laden._absage = True
    laden._orig = orig
    anreiseliste.laden = laden


@unter_sperre                                  # Lesen, Prüfen und Speichern unter derselben Schreibsperre
def absagen(schluessel: list[str], grund: str = "", heute: date | None = None) -> str:
    """Personen (aus der Anreiseliste) als abgesagt buchen – auch vor dem Anreisetag. Ein Schritt, ein Rückgängig."""
    from belegung import anreiseliste, protokoll, speicher
    from belegung import zimmerplan as zp

    from .kern import _schritt, kurz

    heute = heute or date.today()
    if not schluessel:
        raise ValueError("Bitte mindestens eine Person wählen.")
    personen, _ = anreiseliste.laden()
    je = {p.schluessel: p for p in personen}
    fehlt = [s for s in schluessel if s not in je]
    if fehlt and len(fehlt) == len(schluessel):
        raise ValueError("Diese Personen stehen nicht (mehr) in der Anreiseliste.")
    wahl = [je[s] for s in schluessel if s in je]
    stand = zp.laden()
    frei = [z["zimmer"] for p in wahl if (z := stand.zugewiesen(p.schluessel))]
    grund = " ".join((grund or "").split())

    def aktion():
        alle = speicher.lesen(DATEI, {}) or {}
        for p in wahl:
            alle[p.schluessel] = {"name": p.name, "anreise": p.anreise.isoformat(), "massnahme": p.massnahme,
                                  "gruppe": p.gruppe, "abreise": p.abreise.isoformat() if p.abreise else "",
                                  "gebucht": heute.isoformat(), "grund": grund}
        speicher.schreiben(DATEI, alle)
        mit_zimmer = {p.schluessel for p in wahl if stand.zugewiesen(p.schluessel)}
        if mit_zimmer:
            zp.zuweisungen_entfernen(mit_zimmer, "Absage")
        protokoll.eintragen([{"aktion": "Absage", "name": p.name, "person": p.schluessel, "alt": "", "neu": "",
                              "von": p.anreise.isoformat(), "quelle": "Anreisen"} for p in wahl])
    titel = f"{wahl[0].name}: abgesagt" if len(wahl) == 1 else f"{len(wahl)} Personen abgesagt"
    _schritt(titel, aktion, [DATEI, zp.ZUWEISUNGEN])
    t = titel + (f" – wieder frei: {', '.join(kurz(z) for z in frei)}" if frei else "")
    return t + ". Bitte auch im Belegungssystem stornieren."


@unter_sperre
def zuruecknehmen(schluessel: str) -> str:
    """„Doch anreisen“ – die Person steht wieder in der Planung (ohne Zimmer)."""
    from belegung import speicher

    from .kern import _schritt

    alle = absagen_liste()
    if schluessel not in alle:
        raise ValueError("Diese Absage gibt es nicht (mehr).")
    name = alle[schluessel].get("name", "")

    def aktion():
        rest = {k: v for k, v in (speicher.lesen(DATEI, {}) or {}).items() if k != schluessel}
        speicher.schreiben(DATEI, rest)
    _schritt(f"{name}: doch Anreise", aktion, [DATEI])
    return f"{name} steht wieder in der Anreiseplanung"
