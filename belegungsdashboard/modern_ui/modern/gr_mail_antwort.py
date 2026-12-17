"""4.21: Antworten der Reinigungsfirma per Mail – direkt an das Ticket.

Die Benachrichtigungen (4.11) haben den Betreff ``[INNternat T-0012] …``. Antwortet ein Empfänger einfach auf die Mail,
liest INNternat sie im 5-Minuten-Takt aus einem Outlook-Ordner (je PC eingestellt, z. B. der Posteingang des
Gruppenpostfachs) und trägt sie am Ticket ein:

* **Zuordnung:** Ticket-Nummer aus dem Betreff, Absenderadresse = ein Empfänger, der dieses Ticket bekommt. Sonst
  (unbekanntes Ticket, fremder Absender, Absender gehört nicht zum Ticket) → „Zu prüfen“, nichts am Ticket.
* **Text:** nur der neue Teil – das Zitat der alten Mail („-----Ursprüngliche Nachricht-----“, „Von: …“,
  „Am … schrieb …“, „>“-Zeilen) wird abgeschnitten.
* **Status:** beginnt die erste Zeile mit „Angenommen“ oder „Erledigt“, wird gesetzt wie beim Formular (gleiche
  Grenzen: kein Storno, keine Abnahme, kein Malus); „Termin“/„Nicht möglich“ zusätzlich unter „Zu prüfen“; alles
  andere ist eine Antwort im Verlauf (``kanal="mail"``).
* Jede Mail genau einmal (``rueckmeldungen`` mit ``mail:<EntryID>``), höchstens 14 Tage alt. Die Mails werden nur
  gelesen – nicht verschoben, nicht als gelesen markiert.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timedelta

from . import gebaeudereinigung_kern as gr
from . import gr_rueckmeldung as grm

log = logging.getLogger(__name__)

ORDNER_EINSTELLUNG = "gr_mail_ordner"                  # je PC (netz_kern.persoenlich)
ANZAHL = 40
MAX_ALTER_TAGE = 14
MAX_TEXT = 2000
_BETREFF = re.compile(r"\[INNternat\s+(T-\d{1,6})\]", re.I)
_ZITAT = re.compile(
    r"^\s*(?:-{2,}\s*(?:Ursprüngliche Nachricht|Original Message|Weitergeleitete Nachricht)\s*-{2,}"
    r"|_{8,}"
    r"|(?:Von|From)\s*:\s.*"
    r"|(?:Am|On)\s.{4,160}\s(?:schrieb|wrote)\b.*:?)\s*$", re.I)
_ERSTE = (("nicht_moeglich", ("nicht möglich", "nicht moeglich")), ("angenommen", ("angenommen", "übernommen")),
          ("erledigt", ("erledigt", "fertig")), ("termin", ("termin", "terminvorschlag")),
          ("rueckfrage", ("rückfrage", "rueckfrage")))


# ---- rein ------------------------------------------------------------------------------------------------------------

def ticket_aus_betreff(betreff: str) -> str:
    """„AW: [INNternat T-0012] Flur … – offen“ → „T-0012“; sonst "". Rein."""
    m = _BETREFF.search(betreff or "")
    return grm.ticket_nr(m.group(1)) if m else ""


def antwort_text(text: str) -> str:
    """Nur der neue Teil der Antwort: ab der ersten Zitat-Kopfzeile abgeschnitten, „>“-Zeilen weg, leere Zeilen
    zusammengefasst, höchstens ``MAX_TEXT`` Zeichen. Rein."""
    zeilen = []
    for z in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if _ZITAT.match(z):
            break
        if z.lstrip().startswith(">"):
            continue
        zeilen.append(z.rstrip())
    t = re.sub(r"\n{3,}", "\n\n", "\n".join(zeilen)).strip()
    return t if len(t) <= MAX_TEXT else t[:MAX_TEXT].rstrip() + " …"


def aktion_und_text(text: str) -> tuple[str, str]:
    """Erste Zeile beginnt mit einem Stichwort → (Aktion, Rest); sonst ("antwort", Text). Rein."""
    t = (text or "").strip()
    if not t:
        return "antwort", ""
    erste, _, rest = t.partition("\n")
    klein = erste.strip().lower()
    for key, worte in _ERSTE:
        for w in worte:
            if klein.startswith(w):
                nach = erste.strip()[len(w):].lstrip(" .,:;!–-")
                return key, "\n".join(x for x in (nach, rest.strip()) if x).strip()
    return "antwort", t


def _norm(adresse: str) -> str:
    return (adresse or "").strip().lower()


def absender(t: dict, adresse: str, rm: dict) -> tuple[dict | None, str]:
    """(Empfänger, "") wenn die Adresse zu einem Empfänger dieses Tickets gehört – sonst (None, Grund). Rein."""
    a = _norm(adresse)
    e = next((x for x in rm["empfaenger"] if a and _norm(x.get("mail")) == a), None)
    if e is None:
        return None, f"Absender {adresse or '(unbekannt)'} ist kein eingetragener Empfänger – nicht übernommen"
    if e["id"] not in (t.get("empfaenger") or []):
        return None, f"{e['name']} bekommt dieses Ticket nicht – nicht übernommen"
    return e, ""


# ---- Einstellung je PC -----------------------------------------------------------------------------------------------

def ordner() -> str:
    from .netz_kern import persoenlich

    return str(persoenlich(ORDNER_EINSTELLUNG, "", je_standort=False) or "")


def ordner_setzen(pfad: str) -> str:
    from . import gr_zugriff as gz
    from .netz_kern import persoenlich_setzen

    gz.pruefen("vorgesetzt", "Den Outlook-Ordner für Mail-Antworten eintragen")
    pfad = " ".join((pfad or "").split())
    persoenlich_setzen(ORDNER_EINSTELLUNG, pfad, je_standort=False)
    return ("Mail-Antworten werden alle 5 Minuten aus „" + pfad + "“ gelesen") if pfad else \
        "Mail-Antworten werden auf diesem PC nicht mehr gelesen"


ordner_setzen.ohne_rueckgaengig = True


# ---- Takt ------------------------------------------------------------------------------------------------------------

def verbuchen(v: dict, mail: dict, rm: dict, jetzt: datetime) -> tuple[str, str]:
    """Eine Mail ({betreff, adresse, von, zeit, text}) am Ticket eintragen. (Ticket-Nr., Grund für „Zu prüfen“ oder
    ""). Ändert ``v``."""
    tid = ticket_aus_betreff(mail["betreff"])
    t = next((x for x in v["tickets"] if x["id"] == tid), None)
    if t is None:
        return tid, f"Mail-Antwort zu „{tid}“ – dieses Ticket gibt es nicht"
    e, grund = absender(t, mail["adresse"], rm)
    if e is None:
        return tid, grund
    aktion, text = aktion_und_text(antwort_text(mail["text"]))
    if not text and aktion == "antwort":
        return tid, ""                                 # leere Antwort (nur Zitat) – nichts einzutragen
    name = " ".join((mail.get("von") or "").split())
    von = f"{name} ({e['name']})" if name and _norm(name) not in (_norm(e["name"]), _norm(e["mail"])) else e["name"]
    return tid, grm.eintragen(v, t, e, aktion, "", text, mail["zeit"] or jetzt, von, "mail")


def einlesen(jetzt: datetime | None = None, lesen=None, inhalt=None) -> tuple[int, str]:
    """Neue Mail-Antworten aus dem eingestellten Outlook-Ordner verbuchen – jede genau einmal. (Anzahl, Fehler).
    ``lesen``/``inhalt`` für Tests (sonst Outlook)."""
    from . import netz_kern, outlook_kern

    pfad = ordner()
    if not pfad and lesen is None:
        return 0, ""
    jetzt = jetzt or datetime.now()
    try:
        ms = (lesen or outlook_kern.lesen)(pfad, ANZAHL)
    except ValueError as exc:                          # Outlook zu, Ordner fehlt …
        return 0, str(exc)
    grenze = jetzt - timedelta(days=MAX_ALTER_TAGE)
    kand = [m for m in ms if m.eintrag and m.zeit >= grenze and ticket_aus_betreff(m.betreff)]
    bekannt = set(gr.vorgaenge()["rueckmeldungen"])
    kand = [m for m in kand if f"mail:{m.eintrag}" not in bekannt]
    if not kand:
        return 0, ""
    rm = grm.einstellung()
    eigen = _norm(rm["absender"])
    mails = []
    for m in kand:
        try:
            inh = (inhalt or outlook_kern.mail_lesen)(m.eintrag, m.ablage)
        except ValueError as exc:
            log.info("Mail-Antwort: %s", exc)
            continue
        mails.append({"id": f"mail:{m.eintrag}", "betreff": inh.betreff or m.betreff, "adresse": inh.adresse,
                      "von": inh.von, "zeit": m.zeit, "text": inh.text, "eigen": bool(eigen)
                      and _norm(inh.adresse) == eigen})
    n = 0
    with netz_kern.sperre():
        v = gr.vorgaenge()
        bekannt = set(v["rueckmeldungen"])
        for m in sorted(mails, key=lambda m: m["zeit"]):
            if m["id"] in bekannt:
                continue
            v["rueckmeldungen"].append(m["id"])
            bekannt.add(m["id"])
            if m["eigen"]:                             # eigene Benachrichtigung (z. B. im Gruppenpostfach) – überspringen
                continue
            tid, grund = verbuchen(v, m, rm, jetzt)
            if grund:
                v["rm_pruefen"].append({"id": uuid.uuid4().hex[:10], "zeit": gr._iso(m["zeit"]), "ticket": tid,
                                        "grund": grund, "roh": {"name": m["von"] or m["adresse"], "aktion_text": "Mail",
                                                               "termin": "", "text": antwort_text(m["text"])[:500]},
                                        "erledigt": ""})
            n += 1
        v["rueckmeldungen"] = v["rueckmeldungen"][-5000:]
        gr._schreiben(gr.VORGAENGE, v)
    return n, ""
