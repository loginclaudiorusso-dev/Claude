"""4.17: KI-Meldungen aus dem Postfach und zu Hilfsmitteln.

**Postfach** (nur auf dem Rechen-PC – dort laufen Outlook und Ollama): Im 15-Minuten-Takt werden die neuesten Mails
des eingestellten Outlook-Ordners gelesen (nur lesen, nichts wird verschoben oder als gelesen markiert). Für jede neue
Mail erkennt INNternat per Regel Art, Person und Zeitraum; die lokale KI prüft und ergänzt (``ki_aktionen.POSTFACH``,
Ergebnis zusammengeführt wie bei der KI-Mail-Erkennung). Anmeldungen, Gäste, Stornos und Abbrüche – und was die KI
dafür hält – erscheinen als Meldung; „Mail öffnen“ zeigt die Mail mit „Erkennen & übernehmen“. Umgesetzt wird nie
automatisch. Der Mailtext wird nicht im Feed gespeichert (nur Betreff, Absender und die Outlook-Kennung).

**Hilfsmittel:** (1) Regel-Hinweise zum Maßnahmeende (``hilfsmittel_ende.hinweise``) erscheinen im Feed – jeder PC
trägt sie ein, sie verschwinden, sobald das Hilfsmittel zurück ist. (2) Betrifft eine Mail eine Person mit offenen
Hilfsmitteln (Abbruch, Storno, Rückgabe …), ordnet die KI ein, welche Ausgaben betroffen sind und welches Datum genannt
ist (``ki_aktionen.HILFSMITTEL``). Die Rückgabe trägt nie die KI ein.

Ohne NiceGUI, damit es testbar bleibt.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from belegung import speicher

from . import ki_aktionen as ka
from . import ki_kern as kk

log = logging.getLogger(__name__)

GESEHEN = f"{speicher.IMPORT_ORDNER}/modern_ki_postfach_gesehen.json"
ANZAHL = 15                     # so viele neueste Mails je Lauf ansehen
JE_LAUF = 5                     # höchstens so viele neue Mails je Lauf bearbeiten (KI braucht Zeit)
MAX_ALTER_TAGE = 3              # ältere Mails nicht mehr melden
MAX_GESEHEN = 500
RECHT_POSTFACH = "anreisen"     # wie Posteingang/Assistenz
RECHT_HM = "operativ"


# ---- Hilfsmittel: Regel-Hinweise (jeder PC) ---------------------------------------------------------------------------

def hm_kandidaten(heute: date, jetzt: datetime) -> list[dict]:
    from . import hilfsmittel_ende as he
    from . import hilfsmittel_kern as hk
    from . import ki_feed
    from . import teilnehmer_kern as tk

    ps = tk.personen()
    if not ps:
        return []
    prio = {"beendet": "hoch", "frueher": "mittel", "endet": "niedrig"}
    erg = []
    for h in he.hinweise(heute, hk.laden(), ps):
        e = ki_feed.neu_eintrag(f"hilfsmittel:{h.ausgabe.id}:{h.art}:{h.ende.isoformat()}", "hilfsmittel",
                                h.text, "Regel: " + h.text, jetzt=jetzt, prioritaet=prio.get(h.art, "mittel"),
                                recht=RECHT_HM, ziel="seite:hilfsmittel", eingabe={"art": h.art}, ki="ohne")
        e["ki_grund"] = "Regel – hier rechnet keine KI"
        erg.append(e)
    return erg


# ---- Postfach (nur Rechen-PC) -----------------------------------------------------------------------------------------

def _gesehen_reservieren(ids: list[str]) -> list[str]:
    """Neue Outlook-Kennungen unter der Sperre als gesehen merken – zwei Rechen-PCs bearbeiten keine Mail doppelt."""
    from . import netz_kern

    with netz_kern.sperre():
        try:
            alt = speicher.lesen(GESEHEN, []) or []
        except Exception:                              # noqa: BLE001
            alt = []
        s = set(alt)
        neu = [i for i in ids if i and i not in s][:JE_LAUF]
        if neu:
            speicher.schreiben(GESEHEN, (alt + neu)[-MAX_GESEHEN:])
    return neu


def _im_posteingang(betreff: str, absender: str) -> bool:
    from belegung import mails

    try:
        return any(x.betreff == betreff and (not absender or absender in x.absender) for x in mails.eingaenge())
    except Exception:                                  # noqa: BLE001
        return False


def _massnahmen() -> list[str]:
    from belegung import anreiseliste

    try:
        return sorted({p.massnahme for p in anreiseliste.laden()[0] if p.massnahme})
    except Exception:                                  # noqa: BLE001
        return []


def mail_bearbeiten(m, inh, heute: date, jetzt: datetime, anbieter=None) -> list[dict]:
    """Eine Mail → Meldungen (Postfach, ggf. Hilfsmittel). ``m``: outlook_kern.Mail, ``inh``: outlook_kern.Inhalt."""
    from belegung import mails

    from . import hilfsmittel_ende as he
    from . import ki_erkennung, ki_feed

    regel = mails.erkennen(inh.betreff or m.betreff, inh.text or "", heute)
    massn = _massnahmen()
    e, ki_feld = regel, {"ki": "ohne", "ki_grund": "KI für Mails ausgeschaltet"}
    if kk.bereich_an("postfach"):
        r = kk.ausfuehren(ka.POSTFACH, ka.postfach_daten(m.betreff, inh.text, heute, massn, regel), anbieter, jetzt)
        if r.ok:
            e = ki_erkennung.zusammenfuehren(regel, r.werte, heute, massn)
            ki_feld = {"ki": "fertig", "ki_text": r.werte.get("zusammenfassung", ""), "ki_grund": "",
                       "ki_hinweise": [{"text": u, "beleg": []} for u in (e.unsicher or [])[:4]]}
        else:
            ki_feld = {"ki": "ohne", "ki_grund": r.grund}
    erg = []
    if e.art in ka.RELEVANT:
        titel = ka.postfach_text(e)
        x = ki_feed.neu_eintrag(f"postfach:{m.eintrag}", "postfach", titel,
                                f"Regel: {ka.postfach_text(regel)}\nVon {m.absender} · {m.betreff}", jetzt=jetzt,
                                prioritaet="hoch" if e.art in ("abbruch", "storno") else "mittel",
                                recht=RECHT_POSTFACH, ziel=f"mail:{m.eintrag}",
                                eingabe={"eintrag": m.eintrag, "ablage": m.ablage, "betreff": m.betreff[:200],
                                         "absender": m.absender[:120], "zeit": m.zeit.isoformat(timespec="minutes"),
                                         "art": e.art})
        x.update(ki_feld)
        erg.append(x)
    # Hilfsmittel der Person?
    if (e.name or e.tn_id) and ka.hm_betrifft(e, inh.text):
        try:
            ausg = he.ausgaben_der_person(e.name, e.tn_id)
        except Exception:                              # noqa: BLE001
            ausg = []
        if ausg:
            x = ki_feed.neu_eintrag(f"hilfsmittel_mail:{m.eintrag}", "hilfsmittel",
                                    f"Hilfsmittel: {e.name or e.tn_id} – {len(ausg)} offen ({ka.postfach_text(e)})",
                                    ka.hm_regeltext(e, ausg), jetzt=jetzt, prioritaet="hoch", recht=RECHT_HM,
                                    ziel="seite:hilfsmittel", eingabe={"eintrag": m.eintrag, "art": e.art})
            if kk.bereich_an("hilfsmittel"):
                daten, zu = ka.hm_daten(m.betreff, inh.text, heute, ausg)
                r = kk.ausfuehren(ka.HILFSMITTEL, daten, anbieter, jetzt)
                if r.ok:
                    namen = {a.id: a.art for a in ausg}
                    betroffen = [namen[zu[b]] for b in r.werte["bezug"] if b in zu]
                    x.update(ki="fertig", ki_text=r.werte["begruendung"],
                             ki_schritt=("Betroffen: " + ", ".join(betroffen) if betroffen else "")
                             + (f" · Datum laut Mail: {date.fromisoformat(r.werte['datum']):%d.%m.%Y}"
                                if r.werte.get("datum") else ""), ki_grund="")
                else:
                    x.update(ki="ohne", ki_grund=r.grund)
            else:
                x.update(ki="ohne", ki_grund="KI für Hilfsmittel ausgeschaltet")
            erg.append(x)
    return erg


def postfach_lauf(heute: date | None = None, jetzt: datetime | None = None, lesen=None, inhalt=None,
                  anbieter=None) -> int:
    """Rechen-PC: neue Mails des Outlook-Ordners prüfen und melden. Rückgabe: Anzahl neuer Meldungen.
    ``lesen``/``inhalt`` sind für Tests austauschbar (sonst Outlook)."""
    from . import ki_feed, outlook_kern

    if not (kk.bereich_an("postfach") or kk.bereich_an("hilfsmittel")):
        return 0
    pfad = outlook_kern.ordner()
    if not pfad and lesen is None:
        return 0
    jetzt = jetzt or datetime.now()
    heute = heute or jetzt.date()
    lesen = lesen or outlook_kern.lesen
    inhalt = inhalt or outlook_kern.mail_lesen
    try:
        ms = lesen(pfad, ANZAHL)
    except ValueError as exc:                          # Outlook zu, Ordner fehlt …
        log.info("KI-Postfach: %s", exc)
        return 0
    frisch = [m for m in ms if m.eintrag and m.zeit >= jetzt - timedelta(days=MAX_ALTER_TAGE)]
    neu_ids = _gesehen_reservieren([m.eintrag for m in frisch])
    kandidaten = []
    for m in [m for m in frisch if m.eintrag in neu_ids]:
        if _im_posteingang(m.betreff, m.absender):
            continue
        from .gr_mail_antwort import ticket_aus_betreff

        if ticket_aus_betreff(m.betreff):              # 4.21: Antwort zu einem Reinigungs-Ticket – steht am Ticket
            continue
        try:
            inh = inhalt(m.eintrag, m.ablage)
            kandidaten += mail_bearbeiten(m, inh, heute, jetzt, anbieter)
        except Exception:                              # noqa: BLE001 – eine Mail darf den Lauf nicht stoppen
            log.exception("KI-Postfach: Mail")
    return ki_feed.eintragen(kandidaten, jetzt) if kandidaten else 0
