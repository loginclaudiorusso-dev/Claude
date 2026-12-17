"""4.11: Rückmeldung zu Tickets per Microsoft Forms – für die Reinigungsfirma und interne Leute ohne INNternat.

Ablauf („Chat light“ per Mail und Formular):

1. Beim Anlegen eines Tickets wählt man die **Empfänger** (Standard: die Reinigungsfirma des Standorts). Sie bekommen
   eine **Mail über Outlook** mit Ticket, Ort, Frist, Beschreibung, den letzten Nachrichten und ihrem **persönlichen
   Antwort-Link** – bei jeder neuen internen Nachricht, Statusänderung oder Reklamation wieder (``mail_offen``).
   Gesendetes wird vermerkt (``mails``), damit nicht jeder PC dieselbe Mail schickt.
2. Der Link öffnet ein Microsoft-Forms-Formular („Jeder kann antworten“) mit schon eingetragener Ticket-Nummer
   (``NR``) und Prüfcode (``CODE``). Der Code ist je Ticket **und Empfänger** verschieden (HMAC mit dem Geheimwert) –
   INNternat erkennt daran ohne Anmeldung, wer geantwortet hat. Ein falscher oder fremder Code wird nicht
   übernommen, sondern landet unter „Zu prüfen“.
3. Forms speichert die Antworten in einer Excel-Datei; mit OneDrive synchronisiert liegt sie auf einem PC. INNternat
   liest sie alle 5 Minuten (``einlesen``) – jede Antwort genau einmal – und trägt sie am Ticket ein:
   *angenommen* (→ in Bearbeitung), *erledigt* (→ erledigt, wartet auf die Abnahme), *Rückfrage*, *Antwort*,
   *Terminvorschlag*, *nicht möglich*. Terminvorschlag und „nicht möglich“ erscheinen zusätzlich unter „Zu prüfen“.
   Mehr dürfen Formular-Antworten nicht (kein Storno, keine Preise, keine Abnahme, kein Malus).

Grenzen: Forms kann keine Daten anzeigen – den Verlauf sieht die Gegenseite in der Mail, live nur in INNternat.
Bei „Jeder kann antworten“ erlaubt Forms keine Datei-Uploads (Fotos).
"""

from __future__ import annotations

import re
import secrets
import uuid
from datetime import datetime
from urllib.parse import quote

from . import gebaeudereinigung_kern as gr
from . import gr_zugriff as gz

PLATZHALTER, CODE_PLATZHALTER = "NR", "CODE"
EINSTELLUNG_DATEI = "gr_antwortdatei"                  # je PC (netz_kern.persoenlich) – OneDrive-Pfad ist je PC anders
ARTEN = {"firma": "Reinigungsfirma", "intern": "intern (ohne INNternat)"}
AKTIONEN = {"angenommen": "Angenommen", "erledigt": "Erledigt", "rueckfrage": "Rückfrage", "antwort": "Antwort",
            "termin": "Terminvorschlag", "nicht_moeglich": "Nicht möglich"}
FRAGEN = [("Ticket-Nr. (bitte nicht ändern)", "Text – vorausgefüllt mit NR"),
          ("Code (bitte nicht ändern)", "Text – vorausgefüllt mit CODE"),
          ("Ihr Name", "Text, Pflicht"),
          ("Was möchten Sie melden?", "Auswahl: " + ", ".join(AKTIONEN.values())),
          ("Termin", "Datum, freiwillig – bei Terminvorschlag"),
          ("Nachricht", "Text (lang), freiwillig")]
FELDER = {"nr": ("ticket",), "code": ("code",), "name": ("ihr name", "name"), "aktion": ("was möchten", "was moechten",
          "meldung"), "termin": ("termin",), "text": ("nachricht", "text", "bemerkung")}
VERLAUF_MAILS = 6


# ---- Einstellungen ---------------------------------------------------------------------------------------------------

def einstellung(einst: dict | None = None) -> dict:
    e = gr.einstellungen() if einst is None else einst
    rm = dict(e.get("rueckmeldung") or {})
    return {"link": str(rm.get("link") or ""), "geheim": str(rm.get("geheim") or ""),
            "empfaenger": [dict(x) for x in rm.get("empfaenger") or [] if isinstance(x, dict)],
            "auto_mail": bool(rm.get("auto_mail")), "absender": str(rm.get("absender") or ""),
            "mail_antwort": bool(rm.get("mail_antwort"))}


def link_pruefen(wert: str) -> str:
    """Vorausgefüllter Forms-Link mit den Platzhaltern NR und CODE. Rein."""
    wert = (wert or "").strip()
    if not wert:
        return ""
    if not re.match(r"https?://", wert):
        raise ValueError("Bitte den vollständigen Link aus Forms einfügen (beginnt mit https://).")
    wert = re.sub(r"=(nr|code)(?=&|#|$)", lambda m: "=" + m.group(1).upper(), wert, flags=re.I)
    if PLATZHALTER not in wert or CODE_PLATZHALTER not in wert:
        raise ValueError("Im Link fehlen die Platzhalter NR und CODE – in Forms bei „Ticket-Nr.“ NR und bei „Code“ CODE "
                         "eintragen und „Vorausgefüllte URL abrufen“.")
    return wert


def empfaenger_norm(liste: list[dict]) -> list[dict]:
    """Empfänger prüfen: Name, gültige Mail, Art, Standorte. Kennung bleibt (Codes bleiben gültig). Rein."""
    erg, mails = [], set()
    for x in liste or []:
        name = " ".join(str(x.get("name") or "").split())
        mail = str(x.get("mail") or "").strip().lower()
        if not name and not mail:
            continue
        if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
            raise ValueError(f"Empfänger „{name or mail}“: Name und gültige E-Mail-Adresse angeben.")
        if mail in mails:
            raise ValueError(f"Die Adresse {mail} steht doppelt in der Liste.")
        mails.add(mail)
        sts = [s for s in (x.get("standorte") or []) if s in gr.STANDORTE]
        erg.append({"id": str(x.get("id") or uuid.uuid4().hex[:8]), "name": name, "mail": mail,
                    "art": x.get("art") if x.get("art") in ARTEN else "firma", "standorte": sts})
    return erg


def speichern(werte: dict) -> str:
    """Admin: Link, Empfänger, automatische Mails, Absender-Postfach (unternehmensweit)."""
    e = gr.einstellungen()
    rm = einstellung(e)
    if "link" in werte:
        rm["link"] = link_pruefen(werte["link"])
    if "empfaenger" in werte:
        rm["empfaenger"] = empfaenger_norm(werte["empfaenger"])
    for k in ("auto_mail", "mail_antwort"):
        if k in werte:
            rm[k] = bool(werte[k])
    if "absender" in werte:
        rm["absender"] = str(werte["absender"] or "").strip()
    if not rm["geheim"]:
        rm["geheim"] = secrets.token_hex(16)
    gr.einstellungen_speichern({"rueckmeldung": rm})
    return "Rückmeldung per Formular gespeichert"


speichern.recht, speichern.ohne_rueckgaengig = "gr_admin", True


def antwortdatei() -> str:
    from .netz_kern import persoenlich

    return str(persoenlich(EINSTELLUNG_DATEI, "", je_standort=False) or "")


def antwortdatei_setzen(pfad: str) -> str:
    from pathlib import Path

    from .netz_kern import persoenlich_setzen

    gz.pruefen("vorgesetzt", "Die Antwortdatei eintragen")
    pfad = (pfad or "").strip().strip('"')
    if pfad and not pfad.lower().endswith(".xlsx"):
        raise ValueError("Bitte den Pfad der Excel-Datei (.xlsx) mit den Forms-Antworten angeben.")
    if pfad and not Path(pfad).exists():
        raise ValueError(f"Die Datei gibt es auf diesem PC nicht: {pfad}")
    persoenlich_setzen(EINSTELLUNG_DATEI, pfad, je_standort=False)
    return "Antwortdatei gespeichert – sie wird alle 5 Minuten gelesen" if pfad else "Antwortdatei entfernt"


antwortdatei_setzen.ohne_rueckgaengig = True


def empfaenger_pruefen(einst: dict, standort: str, gewaehlt: list[str] | None) -> list[str]:
    """Empfänger-Kennungen eines neuen Tickets: gewählt (nur bekannte) – sonst die Reinigungsfirma(en) des
    Standorts (Empfänger ohne Standorte gelten für alle). Rein."""
    alle = einstellung(einst)["empfaenger"]
    if gewaehlt is not None:
        bekannt = {x["id"] for x in alle}
        return [g for g in dict.fromkeys(gewaehlt) if g in bekannt]
    return [x["id"] for x in alle if x["art"] == "firma" and (not x["standorte"] or standort in x["standorte"])]


# ---- Codes und Links (rein) ------------------------------------------------------------------------------------------

def code(ticket: str, empfaenger_id: str, geheim: str) -> str:
    from .qr_meldungen_kern import code_fuer

    return code_fuer(f"gr:{ticket}:{empfaenger_id}", geheim)


def persoenlicher_link(vorlage: str, ticket: str, empfaenger_id: str, geheim: str) -> str:
    if not vorlage:
        return ""
    return vorlage.replace(PLATZHALTER, quote(ticket, safe="")).replace(CODE_PLATZHALTER,
                                                                         code(ticket, empfaenger_id, geheim))


def wer_hat_geantwortet(ticket: str, code_: str, rm: dict) -> dict | None:
    """Empfänger, zu dem der Code des Tickets passt – sonst ``None``. Rein."""
    from .qr_meldungen_kern import code_norm

    c = code_norm(code_)
    if not c or not rm["geheim"]:
        return None
    return next((x for x in rm["empfaenger"] if code_norm(code(ticket, x["id"], rm["geheim"])) == c), None)


def ticket_nr(text: str) -> str:
    """„T-0012“, „t 12“, „12“ → „T-0012“. Rein."""
    m = re.search(r"(\d+)", text or "")
    return f"T-{int(m.group(1)):04d}" if m else ""


def aktion_aus(text: str) -> str:
    t = (text or "").lower()
    for key, worte in (("nicht_moeglich", ("nicht möglich", "nicht moeglich", "unmöglich")),
                       ("angenommen", ("angenommen", "übernommen", "annehmen")), ("erledigt", ("erledigt", "fertig")),
                       ("rueckfrage", ("rückfrage", "rueckfrage", "frage")), ("termin", ("termin",)),
                       ("antwort", ("antwort",))):
        if any(w in t for w in worte):
            return key
    return ""


# ---- Mail (rein) -----------------------------------------------------------------------------------------------------

def mailtext(t: dict, empf: dict, link: str, raum_text: str = "", jetzt: datetime | None = None,
             per_mail: bool = False) -> tuple[str, str]:
    """(Betreff, Text) der Benachrichtigung an einen Empfänger – mit Verlauf und persönlichem Antwort-Link. Rein."""
    from . import gr_fristen as gf

    f = gr._zeit(t.get("frist_bis", ""))
    frist = f"{gf.WOCHENTAGE[f.weekday()]} {f:%d.%m.%Y %H:%M}" if f else "–"
    betreff = f"[INNternat {t['id']}] {t['beschreibung'][:60]} – {gr.TICKET_STATUS.get(t['status'], t['status'])}"
    nachr = [n for n in t.get("nachrichten", []) if not n.get("intern")][-VERLAUF_MAILS:]
    z = [f"Guten Tag {empf['name']},", "",
         f"zum Reinigungsauftrag {t['id']} gibt es Neues.", "",
         f"Ort:          {gr.STANDORTE.get(t['standort'], t['standort'])}" + (f", {raum_text}" if raum_text else ""),
         f"Dringlichkeit: {gf.STUFEN.get(t['dringlichkeit'], t['dringlichkeit'])}",
         f"Status:       {gr.TICKET_STATUS.get(t['status'], t['status'])}",
         f"Zu erledigen bis: {frist}", "", "Auftrag:", t["beschreibung"], ""]
    if nachr:
        z.append("Verlauf (neueste unten):")
        for n in nachr:
            zt = gr._zeit(n.get("zeit", ""))
            z.append(f"- {zt:%d.%m. %H:%M} {n.get('von', '')}: {n.get('text', '')}" if zt else f"- {n.get('text', '')}")
        z.append("")
    if per_mail:                                       # 4.21: Antwort direkt per Mail
        z += ["Sie können direkt auf diese Mail antworten (den Betreff bitte nicht ändern). Beginnt Ihre Antwort mit",
              "„Angenommen“ oder „Erledigt“, wird der Auftrag entsprechend gesetzt; alles andere kommt als Nachricht an."]
        if link:
            z += ["", "Oder über diesen Link (angenommen, erledigt, Rückfrage, Terminvorschlag …):", link]
    elif link:
        z += ["Bitte antworten Sie über diesen Link (angenommen, erledigt, Rückfrage, Terminvorschlag …):", link, "",
              "Bitte nicht direkt auf diese Mail antworten – Antworten bitte über den Link."]
    z += ["", "Vielen Dank!"]
    return betreff, "\n".join(z) + "\n"


def mails_faellig(v: dict, einst: dict, raeume: dict | None = None) -> list[dict]:
    """Offene Benachrichtigungen: je Ticket mit ``mail_offen`` und je Empfänger eine Mail. Rein."""
    rm = einstellung(einst)
    empf = {x["id"]: x for x in rm["empfaenger"]}
    raeume = raeume or {}
    erg = []
    for t in v["tickets"]:
        if not t.get("mail_offen") or t.get("archiviert"):
            continue
        r = raeume.get(t.get("raum"))
        raum_text = f"{r['raum_nr']} – {r['bezeichnung']} ({r['gebaeude']})" if r else ""
        for eid in t.get("empfaenger") or []:
            e = empf.get(eid)
            if e is None:
                continue
            link = persoenlicher_link(rm["link"], t["id"], eid, rm["geheim"])
            betreff, text = mailtext(t, e, link, raum_text, per_mail=rm["mail_antwort"])
            erg.append({"ticket": t["id"], "empfaenger": eid, "an": e["mail"], "betreff": betreff, "text": text})
    return erg


# ---- Antworten lesen und verbuchen -----------------------------------------------------------------------------------

def spalten(kopf: list) -> dict[str, int]:
    from .qr_meldungen_kern import SPALTEN as QS
    from .qr_meldungen_kern import _norm

    k = [_norm(x) for x in kopf]
    erg: dict[str, int] = {}
    for feld in ("id", "start", "ende"):
        for i, t in enumerate(k):
            if feld not in erg and any(t == s or t.startswith(s) for s in QS[feld]):
                erg[feld] = i
    fest = set(erg.values()) | {i for i, t in enumerate(k) if t in ("name", "e-mail", "email",
                                                                   "zeitpunkt der letzten änderung",
                                                                   "last modified time")}
    for feld, woerter in FELDER.items():
        for i, t in enumerate(k):
            if i in fest or i in erg.values():
                continue
            if any(re.search(rf"(^|\W){re.escape(w)}", t) for w in woerter):
                erg[feld] = i
                break
    return erg


def aus_tabelle(zeilen: list) -> tuple[list[dict], str]:
    """Forms-Antworten (Kopfzeile + Zeilen) → [{id, zeit, nr, code, name, aktion, termin, text}], Fehlertext. Rein."""
    from .qr_meldungen_kern import _zeit

    if not zeilen:
        return [], "Die Antwortdatei ist leer."
    sp = spalten(list(zeilen[0]))
    if "id" not in sp:
        return [], "In der Antwortdatei fehlt die Spalte „ID“ – ist das die Antwortdatei von Forms?"
    if "nr" not in sp or "aktion" not in sp:
        return [], ("In der Antwortdatei fehlen die Fragen „Ticket-Nr.“ oder „Was möchten Sie melden?“ – bitte die "
                    "Fragen wie in der Anleitung benennen.")

    def w(z, feld):
        i = sp.get(feld)
        v = z[i] if i is not None and i < len(z) else None
        if hasattr(v, "strftime"):
            return f"{v:%d.%m.%Y}"
        return " ".join(str(v).split()) if v not in (None, "") else ""
    erg = []
    for z in zeilen[1:]:
        if z is None or all(v in (None, "") for v in z) or not w(z, "id"):
            continue
        start = _zeit(z[sp["start"]]) if "start" in sp else ""
        erg.append({"id": f"{w(z, 'id')}|{start}", "zeit": _zeit(z[sp["ende"]]) if "ende" in sp else start,
                    "nr": w(z, "nr"), "code": w(z, "code"), "name": w(z, "name"),
                    "aktion": aktion_aus(w(z, "aktion")), "aktion_text": w(z, "aktion"), "termin": w(z, "termin"),
                    "text": w(z, "text")})
    return erg, ""


def verbuchen(v: dict, roh: dict, rm: dict, jetzt: datetime) -> str:
    """Eine Antwort am Ticket eintragen (unter der Kennung „Formular“). Rückgabe: "" oder Grund für „Zu prüfen“.
    Ändert ``v``."""
    tid = ticket_nr(roh["nr"])
    t = next((x for x in v["tickets"] if x["id"] == tid), None)
    if t is None:
        return f"Ticket „{roh['nr']}“ gibt es nicht"
    e = wer_hat_geantwortet(tid, roh["code"], rm)
    if e is None:
        return "Code passt nicht (Link verändert oder weitergegeben?) – nicht übernommen"
    if not roh["aktion"]:
        return f"Unbekannte Auswahl „{roh['aktion_text']}“"
    zeit = gr._zeit(roh["zeit"]) or jetzt
    von = f"{roh['name'] or e['name']} ({e['name']})" if roh["name"] and roh["name"] != e["name"] else e["name"]
    return eintragen(v, t, e, roh["aktion"], roh["termin"], roh["text"], zeit, von, "formular")


def eintragen(v: dict, t: dict, e: dict, aktion: str, termin: str, freitext: str, zeit: datetime, von: str,
              kanal: str) -> str:
    """4.21: gemeinsam für Formular und Mail – Status (nur angenommen/erledigt) und Eintrag im Verlauf unter der
    Kennung „Formular“. Rückgabe: "" oder Grund für „Zu prüfen“. Ändert ``v``."""
    text = AKTIONEN[aktion] + (f" – Termin {termin}" if termin else "") + (f": {freitext}" if freitext else "")
    hinweis = ""
    with gz.als(gz.FORMULAR):
        if aktion == "angenommen" and t["status"] == "offen":
            gr.status_setzen(v, t, "in_bearbeitung", zeit, von)
        elif aktion == "erledigt" and t["status"] in gr.TICKET_AKTIV:
            gr.status_setzen(v, t, "erledigt", zeit, von)
        elif aktion in ("angenommen", "erledigt") and t["status"] not in gr.TICKET_AKTIV:
            hinweis = f"„{AKTIONEN[aktion]}“ zu einem Ticket mit Status {gr.TICKET_STATUS[t['status']]}"
        if aktion in ("termin", "nicht_moeglich"):
            hinweis = f"{e['name']}: {text}"
    t["nachrichten"].append({"zeit": gr._iso(zeit), "von": von, "text": text, "kanal": kanal, "art": aktion})
    return hinweis


def einlesen(pfad: str | None = None, jetzt: datetime | None = None, zeilen: list[dict] | None = None) -> tuple[int, str]:
    """Neue Formular-Antworten verbuchen – jede genau einmal. (Anzahl neu, Fehlertext). Für den 5-Minuten-Takt."""
    from pathlib import Path

    from . import netz_kern

    jetzt = jetzt or datetime.now()
    if zeilen is None:
        pfad = pfad if pfad is not None else antwortdatei()
        if not pfad:
            return 0, ""
        if not Path(pfad).exists():
            return 0, f"Antwortdatei nicht gefunden: {pfad}"
        roh, fehler = _lesen(pfad)
        if fehler:
            return 0, fehler
        zeilen = roh
    bekannt = set(gr.vorgaenge()["rueckmeldungen"])
    if not [z for z in zeilen if z["id"] not in bekannt]:
        return 0, ""
    n = 0
    with netz_kern.sperre():
        v = gr.vorgaenge()
        rm = einstellung()
        bekannt = set(v["rueckmeldungen"])
        for z in sorted(zeilen, key=lambda z: z["zeit"]):
            if z["id"] in bekannt:
                continue
            grund = verbuchen(v, z, rm, jetzt)
            v["rueckmeldungen"].append(z["id"])
            bekannt.add(z["id"])
            if grund:
                v["rm_pruefen"].append({"id": uuid.uuid4().hex[:10], "zeit": z["zeit"] or gr._iso(jetzt),
                                        "ticket": ticket_nr(z["nr"]), "grund": grund,
                                        "roh": {k: z[k] for k in ("name", "aktion_text", "termin", "text")},
                                        "erledigt": ""})
            n += 1
        v["rueckmeldungen"] = v["rueckmeldungen"][-5000:]
        gr._schreiben(gr.VORGAENGE, v)
    return n, ""


def _lesen(pfad) -> tuple[list[dict], str]:
    import shutil
    import tempfile
    from pathlib import Path

    from openpyxl import load_workbook

    with tempfile.TemporaryDirectory(prefix="innternat_gr_") as tmp:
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
    return aus_tabelle(zeilen)


@gz.braucht("vorgesetzt", "Rückmeldungen als geprüft markieren")
@gr._gesperrt
def pruefen_erledigt(pid: str, jetzt: datetime | None = None) -> str:
    v = gr.vorgaenge()
    x = gr._finden(v["rm_pruefen"], pid)
    x["erledigt"] = gr._iso(jetzt or datetime.now())
    x["erledigt_von"] = gr._wer()
    gr._schreiben(gr.VORGAENGE, v)
    return "Als geprüft markiert"


@gz.braucht("nutzer", "Empfänger ändern")
@gr._gesperrt
def empfaenger_setzen(tid: str, ids: list[str]) -> str:
    v = gr.vorgaenge()
    t = gr._finden(v["tickets"], tid)
    gz.standort(t["standort"])
    t["empfaenger"] = empfaenger_pruefen(gr.einstellungen(), t["standort"], ids)
    t["mail_offen"] = bool(t["empfaenger"])
    gr._schreiben(gr.VORGAENGE, v)
    return f"{tid}: {len(t['empfaenger'])} Empfänger"


# ---- Senden ---------------------------------------------------------------------------------------------------------

def mails_senden(sender=None, jetzt: datetime | None = None) -> tuple[int, str]:
    """Offene Benachrichtigungen per Outlook senden (nur mit „automatisch senden“). Erst unter der Sperre
    „vormerken“ (``mail_offen`` aus) – so schickt kein zweiter PC dieselbe Mail –, dann senden, dann das Ergebnis
    eintragen; klappt eine Mail nicht, bleibt das Ticket offen (nächster Takt). ``sender`` für Tests:
    (an, betreff, text, von) → "" oder Fehlertext (Standard: ``fm_mail_kern.senden``)."""
    from . import netz_kern

    einst = gr.einstellungen()
    rm = einstellung(einst)
    if not rm["auto_mail"] or not any(t.get("mail_offen") for t in gr.vorgaenge()["tickets"]):
        return 0, ""
    if sender is None:
        from . import fm_mail_kern

        sender = fm_mail_kern.senden
    jetzt = jetzt or datetime.now()
    raeume = {r["id"]: r for r in gr.raumbuch()["raeume"]}
    with netz_kern.sperre():                            # vormerken
        v = gr.vorgaenge()
        faellig = mails_faellig(v, einst, raeume)
        ids = {m["ticket"] for m in faellig}
        for t in v["tickets"]:
            if t["id"] in ids or (t.get("mail_offen") and not t.get("empfaenger")):
                t["mail_offen"] = False
        gr._schreiben(gr.VORGAENGE, v)
    ergebnis: dict[str, list] = {}
    for m in faellig:
        try:
            fehler = sender(m["an"], m["betreff"], m["text"], rm["absender"])
        except Exception as exc:                        # noqa: BLE001
            fehler = str(exc)
        ergebnis.setdefault(m["ticket"], []).append((m["an"], fehler))
    n, letzter = 0, ""
    with netz_kern.sperre():                            # Ergebnis eintragen
        v = gr.vorgaenge()
        for t in v["tickets"]:
            if t["id"] not in ergebnis:
                continue
            for an, f in ergebnis[t["id"]]:
                t.setdefault("mails", []).append({"zeit": gr._iso(jetzt), "an": an, "ok": not f, "fehler": f or ""})
                n += 0 if f else 1
                letzter = f or letzter
            t["mails"] = t["mails"][-30:]
            if any(f for _a, f in ergebnis[t["id"]]):
                t["mail_offen"] = True                  # erneut versuchen
        gr._schreiben(gr.VORGAENGE, v)
    return n, letzter


@gz.braucht("nutzer", "Benachrichtigung als gesendet markieren")
@gr._gesperrt
def als_gesendet(tid: str, jetzt: datetime | None = None) -> str:
    """Ohne automatisches Senden: Mail von Hand geschickt (Text kopiert) → Benachrichtigung erledigt."""
    v = gr.vorgaenge()
    t = gr._finden(v["tickets"], tid)
    gz.standort(t["standort"])
    t["mail_offen"] = False
    t.setdefault("mails", []).append({"zeit": gr._iso(jetzt or datetime.now()), "an": "von Hand", "ok": True,
                                      "fehler": ""})
    gr._schreiben(gr.VORGAENGE, v)
    return f"{tid}: Benachrichtigung erledigt"
