"""1.83: Panel „RIOS-Abgleich“ – wer steht in RIOS in einem anderen Zimmer als in INNternat? Je Fall klären."""

from __future__ import annotations

from nicegui import run, ui

from . import rios_abgleich_kern as rk
from .ui_bausteine import knopf, leer


def _kurz(z: str) -> str:
    from .kern import kurz

    return kurz(z)


async def panel(a) -> None:
    from belegung import zimmerplan as zp

    stand = a.stand if a.stand is not None else await run.io_bound(zp.laden)
    abw = await run.io_bound(rk.vergleichen, stand, a.heute)
    offen = [x for x in abw if not x.vermerkt]
    vermerkt = [x for x in abw if x.vermerkt]

    def bauen():
        from . import seite_zimmer

        ui.label("Verglichen wird jede Person, die laut RIOS heute oder später im Haus ist, mit dem Zimmer in INNternat "
                 "– Namen mit Toleranz (Umlaute, zweiter Vorname, Tippfehler). Im Zweifel gilt: Wo wurde der Schlüssel "
                 "ausgegeben?").classes("m-ptext")
        if not abw:
            leer("Keine Unterschiede – RIOS und INNternat zeigen dieselben Zimmer.")
        for x in offen + vermerkt:
            with ui.element("div").classes("m-strittig"):
                ui.label(x.name + (f"  (in RIOS: {x.rios_name})" if x.grund == "name" else "")).classes("m-name")
                ui.label(f"{x.von:%d.%m.%Y} – {x.bis:%d.%m.%Y} · {x.grund_text}").classes("m-zweite").style(
                    "white-space:normal")
                with ui.element("div").classes("m-schalter"):
                    ui.label("RIOS").classes("m-zweite")
                    r_ = ui.label(_kurz(x.rios_zimmer)).classes("m-mono m-link")
                    r_.on("click", lambda x=x: seite_zimmer.karte_oeffnen(a, x.rios_zimmer))
                    ui.label("· INNternat").classes("m-zweite")
                    i_ = ui.label(_kurz(x.inn_zimmer)).classes("m-mono m-link")
                    i_.on("click", lambda x=x: seite_zimmer.karte_oeffnen(a, x.inn_zimmer))
                if x.vermerkt:
                    ui.label(f"In RIOS zu ändern – vermerkt am {x.vermerkt[:10][8:10]}.{x.vermerkt[5:7]}. Der Vermerk "
                             "verschwindet, sobald ein neuer RIOS-Export das Zimmer zeigt.").classes("m-zweite m-warn")
                with ui.element("div").classes("m-paktionen"):
                    if x.person:
                        knopf(f"RIOS stimmt ({_kurz(x.rios_zimmer)})", lambda x=x: los(rk.rios_stimmt, x), "", "description",
                              f"{x.name} wohnt in {_kurz(x.rios_zimmer)} – INNternat wird darauf gesetzt")
                    if not x.vermerkt:
                        knopf(f"INNternat stimmt ({_kurz(x.inn_zimmer)})", lambda x=x: los(rk.innternat_stimmt, x), "",
                              "event_available", f"{x.name} wohnt in {_kurz(x.inn_zimmer)} – kommt auf die Liste "
                              "„in RIOS ändern“")
                    if x.grund == "name":
                        knopf("Andere Person", lambda x=x: los(rk.andere_person, x), "leise", "person_off",
                              "Verschiedene Personen mit ähnlichem Namen – nicht wieder melden")
        if vermerkt:
            async def kopieren():
                ui.clipboard.write(rk.kopiertext(vermerkt))
                a.toast(f"{len(vermerkt)} Zeilen kopiert – in RIOS ändern", rueck=False)
            with ui.element("div").classes("m-paktionen"):
                knopf(f"Liste „in RIOS ändern“ kopieren ({len(vermerkt)})", kopieren, "leise", "content_copy")

    async def los(fn, x):
        if await a.aendern(fn, x.kennung, a.heute):
            await panel(a)

    a.panel(f"RIOS-Abgleich – {len(offen)} offen" if offen else "RIOS-Abgleich", bauen, breit=True)


async def nach_import(a) -> None:
    """Nach dem Übernehmen eines Gebäudeplans: erledigte Vermerke aufräumen, Unterschiede sofort zeigen."""
    from belegung import zimmerplan as zp

    stand = await run.io_bound(zp.laden)
    await run.io_bound(rk.aufraeumen, stand, a.heute)
    offen = await run.io_bound(rk.offen, stand, a.heute)
    if offen:
        a.toast(f"Achtung: {len(offen)} Person{'en stehen' if len(offen) > 1 else ' steht'} in RIOS in einem anderen "
                "Zimmer als in INNternat – bitte klären.", fehler=True, rueck=False)
        await panel(a)
