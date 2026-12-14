"""4.1: Übersicht „Wer hat welches Hilfsmittel?“ fürs Handy – als Excel-Datei in einem OneDrive-/SharePoint-Ordner.

Das Formular hinter dem QR-Etikett kann keine Daten aus INNternat anzeigen. Deshalb schreibt INNternat (auf dem PC,
auf dem der Ordner eingetragen ist) alle paar Minuten eine Liste aller Geräte: Nummer, Hilfsmittel, Standort, Zustand,
bei wem, seit wann, zurück bis. Die Datei wird nur neu geschrieben, wenn sich etwas geändert hat. In der Beschreibung
des Formulars steht ein Link auf diese Datei („Wer hat welches Gerät?“) – am Handy öffnet sie sich in Excel.

Datenschutz: Standardmäßig steht nur Nachname und Anfangsbuchstabe des Vornamens in der Liste („Muster, A.“), keine
TN-Nummer. Der Ordner gehört nur für Mitarbeitende freigegeben.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from datetime import date, datetime
from pathlib import Path

from . import hilfsmittel_kern as hk

DATEINAME = "Hilfsmittel_Uebersicht.xlsx"
EINSTELLUNG_ORDNER = "hm_uebersicht_ordner"          # je PC (netz_kern.persoenlich) – der OneDrive-Pfad ist je PC anders
EINSTELLUNG_VOLL = "hm_uebersicht_voll"              # True: volle Namen statt „Muster, A.“
KOPF = ["Nr.", "Hilfsmittel", "Variante", "Haus", "Raum", "Zustand", "bei", "seit", "zurück bis", "Hinweis"]
_STAND = {"hash": "", "pfad": "", "geschrieben": None, "fehler": ""}


def name_kurz(name: str) -> str:
    """„Muster, Anna Lena“ → „Muster, A.“; „Anna Muster“ → „Muster, A.“; Kurzformen („Fr. Muster“) bleiben. Rein."""
    t = " ".join((name or "").split())
    if not t or re.match(r"(?i)^(fr|frau|hr|herr)\.?\s", t):
        return t
    if "," in t:
        nach, vor = (x.strip() for x in t.split(",", 1))
    else:
        teile = t.split()
        if len(teile) < 2:
            return t
        nach, vor = teile[-1], " ".join(teile[:-1])
    return f"{nach}, {vor[0]}." if vor else nach


def _d(iso: str) -> str:
    try:
        return f"{date.fromisoformat(iso):%d.%m.%Y}" if iso else ""
    except ValueError:
        return ""


def zeilen(d: dict | None = None, voll: bool = False, heute: date | None = None) -> list[list[str]]:
    """Eine Zeile je Gerät im Dienst, nach Nummer sortiert. 4.6: Spalte „Hinweis“ – Maßnahme endet/beendet.
    Rein (bis auf ``hk.laden`` und die Teilnehmerliste)."""
    d = hk.laden() if d is None else d
    o = hk.offen_je_geraet(d)
    try:
        from . import hilfsmittel_ende as he

        hinw = he.je_geraet(heute or date.today(), d)
    except Exception:                                   # noqa: BLE001 – Hinweis ist Zusatz
        hinw = {}
    erg = []
    for g in sorted(hk.geraete(d), key=lambda g: g.nr):
        if not g.im_dienst:
            continue
        a = o.get(g.id)
        st = hk.status(g, o)
        erg.append([g.nr, g.art, g.bezeichnung, g.haus, g.raum or ("" if g.haus else g.ort), hk.ZUSTAENDE.get(st, st),
                    (a.name if voll else name_kurz(a.name)) if a else "", _d(a.aus) if a else "",
                    _d(a.bis) if a else "", h.kurz if a and (h := hinw.get(g.id)) else ""])
    return erg


def ordner() -> str:
    from .netz_kern import persoenlich

    return str(persoenlich(EINSTELLUNG_ORDNER, "", je_standort=True) or "")


def voll() -> bool:
    from .netz_kern import persoenlich

    return bool(persoenlich(EINSTELLUNG_VOLL, False, je_standort=True))


def einstellen(pfad: str, volle_namen: bool = False) -> str:
    from .netz_kern import persoenlich_setzen

    pfad = (pfad or "").strip().strip('"')
    if pfad and not Path(pfad).is_dir():
        raise ValueError(f"Den Ordner gibt es auf diesem PC nicht: {pfad}")
    persoenlich_setzen(EINSTELLUNG_ORDNER, pfad, je_standort=True)
    persoenlich_setzen(EINSTELLUNG_VOLL, bool(volle_namen), je_standort=True)
    _STAND.update(hash="")
    return (f"Übersicht wird in „{pfad}“ geschrieben" if pfad else "Übersicht fürs Handy ausgeschaltet")


def schreiben(pfad_ordner: str | None = None, volle_namen: bool | None = None, immer: bool = False,
              jetzt: datetime | None = None) -> str:
    """Datei schreiben, wenn sich etwas geändert hat (oder ``immer``). Text oder "" (nichts zu tun)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    o = pfad_ordner if pfad_ordner is not None else ordner()
    if not o:
        return ""
    vn = voll() if volle_namen is None else volle_namen
    rows = zeilen(voll=vn)
    h = hashlib.sha256(repr((rows, vn)).encode()).hexdigest()
    ziel = Path(o) / DATEINAME
    if not immer and h == _STAND["hash"] and str(ziel) == _STAND["pfad"] and ziel.exists():
        return ""
    jetzt = jetzt or datetime.now()
    wb = Workbook()
    ws = wb.active
    ws.title = "Hilfsmittel"
    ws.append([f"Hilfsmittel – Stand {jetzt:%d.%m.%Y %H:%M} (aus INNternat, wird automatisch erneuert)"])
    ws["A1"].font = Font(bold=True)
    ws.append(KOPF)
    for c in ws[2]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="4F3A7D")
    for r in rows:
        ws.append(r)
    for i, b in enumerate((11, 26, 18, 6, 9, 14, 20, 11, 11, 30), 1):
        ws.column_dimensions[chr(64 + i)].width = b
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:J{max(2, len(rows) + 2)}"
    tmp = None
    try:
        Path(o).mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="~hm_", suffix=".xlsx", dir=o)      # erst fertig schreiben, dann ersetzen
        os.close(fd)
        wb.save(tmp)
        os.replace(tmp, ziel)
    except OSError as exc:
        _STAND.update(fehler=f"Übersicht nicht geschrieben: {exc}")
        if tmp:
            Path(tmp).unlink(missing_ok=True)
        return _STAND["fehler"]
    _STAND.update(hash=h, pfad=str(ziel), geschrieben=jetzt, fehler="")
    return f"Übersicht geschrieben: {len(rows)} Geräte"


def stand_text() -> str:
    if _STAND["fehler"]:
        return _STAND["fehler"]
    if _STAND["geschrieben"] is None:
        return "seit dem Start noch nicht geschrieben"
    return f"zuletzt geschrieben {_STAND['geschrieben']:%d.%m. %H:%M} (nur bei Änderungen)"


einstellen.ohne_rueckgaengig = True                     # Einstellung je PC – kein Schritt zum Rückgängigmachen


# ---- 4.2: Google-Tabelle über ein Apps-Script (ohne Installation, ohne Adminrechte) ---------------------------------
# In der Google-Tabelle läuft ein kleines Skript als „Web-App“. INNternat schickt ihm die Liste (nur bei Änderungen);
# das Skript prüft den Schlüssel und schreibt die Tabelle neu. Am Handy öffnet sich die Tabelle im Browser bzw. in der
# Tabellen-App. Ohne passenden Schlüssel schreibt das Skript nichts.

EINSTELLUNG_WEBAPP = "hm_uebersicht_webapp"
EINSTELLUNG_SCHLUESSEL = "hm_uebersicht_schluessel"
_GOOGLE = {"hash": "", "url": "", "gesendet": None, "fehler": ""}

APPS_SCRIPT = """// INNternat – Hilfsmittel. In der Google-Tabelle: Erweiterungen → Apps Script → einfügen → speichern →
// Bereitstellen. Schreibt die Übersicht ins Blatt „Übersicht“ und gibt INNternat die Antworten des verknüpften
// Google-Formulars (Blatt „Formularantworten …“). Andere Blätter werden nie verändert.
const SCHLUESSEL = 'SCHLUESSEL_HIER';
const ANTWORTEN = /^(Formularantworten|Form Responses)/i;

function uebersichtBlatt_(ss) {
  let sh = ss.getSheetByName('Übersicht');
  if (sh) return sh;
  const erstes = ss.getSheets()[0];
  if (/^(Tabelle|Tabellenblatt|Sheet)\\s*\\d*$/i.test(erstes.getName())) return erstes.setName('Übersicht');
  return ss.insertSheet('Übersicht');
}

function doPost(e) {
  const d = JSON.parse(e.postData.contents);
  if (d.schluessel !== SCHLUESSEL) return ContentService.createTextOutput('verweigert');
  const sh = uebersichtBlatt_(SpreadsheetApp.getActiveSpreadsheet());
  sh.clearContents();
  sh.getRange(1, 1).setValue(d.titel).setFontWeight('bold');
  sh.getRange(2, 1, 1, d.kopf.length).setValues([d.kopf]).setFontWeight('bold');
  if (d.zeilen.length) sh.getRange(3, 1, d.zeilen.length, d.kopf.length).setNumberFormat('@').setValues(d.zeilen);
  sh.setFrozenRows(2);
  return ContentService.createTextOutput('ok');
}

function doGet(e) {
  if (!e.parameter || e.parameter.schluessel !== SCHLUESSEL) return ContentService.createTextOutput('verweigert');
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheets().find(s => ANTWORTEN.test(s.getName()));
  const zeilen = sh ? sh.getDataRange().getDisplayValues() : [];
  return ContentService.createTextOutput(JSON.stringify({zeilen: zeilen})).setMimeType(ContentService.MimeType.JSON);
}
"""


def webapp() -> str:
    from .netz_kern import persoenlich

    return str(persoenlich(EINSTELLUNG_WEBAPP, "", je_standort=True) or "")


def schluessel() -> str:
    """Schlüssel für das Apps-Script – beim ersten Aufruf zufällig angelegt (je PC, der sendet)."""
    import secrets

    from .netz_kern import persoenlich, persoenlich_setzen

    s = str(persoenlich(EINSTELLUNG_SCHLUESSEL, "", je_standort=True) or "")
    if not s:
        s = secrets.token_urlsafe(18)
        persoenlich_setzen(EINSTELLUNG_SCHLUESSEL, s, je_standort=True)
    return s


def skript_text() -> str:
    return APPS_SCRIPT.replace("SCHLUESSEL_HIER", schluessel())


def webapp_setzen(url: str, volle_namen: bool | None = None) -> str:
    from .netz_kern import persoenlich_setzen

    url = (url or "").strip()
    if url and not re.match(r"^https://script\.google(usercontent)?\.com/.+/exec$", url):
        raise ValueError("Bitte die Web-App-URL aus Apps Script einfügen (beginnt mit https://script.google.com/ "
                         "und endet auf /exec).")
    persoenlich_setzen(EINSTELLUNG_WEBAPP, url, je_standort=True)
    if volle_namen is not None:
        persoenlich_setzen(EINSTELLUNG_VOLL, bool(volle_namen), je_standort=True)
    _GOOGLE.update(hash="")
    return "Google-Tabelle verbunden" if url else "Google-Tabelle getrennt"


webapp_setzen.ohne_rueckgaengig = True


def _post(url: str, daten: dict, timeout: int = 30) -> str:
    import json
    import urllib.request

    req = urllib.request.Request(url, data=json.dumps(daten).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:          # folgt der Weiterleitung von Google
        return r.read().decode("utf-8", "replace").strip()


def senden(url: str | None = None, volle_namen: bool | None = None, immer: bool = False,
           jetzt: datetime | None = None, post=None) -> str:
    """Liste an die Google-Tabelle schicken, wenn sich etwas geändert hat (oder ``immer``). Text oder ""."""
    u = url if url is not None else webapp()
    if not u:
        return ""
    vn = voll() if volle_namen is None else volle_namen
    rows = zeilen(voll=vn)
    h = hashlib.sha256(repr((rows, vn, u)).encode()).hexdigest()
    if not immer and h == _GOOGLE["hash"]:
        return ""
    jetzt = jetzt or datetime.now()
    daten = {"schluessel": schluessel(), "titel": f"Hilfsmittel – Stand {jetzt:%d.%m.%Y %H:%M} (aus INNternat)",
             "kopf": KOPF, "zeilen": [[str(x or "") for x in r] for r in rows]}
    try:
        antwort = (post or _post)(u, daten)
    except Exception as exc:                            # noqa: BLE001 – Netz/Proxy/Google: als Text melden
        _GOOGLE.update(fehler=f"Google-Tabelle nicht erreicht: {exc}")
        return _GOOGLE["fehler"]
    if antwort != "ok":
        _GOOGLE.update(fehler="Google-Tabelle hat abgelehnt" + (" – Schlüssel im Skript prüfen" if "verweigert" in antwort
                                                                 else f": {antwort[:120]}"))
        return _GOOGLE["fehler"]
    _GOOGLE.update(hash=h, url=u, gesendet=jetzt, fehler="")
    return f"Google-Tabelle aktualisiert: {len(rows)} Geräte"


def google_stand() -> str:
    if _GOOGLE["fehler"]:
        return _GOOGLE["fehler"]
    if _GOOGLE["gesendet"] is None:
        return "seit dem Start noch nicht gesendet"
    return f"zuletzt gesendet {_GOOGLE['gesendet']:%d.%m. %H:%M} (nur bei Änderungen)"
