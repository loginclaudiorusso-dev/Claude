"""1.82: Panel „Wiederkehrende Anreise“ – Personen oder Gruppen in festen Abständen von Hand eintragen."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from . import anreisen_kern as ank
from . import serien_kern as sk
from .ui_bausteine import knopf, leer


def _datum(wert) -> date | None:
    try:
        return date.fromisoformat(str(wert)) if wert else None
    except ValueError:
        return None


async def panel(a) -> None:
    bestehend = await run.io_bound(sk.serien)
    massnahmen = await run.io_bound(ank.massnahmen)

    def bauen():
        ui.label("Für Personen oder Gruppen, die regelmäßig kommen (z. B. jede Woche ein Kurs, jeden Monat eine "
                 "Prüfungsgruppe). Jeder Termin erscheint unter seinem Anreisetag zum Zuteilen – wie eine von Hand "
                 "hinzugefügte Person. Namen können Sie später nachtragen.").classes("m-ptext")
        prop = 'dense outlined dark options-dense popup-content-class="m-popup"'
        bez = ui.input("Bezeichnung (z. B. Kurs Elektro)").classes("m-feld").props("dense outlined dark")
        mn = ui.select(massnahmen, label="Maßnahme", new_value_mode="add-unique", with_input=True).classes("m-feld").props(prop)
        with ui.element("div").classes("m-zweispaltig"):
            start = ui.input("Erste Anreise", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            iv = ui.select(sk.INTERVALLE, value="w1", label="Abstand").classes("m-feld").props(prop)
        ende_art = ui.toggle({"anzahl": "Anzahl Termine", "bis": "Bis Datum"}, value="anzahl").props(
            "dense no-caps toggle-color=primary")
        with ui.element("div").classes("m-zweispaltig"):
            anzahl = ui.number("Anzahl Termine", value=6, min=1, max=sk.MAX_TERMINE, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            bis = ui.input("Letzte Anreise spätestens").classes("m-feld").props("dense outlined dark type=date")
        anzahl.bind_visibility_from(ende_art, "value", value="anzahl")
        bis.bind_visibility_from(ende_art, "value", value="bis")
        dauer = ui.number("Aufenthalt in Tagen (0 = ohne Abreise)", value=5, min=0, max=730, step=1, format="%d").classes(
            "m-feld").props("dense outlined dark")
        ui.label("Wer kommt?").classes("m-ktitel")
        with ui.element("div").classes("m-zweispaltig"):
            n_pers = ui.number("Anzahl Personen (ohne Namen)", value=1, min=1, max=sk.MAX_PERSONEN, step=1,
                               format="%d").classes("m-feld").props("dense outlined dark")
            gs = ui.select({"": "unbekannt", "w": "weiblich", "m": "männlich", "d": "divers"}, value="",
                           label="Geschlecht (für alle)").classes("m-feld").props(prop)
        nm = ui.textarea("Oder Namen – je Zeile „Nachname, Vorname“ (dann zählt die Anzahl nicht)").classes(
            "m-feld").props("dense outlined dark autogrow")
        vorschau = ui.label("").classes("m-ptext").style("font-weight:600")

        def werte() -> dict:
            return {"bezeichnung": bez.value or "", "erste_anreise": _datum(start.value) or a.heute,
                    "intervall": iv.value or "w1",
                    "bis": _datum(bis.value) if ende_art.value == "bis" else None,
                    "anzahl_termine": int(anzahl.value or 0) if ende_art.value == "anzahl" else None,
                    "namen_text": nm.value or "", "anzahl_personen": int(n_pers.value or 0),
                    "dauer_tage": int(dauer.value or 0)}

        def neu_rechnen(*_):
            try:
                vorschau.text = "Vorschau: " + sk.planen(**werte()).text()
                vorschau.style("color:inherit")
            except ValueError as exc:
                vorschau.text = str(exc)
                vorschau.style("color:var(--orange)")

        for el in (bez, start, iv, ende_art, anzahl, bis, dauer, n_pers, nm):
            el.on_value_change(neu_rechnen)
        neu_rechnen()

        async def anlegen():
            w = werte()
            if await a.aendern(sk.serie_anlegen, w["bezeichnung"], mn.value or "", w["erste_anreise"], w["intervall"],
                               w["bis"], w["anzahl_termine"], w["namen_text"], w["anzahl_personen"], w["dauer_tage"],
                               gs.value or ""):
                await panel(a)

        with ui.element("div").classes("m-paktionen"):
            knopf("Serie anlegen", anlegen, "primaer", "event_repeat")
            knopf("Schließen", a.panel_zu, "leise")

        ui.label("Bestehende Serien").classes("m-ktitel")
        if not bestehend:
            leer("Noch keine Serien angelegt.")
        for s in bestehend:
            kuenftig = s.kuenftig(a.heute)
            with ui.element("div").classes("m-mzeile").style("grid-template-columns:minmax(0,1fr) auto;gap:8px"):
                with ui.element("div").style("min-width:0"):
                    ui.label(f"{s.bezeichnung} · {s.massnahme}").classes("m-name")
                    ui.label(f"{len(s.termine)} Termine ({s.termine[0]:%d.%m.%Y} – {s.termine[-1]:%d.%m.%Y}) · "
                             f"{s.personen} Anreisen · noch {len(kuenftig)} künftig").classes("m-zweite")
                if kuenftig:
                    async def weg(s=s):
                        if await a.aendern(sk.serie_entfernen, s.sid, a.heute):
                            await panel(a)
                    knopf("Künftige entfernen", weg, "leise", "event_busy",
                          "Alle Termine ab heute aus der Anreiseliste nehmen (vergangene bleiben) – Rückgängig möglich")

    a.panel("Wiederkehrende Anreise", bauen, breit=True)
