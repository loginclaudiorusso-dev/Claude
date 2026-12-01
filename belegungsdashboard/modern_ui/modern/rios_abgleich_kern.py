"""1.83: RIOS-Abgleich – steht eine Person in RIOS (Gebäudeplan) in einem anderen Zimmer als in INNternat?

Warum eine eigene Prüfung: Das Hauptprogramm entscheidet bei einem Widerspruch still, welche Angabe gilt, und blendet
die andere aus –
* wer in INNternat als „eingezogen“ markiert wurde, nachdem der Gebäudeplan erstellt wurde, behält sein INNternat-
  Zimmer; die abweichende RIOS-Buchung verschwindet ohne Hinweis (der Zeitstempel mit Uhrzeit ist auch am selben Tag
  „neuer“ als das Datum des Gebäudeplans),
* nach „Planung stimmt“ gilt INNternat dauerhaft – auch gegen jeden späteren RIOS-Export,
* bei leicht anderer Schreibweise („Mueller“/„Müller“, zweiter Vorname, Tippfehler) erkennt es die Person nicht und
  zeigt sie zweimal (RIOS-Zimmer und INNternat-Zimmer),
* Umzüge und Zimmerwechsel in INNternat, die in RIOS noch fehlen.
Der Abgleich beim Hochladen listet solche Fälle zwar, aber verstreut („fehlt“ + „neu“) und nur einmal.

Hier wird nach jedem Hochladen und laufend verglichen: für jede Person, die laut RIOS heute oder später im Haus ist,
das Zimmer in RIOS mit dem Zimmer, das INNternat zeigt (eigene Planung, Umzüge, Entscheidungen) – Namen mit
Toleranz (``gleiche_person.aehnlich``: Umlaute, Schreibweise, zweiter Vorname). Jede Abweichung erscheint als Karte
im Cockpit und in einer Liste zum Klären:
* „RIOS stimmt“ – die eigene Planung wird auf das RIOS-Zimmer gesetzt (Rückgängig möglich),
* „INNternat stimmt“ – vermerkt „in RIOS ändern“ (Liste zum Abarbeiten/Kopieren); der Vermerk verschwindet von
  selbst, sobald ein neuer RIOS-Export das Zimmer zeigt,
* „Andere Person“ (nur bei ähnlichem Namen) – wird nicht wieder gemeldet.
Rein bis auf Lesen und Schreiben der Dateien.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

DATEI = "importe/modern_rios_abgleich.json"


def _sperre(fn):
    """Lesen, Prüfen und Speichern unter einer Schreibsperre (Mehrplatz) – wie ``kern.unter_sperre``."""
    import functools

    @functools.wraps(fn)
    def mit(*args, **kwargs):
        from . import netz_kern

        with netz_kern.sperre():
            return fn(*args, **kwargs)
    mit.unter_sperre = True
    return mit
TOLERANZ = timedelta(days=3)
GRUND_TEXT = {
    "eingezogen": "in INNternat als eingezogen markiert – RIOS-Buchung wird ausgeblendet",
    "planung": "früher „Planung stimmt“ gewählt – INNternat gilt gegen RIOS",
    "umzug": "Umzug/Zimmerwechsel in INNternat – in RIOS noch nicht",
    "name": "Name leicht anders geschrieben – Person steht zweimal im Plan",
    "rios_gilt": "INNternat zeigt das RIOS-Zimmer, die eigene Planung sagt etwas anderes",
    "geplant": "eigene Planung in anderem Zimmer",
}


@dataclass
class Abweichung:
    name: str                 # Name in INNternat
    rios_name: str
    person: str               # Schlüssel der eigenen Planung ("" = keine)
    rios_zimmer: str
    inn_zimmer: str
    von: date
    bis: date
    grund: str
    vermerkt: str = ""        # „in RIOS ändern“ vermerkt am (ISO)

    @property
    def kennung(self) -> str:
        return f"{self.person or self.name.lower()}|{self.rios_zimmer}|{self.inn_zimmer}"

    @property
    def grund_text(self) -> str:
        return GRUND_TEXT.get(self.grund, self.grund)

    def text(self, kurz=lambda z: z.removeprefix("GS-")) -> str:
        return f"{self.name}: RIOS {kurz(self.rios_zimmer)}, INNternat {kurz(self.inn_zimmer)}"


def laden() -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, {}) or {}
    return {"rios_aendern": dict(d.get("rios_aendern") or {}), "andere": list(d.get("andere") or [])}


def _speichern(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def _ueberschneidet(v1: date, b1: date, v2: date, b2: date) -> bool:
    return v1 <= b2 + TOLERANZ and v2 - TOLERANZ <= b1


def _personen(belegungen, heute: date) -> list:
    from belegung import zimmerplan as zp

    return [b for b in belegungen if b.art in ("belegt", "geplant") and b.bis >= heute and b.name
            and b.name != zp.PIVOT_NAME and not zp.name_fehlt(b.name)]


def vergleichen(stand, heute: date, rios=None, daten: dict | None = None) -> list[Abweichung]:
    """Alle Personen in RIOS (``rios``: Belegungen eines Gebäudeplans, sonst der übernommene) gegen INNternat."""
    from belegung import zimmerplan as zp

    from . import gleiche_person as gp

    if rios is None:
        rios = stand.plan.belegungen if getattr(stand, "plan", None) else []
    daten = daten if daten is not None else laden()
    zuw = {z["person"]: z for z in stand.zuweisungen}
    eigene = [b for b in _personen((b for bs in stand.lage.belegungen.values() for b in bs), heute)
              if (b.person and b.person in zuw) or b.umzug]
    gilt_rios = {a.person: a for a in getattr(stand.lage, "abgleich", []) or [] if a.art == "anders"}
    andere = set(daten["andere"])
    erg: dict[str, Abweichung] = {}
    beste: dict[int, tuple] = {}        # je eigener Belegung nur die am besten passende RIOS-Buchung
    for r in _personen(rios, heute):
        if r.art != "belegt":
            continue
        rw = gp.woerter(r.name)
        kandidaten = []
        for e in eigene:
            if not _ueberschneidet(r.von, r.bis, e.von, e.bis):
                continue
            ew = gp.woerter(e.name)
            genau = bool(rw and ew) and (rw <= ew or ew <= rw)
            if genau or gp.aehnlich(e.name, r.name)[0] > 0:
                kandidaten.append((e, genau))
        if not kandidaten or any(e.zimmer == r.zimmer for e, _g in kandidaten):
            continue                    # INNternat zeigt die Person im RIOS-Zimmer (oder kennt sie nicht selbst)
        e, genau = sorted(kandidaten, key=lambda x: (not x[1], abs((x[0].von - r.von).days)))[0]
        guete = (not genau, abs((e.von - r.von).days) + abs((e.bis - r.bis).days))
        bisher = beste.get(id(e))
        if bisher is not None and bisher[0] <= guete:
            continue                    # namensgleiche zweite Person in RIOS – die besser passende zählt
        if bisher is not None:
            erg.pop(bisher[1], None)
        z = zuw.get(e.person, {})
        if not genau:
            grund = "name"
        elif e.umzug:
            grund = "umzug"
        elif z.get("vorrang") == "planung":
            grund = "planung"
        elif z.get("status") == "belegt":
            grund = "eingezogen"
        else:
            grund = "geplant"
        a = Abweichung(zp.anzeige_name(e.name), r.name, e.person or "", r.zimmer, e.zimmer, max(r.von, e.von),
                       min(r.bis, e.bis) if min(r.bis, e.bis) >= max(r.von, e.von) else e.bis, grund)
        if grund == "name" and a.kennung in andere:
            continue
        erg.setdefault(a.kennung, a)
        beste[id(e)] = (guete, a.kennung)
    # Planung, die RIOS still überschrieben hat („strittig“) – INNternat zeigt RIOS, eigene Planung anders
    for person, ab in gilt_rios.items():
        z = zuw.get(person)
        if z is None or z.get("vorrang") == "plan" or date.fromisoformat(z["bis"]) < heute:
            continue
        a = Abweichung(zp.anzeige_name(ab.name), ab.name, person, ab.gebucht, ab.geplant, date.fromisoformat(z["von"]),
                       date.fromisoformat(z["bis"]), "rios_gilt")
        erg.setdefault(a.kennung, a)
    vermerk = daten["rios_aendern"]
    for a in erg.values():
        a.vermerkt = vermerk.get(a.kennung, "")
    return sorted(erg.values(), key=lambda a: (bool(a.vermerkt), a.von, a.name))


def offen(stand, heute: date) -> list[Abweichung]:
    """Abweichungen ohne Vermerk „in RIOS ändern“ – für die Cockpit-Karte."""
    try:
        return [a for a in vergleichen(stand, heute) if not a.vermerkt]
    except Exception:                                   # noqa: BLE001 – Zusatzprüfung, nie ein Absturz
        return []


def _finden(kennung: str, heute: date) -> Abweichung:
    from belegung import zimmerplan as zp

    a = next((x for x in vergleichen(zp.laden(), heute) if x.kennung == kennung), None)
    if a is None:
        raise ValueError("Diese Abweichung gibt es nicht mehr – bitte neu laden.")
    return a


@_sperre
def rios_stimmt(kennung: str, heute: date) -> str:
    """Die eigene Planung der Person auf das RIOS-Zimmer setzen (RIOS gilt)."""
    from belegung import protokoll, speicher
    from belegung import zimmerplan as zp

    from .kern import _schritt

    a = _finden(kennung, heute)
    if not a.person:
        raise ValueError("Für diese Person gibt es keine eigene Planung – bitte den Umzug in der Zimmerkarte zurücknehmen.")

    def aktion():
        alle = zp.zuweisungen_laden()
        for z in alle:
            if z["person"] == a.person:
                z["zimmer"], z["vorrang"] = a.rios_zimmer, "plan"
        speicher.schreiben(zp.ZUWEISUNGEN, {"zuweisungen": alle})
        d = laden()
        d["rios_aendern"].pop(a.kennung, None)
        _speichern(d)
        protokoll.eintragen([{"aktion": "RIOS-Abgleich: RIOS stimmt", "name": a.name, "person": a.person,
                              "alt": a.inn_zimmer, "neu": a.rios_zimmer, "von": a.von.isoformat(), "quelle": "RIOS-Abgleich"}])

    _schritt(f"{a.name}: Zimmer laut RIOS", aktion, [zp.ZUWEISUNGEN, DATEI])
    return f"{a.name}: jetzt {a.rios_zimmer.removeprefix('GS-')} wie in RIOS"


@_sperre
def innternat_stimmt(kennung: str, heute: date) -> str:
    """INNternat stimmt – vermerken „in RIOS ändern“ (und die eigene Planung gilt auch gegen RIOS)."""
    from belegung import speicher
    from belegung import zimmerplan as zp

    from .kern import _schritt

    a = _finden(kennung, heute)

    def aktion():
        if a.person:
            alle = zp.zuweisungen_laden()
            for z in alle:
                if z["person"] == a.person:
                    z["vorrang"] = "planung"
            speicher.schreiben(zp.ZUWEISUNGEN, {"zuweisungen": alle})
        d = laden()
        d["rios_aendern"][a.kennung] = datetime.now().isoformat(timespec="seconds")
        _speichern(d)

    _schritt(f"{a.name}: in RIOS ändern", aktion, [zp.ZUWEISUNGEN, DATEI])
    return f"{a.name}: vermerkt – in RIOS auf {a.inn_zimmer.removeprefix('GS-')} ändern"


@_sperre
def andere_person(kennung: str, heute: date) -> str:
    from .kern import _schritt

    a = _finden(kennung, heute)
    if a.grund != "name":
        raise ValueError("Nur bei ähnlichem Namen möglich.")

    def aktion():
        d = laden()
        d["andere"] = sorted(set(d["andere"]) | {a.kennung})
        _speichern(d)

    _schritt(f"{a.name} ≠ {a.rios_name}", aktion, [DATEI])
    return f"{a.name} und {a.rios_name} sind verschiedene Personen – wird nicht wieder gemeldet"


def aufraeumen(stand, heute: date) -> int:
    """Vermerke „in RIOS ändern“, die sich erledigt haben (RIOS zeigt jetzt das Zimmer), entfernen."""
    d = laden()
    if not d["rios_aendern"]:
        return 0
    jetzt = {a.kennung for a in vergleichen(stand, heute, daten={"rios_aendern": {}, "andere": d["andere"]})}
    weg = [k for k in d["rios_aendern"] if k not in jetzt]
    if weg:
        for k in weg:
            d["rios_aendern"].pop(k, None)
        _speichern(d)
    return len(weg)


def kopiertext(abw: list[Abweichung]) -> str:
    """Liste „in RIOS ändern“ zum Einfügen in eine Mail oder ins Belegungssystem."""
    zeilen = ["Name\tRIOS jetzt\tsoll (INNternat)\tvon\tbis"]
    for a in abw:
        zeilen.append(f"{a.name}\t{a.rios_zimmer.removeprefix('GS-')}\t{a.inn_zimmer.removeprefix('GS-')}\t"
                      f"{a.von:%d.%m.%Y}\t{a.bis:%d.%m.%Y}")
    return "\n".join(zeilen)

