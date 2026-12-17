"""4.18/4.19: Zweckgebundene lokale KI in der Gebäudereinigung – nur Vorschläge, nie eine Änderung durch die KI.

* **Klassifizieren** (Ticket anlegen, Knopf „✨ Vorschlag“): Kategorie (Sanitär, Gemeinschaftsfläche, Zimmer,
  Sonderreinigung, Sonstiges) und Stufe. Zuerst die Regel (:func:`kategorie_regel`, ``gr_fristen.stufe_vorschlag``),
  dann die KI. Sanitär/„kritisch“ der Regel stuft die KI nie herab; unter 50 % Sicherheit gibt es nur einen Hinweis.
* **Rückmeldung prüfen** (Rechen-PC, Takt): Freitext einer Formular-Antwort „angenommen“/„erledigt“ gegen das
  Ticket lesen – behoben / Rückfrage / Widerspruch / unklar. Bei Rückfrage oder Widerspruch zu „erledigt“ kommt die
  Antwort zusätzlich in „Zu prüfen“. Der Status bleibt, wie das Formular ihn gebucht hat.
* **Verlauf zusammenfassen** (Ticket, Knopf): 2–3 Sätze und offene Punkte; Namen gehen nicht an die KI.

Rechte über ``gr_zugriff``; die Daten an die KI laufen durch dieselben Sichten. Ohne NiceGUI.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import datetime, timedelta

from . import gebaeudereinigung_kern as gr
from . import gr_fristen as gf
from . import gr_zugriff as gz
from . import ki_kern as kk

log = logging.getLogger(__name__)

KATEGORIEN = {"sanitaer": "Sanitär", "gemeinschaft": "Gemeinschaftsfläche", "zimmer": "Zimmer",
              "sonderreinigung": "Sonderreinigung", "sonstiges": "Sonstiges"}
_ZIMMER = re.compile(r"zimmer|wohn|apartment|appartement|schlafraum|einzel|doppel", re.I)
_GEMEIN = re.compile(r"flur|gang|treppe|k[üu]che|aufenthalt|gemeinschaft|foyer|eingang|speise|kantine|"
                     r"aufzug|fahrstuhl|lobby|wasch(raum|k[üu]che)|tv|freizeit", re.I)
_SONDER = re.compile(r"sonderreinigung|grundreinigung|fenster|teppich|polster|nach (dem )?auszug|umzug|baustelle|"
                     r"renovier|desinfektion|schimmel", re.I)
RM_ERGEBNIS = {"behoben": "Mangel behoben", "rueckfrage": "Rückfrage offen", "widerspruch": "Widerspruch",
               "unklar": "unklar"}
RM_JE_LAUF = 5
RM_TAGE = 7


# ---- Regel (rein) -----------------------------------------------------------------------------------------------------

def _raum_text(raum: dict | None, rgs: dict | None) -> str:
    if not raum:
        return ""
    rg = (rgs or {}).get(raum.get("raumgruppe") or "", "")
    rg_text = rg.get("bezeichnung", "") if isinstance(rg, dict) else str(rg or "")
    return " ".join(str(x or "") for x in (raum.get("bezeichnung"), raum.get("raumgruppe"), rg_text)).strip()


def kategorie_regel(beschreibung: str, raum: dict | None, rgs: dict | None = None) -> str:
    """Kategorie nach festen Stichwörtern: Sonderreinigung (Beschreibung) › Sanitär › Gemeinschaft › Zimmer. Rein."""
    text = _raum_text(raum, rgs)
    if _SONDER.search(beschreibung or ""):
        return "sonderreinigung"
    if gf.SANITAER.search(text) or gf.SANITAER.search(beschreibung or ""):
        return "sanitaer"
    if _GEMEIN.search(text):
        return "gemeinschaft"
    if _ZIMMER.search(text):
        return "zimmer"
    if _GEMEIN.search(beschreibung or ""):
        return "gemeinschaft"
    return "sonstiges"


# ---- Klassifizieren ---------------------------------------------------------------------------------------------------

KLASSIFIZIEREN = kk.Aktion(
    name="reinigung_klassifizieren", bereich="reinigung_klassifizieren",
    aufgabe=("DATEN enthält die Freitextmeldung zu einem Reinigungsauftrag, den Raum und das Ergebnis der Regeln. "
             "Ordne die Meldung einer Kategorie zu (sanitaer = WC/Dusche/Bad/Waschbecken, gemeinschaft = Flur, Küche, "
             "Treppe, Aufenthaltsraum, zimmer = Wohn-/Schlafzimmer, sonderreinigung = Grund-, Fenster-, "
             "Teppichreinigung oder Reinigung nach Auszug/Umbau, sonstiges) und einer Stufe (kritisch = "
             "Hygiene-Notfall wie Fäkalien, Erbrochenes, Blut, verstopftes WC; hoch = dringend heute; mittel = normal; "
             "niedrig = planbar). In \"begruendung\" höchstens 2 kurze Sätze; \"sicherheit\" zwischen 0 und 1."),
    schema={"type": "object", "additionalProperties": False,
            "required": ["passt", "kategorie", "stufe", "begruendung", "sicherheit"],
            "properties": {"passt": {"type": "boolean"}, "kategorie": {"type": "string", "enum": list(KATEGORIEN)},
                           "stufe": {"type": "string", "enum": list(gf.STUFEN)},
                           "begruendung": kk.text_feld(200, 2), "sicherheit": {"type": "number", "minimum": 0,
                                                                                "maximum": 1}}},
)
RANG = {"kritisch": 3, "hoch": 2, "mittel": 1, "niedrig": 0}


def klassifizieren(beschreibung: str, raum: dict | None, rgs: dict | None = None, anbieter=None,
                   jetzt: datetime | None = None) -> dict:
    """{kategorie, stufe, quelle („KI“|„Regel“), begruendung, hinweis} – nie eine Ausnahme; ohne KI die Regel."""
    gz.pruefen("nutzer", "Tickets anlegen")
    k_regel = kategorie_regel(beschreibung, raum, rgs)
    s_regel = gf.stufe_vorschlag(raum, rgs)
    erg = {"kategorie": k_regel, "stufe": s_regel, "quelle": "Regel", "begruendung": "", "hinweis": ""}
    if len((beschreibung or "").strip()) < 3:
        erg["hinweis"] = "Für einen KI-Vorschlag bitte erst die Beschreibung eingeben."
        return erg
    daten = {"beschreibung": kk.sauber(beschreibung, 1000), "raum": kk.sauber(_raum_text(raum, rgs), 200),
             "regel": {"kategorie": k_regel, "stufe": s_regel}}
    r = kk.ausfuehren(KLASSIFIZIEREN, daten, anbieter, jetzt)
    if not r.ok:
        erg["hinweis"] = f"Ohne KI-Vorschlag ({r.grund}) – es gilt die Regel."
        return erg
    w = r.werte
    if w["sicherheit"] < 0.5:
        erg["hinweis"] = (f"KI unsicher ({w['sicherheit']:.0%}): würde „{KATEGORIEN[w['kategorie']]}“, "
                          f"„{gf.STUFEN[w['stufe']]}“ vorschlagen – {w['begruendung']}")
        return erg
    erg.update(kategorie=w["kategorie"], stufe=w["stufe"], quelle="KI", begruendung=w["begruendung"])
    if s_regel == "kritisch" and RANG[w["stufe"]] < RANG["kritisch"]:
        erg["stufe"] = "kritisch"
        erg["hinweis"] = "Sanitärraum: Die Regel setzt „Hygiene-Notfall“ – die KI stuft das nicht herab."
    return erg


# ---- Rückmeldung prüfen (Rechen-PC) -----------------------------------------------------------------------------------

RUECKMELDUNG = kk.Aktion(
    name="reinigung_rueckmeldung", bereich="reinigung_rueckmeldung",
    aufgabe=("DATEN enthält einen Reinigungsauftrag (beschreibung) und die Antwort der Reinigungskraft (auswahl im "
             "Formular und freier Text). Prüfe, was der freie Text wirklich sagt: behoben (Mangel erledigt), "
             "rueckfrage (es fehlt etwas, z. B. Schlüssel, Zugang, Material, Rückfrage an den Auftraggeber), "
             "widerspruch (Text widerspricht der Auswahl, z. B. „erledigt“ gewählt, aber nicht gemacht), unklar. "
             "\"begruendung\" höchstens 2 kurze Sätze."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "ergebnis", "begruendung"],
            "properties": {"passt": {"type": "boolean"}, "ergebnis": {"type": "string", "enum": list(RM_ERGEBNIS)},
                           "begruendung": kk.text_feld(200, 2)}},
)


def _offene_antworten(v: dict, jetzt: datetime) -> list[tuple[dict, dict]]:
    grenze = gr._iso(jetzt - timedelta(days=RM_TAGE))
    erg = []
    for t in v["tickets"]:
        for n in t.get("nachrichten", []):
            if (n.get("kanal") == "formular" and n.get("art") in ("angenommen", "erledigt") and "ki" not in n
                    and n.get("zeit", "") >= grenze and ":" in n.get("text", "")):
                erg.append((t, n))
    return erg


def _freitext(n: dict) -> str:
    return n.get("text", "").split(":", 1)[1].strip() if ":" in n.get("text", "") else ""


def rueckmeldungen_pruefen(jetzt: datetime | None = None, anbieter=None) -> int:
    """Neue Formular-Antworten mit Freitext prüfen (höchstens :data:`RM_JE_LAUF`). Ergebnis an der Antwort
    (``ki``); Rückfrage/Widerspruch zu „erledigt“ → zusätzlich „Zu prüfen“. Rückgabe: Anzahl gemeldet."""
    import uuid

    from . import netz_kern

    if not kk.bereich_an("reinigung_rueckmeldung"):
        return 0
    jetzt = jetzt or datetime.now()
    with netz_kern.sperre():                           # reservieren – zwei Rechen-PCs prüfen nichts doppelt
        v = gr.vorgaenge()
        auswahl = _offene_antworten(v, jetzt)[:RM_JE_LAUF]
        if not auswahl:
            return 0
        for _t, n in auswahl:
            n["ki"] = {"status": "in_arbeit", "von": netz_kern.rechner(), "seit": gr._iso(jetzt)}
        gr._schreiben(gr.VORGAENGE, v)
        arbeit = [(t["id"], n["zeit"], t["beschreibung"], n.get("art", ""), _freitext(n)) for t, n in auswahl]
    ergebnisse = {}
    for tid, zeit, beschr, art, frei in arbeit:
        if not frei:
            ergebnisse[(tid, zeit)] = {"status": "ohne", "grund": "kein freier Text"}
            continue
        r = kk.ausfuehren(RUECKMELDUNG, {"beschreibung": kk.sauber(beschr, 600),
                                         "antwort": {"auswahl": art, "text": kk.sauber(frei, 800)}}, anbieter, jetzt)
        ergebnisse[(tid, zeit)] = ({"status": "fertig", **r.werte} if r.ok else {"status": "ohne", "grund": r.grund})
    gemeldet = 0
    with netz_kern.sperre():
        v = gr.vorgaenge()
        for t in v["tickets"]:
            for n in t.get("nachrichten", []):
                e = ergebnisse.get((t["id"], n.get("zeit")))
                if e is None or (n.get("ki") or {}).get("von") != netz_kern.rechner():
                    continue
                n["ki"] = {k: e[k] for k in ("status", "ergebnis", "begruendung", "grund") if k in e}
                if e.get("status") == "fertig" and n.get("art") == "erledigt" \
                        and e.get("ergebnis") in ("rueckfrage", "widerspruch"):
                    v["rm_pruefen"].append({"id": uuid.uuid4().hex[:10], "zeit": n["zeit"], "ticket": t["id"],
                                            "grund": f"KI: {RM_ERGEBNIS[e['ergebnis']]} – {e['begruendung']} "
                                                     "(Status bleibt „erledigt“, bitte prüfen)",
                                            "roh": {"name": n.get("von", ""), "aktion_text": "Erledigt",
                                                    "termin": "", "text": _freitext(n)},
                                            "erledigt": "", "quelle": "ki"})
                    gemeldet += 1
        gr._schreiben(gr.VORGAENGE, v)
    return gemeldet


# ---- Verlauf zusammenfassen -------------------------------------------------------------------------------------------

ZUSAMMENFASSUNG = kk.Aktion(
    name="reinigung_zusammenfassung", bereich="reinigung_rueckmeldung",
    aufgabe=("DATEN enthält einen Reinigungsauftrag (Ticket) und seinen Verlauf (Zeit, wer – nur die Rolle –, Text). "
             "Fasse sachlich in höchstens 3 Sätzen zusammen, was passiert ist und wo der Auftrag jetzt steht. In "
             "\"offene_punkte\" höchstens 3 konkrete offene Punkte (leer, wenn nichts offen ist). Keine Bewertung von "
             "Personen, keine Beträge."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "zusammenfassung", "offene_punkte"],
            "properties": {"passt": {"type": "boolean"}, "zusammenfassung": kk.text_feld(400, 3, 10),
                           "offene_punkte": {"type": "array", "maxItems": 3, "items": kk.text_feld(120)}}},
)
_CACHE: dict[str, dict] = {}


def _rolle(n: dict) -> str:
    if n.get("kanal") == "formular":
        return "Rückmeldung Reinigung"
    if n.get("system") or n.get("von") == gr.SYSTEM:
        return "System"
    return "Team"


def verlauf_daten(t: dict) -> dict:
    """Ticket ohne Namen und Beträge. Rein."""
    return {"ticket": {"beschreibung": kk.sauber(t.get("beschreibung", ""), 600),
                       "status": gr.TICKET_STATUS.get(t.get("status"), t.get("status", "")),
                       "stufe": gf.STUFEN.get(t.get("dringlichkeit"), ""), "frist_bis": t.get("frist_bis", "")[:16],
                       "erstellt": t.get("erstellt", "")[:16]},
            "verlauf": [{"zeit": n.get("zeit", "")[:16], "wer": _rolle(n), "text": kk.sauber(n.get("text", ""), 300)}
                        for n in t.get("nachrichten", [])[-20:]]}


def zusammenfassen(tid: str, anbieter=None, jetzt: datetime | None = None) -> dict:
    """{ok, text, punkte, grund} – je Ticketstand nur einmal gefragt (Zwischenspeicher)."""
    gz.pruefen("nutzer", "Tickets ansehen")
    v = gz.sicht(gr.vorgaenge())
    t = next((x for x in v["tickets"] if x["id"] == tid), None)
    if t is None:
        raise ValueError("Ticket nicht gefunden.")
    daten = verlauf_daten(t)
    schl = hashlib.sha1(json.dumps(daten, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    if schl in _CACHE:
        return _CACHE[schl]
    r = kk.ausfuehren(ZUSAMMENFASSUNG, daten, anbieter, jetzt)
    erg = ({"ok": True, "text": r.werte["zusammenfassung"], "punkte": list(r.werte["offene_punkte"]), "grund": ""}
           if r.ok else {"ok": False, "text": "", "punkte": [], "grund": r.grund})
    if r.ok:
        _CACHE[schl] = erg
    return erg
