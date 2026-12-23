"""1.95: Gebäudereinigung (gesamt) – eigenständiges Programm in INNternat. Rein bis auf Lesen/Schreiben.

Nachbau der Web-App „Reinigungsmanagement“ (Next.js/PostgreSQL) in Python – ohne Datenbank-Server, ohne Node.js:
* **Raumbuch** aus der Kalkulationsmappe (Excel): Blätter „<Gebäude> R“ (ohne „Raumliste Gesamt R“) ab Zeile 5,
  Raumgruppen aus „Raumgruppen_Bezeichnungen“ ab Zeile 3. Gebäude → Standort über Namens-Präfixe (längster Treffer).
  Turnus (x-mal wöchentlich mit Wochentagen oder frei), Reinigungstage/Jahr, Status (aktiv, vorübergehend/dauerhaft
  inaktiv).
* **Kosten je Reinigung** = Fläche ÷ LKZ × Stundenverrechnungssatz (LKZ Müll bei „nur Müll“, Satz des Raums vor dem
  allgemeinen). Monatlich = × Reinigungstage/Jahr ÷ 12. Malus = Kostenbasis × Prozent (kaufmännisch auf 2 Stellen).
* **Tickets** (Sonderaufträge) mit Dringlichkeit, Status, Auftragswert, Protokoll; erledigt/storniert → nach einem
  Monat im Archiv.
* **Reklamationen**: Mangel · Unterhaltsreinigung nicht erbracht (Abzug = Kosten je Reinigung × Anzahl) · Ticket
  nicht erbracht (Abzug = Ticketpreis). Frist 24/48 h; abgelaufen → **Verwarnung** (Nachfrist, Snapshot mit
  Verwarnungs-Prozent) → **Malus** (Snapshot mit Malus-Prozent). Statt eines Hintergrunddienstes prüft
  ``eskalieren`` beim Öffnen (idempotent).
* **Abrechnung** je Monat und Standort: Turnus-Pauschale + erledigte Tickets mit Preis − Abzüge (weder erfüllt noch
  storniert; Ticket-Abzug nur, wenn das Ticket abgerechnet wurde) − Malus.

Gespeichert unternehmensweit (alle Standorte) im gemeinsamen Datenordner: ``importe/gr_raumbuch.json``,
``importe/gr_vorgaenge.json``, ``importe/gr_einstellungen.json``.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import gr_zugriff as gz

STANDORTE = {"GS": "Goslar", "BP": "Bad Pyrmont", "WE": "Weser-Ems"}
PRAEFIXE = {"Bad Pyrmont": "BP", "Goslar": "GS", "Weser-Ems": "WE"}
RAUMBUCH, VORGAENGE, EINSTELLUNGEN = "importe/gr_raumbuch.json", "importe/gr_vorgaenge.json", "importe/gr_einstellungen.json"

RAUM_STATUS = {"aktiv": "aktiv", "temp_inaktiv": "vorübergehend inaktiv", "inaktiv": "inaktiv"}
WOCHENTAGE = {"MO": "Montag", "DI": "Dienstag", "MI": "Mittwoch", "DO": "Donnerstag", "FR": "Freitag"}
DRINGLICHKEIT = {"niedrig": "niedrig", "mittel": "mittel", "hoch": "hoch", "kritisch": "kritisch"}
TICKET_STATUS = {"offen": "offen", "in_bearbeitung": "in Bearbeitung", "reklamiert": "Reklamation",
                 "erledigt": "erledigt", "storniert": "storniert"}
TICKET_AKTIV = ("offen", "in_bearbeitung", "reklamiert")          # 4.8: noch zu erledigen
REK_STATUS = {"offen": "offen", "verwarnt": "verwarnt", "malus": "Malus", "erfuellt": "erfüllt",
              "abgelaufen": "abgelaufen", "storniert": "storniert"}
REK_AKTIV = ("offen", "verwarnt", "malus", "abgelaufen")
REK_ART = {"mangel": "Mangel / Qualität", "unterhalt": "Unterhaltsreinigung nicht erbracht",
           "ticket": "Ticket nicht erbracht", "frist": "Ticket-Frist überschritten",            # 4.8: automatisch
           "nachbesserung": "Nachbesserung nach Abnahme"}
REK_QUELLE = {"": "von Hand", "frist": "automatisch: Frist überschritten", "abnahme": "Abnahme: Nachbesserung"}
SYSTEM = "System"
KOSTEN_BASIS = {"pro_reinigung": "je Reinigung", "monatlich": "monatlich", "jaehrlich": "jährlich"}
STANDARD = {"svs": "30.00", "malus_verwarnung": "0", "malus_malus": "10", "kosten_basis": "pro_reinigung",
            "standard_frist": 24, "nachfrist_stunden": 24, "auftragnehmer": "", "auftragnehmer_mail": "",
            "auftragnehmer_telefon": "", "kontakte": {},
            "verwarnstufe": False, "malus_vier_augen": False}                  # 4.9

# Spalten (1-basiert) der Kalkulationsmappe
COL = {"hh": 2, "gebaeude": 3, "abschnitt": 4, "etage": 5, "raum_nr": 6, "bezeichnung": 7, "rg": 8, "nur_muell": 9,
       "status": 10, "boden": 11, "flaeche": 12, "glas_aussen": 13, "glas_innen": 14, "intervall": 15, "tage_jahr": 16,
       "lkz_uhr": 17, "lkz_muell": 18, "svs": 19}
RG_COL = {"code": 3, "beschreibung": 4, "intervall": 5, "tage_jahr": 6}
RG_BLATT, RAUM_START, RG_START = "Raumgruppen_Bezeichnungen", 5, 3
ARCHIV_TAGE = 30


# ---- Rechnen (wie src/lib/malus.ts) --------------------------------------------------------------------------------

def D(x) -> Decimal:
    if x is None or x == "":
        return Decimal(0)
    return x if isinstance(x, Decimal) else Decimal(str(x).replace(",", "."))


def r2(x: Decimal) -> Decimal:
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def kosten_pro_reinigung(flaeche, lkz, svs) -> Decimal:
    """Fläche [m²] ÷ LKZ [m²/h] × Stundenverrechnungssatz [€/h]; ohne gültige LKZ 0."""
    lkz = D(lkz)
    if lkz <= 0:
        return Decimal(0)
    return D(flaeche) / lkz * D(svs)


def kosten_basis(flaeche, lkz, svs, tage_jahr, basis: str) -> Decimal:
    pro = kosten_pro_reinigung(flaeche, lkz, svs)
    if basis == "monatlich":
        return pro * D(tage_jahr) / 12
    if basis == "jaehrlich":
        return pro * D(tage_jahr)
    return pro


def malus_betrag(flaeche, lkz, svs, tage_jahr, basis: str, prozent) -> Decimal:
    return r2(kosten_basis(flaeche, lkz, svs, tage_jahr, basis) * D(prozent) / 100)


def lkz_von(raum: dict):
    """Räume mit „nur Müll“ nutzen die Müll-LKZ."""
    return raum.get("lkz_muell") if raum.get("nur_muell") else raum.get("lkz_uhr")


def svs_von(raum: dict, einst: dict) -> Decimal:
    return D(raum.get("svs")) if raum.get("svs") not in (None, "") else D(einst["svs"])


def snapshot(raum: dict, einst: dict, prozent) -> dict:
    """Malus-Berechnung zum Eskalationszeitpunkt festhalten (spätere Änderungen wirken nicht rückwirkend)."""
    svs, lkz = svs_von(raum, einst), D(lkz_von(raum))
    return {"kosten_basis": einst["kosten_basis"], "flaeche": str(D(raum.get("flaeche"))), "lkz": str(lkz),
            "svs": str(svs), "kosten_pro_reinigung": str(r2(kosten_pro_reinigung(raum.get("flaeche"), lkz, svs))),
            "malus_prozent": str(D(prozent)),
            "malus_betrag": str(malus_betrag(raum.get("flaeche"), lkz, svs, raum.get("tage_jahr") or 0,
                                             einst["kosten_basis"], prozent))}


def eur(x) -> str:
    return f"{r2(D(x)):,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


# ---- Ablage (unternehmensweit, im gemeinsamen Datenordner) ---------------------------------------------------------

def _basis() -> Path:
    from . import netz_kern

    return netz_kern.basis()


def _lesen(name: str, standard):
    p = _basis() / name
    if not p.exists():
        return standard
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Datei beschädigt: {p} – bitte aus der Sicherung holen.") from exc


def _schreiben(name: str, daten) -> None:
    p = _basis() / name
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name, suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _gesperrt(fn):
    """Schreibzugriffe nacheinander – über alle PCs (Sperrdatei im Datenordner)."""
    def innen(*args, **kwargs):
        from . import netz_kern

        with netz_kern.sperre():
            return fn(*args, **kwargs)
    innen.__name__, innen.__doc__, innen.__module__ = fn.__name__, fn.__doc__, fn.__module__
    innen.ohne_rueckgaengig = True                      # eigene Dateien, nicht im INNternat-Verlauf
    return innen


def raumbuch() -> dict:
    d = _lesen(RAUMBUCH, {}) or {}
    return {"raumgruppen": d.get("raumgruppen") or {}, "raeume": d.get("raeume") or [],
            "praefixe": d.get("praefixe") or dict(PRAEFIXE), "importiert": d.get("importiert", "")}


def vorgaenge() -> dict:
    d = _lesen(VORGAENGE, {}) or {}
    return {"tickets": d.get("tickets") or [], "reklamationen": d.get("reklamationen") or [],
            "malus": d.get("malus") or [],                                    # 4.9
            "rueckmeldungen": d.get("rueckmeldungen") or [],                  # 4.11: verbuchte Formular-Antworten
            "rm_pruefen": d.get("rm_pruefen") or [],                          # 4.11: zu prüfen
            "planleistungen": d.get("planleistungen") or {},                  # 4.22: bestätigte Planleistungen
            "zaehler": {"T": 0, "R": 0, "M": 0, **(d.get("zaehler") or {})}}


def einstellungen() -> dict:
    e = dict(STANDARD)
    e.update(_lesen(EINSTELLUNGEN, {}) or {})
    return e


def _iso(t: datetime | None) -> str:
    return t.replace(microsecond=0).isoformat() if t else ""


def _zeit(s: str) -> datetime | None:
    try:
        return datetime.fromisoformat(s) if s else None
    except ValueError:
        return None


def _wer() -> str:
    try:
        from . import benutzer_kern as bk

        k = bk.aktuell()
        if k is not None:
            return k.name
    except Exception:                                     # noqa: BLE001 – Name ist Zusatz
        pass
    from . import netz_kern

    return netz_kern.benutzer() or "unbekannt"


# ---- Raumbuch-Import -------------------------------------------------------------------------------------------------

def _text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def _zahl(v) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip().replace(",", "."))
    except ValueError:
        return None


def standort_von(gebaeude: str, praefixe: dict) -> str | None:
    treffer = sorted((p for p in praefixe if gebaeude.startswith(p)), key=len, reverse=True)
    return praefixe[treffer[0]] if treffer else None


def nat(text) -> tuple:
    """1.98: natürliche Reihenfolge – „Gebäude 2“ vor „Gebäude 10“, „E9“ vor „E10“."""
    return tuple((0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", str(text or "").lower()) if t)


def raum_sort(r: dict) -> tuple:
    return (nat(r.get("gebaeude")), nat(r.get("raum_nr")))


def kostenermittlung(raeume: list[dict], einst: dict, nach: str = "gebaeude") -> list[dict]:
    """1.98: Wie die Turnus-Kosten entstehen – je Gebäude oder Raumgruppe: Räume, Fläche, Stunden je Monat
    (Fläche ÷ LKZ × Reinigungstage ÷ 12) und Kosten je Monat (× Stundensatz). Nur aktive Räume."""
    gruppen: dict[str, dict] = {}
    for r in raeume:
        if r.get("status", "aktiv") != "aktiv":
            continue
        key = r.get(nach) or "–"
        g = gruppen.setdefault(key, {"name": key, "raeume": 0, "flaeche": Decimal(0), "stunden": Decimal(0),
                                     "kosten": Decimal(0), "ohne_lkz": 0})
        lkz = D(lkz_von(r))
        g["raeume"] += 1
        g["flaeche"] += D(r.get("flaeche"))
        if lkz > 0:
            g["stunden"] += D(r.get("flaeche")) / lkz * D(r.get("tage_jahr") or 0) / 12
        else:
            g["ohne_lkz"] += 1
        g["kosten"] += raum_kosten_monat(r, einst)
    return sorted(gruppen.values(), key=lambda g: nat(g["name"]))


def raum_id(standort: str, gebaeude: str, raum_nr: str) -> str:
    return f"{standort}|{' '.join(gebaeude.split())}|{raum_nr}"


def raumbuch_lesen(pfad, praefixe: dict | None = None) -> dict:
    """Kalkulationsmappe lesen (ohne zu speichern): Raumgruppen, Räume, unaufgelöste Gebäude."""
    import openpyxl

    praefixe = praefixe or dict(PRAEFIXE)
    wb = openpyxl.load_workbook(pfad, read_only=True, data_only=True)
    try:
        if RG_BLATT not in wb.sheetnames:
            raise ValueError(f"Blatt „{RG_BLATT}“ fehlt in der Datei.")
        blaetter = [n for n in wb.sheetnames if n.endswith(" R") and n != "Raumliste Gesamt R"]
        if not blaetter:
            raise ValueError("Keine Gebäude-Raumlisten gefunden (Blattname endet auf „ R“).")
        rgs: dict[str, dict] = {}
        for zeile in wb[RG_BLATT].iter_rows(min_row=RG_START, values_only=True):
            z = list(zeile) + [None] * 8
            code = _text(z[RG_COL["code"] - 1])
            if not code:
                continue
            rgs[code] = {"code": code, "bezeichnung": _text(z[RG_COL["beschreibung"] - 1]) or code,
                         "intervall": _text(z[RG_COL["intervall"] - 1]) or "unbekannt",
                         "tage_jahr": int(_zahl(z[RG_COL["tage_jahr"] - 1]) or 0)}
        raeume, offen = [], {}
        for name in blaetter:
            blatt_geb = re.sub(r"\s+R$", "", name).strip()
            for zeile in wb[name].iter_rows(min_row=RAUM_START, values_only=True):
                z = list(zeile) + [None] * 20

                def c(k, z=z):
                    return z[COL[k] - 1]
                geb = " ".join((_text(c("gebaeude")) or blatt_geb).split())
                nr, bez, fl = _text(c("raum_nr")), _text(c("bezeichnung")), _zahl(c("flaeche"))
                if not nr or not bez or fl is None:
                    continue                                   # leere Zeile / Summenzeile
                st = standort_von(geb, praefixe)
                if not st:
                    offen[geb] = offen.get(geb, 0) + 1
                    continue
                rg = _text(c("rg")) or "UNBEKANNT"
                if rg not in rgs:
                    rgs[rg] = {"code": rg, "bezeichnung": rg, "intervall": _text(c("intervall")) or "unbekannt",
                               "tage_jahr": int(_zahl(c("tage_jahr")) or 0)}
                raeume.append({"id": raum_id(st, geb, nr), "standort": st, "gebaeude": geb, "raumgruppe": rg,
                               "hh_stelle": _text(c("hh")), "abschnitt": _text(c("abschnitt")),
                               "etage": _text(c("etage")), "raum_nr": nr, "bezeichnung": bez,
                               "nur_muell": bool(_text(c("nur_muell"))), "bodenbelag": _text(c("boden")),
                               "flaeche": fl, "glas_aussen": _zahl(c("glas_aussen")),
                               "glas_innen": _zahl(c("glas_innen")),
                               "intervall": _text(c("intervall")) or "unbekannt",
                               "tage_jahr": int(_zahl(c("tage_jahr")) or 0), "lkz_uhr": _zahl(c("lkz_uhr")),
                               "lkz_muell": _zahl(c("lkz_muell")), "svs": _zahl(c("svs"))})
    finally:
        wb.close()
    return {"raumgruppen": rgs, "raeume": raeume,
            "unaufgeloest": [{"name": k, "anzahl": v} for k, v in sorted(offen.items())]}


# ---- Stände des Raumbuchs (4.28): was für die Turnus-Kosten früherer Monate galt ----------------------------------------

STAENDE = "importe/gr_raumbuch_staende.json"
BERICHTIGEN = "berichtigen"
_MONAT = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")
_KOSTEN_FELDER = ("id", "standort", "gebaeude", "raumgruppe", "flaeche", "nur_muell", "lkz_uhr", "lkz_muell", "svs",
                  "tage_jahr", "status")


def raumbuch_staende() -> list[dict]:
    """[{ab, raeume, raumgruppen, svs, gemerkt}], ältester zuerst: Dieser Stand galt für die Monate VOR ``ab`` (bis zum
    ``ab`` des vorigen Stands). Ab dem letzten ``ab`` gilt das heutige Raumbuch."""
    return sorted((x for x in (_lesen(STAENDE, {}) or {}).get("staende") or []
                   if _MONAT.match(str(x.get("ab", ""))) and isinstance(x.get("raeume"), list)), key=lambda x: x["ab"])


def turnus_stand(monat: str, staende: list[dict], rb: dict, einst: dict) -> tuple[dict, dict]:
    """(Raumbuch, Einstellungen), wie sie im Monat (JJJJ-MM) für die Turnus-Kosten galten. Rein."""
    x = next((x for x in staende if x["ab"] > monat), None)
    if x is None:
        return rb, einst
    return ({**rb, "raeume": x["raeume"], "raumgruppen": x.get("raumgruppen") or rb.get("raumgruppen") or {}},
            {**einst, "svs": x.get("svs") or einst["svs"]})


def _kosten_bild(raeume: list[dict], svs) -> list[tuple]:
    """Alles, was die Turnus-Kosten bestimmt – zum Vergleichen."""
    return sorted(((str(r.get("id", "")), tuple(str(r.get(k) or "") for k in _KOSTEN_FELDER),
                    str(svs_von(r, {"svs": svs}))) for r in raeume))


def _stand_merken(rb: dict, svs, neu_raeume: list[dict], neu_svs, ab: str = "", heute: date | None = None) -> bool:
    """Vor dem Schreiben (unter der Sperre): den bisherigen Stand für die Monate vor ``ab`` aufheben. Leer = laufender
    Monat (Änderung von Hand), „berichtigen“ = nichts aufheben, zurückliegende offene Monate rechnen neu."""
    heute = heute or date.today()
    if ab == BERICHTIGEN or not rb["raeume"] or _kosten_bild(rb["raeume"], svs) == _kosten_bild(neu_raeume, neu_svs):
        return False
    from . import reinigung_austausch as ra

    staende = raumbuch_staende()
    if not ab:
        ab = f"{heute:%Y-%m}"
        if staende and staende[-1]["ab"] > ab:         # neuer Vertrag beginnt erst später: Änderung gilt mit ihm
            return False
    davor = [x for x in staende if x["ab"] <= ab]
    if not any(x["ab"] == ab for x in davor):
        galt = next((x for x in staende if x["ab"] > ab), None)     # was bisher in den Monaten vor ``ab`` galt
        davor.append({"ab": ab, "gemerkt": heute.isoformat(), "svs": galt["svs"] if galt else str(svs),
                      "raeume": galt["raeume"] if galt else rb["raeume"],
                      "raumgruppen": (galt or rb).get("raumgruppen") or {}})
    aeltester = ra.monate_zurueck(heute)[0]
    _schreiben(STAENDE, {"staende": [x for x in davor if x["ab"] > aeltester]})
    return True


def stand_kosten(x: dict, standorte, einst: dict) -> Decimal:
    return kosten_uebersicht(standorte, {"raeume": x["raeume"]}, {**einst, "svs": x.get("svs") or einst["svs"]})["monat"]


@gz.braucht("admin", "Raumbuch-Stände ändern")
@_gesperrt
def raumbuch_stand_loeschen(ab: str) -> str:
    """Einen aufgehobenen Stand entfernen: Die Monate davor rechnen mit dem Stand danach (Berichtigung)."""
    staende = raumbuch_staende()
    if ab not in [x["ab"] for x in staende]:
        raise ValueError("Diesen Stand gibt es nicht (mehr).")
    _schreiben(STAENDE, {"staende": [x for x in staende if x["ab"] != ab]})
    return f"Raumbuch-Stand vor {ab[5:7]}/{ab[:4]} gelöscht"


# Diese Felder bleiben beim erneuten Import erhalten (in INNternat gepflegt)
_EIGEN = ("status", "inaktiv_bis", "wochentage", "tage_woche", "turnus_gepflegt")


@gz.braucht("admin", "Das Raumbuch einlesen")
@_gesperrt
def raumbuch_importieren(pfad, heute: date | None = None, ab: str = "") -> str:
    """4.28: ``ab`` JJJJ-MM = Turnus-Kosten ab diesem Monat neu (leer = laufender Monat), „berichtigen“ = auch für
    zurückliegende offene Monate. Tickets und neue Reklamationen nutzen sofort das neue Raumbuch."""
    if ab and ab != BERICHTIGEN and not _MONAT.match(ab):
        raise ValueError("Gültig ab: bitte einen Monat wählen.")
    rb, vorher_rb = raumbuch(), raumbuch()
    neu = raumbuch_lesen(pfad, rb["praefixe"])
    alt = {r["id"]: r for r in rb["raeume"]}
    erstellt = aktualisiert = 0
    for r in neu["raeume"]:
        vorher = alt.get(r["id"])
        if vorher is None:
            r.update(status="aktiv", inaktiv_bis="", wochentage=[], tage_woche=None)
            alt[r["id"]] = r
            erstellt += 1
        else:
            gepflegt = vorher.get("turnus_gepflegt")
            for k, v in r.items():
                if k in _EIGEN or (gepflegt and k in ("intervall", "tage_jahr")):
                    continue
                vorher[k] = v
            aktualisiert += 1
    rgs = rb["raumgruppen"]
    rgs.update(neu["raumgruppen"])
    svs = einstellungen()["svs"]
    gemerkt = _stand_merken(vorher_rb, svs, list(alt.values()), svs, ab, heute)
    _schreiben(RAUMBUCH, {"raumgruppen": rgs, "raeume": sorted(alt.values(), key=lambda r: (r["standort"], *raum_sort(r))),
                          "praefixe": rb["praefixe"], "importiert": (heute or date.today()).isoformat()})
    t = f"Raumbuch eingelesen: {erstellt} neu, {aktualisiert} aktualisiert, {len(neu['raumgruppen'])} Raumgruppen"
    if gemerkt:
        m = ab or f"{heute or date.today():%Y-%m}"
        t += f" – Turnus-Kosten neu ab {m[5:7]}/{m[:4]}, davor gilt der bisherige Stand"
    da = {r["id"] for r in neu["raeume"]}
    fehlen = sum(1 for r in vorher_rb["raeume"] if r["id"] not in da and r.get("status", "aktiv") == "aktiv")
    if fehlen:
        t += f" – {fehlen} aktive Räume stehen nicht in dieser Mappe und werden weiter berechnet (ggf. auf inaktiv setzen)"
    if neu["unaufgeloest"]:
        t += (" – nicht zugeordnet: " + ", ".join(f"{u['name']} ({u['anzahl']})" for u in neu["unaufgeloest"])
              + " (Präfix in den Einstellungen zuordnen und erneut einlesen)")
    return t


@gz.braucht("admin", "Gebäude zuordnen")
@_gesperrt
def praefix_setzen(praefix: str, standort: str) -> str:
    praefix = " ".join((praefix or "").split())
    if not praefix or standort not in STANDORTE:
        raise ValueError("Bitte Präfix und Standort angeben.")
    d = _lesen(RAUMBUCH, {}) or {}
    p = d.get("praefixe") or dict(PRAEFIXE)
    p[praefix] = standort
    d["praefixe"] = p
    _schreiben(RAUMBUCH, d)
    return f"„{praefix}“ → {STANDORTE[standort]}"


# ---- Raumbuch pflegen -----------------------------------------------------------------------------------------------

def turnus_daten(modus: str, haeufigkeit: int | None, wochentage: list[str], intervall_text: str,
                 tage_jahr: int) -> dict:
    if tage_jahr is None or int(tage_jahr) < 0:
        raise ValueError("Reinigungstage/Jahr fehlt.")
    if modus == "woechentlich":
        if not haeufigkeit or not 1 <= int(haeufigkeit) <= 5:
            raise ValueError("Bitte Häufigkeit pro Woche wählen (1–5).")
        tage = [t for t in WOCHENTAGE if t in (wochentage or [])]
        if len(tage) != int(haeufigkeit):
            raise ValueError(f"Bitte genau {haeufigkeit} Wochentag(e) auswählen.")
        return {"intervall": f"{haeufigkeit}x wöchentlich ({', '.join(WOCHENTAGE[t] for t in tage)})",
                "tage_woche": int(haeufigkeit), "wochentage": tage, "tage_jahr": int(tage_jahr),
                "turnus_gepflegt": True}
    if not (intervall_text or "").strip():
        raise ValueError("Bitte einen Turnus angeben.")
    return {"intervall": intervall_text.strip(), "tage_woche": None, "wochentage": [], "tage_jahr": int(tage_jahr),
            "turnus_gepflegt": True}


@gz.braucht("admin", "Den Turnus ändern")
@_gesperrt
def turnus_setzen(raum_ids: list[str], modus: str, haeufigkeit, wochentage, intervall_text, tage_jahr) -> str:
    neu = turnus_daten(modus, haeufigkeit, wochentage, intervall_text, tage_jahr)
    d = _lesen(RAUMBUCH, {}) or {}
    ids, n = set(raum_ids), 0
    for r in d.get("raeume") or []:
        if r["id"] in ids:
            r.update(neu)
            n += 1
    if not n:
        raise ValueError("Kein Raum gefunden.")
    svs = einstellungen()["svs"]
    _stand_merken(raumbuch(), svs, d["raeume"], svs)   # 4.28: gilt ab dem laufenden Monat
    _schreiben(RAUMBUCH, d)
    return f"Turnus für {n} Raum/Räume gespeichert: {neu['intervall']}"


@gz.braucht("admin", "Den Raumstatus ändern")
@_gesperrt
def raum_status(rid: str, status: str, bis: date | None = None) -> str:
    if status not in RAUM_STATUS:
        raise ValueError("Unbekannter Status.")
    d = _lesen(RAUMBUCH, {}) or {}
    r = next((r for r in d.get("raeume") or [] if r["id"] == rid), None)
    if r is None:
        raise ValueError("Raum nicht gefunden.")
    r["status"] = status
    r["inaktiv_bis"] = bis.isoformat() if status == "temp_inaktiv" and bis else ""
    svs = einstellungen()["svs"]
    _stand_merken(raumbuch(), svs, d["raeume"], svs)   # 4.28: gilt ab dem laufenden Monat
    _schreiben(RAUMBUCH, d)
    return f"{r['raum_nr']}: {RAUM_STATUS[status]}"


def raeume_filtern(raeume: list[dict], standorte=None, raumgruppe: str = "", status: str = "", gebaeude: str = "",
                   suche: str = "") -> list[dict]:
    s = (suche or "").lower()
    return [r for r in sorted(raeume, key=raum_sort) if (not standorte or r["standort"] in standorte)
            and (not raumgruppe or r["raumgruppe"] == raumgruppe) and (not gebaeude or r["gebaeude"] == gebaeude)
            and (not status or r.get("status", "aktiv") == status)
            and (not s or s in (r["raum_nr"] + " " + r["bezeichnung"]).lower())]


def raum_kosten_monat(r: dict, einst: dict) -> Decimal:
    return kosten_basis(r.get("flaeche"), lkz_von(r), svs_von(r, einst), r.get("tage_jahr") or 0, "monatlich")


def kosten_uebersicht(standorte=None, rb: dict | None = None, einst: dict | None = None) -> dict:
    """Monatliche Turnus-Kosten je Standort aus allen aktiven Räumen."""
    rb, einst = rb or raumbuch(), einst or einstellungen()
    zeilen = []
    for st in (standorte or list(STANDORTE)):
        rs = [r for r in rb["raeume"] if r["standort"] == st and r.get("status", "aktiv") == "aktiv"]
        k = sum((raum_kosten_monat(r, einst) for r in rs), Decimal(0))
        zeilen.append({"standort": st, "name": STANDORTE.get(st, st), "raeume": len(rs), "monat": r2(k)})
    return {"zeilen": zeilen, "raeume": sum(z["raeume"] for z in zeilen),
            "monat": r2(sum((z["monat"] for z in zeilen), Decimal(0)))}


# ---- Tickets ---------------------------------------------------------------------------------------------------------

def _neue_nr(v: dict, art: str) -> str:
    v["zaehler"][art] = int(v["zaehler"].get(art, 0)) + 1
    return f"{art}-{v['zaehler'][art]:04d}"


def _preis(roh) -> str:
    s = str(roh or "").strip().replace("€", "").replace(" ", "")
    if not s:
        return ""
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        p = Decimal(s)
    except Exception as exc:                              # noqa: BLE001
        raise ValueError("Bitte einen gültigen Preis angeben.") from exc
    if p < 0:
        raise ValueError("Bitte einen gültigen Preis angeben.")
    return str(r2(p))


def _fristen_setzen(t: dict, einst: dict, start: datetime, termin: date | None = None) -> None:
    """4.8: Reaktions- und Erledigungsfrist nach Stufe und Kalender (``gr_fristen``); Wunschtermin geht vor."""
    from . import gr_fristen as gf

    t["reaktion_bis"] = _iso(gf.frist(einst, t["dringlichkeit"], "reaktion", start))
    t["frist_bis"] = _iso(gf.termin_ende(einst, termin) if termin else gf.frist(einst, t["dringlichkeit"], "erledigung",
                                                                                  start))
    t["termin"] = termin.isoformat() if termin else ""


@gz.braucht("nutzer", "Tickets anlegen")
@_gesperrt
def ticket_anlegen(standort: str, raum: str, beschreibung: str, dringlichkeit: str = "mittel", preis="",
                   jetzt: datetime | None = None, termin: date | None = None, empfaenger: list[str] | None = None,
                   kategorie: str = "") -> str:
    jetzt = (jetzt or datetime.now()).replace(microsecond=0)
    if standort not in STANDORTE:
        raise ValueError("Bitte einen Standort wählen.")
    gz.standort(standort)
    if len((beschreibung or "").strip()) < 3:
        raise ValueError("Bitte eine Beschreibung angeben.")
    if dringlichkeit not in DRINGLICHKEIT:
        raise ValueError("Unbekannte Dringlichkeit.")
    from . import gr_ki                                 # 4.18: Kategorie (leer = nicht eingeordnet)

    if kategorie and kategorie not in gr_ki.KATEGORIEN:
        raise ValueError("Unbekannte Kategorie.")
    if _preis(preis) and not gz.hat("vorgesetzt"):            # 4.10: Auftragswerte setzen Vorgesetzte
        raise ValueError("Gebäudereinigung: Auftragswerte dürfen nur Vorgesetzte/r und höher eintragen.")
    if termin is not None and termin < jetzt.date():
        raise ValueError("Der Wunschtermin liegt in der Vergangenheit.")
    v = vorgaenge()
    nr = _neue_nr(v, "T")
    t = {"id": nr, "standort": standort, "raum": raum or "", "beschreibung": beschreibung.strip(),
         "dringlichkeit": dringlichkeit, "status": "offen", "preis": _preis(preis), "erstellt": _iso(jetzt),
         "von": _wer(), "erledigt": "", "archiviert": "", "nachrichten": [], **TICKET_NEU, "kategorie": kategorie}
    einst = einstellungen()
    _fristen_setzen(t, einst, jetzt, termin)
    from . import gr_rueckmeldung as grm                # 4.11: wer per Mail/Formular informiert wird

    t["empfaenger"] = grm.empfaenger_pruefen(einst, standort, empfaenger)
    t["mail_offen"] = bool(t["empfaenger"])
    v["tickets"].append(t)
    _schreiben(VORGAENGE, v)
    return f"Ticket {nr} angelegt – zu erledigen bis {_zeit(t['frist_bis']):%d.%m. %H:%M}"


# 4.8: Felder, die Tickets seit 4.8 haben (ältere bekommen sie beim ersten Fristen-Lauf)
TICKET_NEU = {"reaktion_bis": "", "frist_bis": "", "termin": "", "angenommen": "", "abnahme": "", "abnahme_von": "",
              "abnahme_am": "", "abnahme_grund": "", "reklamationen": [], "frist_ab_einfuehrung": False,
              "empfaenger": [], "mail_offen": False, "mails": [],                    # 4.11
              "kategorie": ""}                                                         # 4.18
ABNAHME = {"": "offen", "ok": "in Ordnung", "nachbesserung": "Nachbesserung"}


def _finden(liste: list, vid: str) -> dict:
    x = next((x for x in liste if x["id"] == vid), None)
    if x is None:
        raise ValueError(f"{vid} nicht gefunden.")
    return x


@gz.braucht("nutzer", "Ticket-Status setzen", formular=True)
@_gesperrt
def ticket_status(tid: str, status: str, jetzt: datetime | None = None) -> str:
    if status not in TICKET_STATUS:
        raise ValueError("Unbekannter Status.")
    jetzt = jetzt or datetime.now()
    v = vorgaenge()
    t = _finden(v["tickets"], tid)
    gz.standort(t["standort"])                  # 4.10: nur eigene Standorte
    status_setzen(v, t, status, jetzt, _wer())
    t["mail_offen"] = bool(t.get("empfaenger"))          # 4.11: Empfänger benachrichtigen
    _schreiben(VORGAENGE, v)
    return f"{tid}: {TICKET_STATUS[status]}"


def status_setzen(v: dict, t: dict, status: str, jetzt: datetime, wer: str) -> None:
    """Status eines Tickets ändern (ohne Speichern) – auch für Rückmeldungen per Formular (4.11). Ändert ``v``."""
    tid = t["id"]
    for k, w in TICKET_NEU.items():
        t.setdefault(k, list(w) if isinstance(w, list) else w)
    t["status"] = status
    ab = status in ("erledigt", "storniert")
    t["erledigt"] = _iso(jetzt) if ab else ""
    if not ab:
        t["archiviert"] = ""
    if status in ("in_bearbeitung", "erledigt") and not t["angenommen"]:
        t["angenommen"] = _iso(jetzt)                    # 4.8: Reaktionszeit
    if status == "erledigt":
        t["abnahme"], t["abnahme_von"], t["abnahme_am"], t["abnahme_grund"] = "", "", "", ""
        for r in v["reklamationen"]:                     # Frist-Reklamation: rechtzeitig nachgeholt → erfüllt
            if r.get("ticket") == tid and r.get("quelle") == "frist" and r["status"] == "offen":
                r.update(status="erfuellt", erledigt_am=_iso(jetzt), erledigt_von=wer)
                r["nachrichten"].append({"zeit": _iso(jetzt), "von": SYSTEM, "system": True,
                                         "text": f"Ticket {tid} innerhalb der Nachfrist erledigt"})
    t["nachrichten"].append({"zeit": _iso(jetzt), "von": wer, "text": f"Status: {TICKET_STATUS[status]}",
                             "system": True})


def _auto_reklamation(v: dict, t: dict, quelle: str, text: str, einst: dict, jetzt: datetime, von: str) -> dict:
    """4.8: Reklamation zu einem Ticket – Nachbesserungsfrist nach Stufe und Kalender. Ändert ``v``."""
    from . import gr_fristen as gf

    nr = _neue_nr(v, "R")
    nachfrist = gf.fristen_norm(einst.get("fristen"))[t["dringlichkeit"]]["nachfrist"]
    bis = gf.frist(einst, t["dringlichkeit"], "nachfrist", jetzt)
    r = {"id": nr, "standort": t["standort"], "raum": t["raum"], "art": "frist" if quelle == "frist" else "nachbesserung",
         "ticket": t["id"], "anzahl": 1, "leistungsdatum": jetzt.date().isoformat(), "abzug": "",
         "beschreibung": text, "frist": nachfrist,
         "frist_ablauf": _iso(bis), "nachfrist_ablauf": "",
         "status": "offen", "verwarnt_am": "", "malus_am": "", "erledigt_am": "", "erledigt_von": "", "snapshot": {},
         "malus_betrag": "", "erstellt": _iso(jetzt), "von": von, "quelle": quelle, "stufe": t["dringlichkeit"],
         "abgelaufen_am": "", "nachrichten": [{"zeit": _iso(jetzt), "von": von, "system": True,
                                              "text": f"{REK_QUELLE[quelle]} – Nachbesserung bis {bis:%d.%m. %H:%M}"}]}
    v["reklamationen"].append(r)
    t.setdefault("reklamationen", []).append(nr)
    if t["status"] in ("offen", "in_bearbeitung", "erledigt"):
        t["status"] = "reklamiert"
        t["erledigt"], t["archiviert"] = "", ""
    t["nachrichten"].append({"zeit": _iso(jetzt), "von": von, "system": True, "text": f"Reklamation {nr}: {text}"})
    if t.get("empfaenger"):
        t["mail_offen"] = True                           # 4.11: Firma erfährt von der Reklamation
    return r


@gz.braucht("nutzer", "Tickets abnehmen")
@_gesperrt
def ticket_abnahme(tid: str, ok: bool, grund: str = "", jetzt: datetime | None = None) -> str:
    """4.8: Erledigtes Ticket abnehmen – in Ordnung, oder Nachbesserung (Grund Pflicht) → Reklamation."""
    jetzt = jetzt or datetime.now()
    v = vorgaenge()
    t = _finden(v["tickets"], tid)
    gz.standort(t["standort"])                  # 4.10: nur eigene Standorte
    for k, w in TICKET_NEU.items():
        t.setdefault(k, list(w) if isinstance(w, list) else w)
    if t["status"] != "erledigt":
        raise ValueError("Abnehmen lässt sich nur ein erledigtes Ticket.")
    if t["abnahme"]:
        raise ValueError(f"{tid} ist schon abgenommen ({ABNAHME[t['abnahme']]}).")
    grund = " ".join((grund or "").split())
    if not ok and len(grund) < 3:
        raise ValueError("Bitte angeben, was nachgebessert werden muss.")
    t.update(abnahme="ok" if ok else "nachbesserung", abnahme_von=_wer(), abnahme_am=_iso(jetzt), abnahme_grund=grund)
    if ok:
        t["nachrichten"].append({"zeit": _iso(jetzt), "von": _wer(), "system": True, "text": "Abnahme: in Ordnung"})
        for r in v["reklamationen"]:                     # Nachbesserung angenommen → Reklamation erfüllt
            if r.get("ticket") == tid and r.get("quelle") == "abnahme" and r["status"] == "offen":
                r.update(status="erfuellt", erledigt_am=_iso(jetzt), erledigt_von=_wer())
        _schreiben(VORGAENGE, v)
        return f"{tid}: abgenommen"
    r = _auto_reklamation(v, t, "abnahme", f"Nachbesserung: {grund}", einstellungen(), jetzt, _wer())
    _schreiben(VORGAENGE, v)
    return f"{tid}: Nachbesserung – Reklamation {r['id']} bis {_zeit(r['frist_ablauf']):%d.%m. %H:%M}"


@gz.braucht("vorgesetzt", "Fristen verlegen")
@_gesperrt
def ticket_frist_setzen(tid: str, bis: datetime, grund: str, jetzt: datetime | None = None) -> str:
    """4.8: Frist eines offenen Tickets verlegen (z. B. Termin mit der Firma vereinbart) – Grund Pflicht."""
    jetzt = jetzt or datetime.now()
    grund = " ".join((grund or "").split())
    if len(grund) < 3:
        raise ValueError("Bitte einen Grund angeben.")
    v = vorgaenge()
    t = _finden(v["tickets"], tid)
    gz.standort(t["standort"])                  # 4.10: nur eigene Standorte
    if t["status"] not in TICKET_AKTIV:
        raise ValueError(f"{tid} ist schon abgeschlossen.")
    alt = t.get("frist_bis", "")
    t["frist_bis"] = _iso(bis)
    t["nachrichten"].append({"zeit": _iso(jetzt), "von": _wer(), "system": True,
                             "text": f"Frist verlegt auf {bis:%d.%m. %H:%M}"
                                     + (f" (vorher {_zeit(alt):%d.%m. %H:%M})" if _zeit(alt) else "") + f" – {grund}"})
    _schreiben(VORGAENGE, v)
    return f"{tid}: Frist bis {bis:%d.%m. %H:%M}"


@gz.braucht("vorgesetzt", "Auftragswerte ändern")
@_gesperrt
def ticket_preis(tid: str, preis) -> str:
    v = vorgaenge()
    t = _finden(v["tickets"], tid)
    gz.standort(t["standort"])                  # 4.10: nur eigene Standorte
    t["preis"] = _preis(preis)
    _schreiben(VORGAENGE, v)
    return f"{tid}: Auftragswert {eur(t['preis']) if t['preis'] else 'entfernt'}"


@gz.braucht("nutzer", "Einträge schreiben", formular=True)
@_gesperrt
def notiz(vid: str, text: str, jetzt: datetime | None = None) -> str:
    if not (text or "").strip():
        raise ValueError("Bitte einen Text eingeben.")
    v = vorgaenge()
    x = _finden(v["tickets"] if vid.startswith("T-") else v["reklamationen"], vid)
    gz.standort(x["standort"])
    x["nachrichten"].append({"zeit": _iso(jetzt or datetime.now()), "von": _wer(), "text": text.strip()})
    if vid.startswith("T-") and x.get("empfaenger"):
        x["mail_offen"] = True                           # 4.11: Antwort geht an die Empfänger (Mail mit Verlauf)
    _schreiben(VORGAENGE, v)
    return "Eintrag gespeichert"


# ---- Reklamationen ---------------------------------------------------------------------------------------------------

@gz.braucht("nutzer", "Reklamationen anlegen")
@_gesperrt
def reklamation_anlegen(standort: str, raum: str, beschreibung: str, frist: int = 24, art: str = "mangel",
                        ticket: str = "", anzahl: int = 1, leistungsdatum: date | None = None,
                        jetzt: datetime | None = None) -> str:
    jetzt = jetzt or datetime.now()
    if standort not in STANDORTE:
        raise ValueError("Bitte einen Standort wählen.")
    gz.standort(standort)
    if not raum:
        raise ValueError("Bitte einen Raum wählen.")
    if len((beschreibung or "").strip()) < 3:
        raise ValueError("Bitte eine Beschreibung angeben.")
    if int(frist) not in (24, 48):
        raise ValueError("Frist 24 oder 48 Stunden.")
    if art not in REK_ART:
        raise ValueError("Unbekannte Art.")
    rb, v, einst = raumbuch(), vorgaenge(), einstellungen()
    r = next((x for x in rb["raeume"] if x["id"] == raum), None)
    if r is None or r["standort"] != standort:
        raise ValueError("Raum passt nicht zum Standort.")
    abzug, anz, ldat, tid = "", 1, "", ""
    if art != "mangel":
        ldat = (leistungsdatum or jetzt.date()).isoformat()
    if art == "unterhalt":
        anz = int(anzahl or 1)
        if not 1 <= anz <= 400:
            raise ValueError("Mindestens 1 Reinigung.")
        abzug = str(r2(kosten_pro_reinigung(r.get("flaeche"), lkz_von(r), svs_von(r, einst)) * anz))
    if art == "ticket":
        t = next((t for t in v["tickets"] if t["id"] == ticket), None)
        if t is None or t["standort"] != standort:
            raise ValueError("Bitte das nicht erbrachte Ticket auswählen.")
        if t["status"] == "storniert":
            raise ValueError("Stornierte Tickets können nicht reklamiert werden.")
        if not t.get("preis"):
            raise ValueError("Für dieses Ticket ist kein Preis hinterlegt – Abzug nicht berechenbar.")
        tid, abzug = t["id"], t["preis"]
    nr = _neue_nr(v, "R")
    v["reklamationen"].append({
        "id": nr, "standort": standort, "raum": raum, "art": art, "ticket": tid, "anzahl": anz,
        "leistungsdatum": ldat, "abzug": abzug, "beschreibung": beschreibung.strip(), "frist": int(frist),
        "frist_ablauf": _iso(jetzt + timedelta(hours=int(frist))), "nachfrist_ablauf": "", "status": "offen",
        "verwarnt_am": "", "malus_am": "", "erledigt_am": "", "erledigt_von": "", "snapshot": {}, "malus_betrag": "",
        "erstellt": _iso(jetzt), "von": _wer(), "nachrichten": []})
    _schreiben(VORGAENGE, v)
    return f"Reklamation {nr} angelegt – Frist {frist} h bis {jetzt + timedelta(hours=int(frist)):%d.%m. %H:%M}"


@gz.braucht("vorgesetzt", "Reklamationen abschließen")
@_gesperrt
def reklamation_abschliessen(rid: str, status: str, jetzt: datetime | None = None) -> str:
    """erfuellt (nachgeholt/behoben) oder storniert – der Abzug entfällt dann."""
    if status not in ("erfuellt", "storniert"):
        raise ValueError("Unbekannter Status.")
    v = vorgaenge()
    r = _finden(v["reklamationen"], rid)
    gz.standort(r["standort"])                  # 4.10: nur eigene Standorte
    if r["status"] not in REK_AKTIV:
        raise ValueError(f"{rid} ist schon abgeschlossen.")
    if r["status"] == "malus" and any(m.get("reklamation") == rid and m["status"] == "freigegeben" for m in v["malus"]):
        raise ValueError(f"Zu {rid} ist ein Malus freigegeben – zum Zurücknehmen „Malus aufheben“ (Vorgesetzte).")
    r.update(status=status, erledigt_am=_iso(jetzt or datetime.now()), erledigt_von=_wer())
    for m in v["malus"]:                                 # 4.9: offener Malus-Vorschlag entfällt mit
        if m.get("reklamation") == rid and m["status"] == "zu_pruefen":
            m.update(status="verworfen", geprueft_von=_wer(), geprueft_am=_iso(jetzt or datetime.now()),
                     pruef_grund=f"Reklamation {REK_STATUS[status]}")
    _schreiben(VORGAENGE, v)
    return f"{rid}: {REK_STATUS[status]}"


def _eskalieren_daten(v: dict, rb: dict, einst: dict, jetzt: datetime) -> dict:
    n = {"verwarnt": 0, "malus": 0, "archiviert": 0, "fristen": 0, "reklamiert": 0, "abgelaufen": 0, "vorschlaege": 0,
         "migriert": 0}
    # 4.8: Tickets ohne Frist (vor 4.8 angelegt) bekommen sie ab jetzt – nicht rückwirkend
    for t in v["tickets"]:
        if t["status"] in TICKET_AKTIV and not t.get("frist_bis"):
            for k, w in TICKET_NEU.items():
                t.setdefault(k, list(w) if isinstance(w, list) else w)
            _fristen_setzen(t, einst, jetzt)
            t["frist_ab_einfuehrung"] = True
            n["fristen"] += 1
    # 4.8: Frist abgelaufen → Reklamation (einmal je Ticket)
    for t in v["tickets"]:
        if t["status"] in ("offen", "in_bearbeitung") and (f := _zeit(t.get("frist_bis", ""))) and f < jetzt \
                and not any(r.get("ticket") == t["id"] and (r.get("quelle") == "frist" or r["status"] in REK_AKTIV)
                            for r in v["reklamationen"]):
            _auto_reklamation(v, t, "frist", f"Frist überschritten (fällig {f:%d.%m. %H:%M}): {t['beschreibung'][:120]}",
                              einst, jetzt, SYSTEM)
            n["reklamiert"] += 1
    for r in v["reklamationen"]:
        if r.get("quelle"):
            # 4.8: automatische Reklamationen – Nachfrist abgelaufen → „abgelaufen“ (Malus nur nach Prüfung, 4.9)
            if r["status"] == "offen" and (f := _zeit(r["frist_ablauf"])) and f < jetzt:
                r.update(status="abgelaufen", abgelaufen_am=_iso(jetzt))
                r["nachrichten"].append({"zeit": _iso(jetzt), "von": SYSTEM, "system": True,
                                         "text": "Nachbesserungsfrist abgelaufen – Prüfung durch Vorgesetzte"})
                n["abgelaufen"] += 1
            continue
        # 4.9: von Hand angelegt – Frist abgelaufen → (optional verwarnt mit Nachfrist →) „abgelaufen“ + Malus-Vorschlag
        if r["status"] == "offen" and (f := _zeit(r["frist_ablauf"])) and f <= jetzt:
            if einst.get("verwarnstufe"):
                r.update(status="verwarnt", verwarnt_am=_iso(jetzt),
                         nachfrist_ablauf=_iso(jetzt + timedelta(hours=int(einst["nachfrist_stunden"]))))
                n["verwarnt"] += 1
            else:
                r.update(status="abgelaufen", abgelaufen_am=_iso(jetzt))
                n["abgelaufen"] += 1
        if r["status"] == "verwarnt" and (f := _zeit(r["nachfrist_ablauf"])) and f <= jetzt:
            r.update(status="abgelaufen", abgelaufen_am=_iso(jetzt))
            n["abgelaufen"] += 1
    # 4.9: jede abgelaufene Reklamation bekommt (einmal) einen Malus-Vorschlag – Freigabe nur durch Vorgesetzte
    from . import gr_malus

    n["migriert"] = gr_malus.migrieren(v, jetzt)
    n["vorschlaege"] = 0
    for r in v["reklamationen"]:
        if r["status"] == "abgelaufen" and gr_malus.zu_reklamation(v, r, einst, rb, jetzt) is not None:
            n["vorschlaege"] += 1
    grenze = jetzt - timedelta(days=ARCHIV_TAGE)
    for t in v["tickets"]:
        if t["status"] in ("erledigt", "storniert") and not t["archiviert"] and (e := _zeit(t["erledigt"])) and e <= grenze \
                and t.get("abnahme") != "nachbesserung":
            t["archiviert"] = _iso(jetzt)
            n["archiviert"] += 1
    return n


def eskalieren(jetzt: datetime | None = None) -> dict:
    """Fristen prüfen (offen → verwarnt → Malus) und alte Tickets archivieren. Schreibt nur bei Änderungen."""
    jetzt = jetzt or datetime.now()
    probe = _eskalieren_daten(vorgaenge(), raumbuch(), einstellungen(), jetzt)       # erst ohne Sperre nachsehen
    if not any(probe.values()):
        return probe
    return _eskalieren_schreiben(jetzt)


@_gesperrt
def _eskalieren_schreiben(jetzt: datetime) -> dict:
    v = vorgaenge()
    n = _eskalieren_daten(v, raumbuch(), einstellungen(), jetzt)
    if any(n.values()):
        _schreiben(VORGAENGE, v)
    return n


# ---- Abrechnung ------------------------------------------------------------------------------------------------------

@gz.braucht("vorgesetzt", "Die Abrechnung sehen")
def abrechnung(jahr: int, monat: int, standorte=None, rb=None, v=None, einst=None) -> dict:
    rb, v, einst = rb or raumbuch(), v or vorgaenge(), einst or einstellungen()
    von = datetime(jahr, monat, 1)
    bis = datetime(jahr + (monat == 12), monat % 12 + 1, 1)
    sts = list(standorte or STANDORTE)

    def im_monat(s: str) -> bool:
        t = _zeit(s) if s and "T" in s else (datetime.combine(date.fromisoformat(s), datetime.min.time()) if s else None)
        return t is not None and von <= t < bis
    tk = {t["id"]: t for t in v["tickets"]}
    tickets = [t for t in v["tickets"] if t["standort"] in sts and t["status"] == "erledigt" and t.get("preis")
               and im_monat(t["erledigt"])]
    abzuege = [r for r in v["reklamationen"] if r["standort"] in sts and r["art"] != "mangel" and r.get("abzug")
               and r["status"] not in ("erfuellt", "storniert") and im_monat(r["leistungsdatum"])
               and (r["art"] != "ticket" or tk.get(r["ticket"], {}).get("status") == "erledigt")]
    from . import gr_malus                             # 4.9: freigegebener Malus im Monat der Freigabe

    malus = gr_malus.fuer_abrechnung(v, f"{jahr}-{monat:02d}", sts)
    turnus = {z["standort"]: z["monat"] for z in kosten_uebersicht(
        sts, *turnus_stand(f"{jahr}-{monat:02d}", raumbuch_staende(), rb, einst))["zeilen"]}   # 4.28
    internat = {}                                    # 4.16: Wasserhygiene + Grundreinigung aus der Belegung
    if einst.get("internat_abrechnung", True):
        try:
            from . import internat_reinigung as ir

            internat = ir.summen(sts, f"{jahr}-{monat:02d}")
        except Exception:                            # noqa: BLE001 – Zusatz, die Abrechnung bleibt
            internat = {}
    zeilen = []
    for st in sts:
        z = {"standort": st, "name": STANDORTE.get(st, st), "turnus": turnus.get(st, Decimal(0)),
             "tickets": r2(sum((D(t["preis"]) for t in tickets if t["standort"] == st), Decimal(0))),
             "abzuege": r2(sum((D(r["abzug"]) for r in abzuege if r["standort"] == st), Decimal(0))),
             "malus": r2(sum((D(r["malus_betrag"]) for r in malus if r["standort"] == st), Decimal(0)))}
        z["netto"] = r2(z["turnus"] + z["tickets"] - z["abzuege"] - z["malus"])
        if internat:
            i = internat.get(st) or {}
            z["wasserhygiene"] = r2(i.get("wasserhygiene", Decimal(0)))
            z["grundreinigung"] = r2(i.get("grundreinigung", Decimal(0)))
            z["internat_hinweis"] = i.get("hinweis", "") if i else "noch keine Werte von diesem Standort"
            z["netto"] = r2(z["netto"] + z["wasserhygiene"] + z["grundreinigung"])
        zeilen.append(z)
    schluessel = ("turnus", "tickets", "abzuege", "malus", "netto") + (("wasserhygiene", "grundreinigung")
                                                                       if internat else ())
    summe = {k: r2(sum((z[k] for z in zeilen), Decimal(0))) for k in schluessel}
    return {"monat": f"{jahr}-{monat:02d}", "zeilen": zeilen, "summe": summe, "tickets": tickets, "abzuege": abzuege,
            "malus": malus, "internat": bool(internat)}


# ---- Übersicht -------------------------------------------------------------------------------------------------------

def kennzahlen(standorte=None, jetzt: datetime | None = None, v=None) -> dict:
    jetzt = jetzt or datetime.now()
    v = v or vorgaenge()
    sts = set(standorte or STANDORTE)
    ts = [t for t in v["tickets"] if t["standort"] in sts and not t["archiviert"]]
    rs = [r for r in v["reklamationen"] if r["standort"] in sts]
    bald = jetzt + timedelta(hours=24)
    return {"tickets_offen": sum(1 for t in ts if t["status"] in TICKET_AKTIV),
            "tickets_kritisch": sum(1 for t in ts if t["status"] in TICKET_AKTIV
                                    and t["dringlichkeit"] in ("hoch", "kritisch")),
            # 4.8
            "tickets_reklamiert": sum(1 for t in ts if t["status"] == "reklamiert"),
            "reaktion_ueberfaellig": sum(1 for t in ts if t["status"] == "offen" and not t.get("angenommen")
                                         and (f := _zeit(t.get("reaktion_bis", ""))) and f <= jetzt),
            "frist_bald": sum(1 for t in ts if t["status"] in ("offen", "in_bearbeitung")
                              and (f := _zeit(t.get("frist_bis", ""))) and jetzt < f <= bald),
            "abnahme_offen": sum(1 for t in ts if t["status"] == "erledigt" and not t.get("abnahme")),
            "rek_abgelaufen": sum(1 for r in rs if r["status"] == "abgelaufen"),
            "malus_zu_pruefen": sum(1 for m in v.get("malus", []) if m["status"] == "zu_pruefen"
                                    and m["standort"] in sts),                                         # 4.9
            "rm_zu_pruefen": sum(1 for x in v.get("rm_pruefen", []) if not x.get("erledigt")),         # 4.11
            "mails_offen": sum(1 for t in ts if t.get("mail_offen")),
            "rek_offen": sum(1 for r in rs if r["status"] == "offen"),
            "rek_verwarnt": sum(1 for r in rs if r["status"] == "verwarnt"),
            "rek_malus": sum(1 for r in rs if r["status"] == "malus"),
            "rek_bald": sum(1 for r in rs if (r["status"] == "offen" and (f := _zeit(r["frist_ablauf"])) and f <= bald)
                            or (r["status"] == "verwarnt" and (f := _zeit(r["nachfrist_ablauf"])) and f <= bald))}


@gz.braucht("admin", "Einstellungen ändern")
@_gesperrt
def einstellungen_speichern(werte: dict) -> str:
    e = einstellungen()
    for k in ("svs", "malus_verwarnung", "malus_malus"):
        if k in werte:
            x = D(werte[k])
            if x < 0 or (k != "svs" and x > 100):
                raise ValueError("Bitte gültige Werte angeben (Prozent 0–100).")
            e[k] = str(x)
    if "kosten_basis" in werte:
        if werte["kosten_basis"] not in KOSTEN_BASIS:
            raise ValueError("Unbekannte Kostenbasis.")
        e["kosten_basis"] = werte["kosten_basis"]
    for k in ("standard_frist", "nachfrist_stunden"):
        if k in werte:
            e[k] = int(werte[k])
    if e["standard_frist"] not in (24, 48) or not 1 <= e["nachfrist_stunden"] <= 720:
        raise ValueError("Frist 24/48 h, Nachfrist 1–720 h.")
    for k in ("auftragnehmer", "auftragnehmer_mail", "auftragnehmer_telefon"):
        if k in werte:
            e[k] = " ".join(str(werte[k] or "").split())
    if "kontakte" in werte:
        e["kontakte"] = werte["kontakte"]
    if "rueckmeldung" in werte:                                                 # 4.11 (über gr_rueckmeldung.speichern)
        e["rueckmeldung"] = werte["rueckmeldung"]
    if "malus_katalog" in werte:                                                # 4.9
        from . import gr_malus

        e["malus_katalog"] = gr_malus.katalog_norm(werte["malus_katalog"])
    for k in ("verwarnstufe", "malus_vier_augen"):
        if k in werte:
            e[k] = bool(werte[k])
    if "wasserhygiene" in werte or "grundreinigung" in werte or "internat_abrechnung" in werte:   # 4.16
        from . import internat_reinigung as ir

        if "wasserhygiene" in werte:
            e["wasserhygiene"] = ir.wh_norm(werte["wasserhygiene"])
        if "grundreinigung" in werte:
            e["grundreinigung"] = ir.gr_norm(werte["grundreinigung"])
        if "internat_abrechnung" in werte:
            e["internat_abrechnung"] = bool(werte["internat_abrechnung"])
    if "fristen" in werte or "kalender" in werte or "bundesland" in werte:     # 4.8
        from . import feiertage_kern
        from . import gr_fristen as gf

        if "fristen" in werte:
            e["fristen"] = gf.fristen_norm(werte["fristen"])
        if "kalender" in werte:
            e["kalender"] = {n: gf.kalender_norm((werte["kalender"] or {}).get(n), std)
                             for n, std in gf.STANDARD_KALENDER.items()}
        if "bundesland" in werte:
            if werte["bundesland"] not in feiertage_kern.LAENDER:
                raise ValueError("Unbekanntes Bundesland.")
            e["bundesland"] = werte["bundesland"]
    rb = raumbuch()
    _stand_merken(rb, einstellungen()["svs"], rb["raeume"], e["svs"])          # 4.28: Stundensatz ab laufendem Monat
    _schreiben(EINSTELLUNGEN, e)
    return "Einstellungen der Gebäudereinigung gespeichert"


# 4.10: Rechte über die Rollen (gr_zugriff.braucht setzt auch das Attribut „recht“ für die Oberfläche)
