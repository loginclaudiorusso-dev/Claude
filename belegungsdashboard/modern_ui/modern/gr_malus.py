"""4.9: Malus der Gebäudereinigung – Katalog, Vorschlag, Prüfung/Freigabe durch Vorgesetzte, Auswertung.

**Jeder Malus wird von Vorgesetzten geprüft.** Ablauf:

    Reklamation abgelaufen (automatisch oder von Hand angelegt)  ─┐
    „Malus vorschlagen“ (Katalog-Eintrag + Begründung)            ─┤
                                                                   ▼
                     Malus  M-0001  · Status „zu prüfen“
                       ├─ freigeben  (Betrag ggf. anpassen – dann Begründung Pflicht)  → zählt in der Abrechnung
                       └─ verwerfen  (Begründung Pflicht)

* **Katalog** (Admin, Einstellungen): Code, Text, Kategorie, fester Betrag („fix“, €) oder Prozent der Raumkosten
  („prozent“, Basis wie bisher: je Reinigung/monatlich/jährlich). Die mitgelieferten Werte sind Richtwerte – was im
  Vertrag mit der Reinigungsfirma steht, geht vor.
* **Betrag** wird beim Vorschlag berechnet und mit der Berechnungsgrundlage festgehalten (spätere Änderungen an
  Katalog oder Stundensatz wirken nicht rückwirkend).
* **Vier-Augen-Prinzip** (Einstellung, Standard aus): Wer vorgeschlagen hat, darf nicht selbst freigeben.
* **Abrechnung:** Ein Malus zählt im Monat der Freigabe (``abrechnungsmonat``) – abgeschlossene Monate ändern sich
  nicht. Der Leistungsmonat steht dabei.
* **Alte Daten:** Reklamationen mit Malus aus der Zeit vor 4.9 werden einmalig als freigegebener Malus übernommen
  (Quelle „migriert“, Monat wie bisher) – die Abrechnung vergangener Monate bleibt gleich.

Gespeichert in ``importe/gr_vorgaenge.json`` (Liste ``malus``) bzw. ``importe/gr_einstellungen.json``
(``malus_katalog``, ``malus_vier_augen``, ``verwarnstufe``).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal

from . import gebaeudereinigung_kern as gr
from . import gr_zugriff as gz

STATUS = {"zu_pruefen": "zu prüfen", "freigegeben": "freigegeben", "verworfen": "verworfen"}
QUELLE = {"eskalation": "automatisch (Frist abgelaufen)", "hand": "von Hand", "migriert": "vor 4.9 (übernommen)"}
ARTEN = {"fix": "fester Betrag (€)", "prozent": "% der Raumkosten"}
STANDARD_KATALOG = [
    {"code": "FRIST", "text": "Frist überschritten / nicht nachgebessert", "kategorie": "Frist", "art": "prozent",
     "wert": "10", "aktiv": True},
    {"code": "HYG", "text": "Hygiene-Notfall nicht rechtzeitig behoben", "kategorie": "Hygiene", "art": "fix",
     "wert": "50.00", "aktiv": True},
    {"code": "SAN", "text": "Sanitär nicht oder unzureichend gereinigt", "kategorie": "Hygiene", "art": "fix",
     "wert": "25.00", "aktiv": True},
    {"code": "QUAL", "text": "Qualitätsmangel nicht behoben", "kategorie": "Qualität", "art": "prozent", "wert": "10",
     "aktiv": True},
    {"code": "UNT", "text": "Unterhaltsreinigung nicht nachgeholt", "kategorie": "Leistung", "art": "prozent",
     "wert": "10", "aktiv": True},
    {"code": "MAT", "text": "Verbrauchsmaterial nicht aufgefüllt", "kategorie": "Material", "art": "fix",
     "wert": "10.00", "aktiv": True},
]


# ---- Katalog ---------------------------------------------------------------------------------------------------------

def katalog(einst: dict | None = None) -> list[dict]:
    e = gr.einstellungen() if einst is None else einst
    k = e.get("malus_katalog")
    return [dict(x) for x in (k if isinstance(k, list) and k else STANDARD_KATALOG)]


def katalog_norm(eintraege: list[dict]) -> list[dict]:
    """Katalog prüfen: Code eindeutig, Text, Art fix/prozent, Wert ≥ 0 (Prozent ≤ 100). Rein."""
    erg, codes = [], set()
    for x in eintraege or []:
        code = "".join(str(x.get("code") or "").upper().split())
        text = " ".join(str(x.get("text") or "").split())
        if not code and not text:
            continue                                   # leere Zeile
        if not code or not text:
            raise ValueError("Jeder Katalog-Eintrag braucht Code und Text.")
        if code in codes:
            raise ValueError(f"Code „{code}“ steht doppelt im Katalog.")
        codes.add(code)
        art = x.get("art") if x.get("art") in ARTEN else None
        if art is None:
            raise ValueError(f"{code}: Art „fix“ oder „prozent“.")
        try:
            wert = gr.D(x.get("wert"))
        except Exception as exc:                       # noqa: BLE001
            raise ValueError(f"{code}: Wert ist keine Zahl.") from exc
        if wert < 0 or (art == "prozent" and wert > 100):
            raise ValueError(f"{code}: Wert 0 … {'100 %' if art == 'prozent' else 'beliebig €'}.")
        erg.append({"code": code, "text": text, "kategorie": " ".join(str(x.get("kategorie") or "Sonstiges").split()),
                    "art": art, "wert": str(gr.r2(wert)) if art == "fix" else str(wert.normalize()),
                    "aktiv": bool(x.get("aktiv", True))})
    if not erg:
        raise ValueError("Der Katalog braucht mindestens einen Eintrag.")
    return erg


def eintrag(code: str, einst: dict | None = None) -> dict:
    x = next((k for k in katalog(einst) if k["code"] == code), None)
    if x is None:
        raise ValueError(f"Katalog-Eintrag „{code}“ gibt es nicht.")
    return x


def berechnen(k: dict, raum: dict | None, einst: dict) -> tuple[str, dict]:
    """(Betrag, Berechnung) für einen Katalog-Eintrag – Prozent braucht einen Raum (sonst 0, Betrag bei Freigabe). Rein."""
    if k["art"] == "fix":
        return str(gr.r2(gr.D(k["wert"]))), {"art": "fix", "wert": k["wert"]}
    if not raum:
        return "0.00", {"art": "prozent", "wert": k["wert"], "hinweis": "ohne Raum – Betrag bei der Freigabe festlegen"}
    sn = gr.snapshot(raum, einst, k["wert"])
    return sn["malus_betrag"], {"art": "prozent", **sn}


def standard_code(r: dict) -> str:
    """Katalog-Code für den automatischen Vorschlag zu einer Reklamation. Rein."""
    if r.get("quelle") in ("frist", "abnahme"):
        return "HYG" if r.get("stufe") == "kritisch" else "FRIST"
    return {"mangel": "QUAL", "unterhalt": "UNT"}.get(r.get("art"), "FRIST")


# ---- Vorgänge ---------------------------------------------------------------------------------------------------------

def _monat(t) -> str:
    return f"{t:%Y-%m}" if t else ""


def neu(v: dict, *, standort: str, raum: str, code: str, begruendung: str, quelle: str, von: str, jetzt: datetime,
        einst: dict, rb: dict, reklamation: str = "", ticket: str = "", leistungsdatum: str = "") -> dict:
    """Malus-Vorschlag anlegen (Status „zu prüfen“). Ändert ``v``. Rein bis auf die Nummer."""
    k = eintrag(code, einst)
    raeume = {x["id"]: x for x in rb["raeume"]}
    betrag, berechnung = berechnen(k, raeume.get(raum), einst)
    v.setdefault("malus", [])
    v["zaehler"].setdefault("M", 0)
    m = {"id": gr._neue_nr(v, "M"), "standort": standort, "raum": raum, "reklamation": reklamation, "ticket": ticket,
         "code": k["code"], "text": k["text"], "kategorie": k["kategorie"], "begruendung": begruendung,
         "betrag": betrag, "berechnung": berechnung, "status": "zu_pruefen", "quelle": quelle,
         "vorgeschlagen_von": von, "vorgeschlagen_am": gr._iso(jetzt), "geprueft_von": "", "geprueft_am": "",
         "pruef_grund": "", "leistungsmonat": (leistungsdatum or gr._iso(jetzt))[:7], "abrechnungsmonat": "",
         "nachrichten": []}
    v["malus"].append(m)
    return m


def zu_reklamation(v: dict, r: dict, einst: dict, rb: dict, jetzt: datetime) -> dict | None:
    """Automatischer Vorschlag, wenn eine Reklamation abgelaufen ist – höchstens einer je Reklamation."""
    if any(m.get("reklamation") == r["id"] for m in v.get("malus", [])):
        return None
    try:
        code = standard_code(r)
        eintrag(code, einst)
    except ValueError:
        code = katalog(einst)[0]["code"]                # Katalog ohne den Standard-Code: erster Eintrag
    m = neu(v, standort=r["standort"], raum=r.get("raum", ""), code=code, quelle="eskalation", von=gr.SYSTEM,
            jetzt=jetzt, einst=einst, rb=rb, reklamation=r["id"], ticket=r.get("ticket", ""),
            leistungsdatum=r.get("leistungsdatum") or r.get("erstellt", ""),
            begruendung=f"{gr.REK_ART.get(r['art'], r['art'])}: Frist abgelaufen am "
                        f"{gr._zeit(r.get('nachfrist_ablauf') or r['frist_ablauf']):%d.%m.%Y %H:%M} – "
                        f"{r['beschreibung'][:120]}")
    r["nachrichten"].append({"zeit": gr._iso(jetzt), "von": gr.SYSTEM, "system": True,
                             "text": f"Malus-Vorschlag {m['id']} ({gr.eur(m['betrag'])}) – Prüfung durch Vorgesetzte"})
    return m


def migrieren(v: dict, jetzt: datetime) -> int:
    """Reklamationen mit Malus aus der Zeit vor 4.9 → freigegebener Malus (einmalig). Ändert ``v``."""
    v.setdefault("malus", [])
    bekannt = {m.get("reklamation") for m in v["malus"]}
    n = 0
    for r in v["reklamationen"]:
        if r["status"] == "malus" and r.get("malus_betrag") and r["id"] not in bekannt:
            v["zaehler"].setdefault("M", 0)
            am = r.get("malus_am") or gr._iso(jetzt)
            v["malus"].append({"id": gr._neue_nr(v, "M"), "standort": r["standort"], "raum": r.get("raum", ""),
                               "reklamation": r["id"], "ticket": r.get("ticket", ""), "code": "",
                               "text": "Malus nach Verwarnung (vor 4.9)", "kategorie": "Frist",
                               "begruendung": r["beschreibung"], "betrag": r["malus_betrag"],
                               "berechnung": r.get("snapshot") or {}, "status": "freigegeben", "quelle": "migriert",
                               "vorgeschlagen_von": gr.SYSTEM, "vorgeschlagen_am": am, "geprueft_von": gr.SYSTEM,
                               "geprueft_am": am, "pruef_grund": "automatisch nach Verwarnung (Regel bis 4.8)",
                               "leistungsmonat": (r.get("leistungsdatum") or r["erstellt"])[:7],
                               "abrechnungsmonat": am[:7], "nachrichten": []})
            n += 1
    return n


# ---- mit Speichern (Sperre) -----------------------------------------------------------------------------------------

@gz.braucht("nutzer", "Malus vorschlagen")
@gr._gesperrt
def vorschlagen(standort: str, raum: str, code: str, begruendung: str, reklamation: str = "", ticket: str = "",
                leistungsdatum: date | None = None, jetzt: datetime | None = None) -> str:
    """Malus von Hand vorschlagen (Katalog + Begründung Pflicht) – Status „zu prüfen“."""
    jetzt = jetzt or datetime.now()
    begruendung = " ".join((begruendung or "").split())
    if standort not in gr.STANDORTE:
        raise ValueError("Bitte einen Standort wählen.")
    gz.standort(standort)
    if len(begruendung) < 5:
        raise ValueError("Bitte den Malus begründen (was, wann, wo).")
    einst = gr.einstellungen()
    k = eintrag(code, einst)
    if not k.get("aktiv", True):
        raise ValueError(f"„{k['text']}“ ist im Katalog ausgeschaltet.")
    v = gr.vorgaenge()
    if reklamation:
        r = gr._finden(v["reklamationen"], reklamation)
        if r["standort"] != standort:
            raise ValueError("Reklamation passt nicht zum Standort.")
        if any(m.get("reklamation") == reklamation and m["status"] != "verworfen" for m in v["malus"]):
            raise ValueError(f"Zu {reklamation} gibt es schon einen Malus.")
        raum = raum or r.get("raum", "")
    m = neu(v, standort=standort, raum=raum, code=code, begruendung=begruendung, quelle="hand", von=gr._wer(),
            jetzt=jetzt, einst=einst, rb=gr.raumbuch(), reklamation=reklamation, ticket=ticket,
            leistungsdatum=(leistungsdatum.isoformat() if leistungsdatum else ""))
    gr._schreiben(gr.VORGAENGE, v)
    return f"Malus {m['id']} vorgeschlagen – wird von Vorgesetzten geprüft"


@gz.braucht("vorgesetzt", "Malus prüfen und freigeben")
@gr._gesperrt
def pruefen(mid: str, freigeben: bool, grund: str = "", betrag=None, jetzt: datetime | None = None) -> str:
    """Vorgesetzte: freigeben (Betrag ggf. anpassen – dann Grund Pflicht) oder verwerfen (Grund Pflicht)."""
    jetzt = jetzt or datetime.now()
    grund = " ".join((grund or "").split())
    v = gr.vorgaenge()
    m = gr._finden(v["malus"], mid)
    gz.standort(m["standort"])
    if m["status"] != "zu_pruefen":
        raise ValueError(f"{mid} ist schon {STATUS[m['status']]}.")
    wer = gr._wer()
    if gr.einstellungen().get("malus_vier_augen") and wer == m["vorgeschlagen_von"]:
        raise ValueError("Vier-Augen-Prinzip: Den eigenen Vorschlag muss jemand anderes prüfen.")
    if not freigeben:
        if len(grund) < 5:
            raise ValueError("Bitte begründen, warum der Malus verworfen wird.")
        m.update(status="verworfen", geprueft_von=wer, geprueft_am=gr._iso(jetzt), pruef_grund=grund)
        _verlauf(v, m, jetzt, wer, f"Malus {mid} verworfen: {grund}")
        gr._schreiben(gr.VORGAENGE, v)
        return f"{mid} verworfen"
    neu_betrag = m["betrag"] if betrag in (None, "") else gr._preis(betrag)
    if gr.D(neu_betrag) != gr.D(m["betrag"]) and len(grund) < 5:
        raise ValueError("Der Betrag wurde geändert – bitte begründen.")
    if gr.D(neu_betrag) <= 0:
        raise ValueError("Ein Malus braucht einen Betrag über 0 € – sonst bitte verwerfen.")
    if gr.D(neu_betrag) != gr.D(m["betrag"]):
        m["berechnung"] = {**(m.get("berechnung") or {}), "angepasst_von": m["betrag"]}
    m.update(status="freigegeben", betrag=neu_betrag, geprueft_von=wer, geprueft_am=gr._iso(jetzt), pruef_grund=grund,
             abrechnungsmonat=_monat(jetzt))
    r = next((r for r in v["reklamationen"] if r["id"] == m.get("reklamation")), None)
    if r is not None and r["status"] in gr.REK_AKTIV:
        r.update(status="malus", malus_am=gr._iso(jetzt), malus_betrag=neu_betrag)
    _verlauf(v, m, jetzt, wer, f"Malus {mid} freigegeben: {gr.eur(neu_betrag)}" + (f" – {grund}" if grund else ""))
    gr._schreiben(gr.VORGAENGE, v)
    return f"{mid} freigegeben – {gr.eur(neu_betrag)} in der Abrechnung {jetzt:%m/%Y}"


@gz.braucht("vorgesetzt", "Malus aufheben")
@gr._gesperrt
def aufheben(mid: str, grund: str, jetzt: datetime | None = None) -> str:
    """Freigegebenen Malus zurücknehmen – nur im laufenden Abrechnungsmonat, Grund Pflicht."""
    jetzt = jetzt or datetime.now()
    grund = " ".join((grund or "").split())
    if len(grund) < 5:
        raise ValueError("Bitte begründen, warum der Malus aufgehoben wird.")
    v = gr.vorgaenge()
    m = gr._finden(v["malus"], mid)
    gz.standort(m["standort"])
    if m["status"] != "freigegeben":
        raise ValueError(f"{mid} ist nicht freigegeben.")
    if m["abrechnungsmonat"] != _monat(jetzt):
        raise ValueError("Der Abrechnungsmonat ist abgeschlossen – bitte im laufenden Monat verrechnen.")
    wer = gr._wer()
    m.update(status="verworfen", pruef_grund=f"aufgehoben: {grund}", geprueft_von=wer, geprueft_am=gr._iso(jetzt),
             abrechnungsmonat="")
    r = next((r for r in v["reklamationen"] if r["id"] == m.get("reklamation")), None)
    if r is not None and r["status"] == "malus":
        r.update(status="abgelaufen", malus_am="", malus_betrag="")
    _verlauf(v, m, jetzt, wer, f"Malus {mid} aufgehoben: {grund}")
    gr._schreiben(gr.VORGAENGE, v)
    return f"{mid} aufgehoben"


def _verlauf(v: dict, m: dict, jetzt: datetime, wer: str, text: str) -> None:
    m["nachrichten"].append({"zeit": gr._iso(jetzt), "von": wer, "text": text, "system": True})
    r = next((r for r in v["reklamationen"] if r["id"] == m.get("reklamation")), None)
    if r is not None:
        r["nachrichten"].append({"zeit": gr._iso(jetzt), "von": wer, "text": text, "system": True})




# ---- Abrechnung und Auswertung (rein) ---------------------------------------------------------------------------------

def fuer_abrechnung(v: dict, monat: str, standorte) -> list[dict]:
    """Freigegebene Malus-Fälle des Abrechnungsmonats – als Zeilen wie bisher (id, standort, beschreibung,
    malus_betrag, malus_am); dazu alte Reklamationen mit Malus, die noch nicht übernommen wurden. Rein."""
    sts = set(standorte)
    erg = [{"id": m["id"], "standort": m["standort"], "raum": m.get("raum", ""), "malus_betrag": m["betrag"],
            "malus_am": m["geprueft_am"], "beschreibung": f"{m['text']} – {m['begruendung']}",
            "reklamation": m.get("reklamation", ""), "kategorie": m.get("kategorie", ""),
            "ticket": m.get("ticket", "")}
           for m in v.get("malus", []) if m["status"] == "freigegeben" and m["standort"] in sts
           and m.get("abrechnungsmonat") == monat]
    bekannt = {m.get("reklamation") for m in v.get("malus", []) if m.get("reklamation")}
    erg += [r for r in v["reklamationen"] if r["standort"] in sts and r["status"] == "malus" and r.get("malus_betrag")
            and r["id"] not in bekannt and (r.get("malus_am") or "")[:7] == monat]
    return erg


def _monate(von: str, bis: str) -> list[str]:
    j, m = (int(x) for x in von.split("-"))
    erg = []
    while f"{j}-{m:02d}" <= bis:
        erg.append(f"{j}-{m:02d}")
        j, m = (j + 1, 1) if m == 12 else (j, m + 1)
    return erg


def auswertung(von: str, bis: str, standorte=None, v: dict | None = None, rb: dict | None = None,
               einst: dict | None = None) -> dict:
    """Malus je Monat/Standort/Kategorie/Raumgruppe und Ticket-Kennzahlen (Fristquote, Reaktions- und
    Erledigungszeit in Kalenderstunden) für die Monate ``von`` … ``bis`` (JJJJ-MM)."""
    from . import gr_fristen as gf

    v, rb, einst = v or gr.vorgaenge(), rb or gr.raumbuch(), einst or gr.einstellungen()
    sts = list(standorte or gr.STANDORTE)
    monate = _monate(von, bis)
    raeume = {r["id"]: r for r in rb["raeume"]}
    rgs = rb.get("raumgruppen") or {}
    frei = [m for m in v.get("malus", []) if m["status"] == "freigegeben" and m["standort"] in sts
            and m.get("abrechnungsmonat") in monate]
    je_monat: dict = {(mo, st): Decimal(0) for mo in monate for st in sts}
    je_kat: dict = defaultdict(lambda: [0, Decimal(0)])
    je_rg: dict = defaultdict(lambda: [0, Decimal(0)])
    for m in frei:
        b = gr.D(m["betrag"])
        je_monat[(m["abrechnungsmonat"], m["standort"])] += b
        je_kat[m.get("kategorie") or "Sonstiges"][0] += 1
        je_kat[m.get("kategorie") or "Sonstiges"][1] += b
        rg = (raeume.get(m.get("raum")) or {}).get("raumgruppe") or ""
        rg_text = (rgs.get(rg) or {}).get("bezeichnung", rg) if rg else "ohne Raum"
        je_rg[rg_text][0] += 1
        je_rg[rg_text][1] += b
    fr, kal, land = gf.einstellungen(einst)
    tickets = [t for t in v["tickets"] if t["standort"] in sts and (t.get("erstellt") or "")[:7] in monate
               and t.get("frist_bis")]
    mit_frist_reklamation = {r.get("ticket") for r in v["reklamationen"] if r.get("quelle") == "frist"}
    reaktion, erledigung = [], []
    for t in tickets:
        k = kal[fr[t["dringlichkeit"]]["kalender"]]
        start = gr._zeit(t["erstellt"])
        frei_tage = gf.feiertage_um(start, land) if k["feiertage"] else set()
        if t.get("angenommen"):
            reaktion.append(gf.verstrichen(start, gr._zeit(t["angenommen"]), k, frei_tage))
        if t["status"] == "erledigt" and t.get("erledigt"):
            erledigung.append(gf.verstrichen(start, gr._zeit(t["erledigt"]), k, frei_tage))
    zu_pruefen = [m for m in v.get("malus", []) if m["status"] == "zu_pruefen" and m["standort"] in sts]
    return {"monate": monate, "standorte": sts,
            "je_monat": {f"{mo}|{st}": gr.r2(b) for (mo, st), b in je_monat.items()},
            "summe": gr.r2(sum((gr.D(m["betrag"]) for m in frei), Decimal(0))), "anzahl": len(frei),
            "je_kategorie": {k: (n, gr.r2(b)) for k, (n, b) in sorted(je_kat.items(), key=lambda x: -x[1][1])},
            "je_raumgruppe": {k: (n, gr.r2(b)) for k, (n, b) in sorted(je_rg.items(), key=lambda x: -x[1][1])},
            "verworfen": sum(1 for m in v.get("malus", []) if m["status"] == "verworfen" and m["standort"] in sts
                             and (m.get("geprueft_am") or "")[:7] in monate),
            "zu_pruefen": len(zu_pruefen), "zu_pruefen_betrag": gr.r2(sum((gr.D(m["betrag"]) for m in zu_pruefen),
                                                                         Decimal(0))),
            "tickets": len(tickets), "tickets_frist_ueberschritten": sum(1 for t in tickets
                                                                         if t["id"] in mit_frist_reklamation),
            "reaktion_h": round(sum(reaktion) / len(reaktion), 1) if reaktion else None,
            "erledigung_h": round(sum(erledigung) / len(erledigung), 1) if erledigung else None,
            "malus": sorted(frei, key=lambda m: m["geprueft_am"])}


def excel(pfad, aw: dict) -> None:
    """Auswertung als Excel: Übersicht, je Monat und Standort, Kategorien, Raumgruppen, Einzelfälle."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Übersicht"
    fett = Font(bold=True)
    ws.append([f"Gebäudereinigung – Malus-Auswertung {aw['monate'][0]} bis {aw['monate'][-1]}"])
    ws["A1"].font = fett
    for k, w in (("Malus freigegeben (Anzahl)", aw["anzahl"]), ("Malus freigegeben (€)", float(aw["summe"])),
                 ("verworfen", aw["verworfen"]), ("noch zu prüfen", aw["zu_pruefen"]),
                 ("Tickets mit Frist", aw["tickets"]), ("davon Frist überschritten", aw["tickets_frist_ueberschritten"]),
                 ("Ø Reaktion (Std. in Kalenderzeit)", aw["reaktion_h"] or ""),
                 ("Ø Erledigung (Std. in Kalenderzeit)", aw["erledigung_h"] or "")):
        ws.append([k, w])
    m = wb.create_sheet("Je Monat")
    m.append(["Monat", *[gr.STANDORTE[s] for s in aw["standorte"]]])
    for mo in aw["monate"]:
        m.append([mo, *[float(aw["je_monat"][f"{mo}|{s}"]) for s in aw["standorte"]]])
    for titel, daten in (("Kategorien", aw["je_kategorie"]), ("Raumgruppen", aw["je_raumgruppe"])):
        b = wb.create_sheet(titel)
        b.append([titel[:-1] if titel.endswith("n") else titel, "Anzahl", "€"])
        for k, (n, s) in daten.items():
            b.append([k, n, float(s)])
    e = wb.create_sheet("Einzelfälle")
    e.append(["Nr.", "Standort", "Kategorie", "Text", "Begründung", "€", "Leistungsmonat", "freigegeben am",
              "von", "Reklamation"])
    for x in aw["malus"]:
        e.append([x["id"], gr.STANDORTE.get(x["standort"], x["standort"]), x.get("kategorie", ""), x["text"],
                  x["begruendung"], float(gr.D(x["betrag"])), x.get("leistungsmonat", ""), x["geprueft_am"][:10],
                  x["geprueft_von"], x.get("reklamation", "")])
    for b in wb.worksheets:
        for c in b[1]:
            c.font = fett
        b.column_dimensions["A"].width = 34
    wb.save(pfad)


@gz.braucht("vorgesetzt", "Die Auswertung speichern")
def excel_speichern(von: str, bis: str, standorte=None) -> tuple[str, object]:
    from . import export_ziel

    aw = auswertung(von, bis, standorte)
    pfad = export_ziel.speichern(f"Malus_Auswertung_{von}_{bis}.xlsx", lambda p: excel(p, aw))
    return export_ziel.hinweis(pfad, pfad.name), pfad
