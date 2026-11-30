"""1.74: Panel „Checkliste“ je Mietvertrag – abhaken, was zum Einzug/Auszug erledigt ist; eigene Punkte."""

from __future__ import annotations

from datetime import datetime

from nicegui import run, ui

from . import mieter_checkliste as mc
from .ui_bausteine import knopf


async def panel(a, mv) -> None:
    from . import kuendigung_kern as kk

    gekuendigt = mv.nr in (await run.io_bound(kk.laden))
    ps = await run.io_bound(mc.punkte, mv, a.heute, None, gekuendigt)

    def bauen():
        zaehlend = [p for p in ps if not p.optional]
        fertig = sum(p.erledigt for p in zaehlend)
        ui.label(f"Mietvertrag {mv.nr} · {mv.name} · {fertig} von {len(zaehlend)} erledigt").classes("m-ptext")
        ui.label("Jeder Haken wird sofort gespeichert – es muss nicht alles abgehakt sein. Was nicht gebraucht wird: "
                 "„nicht nötig“. Optionale Punkte (z. B. Übergabeprotokoll) zählen nicht mit.").classes("m-zweite").style(
            "white-space:normal")
        for abschnitt in ("Einzug", "Auszug", "Eigene"):
            teil = [p for p in ps if p.abschnitt == abschnitt]
            if not teil:
                continue
            ui.label({"Eigene": "Eigene Punkte"}.get(abschnitt, abschnitt)).classes("m-ktitel")
            for p in teil:
                with ui.element("div").classes("m-mzeile").style("grid-template-columns:minmax(0,1fr) auto;gap:8px"):
                    with ui.element("div").style("min-width:0"):
                        cb = ui.checkbox(p.text + (" (optional)" if p.optional else ""),
                                         value=bool(p.am) and not p.entfaellt).props("dense color=primary")
                        cb.on_value_change(lambda e, p=p: haken(p, e.value))
                        if p.am:
                            am = datetime.fromisoformat(p.am)
                            ui.label(("nicht nötig · " if p.entfaellt else "") + f"am {am:%d.%m.%Y %H:%M}"
                                     + (f" · {p.wer}" if p.wer else "")).classes("m-zweite").style("margin-left:30px")
                    with ui.element("div").style("display:flex;gap:4px;align-items:center"):
                        knopf("wieder nötig" if p.entfaellt else "nicht nötig",
                              lambda p=p: nicht_noetig(p, not p.entfaellt), "leise klein", "",
                              "Punkt wird für diesen Vertrag nicht gebraucht – zählt dann als erledigt")
                        if p.eigen:
                            knopf("", lambda p=p: weg(p), "leise", "delete", "Eigenen Punkt entfernen")
        with ui.element("div").classes("m-zeile-flex").style("gap:8px;margin-top:10px;align-items:center"):
            neu = ui.input("Eigener Punkt", placeholder="z. B. Kopie Ausweis").classes("m-feld").props(
                "dense outlined dark").style("flex:1")
            knopf("Hinzufügen", lambda: hinzu(neu.value), "", "add")
        with ui.element("div").classes("m-paktionen").style("margin-top:12px"):
            knopf("Speichern und schließen", fertig_schliessen, "primaer", "save",
                  "Alles ist schon gespeichert – schließt die Checkliste, auch wenn noch Punkte offen sind")

    def fertig_schliessen():
        zaehlend = [p for p in ps if not p.optional]
        a.panel_zu()
        a.toast(f"Checkliste MV {mv.nr} gespeichert – {sum(p.erledigt for p in zaehlend)} von {len(zaehlend)} "
                "erledigt", rueck=False)

    async def nicht_noetig(p, an: bool):
        if await a.aendern_leicht(mc.setzen, mv.nr, p.id, an, an):
            await panel(a, mv)

    async def haken(p, an: bool):
        if await a.aendern_leicht(mc.setzen, mv.nr, p.id, an):
            await panel(a, mv)

    async def weg(p):
        if await a.aendern_leicht(mc.eigenen_entfernen, mv.nr, p.id):
            await panel(a, mv)

    async def hinzu(text: str):
        if await a.aendern_leicht(mc.eigener_punkt, mv.nr, text or ""):
            await panel(a, mv)

    a.panel(f"Checkliste MV {mv.nr}", bauen, breit=True)
