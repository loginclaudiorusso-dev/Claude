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
KOPF = ["Nr.", "Hilfsmittel", "Variante", "Haus", "Raum", "Zustand", "bei", "seit", "zurück bis"]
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


def zeilen(d: dict | None = None, voll: bool = False) -> list[list[str]]:
    """Eine Zeile je Gerät im Dienst, nach Nummer sortiert. Rein (bis auf ``hk.laden``)."""
    d = hk.laden() if d is None else d
    o = hk.offen_je_geraet(d)
    erg = []
    for g in sorted(hk.geraete(d), key=lambda g: g.nr):
        if not g.im_dienst:
            continue
        a = o.get(g.id)
        st = hk.status(g, o)
        erg.append([g.nr, g.art, g.bezeichnung, g.haus, g.raum or ("" if g.haus else g.ort), hk.ZUSTAENDE.get(st, st),
                    (a.name if voll else name_kurz(a.name)) if a else "", _d(a.aus) if a else "",
                    _d(a.bis) if a else ""])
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
    for i, b in enumerate((11, 26, 18, 6, 9, 14, 20, 11, 11), 1):
        ws.column_dimensions[chr(64 + i)].width = b
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:I{max(2, len(rows) + 2)}"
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
