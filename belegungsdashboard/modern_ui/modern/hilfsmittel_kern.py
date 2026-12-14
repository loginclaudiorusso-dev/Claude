"""Hilfsmittelverwaltung – eigenständiges Programm im Programm (1.89, 1.92). Rein bis auf Lesen/Schreiben.

Hilfsmittel betreffen mehr als das Internat (auch Pendler, Mitarbeitende, Gäste) – deshalb ein eigener Arbeitsbereich,
der über „Programme“ geöffnet wird. Gespeichert je Standort in ``importe/modern_hilfsmittel.json``.

* **Geräte:** jedes Hilfsmittel einzeln mit Inventarnummer (HM-0001 …), Art, Bezeichnung/Modell, Lagerort,
  nächster Prüfung (z. B. jährliche Sichtprüfung, Elektroprüfung beim Pflegebett) und Zustand:
  ``verfuegbar`` · ``aufbereitung`` (nach Rückgabe reinigen/desinfizieren) · ``defekt`` · ``ausgesondert``.
  „ausgegeben“ ergibt sich aus einer offenen Ausgabe – es wird nicht doppelt gespeichert.
* **Ausgaben:** an wen (Gruppe Internat, Pendler, Mitarbeitende, Gäste/Extern), welches Gerät, Zimmer, seit wann, zurück
  bis. Rückgabe mit Zustand (Standard: zur Aufbereitung). Nach dem „zurück bis“ nicht zurück = überfällig.
* **Bedarf:** aus der Anreiseliste (Bemerkung nennt ein Hilfsmittel) und **Reservierungen** von Hand (auch ohne
  Internat, z. B. Pendler ab Montag).
* Bis 1.91 gab es nur Stückzahlen je Art (``bestand``) – sie werden beim Laden in einzelne Geräte umgewandelt.
"""

from __future__ import annotations

import csv
import io
import re
import uuid
from dataclasses import asdict, dataclass, fields
from datetime import date, timedelta
from html import escape

DATEI = "importe/modern_hilfsmittel.json"
ARTEN = ["Duschhocker", "Duschstuhl", "Rollator", "Rollstuhl", "Unterarmgehstützen", "Toilettensitzerhöhung",
         "Pflegebett", "Sonstiges"]
_ART_MUSTER = [("Duschhocker", r"duschhocker"), ("Duschstuhl", r"duschstuhl"), ("Rollator", r"rollator"),
               ("Rollstuhl", r"rollstuhl"), ("Unterarmgehstützen", r"unterarmgehst|krücken|gehhilfe"),
               ("Toilettensitzerhöhung", r"toilettensitzerh"), ("Pflegebett", r"pflegebett")]
ZUSTAENDE = {"verfuegbar": "verfügbar", "ausgegeben": "ausgegeben", "aufbereitung": "in Aufbereitung",
             "defekt": "defekt", "ausgesondert": "ausgesondert"}
GRUPPEN = ["Internat", "Pendler", "Mitarbeitende", "Gäste/Extern", "Kurs (Arbeitsplatz)"]   # 3.4: Arbeitsplatz im Kurs
KURS = "Kurs (Arbeitsplatz)"
PRUEF_VORLAUF = 30          # Tage: Prüfung „bald fällig“


def arten_aus(text: str) -> list[str]:
    """Welche Hilfsmittel-Arten in einer Bemerkung stehen (in fester Reihenfolge)."""
    t = (text or "").lower()
    return [a for a, m in _ART_MUSTER if re.search(m, t)]


def _iso(d: date | None) -> str:
    return d.isoformat() if d else ""


def _datum(s: str) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


@dataclass
class Geraet:
    id: str
    nr: str
    art: str
    bezeichnung: str = ""
    ort: str = ""             # Lagerort
    haus: str = ""            # 3.4: Standort (Arbeitsplatz-Hilfsmittel in Schulungsräumen)
    raum: str = ""
    liste: str = ""           # 3.8: Wiedererkennung in der Inventarliste (ohne Inventarnummer)
    liste_benutzer: str = ""  # 3.8: Benutzer/Zustand laut letztem Abgleich – geändert wird nur bei Änderung der Liste
    liste_zustand: str = ""
    aus_liste: bool = False
    inv_alt: str = ""         # 4.3: alte Inventarnummer (beim Erfassen per Handy angegeben)
    zustand: str = "verfuegbar"
    pruef_bis: str = ""       # ISO: nächste Prüfung
    notiz: str = ""
    angelegt: str = ""

    @property
    def im_dienst(self) -> bool:
        return self.zustand != "ausgesondert"

    def pruefung_faellig(self, heute: date, vorlauf: int = PRUEF_VORLAUF) -> bool:
        d = _datum(self.pruef_bis)
        return self.im_dienst and d is not None and d <= heute + timedelta(days=vorlauf)


@dataclass
class Ausgabe:
    id: str
    art: str
    name: str
    zimmer: str = ""
    aus: str = ""            # ISO
    bis: str = ""            # ISO: zurück bis (z. B. Abreise)
    zurueck: str = ""        # ISO, leer = noch draußen
    notiz: str = ""
    geraet: str = ""         # Geräte-ID (leer: ohne Gerät aus dem Bestand)
    gruppe: str = "Internat"
    rueck_zustand: str = ""
    anfrage: str = ""        # Reservierung, aus der die Ausgabe entstand
    tn: str = ""             # 4.0: TN-Nummer laut Teilnehmerliste (Pivot)
    name_geprueft: str = ""  # 4.0: "" | "tn" (mit der Teilnehmerliste abgeglichen) | "kein_tn" (z. B. Mitarbeitende)
    bis_quelle: str = ""     # 4.6: "" (von Hand/Anreiseliste) | "massnahme" (Cubes, wird mitgezogen) | "mail" (Abbruch)
    ende_gemeldet: str = ""  # 4.6: „bald:2026-12-18“ / „beendet:…“ – Glocke/Windows-Meldung schon gezeigt

    @property
    def offen(self) -> bool:
        return not self.zurueck

    def ueberfaellig(self, heute: date) -> bool:
        d = _datum(self.bis)
        return self.offen and d is not None and d < heute


@dataclass
class Anfrage:
    """Reservierung/Bedarf von Hand – auch für Personen außerhalb des Internats."""
    id: str
    art: str
    name: str
    ab: str                  # ISO
    bis: str = ""
    gruppe: str = "Pendler"
    zimmer: str = ""
    notiz: str = ""
    erledigt: str = ""       # ISO, leer = offen

    @property
    def offen(self) -> bool:
        return not self.erledigt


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


def _aus_dict(cls, x: dict):
    return cls(**{f.name: x[f.name] for f in fields(cls) if f.name in x})


# ---- Ablage ---------------------------------------------------------------------------------------------------------

def praefix() -> str:
    """4.4: Nummernkreis je Standort – Goslar „HM-“ (wie bisher, gedruckte Etiketten bleiben gültig), sonst
    „HM-BP-“ bzw. „HM-WE-“. So ist jede Nummer über alle Standorte eindeutig (Etiketten, Formulare, Listen)."""
    try:
        from .standort_kern import aktiv

        k = aktiv().kurz
    except Exception:                                   # noqa: BLE001 – ohne Standortwahl: Goslar
        k = "GS"
    return "HM-" if k == "GS" else f"HM-{k}-"


def _nr(n: int) -> str:
    return f"{praefix()}{n:04d}"


def _naechste_nr(d: dict) -> int:
    muster = re.compile(re.escape(praefix()) + r"(\d+)")
    zahlen = [int(m.group(1)) for g in d["geraete"] if (m := muster.fullmatch(g.get("nr", "")))]
    return max(zahlen, default=0) + 1


def _umwandeln(d: dict) -> None:
    """Bis 1.91: Stückzahl je Art → einzelne Geräte (einmalig)."""
    if d["geraete"] or not d["bestand"]:
        return
    n = 1
    for art, anzahl in d["bestand"].items():
        for _ in range(max(0, int(anzahl or 0))):
            d["geraete"].append(asdict(Geraet(uuid.uuid4().hex[:10], _nr(n), art, notiz="aus dem Bestand übernommen")))
            n += 1
    d["bestand"] = {}


def laden() -> dict:
    from belegung import speicher

    roh = speicher.lesen(DATEI, {}) or {}
    d = {"bestand": {str(k): int(v or 0) for k, v in (roh.get("bestand") or {}).items()},
         "geraete": [x for x in (roh.get("geraete") or []) if isinstance(x, dict)],
         "ausgaben": [x for x in (roh.get("ausgaben") or []) if isinstance(x, dict)],
         "anfragen": [x for x in (roh.get("anfragen") or []) if isinstance(x, dict)],
         "namen": {str(k): str(v) for k, v in (roh.get("namen") or {}).items() if v},   # 2.1: Rohname → einheitliche Art
         "handy": dict(roh.get("handy") or {}),                                       # 3.4: Formular-Link, Geheimwert
         "buchungen": [x for x in (roh.get("buchungen") or []) if isinstance(x, dict)]}  # 3.4: Handy-Buchungen
    _umwandeln(d)
    return d


def _speichern(d: dict) -> None:
    from belegung import speicher

    speicher.schreiben(DATEI, d)


def _schritt(titel: str, aktion) -> None:
    from .kern import _schritt as schritt

    schritt(titel, aktion, [DATEI])


# ---- Lesen ----------------------------------------------------------------------------------------------------------

def geraete(d: dict | None = None) -> list[Geraet]:
    d = laden() if d is None else d
    return [_aus_dict(Geraet, x) for x in d["geraete"]]


def ausgaben(d: dict | None = None) -> list[Ausgabe]:
    d = laden() if d is None else d
    return [_aus_dict(Ausgabe, x) for x in d["ausgaben"]]


def anfragen(d: dict | None = None) -> list[Anfrage]:
    d = laden() if d is None else d
    return [_aus_dict(Anfrage, x) for x in d["anfragen"]]


def status(g: Geraet, offen_je_geraet: dict) -> str:
    """Zustand zum Anzeigen: „ausgegeben“, wenn eine offene Ausgabe auf das Gerät zeigt."""
    return "ausgegeben" if g.id in offen_je_geraet and g.zustand != "ausgesondert" else g.zustand


def offen_je_geraet(d: dict | None = None) -> dict[str, Ausgabe]:
    return {a.geraet: a for a in ausgaben(d) if a.offen and a.geraet}


def frei(d: dict, art: str) -> list[Geraet]:
    """Verfügbare Geräte einer Art (nicht ausgegeben, nicht in Aufbereitung/defekt) – niedrigste Nummer zuerst."""
    o = offen_je_geraet(d)
    return sorted((g for g in geraete(d) if g.art == art and status(g, o) == "verfuegbar"), key=lambda g: g.nr)


def verfuegbar(d: dict | None = None) -> dict[str, tuple[int, int, int]]:
    """Je Art (Bestand, ausgegeben, verfügbar). Bestand = Geräte im Dienst; ausgegeben = offene Ausgaben (auch ohne
    Gerät aus dem Bestand); verfügbar = Bestand − ausgegeben − in Aufbereitung − defekt (kann negativ werden)."""
    d = laden() if d is None else d
    gs = [g for g in geraete(d) if g.im_dienst]
    offen = [a for a in ausgaben(d) if a.offen]
    erg = {}
    arten = list(dict.fromkeys(ARTEN + [g.art for g in gs] + [a.art for a in offen]))
    for art in arten:
        b = sum(1 for g in gs if g.art == art)
        aus = sum(1 for a in offen if a.art == art)
        weg = sum(1 for g in gs if g.art == art and g.zustand in ("aufbereitung", "defekt")
                  and not any(a.geraet == g.id for a in offen))
        erg[art] = (b, aus, b - aus - weg)
    return erg


def ueberfaellig(heute: date, d: dict | None = None) -> list[Ausgabe]:
    return [a for a in ausgaben(d) if a.ueberfaellig(heute)]


def pruefung_faellig(heute: date, d: dict | None = None, vorlauf: int = PRUEF_VORLAUF) -> list[Geraet]:
    return sorted((g for g in geraete(d) if g.pruefung_faellig(heute, vorlauf)), key=lambda g: g.pruef_bis)


def historie(gid: str, d: dict | None = None) -> list[Ausgabe]:
    return sorted((a for a in ausgaben(d) if a.geraet == gid), key=lambda a: a.aus, reverse=True)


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


def bedarf(stand, heute: date, tage: int = 14, personen=None, d: dict | None = None) -> list[Bedarf]:
    """Anreisen der nächsten ``tage`` Tage und Personen im Haus mit Hilfsmittel-Hinweis in der Anreiseliste."""
    if personen is None:
        from belegung import anreiseliste

        personen, _ = anreiseliste.laden()
    offen = [a for a in ausgaben(d) if a.offen]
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


def kennzahlen(heute: date, d: dict | None = None) -> dict[str, int]:
    d = laden() if d is None else d
    o = offen_je_geraet(d)
    gs = [g for g in geraete(d) if g.im_dienst]
    st = [status(g, o) for g in gs]
    return {"geraete": len(gs), "verfuegbar": st.count("verfuegbar"),
            "ausgegeben": sum(1 for a in ausgaben(d) if a.offen), "aufbereitung": st.count("aufbereitung"),
            "defekt": st.count("defekt"), "ueberfaellig": len(ueberfaellig(heute, d)),
            "pruefung": len(pruefung_faellig(heute, d)),
            "reservierungen": sum(1 for x in anfragen(d) if x.offen)}


# ---- Ändern ---------------------------------------------------------------------------------------------------------

def _text(s: str) -> str:
    return " ".join((s or "").split())


def geraet_anlegen(art: str, bezeichnung: str = "", ort: str = "", pruef_bis: date | None = None, notiz: str = "",
                   anzahl: int = 1, heute: date | None = None) -> str:
    art = _art_norm(_text(art))
    if not art:
        raise ValueError("Bitte die Art angeben (z. B. Rollator).")
    if not 1 <= int(anzahl) <= 200:
        raise ValueError("Anzahl 1 bis 200.")
    nrs: list[str] = []

    def aktion():
        nrs.clear()
        d = laden()
        n = _naechste_nr(d)
        for i in range(int(anzahl)):
            g = Geraet(uuid.uuid4().hex[:10], _nr(n + i), art, _text(bezeichnung), _text(ort), zustand="verfuegbar",
                       pruef_bis=_iso(pruef_bis), notiz=(notiz or "").strip(), angelegt=_iso(heute or date.today()))
            d["geraete"].append(asdict(g))
            nrs.append(g.nr)
        _speichern(d)
    _schritt(f"{anzahl} × {art} angelegt", aktion)
    return f"{art} angelegt: {nrs[0]}" + (f" bis {nrs[-1]}" if len(nrs) > 1 else "")


def geraet_aendern(gid: str, art: str, bezeichnung: str, ort: str, pruef_bis: date | None, notiz: str) -> str:
    art = _art_norm(_text(art))
    if not art:
        raise ValueError("Bitte die Art angeben.")
    nr = {}

    def aktion():
        d = laden()
        x = next((x for x in d["geraete"] if x.get("id") == gid), None)
        if x is None:
            raise ValueError("Gerät nicht gefunden.")
        x.update(art=art, bezeichnung=_text(bezeichnung), ort=_text(ort), pruef_bis=_iso(pruef_bis),
                 notiz=(notiz or "").strip())
        nr["t"] = x.get("nr", "")
        _speichern(d)
    _schritt("Gerät geändert", aktion)
    return f"{nr['t']} gespeichert"


def zustand_setzen(gid: str, zustand: str) -> str:
    """verfuegbar (z. B. nach der Aufbereitung) · aufbereitung · defekt · ausgesondert."""
    if zustand not in ("verfuegbar", "aufbereitung", "defekt", "ausgesondert"):
        raise ValueError("Unbekannter Zustand.")
    nr = {}

    def aktion():
        d = laden()
        x = next((x for x in d["geraete"] if x.get("id") == gid), None)
        if x is None:
            raise ValueError("Gerät nicht gefunden.")
        if gid in offen_je_geraet(d):
            raise ValueError("Das Gerät ist ausgegeben – erst „Zurück erhalten“.")
        x["zustand"] = zustand
        nr["t"] = x.get("nr", "")
        _speichern(d)
    _schritt(f"Gerät {ZUSTAENDE[zustand]}", aktion)
    return f"{nr['t']}: {ZUSTAENDE[zustand]}"


def geprueft(gid: str, naechste: date) -> str:
    nr = {}

    def aktion():
        d = laden()
        x = next((x for x in d["geraete"] if x.get("id") == gid), None)
        if x is None:
            raise ValueError("Gerät nicht gefunden.")
        x["pruef_bis"] = naechste.isoformat()
        nr["t"] = x.get("nr", "")
        _speichern(d)
    _schritt("Prüfung eingetragen", aktion)
    return f"{nr['t']}: nächste Prüfung {naechste:%d.%m.%Y}"


def bestand_setzen(art: str, anzahl: int) -> str:
    """Stückzahl einer Art festlegen (wie bis 1.91): fehlende Geräte anlegen, verfügbare überzählige aussondern."""
    art = _art_norm(_text(art))
    if not art:
        raise ValueError("Bitte eine Art angeben.")
    if anzahl < 0:
        raise ValueError("Die Anzahl darf nicht negativ sein.")

    def aktion():
        d = laden()
        gs = [g for g in geraete(d) if g.art == art and g.im_dienst]
        if len(gs) < anzahl:
            n = _naechste_nr(d)
            for i in range(anzahl - len(gs)):
                d["geraete"].append(asdict(Geraet(uuid.uuid4().hex[:10], _nr(n + i), art, angelegt=_iso(date.today()))))
        else:
            weg = {g.id for g in list(reversed(frei(d, art)))[: len(gs) - anzahl]}
            for x in d["geraete"]:
                if x.get("id") in weg:
                    x["zustand"] = "ausgesondert"
        _speichern(d)
    _schritt(f"Hilfsmittel-Bestand {art}", aktion)
    return f"Bestand {art}: {anzahl}"


def ausgeben(art: str, name: str, zimmer: str = "", heute: date | None = None, bis: date | None = None,
             notiz: str = "", geraet: str = "", gruppe: str = "Internat", anfrage: str = "") -> str:
    """Ausgabe eintragen. Ohne ``geraet`` wird das freie Gerät der Art mit der niedrigsten Nummer genommen; ist keins
    frei, wird trotzdem eingetragen (Hinweis) – z. B. Leihgerät von außen."""
    heute = heute or date.today()
    art, name = _art_norm(_text(art)), _text(name)
    if not art or not name:
        raise ValueError("Bitte Hilfsmittel und Name angeben.")
    info = {}

    def aktion():
        d = laden()
        gid = geraet
        if gid:
            g = next((g for g in geraete(d) if g.id == gid), None)
            if g is None:
                raise ValueError("Gerät nicht gefunden.")
            s = status(g, offen_je_geraet(d))
            if s != "verfuegbar":
                raise ValueError(f"{g.nr} ist {ZUSTAENDE.get(s, s)}.")
        else:
            fs = frei(d, art)
            gid = fs[0].id if fs else ""
        info["nr"] = next((g.nr for g in geraete(d) if g.id == gid), "")
        d["ausgaben"].append(asdict(Ausgabe(uuid.uuid4().hex[:10], art, name, zimmer or "", heute.isoformat(),
                                            _iso(bis), "", (notiz or "").strip(), gid, gruppe or "Internat", "",
                                            anfrage)))
        if anfrage:
            for x in d["anfragen"]:
                if x.get("id") == anfrage:
                    x["erledigt"] = heute.isoformat()
        _speichern(d)
    _schritt(f"{art} an {name}", aktion)
    if info.get("nr"):
        return f"{art} {info['nr']} an {name} ausgegeben"
    return f"{art} an {name} ausgegeben – Achtung: laut Bestand war keins mehr frei"


def zuruecknehmen(aid: str, heute: date | None = None, zustand: str = "aufbereitung") -> str:
    """Rückgabe. Das Gerät geht standardmäßig in die Aufbereitung (reinigen/desinfizieren), sonst verfügbar/defekt."""
    heute = heute or date.today()
    if zustand not in ("aufbereitung", "verfuegbar", "defekt"):
        raise ValueError("Unbekannter Zustand.")
    info = {}

    def aktion():
        d = laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid), None)
        if x is None or x.get("zurueck"):
            raise ValueError("Diese Ausgabe ist schon zurück.")
        x["zurueck"], x["rueck_zustand"] = heute.isoformat(), zustand
        for g in d["geraete"]:
            if g.get("id") and g.get("id") == x.get("geraet"):
                g["zustand"] = zustand
        info["t"] = f"{x.get('art')} von {x.get('name')}"
        info["geraet"] = bool(x.get("geraet"))
        _speichern(d)
    _schritt("Hilfsmittel zurück", aktion)
    return f"{info['t']} zurück" + (" – zur Aufbereitung" if zustand == "aufbereitung" and info["geraet"] else "")


def verlaengern(aid: str, bis: date | None) -> str:
    def aktion():
        d = laden()
        x = next((x for x in d["ausgaben"] if x.get("id") == aid and not x.get("zurueck")), None)
        if x is None:
            raise ValueError("Ausgabe nicht gefunden oder schon zurück.")
        x["bis"] = _iso(bis)
        x["bis_quelle"] = ""                            # 4.6: von Hand – nicht mehr aus den Cubes mitziehen
        _speichern(d)
    _schritt("Rückgabedatum geändert", aktion)
    return f"Zurück bis {bis:%d.%m.%Y}" if bis else "Ohne Rückgabedatum"


def anfrage_anlegen(art: str, name: str, ab: date, bis: date | None = None, gruppe: str = "Pendler",
                    zimmer: str = "", notiz: str = "") -> str:
    art, name = _art_norm(_text(art)), _text(name)
    if not art or not name or ab is None:
        raise ValueError("Bitte Hilfsmittel, Name und ab wann angeben.")
    if bis and bis < ab:
        raise ValueError("„bis“ liegt vor „ab“.")

    def aktion():
        d = laden()
        d["anfragen"].append(asdict(Anfrage(uuid.uuid4().hex[:10], art, name, ab.isoformat(), _iso(bis), gruppe,
                                            zimmer or "", (notiz or "").strip())))
        _speichern(d)
    _schritt(f"Reservierung {art} für {name}", aktion)
    return f"{art} für {name} ab {ab:%d.%m.%Y} reserviert"


def anfrage_erledigen(fid: str, heute: date | None = None) -> str:
    def aktion():
        d = laden()
        x = next((x for x in d["anfragen"] if x.get("id") == fid), None)
        if x is None:
            raise ValueError("Reservierung nicht gefunden.")
        x["erledigt"] = (heute or date.today()).isoformat()
        _speichern(d)
    _schritt("Reservierung erledigt", aktion)
    return "Reservierung erledigt"


# ---- Ausgabe auf Papier ---------------------------------------------------------------------------------------------

def quittung_html(aid: str, standort: str = "", d: dict | None = None) -> str:
    """Ausgabebeleg zum Unterschreiben (Empfang und Rückgabe)."""
    d = laden() if d is None else d
    a = next((a for a in ausgaben(d) if a.id == aid), None)
    if a is None:
        raise ValueError("Ausgabe nicht gefunden.")
    g = next((g for g in geraete(d) if g.id == a.geraet), None)

    def f(s: str) -> str:
        x = _datum(s)
        return f"{x:%d.%m.%Y}" if x else "–"
    zeilen = [("Hilfsmittel", a.art), ("Inventarnummer", g.nr if g else "ohne (nicht aus dem Bestand)"),
              ("Bezeichnung", g.bezeichnung if g and g.bezeichnung else "–"), ("Ausgegeben an", a.name),
              ("Gruppe", a.gruppe), ("Zimmer", a.zimmer or "–"), ("Ausgegeben am", f(a.aus)),
              ("Zurück bis", f(a.bis)), ("Bemerkung", a.notiz or "–")]
    tab = "".join(f"<tr><th>{escape(k)}</th><td>{escape(str(v))}</td></tr>" for k, v in zeilen)
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Ausgabebeleg Hilfsmittel</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#1d2b2b}}h1{{font-size:20px;margin:0 0 4px}}
.u{{color:#5b6b6b;margin-bottom:20px}}table{{border-collapse:collapse;width:100%;max-width:640px}}
th,td{{text-align:left;padding:7px 10px;border-bottom:1px solid #d6dede}}th{{width:180px;color:#5b6b6b;font-weight:500}}
.s{{display:flex;gap:40px;margin-top:56px}}.s div{{flex:1;border-top:1px solid #1d2b2b;padding-top:6px;font-size:13px}}
p{{max-width:640px;font-size:13px;line-height:1.5}}</style></head><body>
<h1>Ausgabebeleg Hilfsmittel</h1><div class="u">{escape(standort)}</div><table>{tab}</table>
<p>Das Hilfsmittel wird leihweise überlassen. Bitte pfleglich behandeln, Schäden sofort melden und spätestens zum
angegebenen Datum (oder bei der Abreise) zurückgeben.</p>
<div class="s"><div>Datum, Unterschrift Empfänger/in</div><div>Datum, Unterschrift Ausgabe</div></div>
<div class="s"><div>Zurückgegeben am, Unterschrift</div><div>Zustand bei Rückgabe</div></div>
</body></html>"""


def geraete_csv(d: dict | None = None) -> str:
    d = laden() if d is None else d
    o = offen_je_geraet(d)
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Nr", "Art", "Bezeichnung", "Lagerort", "Zustand", "Ausgegeben an", "Zurück bis", "Nächste Prüfung",
                "Notiz"])
    for g in sorted(geraete(d), key=lambda g: g.nr):
        a = o.get(g.id)
        w.writerow([g.nr, g.art, g.bezeichnung, g.ort, ZUSTAENDE.get(status(g, o), g.zustand), a.name if a else "",
                    a.bis if a else "", g.pruef_bis, g.notiz])
    return out.getvalue()


# ---- 1.97: Hilfsmittel im INNternat-Inventar (fest auf Internatszimmer verteilt) -----------------------------------

INVENTAR_KATEGORIE = "Hilfsmittel"


def ist_hilfsmittel(name: str, kategorie: str) -> bool:
    """Gegenstand des Inventars ist ein Hilfsmittel: Kategorie „Hilfsmittel“ oder der Name nennt eine bekannte Art."""
    return (kategorie or "").strip().lower() == INVENTAR_KATEGORIE.lower() or bool(arten_aus(name))


def im_inventar(inv=None) -> list[dict]:
    """Nur lesen: Hilfsmittel, die in INNternat (Zimmer & Haus › Inventar) auf Zimmer verteilt sind.
    Je Gegenstand: Name, Art, Bestand laut Inventar, verteilt, Zimmer [(Zimmer-ID, Anzahl)]."""
    if inv is None:
        from belegung import inventar as iv

        inv = iv.laden()
    try:
        namen = laden()["namen"]
    except Exception:                                   # noqa: BLE001 – ohne eigene Datei: nur feste Muster
        namen = {}
    erg = []
    for g in inv.gegenstaende:
        if not ist_hilfsmittel(g.name, g.kategorie):
            continue
        wo = inv.wo(g.id)
        erg.append({"name": g.name, "art": einheitlich(g.name, namen), "bestand": g.bestand,
                    "verteilt": sum(n for _z, n in wo), "zimmer": wo})
    return sorted(erg, key=lambda x: x["name"].lower())


def inventar_je_art(inv=None) -> dict[str, int]:
    """In Zimmern verteilt je Art (für „Verfügbar je Art“)."""
    erg: dict[str, int] = {}
    for x in im_inventar(inv):
        erg[x["art"]] = erg.get(x["art"], 0) + x["verteilt"]
    return erg


# ---- 2.1: Einheitliche Namen und Einlesen einer Inventarliste ------------------------------------------------------
# Dasselbe Gerät heißt in Listen oft verschieden („Duschhocker“, „Dusch-Hocker“, „Hocker Dusche“, „Rollator faltbar“).
# Jede Schreibweise wird einer einheitlichen Art zugeordnet: zuerst die gespeicherte Zuordnung (``namen``), dann die
# festen Muster (arten_aus), dann eine sehr ähnliche vorhandene Art. Was offen bleibt, entscheidet der Mensch einmal –
# die Zuordnung wird gemerkt und gilt künftig überall (Einlesen, Inventar in Zimmern).

def _art_norm(art: str) -> str:
    """2.1: Eingetippte Art auf die einheitliche Schreibweise bringen („Dusch-Hocker“ → „Duschhocker“)."""
    if not art:
        return art
    try:
        d = laden()
    except Exception:                                   # noqa: BLE001
        return art
    return vorschlag(art, d["namen"], list(arten_im_einsatz(d))) or art


def schluessel(name: str) -> str:
    """Vergleichsform: klein, ohne Satzzeichen/Bindestriche/Leerzeichen, Umlaute ausgeschrieben."""
    t = (name or "").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]", "", t)


def einheitlich(name: str, namen: dict | None = None, bekannt: list[str] | None = None) -> str:
    """Einheitliche Art für einen Rohnamen (ohne Treffer: der Name selbst, aufgeräumt)."""
    v = vorschlag(name, namen or {}, bekannt or [])
    return v or " ".join((name or "").split())


def vorschlag(name: str, namen: dict, bekannt: list[str]) -> str:
    """Art-Vorschlag für einen Rohnamen – leer, wenn nichts sicher passt."""
    import difflib

    k = schluessel(name)
    if not k:
        return ""
    if k in namen:
        return namen[k]
    a = arten_aus(name)
    if a:
        return a[0]
    kandidaten = {schluessel(x): x for x in list(dict.fromkeys(ARTEN + list(bekannt) + list(namen.values())))}
    if k in kandidaten:
        return kandidaten[k]
    treffer = difflib.get_close_matches(k, list(kandidaten), n=1, cutoff=0.85)
    return kandidaten[treffer[0]] if treffer else ""


def arten_im_einsatz(d: dict | None = None) -> dict[str, int]:
    """Art → Anzahl Geräte (im Dienst) – Grundlage für die Auswahl beim Zuordnen."""
    d = laden() if d is None else d
    erg: dict[str, int] = {}
    for g in geraete(d):
        if g.im_dienst:
            erg[g.art] = erg.get(g.art, 0) + 1
    return dict(sorted(erg.items(), key=lambda kv: kv[0].lower()))


def namen_aehnlich(d: dict | None = None) -> list[tuple[str, str]]:
    """Paare von Arten, die vermutlich dasselbe meinen (zum Zusammenführen vorschlagen)."""
    import difflib

    arten = list(arten_im_einsatz(d))
    erg = []
    for i, x in enumerate(arten):
        for y in arten[i + 1:]:
            kx, ky = schluessel(x), schluessel(y)
            if kx == ky or kx.startswith(ky) or ky.startswith(kx) or \
                    difflib.SequenceMatcher(None, kx, ky).ratio() >= 0.8 or \
                    (arten_aus(x) and arten_aus(x) == arten_aus(y)):
                erg.append((x, y))
    return erg


def arten_zusammenfuehren(alt: str, neu: str) -> str:
    """Alle Geräte, Ausgaben und Reservierungen der Art ``alt`` heißen künftig ``neu``; die Schreibweise wird gemerkt."""
    alt, neu = _text(alt), _text(neu)
    if not alt or not neu or alt == neu:
        raise ValueError("Bitte zwei verschiedene Namen wählen.")
    n = {}

    def aktion():
        d = laden()
        z = 0
        for liste in (d["geraete"], d["ausgaben"], d["anfragen"]):
            for x in liste:
                if x.get("art") == alt:
                    x["art"] = neu
                    z += 1
        d["namen"][schluessel(alt)] = neu
        for k, v in list(d["namen"].items()):
            if v == alt:
                d["namen"][k] = neu
        n["z"] = z
        _speichern(d)
    _schritt(f"„{alt}“ → „{neu}“", aktion)
    return f"„{alt}“ heißt jetzt „{neu}“ ({n['z']} Einträge)"


SPALTEN = {   # Kopfzeilen-Wörter → Feld (erste passende Spalte gewinnt; Reihenfolge = Vorrang)
    "art": ("hilfsmittel", "möbel", "moebel", "art", "gegenstand", "artikel", "gerät", "geraet", "bezeichnung", "name",
            "beschreibung"),
    "bezeichnung": ("modell", "typ", "hersteller", "fabrikat"),
    "anzahl": ("anzahl", "menge", "stück", "stueck", "stk", "bestand"),
    "nr": ("inventarnummer", "inventar-nr", "inventarnr", "inv.-nr", "inv-nr", "inv nr", "inv.nr", "nummer", "nr"),
    "ort": ("lagerort", "lager", "standort", "ort", "zimmer"),
    "haus": ("haus", "gebäude", "gebaeude"),                      # 3.4
    "raum": ("raum",),                                            # 3.4 („Raum“ allein ist der Raum, nicht der Lagerort)
    "benutzer": ("benutzer", "ausgegeben an", "nutzer", "person"),  # 3.4: steht bei jemandem → laufende Ausgabe
    "zustand": ("zustand",),                                      # 3.4: in Ordnung / Mängel / defekt
    "pruef": ("prüfung", "pruefung", "prüfdatum", "geprüft", "wartung", "tüv", "tuev"),
    "notiz": ("bemerkung", "anmerkung", "notiz", "hinweis", "kommentar", "sonstiges"),
}
_ZUSTAND_DEFEKT = re.compile(r"^\s*(-|mängel|maengel|defekt|kaputt|schlecht)", re.I)
_ZUSTAND_OK = re.compile(r"^\s*(\+|ok|gut|in ordnung|nicht geprüft|neu)\s*$", re.I)
_KEIN_BENUTZER = re.compile(r"raum|zubehör|ausstattung|nutzung|frei|leer|lager|platz", re.I)


def zustand_aus(text: str) -> tuple[str, str]:
    """3.4: Zustand aus der Liste → (Zustand, Zusatz für die Notiz). „Mängel“/„-“ → defekt; sonst verfügbar."""
    t = (text or "").strip()
    if not t or _ZUSTAND_OK.match(t):
        return "verfuegbar", ""
    if _ZUSTAND_DEFEKT.match(t):
        return "defekt", f"Zustand laut Liste: {t}"
    return "verfuegbar", f"Zustand laut Liste: {t}"


def benutzer_aus(text: str) -> str:
    """3.4: Steht das Gerät bei einer Person? „Raumausstattung“, „freier Platz“ … sind keine Personen."""
    t = " ".join((text or "").split())
    return "" if not t or _KEIN_BENUTZER.search(t) else t


def _zellen_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, (date,)):
        return v.isoformat()[:10]
    return " ".join(str(v).split())


def _zeilen_lesen(pfad) -> list[list[str]]:
    from pathlib import Path

    p = Path(pfad)
    if p.suffix.lower() in (".csv", ".txt"):
        roh = p.read_bytes()
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                text = roh.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        trenner = max((";", ",", "\t"), key=lambda t: text.splitlines()[0].count(t) if text else 0)
        return [[_zellen_text(x) for x in z] for z in csv.reader(io.StringIO(text), delimiter=trenner)]
    import openpyxl

    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        ws = wb.worksheets[0]
        return [[_zellen_text(x) for x in z] for z in ws.iter_rows(values_only=True)]
    finally:
        wb.close()


def _spalten_finden(kopf: list[str]) -> dict[str, int]:
    k = [x.lower() for x in kopf]
    erg: dict[str, int] = {}
    for feld, woerter in SPALTEN.items():
        for w in woerter:
            # am Wortanfang („Art“ passt nicht auf „Wartung“, „Nr“ passt auf „Inv.-Nr.“)
            muster = re.compile(r"(^|[^a-zäöüß])" + re.escape(w))
            i = next((i for i, t in enumerate(k) if t and muster.search(t) and i not in erg.values()), None)
            if i is not None:
                erg[feld] = i
                break
    return erg


def liste_lesen(pfad) -> dict:
    """Inventarliste (Excel/CSV) lesen: Kopfzeile in den ersten 15 Zeilen suchen, je Zeile ein Eintrag.
    Ergebnis: {"spalten": {Feld: Überschrift}, "zeilen": [{art, bezeichnung, anzahl, nr, ort, pruef, notiz}]}."""
    zeilen = _zeilen_lesen(pfad)
    kopf_i, spalten = None, {}
    for i, z in enumerate(zeilen[:15]):
        s = _spalten_finden(z)
        if "art" in s and len(s) > len(spalten):
            kopf_i, spalten = i, s
    if kopf_i is None:
        raise ValueError("Keine Kopfzeile gefunden – erwartet wird eine Spalte wie „Hilfsmittel“, „Bezeichnung“ oder "
                         "„Gegenstand“ (dazu gern „Anzahl“, „Inventarnummer“, „Lagerort“, „Prüfung“, „Bemerkung“).")
    kopf = zeilen[kopf_i]
    erg = []
    for z in zeilen[kopf_i + 1:]:
        def f(feld, z=z):
            i = spalten.get(feld)
            return z[i] if i is not None and i < len(z) else ""
        art = f("art")
        if not art or art.lower() in ("summe", "gesamt"):
            continue
        try:
            anzahl = int(float(f("anzahl").replace(",", "."))) if f("anzahl") else 1
        except ValueError:
            anzahl = 1
        pr = _datum(f("pruef")[:10]) if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", f("pruef")) else None
        if pr is None and re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", f("pruef")):
            t, m, j = f("pruef").split(".")
            pr = date(int(j) + (2000 if len(j) == 2 else 0), int(m), int(t))
        haus, raum = f("haus"), f("raum")
        ort = f("ort") or " · ".join(x for x in ((f"Haus {haus}" if haus else ""), (f"Raum {raum}" if raum else "")) if x)
        erg.append({"art": art, "bezeichnung": f("bezeichnung"), "anzahl": max(0, min(anzahl, 500)), "nr": f("nr"),
                    "ort": ort, "pruef": pr.isoformat() if pr else "", "notiz": f("notiz"),
                    "haus": haus, "raum": raum, "benutzer": f("benutzer"), "zustand": f("zustand")})
    return {"spalten": {feld: kopf[i] for feld, i in spalten.items()}, "zeilen": erg}


def liste_vorschau(zeilen: list[dict], d: dict | None = None) -> list[dict]:
    """Je verschiedener Schreibweise: Rohname, Stückzahl, Vorschlag (leer = bitte entscheiden)."""
    d = laden() if d is None else d
    bekannt = list(arten_im_einsatz(d))
    je: dict[str, dict] = {}
    for z in zeilen:
        e = je.setdefault(z["art"], {"roh": z["art"], "anzahl": 0, "vorschlag": vorschlag(z["art"], d["namen"], bekannt)})
        e["anzahl"] += z["anzahl"]
    return sorted(je.values(), key=lambda e: (bool(e["vorschlag"]), e["roh"].lower()))


def liste_einlesen(zeilen: list[dict], zuordnung: dict[str, str], heute: date | None = None,
                   ausgaben_uebernehmen: bool = True, gruppe: str = KURS) -> str:
    """Geräte aus der Liste anlegen. ``zuordnung``: Rohname → einheitliche Art (wird gemerkt). Zeilen mit
    Inventarnummer, die es schon gibt, werden aktualisiert statt doppelt angelegt. 3.4: Haus/Raum und Zustand werden
    übernommen; steht ein Gerät bei einer Person (Spalte „Benutzer“), wird es als ausgegeben eingetragen
    (``ausgaben_uebernehmen``) – sonst stünden Geräte am Arbeitsplatz als „verfügbar“ in der Liste."""
    heute = heute or date.today()
    fehlt = sorted({z["art"] for z in zeilen if not _text(zuordnung.get(z["art"], ""))})
    if fehlt:
        raise ValueError("Bitte für alle Namen eine einheitliche Bezeichnung wählen: " + ", ".join(fehlt[:5])
                         + (" …" if len(fehlt) > 5 else ""))
    info = {}

    def aktion():
        d = laden()
        for roh, art in zuordnung.items():
            d["namen"][schluessel(roh)] = _text(art)
        je_nr = {x.get("nr"): x for x in d["geraete"] if x.get("nr")}
        neu = akt = 0
        n = _naechste_nr(d)
        for z in zeilen:
            art = _text(zuordnung[z["art"]])
            zst, zusatz = zustand_aus(z.get("zustand", ""))
            notiz = "; ".join(x for x in ((z.get("notiz") or "").strip(), zusatz) if x)
            felder = {"art": art, "bezeichnung": _text(z.get("bezeichnung", "")), "ort": _text(z.get("ort", "")),
                      "pruef_bis": z.get("pruef", ""), "notiz": notiz, "haus": _text(z.get("haus", "")),
                      "raum": _text(z.get("raum", ""))}
            wer = benutzer_aus(z.get("benutzer", "")) if ausgaben_uebernehmen else ""

            def ausgabe(x, art=art, wer=wer, z=z):
                if not wer or any(a.get("geraet") == x["id"] and not a.get("zurueck") for a in d["ausgaben"]):
                    return
                d["ausgaben"].append(asdict(Ausgabe(uuid.uuid4().hex[:10], art, wer, "", heute.isoformat(), "", "",
                                                    "aus der Inventarliste" + (f" · {x['ort']}" if x.get("ort") else ""),
                                                    x["id"], gruppe or KURS)))
                info["aus"] = info.get("aus", 0) + 1
            if z.get("nr") and z["nr"] in je_nr:
                x = je_nr[z["nr"]]
                x.update({k: v for k, v in felder.items() if v})
                if zst == "defekt":
                    x["zustand"] = "defekt"
                ausgabe(x)
                akt += 1
                continue
            for _i in range(max(1, int(z.get("anzahl") or 1)) if not z.get("nr") else 1):
                nr = z["nr"] if z.get("nr") else _nr(n)
                if not z.get("nr"):
                    n += 1
                g = Geraet(uuid.uuid4().hex[:10], nr, art, felder["bezeichnung"], felder["ort"], haus=felder["haus"],
                           raum=felder["raum"], zustand=zst, pruef_bis=felder["pruef_bis"],
                           notiz=felder["notiz"] or "aus der Inventarliste", angelegt=heute.isoformat())
                d["geraete"].append(asdict(g))
                je_nr[nr] = d["geraete"][-1]
                ausgabe(d["geraete"][-1])
                neu += 1
        info.update(neu=neu, akt=akt)
        _speichern(d)
    _schritt("Inventarliste eingelesen", aktion)
    return (f"Inventarliste eingelesen: {info['neu']} Geräte neu" + (f", {info['akt']} aktualisiert" if info["akt"] else "")
            + (f", {info['aus']} am Arbeitsplatz ausgegeben" if info.get("aus") else ""))
