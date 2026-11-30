"""1.52: Hausordnung und Internatsordnung als **Aushang im Flur** – A4-Blatt mit QR-Code(s) zum Dokument
(SharePoint/OneDrive-Link), kein Formular, kein Abhaken (``aushang``, ``aushang_setzen``, ``aushang_html``).

1.51 (bleibt verfügbar, in der Oberfläche nur sichtbar, wenn ein Hausordnung-Formular eingetragen ist): Hausordnung bestätigen – eigener QR-Code je Zimmer, Bestätigung gilt für die Person, die dort wohnt.

* Zweites Formular in Forms (Zimmer und Code vorausgefüllt wie bei den Mängeln, dazu Name und der Haken „gelesen“).
  Power Automate legt je Antwort eine Datei in denselben OneDrive-Ordner wie die QR-Meldungen – mit der Kennung
  ``INNTERNAT-HO`` (Zeilen ID, Zeit, Zimmer, Code, Name, Gelesen, ENDE). Die Mängel-Einlese überspringt diese Dateien.
* Zuordnung: Zimmer (Prüfcode gewinnt) → wer an dem Tag dort wohnt (oder in den nächsten Tagen einzieht); bei zwei
  Personen im Zimmer entscheidet der eingetragene Name.
* **Gilt je Aufenthalt:** Eine Bestätigung zählt nur für den Aufenthalt, in dem sie abgegeben wurde. Zieht jemand
  aus, ist das Zimmer für die nächste Person wieder „offen“ – ohne dass jemand etwas löschen muss.
* Mieter sind ausgenommen (Mietvertrag). „Von Hand bestätigen“ für Papier o. Ä., mit Rückgängig.
Rein bis auf das Lesen und Schreiben der Dateien.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from belegung import speicher
from belegung import zimmerplan as zp

DATEI = f"{speicher.IMPORT_ORDNER}/modern_hausordnung.json"
KENNUNG = "INNTERNAT-HO"
VORLAUF = 3                 # Tage: wer in den nächsten 3 Tagen einzieht, darf schon bestätigen
VORSCHAU = 7                # Liste: auch, wer in den nächsten 7 Tagen einzieht
AUFHEBEN_TAGE = 400
FELDER = {"id": "id", "zeit": "zeit", "zimmer": "zimmer", "code": "code", "name": "name", "gelesen": "gelesen"}


def _lesen() -> dict:
    try:
        d = speicher.lesen(DATEI, {})
    except Exception:                                   # noqa: BLE001
        d = {}
    return d if isinstance(d, dict) else {}


def _schreiben(d: dict) -> None:
    speicher.schreiben(DATEI, d)


def link() -> str:
    from .qr_meldungen_kern import _platzhalter_norm

    return _platzhalter_norm(str(_lesen().get("link") or ""))


def link_setzen(wert: str) -> str:
    from .kern import _schritt
    from .qr_meldungen_kern import CODE_PLATZHALTER, PLATZHALTER, _platzhalter_norm

    wert = _platzhalter_norm((wert or "").strip())
    if wert and not re.match(r"^https://", wert, re.I):
        raise ValueError("Bitte den vollständigen Forms-Link einfügen (beginnt mit https://).")

    def tun():
        d = _lesen()
        d["link"] = wert
        _schreiben(d)
    _schritt("Hausordnung-Link", tun, [DATEI])
    if not wert:
        return "Hausordnung-Link entfernt"
    if PLATZHALTER in wert and CODE_PLATZHALTER in wert:
        return "Hausordnung-Link gespeichert – jedes Etikett trägt Zimmernummer und Prüfcode"
    return f"Hausordnung-Link gespeichert – ohne {PLATZHALTER}/{CODE_PLATZHALTER} lässt sich das Zimmer nicht sicher zuordnen"


# ---- Einlesen -------------------------------------------------------------------------------------------------------

@dataclass
class Roh:
    id: str
    zeit: str            # ISO (Minuten)
    zimmer_text: str
    code: str
    name: str


def ist_hausordnung(text: str) -> bool:
    return KENNUNG in (text or "").upper()


def parsen(text: str, eintrag: str = "", empfangen: datetime | None = None) -> Roh | None:
    """Eine Datei/Mail mit ``INNTERNAT-HO`` → Roh (None, wenn es keine ist oder „gelesen“ fehlt)."""
    from .qr_meldungen_kern import _auswahl, _pa_zeit

    t = re.sub(r"<[^>]+>", "\n", str(text or "")).replace("\r", "").replace("&nbsp;", " ")
    if not ist_hausordnung(t):
        return None
    schluessel = r"(?:ID|Zeit|Zimmer|Code|Name|Gelesen)\s*:"
    if len(re.findall(rf"(?im)^\s*{schluessel}", t)) < 2:
        t = re.sub(rf"\s+(?={schluessel}|ENDE\s*$)", "\n", t, flags=re.I)
    werte: dict[str, str] = {}
    for zeile in t.split("\n"):
        z = zeile.strip()
        if z.upper() == "ENDE":
            break
        m = re.match(r"^(ID|Zeit|Zimmer|Code|Name|Gelesen)\s*:\s*(.*)$", z, re.I)
        if m:
            werte[FELDER[m.group(1).lower()]] = m.group(2).strip()
    gelesen = _auswahl(werte.get("gelesen", "")).strip().lower()
    if not gelesen or gelesen in ("nein", "no", "false", "0"):
        return None
    rid = werte.get("id") or eintrag
    if not rid or not (werte.get("zimmer") or werte.get("code")):
        return None
    zeit = _pa_zeit(werte.get("zeit") or "") or (empfangen or datetime.now()).isoformat(timespec="minutes")
    return Roh(f"ho|{rid}", zeit, werte.get("zimmer", ""), werte.get("code", ""), " ".join(werte.get("name", "").split()))


def ordner_lesen(pfad: str) -> tuple[list[Roh], str]:
    from .qr_meldungen_kern import ORDNER_ENDUNGEN, _text_datei

    d = Path(pfad)
    if not d.is_dir():
        return [], f"QR-Ordner nicht gefunden: {pfad}"
    erg = []
    try:
        dateien = [x for x in d.iterdir() if x.is_file() and x.suffix.lower() in ORDNER_ENDUNGEN]
    except OSError as exc:
        return [], f"QR-Ordner nicht lesbar: {exc}"
    for x in dateien:
        try:
            text = _text_datei(x)
            mt = datetime.fromtimestamp(x.stat().st_mtime).replace(second=0, microsecond=0)
        except OSError:
            continue
        r = parsen(text, x.stem, mt)
        if r is not None:
            erg.append(r)
    return erg, ""


def _woerter(name: str) -> frozenset[str]:
    return zp._namenswoerter(name or "")


def _bewohner(stand, zid: str, tag: date, vorlauf: int = VORLAUF) -> list:
    erg = []
    for b in stand.lage.belegungen.get(zid, []):
        if b.art not in ("belegt", "geplant") or not b.name or b.name == zp.PIVOT_NAME:
            continue
        if zp.belegung_gruppe(b) == "Mieter":
            continue
        if b.von - timedelta(days=vorlauf) <= tag <= b.bis:
            erg.append(b)
    return erg


def zuordnen(stand, zid: str, tag: date, name: str):
    """Wer im Zimmer ``zid`` am ``tag`` wohnt (bzw. bald einzieht) – bei mehreren nach dem Namen."""
    leute = _bewohner(stand, zid, tag)
    if not leute:
        return None
    w = _woerter(name)
    if w:
        passend = [b for b in leute if _woerter(b.name) & w]
        if passend:
            return max(passend, key=lambda b: len(_woerter(b.name) & w))
    return leute[0] if len(leute) == 1 else None


def _person(b) -> str:
    return b.person or f"name:{b.name.lower()}"


def einlesen(ordner: str | None = None) -> tuple[int, str]:
    """Neue Bestätigungen aus dem QR-Ordner übernehmen (unter der Sperre). (Anzahl neu, Fehlertext)."""
    from . import netz_kern
    from . import qr_meldungen_kern as qm
    from .kern import _zimmer_aus_text

    ordner = ordner if ordner is not None else qm.dateiordner()
    if not ordner:
        return 0, ""
    roh, fehler = ordner_lesen(ordner)
    if fehler:
        return 0, fehler
    bekannt = {x.get("id") for x in _lesen().get("bestaetigungen") or []}
    neu_roh = [r for r in roh if r.id not in bekannt]
    if not neu_roh:
        return 0, ""
    with netz_kern.sperre():
        stand = zp.laden()
        d = _lesen()
        bekannt = {x.get("id") for x in d.get("bestaetigungen") or []}
        g = qm.geheim_lesen(qm._lesen())
        codes = qm.code_tabelle([z.id for z in stand.zimmer], g) if g else None
        n = 0
        for r in neu_roh:
            if r.id in bekannt:
                continue
            zid = _zimmer_aus_text(stand, r.zimmer_text) or ""
            zid, _etikett, hinweis = qm.pruefen(r.zimmer_text, zid, r.code, codes, bool(codes))
            try:
                tag = datetime.fromisoformat(r.zeit).date()
            except ValueError:
                tag = date.today()
            b = zuordnen(stand, zid, tag, r.name) if zid else None
            d.setdefault("bestaetigungen", []).append({
                "id": r.id, "zeit": r.zeit, "zimmer": zid, "zimmer_text": r.zimmer_text, "name": r.name,
                "person": _person(b) if b else "", "person_name": b.name if b else "", "hinweis": hinweis, "hand": False})
            n += 1
        grenze = (date.today() - timedelta(days=AUFHEBEN_TAGE)).isoformat()
        d["bestaetigungen"] = [x for x in d.get("bestaetigungen") or [] if str(x.get("zeit", "")) >= grenze]
        _schreiben(d)
    return n, ""


# ---- Status je Bewohner ---------------------------------------------------------------------------------------------

@dataclass
class HZeile:
    zimmer: str
    name: str
    person: str
    von: date
    bis: date
    bestaetigt: str = ""        # ISO-Zeit der Bestätigung, "" = offen
    quelle: str = ""            # QR | von Hand
    bid: str = ""               # ID der Bestätigung (zum Zurücknehmen)


def _gilt(x: dict, b, zid: str) -> bool:
    """Bestätigung ``x`` gehört zum Aufenthalt ``b`` in ``zid``: im Zeitraum (ab ``VORLAUF`` Tage vorher) und zur
    Person (Schlüssel) bzw. – ohne Zuordnung – im selben Zimmer mit passendem Namen."""
    try:
        tag = datetime.fromisoformat(str(x.get("zeit"))).date()
    except ValueError:
        return False
    if not (b.von - timedelta(days=VORLAUF) <= tag <= b.bis):
        return False
    if x.get("person"):
        return x["person"] == _person(b)
    return x.get("zimmer") == zid and bool(_woerter(x.get("name", "")) & _woerter(b.name))


def status(stand, heute: date, vorschau: int = VORSCHAU) -> list[HZeile]:
    """Alle, die heute im Haus sind oder in den nächsten ``vorschau`` Tagen einziehen (ohne Mieter) – offen zuerst."""
    best = _lesen().get("bestaetigungen") or []
    erg = []
    for zid, bs in stand.lage.belegungen.items():
        for b in bs:
            if b.art not in ("belegt", "geplant") or not b.name or b.name == zp.PIVOT_NAME:
                continue
            if zp.belegung_gruppe(b) == "Mieter" or b.bis < heute or b.von > heute + timedelta(days=vorschau):
                continue
            treffer = [x for x in best if _gilt(x, b, zid)]
            x = max(treffer, key=lambda t: str(t.get("zeit"))) if treffer else None
            erg.append(HZeile(zid, b.name, _person(b), b.von, b.bis, str(x.get("zeit")) if x else "",
                              ("von Hand" if x.get("hand") else "QR") if x else "", str(x.get("id")) if x else ""))
    return sorted(erg, key=lambda z: (bool(z.bestaetigt), z.von, z.zimmer))


def offene(stand, heute: date) -> list[HZeile]:
    return [z for z in status(stand, heute) if not z.bestaetigt and z.von <= heute]


def von_hand(zimmer: str, person: str, name: str, jetzt: datetime | None = None) -> str:
    from .kern import _schritt, kurz

    jetzt = jetzt or datetime.now()

    def tun():
        d = _lesen()
        d.setdefault("bestaetigungen", []).append({
            "id": f"hand|{uuid.uuid4().hex[:10]}", "zeit": jetzt.isoformat(timespec="minutes"), "zimmer": zimmer,
            "zimmer_text": kurz(zimmer), "name": name, "person": person, "person_name": name, "hinweis": "", "hand": True})
        _schreiben(d)
    _schritt(f"Hausordnung bestätigt: {name}", tun, [DATEI])
    return f"Hausordnung für {name} als bestätigt vermerkt"


def zuruecknehmen(bid: str) -> str:
    from .kern import _schritt

    def tun():
        d = _lesen()
        d["bestaetigungen"] = [x for x in d.get("bestaetigungen") or [] if x.get("id") != bid]
        _schreiben(d)
    _schritt("Hausordnung-Bestätigung zurückgenommen", tun, [DATEI])
    return "Bestätigung zurückgenommen – die Person steht wieder auf „offen“"


# ---- 1.52: Aushang im Flur ------------------------------------------------------------------------------------------

AUSHANG = {"hausordnung": "Hausordnung", "internatsordnung": "Internatsordnung"}


def aushang() -> dict[str, str]:
    d = _lesen().get("aushang") or {}
    return {k: str(d.get(k) or "") for k in AUSHANG} if isinstance(d, dict) else {k: "" for k in AUSHANG}


ZIMMER_STANDARD = ["internatsordnung"]     # 1.80: aufs Zimmerblatt nur die Internatsordnung (2 QR-Codes, nicht überladen)


def zimmer_ordnungen() -> list[str]:
    """Welche Ordnungen auf dem Zimmer-Aushang stehen (Hausordnung hängt im Flur)."""
    w = _lesen().get("zimmer_ordnungen")
    return [k for k in AUSHANG if k in w] if isinstance(w, list) else list(ZIMMER_STANDARD)


def zimmer_ordnungen_setzen(keys: list[str]) -> str:
    from .kern import _schritt

    neu = [k for k in AUSHANG if k in set(keys or [])]

    def tun():
        d = _lesen()
        d["zimmer_ordnungen"] = neu
        _schreiben(d)
    _schritt("Zimmer-Aushang: Ordnungen", tun, [DATEI])
    return ("Zimmer-Aushang: „Etwas kaputt?“ + " + " + ".join(AUSHANG[k] for k in neu)) if neu else \
        "Zimmer-Aushang: nur „Etwas kaputt?“"


def aushang_setzen(hausordnung: str, internatsordnung: str) -> str:
    """Links zu den Dokumenten speichern (gilt für alle PCs des Standorts)."""
    from .kern import _schritt

    neu = {"hausordnung": (hausordnung or "").strip(), "internatsordnung": (internatsordnung or "").strip()}
    for k, v in neu.items():
        if v and not re.match(r"^https://", v, re.I):
            raise ValueError(f"{AUSHANG[k]}: bitte den vollständigen Link einfügen (beginnt mit https://).")

    def tun():
        d = _lesen()
        d["aushang"] = neu
        _schreiben(d)
    _schritt("Aushang Hausordnung", tun, [DATEI])
    n = sum(1 for v in neu.values() if v)
    return f"{n} Link(s) für den Aushang gespeichert" if n else "Links für den Aushang entfernt"


def aushang_html(links: dict[str, str], logo: str = "", standort: str = "", telefon: str | None = None) -> str:
    """A4 hochkant: Überschrift, je Dokument ein großer QR-Code mit Beschriftung, kurzer Hinweis."""
    from html import escape

    from .qr_kern import svg

    eintraege = [(AUSHANG[k], v) for k, v in links.items() if v and k in AUSHANG]
    if not eintraege:
        raise ValueError("Bitte zuerst mindestens einen Link (Hausordnung oder Internatsordnung) speichern.")
    gross = len(eintraege) == 1
    bloecke = "".join(
        f'<div class="b"><div class="q">{svg(url, modul=1)}</div><div class="t">{escape(titel)}</div></div>'
        for titel, url in eintraege)
    titel = " und ".join(t for t, _u in eintraege)
    from . import qr_meldungen_kern as qm

    tel = qm.telefon_text(telefon)
    return ("<!doctype html><html lang='de'><meta charset='utf-8'><title>Aushang</title><style>"
            "@page{size:A4 portrait;margin:14mm}body{font-family:Segoe UI,Arial,sans-serif;margin:0;color:#1f2a33;"
            "text-align:center}"
            ".k{display:flex;align-items:center;justify-content:center;gap:6mm;margin-top:6mm}.k img{height:26mm}"
            "h1{font-size:30pt;margin:8mm 0 2mm}.u{font-size:14pt;color:#45525c;margin-bottom:10mm}"
            ".r{display:flex;justify-content:center;gap:14mm;flex-wrap:wrap}"
            f".q svg{{width:{'120mm' if gross else '78mm'};height:{'120mm' if gross else '78mm'}}}"
            ".t{font-size:18pt;font-weight:700;margin-top:3mm}"
            ".h{font-size:12pt;color:#45525c;margin-top:12mm;line-height:1.5}"
            ".p{font-size:15pt;font-weight:700;margin-top:8mm}"
            "</style><body>"
            + (f"<div class='k'><img src='{logo}' alt=''></div>" if logo else "")
            + f"<h1>{escape(titel)}</h1><div class='u'>{escape(standort) if standort else ''}</div>"
            + f"<div class='r'>{bloecke}</div>"
            + "<div class='h'>Mit der Handy-Kamera scannen – das Dokument öffnet sich im Browser.<br>"
              "Bitte lesen Sie es aufmerksam. Bei Fragen hilft Ihnen der Internatsdienst.</div>"
            + (f"<div class='p'>{escape(tel)}</div>" if tel else "") + "</body></html>")


# ---- 1.53: Zimmer-Aushang – Mängel-QR und Ordnungen auf einem Blatt -------------------------------------------------

def zimmer_aushang_html(maengel_link: str, zimmer: list[tuple[str, str]], links: dict[str, str], logo: str = "",
                        standort: str = "", telefon: str | None = None, auf_zimmer: list[str] | None = None) -> str:
    """Je Zimmer ein halbes A4-Blatt (A5 quer, zwei je Seite zum Teilen): Träger-Logo, Zimmernummer, QR „Etwas kaputt?“
    (Mängel-Formular mit Zimmer und Prüfcode) und je ein QR für Hausordnung und Internatsordnung."""
    from html import escape

    from . import qr_meldungen_kern as qm
    from .qr_kern import svg

    if not maengel_link:
        raise ValueError("Zuerst den Formular-Link für die Mängelmeldung speichern (1 · Formular-Link).")
    auf_zimmer = zimmer_ordnungen() if auf_zimmer is None else auf_zimmer      # 1.80: Standard nur Internatsordnung
    ordnungen = [(AUSHANG[k], v) for k, v in links.items() if v and k in AUSHANG and k in auf_zimmer]
    n_qr = 1 + len(ordnungen)
    qr_mm = {1: 70, 2: 60}.get(n_qr, 48)                                       # weniger Codes → größer, mehr Luft
    breite = {1: 90, 2: 80}.get(n_qr, 56)
    g = qm.geheim() if qm.CODE_PLATZHALTER in maengel_link else ""
    tel = qm.telefon_text(telefon)
    blaetter = []
    for zid, kurz in zimmer:
        url = qm.zimmer_link(maengel_link, kurz, qm.code_fuer(zid, g) if g else "")
        qrs = [("Etwas kaputt?", "Hier melden – anonym", url)] + [(t, "bitte lesen", u) for t, u in ordnungen]
        bloecke = "".join(f'<div class="b"><div class="q">{svg(u, modul=1)}</div><div class="t">{escape(t)}</div>'
                          f'<div class="z">{escape(z)}</div></div>' for t, z, u in qrs)
        blaetter.append(
            "<div class='s'><div class='k'>" + (f"<img src='{logo}' alt=''>" if logo else "<span></span>")
            + f"<div class='n'><small>Zimmer</small>{escape(kurz)}</div></div>"
            + f"<div class='r'>{bloecke}</div>"
            + (f"<div class='p'>{escape(tel)}</div>" if tel else "")
            + f"<div class='f'>{escape(standort)} · Mit der Handy-Kamera scannen – bei Fragen hilft der Internatsdienst."
              "</div></div>")
    return ("<!doctype html><html lang='de'><meta charset='utf-8'><title>Zimmer-Aushang</title><style>"
            "@page{size:A4 portrait;margin:8mm}body{font-family:Segoe UI,Arial,sans-serif;margin:0;color:#1f2a33}"
            ".s{height:136mm;box-sizing:border-box;padding:7mm 8mm;border-bottom:0.3mm dashed #999;break-inside:avoid;"
            "display:flex;flex-direction:column;justify-content:space-between}"
            ".s:nth-child(2n){border-bottom:none;break-after:page}"
            ".k{display:flex;justify-content:space-between;align-items:center}.k img{height:20mm}"
            ".n{font-size:30pt;font-weight:700;text-align:right;line-height:1}.n small{display:block;font-size:11pt;"
            "font-weight:400;color:#45525c}"
            ".r{display:flex;justify-content:space-evenly;align-items:flex-start;gap:6mm}"
            f".b{{text-align:center;width:{breite}mm}}.q svg{{width:{qr_mm}mm;height:{qr_mm}mm}}"
            ".t{font-size:14pt;font-weight:700;margin-top:2mm}.z{font-size:9.5pt;color:#45525c}"
            ".f{font-size:9pt;color:#45525c;text-align:center}.p{font-size:13pt;font-weight:700;text-align:center}"
            "</style><body>" + "".join(blaetter) + "</body></html>")
