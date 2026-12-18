"""4.22: Gebäudereinigung → Tickets → „Planleistungen Internat“: Grundreinigungen und Spülungen aus der Belegung des
Internats als erledigt oder entfallen bestätigen. Nur Bestätigtes rechnet das Internat ab."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from .ui_bausteine import knopf, leer

ART = {"grundreinigung": "Grundreinigung", "wasserhygiene": "Spülung (Wasserhygiene)"}


def _d(s: str) -> str:
    try:
        return f"{date.fromisoformat(s[:10]):%d.%m.%Y}"
    except (TypeError, ValueError):
        return s or ""


async def panel(a, standorte: list[str]) -> None:
    from . import gr_austausch as ga
    from . import reinigung_austausch as ra

    try:
        posten, gelesen = await run.io_bound(ga.planleistungen, standorte)
        posten = [p for p in posten if p["art"] in ART]      # 4.25: Unterhaltsreinigung zählt laut Plan
    except Exception as exc:                           # noqa: BLE001
        a.toast(f"Planleistungen nicht lesbar: {exc}", fehler=True, rueck=False)
        return
    heute = a.heute.isoformat()
    zustand = {"filter": "offen"}
    gewaehlt: set[str] = set()

    def bauen():
        ui.label("Vom Internat geplant (aus Auszügen und Leerständen). Bitte bestätigen, was erledigt wurde – oder "
                 "„entfallen“, wenn es nicht nötig war. Nur Bestätigtes wird abgerechnet.").classes("m-ptext")
        for st, g in gelesen.items():
            ui.label(f"Internat {st}: {ra.alter_text(g)}").classes(
                "m-zweite" + (" m-warn-text" if g.daten is None or g.veraltet() else ""))

        @ui.refreshable
        def liste():
            f = zustand["filter"]
            zs = [p for p in posten if (f == "alle") or (f == "offen" and not p["bestaetigung"] and p["datum"] <= heute)
                  or (f == "kommend" and p["datum"] > heute) or (f == "bestaetigt" and p["bestaetigung"])]
            with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
                for k, t in (("offen", "fällig, offen"), ("kommend", "kommend"), ("bestaetigt", "bestätigt"),
                             ("alle", "alle")):
                    knopf(t, lambda k=k: (zustand.update(filter=k), gewaehlt.clear(), liste.refresh()),
                          "primaer" if f == k else "leise")
            if not zs:
                leer("Nichts in dieser Auswahl.")
                return
            with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
                async def setzen(status: str, ids: list[str]):
                    if not ids:
                        a.toast("Bitte erst Zeilen anhaken.", fehler=True, rueck=False)
                        return
                    if await a.aendern_leicht(ga.planleistung_setzen, ids, status):
                        await panel(a, standorte)
                knopf("Erledigt", lambda: setzen("erledigt", sorted(gewaehlt)), "primaer", "done")
                knopf("Entfallen", lambda: setzen("entfallen", sorted(gewaehlt)), "leise", "block")
                knopf("Zurücknehmen", lambda: setzen("", sorted(gewaehlt)), "leise", "undo")
                faellig = [p["id"] for p in zs if not p["bestaetigung"] and p["datum"] <= heute]
                if faellig and f == "offen":
                    knopf(f"Alle {len(faellig)} fälligen erledigt", lambda: setzen("erledigt", faellig), "leise",
                          "done_all")
            for p in zs[:400]:
                b = p["bestaetigung"]
                with ui.element("div").classes("m-mzeile").style(
                        "grid-template-columns:28px 96px minmax(0,1fr) auto;gap:8px;align-items:center"):
                    ui.checkbox(value=p["id"] in gewaehlt, on_change=lambda e, i=p["id"]: (
                        gewaehlt.add(i) if e.value else gewaehlt.discard(i))).props("dense")
                    ui.label(_d(p["datum"])).classes("m-mono")
                    with ui.element("div").style("min-width:0"):
                        ui.label(f"{p['standort']} · {p.get('zimmer_kurz') or p['zimmer']} · {ART[p['art']]}"
                                 + (f" ({p.get('kategorie_text')})" if p.get("kategorie_text") else "")
                                 + (f" × {p['menge']}" if p.get("menge", 1) > 1 else "")).classes("m-name").style(
                            "white-space:normal")
                        if b:
                            ui.label(f"{'erledigt' if b['status'] == 'erledigt' else 'entfallen'} · {_d(b['am'])} · "
                                     f"{b.get('wer', '')}").classes("m-zweite")
                    ui.label("Prognose" if p["datum"] > heute else ("bestätigt" if b else "offen")).classes(
                        "m-kstufe " + ("ok" if b else ("" if p["datum"] > heute else "warn")))
            if len(zs) > 400:
                ui.label(f"… und {len(zs) - 400} weitere").classes("m-zweite")
        liste()
        knopf("Schließen", a.panel_zu, "leise")
    a.panel("Planleistungen Internat", bauen)
