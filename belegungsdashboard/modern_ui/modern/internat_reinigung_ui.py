"""4.16: Gebäudereinigung → Kostenermittlung: Wasserhygiene (Leerstandsspülung) und Grundreinigung nach Auszügen je
Monat und Standort, mit Aufschlüsselung; dazu der Einstellungsblock."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from .ui_bausteine import knopf, leer

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]


def _eur(x) -> str:
    from . import gebaeudereinigung_kern as gr

    return gr.eur(x) if x not in ("", None) else "–"


def _d(s: str) -> str:
    try:
        return f"{date.fromisoformat(s):%d.%m.}"
    except (TypeError, ValueError):
        return s or ""


def block(a, standorte: list[str]) -> None:
    from . import gebaeudereinigung_kern as gr
    from . import internat_reinigung as ir
    from .kern import kurz

    m = getattr(a, "gr_monat", None) or f"{a.heute:%Y-%m}"
    j, mo = int(m[:4]), int(m[5:7])
    wh_e, gr_e, in_abr = ir.einstellungen(monat=m)             # 4.22: Sätze aus Reinigung → Reinigungskosten
    ui.label("Internat: Wasserhygiene und Grundreinigung").classes("m-abschnitt")
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        def wechseln(d: int):
            jj, mm = j + (mo + d - 1) // 12, (mo + d - 1) % 12 + 1
            a.gr_monat = f"{jj}-{mm:02d}"
            return a.laden(voll=False)
        knopf("", lambda: wechseln(-1), "leise", "chevron_left", "Vormonat")
        ui.label(f"{MONATE[mo - 1]} {j}").classes("m-titel")
        knopf("", lambda: wechseln(1), "leise", "chevron_right", "Folgemonat")

        async def neu():
            try:
                await run.io_bound(ir.ablegen)
            except Exception as exc:          # noqa: BLE001
                a.toast(f"Nicht gerechnet: {exc}", fehler=True)
                return
            a.toast("Neu gerechnet (aktiver Standort)", rueck=False)
            await a.laden(voll=False)
        knopf("Jetzt neu rechnen", neu, "leise", "refresh", "Werte des aktiven Standorts sofort neu rechnen "
              "(sonst alle 15 Minuten)")
    ui.label(f"Wasserhygiene: Zimmer leer ab {wh_e['schwelle_tage']} Tagen → Spülung, danach alle "
             f"{wh_e['intervall_tage']} Tage" + (f" · {gr.eur(wh_e['preis'])} je Spülung" if wh_e["preis"] else
                                                 " · ohne Preis (nur Anzahl)")
             + (" · Zimmer mit Bad über den Flur nicht gezählt" if wh_e["flurbad_ausnehmen"] else "")
             + f". Grundreinigung {ir.ZAEHLWEISE[gr_e['zaehlweise']]}"
             + ("; beides fließt in die Monatsabrechnung ein." if in_abr else "; nicht in der Abrechnung.")).classes(
        "m-zweite").style("white-space:normal")
    daten = ir.abgelegt(standorte, m)
    for st in standorte:
        d = daten.get(st)
        with ui.element("article").classes("m-gruppe-karte"):
            with ui.element("div").classes("m-ki-kopf"):
                ui.label(gr.STANDORTE.get(st, st)).classes("m-ki-titel")
                if d:
                    ui.label(f"gerechnet {d.get('stand', '')[8:10]}.{d.get('stand', '')[5:7]}. "
                             f"{d.get('stand', '')[11:16]}").classes("m-zweite m-ki-zeit")
            if not d:
                leer("Noch keine Werte – sie erscheinen, sobald INNternat an diesem Standort läuft (15-Minuten-Takt) "
                     "oder dort „Jetzt neu rechnen“ gedrückt wird.")
                continue
            with ui.element("div").classes("m-raster m-tkopf").style("grid-template-columns:1.4fr 1fr 1fr 1fr"):
                for t in ("Position", "Anzahl", "Satz", "Betrag"):
                    ui.label(t)
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1.4fr 1fr 1fr 1fr"):
                ui.label("Wasserhygiene (Spülungen)").classes("m-name")
                ui.label(f"{d['wh_anzahl']} (davon {d['wh_ist']} erledigt)").classes("m-mono")
                ui.label(_eur(wh_e["preis"])).classes("m-mono")
                ui.label(_eur(d.get("wh_betrag"))).classes("m-mono")
            for k, name in ir.KATEGORIEN.items():
                x = (d.get("je_kategorie") or {}).get(k)
                if not x:
                    continue
                with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1.4fr 1fr 1fr 1fr"):
                    ui.label(f"Grundreinigung · {name}").classes("m-name")
                    ui.label(str(x["anzahl"])).classes("m-mono")
                    ui.label(_eur(gr_e["saetze"].get(k, ""))).classes("m-mono")
                    ui.label(_eur(x.get("betrag"))).classes("m-mono" + ("" if x.get("betrag") else " m-warn"))
            if d.get("gr_fehlt"):
                ui.label("Satz fehlt für: " + ", ".join(ir.KATEGORIEN.get(k, k) for k in d["gr_fehlt"])
                         + " – unter Einstellungen → „Internat: Wasserhygiene und Grundreinigung“ eintragen.").classes(
                    "m-warn-text")
            if d.get("wh"):
                with ui.expansion(f"Wasserhygiene je Zimmer ({len(d['wh'])} Leerstände)").classes("m-ki-regel"):
                    with ui.element("div").classes("m-raster m-tkopf").style(
                            "grid-template-columns:90px 120px 1fr 70px 80px"):
                        for t in ("Zimmer", "leer seit", "Spülungen im Monat", "erledigt", "geplant"):
                            ui.label(t)
                    for w in d["wh"]:
                        with ui.element("div").classes("m-raster m-zeile").style(
                                "grid-template-columns:90px 120px 1fr 70px 80px"):
                            ui.label(kurz(w["zimmer"])).classes("m-mono")
                            ui.label(f"{date.fromisoformat(w['leer_seit']):%d.%m.%Y}").classes("m-mono")
                            ui.label(", ".join(_d(t) for t in w["termine"])).classes("m-mono")
                            ui.label(str(w["ist"])).classes("m-mono")
                            ui.label(str(w["prognose"])).classes("m-mono")
            if d.get("gr"):
                with ui.expansion(f"Grundreinigung je Auszug ({d['gr_anzahl']})").classes("m-ki-regel"):
                    with ui.element("div").classes("m-raster m-tkopf").style(
                            "grid-template-columns:70px 90px 1fr 60px 90px 90px 70px"):
                        for t in ("Tag", "Zimmer", "Kategorie", "Anzahl", "Satz", "Betrag", ""):
                            ui.label(t)
                    for g in d["gr"]:
                        with ui.element("div").classes("m-raster m-zeile").style(
                                "grid-template-columns:70px 90px 1fr 60px 90px 90px 70px"):
                            ui.label(_d(g["tag"])).classes("m-mono")
                            ui.label(kurz(g["zimmer"])).classes("m-mono")
                            ui.label(ir.KATEGORIEN.get(g["kategorie"], g["kategorie"]))
                            ui.label(str(g["anzahl"])).classes("m-mono")
                            ui.label(_eur(g["satz"])).classes("m-mono")
                            ui.label(_eur(g["betrag"])).classes("m-mono")
                            ui.label("erledigt" if g["ist"] else "geplant").classes("m-zweite")


def einstellungen_block(a, darf_aendern: bool) -> None:
    from . import gebaeudereinigung_kern as gr
    from . import internat_reinigung as ir

    wh, gg, in_abr = ir.einstellungen(a.daten["e"])
    ui.label("Internat: Wasserhygiene und Grundreinigung").classes("m-abschnitt")
    ui.label("Wasserhygiene: Steht ein Zimmer länger leer, wird gespült (Toilette, Leitungen) – ab der Schwelle, danach "
             "im Intervall. Grundreinigung: je Auszug laut Belegung, Satz je Zimmerkategorie (leer = Satz fehlt). "
             "Werte nach Vertrag eintragen.").classes("m-zweite").style("white-space:normal")
    raster = "display:grid;grid-template-columns:repeat(3,minmax(180px,260px));gap:10px"
    with ui.element("div").style(raster):
        schwelle = ui.number("Leer ab (Tage) → spülen", value=wh["schwelle_tage"], min=1, max=365, step=1,
                             format="%d").classes("m-feld").props("dense outlined dark")
        intervall = ui.number("danach alle (Tage)", value=wh["intervall_tage"], min=1, max=90, step=1,
                              format="%d").classes("m-feld").props("dense outlined dark")
        preis = ui.input("€ je Spülung (optional)", value=wh["preis"].replace(".", ",")).classes("m-feld").props(
            "dense outlined dark")
    flur = ui.switch("Zimmer mit Bad über den Flur nicht zählen", value=wh["flurbad_ausnehmen"]).props("dense")
    with ui.element("div").style(raster):
        saetze = {k: ui.input(f"Grundreinigung {name} €", value=gg["saetze"].get(k, "").replace(".", ",")).classes(
            "m-feld").props("dense outlined dark") for k, name in ir.KATEGORIEN.items()}
        zw = ui.select(ir.ZAEHLWEISE, value=gg["zaehlweise"], label="Zählweise").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
    abr = ui.switch("Wasserhygiene und Grundreinigung in die Monatsabrechnung übernehmen", value=in_abr).props("dense")

    async def speichern():
        await a.aendern_leicht(gr.einstellungen_speichern, {
            "wasserhygiene": {"schwelle_tage": int(schwelle.value or 0), "intervall_tage": int(intervall.value or 0),
                              "preis": preis.value or "", "flurbad_ausnehmen": bool(flur.value)},
            "grundreinigung": {"saetze": {k: f.value or "" for k, f in saetze.items()}, "zaehlweise": zw.value},
            "internat_abrechnung": bool(abr.value)})
    if darf_aendern:
        knopf("Speichern", speichern, "primaer", "save")
