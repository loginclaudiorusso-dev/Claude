"""4.22: Reinigung → Reinigungskosten – die zusammengeführte Monatsaufstellung (Internat + Gebäudereinigung),
Kostensätze, Excel, Monat abschließen. Rechnung in ``reinigungskosten_kern``."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from .ui_bausteine import knopf, leer

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
FARBE = {"gezaehlt": "ok", "nachtrag": "ok", "offen": "warn", "abnahme": "warn", "prognose": "", "entfallen": "",
         "satz_fehlt": "krit"}
PROP = 'dense outlined dark options-dense popup-content-class="m-popup"'


def _eur(x) -> str:
    from . import gebaeudereinigung_kern as gr

    return gr.eur(x) if x not in ("", None) else "–"


def _d(s: str) -> str:
    try:
        return f"{date.fromisoformat(s[:10]):%d.%m.%Y}"
    except (TypeError, ValueError):
        return s or ""


def _standorte(a) -> list[str]:
    """4.24: Standort aus der Auswahl (Standard: der aktive Standort); „alle“ = alle drei."""
    from . import standort_kern

    w = getattr(a, "rk_standort", "") or standort_kern.aktiv().kurz
    return list(standort_kern.STANDORTE) if w == "alle" else [w]


def daten(a):
    """Im Hintergrund: eigene Planleistungen auffrischen, wenn sie älter als eine Stunde sind; dann rechnen."""
    from . import gr_zugriff as gz
    from . import internat_reinigung as ir
    from . import reinigung_austausch as ra
    from . import reinigungskosten_kern as rk
    from . import standort_kern

    if not gz.hat("vorgesetzt"):
        return None
    monat = getattr(a, "rk_monat", None) or f"{a.heute:%Y-%m}"
    akt = standort_kern.aktiv().kurz
    g = ra.lesen(ra.PLAN.format(st=akt), ra.pruefen_plan)
    if g.quelle != "aktuell" or (g.alter_stunden() or 99) > 1:
        try:
            ir.ablegen()
        except Exception:                              # noqa: BLE001 – dann bleibt der letzte Stand
            pass
    from . import rechnungspruefung_kern as rpk

    try:
        rechnungen = rpk.fuer(monat, _standorte(a))
    except ValueError:                                 # gerade gesperrt: die Seite geht trotzdem auf
        rechnungen = []
    return {"rechnungen": rechnungen, "monat": monat, "auf": rk.aufstellung(monat, _standorte(a), a.heute), "saetze": rk.saetze(monat)}


def zeichnen(a) -> None:
    from . import gr_zugriff as gz
    from . import reinigungskosten_kern as rk

    d = a.daten
    with a.inhalt, ui.element("div").style("padding:8px 16px 24px"):
        if d is None:
            leer("Die Reinigungskosten sind nur mit dem Recht „Gebäudereinigung: Kosten, Abrechnung, Malus“ "
                 "(Vorgesetzte/r) sichtbar.")
            return
        auf = d["auf"]
        j, mo = int(d["monat"][:4]), int(d["monat"][5:7])
        with ui.element("div").classes("m-paktionen").style("align-items:center;flex-wrap:wrap"):
            def wechseln(x: int):
                jj, mm = j + (mo + x - 1) // 12, (mo + x - 1) % 12 + 1
                a.rk_monat = f"{jj}-{mm:02d}"
                return a.laden(voll=False)
            knopf("", lambda: wechseln(-1), "leise", "chevron_left", "Vormonat")
            ui.label(f"{MONATE[mo - 1]} {j}").classes("m-titel")
            knopf("", lambda: wechseln(1), "leise", "chevron_right", "Folgemonat")
            from . import standort_kern

            wahl = {k: s.name for k, s in standort_kern.STANDORTE.items()} | {"alle": "Alle Standorte"}
            aktuell = getattr(a, "rk_standort", "") or standort_kern.aktiv().kurz

            def umschalten(e):
                a.rk_standort = e.value or ""
                return a.laden(voll=False)
            ui.select(wahl, value=aktuell, label="Standort", on_change=umschalten).classes("m-feld").props(
                PROP).style("width:210px;flex:none")
            knopf("Excel", lambda: _excel(a, d["monat"], auf.standorte), "leise", "download",
                  "Übersicht und alle Positionen als Excel")
            from . import rechnungspruefung_ui as rpu

            rpu.hochladen_knopf(a, d["monat"], auf.standorte)                            # 4.30
            knopf("Kostensätze", lambda: saetze_panel(a, d["saetze"], d["monat"]), "leise", "tune",
                  "Sätze für Grundreinigung, Wasserhygiene, Sonderreinigung")
            offen = [st for st in auf.standorte if st not in auf.geschlossen]           # 4.27: je Standort
            if len(auf.geschlossen) == 1 and len(auf.standorte) == 1:
                ui.label(f"Abgeschlossen am {_d(auf.abgeschlossen.get('am', ''))} von "
                         f"{auf.abgeschlossen.get('von', '')}").classes("m-kstufe ok")
                if gz.hat("admin"):
                    knopf("Abschluss aufheben", lambda: a.aendern_leicht(rk.abschluss_aufheben, d["monat"],
                                                                          auf.standorte[0]), "leise",
                          "lock_open", "Nur bei Fehlern – danach wird der Monat für diesen Standort neu gerechnet")
            elif d["monat"] < f"{a.heute:%Y-%m}":
                if auf.geschlossen:
                    ui.label("Abgeschlossen: " + ", ".join(auf.geschlossen) + (f" · offen: {', '.join(offen)}"
                                                                               if offen else "")).classes(
                        "m-kstufe " + ("warn" if offen else "ok"))
                if offen:
                    knopf("Monat abschließen" + (f" ({', '.join(offen)})" if len(auf.standorte) > 1 else ""),
                          lambda: a.aendern_leicht(rk.abschliessen, d["monat"], offen), "primaer", "lock",
                          "Aufstellung je Standort einfrieren – später Bestätigtes kommt als Nachtrag in den nächsten "
                          "offenen Monat")
        ui.label("Gebäudereinigung: " + auf.stand_reinigung).classes(
            "m-zweite" + (" m-warn-text" if not auf.reinigung_da or "älter" in auf.stand_reinigung
                          or "Kopie" in auf.stand_reinigung else ""))
        for st, s in auf.stand_internat.items():
            ui.label(f"Internat {st}: {s}").classes("m-zweite" + (" m-warn-text" if "noch keine" in s or "älter" in s
                                                                    else ""))
        fehlen = rk.fehlende_saetze(auf)
        for h in auf.hinweise:
            if fehlen and h.startswith("Für einige Leistungen fehlt ein Kostensatz"):
                continue                               # 4.26.1: steht genauer im Kasten darunter
            ui.label(h).classes("m-warn-text").style("white-space:normal")
        if fehlen:
            _fehlende_saetze(a, fehlen, d["saetze"], d["monat"])
        if getattr(a, "rk_rechnung", None):
            rpu.pruefung(a, auf)
        else:
            rpu.liste(a, d["rechnungen"])
        _uebersicht(auf)
        _positionen(auf)


def _fehlende_saetze(a, fehlen: list[tuple[str, int]], s: dict, monat: str) -> None:
    """4.26.1: Welche Kostensätze fehlen – mit Weg zum Eintragen bzw. zur Kalkulationsmappe."""
    from . import gr_zugriff as gz

    with ui.element("div").classes("m-hinweisbox m-rk-fehlt").style("margin:10px 0 0"):
        ui.label("Diese Kostensätze fehlen noch – die Positionen zählen deshalb nicht im Gesamtbetrag:").style(
            "font-weight:600;white-space:normal")
        with ui.element("ul").style("margin:6px 0 8px 18px;padding:0"):
            for text, n in fehlen:
                with ui.element("li"):
                    ui.label(f"{text} ({n} {'Position' if n == 1 else 'Positionen'})")
        with ui.element("div").style("display:flex;gap:8px;flex-wrap:wrap;align-items:center"):
            if gz.hat("admin"):
                knopf("Kostensätze eintragen oder aus Kalkulationsmappe übernehmen …", lambda: saetze_panel(a, s, monat),
                      "primaer", "upload_file", "Öffnet die Kostensätze – oben der Import aus der Kalkulationsmappe")
            else:
                knopf("Kostensätze ansehen", lambda: saetze_panel(a, s, monat), "leise", "tune")
                ui.label("Eintragen kann nur, wer in der Gebäudereinigung Admin ist.").classes("m-zweite")


def _uebersicht(auf) -> None:
    from . import reinigungskosten_kern as rk

    sp = "minmax(220px,1.6fr) 130px 130px 130px 90px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp};margin-top:10px"):
        for t in ("", "abgerechnet", "offen", "Prognose", "ohne Satz"):
            ui.label(t)
    for b, titel in rk.BLOECKE.items():
        minus = b in rk.MINUS
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(("− " if minus else "+ ") + titel).classes("m-name")
            wert = rk.D(auf.summen.get(b))             # 4.28.1: überwiegt die Gutschrift, steht ein Plus davor
            ui.label((("− " if wert > 0 else "+ ") if minus and wert else "") + _eur(str(abs(wert)) if minus else str(
                auf.summen.get(b)))).classes("m-mono")
            ui.label(_eur(auf.offen.get(b)) if rk.D(auf.offen.get(b)) else "").classes("m-mono m-zweite")
            ui.label(_eur(auf.prognose.get(b)) if rk.D(auf.prognose.get(b)) else "").classes("m-mono m-zweite")
            ui.label(str(auf.fehlt.get(b) or "")).classes("m-mono" + (" m-warn-text" if auf.fehlt.get(b) else ""))
    with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp};font-weight:700"):
        ui.label("= Gesamt")
        ui.label(_eur(auf.gesamt)).classes("m-mono")
    ui.label("Unterhaltsreinigung Zimmer: je bewohnter Woche; Liegenschaft aus dem Raumbuch ohne Zimmer. "
             "Grundreinigung zählt, sobald sie in der Reinigungsliste abgehakt oder von der Gebäudereinigung "
             "bestätigt ist; Wasserhygiene laut Plan (vergangene Spültermine); Sonderreinigung nach Abnahme. "
             "„offen“ = noch nicht erledigt/abgenommen, „Prognose“ = laut Planung, „ohne Satz“ = Kostensatz fehlt. "
             "Malus nur, wenn von Vorgesetzten freigegeben.").classes("m-zweite").style("white-space:normal;margin-top:4px")


def _positionen(auf) -> None:
    from . import reinigungskosten_kern as rk

    sp = "104px 70px minmax(80px,.7fr) minmax(150px,1fr) minmax(160px,2fr) 56px 90px 100px 160px"
    for b, titel in rk.BLOECKE.items():
        zs = [z for z in auf.zeilen if z.block == b]
        if not zs:
            continue
        with ui.expansion(f"{titel} · {len(zs)} Positionen", icon="receipt_long").classes("m-exp").style(
                "margin-top:6px"):
            with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                for t in ("Datum", "Standort", "Zimmer / Raum", "Kennung", "Leistung", "Menge", "Satz", "Betrag",
                          "Status"):
                    ui.label(t)
            for z in zs:
                with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                    ui.label(_d(z.datum)).classes("m-mono")
                    ui.label(z.standort).classes("m-mono")
                    ui.label(z.ort).classes("m-mono").style("white-space:normal")
                    ui.label(z.kennung.replace("|", " · ")).classes("m-mono m-zweite").style(
                        "white-space:normal;word-break:break-word")
                    ui.label(z.text).classes("m-zweite").style("white-space:normal")
                    ui.label(str(z.menge)).classes("m-mono")
                    ui.label(_eur(z.satz) if z.satz else "").classes("m-mono m-zweite")
                    ui.label(_eur(z.betrag) if z.betrag else "Satz fehlt").classes(
                        "m-mono" + ("" if z.betrag else " m-warn-text"))
                    ui.label(rk.STATUS.get(z.status, z.status)).classes(f"m-kstufe {FARBE.get(z.status, '')}")


async def _excel(a, monat: str, standorte: list[str]) -> None:
    from . import reinigungskosten_kern as rk
    from . import seiten

    try:
        text, pfad = await run.io_bound(rk.excel_speichern, monat, standorte)
    except (PermissionError, ValueError, OSError) as exc:
        a.toast(f"Nicht gespeichert: {exc}", fehler=True)
        return
    a.toast(text if seiten._datei_oeffnen(str(pfad)) else f"{text} – {pfad}", rueck=False)


# ---- Kostensätze -----------------------------------------------------------------------------------------------------

def _preis_da(s: dict) -> bool:
    return bool(s["unterhalt"]["satz"] or s["wasserhygiene"]["preis"] or any(s["grundreinigung"]["saetze"].values()))


def _ab_feld(a, s: dict, monat: str):
    """4.27: Ab wann die eingegebenen Preise gelten – berichtigen oder neuer Preisstand ab einem Monat."""
    from . import reinigungskosten_kern as rk

    wahl = {s["ab"]: f"Stand „{rk.stand_text(s['ab'])}“ berichtigen"}
    n = a.heute.year * 12 + a.heute.month - 1
    monate = {f"{x // 12}-{x % 12 + 1:02d}" for x in range(n - 12, n + 13)} | {monat}
    for m in sorted(monate):
        wahl.setdefault(m, f"Neue Preise ab {MONATE[int(m[5:7]) - 1]} {m[:4]}")
    return ui.select(wahl, value=monat if _preis_da(s) else s["ab"], label="Preise gelten").classes("m-feld").props(PROP)


def _preisstaende(a, s: dict, darf: bool) -> None:
    from . import reinigungskosten_kern as rk

    st = rk.preisstaende()
    if len(st) < 2:
        return
    ui.label("Preisstände").classes("m-abschnitt")
    for ab in reversed(st):
        with ui.element("div").classes("m-paktionen m-rk-stand").style("align-items:center"):
            ui.label(rk.stand_text(ab) + (" – hier angezeigt" if ab == s["ab"] else "")).classes("m-name").style("flex:1")
            if ab != s["ab"]:
                knopf("Ansehen", lambda ab=ab: saetze_panel(a, rk.saetze("0" if ab == rk.ANFANG else ab),
                                                            f"{a.heute:%Y-%m}" if ab == rk.ANFANG else ab), "leise")
            if darf and ab != rk.ANFANG:
                async def weg(ab=ab):
                    if await a.aendern_leicht(rk.preisstand_loeschen, ab):
                        a.panel_zu()
                knopf("Löschen", weg, "leise", "delete", "Danach gilt wieder der Preisstand davor")


def saetze_panel(a, s: dict, monat: str = "") -> None:
    monat = monat or f"{a.heute:%Y-%m}"

    from . import gr_zugriff as gz
    from . import internat_reinigung as ir
    from . import reinigungskosten_kern as rk

    def k(w: str) -> str:
        return (w or "").replace(".", ",")

    def bauen():
        darf = gz.hat("admin")
        ui.label("Gelten für alle Standorte. Leer = Satz fehlt (die Leistung wird gezählt, aber nicht berechnet). "
                 "Ändern dürfen Admins.").classes("m-ptext")
        ui.label(f"Angezeigt: Preise {rk.stand_text(s['ab'])}.").classes("m-name")
        ab = _ab_feld(a, s, monat)
        ui.label("Der Monat gilt für alle Preise unten. „Berichtigen“ ändert auch zurückliegende offene Monate. Regeln (Tage, Zählweise, Schalter, Raumgruppen) gelten immer "
                 "für alle offenen Monate. Abgeschlossene Monate ändern sich nie.").classes("m-zweite").style(
            "white-space:normal")
        _preisstaende(a, s, darf)
        ui.label("Unterhaltsreinigung").classes("m-abschnitt")                     # 4.25
        ui.label("Zimmer: 1× pro Woche, wenn das Zimmer in der Woche an mindestens einem Tag bewohnt ist (eine Woche "
                 "mit Grundreinigung zählt nicht). Liegenschaft: Raumbuch der Gebäudereinigung ohne die Zimmer.").classes(
            "m-zweite").style("white-space:normal")
        uh = ui.input("€ je Zimmer und Woche", value=k((s.get("unterhalt") or {}).get("satz", ""))).classes(
            "m-feld").props("dense outlined dark")
        try:
            from . import gebaeudereinigung_kern as gr

            rgs = gr.raumbuch()["raumgruppen"]
        except Exception:                              # noqa: BLE001
            rgs = {}
        zrg = None
        if rgs:
            zrg = ui.select({c: f"{c} – {v.get('bezeichnung', c)}" for c, v in sorted(rgs.items())},
                            value=sorted(rk.zimmer_raumgruppen(rgs, s)), multiple=True,
                            label="Raumgruppen im Raumbuch, die Zimmer sind").classes("m-feld").props(
                PROP + " use-chips")
        ui.label("Grundreinigung (jede beauftragte Reinigung aus der Reinigungsliste)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(2,minmax(160px,1fr));gap:8px"):
            gr_f = {kat: ui.input(f"{t} €", value=k(s["grundreinigung"]["saetze"].get(kat, ""))).classes(
                "m-feld").props("dense outlined dark") for kat, t in ir.KATEGORIEN.items()}
            zw = ui.select(ir.ZAEHLWEISE, value=s["grundreinigung"]["zaehlweise"], label="Zählweise").classes(
                "m-feld").props(PROP)
        ui.label("Wasserhygiene (Spülung bei Leerstand)").classes("m-abschnitt")
        w = s["wasserhygiene"]
        with ui.element("div").style("display:grid;grid-template-columns:repeat(3,minmax(120px,1fr));gap:8px"):
            sw = ui.number("leer ab (Tage)", value=w["schwelle_tage"], min=1, max=365, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            iv = ui.number("danach alle (Tage)", value=w["intervall_tage"], min=1, max=90, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            ws_ = ui.input("€ je Stunde (Vertrag)", value=k(w.get("stundensatz", ""))).classes("m-feld").props(
                "dense outlined dark")
            wm = ui.number("Minuten je Zimmer und Spülung", value=w.get("minuten") or 0, min=0, max=240, step=1,
                           format="%d").classes("m-feld").props("dense outlined dark")
            pr = ui.input("€ je Spülung (oder aus Stunde × Minuten)", value=k(w["preis"])).classes("m-feld").props(
                "dense outlined dark")
            prg = ui.input("€ je Spülung Gästezimmer (leer = wie oben)", value=k(w.get("preis_gaeste", ""))).classes(
                "m-feld").props("dense outlined dark")
        fb = ui.switch("Zimmer mit Bad über den Flur nicht zählen", value=w["flurbad_ausnehmen"]).props("dense")
        ui.label("Sonderreinigung (Tickets ohne eigenen Preis)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(2,minmax(160px,1fr));gap:8px"):
            so_std = ui.input("Standard € je Ticket", value=k(s["sonder"]["standard"])).classes("m-feld").props(
                "dense outlined dark")
            so = {kat: ui.input(f"{t} €", value=k(s["sonder"]["je_kategorie"].get(kat, ""))).classes(
                "m-feld").props("dense outlined dark") for kat, t in rk.SONDER_KATEGORIEN.items()}
        ui.label("Regeln").classes("m-abschnitt")
        wp = ui.switch("Wasserhygiene laut Plan abrechnen (vergangene Spültermine zählen ohne Bestätigung; "
                       "„entfallen“ in der Gebäudereinigung zählt nicht)", value=s.get("wh_laut_plan", True)).props("dense")
        nb = ui.switch("Grundreinigung nur abrechnen, wenn erledigt – in der Reinigungsliste des Internats abgehakt "
                       "oder von der Gebäudereinigung bestätigt",
                       value=s["nur_bestaetigt"]).props("dense")
        na = ui.switch("Sonderreinigung erst nach Abnahme „in Ordnung“ abrechnen",
                       value=s["sonder_nach_abnahme"]).props("dense")

        async def speichern():
            if await a.aendern_leicht(rk.saetze_setzen, {
                    "unterhalt": {"satz": uh.value or ""},
                    **({"zimmer_raumgruppen": list(zrg.value or [])} if zrg is not None else {}),
                    "grundreinigung": {"saetze": {kat: f.value or "" for kat, f in gr_f.items()},
                                       "zaehlweise": zw.value},
                    "wasserhygiene": {"schwelle_tage": int(sw.value or 0), "intervall_tage": int(iv.value or 0),
                                      "preis": pr.value or "", "flurbad_ausnehmen": bool(fb.value),
                                      "preis_gaeste": prg.value or "", "stundensatz": ws_.value or "",
                                      "minuten": int(wm.value or 0)},
                    "sonder": {"standard": so_std.value or "", "je_kategorie": {kat: f.value or ""
                                                                                for kat, f in so.items()}},
                    "nur_bestaetigt": bool(nb.value), "sonder_nach_abnahme": bool(na.value),
                    "wh_laut_plan": bool(wp.value)}, ab.value):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            if darf:
                knopf("Speichern", speichern, "primaer", "save")
            knopf("Schließen", a.panel_zu, "leise")

    def oben():
        if not gz.hat("admin"):
            return
        import tempfile
        import uuid
        from pathlib import Path

        ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

        async def hochgeladen(e):
            f = e.files[0] if hasattr(e, "files") else e.file
            ordner.mkdir(parents=True, exist_ok=True)
            ziel = ordner / "kalkulation.xlsx"
            await f.save(ziel)
            up.reset()
            await kalkulation_vorschau(a, ziel, s, monat)
        up = ui.upload(auto_upload=True, on_upload=hochgeladen).props('accept=".xlsx,.xlsm"').classes("hidden")
        knopf("Aus Kalkulationsmappe übernehmen …", lambda: up.run_method("pickFiles"), "", "upload_file",
              "Preise aus der Kalkulationsmappe des Reinigungsvertrags (Sonderleistungen, Raumlisten) übernehmen")

    def alles():
        oben()
        bauen()
    a.panel("Kostensätze der Reinigung", alles)


async def kalkulation_vorschau(a, pfad, s: dict, monat: str) -> None:
    """4.26: Werte aus der Kalkulationsmappe zeigen – erst nach „Übernehmen“ wird gespeichert."""
    from . import kalkulation_import as ki
    from . import reinigungskosten_kern as rk
    from . import standort_kern

    st = getattr(a, "rk_kalk_standort", "GS")
    try:
        kal = await run.io_bound(ki.lesen, pfad, st)
    except ValueError as exc:
        a.toast(str(exc), fehler=True, rueck=False)
        return
    zustand = {"minuten": int(s["wasserhygiene"].get("minuten") or 5)}

    def e(x: str) -> str:
        return _eur(x) + (f" ({x.replace('.', ',')} €)" if x and len(x.split(".")[-1]) > 2 else "") if x else "– nicht gefunden"

    def bauen():
        ui.label("Gefunden in der Kalkulationsmappe. Gespeichert wird erst mit „Übernehmen“; Mieter-Apartments und "
                 "die übrigen Einstellungen bleiben, wie sie sind.").classes("m-ptext")
        name = standort_kern.STANDORTE.get(st).name if st in standort_kern.STANDORTE else st

        async def anderer(ev):
            a.rk_kalk_standort = ev.value
            await kalkulation_vorschau(a, pfad, s, monat)
        ui.select({k: v.name for k, v in standort_kern.STANDORTE.items()}, value=st,
                  label="Unterhaltsreinigung berechnen aus den Zimmern von", on_change=anderer).classes(
            "m-feld").props(PROP)
        for titel, wert in (("Grundreinigung (Auszug / vor Einzug)", e(kal.grund)),
                            ("  + Betten beziehen", e(kal.betten)), ("  + Service-Zimmer", e(kal.service)),
                            ("Grundreinigung Gästezimmer", e(kal.gaeste)),
                            ("Wasserhygiene je Stunde", e(kal.wh_stunde)),
                            (f"Unterhaltsreinigung je Zimmer und Woche (Ø {name})", e(kal.uhr_satz))):
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:minmax(0,1fr) 220px"):
                ui.label(titel).classes("m-name" if not titel.startswith("  ") else "m-zweite").style(
                    "white-space:normal")
                ui.label(wert).classes("m-mono")
        if kal.zimmer:
            ui.label(f"Ø aus {kal.zimmer} Teilnehmerzimmern in der Kalkulation (Ø {kal.flaeche_schnitt.replace('.', ',')} "
                     f"m², Fläche ÷ Leistung × Stundensatz){f'; {kal.ohne_reinigung} mit „keine Reinigung“ nicht gezählt' if kal.ohne_reinigung else ''}. "
                     "Abgerechnet werden nur die belegten Zimmer aus INNternat – je Woche ein Satz.").classes(
                "m-zweite").style("white-space:normal")
        mi = ui.number("Minuten Wasserhygiene je Zimmer und Spülung", value=zustand["minuten"], min=1, max=240,
                       step=1, format="%d").classes("m-feld").props("dense outlined dark")
        ab = _ab_feld(a, s, monat)
        if kal.fehlt:
            ui.label("Nicht gefunden: " + ", ".join(kal.fehlt)).classes("m-warn-text")

        async def uebernehmen():
            werte = ki.saetze_werte(kal, rk.saetze("0" if ab.value == rk.ANFANG else ab.value), int(mi.value or 0))
            if await a.aendern_leicht(rk.saetze_setzen, werte, ab.value):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", uebernehmen, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Kostensätze aus der Kalkulationsmappe", bauen)
