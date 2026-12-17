"""4.13: Die festen KI-Aktionen des Hauptprogramms – Tagesbriefing und Belegung & Gebäudeplan.

Jede Aktion besteht aus: Eingabe (von INNternat berechnet, ohne Personennamen), Regel-Text (gilt immer, auch ohne KI),
festem Auftrag + Schema für die KI und einer Fachprüfung der Antwort. Zahlen kommen nie von der KI: jede Zahl in
einem KI-Text muss in der Eingabe vorkommen, jeder Verweis muss auf eine mitgeschickte Kennung zeigen.
"""

from __future__ import annotations

import logging
import re
from datetime import date, timedelta

from . import ki_kern as kk

log = logging.getLogger(__name__)

PRIORITAETEN = ("hoch", "mittel", "niedrig")
_ZAHL = re.compile(r"\d+")


def zahlen(text: str) -> set[int]:
    return {int(z) for z in _ZAHL.findall(text or "")}


def zahlen_belegt(texte: list[str], erlaubt: set[int]) -> list[str]:
    """Jede Zahl in den KI-Texten muss in der Eingabe stehen (keine erfundenen Werte). Rein."""
    fremd = sorted({z for t in texts_(texte) for z in zahlen(t)} - erlaubt)
    return [f"Zahl {', '.join(map(str, fremd[:3]))} steht nicht in den Daten"] if fremd else []


def texts_(texte) -> list[str]:
    return [t for t in texte if isinstance(t, str)]


def _datum_zahlen(heute: date) -> set[int]:
    m = heute + timedelta(days=1)
    return {heute.day, heute.month, heute.year, m.day, m.month, m.year, heute.year % 100}


# ---- Tagesbriefing ----------------------------------------------------------------------------------------------------

KENNZAHLEN = {
    "anreisen_heute": "Anreisen heute (Personen)",
    "anreisen_morgen": "Anreisen morgen (Personen)",
    "bezugsfertig_heute": "Zimmer für heute bezugsfertig",
    "zimmer_anreise_heute": "Zimmer für Anreisen heute",
    "abreisen_heute": "Abreisen heute",
    "abreisen_morgen": "Abreisen morgen",
    "reinigung_eilig": "Reinigung eilig (Anreise bald)",
    "reinigung_offen": "Reinigung heute offen",
    "zimmer_frei": "Zimmer heute frei",
    "aufgaben_dringend": "dringende Aufgaben",
    "aufgaben_bald": "Aufgaben als Nächstes",
    "allergiker": "Allergiker in den nächsten 3 Wochen",
    "allergiker_falsch": "Allergiker nicht auf der Allergiker-Etage",
    "termine": "fällige Termine",
    "mails": "Mails zu bearbeiten",
}

BRIEFING = kk.Aktion(
    name="briefing", bereich="briefing",
    aufgabe=("Fasse den Tag für das Internatsteam zusammen. DATEN enthält Kennzahlen (Schlüssel → Zahl) und Themen der "
             "dringenden Aufgaben. Schreibe in \"text\" höchstens 3 kurze Sätze: was heute zuerst zählt, dann der Rest. "
             "Nenne nur Zahlen, die genau so in den Kennzahlen stehen. In \"hinweise\" höchstens 3 konkrete Punkte, "
             "jeweils mit \"beleg\" = die Kennzahl-Schlüssel, auf die sich der Punkt stützt. Keine Namen, keine "
             "Bewertung von Personen."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "text", "hinweise"],
            "properties": {
                "passt": {"type": "boolean"},
                "text": kk.text_feld(400, 3),
                "hinweise": {"type": "array", "maxItems": 3, "items": {
                    "type": "object", "additionalProperties": False, "required": ["text", "beleg"],
                    "properties": {"text": kk.text_feld(160, 2, 3),
                                   "beleg": {"type": "array", "minItems": 1, "maxItems": 4,
                                             "items": {"type": "string", "enum": list(KENNZAHLEN)}}}}}}},
)


def _briefing_fachlich(antwort: dict, daten: dict) -> list[str]:
    kz = daten.get("kennzahlen", {})
    fehler = [f"Beleg {b} nicht in den Daten" for h in antwort.get("hinweise", []) for b in h.get("beleg", [])
              if b not in kz]
    erlaubt = {int(v) for v in kz.values() if isinstance(v, int)} | {z for t in daten.get("themen", []) for z in zahlen(t)}
    try:
        erlaubt |= _datum_zahlen(date.fromisoformat(daten.get("heute", "")))
    except ValueError:
        pass
    texte = [antwort.get("text", "")] + [h.get("text", "") for h in antwort.get("hinweise", [])]
    return fehler + zahlen_belegt(texte, erlaubt)


BRIEFING.fachlich = _briefing_fachlich


def briefing_daten(stand, heute: date, karten: list) -> dict:
    """Kennzahlen des Tages (wie im Tagesbriefing, ohne Namen). Jede Zahl einzeln abgesichert – fehlt eine Quelle,
    fehlt nur diese Zahl."""
    from belegung import cockpit

    from . import briefing_kern

    kz: dict[str, int] = {}

    def setzen(name, fn):
        try:
            kz[name] = int(fn())
        except Exception:                             # noqa: BLE001 – eine Quelle darf die anderen nicht verhindern
            log.debug("Kennzahl %s fehlt", name, exc_info=True)

    anreisen = []
    try:
        anreisen = list(cockpit.anreisen(stand, heute, 1))
    except Exception:                                 # noqa: BLE001
        log.debug("Anreisen", exc_info=True)
    setzen("anreisen_heute", lambda: sum(a.personen for a in anreisen if a.tag == heute))
    setzen("anreisen_morgen", lambda: sum(a.personen for a in anreisen if a.tag == heute + timedelta(days=1)))

    def bereit():
        from . import kern

        b = kern.bereitschaft(stand, kern.zeilen_gemerkt(stand, heute.isoformat(), heute), heute)
        kz["zimmer_anreise_heute"] = int(b.n)
        return b.bereit
    if any(a.tag == heute for a in anreisen):
        setzen("bezugsfertig_heute", bereit)

    def abreisen():
        from . import abreise_kern as abk

        ab = abk.abreisen(stand, heute, heute + timedelta(days=1))
        kz["abreisen_morgen"] = sum(1 for x in ab if x.tag != heute)
        return sum(1 for x in ab if x.tag == heute)
    setzen("abreisen_heute", abreisen)

    def reinigung():
        eilig, offen = cockpit.reinigung_heute(stand, heute)
        kz["reinigung_offen"] = len(offen)
        return len(eilig)
    setzen("reinigung_eilig", reinigung)
    setzen("zimmer_frei", lambda: cockpit.zimmer_heute(stand, heute)["frei"])
    setzen("aufgaben_dringend", lambda: sum(1 for k in karten if k.stufe == "dringend"))
    setzen("aufgaben_bald", lambda: sum(1 for k in karten if k.stufe == "bald"))
    setzen("termine", lambda: sum(1 for k in karten if k.id.startswith("termin:")))
    setzen("mails", lambda: sum(1 for k in karten if k.id.startswith("mail:")))

    def allergie():
        from . import hinweise_kern as hk

        f = hk.allergie_faelle(stand, heute)
        kz["allergiker_falsch"] = sum(1 for x in f if not x.auf_etage)
        return len(f)
    setzen("allergiker", allergie)
    themen = [kk.sauber(k.titel, 120) for k in karten if k.stufe == "dringend" and _ohne_namen(k.id, briefing_kern)][:6]
    return {"heute": heute.isoformat(), "kennzahlen": kz, "themen": themen}


def _ohne_namen(kid: str, briefing_kern) -> bool:
    art = kid.split(":")[0]
    return art in briefing_kern.OHNE_NAMEN or art.startswith("engpass_") or art in BELEGUNG_ARTEN


def briefing_regeltext(daten: dict) -> str:
    """Text ohne KI – die wichtigsten Zahlen in einer Zeile je Thema. Rein."""
    kz = daten.get("kennzahlen", {})
    z = []
    if kz.get("aufgaben_dringend"):
        z.append(f"{kz['aufgaben_dringend']} dringende Aufgabe{'n' if kz['aufgaben_dringend'] != 1 else ''}"
                 + (": " + "; ".join(daten.get("themen", [])[:3]) if daten.get("themen") else ""))
    if "anreisen_heute" in kz:
        t = f"Anreisen: heute {kz['anreisen_heute']}, morgen {kz.get('anreisen_morgen', 0)} Personen"
        if "bezugsfertig_heute" in kz:
            t += f" – {kz['bezugsfertig_heute']} von {kz.get('zimmer_anreise_heute', '?')} Zimmern bezugsfertig"
        z.append(t)
    if "abreisen_heute" in kz:
        z.append(f"Abreisen: heute {kz['abreisen_heute']}, morgen {kz.get('abreisen_morgen', 0)}")
    if "reinigung_eilig" in kz:
        z.append(f"Reinigung: {kz['reinigung_eilig']} eilig, {kz.get('reinigung_offen', 0)} heute offen")
    if "zimmer_frei" in kz:
        z.append(f"Zimmer heute frei: {kz['zimmer_frei']}")
    if kz.get("allergiker"):
        z.append(f"Allergiker: {kz['allergiker']} in 3 Wochen"
                 + (f", {kz['allergiker_falsch']} nicht auf der Etage" if kz.get("allergiker_falsch") else ""))
    if kz.get("termine") or kz.get("mails"):
        z.append(f"Termine: {kz.get('termine', 0)} · Mails: {kz.get('mails', 0)}")
    return "\n".join(z) or "Heute liegt nichts Besonderes an."


# ---- Belegung & Gebäudeplan -------------------------------------------------------------------------------------------

# Aufgaben-Karten, die Belegung/Gebäudeplan betreffen – ihre Titel nennen nur Anzahlen (keine Namen)
BELEGUNG_ARTEN = {"konflikte", "unbewohnbar", "strittig", "rios", "gleich", "gebaeudeplan", "fm", "reinigung_dringend",
                  "reinigung", "abreisen", "eintragen", "allergie", "facility", "maengel"}
MAX_BEFUNDE = 8

BELEGUNG = kk.Aktion(
    name="belegung", bereich="belegung",
    aufgabe=("DATEN enthält Auffälligkeiten aus Belegung und Gebäudeplan, die INNternat per Regel gefunden hat "
             "(je Eintrag: schluessel, art, stufe, titel). Erkläre jede in \"erklaerung\" in höchstens 2 Sätzen, "
             "warum sie wichtig ist, ordne sie in \"prioritaet\" ein (hoch/mittel/niedrig) und nenne in "
             "\"naechster_schritt\" in einem Satz den nächsten sinnvollen Schritt im Programm (z. B. Planung prüfen, "
             "Gebäudeplan abgleichen, Reinigung beauftragen). Verwende genau die schluessel aus DATEN. Nenne nur Zahlen, "
             "die im titel des Eintrags stehen. Keine neuen Auffälligkeiten erfinden."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "befunde"],
            "properties": {
                "passt": {"type": "boolean"},
                "befunde": {"type": "array", "maxItems": MAX_BEFUNDE, "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["schluessel", "prioritaet", "erklaerung", "naechster_schritt"],
                    "properties": {"schluessel": {"type": "string", "maxLength": 8},
                                   "prioritaet": {"type": "string", "enum": list(PRIORITAETEN)},
                                   "erklaerung": kk.text_feld(240, 2, 5),
                                   "naechster_schritt": kk.text_feld(160, 1, 3)}}}}},
)


def _belegung_fachlich(antwort: dict, daten: dict) -> list[str]:
    ein = {b["schluessel"]: b for b in daten.get("befunde", [])}
    fehler, gesehen = [], set()
    for b in antwort.get("befunde", []):
        s = b.get("schluessel")
        if s not in ein:
            fehler.append(f"unbekannter Schlüssel {s}")
            continue
        if s in gesehen:
            fehler.append(f"Schlüssel {s} doppelt")
        gesehen.add(s)
        fehler += zahlen_belegt([b.get("erklaerung", ""), b.get("naechster_schritt", "")], zahlen(ein[s]["titel"]))
    return fehler


BELEGUNG.fachlich = _belegung_fachlich


def belegung_befunde(karten: list) -> list:
    """Karten (dringend/bald), die zu Belegung/Gebäudeplan gehören – höchstens :data:`MAX_BEFUNDE`, Dringendes zuerst."""
    ks = [k for k in karten if k.stufe in ("dringend", "bald") and
          (k.id.split(":")[0] in BELEGUNG_ARTEN or k.id.startswith("engpass_"))]
    ks.sort(key=lambda k: k.stufe != "dringend")
    return ks[:MAX_BEFUNDE]


def belegung_daten(eintraege: list[dict]) -> tuple[dict, dict]:
    """Eingabe für die KI aus Feed-Einträgen: kurze Schlüssel b1, b2 … → Eintrags-ID. Rein."""
    befunde, zu = [], {}
    for i, e in enumerate(eintraege[:MAX_BEFUNDE], 1):
        s = f"b{i}"
        zu[s] = e["id"]
        befunde.append({"schluessel": s, "art": e.get("eingabe", {}).get("art", ""),
                        "stufe": e.get("eingabe", {}).get("stufe", ""), "titel": kk.sauber(e["titel"], 200)})
    return {"befunde": befunde}, zu


def prioritaet_regel(stufe: str) -> str:
    return "hoch" if stufe == "dringend" else "mittel"


# ---- 4.17: Mails & Postfach -------------------------------------------------------------------------------------------

POSTFACH_ARTEN = ("anmeldung", "gast", "storno", "abbruch", "hinweis", "unklar")
RELEVANT = {"anmeldung", "gast", "storno", "abbruch"}
_ISO = r"^$|^\d{4}-\d{2}-\d{2}$"

POSTFACH = kk.Aktion(
    name="postfach", bereich="postfach",
    aufgabe=("DATEN enthält eine Mail an den Internatsdienst (betreff, text), das heutige Datum, bekannte Maßnahmen und "
             "das Ergebnis der Regel-Erkennung. Bestimme: art (anmeldung = Zimmer für Teilnehmende/Umschüler, gast = "
             "Gästehaus/Hospitation/Besuch, storno = Absage vor der Anreise, abbruch = Ende während des Aufenthalts, "
             "hinweis = sonstige Info zu einer Person, unklar), die betroffene Person (nie der Absender, nie die "
             "Grußformel), TN-Nummer, Zeitraum als JJJJ-MM-TT, Maßnahme. In \"zusammenfassung\" höchstens 2 Sätze, "
             "was zu tun ist; in \"unsicher\" was fehlt. Übernimm nur, was in der Mail steht – nichts erfinden."),
    schema={"type": "object", "additionalProperties": False,
            "required": ["passt", "art", "nachname", "vorname", "geschlecht", "tn_id", "von", "bis", "massnahme",
                         "zusammenfassung", "unsicher"],
            "properties": {
                "passt": {"type": "boolean"},
                "art": {"type": "string", "enum": list(POSTFACH_ARTEN)},
                "nachname": kk.text_feld(40), "vorname": kk.text_feld(40),
                "geschlecht": {"type": "string", "enum": ["m", "w", ""]},
                "tn_id": kk.text_feld(20), "von": {"type": "string", "maxLength": 10},
                "bis": {"type": "string", "maxLength": 10}, "massnahme": kk.text_feld(80),
                "zusammenfassung": kk.text_feld(220, 2),
                "unsicher": {"type": "array", "maxItems": 4, "items": kk.text_feld(160)}}},
)


def _postfach_fachlich(antwort: dict, daten: dict) -> list[str]:
    import re as _re

    quelle = f"{daten.get('betreff', '')}\n{daten.get('text', '')}".lower()
    fehler = []
    for k in ("nachname", "vorname", "tn_id"):
        w = str(antwort.get(k) or "").strip().lower()
        if w and w not in quelle:
            fehler.append(f"{k} „{antwort.get(k)}“ steht nicht in der Mail")
    for k in ("von", "bis"):
        w = str(antwort.get(k) or "")
        if not _re.match(_ISO, w):
            fehler.append(f"{k} ist kein Datum JJJJ-MM-TT")
        elif w:
            try:
                date.fromisoformat(w)
            except ValueError:
                fehler.append(f"{k} ist kein gültiges Datum")
    return fehler


POSTFACH.fachlich = _postfach_fachlich


def postfach_daten(betreff: str, text: str, heute: date, massnahmen: list[str], regel) -> dict:
    """Eingabe für die KI – Text gekürzt, ohne Mailadressen/Telefonnummern (die Namen bleiben: um sie geht es)."""
    return {"heute": heute.isoformat(), "betreff": kk.sauber(betreff, 300), "text": kk.sauber(text, 4000),
            "massnahmen": [kk.sauber(m, 80) for m in massnahmen[:80]],
            "regel": {"art": regel.art, "name": regel.name, "tn_id": regel.tn_id,
                      "von": regel.von.isoformat() if regel.von else "", "bis": regel.bis.isoformat() if regel.bis else ""}}


def postfach_text(e) -> str:
    """Kurzbeschreibung eines Erkannt (mails.Erkannt) – für Titel und Regel-Text. Rein."""
    from belegung import mails

    teile = [f"{mails.ARTEN.get(e.art, e.art)}: {e.name or e.tn_id or 'Person unklar'}"]
    if e.von or e.bis:
        teile.append(f"{e.von:%d.%m.%Y}" if e.von else "?")
        teile[-1] += f" – {e.bis:%d.%m.%Y}" if e.bis else ""
    if e.massnahme:
        teile.append(e.massnahme)
    return " · ".join(teile)


# ---- 4.17: Hilfsmittel ------------------------------------------------------------------------------------------------

HM_ARTEN = ("abbruch", "verlaengerung", "rueckgabe", "sonstiges")
HM_WORTE = ("hilfsmittel", "rollator", "rollstuhl", "duschhocker", "toilettensitz", "gehhilfe", "pflegebett",
            "rückgabe", "zurückgeben", "zurueckgeben", "abholen")

HILFSMITTEL = kk.Aktion(
    name="hilfsmittel", bereich="hilfsmittel",
    aufgabe=("DATEN enthält eine Mail und die offenen Hilfsmittel-Ausgaben der betroffenen Person (je Eintrag: id, art, "
             "seit, bis). Ordne die Mail ein: art (abbruch = Maßnahme endet vorzeitig, verlaengerung = länger da, "
             "rueckgabe = Hilfsmittel wird zurückgegeben/abgeholt, sonstiges). In \"bezug\" die ids der Ausgaben, die "
             "betroffen sind (nur ids aus DATEN). In \"datum\" den genannten letzten Tag bzw. das neue Ende als "
             "JJJJ-MM-TT oder leer. In \"begruendung\" höchstens 2 Sätze. Nichts erfinden."),
    schema={"type": "object", "additionalProperties": False, "required": ["passt", "art", "bezug", "datum", "begruendung"],
            "properties": {"passt": {"type": "boolean"}, "art": {"type": "string", "enum": list(HM_ARTEN)},
                           "bezug": {"type": "array", "maxItems": 10, "items": {"type": "string", "maxLength": 8}},
                           "datum": {"type": "string", "maxLength": 10},
                           "begruendung": kk.text_feld(220, 2)}},
)


def _hm_fachlich(antwort: dict, daten: dict) -> list[str]:
    ids = {x["id"] for x in daten.get("ausgaben", [])}
    fehler = [f"Ausgabe {b} nicht in den Daten" for b in antwort.get("bezug", []) if b not in ids]
    d = str(antwort.get("datum") or "")
    if d:
        try:
            t = date.fromisoformat(d)
            heute = date.fromisoformat(daten.get("heute", d))
            if not heute - timedelta(days=180) <= t <= heute + timedelta(days=730):
                fehler.append("Datum unplausibel")
        except ValueError:
            fehler.append("datum ist kein Datum JJJJ-MM-TT")
    return fehler


HILFSMITTEL.fachlich = _hm_fachlich


def hm_betrifft(e, text: str) -> bool:
    """Lohnt ein Blick auf Hilfsmittel? Abbruch/Storno immer, sonst nur bei passenden Wörtern in der Mail. Rein."""
    t = (text or "").lower()
    return e.art in ("abbruch", "storno") or any(w in t for w in HM_WORTE)


def hm_daten(betreff: str, text: str, heute: date, ausgaben: list) -> tuple[dict, dict]:
    """Eingabe für die KI: kurze ids a1, a2 … → Ausgabe-ID. Rein."""
    zu, xs = {}, []
    for i, a in enumerate(ausgaben[:10], 1):
        zu[f"a{i}"] = a.id
        xs.append({"id": f"a{i}", "art": kk.sauber(a.art, 60), "seit": a.aus or "", "bis": a.bis or ""})
    return {"heute": heute.isoformat(), "betreff": kk.sauber(betreff, 300), "text": kk.sauber(text, 3000),
            "ausgaben": xs}, zu


def hm_regeltext(e, ausgaben: list) -> str:
    teile = ", ".join(f"{a.art}" + (f" (Rückgabe {a.bis[8:10]}.{a.bis[5:7]}.)" if a.bis else "") for a in ausgaben[:6])
    return (f"Laut Mail ({e.art}): {e.name or e.tn_id} hat {len(ausgaben)} offene Hilfsmittel – {teile}. "
            "Rückgabe prüfen (Programme → Hilfsmittel).")
