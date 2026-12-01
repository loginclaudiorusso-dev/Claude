"""1.89: Hilfsmittel – Bedarf aus der Anreiseliste, Bestand im Lager, Ausgabe und Rücknahme. Rein bis auf Lesen/Schreiben.

* **Bedarf:** Wer in den nächsten Tagen anreist oder schon im Haus ist und laut Bemerkung der Anreiseliste ein
  Hilfsmittel braucht (Duschhocker, Rollator, Rollstuhl … – erkannt wie die Marken in der Anreiseliste,
  ``hinweise_kern``), mit Zimmer und ob es schon ausgegeben ist.
* **Bestand:** Je Art die Anzahl im Lager; verfügbar = Bestand − ausgegeben.
* **Ausgabe/Rücknahme:** wie bei den Schlüsseln – an wen, welches Zimmer, seit wann, zurück bis (Abreise).
  Nach der Abreise nicht zurück = überfällig.
Gespeichert je Standort in ``importe/modern_hilfsmittel.json``.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import asdict, dataclass
from datetime import date, timedelta

DATEI = "importe/modern_hilfsmittel.json"
ARTEN = ["Duschhocker", "Duschstuhl", "Rollator", "Rollstuhl", "Unterarmgehstützen", "Toilettensitzerhöhung",
         "Pflegebett", "Sonstiges"]
_ART_MUSTER = [("Duschhocker", r"duschhocker"), ("Duschstuhl", r"duschstuhl"), ("Rollator", r"rollator"),
               ("Rollstuhl", r"rollstuhl"), ("Unterarmgehstützen", r"unterarmgehst|krücken|gehhilfe"),
               ("Toilettensitzerhöhung", r"toilettensitzerh"), ("Pflegebett", r"pflegebett")]


def arten_aus(text: str) -> list[str]:
    """Welche Hilfsmittel-Arten in einer Bemerkung stehen (in fester Reihenfolge)."""
    t = (text or "").lower()
    return [a for a, m in _ART_MUSTER if re.search(m, t)]


@dataclass
class Ausgabe:
    id: str
    art: str
    name: str
    zimmer: str = ""
    aus: str = ""            # ISO
    bis: str = ""            # ISO: Abreise (zurück bis)
    zurueck: str = ""        # ISO, leer = noch draußen
    notiz: str = ""

    @property
    def offen(self) -> bool:
        return not self.zurueck

    def ueberfaellig(self, heute: date) -> bool:
        return self.offen and bool(self.bis) and date.fromisoformat(self.bis) < heute


@dataclass
class Bedarf:
    name: str
    schluessel: str
    arten: list[str]
    text: str                # Bemerkung (gekürzt)
    anreise: date
    abreise: date | None
    zimmer: str              # Zimmer-ID oder ""
    ausgegeben: list[str]    # Arten, die schon an diese Person ausgegeben sind
    im_haus: bool

    @property
    def fehlt(self) -> list[str]:
        return [a for a in self.arten if a not in self.ausgegeben]


def _norm(name: str) -> str:
    return " ".join((name or "").replace(",", " ").lower().split())


def laden() -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, {}) or {}
    return {"bestand": {str(k): int(v or 0) for k, v in (d.get("bestand") or {}).items()},
            "ausgaben": [x for x in (d.get("ausgaben") or []) if isinstance(x, dict)]}


def _speichern(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def ausgaben(d: dict | None = None) -> list[Ausgabe]:
    d = laden() if d is None else d
    return [Ausgabe(**{k: x.get(k, "") for k in Ausgabe.__dataclass_fields__}) for x in d["ausgaben"]]


def verfuegbar(d: dict | None = None) -> dict[str, tuple[int, int, int]]:
    """Je Art (Bestand, ausgegeben, verfügbar) – auch Arten, die ausgegeben, aber nicht im Bestand stehen."""
    d = laden() if d is None else d
    aus: dict[str, int] = {}
    for a in ausgaben(d):
        if a.offen:
            aus[a.art] = aus.get(a.art, 0) + 1
    arten = list(dict.fromkeys(ARTEN + list(d["bestand"]) + list(aus)))
    return {a: (d["bestand"].get(a, 0), aus.get(a, 0), d["bestand"].get(a, 0) - aus.get(a, 0))
            for a in arten if d["bestand"].get(a, 0) or aus.get(a, 0) or a in ARTEN}


def _zimmer_im_plan(stand, p, tag: date) -> str:
    """Zimmer laut Belegungsplan (auch aus RIOS): eigene Belegung der Person oder gleicher Name am Tag."""
    lage = getattr(stand, "lage", None)
    if lage is None:
        return ""
    name = _norm(p.name)
    for zid, bs in (getattr(lage, "belegungen", None) or {}).items():
        for b in bs:
            if b.art in ("belegt", "geplant") and b.von <= tag <= b.bis and \
                    ((b.person and b.person == p.schluessel) or _norm(b.name) == name):
                return zid
    return ""


def bedarf(stand, heute: date, tage: int = 14, personen=None) -> list[Bedarf]:
    """Anreisen der nächsten ``tage`` Tage und Personen im Haus mit Hilfsmittel-Hinweis in der Anreiseliste."""
    from belegung import anreiseliste

    if personen is None:
        personen, _ = anreiseliste.laden()
    offen = [a for a in ausgaben() if a.offen]
    erg = []
    for p in personen:
        arten = arten_aus(p.bemerkung)
        if not arten:
            continue
        ende = p.abreise or p.anreise + timedelta(days=365)
        if p.anreise > heute + timedelta(days=tage) or ende < heute:
            continue
        z = stand.zugewiesen(p.schluessel) if stand is not None and hasattr(stand, "zugewiesen") else None
        zimmer = (z or {}).get("zimmer", "") if isinstance(z, dict) else ""
        if not zimmer:
            zimmer = _zimmer_im_plan(stand, p, max(p.anreise, heute))
        schon = [a.art for a in offen if _norm(a.name) == _norm(p.name)]
        erg.append(Bedarf(p.name, p.schluessel, arten, (p.bemerkung or "")[:120], p.anreise, p.abreise, zimmer, schon,
                          p.anreise <= heute))
    return sorted(erg, key=lambda b: (not b.im_haus, b.anreise, b.name.lower()))


def bestand_setzen(art: str, anzahl: int) -> str:
    from .kern import _schritt

    art = " ".join((art or "").split())
    if not art:
        raise ValueError("Bitte eine Art angeben.")
    if anzahl < 0:
        raise ValueError("Die Anzahl darf nicht negativ sein.")

    def aktion():
        d = laden()
        d["bestand"][art] = int(anzahl)
        _speichern(d)
    _schritt(f"Hilfsmittel-Bestand {art}", aktion, [DATEI])
    return f"Bestand {art}: {anzahl}"


def ausgeben(art: str, name: str, zimmer: str = "", heute: date | None = None, bis: date | None = None,
             notiz: str = "") -> str:
    from .kern import _schritt

    heute = heute or date.today()
    art, name = " ".join((art or "").split()), " ".join((name or "").split())
    if not art or not name:
        raise ValueError("Bitte Hilfsmittel und Name angeben.")
    hinweis = {}

    def aktion():
        d = laden()
        frei = verfuegbar(d).get(art, (0, 0, 0))[2]
        hinweis["frei"] = frei
        d["ausgaben"].append(asdict(Ausgabe(uuid.uuid4().hex[:10], art, name, zimmer or "", heute.isoformat(),
                                            bis.isoformat() if bis else "", "", notiz.strip())))
        _speichern(d)
    _schritt(f"{art} an {name}", aktion, [DATEI])
    extra = " – Achtung: laut Bestand war keins mehr frei" if hinweis.get("frei", 0) <= 0 else ""
    return f"{art} an {name} ausgegeben{extra}"


def zuruecknehmen(aid: str, heute: date | None = None) -> str:
    from .kern import _schritt

    heute = heute or date.today()
    name = {}

    def aktion():
        d = laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid), None)
        if x is None or x.get("zurueck"):
            raise ValueError("Diese Ausgabe ist schon zurück.")
        x["zurueck"] = heute.isoformat()
        name["t"] = f"{x.get('art')} von {x.get('name')}"
        _speichern(d)
    _schritt("Hilfsmittel zurück", aktion, [DATEI])
    return f"{name['t']} zurück"


def ueberfaellig(heute: date) -> list[Ausgabe]:
    return [a for a in ausgaben() if a.ueberfaellig(heute)]
