"""3.4: Teilnehmerliste (z. B. Export aus den Cubes) – damit eine Hilfsmittel-Ausgabe per Handy die richtige Person
findet und die Rückgabe bis zum Maßnahmeende eingetragen wird. Rein bis auf Lesen/Schreiben.

Gespeichert wird nur, was dafür nötig ist: Name, TN-Nummer, Maßnahme, Beginn, Ende (``importe/modern_teilnehmer.json``).
Personen, deren Maßnahme länger als ``AUFBEWAHREN_TAGE`` vorbei ist, fallen beim Einlesen heraus (Datenschutz).
Die Spalten werden an der Kopfzeile erkannt – die Datei darf weitere Spalten haben, sie werden nicht übernommen.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta

DATEI = "importe/modern_teilnehmer.json"
AUFBEWAHREN_TAGE = 183          # ein halbes Jahr nach Maßnahmeende
OHNE_ENDE_TAGE = 913            # 3.5: ohne Ende-Datum – Maßnahmebeginn höchstens 2½ Jahre her (Umschulung ≤ 2 Jahre)
PIVOT_KOPF = ("zeilenbeschriftungen", "row labels")
PIVOT_ENDE = ("gesamtergebnis", "grand total", "gesamt", "summe")

SPALTEN = {   # erste passende Spalte gewinnt; Reihenfolge = Vorrang
    "nachname": ("nachname", "familienname"),
    "vorname": ("vorname",),
    "name": ("teilnehmer", "name", "person"),
    "tn": ("tn-nr", "tn nr", "tn-nummer", "tnnr", "teilnehmernummer", "teilnehmer-nr", "tn-id", "personennummer",
           "kundennummer", "id"),
    "massnahme": ("maßnahme", "massnahme", "kurs", "lehrgang", "angebot"),
    "von": ("beginn", "eintritt", "start", "von", "anfang"),
    "bis": ("ende", "austritt", "bis", "schluss"),
}


@dataclass
class Person:
    name: str                   # „Nachname, Vorname“
    tn: str = ""
    massnahme: str = ""
    von: str = ""               # ISO
    bis: str = ""               # ISO

    def aktiv(self, heute: date) -> bool:
        v, b = _iso_datum(self.von), _iso_datum(self.bis)
        return (v is None or v <= heute) and (b is None or b >= heute)


def _iso_datum(s: str) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def datum(v) -> date | None:
    """Zelle → Datum (Excel-Datum, „31.12.2026“, „2026-12-31“)."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    t = str(v or "").strip()
    for f in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d.%m.%Y %H:%M"):
        try:
            return datetime.strptime(t, f).date()
        except ValueError:
            pass
    return None


def falten(s: str) -> str:
    """Für den Vergleich: klein, ohne Akzente, ä→ae …, nur Buchstaben/Ziffern und Leerzeichen."""
    t = (s or "").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def name_schluessel(name: str) -> frozenset:
    """„Muster, Mia“ = „Mia Muster“ = „mia  MUSTER“ – Reihenfolge egal."""
    return frozenset(falten(name).split())


def _zelle(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return " ".join(str(v).split())


def _spalten(kopf: list[str]) -> dict[str, int]:
    k = [falten(x) for x in kopf]
    erg: dict[str, int] = {}
    for feld, woerter in SPALTEN.items():
        for w in woerter:
            muster = re.compile(r"(^| )" + re.escape(falten(w)) + r"( |$)")
            i = next((i for i, t in enumerate(k) if t and muster.search(t) and i not in erg.values()), None)
            if i is not None:
                erg[feld] = i
                break
    return erg


def lesen(pfad) -> list[Person]:
    """Teilnehmerliste lesen (Excel/CSV): Kopfzeile in den ersten 20 Zeilen, je Zeile eine Person."""
    from .hilfsmittel_kern import _zeilen_lesen

    roh = []
    p = str(pfad)
    if p.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl

        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        try:
            roh = [list(z) for z in wb.worksheets[0].iter_rows(values_only=True)]
        finally:
            wb.close()
    else:
        roh = _zeilen_lesen(p)
    if (pv := _pivot(roh)) is not None:            # 3.5: Cubes-Pivot (Name → Maßnahme → TN-Nr. untereinander)
        if not pv:
            raise ValueError("Die Liste enthält keine Personen.")
        return pv
    kopf_i, sp = None, {}
    for i, z in enumerate(roh[:20]):
        s = _spalten([_zelle(x) for x in z])
        if ("name" in s or "nachname" in s) and len(s) > len(sp):
            kopf_i, sp = i, s
    if kopf_i is None:
        raise ValueError("Keine Kopfzeile gefunden – erwartet wird eine Spalte „Name“ (oder „Nachname“/„Vorname“), "
                         "gern dazu „TN-Nr.“, „Maßnahme“, „Beginn“ und „Ende“.")
    erg: list[Person] = []
    for z in roh[kopf_i + 1:]:
        def f(feld, z=z):
            i = sp.get(feld)
            return z[i] if i is not None and i < len(z) else None
        nach, vor = _zelle(f("nachname")), _zelle(f("vorname"))
        name = f"{nach}, {vor}" if nach and vor else (nach or _zelle(f("name")))
        if not name or falten(name) in ("summe", "gesamt", "ergebnis"):
            continue
        von, bis = datum(f("von")), datum(f("bis"))
        erg.append(Person(name, _zelle(f("tn")), _zelle(f("massnahme")), von.isoformat() if von else "",
                          bis.isoformat() if bis else ""))
    if not erg:
        raise ValueError("Die Liste enthält keine Personen.")
    return erg


def _ist_nr(t: str) -> bool:
    return bool(re.fullmatch(r"\d{3,12}", t)) or t.lower() in ("(leer)", "(blank)")


def beginn_aus_massnahme(m: str) -> str:
    """„GS EMR ASS 261109“ → 2026-11-09, „GS CNC 2001“ → 2020-01-01 (Kennung am Ende: JJMMTT oder JJMM). Rein."""
    z = re.search(r"(?:^|\s)(\d{6}|\d{4})$", (m or "").strip())
    if not z:
        return ""
    t = z.group(1)
    try:
        return date(2000 + int(t[:2]), int(t[2:4]), int(t[4:6]) if len(t) == 6 else 1).isoformat()
    except ValueError:
        return ""


MONATE = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "mai", "jun", "jul", "aug", "sep", "okt", "nov", "dez"), 1)}
MONATE.update({"mrz": 3, "maerz": 3, "may": 5, "oct": 10, "dec": 12})


def spalten_datum(v) -> tuple[date, date] | None:
    """3.6: Kopf einer Datumsspalte → (erster, letzter Tag). Tag („01.12.2026“, Excel-Datum/-Zahl) oder Monat
    („Dez 2026“, „Dezember 2026“, „12/2026“, „2026-12“). Sonst ``None`` (z. B. „Gesamtergebnis“). Rein."""
    import calendar

    if isinstance(v, (int, float)) and not isinstance(v, bool) and 20000 < v < 80000:   # Excel-Seriennummer
        d = date(1899, 12, 30) + timedelta(days=int(v))
        return d, d
    if (d := datum(v)) is not None:
        return d, d
    t = falten(_zelle(v))
    m = re.fullmatch(r"([a-z]+) (\d{4})", t) or re.fullmatch(r"(\d{1,2}) (\d{4})", t)
    if m:
        k = m.group(1)
        mon = int(k) if k.isdigit() else MONATE.get(k[:4] if k[:4] in MONATE else k[:3])
        jahr = int(m.group(2))
    elif m := re.fullmatch(r"(\d{4}) (\d{1,2})", t):
        jahr, mon = int(m.group(1)), int(m.group(2))
    else:
        return None
    if not mon or not 1 <= mon <= 12:
        return None
    return date(jahr, mon, 1), date(jahr, mon, calendar.monthrange(jahr, mon)[1])


def _belegt(v) -> bool:
    if v is None or v == "":
        return False
    try:
        return float(str(v).replace(",", ".")) > 0
    except ValueError:
        return False


def _pivot(roh: list[list]) -> list[Person] | None:
    """3.5: Pivot aus den Cubes in kompakter Form – eine Spalte „Zeilenbeschriftungen“, darunter je Person der Name,
    darunter die Maßnahmen und unter jeder Maßnahme die TN-Nummer. ``None``, wenn die Datei kein solcher Pivot ist.
    Erkannt wird die Ebene an der Folge: Eine Zeile, auf die eine Nummer folgt, ist eine Maßnahme; eine Zeile ohne
    folgende Nummer ist ein Name. 3.6: Hat der Pivot eine Datumszeile (je Tag oder Monat eine Spalte, 1 = in der
    Maßnahme), sind Beginn und Ende der erste und letzte Tag mit einer 1. Reicht die 1 bis zur letzten Datumsspalte,
    läuft die Maßnahme noch (Ende offen). Ohne Datumszeile liefert die Kennung am Ende der Maßnahme den Beginn."""
    spalte = start = None
    for i, z in enumerate(roh[:20]):
        for j, v in enumerate(z):
            if falten(_zelle(v)) in PIVOT_KOPF:
                spalte, start = j, i + 1
                break
        if spalte is not None:
            break
    if spalte is None:
        return None
    # Datumszeile: in den Kopfzeilen (bis einschließlich „Zeilenbeschriftungen“) je Spalte ein Datum
    tage: dict[int, tuple[date, date]] = {}
    for z in roh[:start]:
        for j, v in enumerate(z):
            if j != spalte and (d := spalten_datum(v)) is not None:
                tage[j] = d
    zeilen = []                                         # (Text, Zeile)
    for z in roh[start:]:
        t = _zelle(z[spalte] if spalte < len(z) else None)
        if not t:
            continue
        if falten(t) in PIVOT_ENDE:
            break
        zeilen.append((t, z))
    letzte = max(tage) if tage else None

    def zeitraum(*zs) -> tuple[str, str]:
        for z in zs:                                    # TN-Zeile zuerst, sonst die Maßnahme-Zeile
            js = [j for j in tage if j < len(z) and _belegt(z[j])]
            if js:
                von = tage[min(js, key=lambda j: tage[j][0])][0]
                ende_j = max(js, key=lambda j: tage[j][1])
                bis = "" if ende_j == letzte or tage[ende_j][1] >= tage[letzte][1] else tage[ende_j][1].isoformat()
                return von.isoformat(), bis
        return "", ""

    erg: list[Person] = []
    name = ""
    for i, (t, z) in enumerate(zeilen):
        naechste, nz = zeilen[i + 1] if i + 1 < len(zeilen) else ("", [])
        if _ist_nr(t):
            continue                                    # schon bei der Maßnahme davor verbucht
        if _ist_nr(naechste):                           # Maßnahme mit ihrer TN-Nummer
            if name:
                tn = "" if naechste.startswith("(") else naechste
                von, bis = zeitraum(nz, z) if tage else ("", "")
                erg.append(Person(name, tn, t, von or beginn_aus_massnahme(t), bis))
        else:
            name = t
    return erg


def laden() -> dict:
    from belegung import speicher

    roh = speicher.lesen(DATEI, {}) or {}
    return {"stand": str(roh.get("stand") or ""), "quelle": str(roh.get("quelle") or ""),
            "personen": [x for x in (roh.get("personen") or []) if isinstance(x, dict)]}


def personen(d: dict | None = None) -> list[Person]:
    d = laden() if d is None else d
    return [Person(**{k: str(x.get(k) or "") for k in ("name", "tn", "massnahme", "von", "bis")}) for x in d["personen"]]


def aufbewahren(ps: list[Person], heute: date, tage: int = AUFBEWAHREN_TAGE) -> list[Person]:
    """Nur Personen, deren Maßnahme nicht länger als ``tage`` vorbei ist (ohne Ende: behalten). Rein."""
    grenze = heute - timedelta(days=tage)
    ohne_ende = heute - timedelta(days=OHNE_ENDE_TAGE)
    return [p for p in ps if (_iso_datum(p.bis) >= grenze if p.bis else (_iso_datum(p.von) or heute) >= ohne_ende)]


def einlesen(pfad, quelle: str = "", heute: date | None = None) -> str:
    """Liste ersetzen (immer der ganze aktuelle Stand). Mit Rückgängig."""
    from belegung import speicher

    from .kern import _schritt

    heute = heute or date.today()
    alle = lesen(pfad)
    ps = aufbewahren(alle, heute)
    weg = len(alle) - len(ps)

    from . import hilfsmittel_kern as hk

    info = {"bis": 0}

    def tun():
        speicher.schreiben(DATEI, {"stand": heute.isoformat(), "quelle": quelle, "personen": [asdict(p) for p in ps]})
        info["bis"] = rueckgabe_nachtragen(ps, heute)
    _schritt("Teilnehmerliste eingelesen", tun, [DATEI, hk.DATEI])
    n = len({(name_schluessel(p.name), p.tn) for p in ps})
    return (f"Teilnehmerliste eingelesen: {n} Personen" + (f" mit {len(ps)} Maßnahmen" if len(ps) != n else "")
            + (f" – {weg} lange zurückliegende Maßnahme{'n' if weg != 1 else ''} nicht übernommen" if weg else "")
            + (f" – bei {info['bis']} Hilfsmittel-Ausgabe(n) das Maßnahmeende als Rückgabe eingetragen"
               if info["bis"] else ""))


def rueckgabe_nachtragen(ps: list[Person], heute: date) -> int:
    """3.6: Offene Hilfsmittel-Ausgaben ohne Rückgabedatum bekommen das Maßnahmeende, sobald die Teilnehmerliste es
    kennt (bei der Ausgabe lief die Maßnahme noch – die 1 ging bis zur letzten Datumsspalte). Nur bei eindeutigem
    Namen; die Maßnahme, die zur Ausgabe passt (Beginn vor dem Ausgabetag), zählt."""
    from . import hilfsmittel_kern as hk

    d = hk.laden()
    n = 0
    for a in d["ausgaben"]:
        if a.get("zurueck") or a.get("bis"):
            continue
        k = name_schluessel(a.get("name", ""))
        aus = _iso_datum(a.get("aus", "")) or heute
        kand = [p for p in ps if name_schluessel(p.name) == k and (_iso_datum(p.von) or aus) <= aus]
        if len({p.tn for p in kand}) != 1:
            continue                                    # unbekannt oder zwei Personen gleichen Namens
        p = sorted(kand, key=_rang(aus))[0]
        if p.bis:
            a["bis"] = p.bis
            n += 1
    if n:
        hk._speichern(d)
    return n


def finden(text: str, heute: date, ps: list[Person] | None = None, weitere: list[Person] | None = None) -> list[Person]:
    """Personen zu einer Eingabe (TN-Nummer oder Name, Reihenfolge egal; Tippfehler bei einem Buchstaben ok).
    Aktuell laufende Maßnahmen zuerst. ``weitere``: z. B. Internatsgäste aus der Anreiseliste."""
    ps = (personen() if ps is None else ps) + list(weitere or [])
    t = (text or "").strip()
    if not t:
        return []
    nr = re.sub(r"\s+", "", t).lower()
    treffer = [p for p in ps if p.tn and p.tn.replace(" ", "").lower() == nr]
    if not treffer:
        k = name_schluessel(t)
        treffer = [p for p in ps if name_schluessel(p.name) == k]
        if not treffer and len(k) >= 2:            # ein Buchstabe vertippt / fehlt
            treffer = [p for p in ps if len(name_schluessel(p.name)) == len(k) and _fast(name_schluessel(p.name), k)]
    eindeutig: dict[tuple, Person] = {}
    for p in sorted(treffer, key=_rang(heute)):
        eindeutig.setdefault((name_schluessel(p.name), p.tn), p)
    return list(eindeutig.values())


def _rang(heute: date):
    """Laufende Maßnahme zuerst, dann die jüngste (spätester Beginn)."""
    def k(p: Person):
        v = _iso_datum(p.von)
        return (not p.aktiv(heute), -(v.toordinal() if v else 0))
    return k


def _fast(a: frozenset, b: frozenset) -> bool:
    """Gleiche Wörter bis auf höchstens einen Buchstaben insgesamt."""
    rest_a, rest_b = sorted(a - b), sorted(b - a)
    if len(rest_a) != 1 or len(rest_b) != 1:
        return False
    x, y = rest_a[0], rest_b[0]
    if abs(len(x) - len(y)) > 1:
        return False
    import difflib

    return difflib.SequenceMatcher(None, x, y).ratio() >= 0.8 and min(len(x), len(y)) >= 4
