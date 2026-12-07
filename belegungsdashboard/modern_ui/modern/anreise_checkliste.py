"""2.5: Checkliste für Anreisen – was vor der Zimmerübergabe erledigt sein muss, zum Abhaken, mit Erinnerung.

* Punkte hängen an der Art der Anreise (Gruppe aus der Anreiseplanung: Reha, Vorbereitung, ASS, EMR, UWT, Gast,
  Mieter) und am Standort (z. B. „Schlüssel an der Pforte“ nur in Goslar).
* Pflichtpunkte (``pflicht``) erinnern: am Vortag der Anreise als Hinweis, am Anreisetag rot – bis sie erledigt sind.
* Gäste: „Zimmerabnahme“ mit Teilpunkten – erledigt erst, wenn jeder Teilpunkt abgehakt ist (wer/wann).
* „Zimmer ohne offenen Defekt“ prüft INNternat selbst (Defekte Zimmer) – kein Haken nötig.
* Je Haken: wann und wer. Ein Punkt kann „nicht nötig“ sein (zählt als erledigt). Rückgängig wie überall.
* Gespeichert je Standort in ``importe/modern_anreise_checkliste.json``; Schlüssel = Person + Anreisetag.
Rein bis auf Lesen und Schreiben.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

DATEI = "importe/modern_anreise_checkliste.json"
VORSCHAU_TAGE = 7                      # so weit voraus zeigt die Checkliste Anreisen

# Art der Anreise ← Gruppe der Anreiseplanung
ARTEN = {"Reha": "Reha", "RVT": "Reha", "RVL": "Reha", "ASS": "EMR/Assessment", "EMR": "EMR/Assessment",
         "UWT": "UWT", "Gast": "Gast", "Mieter": "Mieter"}

ABNAHME = [("bett", "Bett frisch bezogen"), ("bad", "Bad und WC sauber"), ("dusche", "Dusche ohne Haare und Kalk"),
           ("boden", "Boden gesaugt und gewischt"), ("muell", "Mülleimer leer"),
           ("kuehlschrank", "Kühlschrank leer und sauber (falls vorhanden)"), ("fenster", "Fenster und Spiegel sauber"),
           ("lueften", "Zimmer gelüftet"), ("fundsachen", "Keine Fundsachen vom Vorgänger"),
           ("technik", "Licht und Heizung funktionieren")]


@dataclass(frozen=True)
class Vorlage:
    id: str
    text: str
    pflicht: bool = True
    arten: tuple = ()                  # leer = alle Arten
    standort: str = ""                 # leer = alle Standorte
    auto: bool = False                 # prüft INNternat selbst
    teile: tuple = ()                  # Teilpunkte (Zimmerabnahme)


VORLAGEN = (
    Vorlage("zimmer", "Zimmer zugeteilt und im Belegungssystem eingetragen"),
    Vorlage("defekt", "Zimmer ohne offenen Defekt", auto=True),
    Vorlage("bereit", "Zimmer gereinigt, Bettwäsche und Handtücher bereit"),
    Vorlage("abnahme", "Zimmerabnahme durch den Internatsdienst", arten=("Gast",), teile=tuple(ABNAHME)),
    Vorlage("stammblatt", "Stammblätter ausgedruckt", arten=("UWT",)),
    Vorlage("pforte", "Schlüssel an der Pforte hinterlegt", standort="GS"),
    Vorlage("besonderes", "Besonderheiten geklärt (Allergie, Barrierefreiheit, Hilfsmittel)", pflicht=False),
    Vorlage("kosten", "Kostenübernahme bzw. Rechnungsadresse liegt vor", pflicht=False, arten=("UWT",)),
    Vorlage("anreisezeit", "Anreisezeit bekannt – bei später Anreise Schlüsselübergabe geregelt", pflicht=False,
            arten=("Gast",)),
    Vorlage("rechnung", "Rechnungsdaten und Zahlungsart geklärt", pflicht=False, arten=("Gast",)),
    Vorlage("unterlagen", "Begrüßungsunterlagen im Zimmer (Hausordnung, WLAN, Notfallnummer)", pflicht=False),
)


@dataclass
class Punkt:
    id: str
    text: str
    pflicht: bool
    am: str = ""                       # ISO-Zeit, leer = offen
    wer: str = ""
    entfaellt: bool = False
    auto: bool = False
    hinweis: str = ""                  # z. B. Mangel im Zimmer, „4 von 10 geprüft“
    teile: list = field(default_factory=list)      # [(id, text, am, wer)]
    vorbehalt: list = field(default_factory=list)  # 3.2: freigegeben, obwohl diese Teilpunkte nicht abgehakt waren

    @property
    def erledigt(self) -> bool:
        return bool(self.am) or self.entfaellt


@dataclass
class Eintrag:
    schluessel: str                    # Person|Anreise
    person: str
    name: str
    art: str
    anreise: date
    zimmer: str                        # Zimmer-ID ("" = noch keins)
    punkte: list

    @property
    def pflicht_offen(self) -> list:
        return [p for p in self.punkte if p.pflicht and not p.erledigt]

    @property
    def stand(self) -> tuple[int, int]:
        return sum(p.erledigt for p in self.punkte), len(self.punkte)


def art_von(gruppe: str) -> str:
    return ARTEN.get(gruppe or "", "Reha")


def vorlagen_fuer(art: str, standort: str) -> list[Vorlage]:
    return [v for v in VORLAGEN if (not v.arten or art in v.arten) and (not v.standort or v.standort == standort)]


def schluessel(person: str, anreise: date) -> str:
    return f"{person}|{anreise.isoformat()}"


def laden() -> dict:
    from belegung import speicher

    d = speicher.lesen(DATEI, {})
    return d if isinstance(d, dict) else {}


def _speichern(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def punkte(art: str, standort: str, eintrag: dict | None, zimmer: str = "", mangel: str = "") -> list[Punkt]:
    """Punkte einer Anreise mit ihren Haken. ``mangel``: offener Mangel im Zimmer (Text, "" = keiner)."""
    haken = (eintrag or {}).get("haken", {}) if isinstance(eintrag, dict) else {}
    erg = []
    for v in vorlagen_fuer(art, standort):
        h = haken.get(v.id) or {}
        p = Punkt(v.id, v.text, v.pflicht, h.get("am", ""), h.get("wer", ""), bool(h.get("entfaellt")), v.auto)
        if v.auto:                                      # „ohne Defekt“: prüft INNternat selbst
            if not zimmer:
                p.hinweis = "erst nach der Zuteilung prüfbar"
            elif mangel:
                p.hinweis = f"offen: {mangel}"
            else:
                p.am, p.wer, p.hinweis = "auto", "INNternat", "kein offener Defekt gemeldet"
            if p.entfaellt:
                p.hinweis = "als nicht nötig markiert"
        if v.teile:
            th = haken.get(f"{v.id}:teile") or {}
            p.teile = [(tid, t, (th.get(tid) or {}).get("am", ""), (th.get(tid) or {}).get("wer", "")) for tid, t in v.teile]
            n = sum(1 for x in p.teile if x[2])
            if not p.entfaellt:
                if n == len(p.teile):
                    letzte = max(p.teile, key=lambda x: x[2])
                    p.am, p.wer = letzte[2], letzte[3]
                    p.hinweis = f"{n} von {len(p.teile)} geprüft"
                elif h.get("freigabe") and h.get("am"):   # 3.2: trotzdem freigegeben – offene Punkte bleiben sichtbar
                    p.vorbehalt = [t for _i, t, am_, _w in p.teile if not am_]
                    p.hinweis = (f"freigegeben – {len(p.vorbehalt)} "
                                 f"{'Punkt' if len(p.vorbehalt) == 1 else 'Punkte'} nicht abgehakt")
                else:
                    p.am, p.wer = "", ""
                    p.hinweis = f"{n} von {len(p.teile)} geprüft"
        erg.append(p)
    return erg


def eintraege(bedarf, zugewiesen, heute: date, standort: str, daten: dict | None = None,
              maengel: dict | None = None, tage: int = VORSCHAU_TAGE) -> list[Eintrag]:
    """Anreisen von heute bis ``tage`` voraus mit ihren Punkten. ``bedarf``: Personen der Anreiseplanung
    (schluessel, name, gruppe, von); ``zugewiesen(person)`` → Zimmer-ID oder ""; ``maengel``: Zimmer-ID → Text."""
    daten = laden() if daten is None else daten
    maengel = maengel or {}
    erg = []
    for b in bedarf:
        if not (heute <= b.von <= heute + timedelta(days=tage)):
            continue
        art = art_von(b.gruppe)
        z = zugewiesen(b.schluessel) or ""
        k = schluessel(b.schluessel, b.von)
        erg.append(Eintrag(k, b.schluessel, b.name, art, b.von, z, punkte(art, standort, daten.get(k), z, maengel.get(z, ""))))
    erg.sort(key=lambda e: (e.anreise, e.art, e.name))
    return erg


def aus_stand(stand, heute: date, daten: dict | None = None, tage: int = VORSCHAU_TAGE) -> list[Eintrag]:
    """Einträge aus dem Planstand (Anreiseplanung, Zuteilungen, Defekte) für den aktiven Standort."""
    from . import standort_kern
    from .kern import _maengel_text

    try:
        ort = standort_kern.aktiv().kurz
    except Exception:                              # noqa: BLE001
        ort = ""

    def zimmer(p: str) -> str:
        z = stand.zugewiesen(p)
        return (z or {}).get("zimmer", "") if isinstance(z, dict) else ""
    return eintraege(stand.bedarf, zimmer, heute, ort, daten, _maengel_text(), tage)


def faellig(es: list[Eintrag], heute: date) -> tuple[list[Eintrag], list[Eintrag]]:
    """(heute mit offenen Pflichtpunkten, morgen mit offenen Pflichtpunkten) – für die Erinnerung."""
    heute_ = [e for e in es if e.anreise == heute and e.pflicht_offen]
    morgen = [e for e in es if e.anreise == heute + timedelta(days=1) and e.pflicht_offen]
    return heute_, morgen


WICHTIG = ("stammblatt",)                    # steht in der normalen Erinnerung immer vorn (Titel und Text)
GAST_DRINGEND = "abnahme"                    # 2.6: Zimmerabnahme der Gäste – eigene, immer dringende Meldung


def _offen(e: Eintrag, ohne: tuple = ()) -> list:
    return [p for p in e.pflicht_offen if p.id not in ohne]


def gaeste_offen(es: list[Eintrag]) -> list[Eintrag]:
    """Anreisen, deren Gästezimmer noch nicht vollständig abgenommen ist. Rein."""
    return [e for e in es if any(p.id == GAST_DRINGEND for p in e.pflicht_offen)]


def gaeste_titel(es: list[Eintrag], heute: date) -> str:
    """„Gästezimmer abnehmen: 1 heute, 2 morgen“. Rein."""
    n0 = sum(1 for e in es if e.anreise == heute)
    n1 = len(es) - n0
    teile = ([f"{n0} heute"] if n0 else []) + ([f"{n1} morgen"] if n1 else [])
    return "Gästezimmer abnehmen: " + ", ".join(teile)


def gaeste_text(es: list[Eintrag], heute: date, kurz=lambda z: z) -> str:
    """„Pia Gastmann (morgen, 2-101): 4 von 10 geprüft; …“. Rein."""
    teile = []
    for e in sorted(es, key=lambda x: (x.anreise, x.name))[:3]:
        p = next(x for x in e.punkte if x.id == GAST_DRINGEND)
        wo = "heute" if e.anreise == heute else "morgen"
        teile.append(f"{e.name} ({wo}, {kurz(e.zimmer) if e.zimmer else 'noch kein Zimmer'}): {p.hinweis}")
    return "; ".join(teile) + (" …" if len(es) > 3 else "") + " – Internatsdienst: jeden Punkt im Zimmer prüfen"


def erinnerung_titel(es: list[Eintrag], wann: str, ohne: tuple = (GAST_DRINGEND,)) -> str:
    """Titel der normalen Meldung (ohne Gäste-Abnahme) – Stammblätter (UWT) zuerst. Rein."""
    es = [e for e in es if _offen(e, ohne)]
    sb = sum(1 for e in es if any(p.id == "stammblatt" for p in _offen(e, ohne)))
    if sb:
        return f"Stammblätter für {sb} UWT-Anreise{'n' if sb > 1 else ''} {wann} noch nicht ausgedruckt"
    return f"Checkliste: {len(es)} Anreise{'n' if len(es) > 1 else ''} {wann} – noch nicht alles erledigt"


def erinnerung_text(es: list[Eintrag], ohne: tuple = (GAST_DRINGEND,)) -> str:
    """„1× Stammblätter ausgedruckt (UWT); 3× Schlüssel …“ – je offenem Pflichtpunkt die Anzahl. Rein."""
    zaehler: dict[tuple[str, str], int] = {}
    for e in es:
        for p in _offen(e, ohne):
            k = (e.art if any(v.id == p.id and v.arten for v in VORLAGEN) else "", p.text)
            zaehler[k] = zaehler.get(k, 0) + 1
    rang = {v.text: i for i, v in enumerate(VORLAGEN) if v.id in WICHTIG}
    teile = [f"{n}× {text}" + (f" ({art})" if art else "")
             for (art, text), n in sorted(zaehler.items(), key=lambda kv: (rang.get(kv[0][1], 99), -kv[1], kv[0][1]))]
    return "; ".join(teile[:3]) + (" …" if len(teile) > 3 else "")


def uebrige_offen(es: list[Eintrag]) -> list[Eintrag]:
    """Anreisen mit offenen Pflichtpunkten außer der Gäste-Abnahme. Rein."""
    return [e for e in es if _offen(e, (GAST_DRINGEND,))]


def _wer() -> str:
    try:
        from . import netz_kern

        return netz_kern.wer()
    except Exception:                              # noqa: BLE001
        return ""


def _jetzt() -> str:
    return datetime.now().isoformat(timespec="minutes")


def setzen(k: str, pid: str, an: bool, entfaellt: bool = False, name: str = "") -> str:
    """Haken setzen/entfernen; ``entfaellt``: „nicht nötig“ (zählt als erledigt)."""
    from .kern import _schritt

    def tun():
        d = laden()
        h = d.setdefault(k, {}).setdefault("haken", {})
        if an:
            h[pid] = {"am": _jetzt(), "wer": _wer()} | ({"entfaellt": True} if entfaellt else {})
        else:
            h.pop(pid, None)
        _speichern(d)
    _schritt(f"Checkliste {name or k}", tun, [DATEI])
    return (f"{name}: " if name else "") + (("nicht nötig" if entfaellt else "abgehakt") if an else "wieder offen")


def teil_setzen(k: str, pid: str, tid: str, an: bool, name: str = "") -> str:
    """Teilpunkt der Zimmerabnahme abhaken bzw. wieder öffnen."""
    from .kern import _schritt

    def tun():
        d = laden()
        th = d.setdefault(k, {}).setdefault("haken", {}).setdefault(f"{pid}:teile", {})
        if an:
            th[tid] = {"am": _jetzt(), "wer": _wer()}
        else:
            th.pop(tid, None)
        _speichern(d)
    _schritt(f"Zimmerabnahme {name or k}", tun, [DATEI])
    return (f"{name}: " if name else "") + ("abgehakt" if an else "wieder offen")


def freigeben(k: str, pid: str, offen: list, name: str = "") -> str:
    """3.2: Zimmerabnahme abschließen, auch wenn nicht alle Teilpunkte abgehakt sind. Die Liste ist eine Hilfe zur
    Selbstkontrolle – das Zimmer wird freigegeben, festgehalten werden Zeit, Person und die offenen Punkte."""
    from .kern import _schritt

    def tun():
        d = laden()
        d.setdefault(k, {}).setdefault("haken", {})[pid] = {"am": _jetzt(), "wer": _wer(), "freigabe": True,
                                                            "offen": list(offen)}
        _speichern(d)
    _schritt(f"Zimmerabnahme {name or k}", tun, [DATEI])
    return (f"{name}: " if name else "") + ("freigegeben" if not offen else
                                            f"freigegeben – {len(offen)} nicht abgehakt")


def aufraeumen(heute: date, tage: int = 90) -> int:
    """Einträge, deren Anreise länger als ``tage`` zurückliegt, entfernen (Datei bleibt klein). Ohne Rückgängig."""
    d = laden()
    grenze = (heute - timedelta(days=tage)).isoformat()
    weg = [k for k in d if k.rsplit("|", 1)[-1] < grenze]
    for k in weg:
        d.pop(k, None)
    if weg:
        _speichern(d)
    return len(weg)
