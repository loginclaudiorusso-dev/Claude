"""3.4: Hilfsmittel per Handy buchen – QR-Etikett am Gerät → Microsoft Forms → INNternat.

INNternat läuft auf jedem PC lokal; ein Handy kann es nicht direkt erreichen. Deshalb derselbe Weg wie bei den
QR-Mängeln (``qr_meldungen_kern``), ohne Power Automate:

1. In Forms ein Formular „Hilfsmittel“ – Einstellung „Nur Personen in meiner Organisation“ (dann steht fest, wer
   gebucht hat). Fragen: *Gerät* (Text), *Code* (Text), *Was möchtest du tun?* (Auswahl: Ausgabe, Rückgabe, Defekt
   melden, Raum gewechselt), *Name oder TN-Nummer* (Text), *Raum* (Text), *Notiz* (Text).
   „… → Vorausgefüllte URL abrufen“: bei *Gerät* ``NR`` und bei *Code* ``CODE`` eintragen, Link kopieren, in
   INNternat einfügen.
2. INNternat druckt je Gerät ein Etikett: QR-Code mit dem Link (``NR`` → Inventarnummer, ``CODE`` → Prüfcode).
   Die Handykamera öffnet das Formular mit schon eingetragenem Gerät.
3. Die Antworten speichert Forms in einer Excel-Datei; mit OneDrive synchronisiert liegt sie auf dem PC. Ihren Pfad
   trägt man auf einem PC ein – INNternat liest sie alle paar Minuten (zusammen mit den QR-Meldungen).
4. Jede Antwort wird genau einmal verbucht: Ausgabe (Person aus der Teilnehmerliste, Rückgabe bis Maßnahmeende),
   Rückgabe, Defekt, Raumwechsel. Was nicht eindeutig ist (Name unbekannt, Code passt nicht, Gerät unbekannt), wird
   trotzdem gebucht, soweit möglich, und unter „Zu prüfen“ gezeigt.
"""

from __future__ import annotations

import re
import secrets
import shutil
import tempfile
import uuid
from dataclasses import asdict
from datetime import date, datetime
from html import escape
from pathlib import Path
from urllib.parse import quote

from . import hilfsmittel_kern as hk

PLATZHALTER = "NR"
CODE_PLATZHALTER = "CODE"
EINSTELLUNG_DATEI = "hm_antwortdatei"            # je PC (netz_kern.persoenlich)
AKTIONEN = {"ausgabe": "Ausgabe", "rueckgabe": "Rückgabe", "defekt": "Defekt melden", "raum": "Raum gewechselt"}
FRAGEN = [("Gerät (bitte nicht ändern)", "Text – vorausgefüllt mit NR"),
          ("Code (bitte nicht ändern)", "Text – vorausgefüllt mit CODE"),
          ("Was möchtest du tun?", "Auswahl: " + ", ".join(AKTIONEN.values())),
          ("Name oder TN-Nummer", "Text – nur bei Ausgabe nötig"),
          ("Raum", "Text – bei Ausgabe oder Raumwechsel, z. B. 11/309"),
          ("Notiz", "Text, freiwillig – z. B. was defekt ist")]


# ---- Formular-Link und Prüfcode -------------------------------------------------------------------------------------

def link(d: dict | None = None) -> str:
    return str(((hk.laden() if d is None else d).get("handy") or {}).get("link") or "")


def link_setzen(wert: str) -> str:
    wert = (wert or "").strip()
    if wert:
        if not re.match(r"https?://", wert):
            raise ValueError("Bitte den vollständigen Link aus Forms einfügen (beginnt mit https://).")
        wert = re.sub(r"=(nr|code)(?=&|#|$)", lambda m: "=" + m.group(1).upper(), wert, flags=re.I)
        if PLATZHALTER not in wert:
            raise ValueError("Im Link fehlt der Platzhalter NR – in Forms bei der Frage „Gerät“ NR eintragen und "
                             "„Vorausgefüllte URL abrufen“.")

    def aktion():
        d = hk.laden()
        d["handy"]["link"] = wert
        hk._speichern(d)
    hk._schritt("Hilfsmittel: Formular-Link", aktion)
    return "Formular-Link gespeichert" if wert else "Formular-Link entfernt"


def geheim() -> str:
    """Geheimwert für die Prüfcodes (Datenordner, alle PCs gleich) – beim ersten Druck angelegt."""
    from . import netz_kern

    if g := str((hk.laden().get("handy") or {}).get("geheim") or ""):
        return g
    with netz_kern.sperre():
        d = hk.laden()
        if not d["handy"].get("geheim"):
            d["handy"]["geheim"] = secrets.token_hex(16)
            hk._speichern(d)
        return d["handy"]["geheim"]


def code(nr: str, geheim_: str) -> str:
    from .qr_meldungen_kern import code_fuer

    return code_fuer("hm:" + nr, geheim_)


def geraet_link(vorlage: str, nr: str, code_: str = "") -> str:
    erg = vorlage.replace(PLATZHALTER, quote(nr, safe="")) if PLATZHALTER in vorlage else vorlage
    return erg.replace(CODE_PLATZHALTER, code_) if code_ and CODE_PLATZHALTER in erg else erg


def etiketten_html(vorlage: str, geraete: list[hk.Geraet], geheim_: str = "") -> str:
    """Druckbogen A4 für Etiketten 70 × 37 mm (3 × 8 je Blatt, randlos): QR-Code, Nummer, Art, Standort."""
    from .qr_kern import svg

    if not vorlage:
        raise ValueError("Zuerst den Formular-Link eintragen (Schritt 1).")
    if not geraete:
        raise ValueError("Keine Geräte ausgewählt.")
    g_ = geheim_ or (geheim() if CODE_PLATZHALTER in vorlage else "")
    karten = []
    for g in geraete:
        url = geraet_link(vorlage, g.nr, code(g.nr, g_) if g_ and CODE_PLATZHALTER in vorlage else "")
        ort = " · ".join(x for x in ((f"Haus {g.haus}" if g.haus else ""), (f"Raum {g.raum}" if g.raum else "")) if x)
        karten.append(f'<div class="e">{svg(url, modul=1)}<div class="r"><div class="n">{escape(g.nr)}</div>'
                      f'<div class="a">{escape(g.art)}</div><div class="o">{escape(ort)}</div>'
                      '<div class="h">Scannen: ausgeben · zurück · defekt</div></div></div>')
    return ("<!doctype html><html lang='de'><meta charset='utf-8'><title>Hilfsmittel-Etiketten</title><style>"
            "@page{size:A4;margin:0}body{font-family:Segoe UI,Arial,sans-serif;margin:0}"
            ".b{display:grid;grid-template-columns:repeat(3,70mm);grid-auto-rows:37mm;padding:0.5mm 0}"
            ".e{box-sizing:border-box;padding:3mm;display:flex;gap:2.5mm;align-items:center;overflow:hidden;"
            "break-inside:avoid;outline:0.1mm dashed #ccc}"
            ".e svg{width:29mm;height:29mm;flex:none}.r{min-width:0}"
            ".n{font-size:13pt;font-weight:700;font-family:Consolas,monospace}.a{font-size:8.5pt;font-weight:600}"
            ".o{font-size:7.5pt;color:#333}.h{font-size:6.5pt;color:#555;margin-top:1mm}"
            "@media print{.e{outline:none}}"
            f"</style><body><div class='b'>{''.join(karten)}</div></body></html>")


# ---- Antwortdatei (je PC) -------------------------------------------------------------------------------------------

def antwortdatei() -> str:
    from .netz_kern import persoenlich

    return str(persoenlich(EINSTELLUNG_DATEI, "", je_standort=True) or "")


def antwortdatei_setzen(pfad: str) -> str:
    from .netz_kern import persoenlich_setzen

    pfad = (pfad or "").strip().strip('"')
    if pfad and not pfad.lower().endswith(".xlsx"):
        raise ValueError("Bitte den Pfad der Excel-Datei (.xlsx) mit den Forms-Antworten angeben.")
    if pfad and not Path(pfad).exists():
        raise ValueError(f"Die Datei gibt es auf diesem PC nicht: {pfad}")
    persoenlich_setzen(EINSTELLUNG_DATEI, pfad, je_standort=True)
    return "Antwortdatei gespeichert – sie wird alle paar Minuten gelesen" if pfad else "Antwortdatei entfernt"


# ---- Lesen ------------------------------------------------------------------------------------------------------------

FELDER = {   # Spaltenwörter der eigenen Fragen (Wortanfang, klein)
    "nr": ("gerät", "geraet", "inventar", "nummer des geräts"),
    "code": ("code",),
    "aktion": ("was möchtest", "was moechtest", "aktion", "vorgang"),
    "person": ("name oder", "tn-n", "tn n", "teilnehm", "an wen", "für wen", "person"),
    "raum": ("raum",),
    "notiz": ("notiz", "bemerkung", "hinweis"),
}


def spalten(kopf: list) -> dict[str, int]:
    from .qr_meldungen_kern import SPALTEN as QS
    from .qr_meldungen_kern import _norm

    k = [_norm(x) for x in kopf]
    erg: dict[str, int] = {}
    for feld in ("id", "start", "ende"):
        for i, t in enumerate(k):
            if feld not in erg and any(t == s or t.startswith(s) for s in QS[feld]):
                erg[feld] = i
    for i, t in enumerate(k):
        if t in ("e-mail", "email"):
            erg["email"] = i
        elif t == "name":
            erg["wer"] = i
    fest = set(erg.values()) | {i for i, t in enumerate(k) if t in ("zeitpunkt der letzten änderung", "last modified time")}
    for feld, woerter in FELDER.items():
        for i, t in enumerate(k):
            if i in fest or i in erg.values():
                continue
            if any(re.search(rf"(^|\W){re.escape(w)}", t) for w in woerter):
                erg[feld] = i
                break
    return erg


def aktion_aus(text: str) -> str:
    t = (text or "").lower()
    if "rück" in t or "zurück" in t or "rueck" in t:
        return "rueckgabe"
    if "ausgab" in t or "ausgeb" in t or "verleih" in t:
        return "ausgabe"
    if "defekt" in t or "kaputt" in t:
        return "defekt"
    if "raum" in t or "umgezogen" in t or "standort" in t:
        return "raum"
    return ""


def lesen_xlsx(pfad) -> tuple[list[dict], str]:
    """Antworten als [{id, zeit, wer, nr, code, aktion, person, raum, notiz}], Fehlertext."""
    from openpyxl import load_workbook

    from .qr_meldungen_kern import _zeit

    pfad = Path(pfad)
    if not pfad.exists():
        return [], f"Antwortdatei nicht gefunden: {pfad}"
    with tempfile.TemporaryDirectory(prefix="innternat_hm_") as tmp:
        kopie = Path(tmp) / "antworten.xlsx"
        try:
            shutil.copy2(pfad, kopie)
            wb = load_workbook(kopie, read_only=True, data_only=True)
        except Exception as exc:                        # noqa: BLE001 – gesperrt, halb synchronisiert …
            return [], f"Antwortdatei nicht lesbar: {exc}"
        try:
            zeilen = list(wb.worksheets[0].iter_rows(values_only=True))
        finally:
            wb.close()
    if not zeilen:
        return [], "Die Antwortdatei ist leer."
    sp = spalten(list(zeilen[0]))
    if "id" not in sp:
        return [], "In der Antwortdatei fehlt die Spalte „ID“ – ist das die Antwortdatei von Forms?"
    if "nr" not in sp or "aktion" not in sp:
        return [], ("In der Antwortdatei fehlen die Fragen „Gerät“ oder „Was möchtest du tun?“ – bitte die Fragen wie "
                    "in der Anleitung benennen.")

    def w(z, feld):
        i = sp.get(feld)
        v = z[i] if i is not None and i < len(z) else None
        return " ".join(str(v).split()) if v not in (None, "") else ""
    erg = []
    for z in zeilen[1:]:
        if z is None or all(v in (None, "") for v in z) or not w(z, "id"):
            continue
        start = _zeit(z[sp["start"]]) if "start" in sp else ""
        erg.append({"id": f"{w(z, 'id')}|{start}", "zeit": _zeit(z[sp["ende"]]) if "ende" in sp else start,
                    "wer": w(z, "wer") or w(z, "email"), "nr": w(z, "nr"), "code": w(z, "code"),
                    "aktion": aktion_aus(w(z, "aktion")), "aktion_text": w(z, "aktion"), "person": w(z, "person"),
                    "raum": w(z, "raum"), "notiz": w(z, "notiz")})
    return erg, ""


# ---- Verbuchen ------------------------------------------------------------------------------------------------------

def _geraet_finden(d: dict, nr: str) -> dict | None:
    n = re.sub(r"\s+", "", nr or "").lower()
    return next((g for g in d["geraete"] if re.sub(r"\s+", "", g.get("nr", "")).lower() == n and n), None)


def _offen(d: dict, gid: str) -> dict | None:
    return next((a for a in d["ausgaben"] if a.get("geraet") == gid and not a.get("zurueck")), None)


INTERNAT = "Internat"


def _internat_personen(heute: date) -> list:
    """Internatsgäste aus der Anreiseliste als weitere Kandidaten (Rückgabe bis Abreise)."""
    from .teilnehmer_kern import Person

    try:
        from belegung import anreiseliste

        ps, _ = anreiseliste.laden()
    except Exception:                                   # noqa: BLE001 – nur Zusatz
        return []
    return [Person(p.name, p.tn_id or "", INTERNAT + (f" · {p.massnahme}" if p.massnahme else ""),
                   p.anreise.isoformat() if p.anreise else "", p.abreise.isoformat() if p.abreise else "")
            for p in ps if p.name and p.internat is not False]


def verbuchen(d: dict, roh: dict, heute: date, personen: list, geheim_: str, mit_code: bool) -> dict:
    """Eine Antwort in ``d`` buchen; Ergebnis als Buchung {…, status: ok|pruefen, grund}. Rein (ändert nur ``d``)."""
    from . import teilnehmer_kern as tk

    b = {k: roh.get(k, "") for k in ("id", "zeit", "wer", "nr", "aktion", "aktion_text", "person", "raum", "notiz")}
    b.update(status="ok", grund="", text="", erledigt="")
    gruende: list[str] = []
    g = _geraet_finden(d, roh.get("nr", ""))
    tag = (heute if not roh.get("zeit") else (datetime.fromisoformat(roh["zeit"]).date()
                                               if re.match(r"\d{4}-\d{2}-\d{2}", roh["zeit"]) else heute)).isoformat()
    wer = roh.get("wer") or "Handy"
    if g is None:
        b.update(status="pruefen", grund=f"Gerät „{roh.get('nr') or '?'}“ unbekannt", text="nicht gebucht")
        return b
    b["art"] = g.get("art", "")
    if mit_code and geheim_ and tk.falten(roh.get("code", "")).replace(" ", "") != code(g["nr"], geheim_).lower():
        gruende.append("Code passt nicht zum Etikett – Nummer von Hand geändert?")
    akt = roh.get("aktion", "")
    offen = _offen(d, g["id"])
    notiz = f"per Handy ({wer})" + (f": {roh['notiz']}" if roh.get("notiz") else "")
    if akt == "ausgabe":
        eingabe = roh.get("person", "")
        if not eingabe:
            b.update(status="pruefen", grund="Ausgabe ohne Name", text="nicht gebucht")
            return b
        treffer = tk.finden(eingabe, heute, personen)
        p = treffer[0] if len(treffer) == 1 else None
        if p is None:
            gruende.append("Name nicht in der Teilnehmerliste" if not treffer else
                           f"Name nicht eindeutig ({len(treffer)} Personen)")
        if offen is not None:                          # stand noch bei jemand anderem → dort zurück
            offen["zurueck"], offen["rueck_zustand"] = tag, "verfuegbar"
            offen["notiz"] = "; ".join(x for x in (offen.get("notiz", ""), f"per Handy weitergegeben ({wer})") if x)
        raum = roh.get("raum", "")
        if raum:
            g["raum"] = raum
            g["ort"] = " · ".join(x for x in ((f"Haus {g['haus']}" if g.get("haus") else ""), f"Raum {raum}") if x)
        name = p.name if p else eingabe
        d["ausgaben"].append(asdict(hk.Ausgabe(uuid.uuid4().hex[:10], g["art"], name, "", tag, p.bis if p else "", "",
                                               notiz + (f" · {p.massnahme}" if p and p.massnahme else ""), g["id"],
                                               "Internat" if p and p.massnahme.startswith(INTERNAT) else hk.KURS)))
        if p is not None and not p.massnahme.startswith(INTERNAT):       # 4.0: gefunden → TN-Nummer merken
            d["ausgaben"][-1].update(tn=p.tn, name_geprueft="tn")
        b["text"] = f"an {name} ausgegeben" + (f", zurück bis {date.fromisoformat(p.bis):%d.%m.%Y}" if p and p.bis else "")
    elif akt == "rueckgabe":
        if offen is None:
            b["text"] = "Rückgabe – war nicht als ausgegeben eingetragen"
        else:
            offen["zurueck"], offen["rueck_zustand"] = tag, "verfuegbar"
            offen["notiz"] = "; ".join(x for x in (offen.get("notiz", ""), notiz) if x)
            b["text"] = f"von {offen.get('name')} zurück"
        if g.get("zustand") not in ("defekt", "ausgesondert"):
            g["zustand"] = "verfuegbar"
        if roh.get("raum"):
            g["raum"] = roh["raum"]
    elif akt == "defekt":
        g["zustand"] = "defekt"
        g["notiz"] = "; ".join(x for x in (g.get("notiz", ""), f"{tag}: defekt gemeldet – {notiz}") if x)
        b["text"] = "als defekt gemeldet"
    elif akt == "raum":
        if not roh.get("raum"):
            b.update(status="pruefen", grund="Raumwechsel ohne Raum", text="nicht gebucht")
            return b
        g["raum"] = roh["raum"]
        g["ort"] = " · ".join(x for x in ((f"Haus {g['haus']}" if g.get("haus") else ""), f"Raum {roh['raum']}") if x)
        b["text"] = f"jetzt in Raum {roh['raum']}"
    else:
        b.update(status="pruefen", grund=f"Aktion „{roh.get('aktion_text') or '?'}“ unbekannt", text="nicht gebucht")
        return b
    if gruende:
        b.update(status="pruefen", grund="; ".join(gruende))
    return b


_STAND = {"mtime": None, "pfad": "", "gelesen": None, "fehler": "", "neu": 0}


def einlesen(pfad: str | None = None, immer: bool = False, heute: date | None = None) -> tuple[int, str]:
    """Neue Antworten holen und verbuchen (unter der Schreibsperre). (Anzahl neu, Fehlertext)."""
    from . import netz_kern
    from . import teilnehmer_kern as tk

    heute = heute or date.today()
    pfad = pfad if pfad is not None else antwortdatei()
    if not pfad:
        return 0, ""
    try:
        mt = Path(pfad).stat().st_mtime
    except OSError:
        _STAND.update(fehler=f"Antwortdatei nicht gefunden: {pfad}")
        return 0, _STAND["fehler"]
    if not immer and _STAND["pfad"] == pfad and _STAND["mtime"] == mt:
        return 0, ""
    zeilen, fehler = lesen_xlsx(pfad)
    _STAND.update(gelesen=datetime.now(), fehler=fehler, neu=0)
    if fehler:
        return 0, fehler
    bekannt = {b.get("id") for b in hk.laden()["buchungen"]}
    neu_roh = sorted((z for z in zeilen if z["id"] not in bekannt), key=lambda z: z["zeit"])
    n = 0
    if neu_roh:
        personen = tk.personen() + _internat_personen(heute)
        with netz_kern.sperre():
            d = hk.laden()
            bekannt = {b.get("id") for b in d["buchungen"]}
            vorlage = link(d)
            g = str(d["handy"].get("geheim") or "")
            for z in neu_roh:
                if z["id"] in bekannt:
                    continue
                d["buchungen"].append(verbuchen(d, z, heute, personen, g, CODE_PLATZHALTER in vorlage))
                n += 1
            d["buchungen"] = d["buchungen"][-2000:]
            if n:
                hk._speichern(d)
    _STAND.update(mtime=mt, pfad=pfad, neu=n)
    return n, ""


def stand_text() -> str:
    if _STAND["gelesen"] is None:
        return "noch nicht eingelesen (seit dem Start)"
    t = f"zuletzt gelesen {_STAND['gelesen']:%H:%M}"
    return t + (f" – {_STAND['fehler']}" if _STAND["fehler"] else f", {_STAND['neu']} neu")


def buchungen(d: dict | None = None) -> list[dict]:
    return list(reversed((hk.laden() if d is None else d)["buchungen"]))


def zu_pruefen(d: dict | None = None) -> list[dict]:
    return [b for b in buchungen(d) if b.get("status") == "pruefen" and not b.get("erledigt")]


def erledigen(bid: str, heute: date | None = None) -> str:
    """Eine zu prüfende Buchung als geklärt markieren."""
    heute = heute or date.today()

    def aktion():
        d = hk.laden()
        b = next((b for b in d["buchungen"] if b.get("id") == bid), None)
        if b is None:
            raise ValueError("Buchung nicht gefunden.")
        b["erledigt"] = heute.isoformat()
        hk._speichern(d)
    hk._schritt("Handy-Buchung geklärt", aktion)
    return "Als geklärt markiert"
