"""4.22: Gebäudereinigung ↔ Internat – die Seite der Gebäudereinigung.

* **Planleistungen** (vom Internat, ``plan_<Standort>.json``): Grundreinigungen nach Auszügen und Spülungen bei
  Leerstand. Hier werden sie als *erledigt* oder *entfallen* bestätigt (``vorgaenge.planleistungen``
  {Kennung: {status, am, wer, rolle}}) – nur bestätigte Leistungen rechnet das Internat ab.
* **Rückmeldung** (``rueckmeldung.json``, 5-Minuten-Takt und sofort nach einer Bestätigung): bestätigte
  Planleistungen, Turnus-Kosten je Monat und Gebäude (aus dem Raumbuch), erledigte Tickets (Sonderreinigung) mit
  Abnahme und Preis, Abzüge für nicht erbrachte Leistungen und **ausschließlich freigegebener Malus** (über
  ``gr_malus.fuer_abrechnung`` – Vorschläge, verworfene und aufgehobene Fälle kommen gar nicht in die Datei).
"""

from __future__ import annotations

from datetime import date, datetime

from . import gebaeudereinigung_kern as gr
from . import gr_zugriff as gz
from . import reinigung_austausch as ra


def _raum_text(rb_je: dict, rid: str) -> str:
    r = rb_je.get(rid)
    return f"{r.get('raum_nr', '')} {r.get('bezeichnung', '')}".strip() if r else (rid or "")


# ---- Planleistungen --------------------------------------------------------------------------------------------------

def planleistungen(standorte=None) -> tuple[list[dict], dict[str, ra.Gelesen]]:
    """(Planleistungen mit Bestätigung, {Standort: Gelesen}) – aus den Plan-Dateien des Internats."""
    sts = list(standorte or gr.STANDORTE)
    gelesen = {st: ra.lesen(ra.PLAN.format(st=st), ra.pruefen_plan) for st in sts}
    best = gr.vorgaenge().get("planleistungen") or {}
    erg = []
    for g in gelesen.values():
        for p in (g.daten or {}).get("posten", []):
            erg.append({**p, "bestaetigung": best.get(p["id"]) or {}})
    return sorted(erg, key=lambda p: (p["datum"], p["standort"], p.get("zimmer_kurz", ""))), gelesen


@gz.braucht("nutzer", "Planleistungen bestätigen")
@gr._gesperrt
def planleistung_setzen(ids: list[str], status: str, jetzt: datetime | None = None) -> str:
    """Erledigt / entfallen bestätigen – oder ("") zurücknehmen. Danach sofort die Rückmeldung schreiben."""
    if status not in ("", *ra.PLAN_STATUS):
        raise ValueError("Unbekannter Status.")
    if not ids:
        raise ValueError("Keine Planleistung gewählt.")
    jetzt = jetzt or datetime.now()
    v = gr.vorgaenge()
    pl = v["planleistungen"]
    for i in ids:
        if status:
            pl[i] = {"status": status, "am": gr._iso(jetzt), "wer": gr._wer(), "rolle": gz.ROLLEN.get(gz.rolle() or "",
                                                                                                    "")}
        else:
            pl.pop(i, None)
    gr._schreiben(gr.VORGAENGE, v)
    try:
        rueckmeldung_ablegen(jetzt)
    except Exception:                                  # noqa: BLE001 – der Takt holt es nach
        pass
    n = len(ids)
    return (f"{n} Planleistung{'en' if n != 1 else ''} " + (f"als {ra.PLAN_STATUS[status]} bestätigt" if status
                                                            else "zurückgenommen"))


# ---- Rückmeldung -----------------------------------------------------------------------------------------------------

def rueckmeldung_bauen(v: dict, rb: dict, einst: dict, heute: date, jetzt: datetime | None = None,
                       zimmer_rg=None, staende: list[dict] | None = None) -> dict:
    """Die Rückmeldung an das Internat (Schema :data:`reinigung_austausch.RUECK_SCHEMA`). ``zimmer_rg``: Menge oder
    Funktion(Raumgruppen) → Menge; ``staende`` (4.28): frühere Stände des Raumbuchs. Rein."""
    from . import gr_malus

    monate = ra.monate_zurueck(heute)
    rb_je = {r["id"]: r for r in rb["raeume"]}
    erledigt = [{"posten_id": k, "status": x["status"], "am": x.get("am", ""), "rolle": x.get("rolle", "")}
                for k, x in sorted((v.get("planleistungen") or {}).items()) if x.get("status") in ra.PLAN_STATUS]
    turnus: dict = {}
    for mon in monate:
        je: dict = {}
        rb_m, einst_m = gr.turnus_stand(mon, staende or [], rb, einst)
        zrg = (zimmer_rg(rb_m["raumgruppen"]) if callable(zimmer_rg) else zimmer_rg) or set()
        for st in gr.STANDORTE:
            alle = [r for r in rb_m["raeume"] if r["standort"] == st and r.get("status", "aktiv") == "aktiv"]
            rs = [r for r in alle if r.get("raumgruppe") not in zrg]   # 4.25: ohne Zimmer
            if not alle:
                continue
            ohne: dict[str, int] = {}
            for r in alle:
                if r.get("raumgruppe") in zrg:
                    ohne[r.get("gebaeude") or "–"] = ohne.get(r.get("gebaeude") or "–", 0) + 1
            geb = gr.kostenermittlung(rs, einst_m, "gebaeude")
            je[st] = {"betrag": str(gr.r2(sum((g["kosten"] for g in geb), gr.D(0)))), "raeume": len(rs),
                      "ohne_zimmer": len(alle) - len(rs),
                      "gebaeude": [{"name": g["name"], "raeume": g["raeume"], "betrag": str(gr.r2(g["kosten"])),
                                    "ohne_zimmer": ohne.get(g["name"], 0)} for g in geb]}
        if je:
            turnus[mon] = je
    erster = monate[0]
    sonder = [{"id": t["id"], "standort": t["standort"], "raum": t.get("raum", ""),
               "raum_text": _raum_text(rb_je, t.get("raum", "")), "kategorie": t.get("kategorie", ""),
               "beschreibung": t.get("beschreibung", "")[:200], "erledigt": t.get("erledigt", ""),
               "abnahme": t.get("abnahme", ""), "abnahme_am": t.get("abnahme_am", ""), "preis": t.get("preis") or ""}
              for t in v["tickets"] if t["status"] == "erledigt" and (t.get("erledigt") or "")[:7] >= erster]
    # 5.0: noch nicht erledigte Sonderaufträge – für die exakte Anzahl der beauftragten Reinigungen
    sonder_offen = [{"id": t["id"], "standort": t["standort"], "raum_text": _raum_text(rb_je, t.get("raum", "")),
                     "kategorie": t.get("kategorie", ""), "beschreibung": t.get("beschreibung", "")[:200],
                     "angelegt": t.get("erstellt", ""), "storniert": t["status"] == "storniert"}
                    for t in v["tickets"] if t["status"] != "erledigt" and (t.get("erstellt") or "")[:7] >= erster]
    tk = {t["id"]: t for t in v["tickets"]}
    abzuege = [{"id": r["id"], "standort": r["standort"], "raum": r.get("raum", ""),
                "raum_text": _raum_text(rb_je, r.get("raum", "")), "leistungsdatum": r.get("leistungsdatum", ""),
                "betrag": r["abzug"], "ticket": r.get("ticket", ""), "beschreibung": r.get("beschreibung", "")[:200]}
               for r in v["reklamationen"] if r["art"] != "mangel" and r.get("abzug")
               and r["status"] not in ("erfuellt", "storniert") and (r.get("leistungsdatum") or "")[:7] >= erster
               and (r["art"] != "ticket" or tk.get(r.get("ticket"), {}).get("status") == "erledigt")]
    entfallen = [{"id": r["id"], "standort": r["standort"], "am": (r.get("erledigt_am") or "")[:10],     # 4.28.1
                  "grund": "nachgeholt" if r["status"] == "erfuellt" else "storniert"}
                 for r in v["reklamationen"] if r["art"] != "mangel" and r.get("abzug")
                 and r["status"] in ("erfuellt", "storniert")]
    malus = []
    for mon in monate:
        for m in gr_malus.fuer_abrechnung(v, mon, list(gr.STANDORTE)):
            malus.append({"id": m["id"], "standort": m["standort"], "raum": m.get("raum", ""),
                          "raum_text": _raum_text(rb_je, m.get("raum", "")), "betrag": str(m["malus_betrag"]),
                          "freigegeben_am": m.get("malus_am", ""), "abrechnungsmonat": mon,
                          "reklamation": m.get("reklamation", "") if m["id"] != m.get("reklamation") else "",
                          "ticket": m.get("ticket", ""), "text": m.get("beschreibung", "")[:200],
                          "status": "freigegeben", "rolle": "Vorgesetzte/r"})
    return {"schema": ra.RUECK_SCHEMA, "quelle": "Gebäudereinigung", "erzeugt": ra.jetzt_iso(jetzt),
            "monate": monate, "erledigt": erledigt, "turnus": turnus, "sonder": sonder, "sonder_offen": sonder_offen,
            "abzuege": abzuege,
            "abzuege_entfallen": entfallen, "malus": malus}


def rueckmeldung_ablegen(jetzt: datetime | None = None) -> str:
    """Takt (5 Minuten) und nach jeder Bestätigung: Rückmeldung in den Austauschordner. Prüft vor dem Schreiben."""
    jetzt = jetzt or datetime.now()
    from . import reinigungskosten_kern as rk

    rb = gr.raumbuch()
    sz = rk.saetze()
    d = rueckmeldung_bauen(gr.vorgaenge(), rb, gr.einstellungen(), jetzt.date(), jetzt,
                           lambda rgs: rk.zimmer_raumgruppen(rgs, sz), gr.raumbuch_staende())
    fehler = ra.pruefen_rueck(d)
    if fehler:
        raise ValueError(f"Rückmeldung nicht geschrieben: {fehler}")
    ra.schreiben(ra.RUECK, d)
    return f"Rückmeldung an das Internat geschrieben ({len(d['erledigt'])} bestätigt, {len(d['malus'])} Malus)"
