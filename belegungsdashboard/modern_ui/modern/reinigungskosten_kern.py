"""4.22: Reinigungskosten des Internats – die zusammengeführte Monatsaufstellung (Reinigung → Reinigungskosten).

Gesamt = reguläre Reinigung (Turnus) + Grundreinigung + Wasserhygiene + Sonderreinigung
         − Abzüge (nicht erbrachte Leistungen) − freigegebener Malus

* **Grundreinigung / Wasserhygiene** kommen aus den Planleistungen des Internats (``plan_<Standort>.json``) mit den
  Sätzen dieser Seite. Gezählt wird, was die Gebäudereinigung als **erledigt bestätigt** hat (Einstellung
  ``nur_bestaetigt``, Standard an); unbestätigte vergangene stehen als „offen“ mit eigener Summe daneben, kommende als
  „Prognose“, „entfallen“ zählt nie.
* **Turnus, Sonderreinigung, Abzüge, Malus** kommen aus der Rückmeldung der Gebäudereinigung (``rueckmeldung.json``).
  Sonderreinigung = erledigtes Ticket, im Monat der Erledigung, erst nach Abnahme „in Ordnung“ (``sonder_nach_abnahme``);
  Preis am Ticket, sonst Pauschalsatz je Kategorie. Malus **nur** mit Status „freigegeben“ und Abrechnungsmonat = Monat
  – alles andere wird ignoriert, auch wenn es in der Datei stünde.
* Jede Zeile: Art, Datum, Standort, Ort (Zimmer/Raum), Kennung (Planleistung, T-…, R-…, M-…), Menge, Satz, Betrag,
  Status, Quelle. Beträge als Decimal, je Zeile auf den Cent gerundet; fehlt ein Satz, steht „Satz fehlt“ (nie 0 €).
* **Monat abschließen** friert die Aufstellung ein (``abschluss/<JJJJ-MM>.json``). Was danach für einen
  abgeschlossenen Monat noch dazukommt (spät bestätigt oder abgenommen), erscheint im laufenden Monat als „Nachtrag“.

Kostensätze: ``importe/modern_reinigungskosten.json`` im gemeinsamen Datenordner (einmalig aus den Einstellungen der
Gebäudereinigung übernommen). Rein bis auf Lesen/Schreiben.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import reinigung_austausch as ra

SAETZE_DATEI = "importe/modern_reinigungskosten.json"
BLOECKE = {"turnus": "Unterhaltsreinigung Liegenschaft (Raumbuch, ohne Zimmer)",
           "unterhalt": "Unterhaltsreinigung Zimmer (1× pro Woche, bewohnt)",
           "grundreinigung": "Grundreinigung laut Reinigungsliste",
           "wasserhygiene": "Wasserhygiene (Leerstand)", "sonder": "Sonderreinigung / Zusatzleistungen",
           "abzuege": "Abzüge: nicht erbrachte Leistungen", "malus": "Malus (freigegeben)"}
MINUS = ("abzuege", "malus")
STATUS = {"gezaehlt": "abgerechnet", "offen": "offen – nicht bestätigt", "prognose": "Prognose",
          "entfallen": "entfallen", "abnahme": "wartet auf Abnahme", "satz_fehlt": "Satz fehlt",
          "nachtrag": "Nachtrag"}
SONDER_KATEGORIEN = {"sanitaer": "Sanitär", "gemeinschaft": "Gemeinschaftsfläche", "zimmer": "Zimmer",
                     "sonderreinigung": "Sonderreinigung", "sonstiges": "Sonstiges"}
STANDARD = {"sonder": {"standard": "", "je_kategorie": {k: "" for k in SONDER_KATEGORIEN}},
            "nur_bestaetigt": True, "sonder_nach_abnahme": True}


HINWEIS_SATZ = "Für einige Leistungen fehlt ein Kostensatz"


def D(x) -> Decimal:
    return Decimal(str(x)) if x not in ("", None) else Decimal(0)


def r2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)       # 4.26: kaufmännisch (17,375 → 17,38)


# ---- Kostensätze -----------------------------------------------------------------------------------------------------

def _pfad():
    from . import netz_kern

    return netz_kern.basis() / SAETZE_DATEI


def roh_lesen() -> dict:
    """Gespeicherte Sätze ungeprüft – ohne Datei die Werte aus den Einstellungen der Gebäudereinigung (4.16)."""
    roh: dict = {}
    try:
        p = _pfad()
        if p.exists():
            roh = json.loads(p.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        roh = {}
    try:
        from . import gebaeudereinigung_kern as gr

        e = gr.einstellungen()
    except Exception:                                  # noqa: BLE001
        e = {}
    if not roh:
        roh = {"wasserhygiene": e.get("wasserhygiene"), "grundreinigung": e.get("grundreinigung")}
    return {**roh, "internat_abrechnung": e.get("internat_abrechnung", True)}


def _aus_roh(roh: dict) -> dict:
    """Geprüfte Sätze aus der Datei, ohne Preisstände – kaputte Werte fallen auf den Standard zurück."""
    from . import internat_reinigung as ir

    wh, gg, _ab = ir.einstellungen(roh)
    s = roh.get("sonder") or {}
    try:
        sonder = {"standard": ir._betrag(s.get("standard", "")),
                  "je_kategorie": {k: ir._betrag((s.get("je_kategorie") or {}).get(k, "")) for k in SONDER_KATEGORIEN}}
    except ValueError:
        sonder = json.loads(json.dumps(STANDARD["sonder"]))
    try:
        uh_satz = ir._betrag((roh.get("unterhalt") or {}).get("satz", ""))
    except ValueError:
        uh_satz = ""
    zrg = roh.get("zimmer_raumgruppen")
    return {"wasserhygiene": wh, "grundreinigung": gg, "sonder": sonder, "unterhalt": {"satz": uh_satz},
            "zimmer_raumgruppen": [str(x) for x in zrg] if isinstance(zrg, list) else None,
            "nur_bestaetigt": bool(roh.get("nur_bestaetigt", True)),
            "wh_laut_plan": bool(roh.get("wh_laut_plan", True)),
            "sonder_nach_abnahme": bool(roh.get("sonder_nach_abnahme", True))}


# ---- Preisstände (4.27): die Datei selbst ist der Stand „von Anfang an“, ``preisstaende`` [{ab, preise}] lösen ihn ab

ANFANG = "anfang"
_MONAT = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")
_WH_PREISE = ("preis", "preis_gaeste", "stundensatz", "minuten")


def preise_von(s: dict) -> dict:
    """Nur die Preise (keine Regeln wie Schwelle, Zählweise, Schalter) – sie haben ein „gültig ab“. Rein."""
    return json.loads(json.dumps({"grundreinigung": s["grundreinigung"]["saetze"],
                                  "wasserhygiene": {k: s["wasserhygiene"].get(k, "") for k in _WH_PREISE},
                                  "unterhalt": s["unterhalt"]["satz"], "sonder": s["sonder"]}))


def _mit_preisen(s: dict, preise: dict) -> dict:
    from . import internat_reinigung as ir

    p = preise or {}
    so = p.get("sonder") or {}
    return {**s,
            "grundreinigung": ir.gr_norm({**s["grundreinigung"], "saetze": p.get("grundreinigung")}),
            "wasserhygiene": ir.wh_norm({**s["wasserhygiene"], **{k: (p.get("wasserhygiene") or {}).get(k, "")
                                                                  for k in _WH_PREISE}}),
            "unterhalt": {"satz": ir._betrag(p.get("unterhalt", ""))},
            "sonder": {"standard": ir._betrag(so.get("standard", "")),
                       "je_kategorie": {k: ir._betrag((so.get("je_kategorie") or {}).get(k, ""))
                                        for k in SONDER_KATEGORIEN}}}


def _staende(roh: dict) -> list[dict]:
    """Lesbare Preisstände, ältester zuerst."""
    erg = []
    for x in roh.get("preisstaende") or []:
        if isinstance(x, dict) and _MONAT.match(str(x.get("ab", ""))) and isinstance(x.get("preise"), dict):
            erg.append(x)
    return sorted(erg, key=lambda x: x["ab"])


def _stand_fuer(staende: list[dict], monat: str) -> dict | None:
    return next((x for x in reversed(staende) if x["ab"] <= monat), None)


def saetze(monat: str = "") -> dict:
    """Alle Sätze, wie sie im Monat (JJJJ-MM, leer = heute) gelten: {wasserhygiene, grundreinigung, sonder, unterhalt,
    …}. Fehlt die Datei, die Werte aus den Einstellungen der Gebäudereinigung (4.16). 4.27: ``ab`` nennt den
    Preisstand („anfang“ oder JJJJ-MM)."""
    roh = roh_lesen()
    s = _aus_roh(roh)
    x = _stand_fuer(_staende(roh), monat or f"{date.today():%Y-%m}")
    if x is None:
        return {**s, "ab": ANFANG}
    try:
        return {**_mit_preisen(s, x["preise"]), "ab": x["ab"]}
    except (ValueError, TypeError, AttributeError):    # von Hand beschädigt: lieber „Satz fehlt“ als alter Preis
        return {**_mit_preisen(s, {}), "ab": x["ab"]}


def preisstaende() -> list[str]:
    """[„anfang“, JJJJ-MM …] – ältester zuerst."""
    return [ANFANG] + [x["ab"] for x in _staende(roh_lesen())]


def stand_text(ab: str) -> str:
    return "von Anfang an" if ab == ANFANG else f"ab {ab[5:7]}/{ab[:4]}"


def _roh_streng() -> dict:
    """Zum Schreiben (unter der Sperre): eine unlesbare Datei darf nie mit Leerem überschrieben werden."""
    p = _pfad()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError) as exc:
        raise ValueError("Die Datei der Kostensätze ist gerade nicht lesbar – bitte gleich noch einmal.") from exc


def _saetze_schreiben(basis: dict, staende: list[dict], roh: dict) -> None:
    d = {k: v for k, v in basis.items() if k != "ab"}
    d["preisstaende"] = sorted(staende, key=lambda x: x["ab"])
    if roh.get("vorgabe_id"):                          # 4.26.2: Vorgabe bleibt „erledigt“
        d["vorgabe_id"] = roh["vorgabe_id"]
    d["geaendert"] = ra.jetzt_iso()
    ra._atomar(_pfad(), d)


VORGABE = Path(__file__).resolve().parent.parent / "vorgaben" / "reinigungskosten.json"


def vorgabe_uebernehmen(pfad: Path | None = None) -> str:
    """4.26.2: Kostensätze aus ``modern_ui/vorgaben/reinigungskosten.json`` einmalig übernehmen – die Datei liegt nur im
    ausgelieferten Paket (nie im Repository, echte Vertragspreise). Füllt nur leere Sätze, überschreibt nie
    Eingetragenes; je Vorgabe (``id``) genau einmal. Rückgabe: Text oder "" (nichts zu tun)."""
    from . import internat_reinigung as ir
    from . import netz_kern

    pfad = pfad or VORGABE
    try:
        v = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    vid = str(v.get("id") or "")
    if not vid:
        return ""
    with netz_kern.sperre():
        try:
            datei = json.loads(_pfad().read_text(encoding="utf-8")) if _pfad().exists() else {}
        except (OSError, ValueError):
            return ""                                  # kaputte Datei nie überschreiben
        if (datei or {}).get("vorgabe_id") == vid:
            return ""
        s = _aus_roh(roh_lesen())                      # die Vorgabe füllt den Preisstand „von Anfang an“
        neu = []
        gs = s["grundreinigung"]["saetze"]
        for k, w in ((v.get("grundreinigung") or {}).get("saetze") or {}).items():
            if k in gs and not gs[k] and w:
                gs[k] = ir._betrag(str(w))
                neu.append(f"Grundreinigung {ir.KATEGORIEN[k]}")
        wv = v.get("wasserhygiene") or {}
        wh = s["wasserhygiene"]
        if not wh.get("preis") and not wh.get("stundensatz") and wv.get("stundensatz"):
            s["wasserhygiene"] = ir.wh_norm({**wh, "stundensatz": str(wv["stundensatz"]),
                                             "minuten": int(wv.get("minuten") or 0)})
            neu.append("Wasserhygiene")
        us = (v.get("unterhalt") or {}).get("satz")
        if us and not s["unterhalt"]["satz"]:
            s["unterhalt"] = {"satz": ir._betrag(str(us))}
            neu.append("Unterhaltsreinigung Zimmer")
        _saetze_schreiben(s, _staende(datei or {}), {"vorgabe_id": vid})
    return ("Kostensätze aus der Vorgabe übernommen: " + ", ".join(neu)) if neu else ""


_ZIMMER_RG = re.compile(r"zimmer|wohn|apartment|appartement|schlaf", re.I)


def zimmer_raumgruppen(raumgruppen: dict, sz: dict | None = None) -> set[str]:
    """4.25: Raumgruppen des Raumbuchs, die Zimmer sind (ihre Unterhaltsreinigung rechnet das Internat je bewohnter
    Woche) – eingestellt oder erkannt an der Bezeichnung („Teilnehmerzimmer“, „Wohnraum“ …). Rein."""
    gew = (sz or {}).get("zimmer_raumgruppen")
    if gew is not None:
        return set(gew)
    return {k for k, v in (raumgruppen or {}).items() if _ZIMMER_RG.search(f"{v.get('bezeichnung', '')} {k}")}


def saetze_setzen(werte: dict, ab: str = "") -> str:
    """Nur Admin (Gebäudereinigung). Prüft alles, speichert alles oder nichts. 4.27: Preise gelten für den Preisstand
    ``ab`` – JJJJ-MM (neu oder vorhanden), „anfang“ oder leer = der heute gültige wird berichtigt. Regeln (Schwelle,
    Zählweise, Schalter, Raumgruppen) gelten immer für alle Monate."""
    from . import gr_zugriff as gz
    from . import internat_reinigung as ir
    from . import netz_kern

    gz.pruefen("admin", "Die Kostensätze ändern")
    if ab and ab != ANFANG and not _MONAT.match(ab):
        raise ValueError("Gültig ab: bitte einen Monat wählen.")
    with netz_kern.sperre():
        datei = _roh_streng()
        basis, staende = _aus_roh(roh_lesen()), _staende(datei)
        if not ab:
            x = _stand_fuer(staende, f"{date.today():%Y-%m}")
            ab = x["ab"] if x else ANFANG
        vorher = basis if ab == ANFANG else saetze(ab)
        s = json.loads(json.dumps({k: v for k, v in vorher.items() if k != "ab"}))
        if "wasserhygiene" in werte:
            s["wasserhygiene"] = ir.wh_norm(werte["wasserhygiene"])
        if "grundreinigung" in werte:
            s["grundreinigung"] = ir.gr_norm(werte["grundreinigung"])
        if "sonder" in werte:
            w = werte["sonder"] or {}
            s["sonder"] = {"standard": ir._betrag(w.get("standard", "")),
                           "je_kategorie": {k: ir._betrag((w.get("je_kategorie") or {}).get(k, ""))
                                            for k in SONDER_KATEGORIEN}}
        if "unterhalt" in werte:
            s["unterhalt"] = {"satz": ir._betrag((werte["unterhalt"] or {}).get("satz", ""))}
        if "zimmer_raumgruppen" in werte:
            w = werte["zimmer_raumgruppen"]
            s["zimmer_raumgruppen"] = None if w is None else sorted({str(x) for x in w})
        for k in ("nur_bestaetigt", "sonder_nach_abnahme", "wh_laut_plan"):
            if k in werte:
                s[k] = bool(werte[k])
        geaendert = preise_von(s) != preise_von(vorher)
        if ab == ANFANG:
            _saetze_schreiben(s, staende, datei)
        else:
            if geaendert:                              # gleiche Preise → kein neuer Stand
                staende = [x for x in staende if x["ab"] != ab] + [{"ab": ab, "preise": preise_von(s)}]
            _saetze_schreiben(_mit_preisen(s, preise_von(basis)), staende, datei)
    return "Kostensätze gespeichert" + (f" – Preise gelten {stand_text(ab)}" if geaendert and ab != ANFANG else "")


def preisstand_loeschen(ab: str) -> str:
    """Nur Admin: einen Preisstand entfernen – es gilt wieder der davor. Abgeschlossene Monate bleiben unberührt."""
    from . import gr_zugriff as gz
    from . import netz_kern

    gz.pruefen("admin", "Die Kostensätze ändern")
    with netz_kern.sperre():
        datei = _roh_streng()
        staende = _staende(datei)
        if ab not in [x["ab"] for x in staende]:
            raise ValueError("Diesen Preisstand gibt es nicht (mehr).")
        _saetze_schreiben(_aus_roh(datei), [x for x in staende if x["ab"] != ab], datei)
    return f"Preisstand {stand_text(ab)} gelöscht"


preisstand_loeschen.recht, preisstand_loeschen.ohne_rueckgaengig = "gr_admin", True
saetze_setzen.recht, saetze_setzen.ohne_rueckgaengig = "gr_admin", True


# ---- Aufstellung (rein) ----------------------------------------------------------------------------------------------

@dataclass
class Zeile:
    block: str
    datum: str
    standort: str
    ort: str
    kennung: str
    text: str
    menge: int = 1
    satz: str = ""
    betrag: str = ""               # "" = nicht berechenbar
    status: str = "gezaehlt"
    quelle: str = ""
    ausloeser: str = ""            # 5.0: Auszug, Leerstand seit …, Ticket … (für den Einzelnachweis)
    kategorie: str = ""            # 4.26.1: Zimmerart (Grundreinigung/Wasserhygiene) bzw. Sonder-Kategorie


@dataclass
class Aufstellung:
    monat: str
    standorte: list[str]
    zeilen: list[Zeile] = field(default_factory=list)
    summen: dict = field(default_factory=dict)        # {block: str}
    offen: dict = field(default_factory=dict)         # {block: str} – unbestätigt/ohne Abnahme
    prognose: dict = field(default_factory=dict)
    fehlt: dict = field(default_factory=dict)         # {block: Anzahl ohne Satz}
    gesamt: str = "0.00"
    hinweise: list[str] = field(default_factory=list)
    stand_internat: dict = field(default_factory=dict)  # {Standort: Stand-Text}
    stand_reinigung: str = ""
    reinigung_da: bool = False
    abgeschlossen: dict = field(default_factory=dict)   # {am, von} wenn eingefroren (alle gezeigten Standorte)
    geschlossen: dict = field(default_factory=dict)     # 4.27: {Standort: {am, von}} – je Standort abgeschlossen

    def zu_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def aus_dict(d: dict) -> "Aufstellung":
        a = Aufstellung(d["monat"], list(d.get("standorte") or []))
        for k in ("summen", "offen", "prognose", "fehlt", "gesamt", "hinweise", "stand_internat", "stand_reinigung",
                  "reinigung_da", "abgeschlossen", "geschlossen"):
            if k in d:
                setattr(a, k, d[k])
        a.zeilen = [Zeile(**z) for z in d.get("zeilen") or []]
        return a


def _monat_von(s: str) -> str:
    return (s or "")[:7]


def _plan_zeilen(plan: dict, bestaetigt: dict, monat: str, st: str, sz: dict, heute: date,
                 nur_bestaetigt: bool) -> list[Zeile]:
    from .reinigung_auftraege import ausloeser

    erg = []
    for p in plan.get("posten", []):
        if _monat_von(p["datum"]) != monat:
            continue
        b = bestaetigt.get(p["id"]) or {}
        vergangen = p["datum"] <= heute.isoformat()
        if p["art"] == "unterhalt":                    # 4.25: bewohntes Zimmer, 1× pro Woche – laut Plan
            satz = (sz.get("unterhalt") or {}).get("satz", "")
            text = f"Woche ab {p['datum'][8:10]}.{p['datum'][5:7]}. – bewohnt"
            erledigt = b.get("status") == "erledigt" or vergangen
        elif p["art"] == "grundreinigung":
            satz = sz["grundreinigung"]["saetze"].get(p.get("kategorie", ""), "")
            grund = p.get("grund") or "Auszug"
            text = (f"Grundreinigung {p.get('kategorie_text') or p.get('kategorie', '')}".strip()
                    + ("" if grund == "Auszug" else f" · {grund}"))
            erledigt = b.get("status") == "erledigt" or bool(p.get("internat_erledigt")) or (not nur_bestaetigt
                                                                                            and vergangen)
            if p.get("internat_erledigt") and b.get("status") != "erledigt":
                text += " · in der Reinigungsliste abgehakt"
        else:
            wh = sz["wasserhygiene"]
            satz = (wh.get("preis_gaeste") or wh["preis"]) if p.get("kategorie") == "gaeste" else wh["preis"]
            text = ("Spülung Gästezimmer" if p.get("kategorie") == "gaeste" else "Spülung") + " (Leerstand" + (
                f" seit {p['leer_seit'][8:10]}.{p['leer_seit'][5:7]}." if p.get("leer_seit") else "") + ")"
            erledigt = b.get("status") == "erledigt" or (sz.get("wh_laut_plan", True) and vergangen)
        menge = int(p.get("menge", 1))
        betrag = str(r2(D(satz) * menge)) if satz else ""
        if b.get("status") == "entfallen":
            status = "entfallen"
        elif erledigt:
            status = "gezaehlt" if satz else "satz_fehlt"
        elif p["datum"] > heute.isoformat():
            status = "prognose"
        else:
            status = "offen"
        erg.append(Zeile(p["art"], p["datum"], st, p.get("zimmer_kurz") or p.get("zimmer", ""), p["id"],
                         text + (f" · bestätigt {b['am'][8:10]}.{b['am'][5:7]}." if b.get("am") else ""), menge, satz,
                         betrag, status, "Internat", ausloeser(p), p.get("kategorie", "")))
    return erg


def _sonder_zeile(t: dict, sz: dict, nach_abnahme: bool) -> Zeile:
    preis, quelle = t.get("preis") or "", "Preis am Ticket"
    if not preis:
        preis = (sz["sonder"]["je_kategorie"].get(t.get("kategorie", ""), "") or sz["sonder"]["standard"])
        quelle = "Pauschalsatz" if preis else ""
    status = "gezaehlt" if preis else "satz_fehlt"
    if nach_abnahme and t.get("abnahme") != "ok":
        status = "abnahme"
    return Zeile("sonder", t.get("erledigt", "")[:10], t["standort"], t.get("raum_text") or t.get("raum", ""), t["id"],
                 (SONDER_KATEGORIEN.get(t.get("kategorie", ""), "") + " · " if t.get("kategorie") else "")
                 + (t.get("beschreibung") or "")[:90], 1, preis, str(r2(D(preis))) if preis else "", status,
                 "Gebäudereinigung" + (f" ({quelle})" if quelle else ""), kategorie=t.get("kategorie", ""))


def _abzug_zeile(x: dict) -> Zeile:
    return Zeile("abzuege", x.get("leistungsdatum", "")[:10], x["standort"], x.get("raum_text") or x.get("raum", ""),
                 x["id"], (x.get("beschreibung") or "")[:90] + (f" (Ticket {x['ticket']})" if x.get("ticket") else ""),
                 1, "", str(r2(D(x.get("betrag")))), "gezaehlt", "Gebäudereinigung")


def rechnen(monat: str, standorte: list[str], plaene: dict[str, ra.Gelesen], rueck: ra.Gelesen, sz: dict,
            heute: date, abschluesse: dict[str, dict] | None = None, jetzt: datetime | None = None,
            sz_fuer=None) -> Aufstellung:
    """Die Aufstellung eines Monats. ``plaene`` {Standort: Gelesen}, ``rueck`` Gelesen der Rückmeldung,
    ``abschluesse`` {Monat: {Standort: eingefrorene Aufstellung als dict}} – für Nachträge; ``sz_fuer(monat)`` liefert
    die Sätze eines früheren Monats (4.27, sonst ``sz``). Rein."""
    a = Aufstellung(monat, list(standorte))
    r = rueck.daten or {}
    a.reinigung_da = rueck.daten is not None
    a.stand_reinigung = ra.alter_text(rueck, jetzt)
    if not a.reinigung_da:
        a.hinweise.append("Noch keine Daten aus der Gebäudereinigung – gezeigt werden nur die internen Kosten "
                          "(Grundreinigung laut Reinigungsliste, Wasserhygiene laut Plan).")
    elif rueck.veraltet(jetzt):
        a.hinweise.append(f"Die Daten der Gebäudereinigung sind älter als {ra.VERALTET_STUNDEN} Stunden "
                          f"({a.stand_reinigung}).")
    bestaetigt = {x["posten_id"]: x for x in r.get("erledigt", [])}
    for st in standorte:
        g = plaene.get(st) or ra.Gelesen(None)
        a.stand_internat[st] = ra.alter_text(g, jetzt)
        if g.daten is None:
            a.hinweise.append(f"{st}: noch keine Planleistungen des Internats (wird am PC des Standorts gerechnet).")
            continue
        a.zeilen += _plan_zeilen(g.daten, bestaetigt, monat, st, sz, heute, sz["nur_bestaetigt"])
        t = ((r.get("turnus") or {}).get(monat) or {}).get(st)
        if t:
            for gb in t.get("gebaeude") or [{"name": "alle Gebäude", "raeume": t.get("raeume", 0),
                                              "betrag": t.get("betrag", "0")}]:
                a.zeilen.append(Zeile("turnus", f"{monat}-01", st, gb["name"], f"Turnus {monat}",
                                      f"{gb.get('raeume', 0)} Räume laut Raumbuch"
                                      + (f" (ohne {gb['ohne_zimmer']} Zimmer)" if gb.get("ohne_zimmer") else ""),
                                      1, "", str(r2(D(gb["betrag"]))),
                                      "gezaehlt", "Gebäudereinigung (Raumbuch)"))
    sts = set(standorte)
    for t in r.get("sonder", []):
        if t["standort"] in sts and _monat_von(t.get("erledigt", "")) == monat:
            a.zeilen.append(_sonder_zeile(t, sz, sz["sonder_nach_abnahme"]))
    for x in r.get("abzuege", []):
        if x["standort"] in sts and _monat_von(x.get("leistungsdatum", "")) == monat:
            a.zeilen.append(_abzug_zeile(x))
    for m in r.get("malus", []):
        if m.get("status") != "freigegeben" or m["standort"] not in sts or m.get("abrechnungsmonat") != monat:
            continue                                   # nur freigegeben – Vorschläge/verworfene mindern nie
        bezug = ", ".join(x for x in (m.get("reklamation"), m.get("ticket")) if x)
        a.zeilen.append(Zeile("malus", (m.get("freigegeben_am") or "")[:10], m["standort"], m.get("raum_text") or
                              m.get("raum", ""), m["id"], (m.get("text") or "")[:90] + (f" (zu {bezug})" if bezug else ""),
                              1, "", str(r2(D(m.get("betrag")))), "gezaehlt",
                              "Gebäudereinigung (freigegeben" + (f" von {m['rolle']}" if m.get("rolle") else "") + ")"))
    _nachtraege(a, plaene, r, sz_fuer or (lambda _m: sz), heute, abschluesse or {})
    _summieren(a)
    return a


def _folgemonat(monat: str) -> str:
    j, m = int(monat[:4]), int(monat[5:7])
    return f"{j + m // 12}-{m % 12 + 1:02d}"


GUTSCHRIFT = "|Gutschrift"


def _gutschriften(zu: dict, monat: str, entfallen: dict, schon: set[str]) -> list[Zeile]:
    """4.28.1: Abzüge, die mit dem Abschluss ``monat`` abgezogen wurden und danach entfallen sind (nachgeholt oder
    storniert) – als negativer Abzug. Rein."""
    erg = []
    for z in zu[monat].get("zeilen", []):
        x = entfallen.get(z["kennung"])
        kennung = z["kennung"] + GUTSCHRIFT
        if x is None or z["block"] != "abzuege" or z.get("status") not in ("gezaehlt", "nachtrag") or kennung in schon:
            continue
        erg.append(Zeile("abzuege", x.get("am") or z["datum"], z["standort"], z["ort"], kennung,
                         f"Gutschrift: Abzug aus {monat[5:7]}/{monat[:4]} entfällt ({x.get('grund', '')}) – {z['kennung']}",
                         1, "", str(r2(-D(z["betrag"]))), "nachtrag", "Gebäudereinigung"))
    return erg


def _nachtraege(a: Aufstellung, plaene: dict, r: dict, sz_fuer, heute: date, abschluesse: dict) -> None:
    """Was zu einem abgeschlossenen Monat erst danach zählbar wurde, kommt je Standort in den nächsten noch offenen
    Monat (4.27) – und wird mit ihm abgeschlossen, also genau einmal abgerechnet. Preise des Leistungsmonats."""
    if a.monat > heute.isoformat()[:7] or not abschluesse:
        return
    bestaetigt = {x["posten_id"]: x for x in r.get("erledigt", [])}
    entfallen = {x["id"]: x for x in r.get("abzuege_entfallen") or [] if isinstance(x, dict) and x.get("id")}
    for st in a.standorte:
        zu = {mon: x[st] for mon, x in abschluesse.items() if st in x}
        schon = {z["kennung"] for snap in zu.values() for z in snap.get("zeilen", [])
                 if z.get("status") in ("gezaehlt", "nachtrag")}
        for mon in sorted(zu):
            ziel = _folgemonat(mon)
            while ziel in zu:
                ziel = _folgemonat(ziel)
            if ziel != a.monat:
                continue
            sz, neu = sz_fuer(mon), []
            g = plaene.get(st)
            if g is not None and g.daten is not None:
                neu += _plan_zeilen(g.daten, bestaetigt, mon, st, sz, heute, sz["nur_bestaetigt"])
            neu += [_sonder_zeile(t, sz, sz["sonder_nach_abnahme"]) for t in r.get("sonder", [])
                    if t["standort"] == st and _monat_von(t.get("erledigt", "")) == mon]
            neu += [_abzug_zeile(x) for x in r.get("abzuege", [])         # 4.28: Abzug erst nach dem Abschluss erfasst
                    if x["standort"] == st and _monat_von(x.get("leistungsdatum", "")) == mon]
            for z in neu:
                if z.status == "gezaehlt" and z.kennung not in schon:
                    z.status, z.text = "nachtrag", f"Nachtrag {mon[5:7]}/{mon[:4]}: {z.text}"
                    a.zeilen.append(z)
            a.zeilen += _gutschriften(zu, mon, entfallen, schon)


def _ohne_satz(z: Zeile) -> bool:
    return z.block not in MINUS and z.block != "turnus" and (
        z.status == "satz_fehlt" or (not z.betrag and z.status != "entfallen"))


def fehlende_saetze(a: Aufstellung) -> list[tuple[str, int]]:
    """4.26.1: Welche Kostensätze fehlen – [(Satz, Anzahl Positionen)], in Blockreihenfolge. Rein."""
    from . import internat_reinigung as ir

    zaehler: dict[str, int] = {}
    for z in a.zeilen:
        if not _ohne_satz(z):
            continue
        if z.block == "unterhalt":
            t = "Unterhaltsreinigung Zimmer – € je Zimmer und Woche"
        elif z.block == "grundreinigung":
            t = "Grundreinigung " + ir.KATEGORIEN.get(z.kategorie, "(Zimmerart unbekannt)")
        elif z.block == "wasserhygiene":
            t = "Wasserhygiene – € je Spülung"
        elif z.block == "sonder":
            t = "Sonderreinigung – Pauschalsatz" + (f" {SONDER_KATEGORIEN[z.kategorie]}"
                                                    if z.kategorie in SONDER_KATEGORIEN else "")
        else:
            t = BLOECKE.get(z.block, z.block)
        zaehler[t] = zaehler.get(t, 0) + z.menge
    return list(zaehler.items())


def _summieren(a: Aufstellung) -> None:
    zaehlt = ("gezaehlt", "nachtrag")
    for b in BLOECKE:
        zs = [z for z in a.zeilen if z.block == b]
        a.summen[b] = str(r2(sum((D(z.betrag) for z in zs if z.status in zaehlt and z.betrag), Decimal(0))))
        a.offen[b] = str(r2(sum((D(z.betrag) for z in zs if z.status in ("offen", "abnahme") and z.betrag),
                                Decimal(0))))
        a.prognose[b] = str(r2(sum((D(z.betrag) for z in zs if z.status == "prognose" and z.betrag), Decimal(0))))
        a.fehlt[b] = sum(z.menge for z in zs if _ohne_satz(z))
    plus = sum((D(a.summen[b]) for b in BLOECKE if b not in MINUS), Decimal(0))
    minus = sum((D(a.summen[b]) for b in MINUS), Decimal(0))
    a.gesamt = str(r2(plus - minus))
    if any(a.fehlt.values()):
        a.hinweise.append(HINWEIS_SATZ + " – sie sind nicht im Gesamtbetrag (Reinigungskosten → Kostensätze).")
    a.zeilen.sort(key=lambda z: (list(BLOECKE).index(z.block), z.standort, z.datum, z.ort, z.kennung))


# ---- Lesen + Abschluss -----------------------------------------------------------------------------------------------

def _abschluss_lesen(p: Path) -> dict | None:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and d.get("monat") else None
    except (OSError, ValueError):
        return None


def _auszug(snap: dict, st: str) -> dict:
    """Aus einem alten Abschluss über mehrere Standorte (bis 4.26) den Teil eines Standorts. Rein."""
    if list(snap.get("standorte") or []) == [st]:
        return snap
    a = Aufstellung.aus_dict({**snap, "standorte": [st], "zeilen": [z for z in snap.get("zeilen") or []
                                                                    if z.get("standort") == st],
                              "stand_internat": {k: v for k, v in (snap.get("stand_internat") or {}).items()
                                                 if k == st},
                              "hinweise": []})
    _summieren(a)
    return a.zu_dict()


def abschluesse() -> dict[str, dict]:
    """{Monat: {Standort: eingefrorene Aufstellung}} – je Standort eine Datei (4.27); die alten je Monat gelten weiter."""
    erg: dict[str, dict] = {}
    try:
        dateien = sorted(ra.gemeinsam("abschluss").glob("*.json"))
    except OSError:
        return {}
    for p in dateien:                                  # „2027-02.json“ (alt) kommt vor „2027-02_GS.json“
        snap = _abschluss_lesen(p)
        if snap is not None:
            for st in snap.get("standorte") or []:
                erg.setdefault(snap["monat"], {})[st] = _auszug(snap, st)
    return erg


def abschluss(monat: str, st: str) -> dict | None:
    return abschluesse().get(monat, {}).get(st)


def aufstellung(monat: str, standorte: list[str], heute: date | None = None) -> Aufstellung:
    """Für die Seite: abgeschlossene Standorte eingefroren, die übrigen frisch aus den Austauschdateien (4.27 je
    Standort). Nie eine Ausnahme."""
    heute = heute or date.today()
    alle = abschluesse()
    zu = {st: alle[monat][st] for st in standorte if st in alle.get(monat, {})}
    offen = [st for st in standorte if st not in zu]
    geschlossen = {st: dict(x.get("abgeschlossen") or {}) for st, x in zu.items()}
    if not offen and len(zu) == 1:
        a = Aufstellung.aus_dict(next(iter(zu.values())))
        a.geschlossen = geschlossen
        return a
    a = Aufstellung(monat, list(standorte))
    if offen:
        plaene = {st: ra.lesen(ra.PLAN.format(st=st), ra.pruefen_plan) for st in offen}
        a = rechnen(monat, offen, plaene, ra.lesen(ra.RUECK, ra.pruefen_rueck), saetze(monat), heute, alle,
                    sz_fuer=saetze)
        if not zu:
            return a
        a.standorte = list(standorte)
        a.hinweise = [h for h in a.hinweise if not h.startswith(HINWEIS_SATZ)]      # kommt beim Summieren wieder
    for x in zu.values():
        b = Aufstellung.aus_dict(x)
        a.zeilen += b.zeilen
        a.stand_internat.update(b.stand_internat)
        if not offen:
            a.stand_reinigung, a.reinigung_da = b.stand_reinigung, b.reinigung_da
    a.geschlossen = geschlossen
    if not offen:
        letzter = max(geschlossen.values(), key=lambda g: g.get("am", ""))
        a.abgeschlossen = dict(letzter)
    _summieren(a)
    return a


def _abschluss_pfad(monat: str, st: str) -> Path:
    return ra.gemeinsam(ra.ABSCHLUSS.format(monat=f"{monat}_{st}"))


def abschliessen(monat: str, standorte: list[str], heute: date | None = None) -> str:
    """Monat je Standort einfrieren (Vorgesetzte, 4.27). Nur vergangene Monate; ein zweites Mal nicht. Standorte ohne
    Planleistungen des Internats bleiben offen – sonst würde mit 0 € abgeschlossen."""
    from . import gr_zugriff as gz
    from . import netz_kern

    gz.pruefen("vorgesetzt", "Einen Monat abschließen")
    heute = heute or date.today()
    mt = f"{monat[5:7]}/{monat[:4]}"
    if monat >= heute.isoformat()[:7]:
        raise ValueError("Abschließen geht erst, wenn der Monat vorbei ist.")
    with netz_kern.sperre():
        alt = ra.gemeinsam(ra.ABSCHLUSS.format(monat=monat))
        if alt.exists() and _abschluss_lesen(alt) is None:
            raise ValueError(f"Der vorhandene Abschluss {mt} ist nicht lesbar – bitte gleich noch einmal.")
        zu = abschluesse().get(monat, {})
        offen = [st for st in standorte if st not in zu and not _abschluss_pfad(monat, st).exists()]
        if not offen:
            raise ValueError(f"{mt} ist schon abgeschlossen.")
        ohne = [st for st in offen if monat not in ((ra.lesen(ra.PLAN.format(st=st), ra.pruefen_plan).daten or {}).get(
            "monate") or [])]
        offen = [st for st in offen if st not in ohne]
        if not offen:
            raise ValueError(f"{mt}: Für {', '.join(ohne)} liegen keine Planleistungen des Internats vor – "
                             "INNternat zuerst am Standort öffnen.")
        fertig = [aufstellung(monat, [st], heute) for st in offen]
        summe = Decimal(0)
        for a in fertig:
            a.abgeschlossen = {"am": ra.jetzt_iso(), "von": netz_kern.wer()}
            ra._atomar(_abschluss_pfad(monat, a.standorte[0]), a.zu_dict())
            summe += D(a.gesamt)
    return (f"{mt} abgeschlossen für {', '.join(offen)} – Gesamt {str(r2(summe)).replace('.', ',')} €"
            + (f"; offen bleibt {', '.join(ohne)} (keine Planleistungen)" if ohne else ""))


def abschluss_aufheben(monat: str, st: str) -> str:
    """Nur Admin – z. B. nach einem Fehler in den Sätzen, je Standort (4.27). Die Datei wird in eine Sicherung
    umbenannt; aus einem alten Abschluss über mehrere Standorte bleiben die anderen abgeschlossen."""
    from . import gr_zugriff as gz
    from . import netz_kern

    gz.pruefen("admin", "Einen Monatsabschluss aufheben")
    mt = f"{monat[5:7]}/{monat[:4]}"
    with netz_kern.sperre():
        alle = abschluesse()
        if st not in alle.get(monat, {}):
            raise ValueError("Dieser Monat ist für den Standort nicht abgeschlossen.")
        abgezogen = {z["kennung"] for z in alle[monat][st].get("zeilen", []) if z.get("block") == "abzuege"}
        for mon in sorted(alle):                       # sonst würde ein Nachtrag doppelt abgerechnet
            if mon > monat and any(z.get("status") == "nachtrag" and (
                    z["kennung"].removesuffix(GUTSCHRIFT) in abgezogen if z["kennung"].endswith(GUTSCHRIFT)
                    else _monat_von(z.get("datum", "")) == monat) for z in alle[mon].get(st, {}).get("zeilen", [])):
                raise ValueError(f"In {mon[5:7]}/{mon[:4]} sind Nachträge aus {mt} abgerechnet – bitte zuerst "
                                 f"{mon[5:7]}/{mon[:4]} aufheben.")
        bak = f"_aufgehoben_{datetime.now():%Y%m%d%H%M%S}.bak"
        alt = ra.gemeinsam(ra.ABSCHLUSS.format(monat=monat))
        snap = _abschluss_lesen(alt) if alt.exists() else None
        if snap is not None and st in (snap.get("standorte") or []):
            for x in snap["standorte"]:
                if x != st and not _abschluss_pfad(monat, x).exists():
                    ra._atomar(_abschluss_pfad(monat, x), _auszug(snap, x))
            alt.rename(alt.with_name(monat + bak))
        p = _abschluss_pfad(monat, st)
        if p.exists():
            p.rename(p.with_name(f"{monat}_{st}{bak}"))
    return f"Abschluss {mt} für {st} aufgehoben"


abschliessen.recht, abschliessen.ohne_rueckgaengig = "gr_vorgesetzt", True
abschluss_aufheben.recht, abschluss_aufheben.ohne_rueckgaengig = "gr_admin", True


# ---- Excel -----------------------------------------------------------------------------------------------------------

def excel(pfad, a: Aufstellung) -> None:
    import openpyxl
    from openpyxl.styles import Font

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Übersicht"
    ws.append([f"Reinigungskosten {a.monat[5:7]}/{a.monat[:4]}", ", ".join(a.standorte)])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(["Block", "Abgerechnet €", "Offen €", "Prognose €", "ohne Satz"])
    for b, t in BLOECKE.items():
        v = -1 if b in MINUS else 1
        ws.append([("− " if v < 0 else "+ ") + t, float(D(a.summen.get(b))) * v, float(D(a.offen.get(b))),
                   float(D(a.prognose.get(b))), a.fehlt.get(b, 0)])
    ws.append(["= Gesamt", float(D(a.gesamt))])
    ws.append([])
    ws.append(["Stand Gebäudereinigung", a.stand_reinigung])
    for st, s in a.stand_internat.items():
        ws.append([f"Stand Internat {st}", s])
    for st, g in (a.geschlossen or ({", ".join(a.standorte): a.abgeschlossen} if a.abgeschlossen else {})).items():
        ws.append([f"Abgeschlossen {st}", f"{g.get('am', '')} {g.get('von', '')}"])
    d = wb.create_sheet("Positionen")
    d.append(["Block", "Datum", "Standort", "Ort", "Kennung", "Text", "Menge", "Satz €", "Betrag €", "Status",
              "Quelle"])
    for z in a.zeilen:
        d.append([BLOECKE[z.block], z.datum, z.standort, z.ort, z.kennung, z.text, z.menge,
                  float(D(z.satz)) if z.satz else None, float(D(z.betrag)) if z.betrag else None,
                  STATUS.get(z.status, z.status), z.quelle])
    for w in (ws, d):
        for c in w[1 if w is d else 3]:
            c.font = Font(bold=True)
    wb.save(pfad)


def excel_speichern(monat: str, standorte: list[str]) -> tuple[str, object]:
    from . import export_ziel as ez

    a = aufstellung(monat, standorte)
    name = f"Reinigungskosten_{monat}.xlsx"
    pfad = ez.speichern(name, lambda p: excel(p, a))
    return f"Excel gespeichert: {pfad.name}{ez.hinweis(pfad, name)}", pfad
