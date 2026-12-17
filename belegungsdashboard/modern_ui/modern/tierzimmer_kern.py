"""4.20: Unterlagen fürs Tierzimmer – vorbefüllen, hinterlegen, per E-Mail senden, erinnern, Rücklauf verfolgen.

* **Vorlage:** das eigene Word-Dokument (DOCX mit klassischen Formularfeldern) – einmal hochgeladen, liegt im
  gemeinsamen Datenordner ``Vorlagen/Tierzimmer/Unterbringung_mit_Tier.docx`` (nicht im Programm, gilt für alle
  Standorte). Ohne Vorlage passiert nichts außer einem Hinweis.
* **Vorbefüllen** (:func:`befuellen`, rein): Textfelder werden über die Beschriftung links in derselben Tabellenzeile
  gefunden (Mapping in den Einstellungen, Standard :data:`STANDARD_MAPPING`) – ersetzt wird nur das Feldergebnis, das
  Feld bleibt in Word ausfüllbar, Layout/Logo/Kopfzeile bleiben. Dazu „TN-ID:“ in der Kopfzeile und Platzhalter wie
  ``{{MITARBEITER}}``. Alle übrigen Felder (Tier, Nachweise, Unterschriften) bleiben leer.
* **Auslöser:** jede gespeicherte Zuweisung in ein Tier-Zimmer (Stammdaten „Tiere“) – eingehängt in
  ``zimmerplan.zuweisungen_speichern`` – und im 15-Minuten-Takt (:func:`abgleichen`) alle, die laut Plan/Gebäudeplan
  in einem Tierzimmer wohnen werden. Wechsel in ein anderes Tierzimmer → neu vorbefüllt (solange nicht
  unterschrieben); aus den Tierzimmern heraus → „entfällt“.
* **Status:** vorbefüllt → ausgehändigt (nach Erstversand oder per Klick) → unterschrieben (Upload); je Wechsel
  Zeitstempel und wer; Erinnerungen mit Zeitstempel. Daten je Standort in ``importe/modern_tierzimmer.json``,
  Dateien in der Teilnehmer-Akte.
* **E-Mail:** über das klassische Outlook mit Anhang (direkt oder als Entwurf); ohne Outlook als ``.eml``-Entwurf mit
  Anhang. Vorlagen A (Erstversand) und B (Erinnerung) mit ``{{Vorname}}``, ``{{Nachname}}``, ``{{Zimmernummer}}``.

Ohne NiceGUI, damit es testbar bleibt.
"""

from __future__ import annotations

import io
import logging
import re
import zipfile
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path
from xml.sax.saxutils import escape

from belegung import speicher

log = logging.getLogger(__name__)

DATEI = f"{speicher.IMPORT_ORDNER}/modern_tierzimmer.json"
EINSTELLUNG = "modern_tierzimmer"
VORLAGE_ORDNER = Path("Vorlagen") / "Tierzimmer"
VORLAGE_NAME = "Unterbringung_mit_Tier.docx"
STATUS = {"vorbefuellt": "vorbefüllt", "ausgehaendigt": "ausgehändigt", "unterschrieben": "unterschrieben hochgeladen",
          "entfaellt": "entfällt"}
OFFEN = ("vorbefuellt", "ausgehaendigt")
QUELLEN = {"": "– leer lassen (Teilnehmer/in)", "name": "Name, Vorname", "vorname": "Vorname", "nachname": "Nachname",
           "tn_id": "TN-Nummer", "massnahme": "Maßnahme", "zeitraum": "Unterbringungszeitraum", "anreise": "Anreise",
           "abreise": "Abreise", "zimmer": "Zimmer (Haus · Etage · Nr.)", "email": "E-Mail"}
STANDARD_MAPPING = {"name, vorname": "name", "maßnahme": "massnahme", "unterbringungszeitraum": "zeitraum",
                    "unterbringung in": "zimmer"}
DRINGEND_TAGE = 3

VORLAGE_A = ("Willkommen im Internat – Unterlagen für Ihr Tierzimmer (Zimmer {{Zimmernummer}})",
             "Hallo {{Vorname}} {{Nachname}},\n\n"
             "herzlich willkommen bei uns! Wir freuen uns, Sie bald in Zimmer {{Zimmernummer}} begrüßen zu dürfen.\n\n"
             "Im Anhang finden Sie die Unterlagen für Ihr Tierzimmer. Um Ihnen den Start so einfach wie möglich zu "
             "machen, haben wir Ihre Grunddaten bereits für Sie vorbefüllt.\n\n"
             "Bitte prüfen Sie die Angaben kurz, ergänzen Sie die noch offenen Felder (u. a. die Angaben zu Ihrem Tier) "
             "und schicken Sie uns das unterschriebene Dokument einfach per E-Mail zurück – oder geben Sie es bei Ihrer "
             "Anreise direkt bei uns ab.\n\n"
             "Falls vorab noch Fragen auftauchen, melden Sie sich jederzeit gerne bei uns.\n\n"
             "Viele Grüße\nIhr Team vom Internatsdienst")
VORLAGE_B = ("Kurze Erinnerung: Unterlagen für Ihr Tierzimmer (Zimmer {{Zimmernummer}})",
             "Hallo {{Vorname}} {{Nachname}},\n\n"
             "bei einem kurzen Blick in unsere Unterlagen ist uns aufgefallen, dass das unterschriebene Dokument für Ihr "
             "Tierzimmer (Zimmer {{Zimmernummer}}) noch fehlt.\n\n"
             "Kein Problem, falls es im Alltag untergegangen ist – zur Sicherheit haben wir Ihnen das vorbefüllte "
             "Dokument noch einmal angehängt. Bitte ergänzen Sie kurz die offenen Angaben und schicken Sie es uns "
             "unterschrieben per E-Mail zurück oder geben Sie es einfach direkt bei uns ab.\n\n"
             "Falls noch Fragen offen sind, helfen wir Ihnen jederzeit gerne weiter.\n\n"
             "Viele Grüße\nIhr Team vom Internatsdienst")
STANDARD = {"mapping": STANDARD_MAPPING, "mail_a": list(VORLAGE_A), "mail_b": list(VORLAGE_B), "entwurf": False,
            "absender": "", "hinweis_tage": 0}
_ORIG: dict = {}


# ---- DOCX vorbefüllen (rein) ------------------------------------------------------------------------------------------

_ROW = re.compile(r"<w:tr[ >].*?</w:tr>", re.S)
_CELL = re.compile(r"<w:tc>.*?</w:tc>|<w:tc .*?</w:tc>", re.S)
_T = re.compile(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)")


def _text(xml: str) -> str:
    return "".join(m.group(2) for m in _T.finditer(xml))


def norm(label: str) -> str:
    """Beschriftung vereinheitlichen: klein, ohne Doppelpunkt/Sternchen und doppelte Leerzeichen. Rein."""
    return re.sub(r"\s+", " ", re.sub(r"[:*]", "", label or "")).strip().lower()


def _feld_fuellen(zelle: str, wert: str) -> str:
    """Das erste FORMTEXT-Feld der Zelle mit ``wert`` füllen (nur das Ergebnis; das Feld bleibt). Rein."""
    i = zelle.find("FORMTEXT")
    if i < 0:
        return zelle
    s = zelle.find('w:fldCharType="separate"', i)
    e = zelle.find('w:fldCharType="end"', s)
    if s < 0 or e < 0:
        return zelle
    s_ende = zelle.find("</w:r>", s) + len("</w:r>")
    e_start = zelle.rfind("<w:r>", 0, e)
    e_start = max(e_start, zelle.rfind("<w:r ", 0, e))
    mitte = zelle[s_ende:e_start]
    wert_xml = escape(wert)
    if _T.search(mitte):
        erst = [True]

        def ersetzen(m):
            if erst[0]:
                erst[0] = False
                return f'<w:t xml:space="preserve">{wert_xml}</w:t>'
            return m.group(1) + m.group(3)
        mitte = _T.sub(ersetzen, mitte)
    else:
        mitte = f'<w:r><w:t xml:space="preserve">{wert_xml}</w:t></w:r>' + mitte
    return zelle[:s_ende] + mitte + zelle[e_start:]


def felder(docx: bytes) -> list[dict]:
    """Erkannte Felder: je Tabellenzeile Beschriftung + Anzahl Textfelder/Kästchen; dazu Platzhalter ``{{…}}``. Rein."""
    with zipfile.ZipFile(io.BytesIO(docx)) as z:
        x = z.read("word/document.xml").decode("utf-8")
    erg = []
    for row in _ROW.findall(x):
        zellen = _CELL.findall(row)
        label = next((_text(c) for c in zellen if "FORMTEXT" not in c and _text(c).strip()), "")
        n_t, n_k = row.count("FORMTEXT"), row.count("FORMCHECKBOX")
        if n_t or n_k:
            erg.append({"label": label.strip(), "schluessel": norm(label), "textfelder": n_t, "kaestchen": n_k})
    for p in sorted(set(re.findall(r"\{\{[A-Za-zÄÖÜäöüß_]+\}\}", _text(x)))):
        erg.append({"label": p, "schluessel": p, "textfelder": 0, "kaestchen": 0})
    return erg


def befuellen(docx: bytes, werte: dict[str, str], tn_id: str = "", platzhalter: dict[str, str] | None = None) -> bytes:
    """Vorbefülltes DOCX. ``werte``: {normierte Beschriftung: Text} – nur Zeilen, deren Beschriftung passt und die
    ein Textfeld haben. ``tn_id`` nach „TN-ID:“ (Kopfzeile/Dokument). ``platzhalter``: {"{{X}}": Text}. Alle anderen
    Teile des Archivs bleiben byte-gleich. Rein."""
    platzhalter = platzhalter or {}
    quelle = zipfile.ZipFile(io.BytesIO(docx))
    ausgabe = io.BytesIO()
    with zipfile.ZipFile(ausgabe, "w", zipfile.ZIP_DEFLATED) as ziel:
        for info in quelle.infolist():
            daten = quelle.read(info.filename)
            if info.filename.startswith("word/") and info.filename.endswith(".xml") and \
                    (info.filename == "word/document.xml" or "/header" in info.filename or "/footer" in info.filename):
                x = daten.decode("utf-8")
                if info.filename == "word/document.xml":
                    def zeile(m):
                        row = m.group(0)
                        zellen = _CELL.findall(row)
                        label = next((_text(c) for c in zellen if "FORMTEXT" not in c and _text(c).strip()), "")
                        w = werte.get(norm(label))
                        if not w:
                            return row
                        feld = next((c for c in zellen if "FORMTEXT" in c), None)
                        return row.replace(feld, _feld_fuellen(feld, w), 1) if feld else row
                    x = _ROW.sub(zeile, x)
                if tn_id:
                    x = re.sub(r'(<w:t)(?: [^>]*)?(>)(TN-ID:\s*)(</w:t>)',
                               lambda m: f'{m.group(1)} xml:space="preserve">{m.group(3)}{escape(tn_id)}{m.group(4)}', x)
                for k, v in platzhalter.items():
                    x = x.replace(escape(k), escape(v))
                daten = x.encode("utf-8")
            ziel.writestr(info, daten)
    return ausgabe.getvalue()


# ---- Einstellungen ----------------------------------------------------------------------------------------------------

def einstellungen() -> dict:
    try:
        roh = speicher.einstellungen().get(EINSTELLUNG) or {}
    except Exception:                                  # noqa: BLE001
        roh = {}
    e = {**STANDARD, **{k: v for k, v in roh.items() if k in STANDARD}}
    e["mapping"] = {norm(k): v for k, v in (e.get("mapping") or {}).items() if v in QUELLEN}
    for k, std in (("mail_a", VORLAGE_A), ("mail_b", VORLAGE_B)):
        m = e.get(k)
        e[k] = [str(m[0]), str(m[1])] if isinstance(m, (list, tuple)) and len(m) == 2 and m[0] and m[1] else list(std)
    try:
        e["hinweis_tage"] = max(0, int(e.get("hinweis_tage") or 0))
    except (TypeError, ValueError):
        e["hinweis_tage"] = 0
    return e


def einstellungen_setzen(werte: dict) -> str:
    from .kern import _schritt

    e = einstellungen()
    if "mapping" in werte:
        e["mapping"] = {norm(k): v for k, v in werte["mapping"].items() if v in QUELLEN and v}
    for k in ("mail_a", "mail_b"):
        if k in werte:
            b, t = (str(x or "").strip() for x in werte[k])
            if not b or not t:
                raise ValueError("Betreff und Text der E-Mail-Vorlagen dürfen nicht leer sein.")
            e[k] = [b, t]
    if "entwurf" in werte:
        e["entwurf"] = bool(werte["entwurf"])
    if "absender" in werte:
        e["absender"] = " ".join(str(werte["absender"] or "").split())
    if "hinweis_tage" in werte:
        e["hinweis_tage"] = max(0, min(60, int(werte["hinweis_tage"] or 0)))
    _schritt("Tierzimmer-Unterlagen: Einstellungen", lambda: speicher.einstellung_setzen(EINSTELLUNG, e),
             [speicher.EINSTELLUNGEN])
    return "Einstellungen für die Tierzimmer-Unterlagen gespeichert"


einstellungen_setzen.recht = "einstellungen"


def vorlage_pfad() -> Path:
    from . import netz_kern

    return netz_kern.basis() / VORLAGE_ORDNER / VORLAGE_NAME


def vorlage() -> bytes | None:
    p = vorlage_pfad()
    try:
        return p.read_bytes() if p.exists() else None
    except OSError:
        return None


def vorlage_setzen(inhalt: bytes) -> str:
    """Vorlage hochladen (prüft, ob es ein DOCX mit Formularfeldern ist)."""
    try:
        fs = felder(inhalt)
    except (zipfile.BadZipFile, KeyError) as exc:
        raise ValueError("Das ist keine Word-Datei (.docx).") from exc
    if not any(f["textfelder"] for f in fs):
        raise ValueError("In der Datei wurden keine Formularfelder gefunden – bitte das Word-Formular hochladen.")
    p = vorlage_pfad()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(inhalt)
    return f"Vorlage gespeichert – {sum(f['textfelder'] for f in fs)} Textfelder erkannt"


vorlage_setzen.recht = "einstellungen"
vorlage_setzen.ohne_rueckgaengig = True


# ---- Daten der Person ---------------------------------------------------------------------------------------------------

def _teile(name: str) -> tuple[str, str]:
    """„Nachname, Vorname“ → (Vorname, Nachname). Rein."""
    n = " ".join((name or "").split())
    if "," in n:
        nach, vor = (t.strip() for t in n.split(",", 1))
        return vor, nach
    teile = n.rsplit(" ", 1)
    return (teile[0], teile[1]) if len(teile) == 2 else ("", n)


def zimmer_text(z) -> str:
    from belegung import zimmerplan as zp

    from .kern import kurz

    return f"Haus {z.haus} · {zp.etage_text(z.etage)} · Zimmer {kurz(z.id)}"


def werte_fuer(p: dict) -> dict[str, str]:
    """{Quelle: Text} für eine Person (``p``: name, tn_id, massnahme, von, bis, zimmer_text, email). Rein."""
    vor, nach = _teile(p.get("name", ""))
    von, bis = p.get("von"), p.get("bis")
    zr = (f"{von:%d.%m.%Y} – {bis:%d.%m.%Y}" if von and bis else (f"ab {von:%d.%m.%Y}" if von else ""))
    return {"name": p.get("name", ""), "vorname": vor, "nachname": nach, "tn_id": p.get("tn_id", ""),
            "massnahme": p.get("massnahme", ""), "zeitraum": zr, "anreise": f"{von:%d.%m.%Y}" if von else "",
            "abreise": f"{bis:%d.%m.%Y}" if bis else "", "zimmer": p.get("zimmer_text", ""),
            "email": p.get("email", "")}


def mail_text(vorlage_: list[str] | tuple, p: dict) -> tuple[str, str]:
    """Platzhalter {{Vorname}}, {{Nachname}}, {{Zimmernummer}} ersetzen. Rein."""
    from .kern import kurz

    w = werte_fuer(p)
    ersatz = {"{{Vorname}}": w["vorname"], "{{Nachname}}": w["nachname"],
              "{{Zimmernummer}}": kurz(p.get("zimmer", "")) if p.get("zimmer") else ""}
    b, t = vorlage_[0], vorlage_[1]
    for k, v in ersatz.items():
        b, t = b.replace(k, v), t.replace(k, v)
    return b, t


# ---- Speicher ---------------------------------------------------------------------------------------------------------

def laden() -> dict[str, dict]:
    try:
        d = speicher.lesen(DATEI, {}) or {}
    except Exception:                                  # noqa: BLE001
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def _schreiben(d: dict) -> None:
    speicher.schreiben(DATEI, d)


def _wer() -> str:
    try:
        from . import benutzer_kern, netz_kern

        return benutzer_kern.anzeige() or netz_kern.wer()
    except Exception:                                  # noqa: BLE001
        return ""


def _jetzt(jetzt: datetime | None = None) -> str:
    return (jetzt or datetime.now()).isoformat(timespec="minutes")


def _status(r: dict, status: str, jetzt: datetime | None, notiz: str = "") -> None:
    r["status"] = status
    r.setdefault("verlauf", []).append({"status": status, "zeit": _jetzt(jetzt), "wer": _wer(), "notiz": notiz})


# ---- Erzeugen ---------------------------------------------------------------------------------------------------------

def _ablegen(schluessel: str, name: str, dateiname: str, inhalt: bytes, ueberschreiben: bool) -> str:
    """In die Teilnehmer-Akte schreiben; Rückgabe: tatsächlicher Dateiname. Vorbefülltes wird überschrieben
    (immer der aktuelle Stand), Hochgeladenes bekommt bei Namensgleichheit „ (2)“."""
    from . import mieter_akte as ma
    from . import teilnehmer_akte as ta

    ma.pruefen(dateiname, len(inhalt))
    o = ta.ordner(schluessel, name, anlegen=True)
    ziel = o / ma._sauber(Path(dateiname).name)
    if not ueberschreiben:
        ziel = ma._frei(ziel)
    ziel.write_bytes(inhalt)
    return ziel.name


def _person_daten(schluessel: str, name: str, massnahme: str, von: date | None, bis: date | None, z) -> dict:
    from . import tn_kontakt

    tn = schluessel[3:] if schluessel.startswith("id:") else ""
    return {"schluessel": schluessel, "name": name, "tn_id": tn, "massnahme": massnahme, "von": von, "bis": bis,
            "zimmer": z.id, "zimmer_text": zimmer_text(z), "email": tn_kontakt.email(schluessel)}


def erzeugen(p: dict, jetzt: datetime | None = None, d: dict | None = None) -> str:
    """Vorbefülltes Dokument erzeugen und in der Teilnehmer-Akte ablegen; Status „vorbefüllt“. Ohne Vorlage: Hinweis
    im Datensatz (``fehlt``). Schreibt ``d`` (oder die Datei)."""
    eigen = d is None
    d = laden() if eigen else d
    r = d.setdefault(p["schluessel"], {"verlauf": [], "erinnerungen": []})
    r.update(name=p["name"], zimmer=p["zimmer"], von=p["von"].isoformat() if p.get("von") else "",
             bis=p["bis"].isoformat() if p.get("bis") else "")
    roh = vorlage()
    if roh is None:
        r["fehlt"] = "Vorlage fehlt – Einstellungen → Tierzimmer-Unterlagen → Vorlage hochladen"
        if r.get("status") not in OFFEN + ("unterschrieben",):
            _status(r, "vorbefuellt", jetzt, "ohne Vorlage")
        if eigen:
            _schreiben(d)
        return r["fehlt"]
    e = einstellungen()
    w = werte_fuer(p)
    werte = {lab: w[q] for lab, q in e["mapping"].items() if q and w.get(q)}
    mitarbeiter = _wer()
    docx = befuellen(roh, werte, p.get("tn_id", ""), {"{{MITARBEITER}}": mitarbeiter} if mitarbeiter else {})
    _vor, nach = _teile(p["name"])
    dname = f"Tierzimmer_vorbefuellt_{nach}_{(p.get('von') or date.today()):%Y-%m-%d}.docx".replace(" ", "_")
    r["datei"] = _ablegen(p["schluessel"], p["name"], dname, docx, True)
    r.pop("fehlt", None)
    neu = r.get("status") not in OFFEN
    if neu:
        _status(r, "vorbefuellt", jetzt, f"Zimmer {w['zimmer']}")
    else:
        r.setdefault("verlauf", []).append({"status": r["status"], "zeit": _jetzt(jetzt), "wer": _wer(),
                                            "notiz": f"neu vorbefüllt (Zimmer {w['zimmer']})"})
    if eigen:
        _schreiben(d)
    return f"Tierzimmer-Unterlagen für {p['name']} vorbefüllt und in der Akte abgelegt"


def zuweisung_pruefen(schluessel: str, name: str, massnahme: str, von, bis, z, jetzt: datetime | None = None,
                      d: dict | None = None) -> str:
    """Eine (neue) Zuweisung: Tierzimmer → erzeugen bzw. bei Zimmerwechsel neu vorbefüllen; sonst ggf. „entfällt“."""
    d = laden() if d is None else d
    r = d.get(schluessel)
    if z is not None and getattr(z, "tiere", False):
        if r is None or r.get("status") == "entfaellt" or \
                (r.get("status") in OFFEN and (r.get("zimmer") != z.id or r.get("fehlt"))):
            return erzeugen(_person_daten(schluessel, name, massnahme, von, bis, z), jetzt, d)
        return ""
    if r is not None and r.get("status") in OFFEN:
        _status(r, "entfaellt", jetzt, "kein Tierzimmer mehr")
        return f"Tierzimmer-Unterlagen für {name}: entfällt (kein Tierzimmer mehr)"
    return ""


def _zuweisungen_speichern(zuteilungen, quelle: str = "Zuteilen"):
    n = _ORIG["zuweisungen_speichern"](zuteilungen, quelle)
    try:
        d = laden()
        vorher = json_dump(d)
        for zt in zuteilungen:
            b = zt.bedarf
            zuweisung_pruefen(b.schluessel, b.name, b.massnahme, b.von, b.bis, zt.zimmer, d=d)
        if json_dump(d) != vorher:
            _schreiben(d)
    except Exception:                                  # noqa: BLE001 – das Speichern der Zuweisung bleibt gültig
        log.exception("Tierzimmer-Unterlagen")
    return n


def json_dump(d) -> str:
    import json

    return json.dumps(d, sort_keys=True, default=str)


def installieren() -> None:
    if _ORIG:
        return
    from belegung import zimmerplan as zp

    _ORIG["zuweisungen_speichern"] = zp.zuweisungen_speichern
    zp.zuweisungen_speichern = _zuweisungen_speichern


def abgleichen(stand=None, heute: date | None = None, jetzt: datetime | None = None) -> int:
    """Takt: alle, die ab heute in ein Tierzimmer anreisen (auch über den Gebäudeplan), haben Unterlagen – wer schon
    vor heute angereist ist, wird nicht nachträglich erfasst (Zuweisungen von Hand lösen immer aus); wer nicht mehr in
    einem Tierzimmer ist, „entfällt“. Rückgabe: Anzahl Änderungen."""
    from belegung import zimmerplan as zp

    from . import netz_kern

    heute = heute or date.today()
    stand = stand or zp.laden()
    lage = stand.lage
    im_tierzimmer: dict[str, tuple] = {}
    for zid, z in lage.zimmer.items():
        if not getattr(z, "tiere", False) or not z.aktiv:
            continue
        for b in lage.belegungen.get(zid, []):
            if b.art not in ("belegt", "geplant") or b.bis < heute or str(b.person or "").startswith("kontingent:"):
                continue
            schl = b.person or f"gp:{b.name.lower()}|{b.von.isoformat()}"
            im_tierzimmer[schl] = (b.name, b.massnahme, b.von, b.bis, z)
    with netz_kern.sperre():
        d = laden()
        vorher = json_dump(d)
        n = 0
        for schl, (name, massn, von, bis, z) in im_tierzimmer.items():
            if von < heute and schl not in d:          # wer schon im Haus wohnt, wird nicht nachträglich erfasst
                continue
            if zuweisung_pruefen(schl, name, massn, von, bis, z, jetzt, d):
                n += 1
        for schl, r in d.items():
            if schl not in im_tierzimmer and r.get("status") in OFFEN and r.get("bis", "9999") >= heute.isoformat():
                _status(r, "entfaellt", jetzt, "nicht mehr in einem Tierzimmer")
                n += 1
        if json_dump(d) != vorher:
            _schreiben(d)
    return n


# ---- Status von Hand --------------------------------------------------------------------------------------------------

def _aendern(schluessel: str, fn, jetzt: datetime | None = None):
    from . import netz_kern

    with netz_kern.sperre():
        d = laden()
        r = d.get(schluessel)
        if r is None:
            raise ValueError("Zu dieser Person gibt es keine Tierzimmer-Unterlagen.")
        erg = fn(r)
        _schreiben(d)
        return erg


def aushaendigen(schluessel: str, notiz: str = "persönlich übergeben", jetzt: datetime | None = None) -> str:
    def f(r):
        if r.get("status") == "unterschrieben":
            raise ValueError("Die Unterlagen liegen schon unterschrieben vor.")
        _status(r, "ausgehaendigt", jetzt, notiz)
        return f"Tierzimmer-Unterlagen ausgehändigt ({notiz})"
    return _aendern(schluessel, f, jetzt)


def unterschrieben_hochladen(schluessel: str, dateiname: str, inhalt: bytes, jetzt: datetime | None = None) -> str:
    r = laden().get(schluessel)
    if r is None:
        raise ValueError("Zu dieser Person gibt es keine Tierzimmer-Unterlagen.")
    if not inhalt:
        raise ValueError("Die Datei ist leer.")
    endung = Path(dateiname).suffix.lower() or ".pdf"
    _vor, nach = _teile(r.get("name", ""))
    dname = _ablegen(schluessel, r.get("name", ""),
                     f"Tierzimmer_unterschrieben_{nach}_{(jetzt or datetime.now()):%Y-%m-%d}{endung}".replace(" ", "_"),
                     inhalt, False)

    def f(r):
        r["datei_unterschrieben"] = dname
        _status(r, "unterschrieben", jetzt, dname)
        return f"Unterschriebene Tierzimmer-Unterlagen von {r.get('name', '')} abgelegt – erledigt"
    return _aendern(schluessel, f, jetzt)


def zuruecksetzen(schluessel: str, jetzt: datetime | None = None) -> str:
    def f(r):
        _status(r, "vorbefuellt", jetzt, "zurückgesetzt")
        r.pop("datei_unterschrieben", None)
        return "Status zurückgesetzt auf „vorbefüllt“"
    return _aendern(schluessel, f, jetzt)


for _f in (aushaendigen, unterschrieben_hochladen, zuruecksetzen):
    _f.recht = "anreisen"
    _f.ohne_rueckgaengig = True


def datei(schluessel: str, unterschrieben: bool = False) -> Path | None:
    from . import teilnehmer_akte as ta

    r = laden().get(schluessel) or {}
    name = r.get("datei_unterschrieben" if unterschrieben else "datei")
    o = ta.ordner(schluessel, r.get("name", ""))
    p = (o / name) if (o is not None and name) else None
    return p if p is not None and p.exists() else None


# ---- E-Mail -----------------------------------------------------------------------------------------------------------

def eml(an: str, betreff: str, text: str, anhang_name: str, anhang: bytes, von: str = "") -> bytes:
    """Fertiger E-Mail-Entwurf mit Anhang (öffnet sich im Mailprogramm zum Senden). Rein."""
    m = EmailMessage()
    m["To"] = an
    if von:
        m["From"] = von
    m["Subject"] = betreff
    m["Date"] = formatdate(localtime=True)
    m["X-Unsent"] = "1"
    m.set_content(text)
    m.add_attachment(anhang, maintype="application",
                     subtype="vnd.openxmlformats-officedocument.wordprocessingml.document", filename=anhang_name)
    return bytes(m)


def outlook_senden(an: str, betreff: str, text: str, anhang: Path, von: str = "", entwurf: bool = False) -> str:
    """Klassisches Outlook: Mail mit Anhang senden (oder als Entwurf zeigen). "" = erledigt, sonst Grund."""
    from . import fm_mail_kern
    from . import outlook_kern as ok

    try:
        pythoncom, ol = ok._outlook("Outlook ist nicht geöffnet.")
    except ValueError as exc:
        return str(exc)
    try:
        m = ol.CreateItem(0)
        m.To = an
        m.Subject = betreff
        m.Body = text
        m.Attachments.Add(str(anhang))
        fm_mail_kern._als_postfach(ol, m, von)
        if entwurf:
            m.Display()
        else:
            m.Send()
        return ""
    except Exception as exc:                           # noqa: BLE001
        return f"Outlook konnte die Mail nicht senden: {exc}"
    finally:
        pythoncom.CoUninitialize()


def senden(schluessel: str, art: str = "erst", sender=None, jetzt: datetime | None = None) -> dict:
    """Erstversand (``art="erst"``) oder Erinnerung (``"erinnerung"``). Rückgabe {text, eml (bytes|None), name}.
    Mit Outlook: gesendet → Status/Erinnerung gespeichert. Ohne Outlook: .eml-Entwurf (Erstversand ohne
    Statuswechsel – „Als ausgehändigt markieren“; Erinnerung wird vermerkt). ``sender`` für Tests."""
    from . import tn_kontakt

    r = laden().get(schluessel)
    if r is None:
        raise ValueError("Zu dieser Person gibt es keine Tierzimmer-Unterlagen.")
    if r.get("status") == "unterschrieben":
        raise ValueError("Die Unterlagen liegen schon unterschrieben vor.")
    an = tn_kontakt.email(schluessel)
    if not an:
        raise ValueError("Keine E-Mail-Adresse hinterlegt – bitte zuerst eintragen.")
    pfad = datei(schluessel)
    if pfad is None:
        raise ValueError(r.get("fehlt") or "Das vorbefüllte Dokument fehlt – bitte neu erzeugen.")
    e = einstellungen()
    p = {"name": r.get("name", ""), "zimmer": r.get("zimmer", "")}
    betreff, text = mail_text(e["mail_a"] if art == "erst" else e["mail_b"], p)
    grund = (sender or outlook_senden)(an, betreff, text, pfad, e["absender"], e["entwurf"])
    if grund and "Outlook" not in grund:
        raise ValueError(grund)
    if grund:                                          # ohne Outlook: .eml-Entwurf
        roh = eml(an, betreff, text, pfad.name, pfad.read_bytes(), e["absender"])

        def f_eml(r):
            if art == "erinnerung":
                r.setdefault("erinnerungen", []).append(_jetzt(jetzt))
            r.setdefault("verlauf", []).append({"status": r["status"], "zeit": _jetzt(jetzt), "wer": _wer(),
                                                "notiz": ("Erinnerung" if art == "erinnerung" else "Erstversand")
                                                + " als E-Mail-Entwurf (.eml) erzeugt"})
        _aendern(schluessel, f_eml, jetzt)
        return {"text": "Outlook nicht verfügbar – E-Mail-Entwurf mit Anhang wird geöffnet bzw. heruntergeladen. "
                + ("Nach dem Absenden bitte „Als ausgehändigt markieren“." if art == "erst" else ""),
                "eml": roh, "name": f"Tierzimmer_{art}_{_teile(r.get('name', ''))[1]}.eml"}

    def f(r):
        wie = "Entwurf in Outlook geöffnet" if e["entwurf"] else "per E-Mail gesendet"
        if art == "erst":
            r["erstversand"] = _jetzt(jetzt)
            if r.get("status") == "vorbefuellt" and not e["entwurf"]:
                _status(r, "ausgehaendigt", jetzt, wie)
            else:
                r.setdefault("verlauf", []).append({"status": r["status"], "zeit": _jetzt(jetzt), "wer": _wer(),
                                                    "notiz": "Erstversand: " + wie})
        else:
            r.setdefault("erinnerungen", []).append(_jetzt(jetzt))
            r.setdefault("verlauf", []).append({"status": r["status"], "zeit": _jetzt(jetzt), "wer": _wer(),
                                                "notiz": "Erinnerung " + wie})
        return wie
    wie = _aendern(schluessel, f, jetzt)
    return {"text": f"{'Unterlagen' if art == 'erst' else 'Erinnerung'} an {an} – {wie}", "eml": None, "name": ""}


senden.recht = "anreisen"
senden.ohne_rueckgaengig = True


# ---- Hinweis im Cockpit -----------------------------------------------------------------------------------------------

def offen(heute: date | None = None, d: dict | None = None) -> list[dict]:
    """Aktive Tierzimmer-Bewohner ohne unterschriebenen Rücklauf (Frist ``hinweis_tage`` ab Erzeugung; kurz vor der
    Anreise immer). Je Eintrag: schluessel, name, zimmer, status, letzte Erinnerung, Anzahl, Anreise. Rein bis auf
    Lesen."""
    heute = heute or date.today()
    d = laden() if d is None else d
    tage = einstellungen()["hinweis_tage"]
    erg = []
    for schl, r in d.items():
        if r.get("status") not in OFFEN or (r.get("bis") and r["bis"] < heute.isoformat()):
            continue
        erzeugt = next((date.fromisoformat(v["zeit"][:10]) for v in r.get("verlauf", []) if v["status"] == "vorbefuellt"),
                       heute)
        von = date.fromisoformat(r["von"]) if r.get("von") else None
        bald = von is not None and von <= heute + timedelta(days=DRINGEND_TAGE)
        if (heute - erzeugt).days < tage and not bald:
            continue
        er = r.get("erinnerungen") or []
        erg.append({"schluessel": schl, "name": r.get("name", ""), "zimmer": r.get("zimmer", ""),
                    "status": r["status"], "letzte_erinnerung": er[-1] if er else "", "erinnerungen": len(er),
                    "anreise": von, "bald": bald, "fehlt": r.get("fehlt", "")})
    return sorted(erg, key=lambda x: (not x["bald"], x["anreise"] or date.max, x["name"]))


# ---- Daten für die Oberfläche -----------------------------------------------------------------------------------------

def box_daten(schluessel: str) -> dict | None:
    """Datensatz einer Person für die Box in der Akte (mit E-Mail und welche Dateien da sind) – None ohne Datensatz."""
    from . import tn_kontakt

    r = laden().get(schluessel)
    if r is None:
        return None
    return {**r, "email": tn_kontakt.email(schluessel), "hat_datei": datei(schluessel) is not None,
            "hat_unterschrieben": datei(schluessel, True) is not None}


def einstellungen_daten() -> dict:
    """Für Einstellungen → Allgemein: Werte, ob die Vorlage da ist und welche Felder sie hat."""
    roh = vorlage()
    try:
        fs = felder(roh) if roh else []
    except Exception:                                  # noqa: BLE001 – kaputte Vorlage: Liste bleibt leer
        fs = []
    return {"einst": einstellungen(), "vorlage": roh is not None, "felder": fs, "pfad": str(vorlage_pfad())}


def karte_text(eintraege: list[dict]) -> tuple[str, str, str]:
    """(Stufe, Titel, Detail) für die Cockpit-Karte. Rein."""
    from .kern import kurz

    n = len(eintraege)
    stufe = "dringend" if any(e["bald"] for e in eintraege) else "bald"
    titel = f"Tierzimmer: {n} unterschriebene Unterlage{'n' if n != 1 else ''} fehl{'en' if n != 1 else 't'}"
    detail = "; ".join(f"{e['name']} ({kurz(e['zimmer'])}, {STATUS[e['status']]})" for e in eintraege[:3]) \
        + (" …" if n > 3 else "")
    return stufe, titel, detail
