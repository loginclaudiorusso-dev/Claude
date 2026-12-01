"""1.89: Registerkarte „Hilfsmittel“ – Bedarf, Ausgegeben, Bestand (Seitenfenster)."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from . import hilfsmittel_kern as hk
from .ui_bausteine import knopf, leer


def _kurz(z: str) -> str:
    from .kern import kurz

    return kurz(z) if z else "ohne Zimmer"


async def bedarf_panel(a, tage: int = 14) -> None:
    liste = await run.io_bound(hk.bedarf, a.stand, a.heute, tage)
    frei = await run.io_bound(hk.verfuegbar)

    def bauen():
        ui.label(f"Wer im Haus ist oder in den nächsten {tage} Tagen anreist und laut Anreiseliste ein Hilfsmittel "
                 "braucht. „Ausgeben“ trägt es auf die Person ein (zurück bis zur Abreise).").classes("m-ptext")
        if not liste:
            leer("Kein Hilfsmittel-Bedarf in der Anreiseliste.")
        for b in liste:
            with ui.element("div").classes("m-strittig" if b.fehlt else "m-plan-u"):
                ui.label(f"{b.name} · {_kurz(b.zimmer)}").classes("m-name")
                ui.label(("im Haus" if b.im_haus else f"Anreise {b.anreise:%d.%m.%Y}")
                         + (f" · Abreise {b.abreise:%d.%m.%Y}" if b.abreise else "") + f" · „{b.text}“").classes(
                    "m-zweite").style("white-space:normal")
                with ui.element("div").classes("m-paktionen"):
                    for art in b.arten:
                        if art in b.ausgegeben:
                            ui.label(f"✓ {art} ausgegeben").classes("m-pille ok")
                            continue
                        f = frei.get(art, (0, 0, 0))[2]

                        async def los(art=art, b=b):
                            if await a.aendern(hk.ausgeben, art, b.name, b.zimmer, a.heute, b.abreise):
                                await bedarf_panel(a, tage)
                        knopf(f"{art} ausgeben ({f} frei)", los, "primaer" if f > 0 else "", "volunteer_activism",
                              "Auf die Person eintragen" + ("" if f > 0 else " – laut Bestand keins frei"))
        with ui.element("div").classes("m-paktionen"):
            knopf("Ausgegeben", lambda: ausgaben_panel(a), "leise", "list")
            knopf("Bestand", lambda: bestand_panel(a), "leise", "inventory_2")

    a.panel(f"Hilfsmittel – Bedarf ({sum(1 for b in liste if b.fehlt)} offen)", bauen, breit=True)


async def ausgaben_panel(a, nur_offen: bool = True) -> None:
    alle = await run.io_bound(hk.ausgaben)

    def bauen():
        sw = ui.switch("nur noch nicht zurück", value=nur_offen).props("dense color=primary")
        sw.on_value_change(lambda e: ausgaben_panel(a, bool(e.value)))
        zeigen = [x for x in alle if x.offen or not nur_offen]
        if not zeigen:
            leer("Keine Hilfsmittel ausgegeben.")
        for x in sorted(zeigen, key=lambda x: (not x.ueberfaellig(a.heute), x.aus), reverse=False):
            with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr auto"):
                with ui.element("div"):
                    ui.label(f"{x.art} · {x.name} · {_kurz(x.zimmer)}").classes("m-name")
                    t = f"seit {date.fromisoformat(x.aus):%d.%m.%Y}" if x.aus else ""
                    if x.bis:
                        t += f" · zurück bis {date.fromisoformat(x.bis):%d.%m.%Y}"
                    if x.zurueck:
                        t += f" · zurück am {date.fromisoformat(x.zurueck):%d.%m.%Y}"
                    ui.label(t + (" · überfällig" if x.ueberfaellig(a.heute) else "")).classes(
                        "m-zweite" + (" m-warn" if x.ueberfaellig(a.heute) else ""))
                if x.offen:
                    async def zurueck(x=x):
                        if await a.aendern(hk.zuruecknehmen, x.id, a.heute):
                            await ausgaben_panel(a, nur_offen)
                    knopf("Zurück erhalten", zurueck, "primaer", "keyboard_return")
        ui.label("Von Hand ausgeben").classes("m-abschnitt")
        art = ui.select(hk.ARTEN, value=hk.ARTEN[0], label="Hilfsmittel", new_value_mode="add-unique", with_input=True) \
            .classes("m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
        from .haus_ui import _NameFeld, _zimmer_optionen

        n = _NameFeld(a, "", "", None)
        zim = ui.select(_zimmer_optionen(a), value="", label="Zimmer", with_input=True).classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        n.zim = zim

        async def ausgeben():
            if await a.aendern(hk.ausgeben, art.value or "", n.value or "", zim.value or "", a.heute):
                await ausgaben_panel(a, nur_offen)
        with ui.element("div").classes("m-paktionen"):
            knopf("Ausgeben", ausgeben, "primaer", "volunteer_activism")
            knopf("Bedarf", lambda: bedarf_panel(a), "leise", "assignment")

    a.panel("Hilfsmittel – ausgegeben", bauen, breit=True)


async def bestand_panel(a) -> None:
    frei = await run.io_bound(hk.verfuegbar)

    def bauen():
        ui.label("Wie viele es von jedem Hilfsmittel im Lager gibt. Verfügbar = Bestand − ausgegeben.").classes("m-ptext")
        sp = "minmax(180px,1fr) 120px 100px 100px"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Hilfsmittel", "Bestand", "ausgegeben", "verfügbar"):
                ui.label(t)
        for art, (bestand, aus, verf) in frei.items():
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                ui.label(art).classes("m-name")
                f = ui.number(value=bestand, min=0, step=1, format="%d").classes("m-feld").props(
                    "dense outlined dark debounce=900").style("max-width:100px")
                f.on_value_change(lambda e, art=art, alt=bestand: a.aendern(hk.bestand_setzen, art, int(e.value))
                                  if e.value is not None and int(e.value) != alt else None)
                ui.label(str(aus)).classes("m-mono")
                ui.label(str(verf)).classes("m-mono" + (" m-warn" if verf <= 0 and bestand else ""))
        neu_art = ui.input("Weitere Art (z. B. Badewannenlifter)").classes("m-feld").props("dense outlined dark")

        async def dazu():
            if (neu_art.value or "").strip() and await a.aendern(hk.bestand_setzen, neu_art.value, 1):
                await bestand_panel(a)
        with ui.element("div").classes("m-paktionen"):
            knopf("Art hinzufügen", dazu, "", "add")
            knopf("Ausgegeben", lambda: ausgaben_panel(a), "leise", "list")

    a.panel("Hilfsmittel – Bestand", bauen, breit=True)
