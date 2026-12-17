"""4.14: Archiv der Meldungen (Cockpit-Lesespalte) und der Einstellungsblock „Meldungen archivieren“."""

from __future__ import annotations

from nicegui import run, ui

from .ui_bausteine import attr, knopf, leer

ZEITRAUM = {"30": "letzte 30 Tage", "90": "letzte 90 Tage", "": "alles"}


def zeigen(a, fuellen) -> None:
    from datetime import date, timedelta

    from . import meldungen_archiv as ma

    f = getattr(a, "archiv_filter", None) or {"quelle": "", "suche": "", "zeitraum": "30"}
    a.archiv_filter = f
    with ui.element("div").classes("m-pf-dkopf"):
        ui.icon("inventory_2").classes("m-pf-symbol info")
        with ui.element("div").classes("m-pf-text"):
            ui.label("Archiv").classes("m-pf-dtitel")
            ui.label("Archivierte Nachrichten, Neuigkeiten und KI-Meldungen").classes("m-zweite")
    with ui.element("div").classes("m-arch-filter"):
        quelle = ui.select({"": "alle Arten", **ma.QUELLEN}, value=f["quelle"], label="Art").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        zeitraum = ui.select(ZEITRAUM, value=f["zeitraum"], label="archiviert").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        suche = ui.input("Suchen", value=f["suche"]).classes("m-feld").props("dense outlined dark clearable")
    liste = ui.element("div")

    async def laden():
        f.update(quelle=quelle.value or "", suche=suche.value or "", zeitraum=zeitraum.value or "")
        seit = date.today() - timedelta(days=int(f["zeitraum"])) if f["zeitraum"] else None
        try:
            es = await run.io_bound(ma.archiv, None, f["quelle"], f["suche"], seit)
        except Exception as exc:              # noqa: BLE001
            liste.clear()
            with liste:
                ui.label(f"Archiv nicht lesbar: {exc}").classes("m-ptext")
            return
        liste.clear()
        with liste:
            if not es:
                leer("Im Archiv ist nichts – mit diesen Filtern.")
            for e in es[:200]:
                _zeile(a, e, fuellen)
            if len(es) > 200:
                ui.label(f"… und {len(es) - 200} weitere – bitte Filter enger stellen.").classes("m-zweite")

    for el in (quelle, zeitraum):
        el.on_value_change(lambda _e: laden())
    suche.on("keydown.enter", lambda _e: laden())
    suche.on("blur", lambda _e: laden())
    ui.timer(0.01, laden, once=True)


def _zeile(a, e, fuellen) -> None:
    from . import meldungen_archiv as ma

    with ui.element("article").classes("m-arch-zeile"):
        with ui.element("div").classes("m-ki-kopf"):
            ui.label(ma.QUELLEN.get(e.quelle, e.quelle)).classes("m-ki-bereich")
            ui.label(f"{e.zeit:%d.%m.%Y %H:%M}" if e.zeit else "").classes("m-zweite")
            g = ui.label(e.grund + (f" · seit {e.am:%d.%m.%Y}" if e.am else "")).classes("m-zweite m-ki-zeit")
            attr(g, title="Warum archiviert")
        ui.label(e.titel).classes("m-ki-titel")
        if e.text and e.text != e.titel:
            ui.label(e.text[:300] + ("…" if len(e.text) > 300 else "")).classes("m-ki-vor")

        async def zurueck(e=e):
            if await a.aendern_leicht(ma.wiederherstellen, e.quelle, e.id):
                fuellen()
        with ui.element("div").classes("m-paktionen"):
            knopf("Wiederherstellen", zurueck, "leise", "unarchive", "Wieder in die aktive Ansicht holen")


def einstellungen_block(a) -> None:
    from . import benutzer_kern
    from . import meldungen_archiv as ma

    e = ma.einstellungen()
    with ui.element("section").classes("m-block"):
        ui.label("Meldungen archivieren").classes("m-btitel")
        ui.label("Nachrichten, Neuigkeiten und KI-Meldungen verschwinden automatisch aus dem Cockpit, wenn sie so viele "
                 "Tage alt sind (gezählt ab der letzten Antwort) oder ihr „gültig bis“ vorbei ist. Ungelesene Nachrichten "
                 "bleiben stehen. Im Archiv (Cockpit → „Archiv“) lassen sie sich wiederherstellen.").classes("m-ptext")
        if not benutzer_kern.ist_admin():
            ui.label(f"Automatisch nach {e['auto_tage']} Tagen (0 = aus), aufbewahrt {e['aufheben_tage']} Tage. "
                     "Ändern darf nur ein Administrator.").classes("m-zweite")
            return
        auto = ui.number("Automatisch archivieren nach Tagen (0 = aus)", value=e["auto_tage"], min=0, max=365, step=1,
                         format="%d").classes("m-feld").props("dense outlined dark")
        auf = ui.number("Im Archiv aufbewahren (Tage)", value=e["aufheben_tage"], min=1, max=3650, step=1,
                        format="%d").classes("m-feld").props("dense outlined dark")
        knopf("Speichern", lambda: a.aendern(ma.einstellungen_setzen, int(auto.value or 0), int(auf.value or 1)), "",
              "check")
