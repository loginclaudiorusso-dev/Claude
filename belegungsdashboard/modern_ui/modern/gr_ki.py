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
            if (n.get("kanal") in ("formular", "mail") and n.get("art") in ("angenommen", "erledigt") and "ki" not in n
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
    if n.get("kanal") in ("formular", "mail"):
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


# ---- 4.19: Malus-Entwurf (nur Vorgesetzte/Admin) ----------------------------------------------------------------------

MALUS = kk.Aktion(
    name="reinigung_malus", bereich="reinigung_malus",
    aufgabe=("DATEN enthält eine Reklamation in der Gebäudereinigung (ggf. mit Ticket und Verlauf, nur Rollen statt "
             "Namen) und den Malus-Katalog. Entwirf eine sachliche Begründung für einen Malus (was war vereinbart, was "
             "ist passiert, wann, welche Frist) in höchstens 4 Sätzen und wähle den passenden Katalog-Code – oder "
             "\"KEIN\", wenn die Daten keinen Malus tragen. In \"bezug\" die Kennungen (Reklamation/Ticket) aus DATEN, "
             "auf die du dich stützt. Keine Beträge, keine Wertungen über Personen, nur Zahlen und Daten aus DATEN."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "code", "begruendung", "bezug"],
            "properties": {"passt": {"type": "boolean"}, "code": {"type": "string", "maxLength": 12},
                           "begruendung": kk.text_feld(500, 4, 10),
                           "bezug": {"type": "array", "minItems": 1, "maxItems": 3,
                                     "items": {"type": "string", "maxLength": 12}}}},
)


def _zahlen_erlaubt(daten: dict) -> set[int]:
    return {int(z) for z in re.findall(r"\d+", json.dumps(daten, ensure_ascii=False))}


def _malus_fachlich(antwort: dict, daten: dict) -> list[str]:
    from . import ki_aktionen as ka

    codes = {k["code"] for k in daten.get("katalog", [])} | {"KEIN"}
    ids = {daten.get("reklamation", {}).get("id")} | {daten.get("ticket", {}).get("id")}
    fehler = [] if antwort.get("code") in codes else [f"Code {antwort.get('code')} nicht im Katalog"]
    fehler += [f"Bezug {b} nicht in den Daten" for b in antwort.get("bezug", []) if b not in ids]
    return fehler + ka.zahlen_belegt([antwort.get("begruendung", "")], _zahlen_erlaubt(daten))


MALUS.fachlich = _malus_fachlich


def malus_daten(rid: str, v: dict | None = None, einst: dict | None = None) -> dict:
    """Reklamation (+ Ticket) ohne Namen und Beträge, aktiver Katalog ohne Werte. Rein bis auf Lesen."""
    from . import gr_malus as gm

    v = v or gz.sicht(gr.vorgaenge())
    einst = einst or gr.einstellungen()
    r = next((x for x in v["reklamationen"] if x["id"] == rid), None)
    if r is None:
        raise ValueError("Reklamation nicht gefunden.")
    d = {"reklamation": {"id": r["id"], "art": gr.REK_ART.get(r.get("art"), r.get("art", "")),
                         "quelle": gr.REK_QUELLE.get(r.get("quelle", ""), ""), "status": r.get("status", ""),
                         "beschreibung": kk.sauber(r.get("beschreibung", ""), 600),
                         "frist_stunden": r.get("frist") or "",
                         "frist_bis": str(r.get("frist_ablauf") or r.get("frist_bis") or "")[:16],
                         "leistungsdatum": str(r.get("leistungsdatum") or "")[:10],
                         "erstellt": str(r.get("erstellt", ""))[:16],
                         "verlauf": [{"zeit": n.get("zeit", "")[:16], "wer": _rolle(n),
                                      "text": kk.sauber(n.get("text", ""), 300)} for n in r.get("nachrichten", [])[-10:]]},
         "katalog": [{"code": k["code"], "text": k["text"], "kategorie": k["kategorie"]}
                     for k in gm.katalog(einst) if k.get("aktiv", True)],
         "regel_code": gm.standard_code(r)}
    t = next((x for x in v["tickets"] if x["id"] == r.get("ticket")), None)
    if t is not None:
        d["ticket"] = {"id": t["id"], **verlauf_daten(t)["ticket"], "verlauf": verlauf_daten(t)["verlauf"][-10:]}
    return d


def malus_entwurf(rid: str, anbieter=None, jetzt: datetime | None = None) -> dict:
    """{ok, code, begruendung, quelle, hinweis} – füllt nur den Malus-Dialog; vorgeschlagen und freigegeben wird von
    Menschen (Vier-Augen bleibt). Ohne KI: Regel-Code und eine Vorlage für die Begründung."""
    gz.pruefen("vorgesetzt", "Malus-Entwurf")
    d = malus_daten(rid)
    rk = d["reklamation"]
    vorlage = (f"Reklamation {rk['id']} ({rk['art']}, {rk['quelle']}) vom {rk['erstellt'][:10]}: {rk['beschreibung']}"
               + (f" Frist bis {rk['frist_bis'][:16].replace('T', ' ')}." if rk["frist_bis"] else ""))
    erg = {"ok": False, "code": d["regel_code"], "begruendung": vorlage[:500], "quelle": "Regel", "hinweis": ""}
    r = kk.ausfuehren(MALUS, d, anbieter, jetzt)
    if not r.ok:
        erg["hinweis"] = f"Ohne KI-Entwurf ({r.grund}) – Code laut Regel, Begründung als Vorlage."
        return erg
    if r.werte["code"] == "KEIN":
        erg["hinweis"] = f"Die KI sieht keinen Malus-Grund: {r.werte['begruendung']}"
        return erg
    erg.update(ok=True, code=r.werte["code"], begruendung=r.werte["begruendung"], quelle="KI",
               hinweis="✨ KI-Entwurf – bitte prüfen und anpassen. Gespeichert wird erst mit „Vorschlagen“; "
                       "freigegeben wird wie immer im Vier-Augen-Prinzip.")
    return erg


# ---- 4.19: Musteranalyse (nur Vorgesetzte/Admin) ----------------------------------------------------------------------

WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
ANALYSE = kk.Aktion(
    name="reinigung_analyse", bereich="reinigung_analyse",
    aufgabe=("DATEN enthält Kennzahlen der Gebäudereinigung für einen Zeitraum (Schlüssel → Zahl; die Schlüssel "
             "beschreiben Bereich, Raum, Kategorie, Wochentag oder Standort). Finde höchstens 5 Häufungen oder "
             "Auffälligkeiten (z. B. ein Bereich mit vielen Reklamationen, ein Wochentag mit vielen Tickets) – je mit "
             "titel, text (höchstens 2 Sätze) und beleg = die Kennzahl-Schlüssel, auf die du dich stützt. Dazu "
             "höchstens 3 sachliche Empfehlungen. Nenne nur Zahlen, die genau so in den Kennzahlen stehen."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "befunde", "empfehlungen"],
            "properties": {
                "passt": {"type": "boolean"},
                "befunde": {"type": "array", "maxItems": 5, "items": {
                    "type": "object", "additionalProperties": False, "required": ["titel", "text", "beleg"],
                    "properties": {"titel": kk.text_feld(80, 1, 3), "text": kk.text_feld(240, 2, 5),
                                   "beleg": {"type": "array", "minItems": 1, "maxItems": 4,
                                             "items": {"type": "string", "maxLength": 120}}}}},
                "empfehlungen": {"type": "array", "maxItems": 3, "items": kk.text_feld(160, 2, 5)}}},
)


def _analyse_fachlich(antwort: dict, daten: dict) -> list[str]:
    from . import ki_aktionen as ka

    kz = daten.get("kennzahlen", {})
    fehler = [f"Beleg {b} nicht in den Kennzahlen" for x in antwort.get("befunde", []) for b in x.get("beleg", [])
              if b not in kz]
    erlaubt = {int(w) for w in kz.values()} | _zahlen_erlaubt({"z": daten.get("zeitraum", ""), "k": list(kz)})
    texte = [x.get("titel", "") + " " + x.get("text", "") for x in antwort.get("befunde", [])] + \
        list(antwort.get("empfehlungen", []))
    return fehler + ka.zahlen_belegt(texte, erlaubt)


ANALYSE.fachlich = _analyse_fachlich


def haeufungen(v: dict, rb: dict, von: str, bis: str, standorte) -> dict[str, int]:
    """Kennzahlen für die Musteranalyse (rein, nur Zählungen): je Standort, Raumgruppe, Raum (Top 8), Kategorie,
    Wochentag und Reklamationsart – Tickets, Reklamationen, Fristüberschreitungen."""
    from . import gr_malus as gm

    monate = set(gm._monate(von, bis))
    sts = set(standorte)
    raeume = {r["id"]: r for r in rb.get("raeume", [])}
    rgs = rb.get("raumgruppen") or {}

    def rg_name(rid: str) -> str:
        rg = (raeume.get(rid) or {}).get("raumgruppe") or ""
        return ((rgs.get(rg) or {}).get("bezeichnung", rg) if rg else "ohne Raum") or "ohne Raumgruppe"

    def raum_name(rid: str) -> str:
        r = raeume.get(rid)
        return f"{r.get('gebaeude', '')} {r.get('raum_nr', '')} {r.get('bezeichnung', '')}".strip() if r else "ohne Raum"

    kz: dict[str, int] = {}

    def plus(k: str, n: int = 1) -> None:
        kz[k] = kz.get(k, 0) + n
    tickets = [t for t in v.get("tickets", []) if t["standort"] in sts and (t.get("erstellt") or "")[:7] in monate]
    reks = [r for r in v.get("reklamationen", []) if r["standort"] in sts and (r.get("erstellt") or "")[:7] in monate]
    raum_zahl: dict[str, int] = {}
    for t in tickets:
        plus("Tickets gesamt")
        plus(f"Tickets · Standort {gr.STANDORTE.get(t['standort'], t['standort'])}")
        plus(f"Tickets · Raumgruppe {rg_name(t.get('raum', ''))}")
        plus(f"Tickets · Kategorie {KATEGORIEN.get(t.get('kategorie') or '', 'nicht eingeordnet')}")
        z = gr._zeit(t.get("erstellt", ""))
        if z is not None:
            plus(f"Tickets · {WOCHENTAGE[z.weekday()]}")
        raum_zahl[raum_name(t.get("raum", ""))] = raum_zahl.get(raum_name(t.get("raum", "")), 0) + 1
    for r in reks:
        plus("Reklamationen gesamt")
        plus(f"Reklamationen · Standort {gr.STANDORTE.get(r['standort'], r['standort'])}")
        plus(f"Reklamationen · Raumgruppe {rg_name(r.get('raum', ''))}")
        plus(f"Reklamationen · Art {gr.REK_ART.get(r.get('art'), r.get('art', ''))}")
        if r.get("quelle") == "frist":
            plus("Fristüberschreitungen gesamt")
            plus(f"Fristüberschreitungen · Raumgruppe {rg_name(r.get('raum', ''))}")
        raum_zahl[raum_name(r.get("raum", ""))] = raum_zahl.get(raum_name(r.get("raum", "")), 0) + 1
    for name, n in sorted(raum_zahl.items(), key=lambda x: (-x[1], x[0]))[:8]:
        if n >= 2:
            kz[f"Tickets+Reklamationen · Raum {name}"] = n
    return kz


def analyse(von: str, bis: str, standorte, anbieter=None, jetzt: datetime | None = None) -> dict:
    """{kennzahlen, ok, befunde [{titel, text, beleg [(Schlüssel, Zahl)]}], empfehlungen, grund}. Die Zahlen kommen
    immer aus :func:`haeufungen`; die KI ordnet nur ein."""
    gz.pruefen("vorgesetzt", "Musteranalyse")
    v = gz.sicht(gr.vorgaenge())
    rb = gz.raumbuch_sicht(gr.raumbuch())
    sts = [s for s in standorte if s in gz.standorte()]
    kz = haeufungen(v, rb, von, bis, sts)
    erg = {"kennzahlen": kz, "ok": False, "befunde": [], "empfehlungen": [], "grund": ""}
    if kz.get("Tickets gesamt", 0) + kz.get("Reklamationen gesamt", 0) < 3:
        erg["grund"] = "Zu wenige Tickets und Reklamationen im Zeitraum für eine Musteranalyse."
        return erg
    r = kk.ausfuehren(ANALYSE, {"zeitraum": f"{von} bis {bis}", "kennzahlen": kz}, anbieter, jetzt)
    if not r.ok:
        erg["grund"] = r.grund
        return erg
    erg.update(ok=True, empfehlungen=list(r.werte["empfehlungen"]),
               befunde=[{"titel": b["titel"], "text": b["text"], "beleg": [(k, kz[k]) for k in b["beleg"]]}
                        for b in r.werte["befunde"]])
    return erg
