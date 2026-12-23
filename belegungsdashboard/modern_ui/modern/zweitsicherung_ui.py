"""4.29: Zweite Sicherung – Block unter „Informationen & Sicherung“ und Panel zum Einrichten."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from nicegui import run, ui

from . import zweitsicherung_kern as zs
from .ui_bausteine import knopf


async def _jetzt(a) -> None:
    from .benutzer_kern import admin_pruefen

    a.toast("Zweite Sicherung läuft – das kann einige Minuten dauern …", rueck=False)
    try:
        admin_pruefen("Die zweite Sicherung starten")
        text = await run.io_bound(zs.sichern, None, True)
    except (ValueError, OSError) as exc:
        a.toast(str(exc), fehler=True, rueck=False)
        return
    a.toast(text, rueck=False)
    await a.laden(voll=False)


def block(a) -> None:
    from .benutzer_kern import ist_admin

    d = zs.laden()
    ui.label("Zweite Sicherung an einem anderen Ort").classes("m-abschnitt")
    schlecht = zs.problem(d, datetime.now())
    ui.label(zs.stand_text(d)).classes("m-ptext" + ("" if d.get("ordner") else " m-warn-text")).style("white-space:normal")
    if d.get("ordner"):
        ui.label(f"Ordner: {d['ordner']}").classes("m-zweite").style("word-break:break-all")
    if schlecht or d.get("fehler"):
        ui.label(schlecht or f"Letzter Versuch: {d['fehler']}").classes("m-warn-text").style("white-space:normal")
    if d.get("fehlend"):
        ui.label("Gerade geöffnet und deshalb nicht enthalten: " + ", ".join(d["fehlend"][:5])
                 + (" …" if len(d["fehlend"]) > 5 else "")).classes("m-zweite").style("white-space:normal")
    if ist_admin():
        with ui.element("div").classes("m-zeile").style("gap:8px;flex-wrap:wrap"):
            knopf("Zweite Sicherung ändern …" if d.get("ordner") else "Zweite Sicherung einrichten …", lambda: panel(a),
                  "" if d.get("ordner") else "primaer", "drive_file_move")
            if d.get("ordner"):
                knopf("Jetzt an zweitem Ort sichern", lambda: _jetzt(a), "", "backup")


def panel(a) -> None:
    d = zs.laden()

    def bauen():
        ui.label("Einmal am Tag speichert INNternat den ganzen Datenordner als ZIP-Datei: alle Standorte, Akten, "
                 "Verträge, Listen und Vorlagen. Das macht ein PC im Hintergrund.").classes("m-ptext").style(
            "white-space:normal")
        ordner = ui.input("Ordner an einem anderen Ort", value=d.get("ordner", ""),
                          placeholder="z. B. S:\\INNternat-Sicherung").classes("m-feld").props("dense outlined dark")
        ui.label("Am besten ein anderes Laufwerk oder ein anderer Server, den alle PCs erreichen. Den Ordner vorher "
                 "anlegen. Leer = ausschalten.").classes("m-zweite").style("white-space:normal")
        tage = ui.number("Tage aufheben", value=d.get("behalten") or zs.BEHALTEN, min=3, max=90, step=1,
                         format="%d").classes("m-feld").props("dense outlined dark")
        ui.label(f"Zusätzlich bleibt je Monat der erste Stand ({zs.MONATE} Monate).").classes("m-zweite")
        ui.label("Datenschutz: Die ZIP enthält personenbezogene Daten und ist nicht verschlüsselt. Nur einen Ordner "
                 "nehmen, auf den wenige Berechtigte zugreifen.").classes("m-warn-text").style("white-space:normal")

        async def speichern():
            if await a.aendern_leicht(zs.einstellen, ordner.value or "", int(tage.value or 0)):
                a.panel_zu()
                if (ordner.value or "").strip() and not zs.laden().get("zuletzt"):
                    await _jetzt(a)                    # gleich der erste Stand – dann ist klar, dass es geht
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "save")
            knopf("Abbrechen", a.panel_zu, "leise")
        if d.get("ordner"):
            try:
                da = zs.vorhanden(Path(d["ordner"]))
            except OSError:
                da = None
            ui.label("Vorhandene Stände").classes("m-abschnitt")
            if da is None:
                ui.label("Der Ordner ist von diesem PC aus gerade nicht erreichbar.").classes("m-warn-text")
            for p in (da or [])[:30]:
                m = zs.NAME.match(p.name)
                ui.label(f"{datetime.strptime(m[1] + m[2], '%Y-%m-%d%H%M'):%d.%m.%Y %H:%M} · "
                         f"{zs.groesse_text(p.stat().st_size)}").classes("m-zweite")
            ui.label("Zurückspielen: Die Anleitung liegt als WIEDERHERSTELLEN.txt in jeder ZIP-Datei.").classes(
                "m-zweite").style("white-space:normal")
    a.panel("Zweite Sicherung an einem anderen Ort", bauen)
