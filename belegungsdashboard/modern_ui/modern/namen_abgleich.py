"""4.0: Namen der Hilfsmittel-Ausgaben mit der Teilnehmerliste (Cubes-Pivot – alle Teilnehmenden, nicht nur das
Internat) abgleichen.

In der Inventarliste stehen Kurzformen („Fr. Muster“, „Hr. Beispiel“, „A. Fiktiv“, „Muster“), per Handy wird getippt,
was gerade einfällt. ``vorschlaege`` sucht je offener, noch nicht geprüfter Ausgabe die passenden Personen:
Nachname gleich (ein Tippfehler erlaubt), Vorname bzw. Anfangsbuchstabe passend, laufende Maßnahme zuerst.
``zuordnen`` übernimmt den vollen Namen, die TN-Nummer und das Maßnahmeende als Rückgabe; ``kein_tn`` merkt sich,
dass es keine teilnehmende Person ist (z. B. Mitarbeitende). Rein bis auf die beiden Schreibfunktionen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from . import hilfsmittel_kern as hk
from . import teilnehmer_kern as tk

ANREDE = re.compile(r"^\s*(fr\.?|frau|hr\.?|herr|hrn\.?)\s+", re.I)


def zerlegen(name: str) -> tuple[str, str]:
    """„Fr. Muster“ → ("muster", ""), „A. Muster“ → ("muster", "a"), „Muster, Anna“ → ("muster", "anna"),
    „Anna Muster“ → ("muster", "anna"). Gefaltet (klein, ohne Umlaute). Rein."""
    t = ANREDE.sub("", name or "").strip()
    if "," in t:
        nach, vor = (x.strip() for x in t.split(",", 1))
    else:
        teile = t.split()
        if not teile:
            return "", ""
        nach, vor = teile[-1], " ".join(teile[:-1])
    vor = tk.falten(vor).replace(" ", "")
    return tk.falten(nach), vor


def _vorname_passt(vor_eingabe: str, vor_person: str) -> bool:
    if not vor_eingabe:
        return True
    vp = tk.falten(vor_person).replace(" ", "")
    if len(vor_eingabe) == 1:                           # Anfangsbuchstabe („A.“)
        return vp.startswith(vor_eingabe)
    return vp.startswith(vor_eingabe) or vor_eingabe.startswith(vp)


def _nach_passt(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    import difflib

    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def kandidaten(name: str, ps: list[tk.Person], heute: date) -> list[tk.Person]:
    """Passende Personen (je Person einmal, laufende/jüngste Maßnahme), genaue Nachnamen vor Tippfehlern. Rein."""
    nach, vor = zerlegen(name)
    if not nach:
        return []
    treffer = []
    for p in ps:
        pn, pv = zerlegen(p.name)
        if _nach_passt(nach, pn) and _vorname_passt(vor, pv):
            treffer.append((pn != nach, p))
    je: dict[tuple, tk.Person] = {}
    for _tipp, p in sorted(treffer, key=lambda x: (x[0], tk._rang(heute)(x[1]))):
        je.setdefault((tk.name_schluessel(p.name), p.tn), p)
    return list(je.values())


@dataclass
class Vorschlag:
    ausgabe: hk.Ausgabe
    nr: str                       # Inventarnummer des Geräts
    ort: str
    kandidaten: list = field(default_factory=list)

    @property
    def eindeutig(self) -> tk.Person | None:
        return self.kandidaten[0] if len(self.kandidaten) == 1 else None


def vorschlaege(heute: date, d: dict | None = None, ps: list[tk.Person] | None = None) -> list[Vorschlag]:
    """Offene, noch nicht geprüfte Ausgaben, deren Name nicht schon genau eine Person der Teilnehmerliste ist."""
    d = hk.laden() if d is None else d
    ps = tk.personen() if ps is None else ps
    if not ps:
        return []
    gs = {g.id: g for g in hk.geraete(d)}
    erg = []
    for a in hk.ausgaben(d):
        if not a.offen or a.name_geprueft:
            continue
        g = gs.get(a.geraet)
        erg.append(Vorschlag(a, g.nr if g else "", g.ort if g else "", kandidaten(a.name, ps, heute)))
    return sorted(erg, key=lambda v: (len(v.kandidaten) != 1, not v.kandidaten, v.ausgabe.name.lower()))


def zuordnen(aid: str, name: str, tn: str = "", bis: str = "", massnahme: str = "") -> str:
    """Ausgabe einer Person der Teilnehmerliste zuordnen: voller Name, TN-Nummer, Rückgabe bis Maßnahmeende."""
    info = {}

    def aktion():
        d = hk.laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid), None)
        if x is None:
            raise ValueError("Ausgabe nicht gefunden.")
        alt = x.get("name", "")
        x.update(name=name, tn=tn, name_geprueft="tn", gruppe=x.get("gruppe") or hk.KURS)
        if bis and not x.get("bis"):
            x["bis"] = bis
        x["notiz"] = "; ".join(t for t in (x.get("notiz", ""), f"Name abgeglichen: „{alt}“ → {name}"
                                            + (f" (TN {tn}{', ' + massnahme if massnahme else ''})" if tn else "")) if t)
        info["t"] = f"„{alt}“ → {name}"
        hk._speichern(d)
    hk._schritt("Name abgeglichen", aktion)
    return info["t"]


def alle_eindeutigen(heute: date) -> str:
    """Alle Ausgaben mit genau einer passenden Person auf einmal zuordnen."""
    vs = [v for v in vorschlaege(heute) if v.eindeutig is not None]
    if not vs:
        raise ValueError("Keine eindeutigen Vorschläge.")
    n = 0

    def aktion():
        nonlocal n
        d = hk.laden()
        je = {x.get("id"): x for x in d["ausgaben"]}
        for v in vs:
            p = v.eindeutig
            x = je.get(v.ausgabe.id)
            if x is None or x.get("name_geprueft"):
                continue
            alt = x.get("name", "")
            x.update(name=p.name, tn=p.tn, name_geprueft="tn")
            if p.bis and not x.get("bis"):
                x["bis"] = p.bis
            x["notiz"] = "; ".join(t for t in (x.get("notiz", ""), f"Name abgeglichen: „{alt}“ → {p.name}"
                                                + (f" (TN {p.tn})" if p.tn else "")) if t)
            n += 1
        hk._speichern(d)
    hk._schritt("Namen abgeglichen", aktion)
    return f"{n} Namen mit der Teilnehmerliste abgeglichen"


def kein_tn(aid: str, gruppe: str = "Mitarbeitende") -> str:
    """Keine teilnehmende Person (z. B. Mitarbeitende) – nicht mehr vorschlagen."""
    def aktion():
        d = hk.laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid), None)
        if x is None:
            raise ValueError("Ausgabe nicht gefunden.")
        x.update(name_geprueft="kein_tn", gruppe=gruppe or x.get("gruppe", ""))
        hk._speichern(d)
    hk._schritt("Kein Teilnehmer", aktion)
    return f"als {gruppe} vermerkt"
