"""5.0: Preise der Unterbringung mit „gültig ab“ und die daraus gerechneten Erlöse.

**Tarif** (:class:`RevenueRate`): Kategorie, Bezeichnung, Betrag laut Preisliste (brutto), Einheit je Nacht oder je Monat,
Einzel-/Doppelzimmer, gültig ab, enthaltene Umsatzsteuer. Gemeinsam für alle Standorte: ``importe/modern_tarife.json``.

**Rechnung** (rein, :func:`rechnen`), je Aufenthalt und Kalendermonat:

* Gezählt werden Übernachtungen – der Abreisetag zählt nicht. Künftige Nächte zählen nicht.
* Ganzer Monat belegt → Monatspreis. Sonst Nächte × Nachtpreis, höchstens der Monatspreis.
* Je Nacht gilt der Preis, der an diesem Tag gültig war; der Monatspreis nach der ersten Nacht des Monats.
* Doppelzimmerpreis = Preis des Zimmers (wohnen zwei darin, trägt jeder die Hälfte). Ohne Doppelzimmerpreis zahlt jede
  Person den Einzelpreis.
* Mieter: Miete aus dem Mietvertrag, angebrochene Monate nach Tagen.
* Gästegruppen: je blockiertem Zimmer, auch ohne Namen; ihre Gäste zählen nicht noch einmal einzeln.
* Ausnahmen je Aufenthalt/Gruppe: anderer Tarif, eigener Preis (``customRate``), nicht abrechenbar (``isBillable``),
  Beistellbett. Fehlt ein Preis, steht der Aufenthalt unter ``ohne_preis`` – nie als 0 €.
* Netto = brutto ÷ (1 + USt). Ist die USt nicht eingetragen, zählt der Bruttobetrag und ``ust_unklar`` ist gesetzt."""

from __future__ import annotations

import json
import re
from calendar import monthrange
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

DATEI = "importe/modern_tarife.json"
VORGABE = Path(__file__).resolve().parent.parent / "vorgaben" / "tarife.json"
KATEGORIEN = {"internat": "Internat", "guest_group": "Gäste", "tierzimmer_zuschlag": "Tierzimmer-Zuschlag"}
# Schlüssel → (Kategorie, Bezeichnung laut Preisliste)
TARIFE = {"gast": ("guest_group", "Gäste"), "mitarbeiter": ("internat", "Mitarbeitende – volljährig"),
          "mitarbeiter_mj": ("internat", "Mitarbeitende – minderjährig"),
          "teilnehmer": ("internat", "Teilnehmende – Standard"), "teilnehmer_plus": ("internat", "Teilnehmende – Standard Plus"),
          "beistellbett": ("guest_group", "Beistellbett je Aufenthalt"),
          "tier": ("tierzimmer_zuschlag", "Tierzimmer-Zuschlag")}
SPALTEN = {"nacht_ez": ("per_day", "single"), "nacht_dz": ("per_day", "double"), "monat_ez": ("per_month", "single"),
           "monat_dz": ("per_month", "double")}
EINHEIT = {"per_day": "je Nacht", "per_month": "je Monat", "per_stay": "je Aufenthalt"}
_TAG = re.compile(r"^20\d\d-(0[1-9]|1[0-2])-([0-2]\d|3[01])$")


@dataclass(frozen=True)
class RevenueRate:
    category: str                  # internat | guest_group | tierzimmer_zuschlag
    label: str
    amount: str                    # € laut Preisliste (brutto)
    unit: str                      # per_day | per_month | per_stay
    validFrom: str                 # noqa: N815 – Feldname aus dem vereinbarten Datenmodell
    key: str = ""                  # Schlüssel aus TARIFE
    room: str = "single"           # single | double
    vat: str = ""                  # enthaltene USt in %, "" = nicht eingetragen


@dataclass
class Ausnahme:
    tarif: str = ""                # Schlüssel aus TARIFE, "" = automatisch
    customRate: str = ""           # noqa: N815 – eigener Preis (brutto), "" = laut Tarif
    unit: str = "per_day"
    isBillable: bool = True        # noqa: N815
    beistellbett: bool = False
    notiz: str = ""


@dataclass
class Aufenthalt:
    """Ein Aufenthalt für die Rechnung – ``bis`` = Abreisetag (zählt nicht als Nacht)."""
    schluessel: str
    zimmer: str
    name: str
    gruppe: str                    # Gast, Mieter, UWT, Reha …
    von: date
    bis: date
    fest: bool = True              # laut Gebäudeplan (geht vor geplant, wenn mehr Leute als Betten)
    tier: bool = False
    miete: str = ""                # € je Monat aus dem Mietvertrag


@dataclass
class ErloesPosten:
    monat: str
    schluessel: str
    zimmer: str
    name: str
    art: str                       # Tarifbezeichnung, „Miete laut Vertrag“ …
    naechte: int
    brutto: Decimal
    netto: Decimal
    ust_unklar: bool = False
    hinweis: str = ""


@dataclass
class Erloese:
    posten: list[ErloesPosten] = field(default_factory=list)
    ohne_preis: list[ErloesPosten] = field(default_factory=list)      # belegt, aber kein gültiger Preis
    nicht_abrechenbar: int = 0                                        # Nächte

    @property
    def netto(self) -> Decimal:
        return sum((p.netto for p in self.posten), Decimal(0))

    @property
    def brutto(self) -> Decimal:
        return sum((p.brutto for p in self.posten), Decimal(0))

    @property
    def ust_unklar(self) -> bool:
        return any(p.ust_unklar for p in self.posten)

    def im(self, monate) -> "Erloese":
        m = set(monate)
        return Erloese([p for p in self.posten if p.monat in m], [p for p in self.ohne_preis if p.monat in m],
                       self.nicht_abrechenbar)


def r2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---- Preise (rein) ---------------------------------------------------------------------------------------------------

def gueltig(raten: list[RevenueRate], key: str, unit: str, room: str, tag: date) -> RevenueRate | None:
    """Der am Tag gültige Preis – der mit dem spätesten „gültig ab“."""
    t = tag.isoformat()
    return max((r for r in raten if r.key == key and r.unit == unit and r.room == room and r.validFrom <= t),
               key=lambda r: r.validFrom, default=None)


def netto(brutto: Decimal, vat: str) -> Decimal:
    return brutto / (1 + Decimal(vat) / 100) if vat else brutto


def tarif_fuer(a: Aufenthalt, plus: set[str]) -> str:
    return "gast" if a.gruppe == "Gast" else "teilnehmer_plus" if a.zimmer in plus else "teilnehmer"


def _naechte(aufenthalte: list[Aufenthalt], betten: dict[str, int], von: date, bis: date) -> dict[str, dict[date, int]]:
    """{Schlüssel: {Nacht: Personen im Zimmer}} – je Zimmer höchstens so viele Personen wie Betten; wer laut Gebäudeplan
    da ist, geht vor (sonst zählte ein geplanter und dann eingezogener Gast doppelt)."""
    je_zimmer: dict[str, list[Aufenthalt]] = {}
    for a in aufenthalte:
        if a.von < bis and a.bis > von:
            je_zimmer.setdefault(a.zimmer, []).append(a)
    erg: dict[str, dict[date, int]] = {}
    for zid, liste in je_zimmer.items():
        liste.sort(key=lambda a: (not a.fest, a.von, a.schluessel))
        tage: dict[date, list[str]] = {}
        for a in liste:
            t, ende = max(a.von, von), min(a.bis, bis)
            while t < ende:
                da = tage.setdefault(t, [])
                if len(da) < max(1, betten.get(zid, 1)) and a.schluessel not in da:
                    da.append(a.schluessel)
                t += timedelta(days=1)
        for t, da in tage.items():
            for s in da:
                erg.setdefault(s, {})[t] = len(da)
    return erg


def _monat(t: date) -> str:
    return f"{t:%Y-%m}"


def _preis_monat(raten, key: str, doppel: bool, naechte: dict[date, int], voll: bool) -> tuple[Decimal, Decimal, bool] | None:
    """(brutto, netto, USt unklar) für die Nächte eines Monats; ``None``, wenn für eine Nacht kein Preis gilt."""
    tage = sorted(naechte)
    raum = "double" if doppel and any(r.key == key and r.room == "double" for r in raten) else "single"

    def anteil(t: date) -> Decimal:                    # Zimmerpreis teilen, Personenpreis nicht
        return 1 / Decimal(naechte[t]) if raum == "double" else Decimal(1)
    je_monat = gueltig(raten, key, "per_month", raum, tage[0])
    dim = monthrange(tage[0].year, tage[0].month)[1]
    b = n = Decimal(0)
    unklar = False
    if je_monat is None or not voll:
        for t in tage:
            r = gueltig(raten, key, "per_day", raum, t)
            if r is None:                              # nur ein Monatspreis: anteilig nach Tagen
                if je_monat is None:
                    return None
                p, r = Decimal(je_monat.amount) / dim, je_monat
            else:
                p = Decimal(r.amount)
            b += p * anteil(t)
            n += netto(p, r.vat) * anteil(t)
            unklar |= not r.vat
    if je_monat is not None:
        schnitt = sum((anteil(t) for t in tage), Decimal(0)) / len(tage)
        mb = Decimal(je_monat.amount) * schnitt
        if voll or b > mb:                             # Monatspreis ist die Obergrenze
            return r2(mb), r2(netto(mb, je_monat.vat)), not je_monat.vat
    return r2(b), r2(n), unklar


def rechnen(aufenthalte: list[Aufenthalt], betten: dict[str, int], raten: list[RevenueRate], von: date, bis: date,
            heute: date, ausnahmen: dict[str, Ausnahme] | None = None, plus: set[str] | None = None) -> Erloese:
    """Erlöse für die Nächte in [von, bis) – künftige Nächte zählen nicht. Rein."""
    ausnahmen, plus = ausnahmen or {}, plus or set()
    grenze = min(bis, heute)
    erg = Erloese()
    if grenze <= von:
        return erg
    belegt = _naechte(aufenthalte, betten, von, grenze)
    erste = {}
    for a in aufenthalte:
        erste.setdefault(a.schluessel, a)
    for s, tage in belegt.items():
        a = erste[s]
        x = ausnahmen.get(s) or Ausnahme()
        if not x.isBillable:
            erg.nicht_abrechenbar += len(tage)
            continue
        monate: dict[str, dict[date, int]] = {}
        for t, k in tage.items():
            monate.setdefault(_monat(t), {})[t] = k
        for m, nn in sorted(monate.items()):
            j, mo = int(m[:4]), int(m[5:7])
            dim = monthrange(j, mo)[1]
            voll = len(nn) == dim
            key = x.tarif or tarif_fuer(a, plus)
            name = TARIFE.get(key, ("", key))[1]
            if x.customRate:
                p = Decimal(x.customRate)
                b = r2(p if x.unit == "per_month" and voll else p / dim * len(nn) if x.unit == "per_month" else p * len(nn))
                vat = next((r.vat for r in raten if r.key == key and r.vat), "")
                werte, name = (b, r2(netto(b, vat)), not vat), "eigener Preis"
            elif a.miete and not x.tarif:              # Miete: Einzugs- und Auszugstag zählen als Miettage
                miettage = sum(1 for d in range(1, dim + 1) if a.von <= date(j, mo, d) <= a.bis and date(j, mo, d) < heute)
                b = r2(Decimal(a.miete) * min(miettage, dim) / dim)
                werte, name = (b, b, False), "Miete laut Vertrag"      # Wohnraummiete ohne USt
            elif a.gruppe == "Mieter" and not x.tarif:
                werte = None
                name = "Mieter ohne Mietvertrag"
            else:
                werte = _preis_monat(raten, key, betten.get(a.zimmer, 1) > 1, nn, voll)
            if werte is None:
                erg.ohne_preis.append(ErloesPosten(m, s, a.zimmer, a.name, name, len(nn), Decimal(0), Decimal(0),
                                                   hinweis="kein gültiger Preis"))
                continue
            erg.posten.append(ErloesPosten(m, s, a.zimmer, a.name, name, len(nn), werte[0], werte[1], werte[2]))
            if a.tier and (z := _preis_monat(raten, "tier", False, dict.fromkeys(nn, 1), voll)):
                erg.posten.append(ErloesPosten(m, s, a.zimmer, a.name, TARIFE["tier"][1], len(nn), *z))
            if x.beistellbett and a.von.isoformat()[:7] == m and (r := gueltig(raten, "beistellbett", "per_stay", "single", a.von)):
                b = Decimal(r.amount)
                erg.posten.append(ErloesPosten(m, s, a.zimmer, a.name, TARIFE["beistellbett"][1], 0, r2(b),
                                               r2(netto(b, r.vat)), not r.vat))
    erg.posten.sort(key=lambda p: (p.monat, p.zimmer, p.name))
    return erg


# ---- Ablage ----------------------------------------------------------------------------------------------------------

def _pfad() -> Path:
    from . import netz_kern

    return netz_kern.basis() / DATEI


def _roh(streng: bool = False) -> dict:
    p = _pfad()
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError) as exc:
        if streng:
            raise ValueError("Die Preisliste ist gerade nicht lesbar – bitte gleich noch einmal.") from exc
        return {}


def raten(d: dict | None = None) -> list[RevenueRate]:
    felder = RevenueRate.__dataclass_fields__
    erg = []
    for x in (_roh() if d is None else d).get("raten") or []:
        try:
            r = RevenueRate(**{k: v for k, v in x.items() if k in felder})
            Decimal(r.amount)
            if r.vat:
                Decimal(r.vat)
            erg.append(r)
        except (TypeError, ArithmeticError):
            continue
    return erg


def staende(rs: list[RevenueRate] | None = None) -> list[str]:
    """Alle „gültig ab“ der Preisliste, neueste zuerst."""
    return sorted({r.validFrom for r in (raten() if rs is None else rs)}, reverse=True)


def liste(ab: str, rs: list[RevenueRate] | None = None) -> dict[str, dict]:
    """Preisliste eines Stands als Tabelle {Schlüssel: {nacht_ez, …, ust}} – für die Anzeige."""
    erg: dict[str, dict] = {k: dict.fromkeys((*SPALTEN, "ust"), "") for k in TARIFE}
    for r in raten() if rs is None else rs:
        if r.validFrom != ab or r.key not in erg:
            continue
        spalte = next((s for s, x in SPALTEN.items() if x == (r.unit, r.room)), "nacht_ez")
        erg[r.key][spalte], erg[r.key]["ust"] = r.amount, r.vat or erg[r.key]["ust"]
    return erg


def _zahl(x, was: str, hoechstens: int = 100000) -> str:
    from .internat_reinigung import _betrag

    try:
        t = _betrag(x)
        if t and Decimal(t) > hoechstens:
            raise ValueError
        return t
    except ValueError as exc:
        raise ValueError(f"{was}: Bitte einen gültigen Wert eintragen.") from exc


def aus_liste(ab: str, werte: dict[str, dict]) -> list[RevenueRate]:
    """Tabelle → Tarife; leere Felder = kein Preis. ValueError mit Text. Rein."""
    if not _TAG.match(ab or ""):
        raise ValueError("Gültig ab: bitte ein Datum wählen.")
    date.fromisoformat(ab)
    erg = []
    for key, w in werte.items():
        if key not in TARIFE:
            continue
        kat, name = TARIFE[key]
        ust = _zahl(w.get("ust"), f"{name}, USt", 30)
        for s, (unit, room) in SPALTEN.items():
            if b := _zahl(w.get(s), name):
                erg.append(RevenueRate(kat, name, b, "per_stay" if key == "beistellbett" else unit, ab, key,
                                       "single" if key in ("beistellbett", "tier") else room, ust))
    return erg


def _speichern(**teile) -> None:
    from . import netz_kern
    from . import reinigung_austausch as ra

    with netz_kern.sperre():
        ra._atomar(_pfad(), _roh(streng=True) | teile)


def _admin() -> None:
    from .benutzer_kern import admin_pruefen

    admin_pruefen("Preise und Tarife ändern")


def liste_setzen(ab: str, werte: dict[str, dict]) -> str:
    """Preisliste zum Datum anlegen oder ersetzen – andere Stände bleiben. Nur Administratoren."""
    _admin()
    neu = aus_liste(ab, werte)
    if not neu:
        raise ValueError("Die Preisliste ist leer.")
    from . import netz_kern

    with netz_kern.sperre():
        _speichern(raten=[asdict(r) for r in raten(_roh(streng=True)) if r.validFrom != ab] + [asdict(r) for r in neu])
    return f"Preisliste gültig ab {ab[8:10]}.{ab[5:7]}.{ab[:4]} gespeichert"


def liste_loeschen(ab: str) -> str:
    _admin()
    from . import netz_kern

    with netz_kern.sperre():
        rs = raten(_roh(streng=True))
        if ab not in staende(rs):
            raise ValueError("Diese Preisliste gibt es nicht (mehr).")
        _speichern(raten=[asdict(r) for r in rs if r.validFrom != ab])
    return f"Preisliste ab {ab[8:10]}.{ab[5:7]}.{ab[:4]} gelöscht"


def plus_zimmer(d: dict | None = None) -> list[str]:
    return [str(x) for x in (_roh() if d is None else d).get("plus") or []]


def plus_setzen(zimmer: list[str]) -> str:
    """Zimmer mit dem Tarif „Standard Plus“ (Zimmer-IDs)."""
    _admin()
    _speichern(plus=sorted(set(zimmer)))
    return f"„Standard Plus“ gilt für {len(set(zimmer))} Zimmer"


def ausnahmen(d: dict | None = None) -> dict[str, Ausnahme]:
    felder = Ausnahme.__dataclass_fields__
    return {k: Ausnahme(**{f: w for f, w in v.items() if f in felder})
            for k, v in ((_roh() if d is None else d).get("ausnahmen") or {}).items() if isinstance(v, dict)}


def ausnahme_setzen(schluessel: str, x: Ausnahme | None) -> str:
    """Eigener Preis, anderer Tarif oder „nicht abrechnen“ für einen Aufenthalt bzw. eine Gästegruppe."""
    from . import netz_kern, rechte_kern

    if not rechte_kern.darf("gr_vorgesetzt"):
        raise ValueError("Preise einzelner Belegungen ändern nur Vorgesetzte und Administratoren.")
    if x is not None:
        x.customRate = _zahl(x.customRate, "Eigener Preis")
        if x.tarif and x.tarif not in TARIFE or x.unit not in ("per_day", "per_month"):
            raise ValueError("Unbekannter Tarif.")
    with netz_kern.sperre():
        alle = dict((_roh(streng=True)).get("ausnahmen") or {})
        if x is None or x == Ausnahme():
            alle.pop(schluessel, None)
        else:
            alle[schluessel] = asdict(x)
        _speichern(ausnahmen=alle)
    return "Preis der Belegung gespeichert" if x is not None and x != Ausnahme() else "Es gilt wieder der normale Tarif"


for _f in (liste_setzen, liste_loeschen, plus_setzen, ausnahme_setzen):
    _f.ohne_rueckgaengig = True


def vorgabe_uebernehmen(pfad: Path | None = None) -> str:
    """Preisliste aus dem ausgelieferten Paket (nie im Repository) einmalig übernehmen – nur, wenn es zu ihrem „gültig ab“
    noch keine Preise gibt."""
    from . import netz_kern

    try:
        v = json.loads((pfad or VORGABE).read_text(encoding="utf-8"))
        neu = [r for ab, w in v["listen"].items() for r in aus_liste(ab, w)]
    except (OSError, ValueError, KeyError, AttributeError):
        return ""
    with netz_kern.sperre():
        d = _roh(streng=True)
        if d.get("vorgabe_id") == v.get("id"):
            return ""
        da = set(staende(raten(d)))
        dazu = [r for r in neu if r.validFrom not in da]
        _speichern(raten=[asdict(r) for r in raten(d)] + [asdict(r) for r in dazu], vorgabe_id=v.get("id"))
    return "Preisliste aus der Vorgabe übernommen" if dazu else ""


# ---- Daten eines Standorts -------------------------------------------------------------------------------------------

def schluessel(name: str, von: date) -> str:
    return f"{' '.join(name.lower().split())}|{von.isoformat()}"


def aufenthalte_laden(stand) -> tuple[list[Aufenthalt], dict[str, int]]:
    """Alle bekannten Aufenthalte des aktiven Standorts: Zimmerhistorie (auch ausgezogene Bewohner), Mietverträge und
    Gästegruppen (je Zimmer). Kontingente ohne Gästegruppe zählen nicht als Erlös."""
    from belegung import mieter as mt
    from belegung import zimmerplan as zp

    from . import gruppen_kern as gk
    from . import historie_kern as hk
    from . import tierzimmer_kern

    betten = {z.id: z.betten for z in stand.zimmer}
    gruppen = gk.laden()
    zeit = {}
    for g in gruppen:
        for z in g.zimmer:
            zeit.setdefault(z["zid"], []).append((g.von, g.bis))
    vertraege = mt.laden()
    try:
        tiere = {str(r.get("name", "")).lower() for r in tierzimmer_kern.laden().values()}
    except Exception:                                  # noqa: BLE001 – ohne Zuschlag rechnen
        tiere = set()
    erg = []
    for a in hk._ohne_doppelte(hk.alle()):
        von, bis = date.fromisoformat(a.von), date.fromisoformat(a.bis)
        if a.person.startswith("kontingent:") or a.name.startswith(("Kontingent", "Gästegruppe")):
            continue
        gruppe = zp.gruppe_von(a.massnahme, "Reha")
        if gruppe == "Gast" and any(v <= bis and von <= b for v, b in zeit.get(a.zimmer, [])):
            continue                                   # steht schon bei seiner Gruppe
        miete = ""
        if gruppe == "Mieter" or a.person.startswith("mv:"):
            gruppe, nach = "Mieter", a.name.split(",")[0].split()[-1].lower() if a.name else ""
            mv = next((m for m in vertraege if m.zimmer == a.zimmer and m.von <= bis and von <= m.bis and (
                m.person == a.person or m.nachname.lower() in a.name.lower() or nach == m.nachname.lower())), None)
            miete = str(Decimal(str(mv.miete))) if mv else ""
        erg.append(Aufenthalt(schluessel(a.name, von), a.zimmer, a.name, gruppe, von, bis, a.art == "belegt",
                              a.name.lower() in tiere, miete))
    for g in gruppen:
        for i, z in enumerate(g.zimmer):
            erg.append(Aufenthalt(f"gruppe|{g.id}|{i}", z["zid"], f"Gästegruppe {g.name}", "Gast", g.von, g.bis))
    return erg, betten


def erloese(stand, von: date, bis: date, heute: date | None = None) -> Erloese:
    """Erlöse des aktiven Standorts für die Nächte [von, bis)."""
    d = _roh()
    auf, betten = aufenthalte_laden(stand)
    aus = ausnahmen(d)
    je = {a.schluessel: aus["gruppe|" + a.schluessel.split("|")[1]] for a in auf if a.schluessel.startswith("gruppe|")
          and "gruppe|" + a.schluessel.split("|")[1] in aus}
    return rechnen(auf, betten, raten(d), von, bis, heute or date.today(), aus | je, set(plus_zimmer(d)))
