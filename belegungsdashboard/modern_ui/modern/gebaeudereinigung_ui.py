"""1.95: Programm „Gebäudereinigung“ (über *Programme* oben rechts) – Start, Raumbuch, Tickets, Reklamationen,
Abrechnung, Einstellungen. Daten und Regeln: ``gebaeudereinigung_kern``."""

from __future__ import annotations

from datetime import date, datetime, time

from nicegui import run, ui

from . import gebaeudereinigung_kern as gr
from . import gr_fristen as gf
from . import gr_malus as gm
from . import gr_rueckmeldung as grm
from . import gr_zugriff as gz
from .ui_bausteine import attr, kennzahlen, knopf, leer

ANSICHTEN = {"start": "Start", "raumbuch": "Raumbuch", "tickets": "Tickets", "reklamationen": "Reklamationen",
             "malus": "Malus", "kosten": "Kostenermittlung", "abrechnung": "Abrechnung", "auswertung": "Auswertung",
             "einstellungen": "Einstellungen"}
M_FARBE = {"zu_pruefen": "warn", "freigegeben": "krit", "verworfen": ""}
PROP = 'dense outlined dark options-dense popup-content-class="m-popup"'
SEITE = 100
T_FARBE = {"offen": "warn", "in_bearbeitung": "blau", "reklamiert": "krit", "erledigt": "ok", "storniert": ""}
R_FARBE = {"offen": "warn", "verwarnt": "krit", "malus": "krit", "erfuellt": "ok", "abgelaufen": "krit", "storniert": ""}
D_FARBE = {"niedrig": "", "mittel": "", "hoch": "warn", "kritisch": "krit"}


def _erlaubt() -> list[str]:
    """Standorte des angemeldeten Kontos (ohne Konten: alle)."""
    try:
        from . import benutzer_kern as bk

        if bk.aktuell() is not None:
            return [s for s in gr.STANDORTE if s in bk.erlaubte_standorte()]
    except Exception:                                     # noqa: BLE001
        pass
    return list(gr.STANDORTE)


def _sts(a) -> list[str]:
    e = _erlaubt()
    w = getattr(a, "gr_standort", "")
    return [w] if w in e else e


def _zeit(s: str) -> str:
    t = gr._zeit(s)
    return f"{t:%d.%m.%Y %H:%M}" if t else "–"


def _tag(s: str) -> str:
    try:
        return f"{date.fromisoformat(s[:10]):%d.%m.%Y}" if s else "–"
    except ValueError:
        return "–"


def _datum(wert) -> date | None:
    try:
        return date.fromisoformat(str(wert)) if wert else None
    except ValueError:
        return None


def _raum_text(r: dict | None) -> str:
    return f"{r['raum_nr']} – {r['bezeichnung']} ({r['gebaeude']})" if r else "ohne Raum"


# ---- Seite ----------------------------------------------------------------------------------------------------------

def daten(a) -> None:
    with gz.als(gz.SYSTEM):
        gr.eskalieren()                                  # Fristen prüfen (statt eines Hintergrunddienstes)
    # 4.10: nur, was die Rolle sehen darf (Standorte, Beträge)
    rb, v, e = gz.raumbuch_sicht(gr.raumbuch()), gz.sicht(gr.vorgaenge()), gz.einstellungen_sicht(gr.einstellungen())
    a.daten = {"rb": rb, "v": v, "e": e, "raeume": {r["id"]: r for r in rb["raeume"]}}
    if a.ansicht_von("gebaeudereinigung", "start") == "abrechnung" and gz.hat("vorgesetzt"):   # 4.22
        from . import gr_austausch
        from . import reinigungskosten_kern as rk

        try:
            gr_austausch.rueckmeldung_ablegen()                    # frisch – dieselbe Rechnung wie im Internat
        except Exception:                                          # noqa: BLE001 – dann der letzte Stand
            pass
        m = getattr(a, "gr_monat", None) or f"{a.heute:%Y-%m}"
        a.daten["auf"] = rk.aufstellung(m, _sts(a), a.heute)


def zeichnen(a) -> None:
    ansicht = a.ansicht_von("gebaeudereinigung", "start")
    if gz.rolle() is None:                               # 4.10: ohne Rolle kein Zugriff
        with a.inhalt, ui.element("div").style("padding:16px"):
            leer("Für die Gebäudereinigung fehlt eine Rolle (Nutzer, Vorgesetzte/r oder Admin) – bitte den "
                 "Administrator fragen.")
        return
    if not gz.ansicht_erlaubt(ansicht):
        with a.inhalt, ui.element("div").style("padding:16px"):
            leer(f"„{ANSICHTEN.get(ansicht, ansicht)}“ sehen nur "
                 f"{gz.ROLLEN[gz.ANSICHT_ROLLE.get(ansicht, 'admin')]} und höher.")
        return
    erlaubt = _erlaubt()
    # 1.96: Knöpfe direkt über dem Inhalt (keine zusätzliche Registerkarte) – wie ein eigenes Programm
    with a.inhalt, ui.element("div").classes("m-paktionen").style("padding:10px 16px 0;align-items:center"):
        if len(erlaubt) > 1 and ansicht != "einstellungen":
            st = ui.select({"": "alle Standorte", **{s: gr.STANDORTE[s] for s in erlaubt}},
                           value=getattr(a, "gr_standort", "") or "", label="Standort").classes("m-feld").props(
                PROP).style("flex:0 0 220px;max-width:220px")

            async def stw(e):
                a.gr_standort = e.value or ""
                await a.laden(voll=False)
            st.on_value_change(stw)
        if ansicht in ("tickets", "start"):
            knopf("Neues Ticket", lambda: ticket_neu(a), "primaer", "add")
        if ansicht == "tickets":                                                                 # 4.22
            from . import gr_austausch_ui

            knopf("Planleistungen Internat", lambda: gr_austausch_ui.panel(a, _sts(a)), "", "fact_check",
                  "Grundreinigungen und Spülungen aus der Belegung des Internats bestätigen")
        if ansicht in ("reklamationen", "start"):
            knopf("Neue Reklamation", lambda: reklamation_neu(a), "primaer" if ansicht != "start" else "", "report")
        if ansicht == "malus":                                                                   # 4.9
            knopf("Malus vorschlagen", lambda: malus_neu(a), "primaer", "add")
        if ansicht == "auswertung":
            knopf("Als Excel", lambda: _auswertung_excel(a), "", "download")
        elif ansicht == "raumbuch" or (ansicht == "start" and not a.daten["rb"]["raeume"]):
            from .seite_daten import _hochladen

            _hochladen(a, "Raumbuch einlesen (Kalkulationsmappe)", ".xlsx,.xlsm", lambda f: _import(a, f), False,
                       "primaer")
    with a.inhalt, ui.element("div").style("padding:8px 16px 24px"):
        {"start": _start, "raumbuch": _raumbuch, "tickets": _tickets, "reklamationen": _reklamationen,
         "kosten": _kostenermittlung, "abrechnung": _abrechnung, "einstellungen": _einstellungen,
         "malus": _malus, "auswertung": _auswertung}.get(ansicht, _start)(a)


async def _import(a, dateien) -> None:
    if not dateien:
        return
    pfad = str(dateien[0][0])

    async def einlesen(ab: str) -> bool:
        a.toast("Kalkulationsmappe wird eingelesen …", rueck=False)
        return await a.aendern_leicht(gr.raumbuch_importieren, pfad, None, ab)
    if not a.daten["rb"]["raeume"]:                      # erstes Raumbuch: nichts aufzuheben
        await einlesen(gr.BERICHTIGEN)
        return

    def bauen():                                         # 4.28: ab wann gelten die neuen Turnus-Kosten?
        ui.label(f"Datei: {dateien[0][1]}").classes("m-name").style("word-break:break-word")
        n = a.heute.year * 12 + a.heute.month - 1
        wahl = {f"{x // 12}-{x % 12 + 1:02d}": f"ab {x % 12 + 1:02d}/{x // 12}" for x in range(n - 12, n + 13)}
        wahl[gr.BERICHTIGEN] = "Berichtigung – auch für zurückliegende offene Monate"
        ab = ui.select(wahl, value=f"{a.heute:%Y-%m}", label="Neue Turnus-Kosten gelten").classes("m-feld").props(PROP)
        ui.label("Für die Monate davor rechnet das Programm mit dem bisherigen Raumbuch. Abgeschlossene Monate ändern "
                 "sich nie. Raumliste, Tickets und neue Abzüge nutzen sofort das neue Raumbuch.").classes(
            "m-zweite").style("white-space:normal")

        async def los():
            if await einlesen(ab.value):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Einlesen", los, "primaer", "upload")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Raumbuch einlesen", bauen)


def _raumbuch_staende(a, einst: dict) -> None:
    """4.28: frühere Stände der Turnus-Kosten – mit denen zurückliegende Monate gerechnet werden."""
    staende = gr.raumbuch_staende()
    if not staende:
        return
    ui.label("Frühere Stände (für zurückliegende Monate)").classes("m-abschnitt")
    letzter = staende[-1]["ab"]
    if letzter > f"{a.heute:%Y-%m}":
        ui.label(f"Das heutige Raumbuch zählt für die Turnus-Kosten erst ab {letzter[5:7]}/{letzter[:4]}.").classes(
            "m-warn-text")
    vor = ""
    for x in staende:
        ab = x["ab"]
        von = f"von {vor[5:7]}/{vor[:4]} " if vor else ""
        with ui.element("div").classes("m-paktionen m-gr-stand").style("align-items:center"):
            ui.label(f"{von}bis vor {ab[5:7]}/{ab[:4]}: {gr.eur(gr.stand_kosten(x, _sts(a), einst))} je Monat "
                     "(mit Zimmern)").classes("m-name")
            if gz.hat("admin"):
                knopf("Löschen", lambda ab=ab: a.aendern_leicht(gr.raumbuch_stand_loeschen, ab), "leise", "delete",
                      "Berichtigung: Die Monate davor rechnen dann mit dem Stand danach")
        vor = ab


def _start(a) -> None:
    sts = _sts(a)
    k = gr.kennzahlen(sts, v=a.daten["v"])
    kennzahlen([("tickets", k["tickets_offen"], "Tickets offen", "blau"),
                ("kritisch", k["tickets_kritisch"], "davon hoch/kritisch", "warn" if k["tickets_kritisch"] else "neutral"),
                ("tfrist", k["frist_bald"], "Ticket-Frist in 24 h", "warn" if k["frist_bald"] else "neutral"),   # 4.8
                ("reaktion", k["reaktion_ueberfaellig"], "nicht angenommen",
                 "warn" if k["reaktion_ueberfaellig"] else "neutral"),
                ("abnahme", k["abnahme_offen"], "Abnahme offen", "akzent" if k["abnahme_offen"] else "neutral"),
                ("rek", k["rek_offen"], "Reklamationen offen", "warn" if k["rek_offen"] else "neutral"),
                ("abgelaufen", k["rek_abgelaufen"] + k["rek_verwarnt"], "abgelaufen/verwarnt",
                 "krit" if k["rek_abgelaufen"] + k["rek_verwarnt"] else "neutral"),
                ("mzp", k["malus_zu_pruefen"], "Malus zu prüfen", "krit" if k["malus_zu_pruefen"] else "neutral"),
                ("rmp", k["rm_zu_pruefen"], "Rückmeldungen zu prüfen",                                   # 4.11
                 "warn" if k["rm_zu_pruefen"] else "neutral")],
               bei_klick=lambda x: a.oeffnen("gebaeudereinigung", ansicht="tickets" if x in (
                   "tickets", "kritisch", "tfrist", "reaktion", "abnahme") else "malus" if x == "mzp" else "reklamationen")
               if x != "rmp" else rm_pruefen_panel(a))
    if not a.daten["rb"]["raeume"]:
        with ui.element("div").classes("m-plan-u"):
            ui.label("Noch kein Raumbuch").classes("m-name")
            ui.label("Oben „Raumbuch einlesen (Kalkulationsmappe)“ anklicken und die Excel-Kalkulationsmappe wählen "
                     "(Blätter „<Gebäude> R“ und „Raumgruppen_Bezeichnungen“). Danach lassen sich Tickets und "
                     "Reklamationen je Raum anlegen und die Kosten rechnen.").classes("m-zweite").style("white-space:normal")
    with ui.element("div").classes("m-zweispaltig").style("align-items:start;gap:24px"):
        with ui.element("div"):
            ui.label("Reklamationen – nächste Fristen").classes("m-abschnitt")
            rs = sorted((r for r in a.daten["v"]["reklamationen"] if r["standort"] in sts
                         and r["status"] in ("offen", "verwarnt", "abgelaufen")),
                        key=lambda r: r["nachfrist_ablauf"] or r["frist_ablauf"])[:12]
            if not rs:
                leer("Keine offenen Reklamationen.")
            for r in rs:
                _rek_zeile(a, r)
        with ui.element("div"):
            ui.label("Offene Tickets").classes("m-abschnitt")
            ts = [t for t in a.daten["v"]["tickets"] if t["standort"] in sts and (
                t["status"] in gr.TICKET_AKTIV or (t["status"] == "erledigt" and not t.get("abnahme")
                                                    and not t["archiviert"]))]
            ts.sort(key=lambda t: (t["status"] == "erledigt", t.get("frist_bis") or "9999", t["erstellt"]))   # 4.8
            if not ts:
                leer("Keine offenen Tickets.")
            for t in ts[:12]:
                _ticket_zeile(a, t)


def _rek_zeile(a, r: dict) -> None:
    raum = a.daten["raeume"].get(r["raum"])
    frist = r["nachfrist_ablauf"] if r["status"] == "verwarnt" else r["frist_ablauf"]
    with ui.element("div").classes("m-mzeile m-klickbar").style("grid-template-columns:1fr auto") as z:
        with ui.element("div"):
            ui.label(f"{r['id']} · {gr.REK_ART[r['art']]} · {_raum_text(raum)}").classes("m-name")
            ui.label(f"{gr.STANDORTE[r['standort']]} · {r['beschreibung'][:90]}").classes("m-zweite")
        with ui.element("div").style("text-align:right"):
            ui.label(gr.REK_STATUS[r["status"]]).classes(f"m-pille {R_FARBE.get(r['status'], '')}")
            if r["status"] in ("offen", "verwarnt"):
                ui.label(("Nachfrist " if r["status"] == "verwarnt" else "Frist ") + _zeit(frist)).classes("m-zweite")
    z.on("click", lambda r=r: reklamation_detail(a, r["id"]))


def frist_text(t: dict, jetzt: datetime | None = None) -> tuple[str, bool]:
    """4.8: „fällig Di 16.12. 14:00“ / „überfällig seit …“ und ob überfällig."""
    jetzt = jetzt or datetime.now()
    if t["status"] == "erledigt":
        return ("Abnahme offen" if not t.get("abnahme") else f"Abnahme: {gr.ABNAHME[t['abnahme']]}"), False
    f = gr._zeit(t.get("frist_bis", ""))
    if f is None or t["status"] not in gr.TICKET_AKTIV:
        return "", False
    wt = gf.WOCHENTAGE[f.weekday()]
    return (f"überfällig seit {wt} {f:%d.%m. %H:%M}", True) if f <= jetzt else (f"fällig {wt} {f:%d.%m. %H:%M}", False)


def _ticket_zeile(a, t: dict) -> None:
    raum = a.daten["raeume"].get(t["raum"])
    ft, ueber = frist_text(t)
    with ui.element("div").classes("m-mzeile m-klickbar").style("grid-template-columns:1fr auto") as z:
        with ui.element("div"):
            ui.label(f"{t['id']} · {t['beschreibung'][:80]}").classes("m-name")
            ui.label(f"{gr.STANDORTE[t['standort']]} · {_raum_text(raum) if raum else 'ohne Raum'} · "
                     f"{_zeit(t['erstellt'])}").classes("m-zweite")
            if ft:
                ui.label(ft).classes("m-zweite" + (" m-warn" if ueber else ""))
        with ui.element("div").style("text-align:right"):
            ui.label(gr.TICKET_STATUS[t["status"]]).classes(f"m-pille {T_FARBE.get(t['status'], '')}")
            ui.label(gf.STUFEN[t["dringlichkeit"]]).classes(f"m-pille {D_FARBE.get(t['dringlichkeit'], '')}")
            if t.get("kategorie"):                                                        # 4.18
                from . import gr_ki

                ui.label(gr_ki.KATEGORIEN.get(t["kategorie"], t["kategorie"])).classes("m-pille")
    z.on("click", lambda t=t: ticket_detail(a, t["id"]))


# ---- Raumbuch -------------------------------------------------------------------------------------------------------

def _raumbuch(a) -> None:
    rb, e = a.daten["rb"], a.daten["e"]
    sts = _sts(a)
    alle = [r for r in rb["raeume"] if r["standort"] in sts]
    f = getattr(a, "gr_rfilter", {"rg": "", "geb": "", "status": "", "text": "", "seite": 1})
    if not rb["raeume"]:
        leer("Noch kein Raumbuch eingelesen – oben „Raumbuch einlesen (Kalkulationsmappe)“ anklicken.")
        return
    if rb.get("importiert"):
        ui.label(f"Eingelesen am {_tag(rb['importiert'])} · {len(rb['raeume'])} Räume insgesamt").classes("m-zweite")
    gebs = sorted({r["gebaeude"] for r in alle}, key=gr.nat)
    rgs = sorted({r["raumgruppe"] for r in alle}, key=gr.nat)
    with ui.element("div").style("display:grid;grid-template-columns:repeat(4,minmax(160px,240px));gap:10px;"
                                 "margin:8px 0"):
        geb = ui.select({"": "alle Gebäude", **{g: g for g in gebs}}, value=f["geb"] if f["geb"] in gebs else "",
                        label="Gebäude", with_input=True).classes("m-feld").props(PROP)
        rg = ui.select({"": "alle Raumgruppen", **{c: f"{c} – {rb['raumgruppen'].get(c, {}).get('bezeichnung', c)}"
                                                   for c in rgs}}, value=f["rg"] if f["rg"] in rgs else "",
                       label="Raumgruppe", with_input=True).classes("m-feld").props(PROP)
        sta = ui.select({"": "alle Status", **gr.RAUM_STATUS}, value=f["status"], label="Status").classes("m-feld").props(PROP)
        such = ui.input("Raum-Nr. oder Bezeichnung", value=f["text"]).classes("m-feld").props(
            "dense outlined dark clearable debounce=300")

    def neu(seite=1):
        a.gr_rfilter = {"rg": rg.value or "", "geb": geb.value or "", "status": sta.value or "",
                        "text": such.value or "", "seite": seite}
        liste.refresh()
    for el in (geb, rg, sta, such):
        el.on_value_change(lambda _e: neu())

    @ui.refreshable
    def liste():
        ff = getattr(a, "gr_rfilter", f)
        rs = gr.raeume_filtern(alle, None, ff["rg"], ff["status"], ff["geb"], ff["text"])
        seiten = max(1, -(-len(rs) // SEITE))
        s = min(max(1, ff.get("seite", 1)), seiten)
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.label(f"{len(rs)} Räume" + (f" · Seite {s} von {seiten}" if seiten > 1 else "")).classes("m-zweite")
            if seiten > 1:
                knopf("", lambda: neu(s - 1), "leise", "chevron_left", "Vorige Seite")
                knopf("", lambda: neu(s + 1), "leise", "chevron_right", "Nächste Seite")
            if ff["rg"] and rs and gz.hat("admin"):
                knopf(f"Turnus für alle {len(rs)} setzen", lambda: turnus_panel(a, [r["id"] for r in rs],
                                                                                 f"Raumgruppe {ff['rg']}"), "", "event_repeat")
        sp = "80px minmax(160px,1.4fr) minmax(120px,1fr) 60px 80px minmax(150px,1.2fr) 70px 110px 120px"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Raum", "Bezeichnung", "Gebäude", "RG", "Fläche", "Turnus", "Tage/J.", "€ / Monat", "Status"):
                ui.label(t)
        for r in rs[(s - 1) * SEITE: s * SEITE]:
            with ui.element("div").classes("m-raster m-zeile m-klickbar").style(f"grid-template-columns:{sp}") as z:
                ui.label(r["raum_nr"]).classes("m-mono")
                ui.label(r["bezeichnung"]).classes("m-name")
                ui.label(r["gebaeude"]).classes("m-zweite")
                ui.label(r["raumgruppe"]).classes("m-mono")
                ui.label(f"{r['flaeche']:.2f}".replace(".", ",")).classes("m-mono")
                attr(ui.label(r["intervall"]).classes("m-zweite"), title=r["intervall"])
                ui.label(str(r.get("tage_jahr") or 0)).classes("m-mono")
                ui.label(gr.eur(gr.raum_kosten_monat(r, e))).classes("m-mono")
                stt = r.get("status", "aktiv")
                ui.label(gr.RAUM_STATUS[stt] + (f" bis {_tag(r['inaktiv_bis'])}" if r.get("inaktiv_bis") else "")).classes(
                    "m-pille " + ("ok" if stt == "aktiv" else "warn"))
            z.on("click", lambda r=r: raum_panel(a, r))
    liste()


def raum_panel(a, r: dict) -> None:
    e = a.daten["e"]

    def bauen():
        ui.label(f"{r['raum_nr']} – {r['bezeichnung']}").classes("m-titel")
        ui.label(f"{r['gebaeude']} · {gr.STANDORTE[r['standort']]} · Etage {r.get('etage') or '–'} · "
                 f"Raumgruppe {r['raumgruppe']}").classes("m-zweite")
        lkz = gr.lkz_von(r)
        for k, w in (("Fläche", f"{r['flaeche']:.2f} m²".replace(".", ",")), ("Bodenbelag", r.get("bodenbelag") or "–"),
                     ("Turnus", r["intervall"]), ("Reinigungstage/Jahr", str(r.get("tage_jahr") or 0)),
                     ("LKZ", f"{lkz} m²/h" + (" (Müll)" if r.get("nur_muell") else "") if lkz else "–"),
                     ("Stundensatz", gr.eur(gr.svs_von(r, e)) + "/h"),
                     ("Kosten je Reinigung", gr.eur(gr.kosten_pro_reinigung(r["flaeche"], lkz, gr.svs_von(r, e)))),
                     ("Kosten je Monat", gr.eur(gr.raum_kosten_monat(r, e)))):
            with ui.element("div").classes("m-raster").style("grid-template-columns:170px 1fr"):
                ui.label(k).classes("m-zweite")
                ui.label(w)
        ui.label("Status").classes("m-abschnitt")
        st = ui.radio(gr.RAUM_STATUS, value=r.get("status", "aktiv")).props("dense inline")
        bis = ui.input("vorübergehend inaktiv bis", value=r.get("inaktiv_bis") or "").classes("m-feld").props(
            "dense outlined dark type=date")
        bis.bind_visibility_from(st, "value", value="temp_inaktiv")

        async def speichern():
            if await a.aendern_leicht(gr.raum_status, r["id"], st.value, _datum(bis.value)):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            if gz.hat("admin"):                                                           # 4.10
                knopf("Status speichern", speichern, "primaer", "save")
                knopf("Turnus ändern", lambda: turnus_panel(a, [r["id"]], f"Raum {r['raum_nr']}", r), "",
                      "event_repeat")
            knopf("Reklamation", lambda: reklamation_neu(a, r["standort"], r["id"]), "", "report")
            knopf("Ticket", lambda: ticket_neu(a, r["standort"], r["id"]), "", "add_task")

    a.panel(f"Raum {r['raum_nr']}", bauen)


def turnus_panel(a, ids: list[str], titel: str, r: dict | None = None) -> None:
    def bauen():
        ui.label(f"{titel}: {len(ids)} Raum/Räume. Ein hier gepflegter Turnus bleibt beim erneuten Einlesen der "
                 "Kalkulationsmappe erhalten.").classes("m-ptext")
        modus = ui.toggle({"woechentlich": "wöchentlich", "sonstige": "anderer Turnus"},
                          value="woechentlich" if r and r.get("wochentage") else "sonstige").props(
            "dense no-caps toggle-color=primary")
        hf = ui.select({i: f"{i}x pro Woche" for i in range(1, 6)}, value=(r or {}).get("tage_woche") or 1,
                       label="Häufigkeit").classes("m-feld").props(PROP)
        wt = ui.select(gr.WOCHENTAGE, value=list((r or {}).get("wochentage") or []), multiple=True,
                       label="Wochentage").classes("m-feld").props(PROP + " use-chips")
        it = ui.input("Turnus (z. B. 14-tägig, monatlich)", value=(r or {}).get("intervall", "")).classes(
            "m-feld").props("dense outlined dark")
        for el in (hf, wt):
            el.bind_visibility_from(modus, "value", value="woechentlich")
        it.bind_visibility_from(modus, "value", value="sonstige")
        tj = ui.number("Reinigungstage pro Jahr", value=(r or {}).get("tage_jahr") or 0, min=0, step=1, format="%d") \
            .classes("m-feld").props("dense outlined dark")

        def vorschlag():
            if modus.value == "woechentlich" and hf.value:
                tj.set_value(int(hf.value) * 45)              # Richtwert: 45 Reinigungswochen je Jahr
        hf.on_value_change(lambda _e: vorschlag())
        ui.label("Richtwert bei wöchentlich: 45 Wochen × Häufigkeit (anpassbar).").classes("m-zweite")

        async def speichern():
            if await a.aendern_leicht(gr.turnus_setzen, ids, modus.value, hf.value, wt.value or [], it.value or "",
                                      int(tj.value or 0)):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "save")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Turnus", bauen)


# ---- Tickets --------------------------------------------------------------------------------------------------------

def _raum_optionen(a, standort: str, gebaeude: str = "") -> dict:
    rs = sorted((r for r in a.daten["rb"]["raeume"] if r["standort"] == standort
                 and (not gebaeude or r["gebaeude"] == gebaeude)), key=gr.raum_sort)
    return {"": "– ohne Raum –", **{r["id"]: f"{r['raum_nr']} – {r['bezeichnung']}" + ("" if gebaeude else f" · {r['gebaeude']}")
                                    for r in rs}}


def _vorgabe_standort(a, standort: str) -> str:
    """1.98: Standort vorbelegt – der gewählte, sonst der INNternat-Standort, sonst der erste erlaubte."""
    erlaubt = _erlaubt()
    if standort in erlaubt:
        return standort
    try:
        from .standort_kern import aktiv

        if aktiv().kurz in erlaubt and len(_sts(a)) != 1:
            return aktiv().kurz
    except Exception:                                     # noqa: BLE001
        pass
    return _sts(a)[0] if _sts(a) else (erlaubt[0] if erlaubt else "")


def _ort_felder(a, standort: str, raum: str, mit_leer: bool):
    """1.98: Standort → Gebäude → Raum. Wer nur einen Standort hat, sieht ihn fest (nicht änderbar)."""
    erlaubt = _erlaubt()
    raeume = a.daten["raeume"]
    geb_vorher = raeume[raum]["gebaeude"] if raum in raeume else ""

    def gebs(st: str) -> dict:
        return {"": "– alle Gebäude –", **{g: g for g in sorted({r["gebaeude"] for r in a.daten["rb"]["raeume"]
                                                                  if r["standort"] == st}, key=gr.nat)}}

    def raum_opt(st: str, g: str) -> dict:
        o = _raum_optionen(a, st, g)
        if not mit_leer:
            o.pop("", None)
        return o
    st = ui.select({s: gr.STANDORTE[s] for s in erlaubt}, value=standort, label="Standort").classes("m-feld").props(PROP)
    if len(erlaubt) == 1:
        st.props("readonly")
    geb = ui.select(gebs(standort), value=geb_vorher, label="Gebäude", with_input=True).classes("m-feld").props(PROP)
    ra = ui.select(raum_opt(standort, geb_vorher), value=raum or (None if not mit_leer else ""),
                   label="Raum" + (" (freiwillig)" if mit_leer else ""), with_input=True).classes("m-feld").props(PROP)

    def st_neu(e):
        geb.set_options(gebs(e.value), value="")
        ra.set_options(raum_opt(e.value, ""), value="" if mit_leer else None)
    st.on_value_change(st_neu)
    geb.on_value_change(lambda e: ra.set_options(raum_opt(st.value, e.value or ""), value="" if mit_leer else None))
    return st, geb, ra


def _tickets(a) -> None:
    sts = _sts(a)
    f = getattr(a, "gr_tfilter", {"status": "aktiv", "text": ""})
    with ui.element("div").style("display:grid;grid-template-columns:220px minmax(200px,320px);gap:10px;margin-bottom:8px"):
        stt = ui.select({"aktiv": "offen, in Bearbeitung, Reklamation", "alle": "alle (ohne Archiv)", **gr.TICKET_STATUS,
                         "archiv": "Archiv"}, value=f["status"], label="Status").classes("m-feld").props(PROP)
        such = ui.input("Suche", value=f["text"]).classes("m-feld").props("dense outlined dark clearable debounce=300")

    def neu():
        a.gr_tfilter = {"status": stt.value or "aktiv", "text": such.value or ""}
        liste.refresh()
    stt.on_value_change(lambda _e: neu())
    such.on_value_change(lambda _e: neu())

    @ui.refreshable
    def liste():
        ff = getattr(a, "gr_tfilter", f)
        s = (ff["text"] or "").lower()
        ts = []
        for t in a.daten["v"]["tickets"]:
            if t["standort"] not in sts:
                continue
            if ff["status"] == "archiv":
                if not t["archiviert"]:
                    continue
            elif t["archiviert"]:
                continue
            elif ff["status"] == "aktiv" and t["status"] not in gr.TICKET_AKTIV:
                continue
            elif ff["status"] in gr.TICKET_STATUS and t["status"] != ff["status"]:
                continue
            raum = a.daten["raeume"].get(t["raum"])
            if s and s not in (t["id"] + " " + t["beschreibung"] + " " + (_raum_text(raum) if raum else "")).lower():
                continue
            ts.append(t)
        if not ts:
            leer("Keine Tickets.")
        for t in sorted(ts, key=lambda t: t["erstellt"], reverse=True):
            _ticket_zeile(a, t)
    liste()


def ticket_neu(a, standort: str = "", raum: str = "") -> None:
    standort = _vorgabe_standort(a, standort)

    def bauen():
        st, _geb, ra = _ort_felder(a, standort, raum, True)
        be = ui.textarea("Beschreibung (Sonderauftrag)").classes("m-feld").props("dense outlined dark autogrow")
        texte = dict(zip(gf.STUFEN, gf.beschreibung(a.daten["e"])))
        vorschlag = gf.stufe_vorschlag(a.daten["raeume"].get(raum), a.daten["rb"]["raumgruppen"])
        from . import gr_ki                                                               # 4.18: Kategorie + KI

        with ui.element("div").classes("m-zweispaltig"):
            dr = ui.select(gf.STUFEN, value=vorschlag, label="Stufe (Frist)").classes("m-feld").props(PROP)
            ka = ui.select(gr_ki.KATEGORIEN, value=gr_ki.kategorie_regel("", a.daten["raeume"].get(raum),
                                                                         a.daten["rb"]["raumgruppen"]),
                           label="Kategorie").classes("m-feld").props(PROP)
            pr = ui.input("Auftragswert € (freiwillig)").classes("m-feld").props("dense outlined dark")
            pr.set_visibility(gz.hat("vorgesetzt"))                                          # 4.10
        info = ui.label(texte[vorschlag]).classes("m-zweite").style("white-space:normal")
        ki_info = ui.label("").classes("m-zweite").style("white-space:normal")

        async def ki_vorschlag():
            ki_info.set_text("Die lokale KI ordnet ein …")
            try:
                erg = await run.io_bound(gr_ki.klassifizieren, be.value or "", a.daten["raeume"].get(ra.value),
                                         a.daten["rb"]["raumgruppen"])
            except ValueError as exc:
                ki_info.set_text(str(exc))
                return
            dr.set_value(erg["stufe"])
            ka.set_value(erg["kategorie"])
            ki_info.set_text((f"✨ KI-Vorschlag: {erg['begruendung']} – bitte prüfen, gespeichert wird erst mit "
                              "„Ticket anlegen“." if erg["quelle"] == "KI" else "")
                             + (" " if erg["quelle"] == "KI" and erg["hinweis"] else "") + erg["hinweis"])
        knopf("KI-Vorschlag", ki_vorschlag, "leise", "auto_awesome",
              "Kategorie und Stufe aus der Beschreibung vorschlagen (lokale KI; ohne KI gilt die Regel)")
        tm = ui.input("Wunschtermin (statt Frist, freiwillig)").classes("m-feld").props("dense outlined dark type=date")
        tm.bind_visibility_from(dr, "value", lambda v: v == "niedrig")
        dr.on_value_change(lambda e: info.set_text(texte.get(e.value, "")))
        # 4.8: Sanitärraum → Hygiene-Notfall vorschlagen
        ra.on_value_change(lambda e: dr.set_value(gf.stufe_vorschlag(a.daten["raeume"].get(e.value),
                                                                    a.daten["rb"]["raumgruppen"])))
        ra.on_value_change(lambda e: ka.set_value(gr_ki.kategorie_regel(be.value or "", a.daten["raeume"].get(e.value),
                                                                        a.daten["rb"]["raumgruppen"])))

        rm = grm.einstellung(a.daten["e"])                                                # 4.11: Empfänger
        em = ui.select({x["id"]: f"{x['name']} ({grm.ARTEN[x['art']]})" for x in rm["empfaenger"]},
                       value=grm.empfaenger_pruefen(a.daten["e"], st.value, None), multiple=True,
                       label="Empfänger (Mail mit Antwort-Link)").classes("m-feld").props(PROP + " use-chips")
        em.set_visibility(bool(rm["empfaenger"]))
        st.on_value_change(lambda e: em.set_value(grm.empfaenger_pruefen(a.daten["e"], e.value, None)))

        async def los():
            termin = _datum(tm.value) if dr.value == "niedrig" else None
            if await a.aendern_leicht(gr.ticket_anlegen, st.value, ra.value or "", be.value or "", dr.value,
                                      pr.value or "", None, termin, list(em.value or []), ka.value or ""):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Ticket anlegen", los, "primaer", "add_task")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Neues Ticket", bauen)


def _protokoll(a, x: dict) -> None:
    ui.label("Verlauf").classes("m-abschnitt")
    if not x["nachrichten"]:
        leer("Noch keine Einträge.")
    for n in x["nachrichten"]:
        formular = n.get("kanal") in ("formular", "mail")        # 4.11: Antwort per Formular hervorheben (4.21: Mail)
        ui.label(("↩ " if formular else "") + f"{_zeit(n['zeit'])} · {n['von']}: {n['text']}"
                 + ({"formular": " (per Formular)", "mail": " (per Mail)"}.get(n.get("kanal"), ""))).classes(
            "m-zweite" + (" m-leise" if n.get("system") else "") + (" m-name" if formular else "")) \
            .style("white-space:normal")
        k = n.get("ki") or {}
        if k.get("status") == "fertig":                                                 # 4.18: Prüfung der Antwort
            from . import gr_ki

            ui.label(f"✨ KI: {gr_ki.RM_ERGEBNIS.get(k.get('ergebnis'), '')} – {k.get('begruendung', '')}").classes(
                "m-zweite" + (" m-warn" if k.get("ergebnis") in ("rueckfrage", "widerspruch") else "")).style(
                "white-space:normal;margin-left:18px")
    tx = ui.input("Nachricht (geht mit dem Verlauf an die Empfänger des Tickets)" if x["id"].startswith("T-")
                  and x.get("empfaenger") else "Eintrag").classes("m-feld").props("dense outlined dark")

    async def dazu():
        if await a.aendern_leicht(gr.notiz, x["id"], tx.value or ""):
            (ticket_detail if x["id"].startswith("T-") else reklamation_detail)(a, x["id"])
    knopf("Eintragen", dazu, "", "chat")


def ticket_detail(a, tid: str) -> None:
    t = next((t for t in a.daten["v"]["tickets"] if t["id"] == tid), None)
    if t is None:
        return
    raum = a.daten["raeume"].get(t["raum"])

    def bauen():
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.label(gr.TICKET_STATUS[t["status"]]).classes(f"m-pille {T_FARBE.get(t['status'], '')}")
            ui.label(gf.STUFEN[t["dringlichkeit"]]).classes(f"m-pille {D_FARBE.get(t['dringlichkeit'], '')}")
            if t.get("kategorie"):                                                        # 4.18
                from . import gr_ki

                ui.label(gr_ki.KATEGORIEN.get(t["kategorie"], t["kategorie"])).classes("m-pille")
        ui.label(t["beschreibung"]).classes("m-ptext").style("white-space:pre-wrap")
        ui.label(f"{gr.STANDORTE[t['standort']]} · {_raum_text(raum) if raum else 'ohne Raum'}").classes("m-zweite")
        ui.label(f"angelegt {_zeit(t['erstellt'])} von {t['von']}" + (f" · abgeschlossen {_zeit(t['erledigt'])}"
                                                                       if t["erledigt"] else "")).classes("m-zweite")
        _fristen_block(a, t)
        ui.label("Status").classes("m-abschnitt")
        with ui.element("div").classes("m-paktionen"):
            for s, txt, ic in (("in_bearbeitung", "In Bearbeitung", "pending"), ("erledigt", "Erledigt", "check_circle"),
                               ("storniert", "Stornieren", "block"), ("offen", "Wieder offen", "undo")):
                if s != t["status"] and not (s == "offen" and t["status"] == "reklamiert"):
                    async def setzen(s=s):
                        if await a.aendern_leicht(gr.ticket_status, tid, s):
                            ticket_detail(a, tid)
                    knopf(txt, setzen, "primaer" if s == "erledigt" else "leise", ic)
        if gz.hat("vorgesetzt"):                                                          # 4.10
            ui.label("Auftragswert").classes("m-abschnitt")
            with ui.element("div").classes("m-paktionen").style("align-items:center"):
                pr = ui.input("€", value=t["preis"].replace(".", ",") if t["preis"] else "").classes("m-feld").props(
                    "dense outlined dark").style("max-width:160px")

                async def preis():
                    if await a.aendern_leicht(gr.ticket_preis, tid, pr.value or ""):
                        ticket_detail(a, tid)
                knopf("Speichern", preis, "", "save")
        if raum:
            knopf("Reklamation „nicht erbracht“", lambda: reklamation_neu(a, t["standort"], t["raum"], "ticket", tid),
                  "leise", "report")
        _empfaenger_block(a, t)
        _zusammenfassung(a, t)                                                            # 4.18
        _protokoll(a, t)

    a.panel(f"Ticket {tid}", bauen)


def _zusammenfassung(a, t: dict) -> None:
    """4.18: Verlauf per lokaler KI in 2–3 Sätzen zusammenfassen (auf Klick, nur Anzeige)."""
    from . import gr_ki

    if len(t.get("nachrichten", [])) < 2:
        return
    box = ui.element("div").classes("m-ki-karte")
    box.set_visibility(False)

    async def los():
        box.set_visibility(True)
        box.clear()
        with box:
            ui.label("Die lokale KI fasst zusammen …").classes("m-zweite")
        try:
            erg = await run.io_bound(gr_ki.zusammenfassen, t["id"])
        except ValueError as exc:
            erg = {"ok": False, "grund": str(exc)}
        box.clear()
        with box:
            if not erg["ok"]:
                ui.label(f"Keine Zusammenfassung: {erg['grund']}").classes("m-zweite")
                return
            ui.label("✨ KI-Zusammenfassung").classes("m-ki-marke")
            ui.label(erg["text"]).classes("m-ki-text")
            for p_ in erg["punkte"]:
                ui.label("• Offen: " + p_).classes("m-ki-hinweis")
            ui.label("Nur zur Übersicht – maßgeblich ist der Verlauf unten.").classes("m-zweite")
    knopf("Verlauf zusammenfassen (KI)", los, "leise", "auto_awesome", "Zusammenfassung der lokalen KI (ohne Namen)")


def _fristen_block(a, t: dict) -> None:
    """4.8: Fristen, Abnahme, Frist verlegen, zugehörige Reklamationen."""
    tid = t["id"]
    ui.label("Fristen").classes("m-abschnitt")
    zeilen = [("Stufe", gf.STUFEN[t["dringlichkeit"]])]
    if t.get("reaktion_bis"):
        zeilen.append(("Reaktion bis", _zeit(t["reaktion_bis"]) + (f" · angenommen {_zeit(t['angenommen'])}"
                                                                   if t.get("angenommen") else " · noch nicht angenommen")))
    if t.get("frist_bis"):
        ft, ueber = frist_text(t)
        zeilen.append(("Erledigen bis", _zeit(t["frist_bis"]) + (" (Wunschtermin)" if t.get("termin") else "")
                       + (" – überfällig" if ueber else "")
                       + (" · Frist ab Einführung 4.8" if t.get("frist_ab_einfuehrung") else "")))
    if t.get("abnahme"):
        zeilen.append(("Abnahme", f"{gr.ABNAHME[t['abnahme']]} · {_zeit(t['abnahme_am'])} von {t['abnahme_von']}"
                       + (f" – {t['abnahme_grund']}" if t.get("abnahme_grund") else "")))
    for k, w in zeilen:
        with ui.element("div").classes("m-raster").style("grid-template-columns:130px 1fr"):
            ui.label(k).classes("m-zweite")
            ui.label(w).style("white-space:normal")
    for rid in t.get("reklamationen") or []:
        r = next((r for r in a.daten["v"]["reklamationen"] if r["id"] == rid), None)
        if r is not None:
            knopf(f"{rid} · {gr.REK_STATUS[r['status']]} · bis {_zeit(r['frist_ablauf'])}",
                  lambda rid=rid: reklamation_detail(a, rid), "leise", "report")
    if t["status"] == "erledigt" and not t.get("abnahme"):
        ui.label("Abnahme").classes("m-abschnitt")
        grund = ui.input("Was muss nachgebessert werden? (nur bei Nachbesserung)").classes("m-feld").props(
            "dense outlined dark")
        with ui.element("div").classes("m-paktionen"):
            async def abnehmen(ok: bool):
                if await a.aendern_leicht(gr.ticket_abnahme, tid, ok, grund.value or ""):
                    ticket_detail(a, tid)
            knopf("In Ordnung", lambda: abnehmen(True), "primaer", "verified")
            knopf("Nachbesserung", lambda: abnehmen(False), "leise", "report")
    if t["status"] in gr.TICKET_AKTIV and gz.hat("vorgesetzt"):                       # 4.10
        with ui.expansion("Frist verlegen (z. B. Termin mit der Firma vereinbart)").classes("m-zweite"):
            with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
                tg = ui.input("Tag", value=(gr._zeit(t.get("frist_bis", "")) or datetime.now()).date().isoformat()) \
                    .props("dense outlined dark type=date").style("width:160px")
                uz = ui.input("Uhrzeit", value="18:00").props("dense outlined dark").style("width:100px")
                gd = ui.input("Grund").classes("m-feld").props("dense outlined dark")

            async def verlegen():
                try:
                    h, m = (int(x) for x in (uz.value or "18:00").split(":")[:2])
                    bis = datetime.combine(date.fromisoformat(tg.value), time(h, m))
                except (TypeError, ValueError):
                    a.toast("Bitte Tag und Uhrzeit (z. B. 14:00) angeben.", fehler=True)
                    return
                if await a.aendern_leicht(gr.ticket_frist_setzen, tid, bis, gd.value or ""):
                    ticket_detail(a, tid)
            knopf("Frist verlegen", verlegen, "leise", "event")


# ---- Reklamationen --------------------------------------------------------------------------------------------------

def _reklamationen(a) -> None:
    sts = _sts(a)
    f = getattr(a, "gr_kfilter", {"status": "aktiv", "text": ""})
    with ui.element("div").style("display:grid;grid-template-columns:220px minmax(200px,320px);gap:10px;margin-bottom:8px"):
        stt = ui.select({"aktiv": "offen, verwarnt, Malus", "abgeschlossen": "abgeschlossen", "alle": "alle",
                         **gr.REK_STATUS}, value=f["status"], label="Status").classes("m-feld").props(PROP)
        such = ui.input("Suche", value=f["text"]).classes("m-feld").props("dense outlined dark clearable debounce=300")

    def neu():
        a.gr_kfilter = {"status": stt.value or "aktiv", "text": such.value or ""}
        liste.refresh()
    stt.on_value_change(lambda _e: neu())
    such.on_value_change(lambda _e: neu())

    @ui.refreshable
    def liste():
        ff = getattr(a, "gr_kfilter", f)
        s = (ff["text"] or "").lower()
        rs = []
        for r in a.daten["v"]["reklamationen"]:
            if r["standort"] not in sts:
                continue
            st = ff["status"]
            if (st == "aktiv" and r["status"] not in gr.REK_AKTIV) or (st == "abgeschlossen" and r["status"] in gr.REK_AKTIV) \
                    or (st in gr.REK_STATUS and r["status"] != st):
                continue
            raum = a.daten["raeume"].get(r["raum"])
            if s and s not in (r["id"] + " " + r["beschreibung"] + " " + _raum_text(raum)).lower():
                continue
            rs.append(r)
        if not rs:
            leer("Keine Reklamationen.")
        for r in sorted(rs, key=lambda r: r["erstellt"], reverse=True):
            _rek_zeile(a, r)
    liste()


def reklamation_neu(a, standort: str = "", raum: str = "", art: str = "mangel", ticket: str = "") -> None:
    standort = _vorgabe_standort(a, standort)
    e = a.daten["e"]

    def tickets_von(st: str) -> dict:
        return {t["id"]: f"{t['id']} · {t['beschreibung'][:50]} · {gr.eur(t['preis'])}"
                for t in a.daten["v"]["tickets"] if t["standort"] == st and t.get("preis") and t["status"] != "storniert"}

    def bauen():
        ui.label("Die Reinigungsfirma hat die Frist zur Behebung. Danach folgt automatisch die Verwarnung mit Nachfrist "
                 f"({e['nachfrist_stunden']} h), dann der Malus ({e['malus_malus']} %).").classes("m-ptext")
        st, _geb, ra = _ort_felder(a, standort, raum, False)
        ar = ui.select(gr.REK_ART, value=art, label="Art").classes("m-feld").props(PROP)
        tk = ui.select(tickets_von(standort), value=ticket or None, label="Nicht erbrachtes Ticket").classes(
            "m-feld").props(PROP)
        tk.bind_visibility_from(ar, "value", value="ticket")
        with ui.element("div").classes("m-zweispaltig") as zeile:
            an = ui.number("Anzahl ausgefallener Reinigungen", value=1, min=1, max=400, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            ld = ui.input("Datum der Leistung", value=a.heute.isoformat()).classes("m-feld").props(
                "dense outlined dark type=date")
        zeile.bind_visibility_from(ar, "value", backward=lambda v: v != "mangel")
        an.bind_visibility_from(ar, "value", value="unterhalt")

        st.on_value_change(lambda ev: tk.set_options(tickets_von(ev.value), value=None))
        be = ui.textarea("Beschreibung").classes("m-feld").props("dense outlined dark autogrow")
        fr = ui.toggle({24: "Frist 24 h", 48: "Frist 48 h"}, value=int(e["standard_frist"])).props(
            "dense no-caps toggle-color=primary")

        async def los():
            if await a.aendern_leicht(gr.reklamation_anlegen, st.value, ra.value or "", be.value or "", fr.value,
                                      ar.value, tk.value or "", int(an.value or 1), _datum(ld.value)):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Reklamation anlegen", los, "primaer", "report")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Neue Reklamation", bauen)


def reklamation_detail(a, rid: str) -> None:
    r = next((r for r in a.daten["v"]["reklamationen"] if r["id"] == rid), None)
    if r is None:
        return
    raum = a.daten["raeume"].get(r["raum"])

    def bauen():
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.label(gr.REK_STATUS[r["status"]]).classes(f"m-pille {R_FARBE.get(r['status'], '')}")
            ui.label(gr.REK_ART[r["art"]]).classes("m-pille")
        ui.label(r["beschreibung"]).classes("m-ptext").style("white-space:pre-wrap")
        ui.label(f"{gr.STANDORTE[r['standort']]} · {_raum_text(raum)}").classes("m-zweite")
        frist = f"{r['frist']} h" if isinstance(r["frist"], int) else str(r["frist"])
        zeilen = [("angelegt", f"{_zeit(r['erstellt'])} von {r['von']}"), ("Frist", f"{frist} bis {_zeit(r['frist_ablauf'])}")]
        if r.get("quelle"):                                                                  # 4.8
            zeilen.append(("Entstanden", gr.REK_QUELLE.get(r["quelle"], r["quelle"])
                           + (f" · Stufe {gf.STUFEN.get(r.get('stufe'), '')}" if r.get("stufe") else "")))
        if r.get("abgelaufen_am"):
            zeilen.append(("Abgelaufen", f"{_zeit(r['abgelaufen_am'])} – Prüfung durch Vorgesetzte (Malus ab 4.9)"))
        if r["nachfrist_ablauf"]:
            zeilen.append(("Verwarnung / Nachfrist", f"{_zeit(r['verwarnt_am'])} · bis {_zeit(r['nachfrist_ablauf'])}"))
        if r["malus_am"]:
            zeilen.append(("Malus", f"{_zeit(r['malus_am'])} · {gr.eur(r['malus_betrag'])}"))
        if r["abzug"] and gz.hat("vorgesetzt"):
            zeilen.append(("Abzug", gr.eur(r["abzug"]) + (f" ({r['anzahl']} × Reinigung)" if r["art"] == "unterhalt" else "")
                           + (f" · Leistung vom {_tag(r['leistungsdatum'])}" if r["leistungsdatum"] else "")))
        if r["ticket"]:
            zeilen.append(("Ticket", r["ticket"]))
        if r["erledigt_am"]:
            zeilen.append(("abgeschlossen", f"{_zeit(r['erledigt_am'])} von {r['erledigt_von']}"))
        sn = r.get("snapshot") or {}
        if sn:
            zeilen.append(("Berechnung", f"{sn['flaeche']} m² ÷ {sn['lkz']} m²/h × {sn['svs']} €/h = "
                                         f"{gr.eur(sn['kosten_pro_reinigung'])} je Reinigung · Basis "
                                         f"{gr.KOSTEN_BASIS.get(sn['kosten_basis'], sn['kosten_basis'])} · "
                                         f"{sn['malus_prozent']} %"))
        for k, w in zeilen:
            with ui.element("div").classes("m-raster").style("grid-template-columns:170px 1fr"):
                ui.label(k).classes("m-zweite")
                ui.label(w).style("white-space:normal")
        if r["status"] in gr.REK_AKTIV and gz.hat("vorgesetzt"):                       # 4.10
            with ui.element("div").classes("m-paktionen"):
                async def zu(s: str):
                    if await a.aendern_leicht(gr.reklamation_abschliessen, rid, s):
                        reklamation_detail(a, rid)
                if r["status"] != "malus":
                    knopf("Erfüllt (behoben/nachgeholt)", lambda: zu("erfuellt"), "primaer", "check_circle")
                    knopf("Stornieren", lambda: zu("storniert"), "leise", "block")
        ms = [m for m in a.daten["v"].get("malus", []) if m.get("reklamation") == rid]           # 4.9
        for m in ms:
            knopf(f"{m['id']} · Malus {gm.STATUS[m['status']]}" + (f" · {gr.eur(m['betrag'])}" if gz.hat("vorgesetzt") else ""),
                  lambda m=m: malus_detail(a, m["id"]), "leise", "gavel")
        if not any(m["status"] != "verworfen" for m in ms) and r["status"] in gr.REK_AKTIV:
            knopf("Malus vorschlagen", lambda: malus_neu(a, r["standort"], r["raum"], rid), "leise", "gavel")
        _protokoll(a, r)

    a.panel(f"Reklamation {rid}", bauen)


# ---- Kostenermittlung (1.98) ----------------------------------------------------------------------------------------

def _kostenermittlung(a) -> None:
    if not gz.hat("vorgesetzt"):
        leer("Die Kostenermittlung ist nur mit dem Recht „Gebäudereinigung: Kosten, Abrechnung, Malus“ sichtbar.")
        return
    e = a.daten["e"]
    raeume = [r for r in a.daten["rb"]["raeume"] if r["standort"] in _sts(a)]
    from . import internat_reinigung_ui                 # 4.16: Wasserhygiene + Grundreinigung aus der Belegung

    if not raeume:
        leer("Noch kein Raumbuch eingelesen.")
        internat_reinigung_ui.block(a, _sts(a))
        return
    nach = getattr(a, "gr_kosten_nach", "gebaeude")
    with ui.element("div").classes("m-plan-u"):
        ui.label("So entstehen die monatlichen Turnus-Kosten (je aktivem Raum, dann aufsummiert)").classes("m-name")
        ui.label("Stunden je Monat = Fläche [m²] ÷ Leistungskennzahl LKZ [m²/h] × Reinigungstage je Jahr ÷ 12").classes(
            "m-mono").style("white-space:normal")
        ui.label(f"Kosten je Monat = Stunden je Monat × Stundenverrechnungssatz ({gr.eur(e['svs'])}/h – ein eigener Satz "
                 "des Raums aus der Kalkulationsmappe geht vor)").classes("m-mono").style("white-space:normal")
        ui.label("Räume „nur Müll“ rechnen mit der Müll-LKZ. Räume ohne LKZ kosten 0 € (in der Tabelle gezählt). "
                 "Fläche, LKZ und Reinigungstage stammen aus der Kalkulationsmappe bzw. dem gepflegten Turnus.").classes(
            "m-zweite").style("white-space:normal")

    async def umschalten(e_):
        a.gr_kosten_nach = e_.value
        await a.laden(voll=False)
    ui.toggle({"gebaeude": "je Gebäude", "raumgruppe": "je Raumgruppe"}, value=nach, on_change=umschalten).props(
        "dense no-caps toggle-color=primary").style("margin:10px 0")
    zeilen = gr.kostenermittlung(raeume, e, nach)
    sp = "minmax(200px,1.6fr) 80px 120px 130px 140px 100px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for t in ("Gebäude" if nach == "gebaeude" else "Raumgruppe", "Räume", "Fläche m²", "Stunden/Monat",
                  "Kosten/Monat", "ohne LKZ"):
            ui.label(t)
    rgs = a.daten["rb"]["raumgruppen"]

    def zahl(x, st=2) -> str:
        return f"{gr.D(x):,.{st}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    for z in zeilen + [{"name": "Summe", "raeume": sum(z["raeume"] for z in zeilen),
                        "flaeche": sum((z["flaeche"] for z in zeilen), gr.Decimal(0)),
                        "stunden": sum((z["stunden"] for z in zeilen), gr.Decimal(0)),
                        "kosten": sum((z["kosten"] for z in zeilen), gr.Decimal(0)),
                        "ohne_lkz": sum(z["ohne_lkz"] for z in zeilen)}]:
        summe = z["name"] == "Summe"
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}" +
                                                                 (";font-weight:600" if summe else "")):
            name = z["name"] if summe or nach == "gebaeude" else f"{z['name']} – {rgs.get(z['name'], {}).get('bezeichnung', '')}"
            ui.label(name).classes("m-name")
            ui.label(str(z["raeume"])).classes("m-mono")
            ui.label(zahl(z["flaeche"])).classes("m-mono")
            ui.label(zahl(z["stunden"], 1)).classes("m-mono")
            ui.label(gr.eur(z["kosten"])).classes("m-mono")
            ui.label(str(z["ohne_lkz"]) if z["ohne_lkz"] else "–").classes("m-mono" + (" m-warn" if z["ohne_lkz"] else ""))
    ui.label("Einzelwerte je Raum: Raumbuch → Raum anklicken. Änderungen von Hand (Turnus, Status, Stundensatz) gelten "
             "ab dem laufenden Monat.").classes("m-zweite").style("margin-top:6px")
    _raumbuch_staende(a, e)
    internat_reinigung_ui.block(a, _sts(a))


# ---- Abrechnung -----------------------------------------------------------------------------------------------------

def _abrechnung(a) -> None:
    if not gz.hat("vorgesetzt"):
        leer("Kosten und Abrechnung sind nur mit dem Recht „Gebäudereinigung: Kosten, Abrechnung, Malus“ sichtbar.")
        return
    m = getattr(a, "gr_monat", None) or f"{a.heute:%Y-%m}"
    j, mo = int(m[:4]), int(m[5:7])
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        def wechseln(d: int):
            jj, mm = j + (mo + d - 1) // 12, (mo + d - 1) % 12 + 1
            a.gr_monat = f"{jj}-{mm:02d}"
            return a.laden(voll=False)
        knopf("", lambda: wechseln(-1), "leise", "chevron_left", "Vormonat")
        ui.label(f"{['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'][mo - 1]} {j}").classes("m-titel")
        knopf("", lambda: wechseln(1), "leise", "chevron_right", "Folgemonat")
    if a.daten.get("auf") is not None:                  # 4.22: dieselbe Aufstellung wie im Internat
        from . import reinigungskosten_ui as rku

        auf = a.daten["auf"]
        ui.label("Dieselbe Aufstellung wie im INNternat unter Reinigung → Reinigungskosten (Kostensätze, Excel und "
                 "Monatsabschluss dort).").classes("m-zweite")
        if auf.abgeschlossen:
            ui.label(f"Abgeschlossen am {_tag(auf.abgeschlossen.get('am', ''))}").classes("m-kstufe ok")
        for h in auf.hinweise:
            ui.label(h).classes("m-warn-text").style("white-space:normal")
        rku._uebersicht(auf)
        rku._positionen(auf)
        return
    ab = gr.abrechnung(j, mo, _sts(a), a.daten["rb"], a.daten["v"], a.daten["e"])
    mit_int = ab.get("internat", False)                 # 4.16: Wasserhygiene + Grundreinigung (Internat)
    ui.label("Turnus-Pauschale (aus Fläche, LKZ, Stundensatz, Reinigungstagen) + erledigte Tickets mit Preis − Abzüge "
             "für nicht erbrachte Leistungen − Malus" + (" + Wasserhygiene + Grundreinigung nach Auszügen "
                                                         "(Aufschlüsselung unter Kostenermittlung)" if mit_int else "")
             + ".").classes("m-zweite")
    spalten = (("Standort", None), ("Turnus", "turnus"), ("+ Tickets", "tickets"), ("− Abzüge", "abzuege"),
               ("− Malus", "malus")) + ((("+ Wasserhyg.", "wasserhygiene"), ("+ Grundrein.", "grundreinigung"))
                                        if mit_int else ()) + (("= Netto", "netto"),)
    sp = f"minmax(140px,1fr) repeat({len(spalten) - 1}, 120px)"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for t, _k in spalten:
            ui.label(t)
    for z in ab["zeilen"] + ([{"name": "Gesamt", **ab["summe"]}] if len(ab["zeilen"]) > 1 else []):
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}" +
                                                                 (";font-weight:600" if z["name"] == "Gesamt" else "")):
            ui.label(z["name"]).classes("m-name")
            for _t, k in spalten[1:]:
                ui.label(gr.eur(z[k])).classes("m-mono")
        if z.get("internat_hinweis"):
            ui.label(f"{z['name']}: {z['internat_hinweis']}").classes("m-warn-text")
    for titel, liste, betrag, datum in (("Tickets", ab["tickets"], "preis", "erledigt"),
                                        ("Abzüge", ab["abzuege"], "abzug", "leistungsdatum"),
                                        ("Malus", ab["malus"], "malus_betrag", "malus_am")):
        if not liste:
            continue
        ui.label(titel).classes("m-abschnitt")
        for x in liste:
            with ui.element("div").classes("m-raster m-zeile m-klickbar").style(
                    "grid-template-columns:90px 110px 1fr 120px") as zz:
                ui.label(x["id"]).classes("m-mono")
                ui.label(_tag(x[datum])).classes("m-mono")
                ui.label(f"{gr.STANDORTE[x['standort']]} · {x['beschreibung'][:90]}").classes("m-zweite")
                ui.label(gr.eur(x[betrag])).classes("m-mono")
            zz.on("click", lambda x=x: (ticket_detail if x["id"].startswith("T-") else malus_detail
                                        if x["id"].startswith("M-") else reklamation_detail)(a, x["id"]))


# ---- Einstellungen --------------------------------------------------------------------------------------------------

def _einstellungen(a) -> None:
    e = a.daten["e"]
    darf_aendern = gz.hat("admin")
    ui.label("Gelten für alle Standorte. Stundensatz und Malus-Katalog wirken auf neue Berechnungen; bereits "
             "vorgeschlagener oder freigegebener Malus behält seinen festgehaltenen Wert.").classes("m-ptext")
    with ui.element("div").style("display:grid;grid-template-columns:repeat(3,minmax(180px,260px));gap:10px"):
        svs = ui.input("Stundenverrechnungssatz €/h", value=e["svs"].replace(".", ",")).classes("m-feld").props(
            "dense outlined dark")
        kb = ui.select(gr.KOSTEN_BASIS, value=e["kosten_basis"], label="Malus-Basis (bei % der Raumkosten)") \
            .classes("m-feld").props(PROP)
        sf = ui.select({24: "24 Stunden", 48: "48 Stunden"}, value=int(e["standard_frist"]),
                       label="Frist für Reklamationen von Hand").classes("m-feld").props(PROP)
        nf = ui.number("Nachfrist nach Verwarnung (h)", value=int(e["nachfrist_stunden"]), min=1, max=720, step=1,
                       format="%d").classes("m-feld").props("dense outlined dark")
    ui.label("Reinigungsfirma").classes("m-abschnitt")
    with ui.element("div").style("display:grid;grid-template-columns:repeat(3,minmax(180px,260px));gap:10px"):
        an = ui.input("Firma", value=e["auftragnehmer"]).classes("m-feld").props("dense outlined dark")
        am = ui.input("E-Mail", value=e["auftragnehmer_mail"]).classes("m-feld").props("dense outlined dark")
        at = ui.input("Telefon", value=e["auftragnehmer_telefon"]).classes("m-feld").props("dense outlined dark")

    async def speichern():
        await a.aendern_leicht(gr.einstellungen_speichern, {
            "svs": svs.value, "kosten_basis": kb.value,
            "standard_frist": sf.value, "nachfrist_stunden": int(nf.value or 24), "auftragnehmer": an.value,
            "auftragnehmer_mail": am.value, "auftragnehmer_telefon": at.value})
    if darf_aendern:
        knopf("Speichern", speichern, "primaer", "save")
    _fristen_einstellungen(a, darf_aendern)
    _malus_einstellungen(a, darf_aendern)
    _rueckmeldung_einstellungen(a, darf_aendern)
    ui.label("Internat: Wasserhygiene, Grundreinigung, Sonderreinigung").classes("m-abschnitt")     # 4.22
    ui.label("Die Kostensätze stehen jetzt an einer Stelle: im INNternat unter Reinigung → Reinigungskosten → "
             "Kostensätze (die bisherigen Werte wurden übernommen).").classes("m-zweite").style("white-space:normal")

    def saetze():
        from . import reinigungskosten_kern as rk
        from . import reinigungskosten_ui

        reinigungskosten_ui.saetze_panel(a, rk.saetze())
    knopf("Kostensätze öffnen", saetze, "leise", "tune")
    ui.label("Gebäude → Standort (Präfix des Gebäudenamens in der Kalkulationsmappe)").classes("m-abschnitt")
    for p, s in sorted(a.daten["rb"]["praefixe"].items()):
        ui.label(f"„{p}“ → {gr.STANDORTE.get(s, s)}").classes("m-zweite")
    if darf_aendern:
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            pf = ui.input("Präfix (Anfang des Gebäudenamens)").classes("m-feld").props("dense outlined dark")
            ps = ui.select(gr.STANDORTE, value="GS", label="Standort").classes("m-feld").props(PROP)

            async def dazu():
                await a.aendern_leicht(gr.praefix_setzen, pf.value or "", ps.value)
            knopf("Zuordnen", dazu, "", "add")
        ui.label("Danach die Kalkulationsmappe erneut einlesen.").classes("m-zweite")



def _fristen_einstellungen(a, darf_aendern: bool) -> None:
    """4.8: Fristen je Stufe (Reaktion, Erledigung, Nachbesserung; „4 h“ oder „2 WT“) und die zwei Kalender."""
    from . import feiertage_kern

    fr, kal, land = gf.einstellungen(a.daten["e"])
    ui.label("Fristen (SLA) – gelten für neue Tickets und Reklamationen").classes("m-abschnitt")
    ui.label("„h“ = Stunden, „WT“ = Werktage – gezählt nur in der Zeit des Kalenders (außerhalb pausiert die Frist). "
             "Übliche Richtwerte – was im Vertrag mit der Reinigungsfirma steht, geht vor.").classes("m-zweite").style(
        "white-space:normal")
    felder: dict = {}
    with ui.element("div").style("display:grid;grid-template-columns:150px repeat(3,110px) 150px;gap:6px 10px;"
                                 "align-items:center"):
        for t in ("Stufe", "Reaktion", "Erledigung", "Nachbesserung", "Kalender"):
            ui.label(t).classes("m-zweite")
        for stufe, x in fr.items():
            ui.label(gf.STUFEN[stufe])
            for art in gf.ARTEN:
                felder[(stufe, art)] = ui.input(value=x[art]).props("dense outlined dark")
            felder[(stufe, "kalender")] = ui.select(gf.KALENDER_TEXT, value=x["kalender"]).props(PROP)
    kfeld: dict = {}
    with ui.element("div").style("display:grid;grid-template-columns:150px 260px 90px 90px auto;gap:6px 10px;"
                                 "align-items:center;margin-top:8px"):
        for t in ("Kalender", "Tage", "von", "bis", ""):
            ui.label(t).classes("m-zweite")
        for name, k in kal.items():
            ui.label(gf.KALENDER_TEXT[name])
            kfeld[(name, "tage")] = ui.select(dict(enumerate(gf.WOCHENTAGE)), value=k["tage"], multiple=True) \
                .props(PROP + " use-chips")
            kfeld[(name, "von")] = ui.input(value=k["von"]).props("dense outlined dark")
            kfeld[(name, "bis")] = ui.input(value=k["bis"]).props("dense outlined dark")
            kfeld[(name, "feiertage")] = ui.switch("Feiertage frei", value=k["feiertage"]).props("dense color=primary")
    bl = ui.select(feiertage_kern.LAENDER, value=land, label="Bundesland (Feiertage)").classes("m-feld").props(PROP) \
        .style("max-width:260px")

    async def speichern():
        await a.aendern_leicht(gr.einstellungen_speichern, {
            "fristen": {s: {**{art: felder[(s, art)].value for art in gf.ARTEN},
                            "kalender": felder[(s, "kalender")].value} for s in gf.STUFEN},
            "kalender": {n: {"tage": kfeld[(n, "tage")].value or [], "von": kfeld[(n, "von")].value,
                             "bis": kfeld[(n, "bis")].value, "feiertage": bool(kfeld[(n, "feiertage")].value)}
                         for n in gf.STANDARD_KALENDER},
            "bundesland": bl.value})
    if darf_aendern:
        with ui.element("div").classes("m-paktionen"):
            knopf("Fristen speichern", speichern, "primaer", "save")

            async def standard():
                await a.aendern_leicht(gr.einstellungen_speichern, {"fristen": gf.STANDARD_FRISTEN,
                                                                     "kalender": gf.STANDARD_KALENDER,
                                                                     "bundesland": gf.STANDARD_LAND})
            knopf("Vorschlag wiederherstellen", standard, "leise", "restart_alt")


# ---- 4.9: Malus ------------------------------------------------------------------------------------------------------

def _malus(a) -> None:
    sts = _sts(a)
    kosten = gz.hat("vorgesetzt")
    f = getattr(a, "gr_mfilter", "zu_pruefen")
    stt = ui.select({"zu_pruefen": "zu prüfen", "freigegeben": "freigegeben", "verworfen": "verworfen", "alle": "alle"},
                    value=f, label="Status").classes("m-feld").props(PROP).style("max-width:220px")

    def neu(e):
        a.gr_mfilter = e.value or "zu_pruefen"
        liste.refresh()
    stt.on_value_change(neu)
    ui.label("Jeder Malus wird von Vorgesetzten geprüft: freigeben (Betrag ggf. anpassen – dann mit Begründung) oder "
             "verwerfen. Erst ein freigegebener Malus zählt in der Abrechnung – im Monat der Freigabe."
             ).classes("m-zweite").style("white-space:normal")

    @ui.refreshable
    def liste():
        ff = getattr(a, "gr_mfilter", f)
        ms = [m for m in a.daten["v"].get("malus", []) if m["standort"] in sts and (ff == "alle" or m["status"] == ff)]
        if not ms:
            leer("Keine Malus-Fälle." if ff != "zu_pruefen" else "Nichts zu prüfen.")
        for m in sorted(ms, key=lambda m: m["vorgeschlagen_am"], reverse=True):
            raum = a.daten["raeume"].get(m.get("raum"))
            with ui.element("div").classes("m-mzeile m-klickbar").style("grid-template-columns:1fr auto") as z:
                with ui.element("div"):
                    ui.label(f"{m['id']} · {m['text']}").classes("m-name")
                    ui.label(f"{gr.STANDORTE[m['standort']]} · {_raum_text(raum) if raum else 'ohne Raum'}"
                             + (f" · {m['reklamation']}" if m.get("reklamation") else "")
                             + f" · {gm.QUELLE.get(m['quelle'], m['quelle'])}").classes("m-zweite")
                    ui.label(m["begruendung"][:140]).classes("m-zweite").style("white-space:normal")
                with ui.element("div").style("text-align:right"):
                    ui.label(gm.STATUS[m["status"]]).classes(f"m-pille {M_FARBE.get(m['status'], '')}")
                    if kosten:
                        ui.label(gr.eur(m["betrag"])).classes("m-mono")
            z.on("click", lambda m=m: malus_detail(a, m["id"]))
    liste()


def malus_detail(a, mid: str) -> None:
    m = next((m for m in a.daten["v"].get("malus", []) if m["id"] == mid), None)
    if m is None:
        return
    kosten = gz.hat("vorgesetzt")
    raum = a.daten["raeume"].get(m.get("raum"))

    def bauen():
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.label(gm.STATUS[m["status"]]).classes(f"m-pille {M_FARBE.get(m['status'], '')}")
            ui.label(m.get("kategorie") or "").classes("m-pille")
        ui.label(m["text"]).classes("m-name")
        ui.label(m["begruendung"]).classes("m-ptext").style("white-space:pre-wrap")
        zeilen = [("Ort", f"{gr.STANDORTE[m['standort']]} · {_raum_text(raum) if raum else 'ohne Raum'}"),
                  ("Entstanden", f"{gm.QUELLE.get(m['quelle'], m['quelle'])} · {_zeit(m['vorgeschlagen_am'])} von "
                                 f"{m['vorgeschlagen_von']}"),
                  ("Leistungsmonat", m.get("leistungsmonat") or "–")]
        if kosten:
            b = m.get("berechnung") or {}
            rechnung = (f"fester Betrag {gr.eur(b.get('wert'))}" if b.get("art") == "fix" else
                        f"{b.get('flaeche')} m² ÷ {b.get('lkz')} m²/h × {b.get('svs')} €/h · Basis "
                        f"{gr.KOSTEN_BASIS.get(b.get('kosten_basis'), b.get('kosten_basis', ''))} · {b.get('malus_prozent')} %"
                        if b.get("kosten_basis") else b.get("hinweis", ""))
            zeilen += [("Betrag", gr.eur(m["betrag"]) + (f" (vorgeschlagen {gr.eur(b['angepasst_von'])})"
                                                          if b.get("angepasst_von") else "")), ("Berechnung", rechnung)]
        if m.get("reklamation"):
            zeilen.append(("Reklamation", m["reklamation"]))
        if m["geprueft_am"]:
            zeilen.append(("Geprüft", f"{gm.STATUS[m['status']]} · {_zeit(m['geprueft_am'])} von {m['geprueft_von']}"
                           + (f" – {m['pruef_grund']}" if m.get("pruef_grund") else "")
                           + (f" · Abrechnung {m['abrechnungsmonat']}" if m.get("abrechnungsmonat") else "")))
        for k, w in zeilen:
            with ui.element("div").classes("m-raster").style("grid-template-columns:140px 1fr"):
                ui.label(k).classes("m-zweite")
                ui.label(w).style("white-space:normal")
        if m.get("reklamation"):
            knopf(f"Reklamation {m['reklamation']} öffnen", lambda: reklamation_detail(a, m["reklamation"]), "leise",
                  "report")
        if m["status"] == "zu_pruefen" and kosten:
            ui.label("Prüfen (Vorgesetzte)").classes("m-abschnitt")
            with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
                betrag = ui.input("Betrag €", value=m["betrag"].replace(".", ",")).props("dense outlined dark") \
                    .style("width:140px")
                grund = ui.input("Begründung (Pflicht bei Verwerfen oder geändertem Betrag)").classes("m-feld") \
                    .props("dense outlined dark")

            async def pruefen(frei: bool):
                if await a.aendern_leicht(gm.pruefen, mid, frei, grund.value or "", betrag.value if frei else None):
                    malus_detail(a, mid)
            with ui.element("div").classes("m-paktionen"):
                knopf("Freigeben", lambda: pruefen(True), "primaer", "gavel")
                knopf("Verwerfen", lambda: pruefen(False), "leise", "block")
        elif m["status"] == "zu_pruefen":
            ui.label("Wird von Vorgesetzten geprüft.").classes("m-zweite")
        if m["status"] == "freigegeben" and kosten:
            with ui.expansion("Malus aufheben (nur im laufenden Abrechnungsmonat)").classes("m-zweite"):
                gr2 = ui.input("Begründung").classes("m-feld").props("dense outlined dark")

                async def aufheben():
                    if await a.aendern_leicht(gm.aufheben, mid, gr2.value or ""):
                        malus_detail(a, mid)
                knopf("Aufheben", aufheben, "leise", "undo")

    a.panel(f"Malus {mid}", bauen)


def malus_neu(a, standort: str = "", raum: str = "", reklamation: str = "") -> None:
    standort = _vorgabe_standort(a, standort)
    kat = [k for k in gm.katalog(a.daten["e"]) if k.get("aktiv", True)]
    kosten = gz.hat("vorgesetzt")

    def bauen():
        st, _geb, ra = _ort_felder(a, standort, raum, True)
        opt = {k["code"]: f"{k['text']} ({k['kategorie']})" + (
            f" – {gr.eur(k['wert'])}" if kosten and k["art"] == "fix" else f" – {k['wert']} % der Raumkosten"
            if kosten else "") for k in kat}
        code = ui.select(opt, value=kat[0]["code"] if kat else None, label="Katalog").classes("m-feld").props(PROP)
        be = ui.textarea("Begründung (was, wann, wo)").classes("m-feld").props("dense outlined dark autogrow")
        if reklamation:
            ui.label(f"zu Reklamation {reklamation}").classes("m-zweite")
        if reklamation and gz.hat("vorgesetzt"):                                        # 4.19: KI-Entwurf
            from . import gr_ki

            ki_info = ui.label("").classes("m-zweite").style("white-space:normal")

            async def entwurf():
                ki_info.set_text("Die lokale KI entwirft …")
                try:
                    erg = await run.io_bound(gr_ki.malus_entwurf, reklamation)
                except ValueError as exc:
                    ki_info.set_text(str(exc))
                    return
                if erg["code"] in opt:
                    code.set_value(erg["code"])
                be.set_value(erg["begruendung"])
                ki_info.set_text(erg["hinweis"])
            knopf("KI-Entwurf", entwurf, "leise", "auto_awesome",
                  "Begründung und Katalog-Code aus Reklamation und Verlauf entwerfen (lokale KI) – nur vorausfüllen")
        ui.label("Der Vorschlag wird von Vorgesetzten geprüft und erst dann in der Abrechnung berücksichtigt."
                 ).classes("m-zweite").style("white-space:normal")

        async def los():
            if await a.aendern_leicht(gm.vorschlagen, st.value, ra.value or "", code.value, be.value or "",
                                      reklamation):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Vorschlagen", los, "primaer", "gavel")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Malus vorschlagen", bauen)


def _auswertung(a) -> None:
    if not gz.hat("vorgesetzt"):
        leer("Die Auswertung sehen Vorgesetzte (Recht „Gebäudereinigung: Kosten, Abrechnung, Malus“).")
        return
    heute = date.today()
    von = getattr(a, "gr_aw_von", f"{heute.year}-01")
    bis = getattr(a, "gr_aw_bis", f"{heute:%Y-%m}")
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        v_ = ui.input("von (JJJJ-MM)", value=von).props("dense outlined dark").style("width:140px")
        b_ = ui.input("bis (JJJJ-MM)", value=bis).props("dense outlined dark").style("width:140px")

        async def neu():
            import re

            if not all(re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", x or "") for x in (v_.value, b_.value)) \
                    or v_.value > b_.value:
                a.toast("Bitte Monate als JJJJ-MM angeben (von ≤ bis).", fehler=True)
                return
            a.gr_aw_von, a.gr_aw_bis = v_.value, b_.value
            await a.laden(voll=False)
        knopf("Anzeigen", neu, "", "refresh")
    aw = gm.auswertung(von, bis, _sts(a), a.daten["v"], a.daten["rb"], a.daten["e"])
    quote = (f"{aw['tickets_frist_ueberschritten']} von {aw['tickets']} "
             f"({aw['tickets_frist_ueberschritten'] / aw['tickets']:.0%})" if aw["tickets"] else "–")
    for k, w in (("Malus freigegeben", f"{aw['anzahl']} · {gr.eur(aw['summe'])}"),
                 ("noch zu prüfen", f"{aw['zu_pruefen']} · {gr.eur(aw['zu_pruefen_betrag'])}"),
                 ("verworfen", str(aw["verworfen"])), ("Tickets mit Frist überschritten", quote),
                 ("Ø Reaktion", f"{aw['reaktion_h']} h (Kalenderzeit)" if aw["reaktion_h"] is not None else "–"),
                 ("Ø Erledigung", f"{aw['erledigung_h']} h (Kalenderzeit)" if aw["erledigung_h"] is not None else "–")):
        with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:260px 1fr"):
            ui.label(k)
            ui.label(w).classes("m-mono")
    ui.label("Malus je Monat (freigegeben)").classes("m-abschnitt")
    sp = "100px " + " ".join("120px" for _ in aw["standorte"])
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        ui.label("Monat")
        for s_ in aw["standorte"]:
            ui.label(gr.STANDORTE[s_])
    for mo in aw["monate"]:
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(mo).classes("m-mono")
            for s_ in aw["standorte"]:
                ui.label(gr.eur(aw["je_monat"][f"{mo}|{s_}"])).classes("m-mono")
    _haeufungen(a, von, bis)                                                            # 4.19
    with ui.element("div").classes("m-zweispaltig").style("align-items:start;gap:24px"):
        for titel, daten in (("Je Kategorie", aw["je_kategorie"]), ("Je Raumgruppe", aw["je_raumgruppe"])):
            with ui.element("div"):
                ui.label(titel).classes("m-abschnitt")
                if not daten:
                    leer("–")
                for k, (n, s_) in daten.items():
                    with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1fr 50px 110px"):
                        ui.label(k)
                        ui.label(str(n)).classes("m-mono")
                        ui.label(gr.eur(s_)).classes("m-mono")


def _haeufungen(a, von: str, bis: str) -> None:
    """4.19: Häufungen (gezählt von INNternat) und auf Klick die Einordnung der lokalen KI."""
    from . import gr_ki

    kz = gr_ki.haeufungen(a.daten["v"], a.daten["rb"], von, bis, _sts(a))
    ui.label("Häufungen (Tickets und Reklamationen im Zeitraum)").classes("m-abschnitt")
    top = sorted(((k, n) for k, n in kz.items() if "gesamt" not in k), key=lambda x: -x[1])[:12]
    if not top:
        leer("Keine Tickets oder Reklamationen im Zeitraum.")
        return
    for k, n in top:
        with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1fr 60px"):
            ui.label(k)
            ui.label(str(n)).classes("m-mono")
    box = ui.element("div")

    async def erklaeren():
        box.clear()
        with box:
            ui.label("Die lokale KI sucht Auffälligkeiten …").classes("m-zweite")
        try:
            erg = await run.io_bound(gr_ki.analyse, von, bis, _sts(a))
        except ValueError as exc:
            erg = {"ok": False, "grund": str(exc)}
        box.clear()
        with box:
            if not erg["ok"]:
                ui.label(f"Keine KI-Einordnung: {erg['grund']}").classes("m-zweite")
                return
            for b in erg["befunde"]:
                with ui.element("article").classes("m-ki-karte"):
                    with ui.element("div").classes("m-ki-kopf"):
                        ui.label("✨ KI").classes("m-ki-marke")
                        ui.label(b["titel"]).classes("m-ki-titel")
                    ui.label(b["text"]).classes("m-ki-text")
                    ui.label("Beleg: " + " · ".join(f"{k}: {n}" for k, n in b["beleg"])).classes("m-zweite")
            for e in erg["empfehlungen"]:
                ui.label("→ " + e).classes("m-ki-hinweis")
            ui.label("Die Zahlen zählt INNternat; die KI ordnet nur ein.").classes("m-zweite")
    knopf("Auffälligkeiten erklären (KI)", erklaeren, "leise", "auto_awesome",
          "Häufungen von der lokalen KI einordnen lassen (nur Zählungen, keine Namen, keine Beträge)")


async def _auswertung_excel(a) -> None:
    from nicegui import run

    from . import seiten

    von = getattr(a, "gr_aw_von", f"{date.today().year}-01")
    bis = getattr(a, "gr_aw_bis", f"{date.today():%Y-%m}")
    try:
        text, pfad = await run.io_bound(gm.excel_speichern, von, bis, _sts(a))
    except Exception as exc:                            # noqa: BLE001
        from .export_ziel import meldung

        a.toast(meldung(exc) if isinstance(exc, PermissionError) else f"Nicht gespeichert: {exc}", fehler=True)
        return
    a.toast(text if seiten._datei_oeffnen(str(pfad)) else f"{text} – {pfad}", rueck=False)


def _malus_einstellungen(a, darf_aendern: bool) -> None:
    """4.9: Malus-Katalog, Vier-Augen-Prinzip, Verwarnstufe."""
    e = a.daten["e"]
    ui.label("Malus-Katalog").classes("m-abschnitt")
    ui.label("Richtwerte – was im Vertrag mit der Reinigungsfirma steht, geht vor. Prozent = Anteil der Raumkosten "
             "(Basis oben). Änderungen gelten für neue Vorschläge.").classes("m-zweite").style("white-space:normal")
    zeilen = []
    sp = "90px minmax(200px,1fr) 130px 170px 100px 70px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for t in ("Code", "Text", "Kategorie", "Art", "Wert", "aktiv"):
            ui.label(t)
    for k in gm.katalog(e) + [{"code": "", "text": "", "kategorie": "", "art": "fix", "wert": "", "aktiv": True}]:
        with ui.element("div").style(f"display:grid;grid-template-columns:{sp};gap:6px;margin:3px 0"):
            zeilen.append({"code": ui.input(value=k["code"]).props("dense outlined dark"),
                           "text": ui.input(value=k["text"]).props("dense outlined dark"),
                           "kategorie": ui.input(value=k["kategorie"]).props("dense outlined dark"),
                           "art": ui.select(gm.ARTEN, value=k["art"]).props(PROP),
                           "wert": ui.input(value=str(k["wert"]).replace(".", ",")).props("dense outlined dark"),
                           "aktiv": ui.checkbox(value=k.get("aktiv", True))})
    va = ui.switch("Vier-Augen-Prinzip: eigenen Vorschlag nicht selbst freigeben", value=bool(e.get("malus_vier_augen"))
                   ).props("dense color=primary")
    vs = ui.switch("Von Hand angelegte Reklamationen: erst verwarnen (Nachfrist), dann Malus-Vorschlag",
                   value=bool(e.get("verwarnstufe"))).props("dense color=primary")

    async def speichern():
        await a.aendern_leicht(gr.einstellungen_speichern, {
            "malus_katalog": [{k: (z[k].value if k != "wert" else str(z[k].value or "").replace(",", "."))
                               for k in z} for z in zeilen],
            "malus_vier_augen": bool(va.value), "verwarnstufe": bool(vs.value)})
    if darf_aendern:
        knopf("Katalog speichern", speichern, "primaer", "save")


# ---- 4.11: Rückmeldung per Formular, Mail ------------------------------------------------------------------------------

def _empfaenger_block(a, t: dict) -> None:
    rm = grm.einstellung(a.daten["e"])
    if not rm["empfaenger"]:
        return
    tid = t["id"]
    ui.label("Empfänger (Mail mit persönlichem Antwort-Link)").classes("m-abschnitt")
    em = ui.select({x["id"]: f"{x['name']} ({grm.ARTEN[x['art']]})" for x in rm["empfaenger"]},
                   value=[e for e in t.get("empfaenger") or [] if e in {x["id"] for x in rm["empfaenger"]}],
                   multiple=True).classes("m-feld").props(PROP + " use-chips")

    async def setzen():
        if await a.aendern_leicht(grm.empfaenger_setzen, tid, list(em.value or [])):
            ticket_detail(a, tid)
    knopf("Empfänger speichern", setzen, "leise", "group")
    if t.get("mail_offen"):
        if rm["auto_mail"]:
            ui.label("Benachrichtigung wird im nächsten Takt (≤ 5 Min.) über Outlook gesendet.").classes("m-zweite")
        else:
            faellig = [m for m in grm.mails_faellig({"tickets": [t]}, a.daten["e"], a.daten["raeume"])]
            ui.label("Benachrichtigung bereit – automatisches Senden ist aus. Text kopieren und selbst senden:"
                     ).classes("m-zweite").style("white-space:normal")
            for m in faellig:
                with ui.expansion(f"Mail an {m['an']}").classes("m-zweite"):
                    ui.label(m["betreff"]).classes("m-name")
                    ui.label(m["text"]).classes("m-zweite").style("white-space:pre-wrap")
                    knopf("Text kopieren", lambda m=m: ui.clipboard.write(f"{m['betreff']}\n\n{m['text']}"),
                          "leise", "content_copy")

            async def gesendet():
                if await a.aendern_leicht(grm.als_gesendet, tid):
                    ticket_detail(a, tid)
            knopf("Als gesendet markieren", gesendet, "leise", "mark_email_read")
    for m in (t.get("mails") or [])[-3:]:
        ui.label(f"Mail {_zeit(m['zeit'])} an {m['an']}: " + ("gesendet" if m["ok"] else f"nicht gesendet – {m['fehler']}")
                 ).classes("m-zweite" + ("" if m["ok"] else " m-warn")).style("white-space:normal")


def rm_pruefen_panel(a) -> None:
    offen = [x for x in a.daten["v"].get("rm_pruefen", []) if not x.get("erledigt")]

    def bauen():
        ui.label("Formular-Antworten, die nicht automatisch übernommen wurden (Code passt nicht, Ticket unbekannt) oder "
                 "die Vorgesetzte sehen sollten (Terminvorschlag, „nicht möglich“).").classes("m-ptext").style(
            "white-space:normal")
        if not offen:
            leer("Nichts zu prüfen.")
        for x in sorted(offen, key=lambda x: x["zeit"], reverse=True):
            with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr auto"):
                with ui.element("div"):
                    ui.label(f"{x.get('ticket') or '?'} · {x['grund']}").classes("m-name").style("white-space:normal")
                    r = x.get("roh") or {}
                    ui.label(f"{_zeit(x['zeit'])} · {r.get('name', '')} · {r.get('aktion_text', '')}"
                             + (f" · {r['termin']}" if r.get("termin") else "")
                             + (f" · „{r['text']}“" if r.get("text") else "")).classes("m-zweite").style(
                        "white-space:normal")
                with ui.element("div").classes("m-paktionen").style("margin:0"):
                    if x.get("ticket") and any(t["id"] == x["ticket"] for t in a.daten["v"]["tickets"]):
                        knopf("Ticket", lambda x=x: ticket_detail(a, x["ticket"]), "leise", "open_in_new")

                    async def ok(x=x):
                        if await a.aendern_leicht(grm.pruefen_erledigt, x["id"]):
                            a.panel_zu()
                    knopf("Geprüft", ok, "primaer", "check")

    a.panel(f"Rückmeldungen zu prüfen ({len(offen)})", bauen)


def _rueckmeldung_einstellungen(a, darf_aendern: bool) -> None:
    """4.11: Microsoft Forms (Link mit NR/CODE), Empfänger, Mails, Antwortdatei (je PC)."""
    rm = grm.einstellung(a.daten["e"])
    ui.label("Rückmeldung per Microsoft Forms (Reinigungsfirma und interne Leute ohne INNternat)").classes("m-abschnitt")
    with ui.element("div").classes("m-zweite").style("white-space:normal;max-width:950px"):
        ui.label("1. In Microsoft Forms ein Formular „Rückmeldung Reinigung“ anlegen – Einstellungen: „Jeder kann "
                 "antworten“. Fragen genau so (Reihenfolge egal):").style("margin:2px 0")
        for f, h in grm.FRAGEN:
            ui.label(f"   • {f} – {h}").style("margin:0 0 0 16px")
        for i, tx in enumerate((
                "„…“ → „Vorausgefüllten Link abrufen“: bei „Ticket-Nr.“ NR und bei „Code“ CODE eintragen, Link kopieren "
                "und unten einfügen.",
                "In Forms → Antworten → „In Excel öffnen“; die Excel-Datei in OneDrive auf einem PC synchronisieren und "
                "ihren Pfad unten eintragen – INNternat liest sie alle 5 Minuten.",
                "Empfänger eintragen (Reinigungsfirma, Hausmeister …). Jeder bekommt je Ticket seinen eigenen Link – "
                "INNternat erkennt am Code, wer geantwortet hat."), 2):
            ui.label(f"{i}. {tx}").style("margin:2px 0")
    lk = ui.input("Vorausgefüllter Forms-Link (mit NR und CODE)", value=rm["link"]).classes("m-feld").props(
        "dense outlined dark clearable").style("max-width:900px;width:100%")
    zeilen = []
    sp = "minmax(160px,1fr) minmax(200px,1.2fr) 190px 220px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for tx in ("Name", "E-Mail", "Art", "Standorte (leer = alle)"):
            ui.label(tx)
    for x in rm["empfaenger"] + [{"id": "", "name": "", "mail": "", "art": "firma", "standorte": []}]:
        with ui.element("div").style(f"display:grid;grid-template-columns:{sp};gap:6px;margin:3px 0"):
            zeilen.append({"id": x["id"], "name": ui.input(value=x["name"]).props("dense outlined dark"),
                           "mail": ui.input(value=x["mail"]).props("dense outlined dark"),
                           "art": ui.select(grm.ARTEN, value=x["art"]).props(PROP),
                           "standorte": ui.select(gr.STANDORTE, value=x["standorte"], multiple=True).props(
                               PROP + " use-chips")})
    au = ui.switch("Mails automatisch über Outlook senden (klassisches Outlook muss auf dem PC laufen)",
                   value=rm["auto_mail"]).props("dense color=primary")
    ma = ui.switch("Antworten direkt per Mail erlauben (die Mail sagt dann „einfach antworten“)",
                   value=rm["mail_antwort"]).props("dense color=primary")
    ab = ui.input("Absender-Postfach (freiwillig, z. B. ein Gruppenpostfach)", value=rm["absender"]).classes(
        "m-feld").props("dense outlined dark").style("max-width:500px")

    async def speichern():
        await a.aendern_leicht(grm.speichern, {
            "link": lk.value or "", "auto_mail": bool(au.value), "absender": ab.value or "",
            "mail_antwort": bool(ma.value),
            "empfaenger": [{"id": z["id"], "name": z["name"].value, "mail": z["mail"].value, "art": z["art"].value,
                            "standorte": list(z["standorte"].value or [])} for z in zeilen]})
    if darf_aendern:
        knopf("Rückmeldung speichern", speichern, "primaer", "save")
    if gz.hat("vorgesetzt"):
        pf = ui.input("Antwortdatei auf diesem PC (Excel aus Forms, mit OneDrive synchronisiert)",
                      value=grm.antwortdatei()).classes("m-feld").props("dense outlined dark clearable").style(
            "max-width:900px;width:100%")

        async def datei():
            await a.aendern_leicht(grm.antwortdatei_setzen, pf.value or "")
        knopf("Antwortdatei speichern", datei, "leise", "save")
        from . import gr_mail_antwort as gma                    # 4.21: Mail-Antworten aus Outlook lesen

        ui.label("Mail-Antworten: Outlook-Ordner, in dem die Antworten ankommen – z. B. „Posteingang“ oder "
                 "„Gruppenpostfach/Posteingang“. Nur auf einem PC eintragen, auf dem Outlook läuft; INNternat liest "
                 "die Mails nur (nichts wird verschoben oder als gelesen markiert).").classes("m-zweite").style(
            "white-space:normal;max-width:900px")
        mo = ui.input("Outlook-Ordner für Mail-Antworten auf diesem PC", value=gma.ordner()).classes("m-feld").props(
            "dense outlined dark clearable").style("max-width:900px;width:100%")

        async def mordner():
            await a.aendern_leicht(gma.ordner_setzen, mo.value or "")
        knopf("Ordner speichern", mordner, "leise", "save")
