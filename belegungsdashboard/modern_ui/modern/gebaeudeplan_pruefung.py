"""4.7: Gebäudeplan prüfen – warum zeigt INNternat eine andere Zahl als RIOS?

Zwei Teile:

* **Zählen** (``zaehlen``): Was steht im übernommenen Gebäudeplan am Stichtag? Personen (je Belegung eine Person,
  Mieter getrennt), Betten, belegte Betten, Zimmer voll / teilweise / frei / gesperrt. Wichtig für den Vergleich:
  „belegt“ in der Zimmerübersicht zählt **Zimmer, in denen alle Betten belegt sind** – RIOS zählt bei der Auslastung
  Personen bzw. Betten. Ein Doppelzimmer mit einer Person ist in INNternat „frei · mit 1 Bett“.
* **Rohdaten prüfen** (``roh``): die eingelesenen Zeilen noch einmal durchgehen – Zimmernummern, die nicht erkannt
  wurden (deren Belegungen fehlen oder landen beim Zimmer davor), Zeiträume, die nicht lesbar sind, und welche
  Status-Wörter vorkommen (nur „Belegt“ zählt als Person; „Reserviert“ o. Ä. gilt bisher als gesperrt).

Quelle der Rohzeilen: die zuletzt übernommene Word-Datei (Ordner „Gebaeudeplan“) bzw. der zuletzt eingefügte Text.
Es wird nichts gespeichert. Rein bis auf ``rohzeilen``/``bericht``.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

_DATUM = r"(\d{1,2}\.\d{1,2}\.(?:\d{4}|\d{2}))"
_ZWEI_DATEN = re.compile(_DATUM + r".*?" + _DATUM)
_FREIGABE = re.compile(r"Zimmerfreigabe", re.I)
_ZIMMERARTIG = re.compile(r"^(GS|BP|WE)-\S")


@dataclass
class Zaehlung:
    tag: date
    personen: int = 0             # Belegungen „belegt“ am Tag (eine je Person), Mieter eingeschlossen
    mieter: int = 0
    betten: int = 0
    betten_belegt: int = 0
    zimmer: int = 0
    zimmer_voll: int = 0          # alle Betten belegt – das ist „belegt“ in der Zimmerübersicht
    zimmer_teilweise: int = 0     # z. B. Doppelzimmer mit einer Person
    zimmer_frei: int = 0
    zimmer_gesperrt: int = 0
    ueberbelegt: list[str] = field(default_factory=list)   # mehr Personen als Betten (Hinweis auf Lesefehler)


@dataclass
class Rohbefund:
    zeilen: int = 0
    nicht_erkannt: list[str] = field(default_factory=list)          # Zimmer-Zeilen, die das Muster nicht trifft
    zeitraum_unlesbar: list[str] = field(default_factory=list)      # Beispiele (nur die Datumszeile)
    status: Counter = field(default_factory=Counter)                # Status-Wort → Einträge gesamt
    status_am_tag: Counter = field(default_factory=Counter)         # Status-Wort → Einträge, die den Tag abdecken


def _ist_mieter(b) -> bool:
    return "miet" in f"{b.massnahme} {b.grund} {b.name}".lower()


def zaehlen(plan, tag: date) -> Zaehlung:
    """Belegung laut Gebäudeplan am Tag. Rein."""
    z = Zaehlung(tag)
    je: dict[str, list] = {}
    for b in plan.belegungen:
        if b.von <= tag <= b.bis:
            je.setdefault(b.zimmer, []).append(b)
    for pz in plan.zimmer:
        bs = je.get(pz.id, [])
        pers = [b for b in bs if b.art == "belegt"]
        n = len(pers)
        z.zimmer += 1
        z.betten += pz.betten
        z.personen += n
        z.mieter += sum(1 for b in pers if _ist_mieter(b))
        z.betten_belegt += min(n, pz.betten)
        if n > pz.betten:
            z.ueberbelegt.append(pz.id)
        if n and n >= pz.betten:
            z.zimmer_voll += 1
        elif n:
            z.zimmer_teilweise += 1
        elif any(b.art == "gesperrt" for b in bs):
            z.zimmer_gesperrt += 1
        else:
            z.zimmer_frei += 1
    return z


def _datum(t: str) -> date | None:
    try:
        tag, mon, jahr = (int(x) for x in t.split("."))
        return date(jahr + 2000 if jahr < 100 else jahr, mon, tag)
    except ValueError:
        return None


def status_wort(zeile: str) -> str:
    """„Belegt“, „Gesperrt“, „Reserviert“ … – das erste Wort, einheitlich geschrieben. Rein."""
    w = (zeile or "").strip().split(" ")[0].rstrip(".:,") if zeile else ""
    return w[:1].upper() + w[1:].lower() if w else "(ohne Status)"


def roh(zeilen: list[str], plan, tag: date, zeitraum_muster: re.Pattern | None = None) -> Rohbefund:
    """Rohzeilen gegen den übernommenen Plan prüfen. Rein."""
    from belegung import gebaeudeplan

    zr = zeitraum_muster or gebaeudeplan._ZEITRAUM
    ids = {z.id for z in plan.zimmer}
    r = Rohbefund(len(zeilen))
    for i, z in enumerate(zeilen):
        if _ZIMMERARTIG.match(z) and z not in ids and not re.search(r"haus|gebäude", z, re.I) \
                and z not in r.nicht_erkannt:
            r.nicht_erkannt.append(z)
            continue
        if _FREIGABE.search(z) or not _ZWEI_DATEN.search(z):
            continue
        m = zr.match(z)
        if not m:
            if len(r.zeitraum_unlesbar) < 200:
                r.zeitraum_unlesbar.append(z[:60])
            continue
        k = i + 1
        while k < len(zeilen) and _FREIGABE.search(zeilen[k]):
            k += 1
        w = status_wort(zeilen[k] if k < len(zeilen) else "")
        r.status[w] += 1
        von, bis = _datum(m.group(1)), _datum(m.group(2))
        if von and bis and von <= tag <= bis:
            r.status_am_tag[w] += 1
    return r


def erklaerung(z: Zaehlung, r: Rohbefund | None, rios: int | None = None) -> list[str]:
    """Sätze für die Anzeige – vom Wichtigsten zum Nebensächlichen. Rein."""
    s = []
    if rios:
        diff = rios - z.personen
        s.append(f"RIOS: {rios} · INNternat (Personen laut Gebäudeplan): {z.personen} · Unterschied: {diff:+d}.")
    s.append(f"„belegt“ in der Zimmerübersicht zählt Zimmer, in denen alle Betten belegt sind: {z.zimmer_voll}. "
             f"Personen laut Gebäudeplan am {z.tag:%d.%m.%Y}: {z.personen}"
             + (f" (davon {z.mieter} Mieter)" if z.mieter else "") + f" in {z.betten_belegt} von {z.betten} Betten.")
    if z.zimmer_teilweise:
        s.append(f"{z.zimmer_teilweise} Zimmer sind nur teilweise belegt (z. B. Doppelzimmer mit einer Person) – sie "
                 "stehen in der Zimmerübersicht unter „frei · mit 1 Bett“, nicht unter „belegt“.")
    if r is not None:
        andere = {w: n for w, n in r.status_am_tag.items() if w not in ("Belegt", "Frei", "Gesperrt", "Renoviert")}
        if andere:
            s.append("Einträge am Stichtag mit anderem Status als „Belegt“: "
                     + ", ".join(f"{w} {n}" for w, n in sorted(andere.items(), key=lambda x: -x[1]))
                     + " – sie zählen in INNternat nicht als Person (gelten als gesperrt). Zählt RIOS sie mit, ist das "
                       "der Unterschied – dann bitte kurz Bescheid geben.")
        if r.nicht_erkannt:
            s.append(f"{len(r.nicht_erkannt)} Zimmer im Plan wurden nicht erkannt (Zimmernummer anders aufgebaut), z. B. "
                     + ", ".join(f"„{x}“" for x in r.nicht_erkannt[:6])
                     + " – ihre Belegungen fehlen oder landen beim Zimmer davor.")
        if r.zeitraum_unlesbar:
            s.append(f"{len(r.zeitraum_unlesbar)} Zeiträume konnten nicht gelesen werden, z. B. „{r.zeitraum_unlesbar[0]}“ "
                     "– diese Einträge fehlen.")
    if z.ueberbelegt:
        s.append(f"{len(z.ueberbelegt)} Zimmer haben mehr Personen als Betten (z. B. {', '.join(z.ueberbelegt[:4])}) – "
                 "Hinweis auf ein nicht erkanntes Zimmer davor oder Bettenzahl im Plan falsch.")
    return s


# ---- mit Lesen ---------------------------------------------------------------------------------------------------------

def rohzeilen() -> tuple[list[str] | None, str]:
    """Zeilen der zuletzt übernommenen Quelle – (Zeilen, Beschreibung). ``None``, wenn sie nicht mehr da ist."""
    from belegung import gebaeudeplan, speicher

    plan, meta = gebaeudeplan.laden()
    q = (meta or {}).get("quelle") or {}
    pfad = q.get("pfad", "")
    if pfad == "Zwischenablage":
        d = speicher.lesen(f"{speicher.IMPORT_ORDNER}/gebaeudeplan_eingefuegt.json", {}) or {}
        varianten = []
        if d.get("html"):
            varianten.append(gebaeudeplan.zeilen_aus_html(d["html"]))
        if d.get("text"):
            varianten.append(gebaeudeplan.zeilen_aus_text(d["text"]))
        if not varianten:
            return None, "eingefügter Text nicht mehr vorhanden"
        beste = max(varianten, key=lambda zs: len(gebaeudeplan.parse_zeilen(zs).zimmer))
        return normalisieren(beste), "zuletzt eingefügter Text"
    if pfad:
        p = gebaeudeplan.eingangsordner() / pfad
        if p.is_file():
            try:
                return normalisieren(gebaeudeplan._zeilen_docx(p)[0]), p.name
            except Exception:                           # noqa: BLE001 – dann nur die Zählung
                return None, f"{p.name} nicht lesbar"
    return None, "Quelle nicht mehr vorhanden – für die Detailprüfung den Gebäudeplan neu einlesen"


def bericht(tag: date, rios: int | None = None) -> dict:
    from belegung import gebaeudeplan

    plan, meta = gebaeudeplan.laden()
    if plan is None:
        return {"fehlt": True}
    z = zaehlen(plan, tag)
    zeilen, quelle = rohzeilen()
    r = roh(zeilen, plan, tag) if zeilen else None
    return {"fehlt": False, "zaehlung": z, "roh": r, "quelle": quelle, "importiert": (meta or {}).get("importiert_am"),
            "saetze": erklaerung(z, r, rios)}


# ---- 4.7: Zeilen vereinheitlichen, bevor der Gebäudeplan gelesen wird -----------------------------------------------

_ZR_LOSE = re.compile(r"^\s*" + _DATUM + r"(?:\s+\d{1,2}:\d{2})?\s*(?:-|–|—|‒|bis)\s*" + _DATUM
                      + r"(?:\s+\d{1,2}:\d{2})?\s*(.*)$", re.I)


def _vier(d: str) -> str:
    t, m, j = d.split(".")
    return f"{int(t):02d}.{int(m):02d}.{int(j) + 2000 if len(j) == 2 else j}"


def normalisieren(zeilen: list[str]) -> list[str]:
    """Zeiträume einheitlich „TT.MM.JJJJ - TT.MM.JJJJ“ (Gedankenstrich, „bis“, zweistellige Jahre, Uhrzeiten);
    steht der Status in derselben Zeile („… 31.03.2027 Belegt“), kommt er in eine eigene Zeile. Rein."""
    erg = []
    for z in zeilen:
        m = _ZR_LOSE.match(z or "")
        if m and not _FREIGABE.search(z):
            erg.append(f"{_vier(m.group(1))} - {_vier(m.group(2))}")
            if m.group(3).strip():
                erg.append(m.group(3).strip())
        else:
            erg.append(z)
    return erg


# ---- 4.22.1: Vergleichszahl wie RIOS („Zimmerbelegung“) für die Auswertung ------------------------------------------

@dataclass
class RiosZahl:
    zimmer: int = 0
    belegt: int = 0               # Zimmer mit mindestens einer Person (so zählt RIOS „Zimmerbelegung“)
    personen: int = 0
    betten: int = 0
    betten_belegt: int = 0
    stand: str = ""               # Datum des Gebäudeplans
    fehlt: list[str] = field(default_factory=list)   # Standorte ohne Gebäudeplan

    @property
    def auslastung(self) -> float | None:
        return self.belegt / self.zimmer if self.zimmer else None


def rios_zahl(schluessel: str, tag: date) -> RiosZahl:
    """Zimmer, belegte Zimmer (≥ 1 Person) und Personen laut übernommenem Gebäudeplan am Tag – für einen Standort
    („BFW BP“) oder „Gesamt“. Liest den Gebäudeplan im Ordner des jeweiligen Standorts. Nie eine Ausnahme."""
    from belegung import gebaeudeplan, konfig

    from . import standort_kern as sk

    sts = [s for s in sk.STANDORTE.values() if schluessel in (konfig.GESAMT, s.schluessel)]
    erg = RiosZahl()
    staende = []
    for s in sts:
        vorher = getattr(sk._lokal, "ordner", None)
        sk._lokal.ordner = sk.ordner(s.kurz)
        try:
            plan, _meta = gebaeudeplan.laden()
        except Exception:                              # noqa: BLE001
            plan = None
        finally:
            sk._lokal.ordner = vorher
        if plan is None:
            erg.fehlt.append(s.name)
            continue
        z = zaehlen(plan, tag)
        erg.zimmer += z.zimmer
        erg.belegt += z.zimmer_voll + z.zimmer_teilweise
        erg.personen += z.personen
        erg.betten += z.betten
        erg.betten_belegt += z.betten_belegt
        if plan.stand:
            staende.append(plan.stand)
    if staende:
        erg.stand = f"{min(staende):%d.%m.%Y}"
    return erg

