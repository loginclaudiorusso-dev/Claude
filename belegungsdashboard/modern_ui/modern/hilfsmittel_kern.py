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
GRUPPEN = ["Internat", "Pendler", "Mitarbeitende", "Gäste/Extern"]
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

def _nr(n: int) -> str:
    return f"HM-{n:04d}"


def _naechste_nr(d: dict) -> int:
    zahlen = [int(m.group(1)) for g in d["geraete"] if (m := re.fullmatch(r"HM-(\d+)", g.get("nr", "")))]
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
         "anfragen": [x for x in (roh.get("anfragen") or []) if isinstance(x, dict)]}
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
    art = _text(art)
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
            g = Geraet(uuid.uuid4().hex[:10], _nr(n + i), art, _text(bezeichnung), _text(ort), "verfuegbar",
                       _iso(pruef_bis), (notiz or "").strip(), _iso(heute or date.today()))
            d["geraete"].append(asdict(g))
            nrs.append(g.nr)
        _speichern(d)
    _schritt(f"{anzahl} × {art} angelegt", aktion)
    return f"{art} angelegt: {nrs[0]}" + (f" bis {nrs[-1]}" if len(nrs) > 1 else "")


def geraet_aendern(gid: str, art: str, bezeichnung: str, ort: str, pruef_bis: date | None, notiz: str) -> str:
    art = _text(art)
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
    art = _text(art)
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
    art, name = _text(art), _text(name)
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
        _speichern(d)
    _schritt("Rückgabedatum geändert", aktion)
    return f"Zurück bis {bis:%d.%m.%Y}" if bis else "Ohne Rückgabedatum"


def anfrage_anlegen(art: str, name: str, ab: date, bis: date | None = None, gruppe: str = "Pendler",
                    zimmer: str = "", notiz: str = "") -> str:
    art, name = _text(art), _text(name)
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
    erg = []
    for g in inv.gegenstaende:
        if not ist_hilfsmittel(g.name, g.kategorie):
            continue
        wo = inv.wo(g.id)
        arten = arten_aus(g.name)
        erg.append({"name": g.name, "art": arten[0] if arten else g.name, "bestand": g.bestand,
                    "verteilt": sum(n for _z, n in wo), "zimmer": wo})
    return sorted(erg, key=lambda x: x["name"].lower())


def inventar_je_art(inv=None) -> dict[str, int]:
    """In Zimmern verteilt je Art (für „Verfügbar je Art“)."""
    erg: dict[str, int] = {}
    for x in im_inventar(inv):
        erg[x["art"]] = erg.get(x["art"], 0) + x["verteilt"]
    return erg
