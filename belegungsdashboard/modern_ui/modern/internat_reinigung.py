"""4.16: Reinigungskosten aus der Belegung des Internats – Wasserhygiene bei Leerstand und Grundreinigung nach Auszügen.

* **Wasserhygiene (Leerstandsspülung):** Ein Zimmer ist leer, wenn kein Bett belegt oder geplant ist (Sperrung,
  Renovierung und „unbewohnbar“ zählen als leer – das Wasser steht trotzdem; ein Doppelzimmer erst, wenn beide
  Betten frei sind). Gespült wird am Tag *Leerstandsbeginn + Schwelle*, danach alle *Intervall* Tage, solange das
  Zimmer leer ist. Vergangene Tage = Ist, kommende = Prognose laut Planung.
* **Grundreinigung nach Auszügen:** aus ``zimmerplan.reinigungen`` (Auszugsreinigungen – Ränder des Pivot-Zeitraums
  und nahtlose Verlängerungen zählen dort schon nicht). Zählweise je Zimmer und Auszugstag (Standard) oder je Person;
  Satz je Zimmerkategorie (Einzelzimmer, Doppelzimmer, Gästezimmer, Mieter-Apartment).
* **Je Standort** gerechnet (Zimmerdaten liegen je Standort) und im 15-Minuten-Takt als Monatswerte in den
  gemeinsamen Ordner gelegt (``importe/gr_internat_<Standort>.json``) – die Reinigungskosten zeigen so alle Standorte.

Einstellungen in den Einstellungen der Gebäudereinigung (``gr_einstellungen.json``, Admin):
``wasserhygiene`` {schwelle_tage, intervall_tage, preis, flurbad_ausnehmen}, ``grundreinigung`` {saetze, zaehlweise},
``internat_abrechnung`` (beides als eigene Zeilen in der Monatsabrechnung). Rein bis auf Lesen/Schreiben.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

KATEGORIEN = {"einzel": "Einzelzimmer", "doppel": "Doppelzimmer", "gaeste": "Gästezimmer", "mieter": "Mieter-Apartment"}
ZAEHLWEISE = {"zimmer_tag": "je Zimmer und Auszugstag", "person": "je ausziehender Person"}
STANDARD_WH = {"schwelle_tage": 7, "intervall_tage": 7, "preis": "", "flurbad_ausnehmen": True,
               "preis_gaeste": "", "stundensatz": "", "minuten": 0}   # 4.26: Preis = Stundensatz × Minuten ÷ 60                 # 4.24: eigener Preis je Spülung für Gästezimmer (leer = wie alle)
STANDARD_GR = {"saetze": {k: "" for k in KATEGORIEN}, "zaehlweise": "zimmer_tag"}
RUECKBLICK_TAGE = 400                  # so weit zurück wird ein laufender Leerstand gesucht
ABLAGE = "importe/gr_internat_{kurz}.json"
KONTINGENT = "kontingent:"


# ---- Einstellungen (rein) ---------------------------------------------------------------------------------------------

def _betrag(w) -> str:
    """„12,50“ → "12.50"; leer bleibt leer (= Satz fehlt). Fehler → ValueError."""
    s = str(w if w is not None else "").strip().replace("€", "").replace(" ", "")
    if not s:
        return ""
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError(f"„{w}“ ist kein Betrag.") from exc
    if d < 0 or d > 100000:
        raise ValueError(f"Betrag {w} liegt außerhalb 0–100.000 €.")
    return betrag_text(d)


def betrag_text(d: Decimal) -> str:
    """4.26: Satz mit bis zu 4 Nachkommastellen (Verträge nennen z. B. 17,375 €), mindestens 2. Rein."""
    d = Decimal(d).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if d == d.quantize(Decimal("0.01")):
        return str(d.quantize(Decimal("0.01")))
    return f"{d:f}".rstrip("0")


def wh_norm(w: dict | None) -> dict:
    w = {**STANDARD_WH, **(w or {})}
    try:
        s, i = int(w["schwelle_tage"]), int(w["intervall_tage"])
    except (TypeError, ValueError) as exc:
        raise ValueError("Wasserhygiene: bitte ganze Tage angeben.") from exc
    if not 1 <= s <= 365 or not 1 <= i <= 90:
        raise ValueError("Wasserhygiene: Schwelle 1–365 Tage, Intervall 1–90 Tage.")
    try:
        minuten = int(w.get("minuten") or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("Wasserhygiene: Minuten je Spülung als ganze Zahl angeben.") from exc
    if not 0 <= minuten <= 240:
        raise ValueError("Wasserhygiene: 0–240 Minuten je Spülung.")
    stunde = _betrag(w.get("stundensatz", ""))
    preis = _betrag(w["preis"])
    if stunde and minuten:                             # 4.26: Abrechnung nach Stunden laut Vertrag
        preis = betrag_text(Decimal(stunde) * minuten / 60)
    return {"schwelle_tage": s, "intervall_tage": i, "preis": preis,
            "flurbad_ausnehmen": bool(w["flurbad_ausnehmen"]), "preis_gaeste": _betrag(w.get("preis_gaeste", "")),
            "stundensatz": stunde, "minuten": minuten}


def gr_norm(g: dict | None) -> dict:
    g = g or {}
    saetze = {k: _betrag((g.get("saetze") or {}).get(k, "")) for k in KATEGORIEN}
    zw = g.get("zaehlweise") or "zimmer_tag"
    if zw not in ZAEHLWEISE:
        raise ValueError("Unbekannte Zählweise.")
    return {"saetze": saetze, "zaehlweise": zw}


def einstellungen(e: dict | None = None, monat: str = "") -> tuple[dict, dict, bool]:
    """(Wasserhygiene, Grundreinigung, in Abrechnung) – kaputte Werte fallen auf den Standard zurück. Ohne ``e`` die
    Sätze, die im Monat gelten (4.27, leer = heute)."""
    if e is None:                                      # 4.22: Sätze stehen unter Reinigung → Reinigungskosten
        from . import reinigungskosten_kern as rk

        sz = rk.saetze(monat)
        return sz["wasserhygiene"], sz["grundreinigung"], bool(rk.roh_lesen().get("internat_abrechnung", True))
    try:
        wh = wh_norm(e.get("wasserhygiene"))
    except ValueError:
        wh = dict(STANDARD_WH)
    try:
        gg = gr_norm(e.get("grundreinigung"))
    except ValueError:
        gg = {"saetze": dict(STANDARD_GR["saetze"]), "zaehlweise": "zimmer_tag"}
    return wh, gg, bool(e.get("internat_abrechnung", True))


# ---- Wasserhygiene (rein) ---------------------------------------------------------------------------------------------

def leer_phasen(belegt: list[tuple[date, date]], von: date, bis: date) -> list[tuple[date, date]]:
    """Leere Zeiträume zwischen ``von`` und ``bis`` (je einschließlich). ``belegt``: (von, bis) der Personen-Belegungen
    (bis = letzter Tag im Zimmer; der Tag danach ist der erste leere Tag). Rein."""
    tage = (bis - von).days + 1
    if tage <= 0:
        return []
    besetzt = [False] * tage
    for a, b in belegt:
        i0, i1 = max(0, (a - von).days), min(tage - 1, (b - von).days)
        for i in range(i0, i1 + 1):
            besetzt[i] = True
    erg, start = [], None
    for i, x in enumerate(besetzt):
        if not x and start is None:
            start = i
        elif x and start is not None:
            erg.append((von + timedelta(days=start), von + timedelta(days=i - 1)))
            start = None
    if start is not None:
        erg.append((von + timedelta(days=start), bis))
    return erg


def spueltermine(leer_von: date, leer_bis: date, schwelle: int, intervall: int) -> list[date]:
    """Spülungen in einem Leerstand: Beginn + Schwelle, dann alle ``intervall`` Tage, solange leer. Rein."""
    erg, t = [], leer_von + timedelta(days=schwelle)
    while t <= leer_bis:
        erg.append(t)
        t += timedelta(days=intervall)
    return erg


@dataclass
class WhZeile:
    zimmer: str
    leer_seit: date
    leer_bis: date                   # Ende des Leerstands (höchstens Monatsende)
    termine: list[date]
    ist: int
    prognose: int
    offen_ende: bool = False         # Leerstand geht über das Monatsende hinaus


def monat_grenzen(jahr: int, monat: int) -> tuple[date, date]:
    a = date(jahr, monat, 1)
    return a, (date(jahr + (monat == 12), monat % 12 + 1, 1) - timedelta(days=1))


def wasserhygiene_zimmer(zid: str, belegt: list[tuple[date, date]], jahr: int, monat: int, schwelle: int,
                         intervall: int, heute: date) -> list[WhZeile]:
    """Spülungen eines Zimmers im Monat (ein Eintrag je Leerstand mit mindestens einer Spülung im Monat). Rein."""
    m_von, m_bis = monat_grenzen(jahr, monat)
    erg = []
    for a, b in leer_phasen(belegt, m_von - timedelta(days=RUECKBLICK_TAGE), m_bis):
        if b < m_von:
            continue
        im = [t for t in spueltermine(a, b, schwelle, intervall) if m_von <= t <= m_bis]
        if not im:
            continue
        ist = sum(1 for t in im if t <= heute)
        erg.append(WhZeile(zid, a, b, im, ist, len(im) - ist, b >= m_bis))
    return erg


# ---- Grundreinigung (rein) --------------------------------------------------------------------------------------------

def kategorie(z, mieter_haeuser: set[str]) -> str:
    if getattr(z, "gaeste", False):
        return "gaeste"
    if z.haus in mieter_haeuser:
        return "mieter"
    return "doppel" if (z.betten or 1) > 1 else "einzel"


@dataclass
class GrZeile:
    tag: date
    zimmer: str
    kategorie: str
    anzahl: int
    satz: str                         # "" = Satz fehlt
    betrag: str                       # "" = nicht berechenbar
    ist: bool
    grund: str = "Auszug"             # 4.24: Auszug | Vorbereiten | Grund der von Hand eingetragenen Reinigung


def grundreinigung_zeilen(reinigungen: list, jahr: int, monat: int, saetze: dict, zaehlweise: str, heute: date,
                          mieter_haeuser: set[str]) -> list[GrZeile]:
    """Aus ``zimmerplan.Reinigung``-Einträgen die Auszugsreinigungen des Monats (Kontingent-Blockierungen sind keine
    Auszüge). Rein."""
    m_von, m_bis = monat_grenzen(jahr, monat)
    erg = []
    for r in reinigungen:
        if not (m_von <= r.tag <= m_bis):
            continue
        aus = [b for b in r.auszug if not str(getattr(b, "person", "") or "").startswith(KONTINGENT)]
        von_hand = str(getattr(r, "manuell", "") or "")
        vorb = bool(getattr(r, "vorbereiten", False))
        if not aus and not von_hand and not vorb:      # 4.24: auch von Hand eingetragene und Vorbereiten
            continue
        k = kategorie(r.zimmer, mieter_haeuser)
        if k == "mieter" and not aus and not von_hand:  # 4.26.3: Mieter-Apartments nur nach dem Auszug
            continue
        n = 1 if zaehlweise == "zimmer_tag" or not aus else len(aus)
        satz = saetze.get(k, "")
        betrag = str((Decimal(satz) * n).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if satz else ""
        grund = "Auszug" if aus else (von_hand or "Vorbereiten")
        erg.append(GrZeile(r.tag, r.zimmer.id, k, n, satz, betrag, r.tag <= heute, grund))
    return erg


# ---- Monatswerte eines Standorts --------------------------------------------------------------------------------------

@dataclass
class Monat:
    standort: str
    monat: str                                                 # JJJJ-MM
    stand: str                                                 # wann gerechnet
    wh: list[dict] = field(default_factory=list)
    gr: list[dict] = field(default_factory=list)
    wh_anzahl: int = 0
    wh_ist: int = 0
    wh_betrag: str = ""
    gr_anzahl: int = 0
    gr_betrag: str = ""
    gr_fehlt: list[str] = field(default_factory=list)          # Kategorien ohne Satz
    je_kategorie: dict = field(default_factory=dict)           # {kat: {"anzahl", "betrag"}}
    uh: list[dict] = field(default_factory=list)               # 4.25: Unterhaltsreinigung je Zimmer und Woche
    uh_anzahl: int = 0


def unterhalt_wochen(belegt: list[tuple[date, date]], jahr: int, monat: int, grund_tage: set[date],
                     heute: date) -> list[tuple[date, bool]]:
    """4.25: Wochen (Montag liegt im Monat), in denen das Zimmer an mindestens einem Tag bewohnt ist – je Woche eine
    Unterhaltsreinigung. Eine Woche mit Grundreinigung zählt nicht (die Grundreinigung ersetzt sie). Rückgabe:
    [(Montag, Ist?)]; Ist = der Montag ist schon erreicht. Rein."""
    m_von, m_bis = monat_grenzen(jahr, monat)
    mo = m_von + timedelta(days=(7 - m_von.weekday()) % 7)
    erg = []
    while mo <= m_bis:
        so = mo + timedelta(days=6)
        if any(a <= so and b >= mo for a, b in belegt) and not any(mo <= t <= so for t in grund_tage):
            erg.append((mo, mo <= heute))
        mo += timedelta(days=7)
    return erg


def _ist_mieter(b) -> bool:
    """4.25.1: Mieter (Gruppe aus der Maßnahme, z. B. „Miete Goslar“) – sie reinigen selbst. Rein."""
    from belegung import zimmerplan as zp

    try:
        return zp.belegung_gruppe(b) == "Mieter"
    except Exception:                                  # noqa: BLE001
        return "miet" in f"{getattr(b, 'massnahme', '')}".lower()


def _ohne_mieter(lage, zid: str) -> list[tuple[date, date]]:
    """Bewohnt-Zeiträume eines Zimmers ohne Mieter (für die Unterhaltsreinigung)."""
    return [(b.von, b.bis) for b in lage.belegungen.get(zid, []) if b.art in ("belegt", "geplant")
            and not _ist_mieter(b)]


def _personen(lage, zid: str) -> list[tuple[date, date]]:
    return [(b.von, b.bis) for b in lage.belegungen.get(zid, []) if b.art in ("belegt", "geplant")]


def berechnen(stand, jahr: int, monat: int, heute: date | None = None, e: dict | None = None,
              standort: str = "") -> Monat:
    """Wasserhygiene und Grundreinigung eines Monats für den geladenen Zimmerplan (``zimmerplan.laden()``)."""
    from belegung import speicher
    from belegung import zimmerplan as zp

    heute = heute or date.today()
    wh_e, gr_e, _ab = einstellungen(e, f"{jahr}-{monat:02d}")
    lage = stand.lage
    m = Monat(standort, f"{jahr}-{monat:02d}", datetime.now().isoformat(timespec="minutes"))
    for zid, z in sorted(lage.zimmer.items()):
        if not z.aktiv or (wh_e["flurbad_ausnehmen"] and z.nur_maenner):
            continue
        for w in wasserhygiene_zimmer(zid, _personen(lage, zid), jahr, monat, wh_e["schwelle_tage"],
                                      wh_e["intervall_tage"], heute):
            m.wh.append({**asdict(w), "leer_seit": w.leer_seit.isoformat(), "leer_bis": w.leer_bis.isoformat(),
                         "termine": [t.isoformat() for t in w.termine],
                         "kategorie": "gaeste" if getattr(z, "gaeste", False) else ""})   # 4.24: Gästezimmer
    m.wh_anzahl = sum(len(w["termine"]) for w in m.wh)
    m.wh_ist = sum(w["ist"] for w in m.wh)
    if wh_e["preis"]:
        m.wh_betrag = str((Decimal(wh_e["preis"]) * m.wh_anzahl).quantize(Decimal("0.01")))
    m_von, m_bis = monat_grenzen(jahr, monat)
    zpv = getattr(stand, "zimmer_pivot", None)
    try:
        am_anreisetag = bool(speicher.einstellungen().get("reinigung_anreisetag", False))
    except Exception:                                  # noqa: BLE001
        am_anreisetag = False
    rs = zp.reinigungen(lage, m_von, m_bis, zpv.zeitraum[1] if zpv else None, zpv.zeitraum[0] if zpv else None,
                        am_anreisetag)                 # 4.24: mit den von Hand eingetragenen Reinigungen
    mieter_haeuser = {h for h, _e in zp.ERLAUBT.get("Mieter", [])}
    zeilen = grundreinigung_zeilen(rs, jahr, monat, gr_e["saetze"], gr_e["zaehlweise"], heute, mieter_haeuser)
    m.gr = [{**asdict(g), "tag": g.tag.isoformat()} for g in zeilen]
    m.gr_anzahl = sum(g.anzahl for g in zeilen)
    m.gr_fehlt = sorted({g.kategorie for g in zeilen if not g.satz})
    if zeilen and not m.gr_fehlt:
        m.gr_betrag = str(sum((Decimal(g.betrag) for g in zeilen), Decimal(0)).quantize(Decimal("0.01")))
    for k in KATEGORIEN:
        gs = [g for g in zeilen if g.kategorie == k]
        if gs:
            m.je_kategorie[k] = {"anzahl": sum(g.anzahl for g in gs),
                                 "betrag": str(sum((Decimal(g.betrag) for g in gs), Decimal(0)).quantize(Decimal("0.01")))
                                 if all(g.betrag for g in gs) else ""}
    je_grund: dict[str, set[date]] = {}                # 4.25: Unterhaltsreinigung der bewohnten Zimmer
    for g in zeilen:
        je_grund.setdefault(g.zimmer, set()).add(g.tag)
    for zid, z in sorted(lage.zimmer.items()):
        if not z.aktiv or kategorie(z, mieter_haeuser) == "mieter":   # 4.25.1: Mieter reinigen selbst
            continue
        for mo, ist in unterhalt_wochen(_ohne_mieter(lage, zid), jahr, monat, je_grund.get(zid, set()), heute):
            m.uh.append({"zimmer": zid, "woche_ab": mo.isoformat(), "ist": ist,
                         "kategorie": kategorie(z, mieter_haeuser)})
    m.uh_anzahl = len(m.uh)
    return m


# ---- Ablage für alle Standorte (Takt) ---------------------------------------------------------------------------------

def monate_um(heute: date) -> list[tuple[int, int]]:
    """Vormonat, laufender und nächster Monat."""
    erg = []
    for d in (-1, 0, 1):
        j, mo = heute.year, heute.month + d
        if mo == 0:
            j, mo = j - 1, 12
        elif mo == 13:
            j, mo = j + 1, 1
        erg.append((j, mo))
    return erg


def ablegen(heute: date | None = None) -> str:
    """Monatswerte des aktiven Standorts in den gemeinsamen Ordner legen (Takt). Nie eine Ausnahme nach außen."""
    import json
    import os
    import tempfile

    from belegung import zimmerplan as zp

    from . import netz_kern, standort_kern

    heute = heute or date.today()
    kurz = standort_kern.aktiv().kurz
    stand = zp.laden()
    daten = {"standort": kurz, "stand": datetime.now().isoformat(timespec="minutes"),
             "monate": {f"{j}-{m:02d}": asdict(berechnen(stand, j, m, heute, standort=kurz)) for j, m in monate_um(heute)}}
    try:                                               # 4.22: Planleistungen für die Gebäudereinigung
        plan_ablegen(daten["monate"], kurz, heute)
    except Exception:                                  # noqa: BLE001 – der alte Weg bleibt
        import logging

        logging.getLogger(__name__).exception("Planleistungen nicht abgelegt")
    p = netz_kern.basis() / ABLAGE.format(kurz=kurz)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    except BaseException:
        from pathlib import Path

        Path(tmp).unlink(missing_ok=True)
        raise
    return f"Internat-Reinigung {kurz} abgelegt"


def reinigungsliste_erledigt() -> tuple[dict, str]:
    """4.24: Abgehakte Reinigungen der Reinigungsliste des aktiven Standorts ({"Zimmer|Tag": Zeit}, „seit“)."""
    try:
        from belegung import reinigungsliste as rl

        d = rl.erledigt()
    except Exception:                                  # noqa: BLE001
        return {}, ""
    return d, str(d.get("__seit__", ""))


def _internat_erledigt(zid: str, tag: str, erl: dict, seit: str) -> str:
    """Zeitpunkt des Abhakens in der Reinigungsliste – "" wenn nicht abgehakt. Vor dem Start der Liste („seit“) gilt
    eine Reinigung als erledigt, außer sie wurde bewusst wieder geöffnet. Rein."""
    k = f"{zid}|{tag}"
    if k in erl:
        return erl[k]
    if seit and tag < seit and f"!{k}" not in erl:
        return f"{tag}T00:00"
    return ""


def plan_posten(m: dict, standort: str, heute: date, erl: dict | None = None, seit: str = "") -> list[dict]:
    """4.22: Planleistungen eines Monats (aus :func:`berechnen` als dict) für die Gebäudereinigung – je Spülung und je
    Grundreinigung eine Zeile mit fester Kennung, ohne Namen und ohne Preise. Rein."""
    from . import reinigung_austausch as ra
    from .kern import kurz

    erg = []
    erl = erl or {}
    for w in m.get("wh", []):
        for t in w["termine"]:
            erg.append({"id": ra.posten_id("wasserhygiene", standort, w["zimmer"], t), "art": "wasserhygiene",
                        "standort": standort, "zimmer": w["zimmer"], "zimmer_kurz": kurz(w["zimmer"]), "datum": t,
                        "menge": 1, "leer_seit": w["leer_seit"], "prognose": t > heute.isoformat(),
                        "kategorie": w.get("kategorie", "")})
    for u in m.get("uh", []):                          # 4.25: Unterhaltsreinigung je Zimmer und Woche
        erg.append({"id": ra.posten_id("unterhalt", standort, u["zimmer"], u["woche_ab"]), "art": "unterhalt",
                    "standort": standort, "zimmer": u["zimmer"], "zimmer_kurz": kurz(u["zimmer"]),
                    "datum": u["woche_ab"], "menge": 1, "kategorie": u.get("kategorie", ""),
                    "prognose": u["woche_ab"] > heute.isoformat()})
    for g in m.get("gr", []):
        erg.append({"id": ra.posten_id("grundreinigung", standort, g["zimmer"], g["tag"]), "art": "grundreinigung",
                    "standort": standort, "zimmer": g["zimmer"], "zimmer_kurz": kurz(g["zimmer"]), "datum": g["tag"],
                    "menge": int(g["anzahl"]), "kategorie": g["kategorie"],
                    "kategorie_text": KATEGORIEN.get(g["kategorie"], g["kategorie"]),
                    "prognose": g["tag"] > heute.isoformat(), "grund": g.get("grund", "Auszug"),
                    "internat_erledigt": _internat_erledigt(g["zimmer"], g["tag"], erl, seit)})
    return erg


def plan_ablegen(monate: dict[str, dict], standort: str, heute: date, jetzt: datetime | None = None) -> int:
    """4.22: ``plan_<Standort>.json`` schreiben – die gerechneten Monate neu, ältere Monate bleiben (bis 13 Monate
    zurück), damit auch vergangene Monate abrechenbar bleiben. Rückgabe: Anzahl Planleistungen."""
    from . import reinigung_austausch as ra

    name = ra.PLAN.format(st=standort)
    alt = ra.lesen(name, ra.pruefen_plan).daten or {}
    behalten = set(ra.monate_zurueck(heute)) - set(monate)
    posten = [p for p in alt.get("posten", []) if p["datum"][:7] in behalten]
    erl, seit = reinigungsliste_erledigt()
    for mon in sorted(monate):
        posten += plan_posten(monate[mon], standort, heute, erl, seit)
    ra.schreiben(name, {"schema": ra.PLAN_SCHEMA, "quelle": "Internat", "standort": standort,
                        "erzeugt": ra.jetzt_iso(jetzt), "monate": sorted(set(monate) | behalten),
                        "posten": sorted(posten, key=lambda p: (p["datum"], p["id"]))})
    try:                                               # 5.0: fällige Reinigungen ins Auftragsbuch (feste Nummern)
        from . import reinigung_auftraege

        reinigung_auftraege.eintragen(posten, monate, standort, heute, jetzt)
    except Exception:                                  # noqa: BLE001 – die Planleistungen sind geschrieben
        import logging

        logging.getLogger(__name__).exception("Auftragsbuch nicht fortgeschrieben")
    return len(posten)


def abgelegt(standorte, monat: str) -> dict[str, dict]:
    """{Standort: Monatswerte} aus der Ablage – fehlt ein Standort/Monat, fehlt er im Ergebnis."""
    import json

    from . import netz_kern

    erg = {}
    for st in standorte:
        p = netz_kern.basis() / ABLAGE.format(kurz=st)
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if monat in (d.get("monate") or {}):
            erg[st] = d["monate"][monat] | {"stand": d.get("stand", "")}
    return erg


def summen(standorte, monat: str) -> dict[str, dict]:
    """Für die Abrechnung: {Standort: {"wasserhygiene": Decimal, "grundreinigung": Decimal, "hinweis": str}}."""
    erg = {}
    for st, d in abgelegt(standorte, monat).items():
        hinweis = []
        if d.get("wh_anzahl") and not d.get("wh_betrag"):
            hinweis.append("Preis je Spülung fehlt")
        if d.get("gr_fehlt"):
            hinweis.append("Satz fehlt: " + ", ".join(KATEGORIEN.get(k, k) for k in d["gr_fehlt"]))
        erg[st] = {"wasserhygiene": Decimal(d.get("wh_betrag") or 0), "grundreinigung": Decimal(d.get("gr_betrag") or 0),
                   "hinweis": "; ".join(hinweis), "stand": d.get("stand", "")}
    return erg
