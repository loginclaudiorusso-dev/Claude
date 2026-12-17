"""4.15: Gäste & Mieter → „Gruppen“: Gästegruppen anlegen (Vorschlag der Zimmer), Namen nachpflegen – direkt, per
Einfügen aus Excel oder als CSV/Excel-Datei (mit Vorlage)."""

from __future__ import annotations

import tempfile
import uuid
from datetime import date, timedelta
from pathlib import Path

from nicegui import run, ui

from .ui_bausteine import attr, kennzahlen, knopf, leer


def daten(a) -> None:
    from . import gruppen_kern as gg

    a.daten = gg.laden()


def zeichnen(a) -> None:
    from .kern import kurz

    gs = [g for g in (a.daten or []) if g.bis >= a.heute - timedelta(days=7)]
    with a.leiste:
        kennzahlen([("aktiv", len(gs), "Gruppen", "ok"),
                    ("personen", sum(g.personen for g in gs), "Plätze", "neutral"),
                    ("namen", sum(g.personen - g.benannt for g in gs), "Namen fehlen",
                     "warn" if any(g.benannt < g.personen for g in gs) else "neutral")], None, lambda _f: None)
        knopf("Neue Gruppe", lambda: gruppe_panel(a), "primaer", "group_add").style("margin-left:auto")
    with a.inhalt:
        ui.label("Ganze Gruppen anlegen – auch wenn die Namen noch fehlen. Die Zimmer werden zuerst auf der Gästeetage "
                 "verteilt, der Rest so nah wie möglich (zuerst die Etage darunter). Die Zimmer sind sofort für die "
                 "Gruppe blockiert; Namen lassen sich jederzeit nachtragen.").classes("m-ptext")
        if not gs:
            leer("Keine Gästegruppen – „Neue Gruppe“ legt eine an.")
            return
        for g in gs:
            with ui.element("article").classes("m-gruppe-karte"):
                with ui.element("div").classes("m-ki-kopf"):
                    ui.label(g.name).classes("m-ki-titel")
                    ui.label(f"{g.von:%d.%m.} – {g.bis:%d.%m.%Y}").classes("m-zweite")
                    fehlt = g.personen - g.benannt
                    ui.label(f"{g.benannt}/{g.personen} Namen").classes("m-pille " + ("warn" if fehlt else "ok"))
                ui.label(g.stufen_text()).classes("m-zweite")
                ui.label(", ".join(kurz(z["zid"]) for z in g.zimmer)).classes("m-zweite m-mono")
                if g.ansprechpartner or g.notiz:
                    ui.label(" · ".join(x for x in (g.ansprechpartner, g.notiz) if x)).classes("m-zweite")
                with ui.element("div").classes("m-paktionen"):
                    knopf("Namen …", lambda g=g: namen_panel(a, g.id), "primaer", "badge")
                    knopf("Bearbeiten", lambda g=g: gruppe_panel(a, g.id), "", "edit")
                    knopf("Auflösen", lambda g=g: aufloesen_fragen(a, g), "leise", "delete")


def _feld(text, wert="", typ="", breit=False):
    el = ui.input(text, value=wert).classes("m-feld" + (" w-full" if breit else "")).props(
        "dense outlined dark" + (f" type={typ} stack-label" if typ else ""))
    return el


def gruppe_panel(a, gid: str = "") -> None:
    from . import gruppen_kern as gg
    from .kern import kurz

    g = gg.gruppe(gid) if gid else None

    def bauen():
        name = _feld("Gruppenname", g.name if g else "", breit=True)
        with ui.element("div").classes("m-paktionen"):
            von = _feld("Anreise", (g.von if g else a.heute + timedelta(days=7)).isoformat(), "date")
            bis = _feld("Abreise", (g.bis if g else a.heute + timedelta(days=12)).isoformat(), "date")
            personen = ui.number("Personen", value=g.personen if g else 10, min=1, max=gg.MAX_PERSONEN, step=1,
                                 format="%d").classes("m-feld").props("dense outlined dark")
        belegung = ui.select(gg.BELEGUNG, value=g.belegung if g else "einzeln", label="Belegung").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        ansprech = _feld("Ansprechpartner/in (optional)", g.ansprechpartner if g else "", breit=True)
        notiz = _feld("Notiz (optional)", g.notiz if g else "", breit=True)
        ergebnis = ui.element("div").classes("m-gruppe-vorschlag")
        auswahl: dict = {"zimmer": None}

        def werte():
            return (name.value or "", date.fromisoformat(von.value), date.fromisoformat(bis.value),
                    int(personen.value or 0), belegung.value or "einzeln")

        async def vorschlagen():
            try:
                _n, v, b, p, bel = werte()
                vs = await run.io_bound(gg.vorschlag, v, b, p, bel, gid)
            except (TypeError, ValueError) as exc:
                a.toast(str(exc) or "Bitte Anreise und Abreise wählen.", fehler=True)
                return
            ergebnis.clear()
            with ergebnis:
                ui.label(("Vorschlag: " if not vs.fehlen else "Nicht genug Platz: ") + vs.text()).classes(
                    "m-ptext" if not vs.fehlen else "m-warn-text")
                auswahl["zimmer"] = ui.select({z["zid"]: f"{kurz(z['zid'])} · {z.get('ort', '')}" for z in vs.zimmer},
                                              value=[z["zid"] for z in vs.zimmer], multiple=True,
                                              label="Zimmer (abwählen = nicht nehmen)").classes("m-feld w-full").props(
                    'dense outlined dark use-chips options-dense popup-content-class="m-popup"')
        if not g:
            ui.timer(0.05, vorschlagen, once=True)
            for el in (von, bis, personen, belegung):
                el.on_value_change(lambda _e: vorschlagen())

        async def speichern():
            try:
                n, v, b, p, bel = werte()
            except (TypeError, ValueError):
                a.toast("Bitte Anreise und Abreise wählen.", fehler=True)
                return
            if g:
                ok = await a.aendern(gg.aendern, gid, n, v, b, p, bel, ansprech.value or "", notiz.value or "")
            else:
                zs = list(auswahl["zimmer"].value or []) if auswahl["zimmer"] is not None else None
                ok = await a.aendern(gg.anlegen, n, v, b, p, bel, zs, ansprech.value or "", notiz.value or "")
            if ok:
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern" if g else "Gruppe anlegen", speichern, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")
        if g:
            ui.label("Beim Speichern werden die Zimmer neu verteilt; wer schon einen Namen hat, behält sein Zimmer. "
                     "Den Zeitraum ändern geht nur, solange noch keine Namen eingetragen sind.").classes("m-zweite")
    a.panel("Gruppe bearbeiten" if g else "Neue Gästegruppe", bauen)


def aufloesen_fragen(a, g) -> None:
    from . import gruppen_kern as gg

    with ui.dialog() as d, ui.card().classes("m-dialog"):
        ui.label(f"Gruppe „{g.name}“ auflösen?").classes("m-btitel")
        ui.label("Die blockierten Zimmer werden frei." + (f" Die {g.benannt} schon eingetragenen Gäste bleiben angelegt "
                                                          "(unter „Gäste“)." if g.benannt else "")).classes("m-ptext")

        async def ja():
            d.close()
            await a.aendern(gg.aufloesen, g.id)
        with ui.element("div").classes("m-paktionen"):
            knopf("Auflösen", ja, "primaer", "delete")
            knopf("Abbrechen", d.close, "leise")
    d.open()


def namen_panel(a, gid: str) -> None:
    from . import gruppen_kern as gg
    from .kern import kurz

    g = gg.gruppe(gid)

    def bauen():
        ui.label(f"{g.name} · {g.von:%d.%m.} – {g.bis:%d.%m.%Y} · {g.benannt}/{g.personen} Namen").classes("m-ptext")
        ui.label("Namen einfügen (am schnellsten)").classes("m-abschnitt")
        ui.label("Namensspalte(n) in Excel markieren, kopieren und hier einfügen – eine Person je Zeile, "
                 "„Nachname, Vorname“ oder Nachname und Vorname als eigene Spalten; optional „; w“ für das "
                 "Geschlecht. Gleiche Namen werden aktualisiert, neue bekommen den nächsten freien Platz.").classes("m-zweite")
        text = ui.textarea(placeholder="Muster, Erika; w\nBeispiel, Max; m").props("outlined dense autogrow").classes(
            "m-feld w-full m-gruppe-einfuegen")

        async def einfuegen():
            zeilen = gg.namen_parsen(text.value or "")
            if not zeilen:
                a.toast("Bitte Namen einfügen.", fehler=True)
                return
            if await a.aendern(gg.namen_uebernehmen, gid, zeilen):
                a.panel_zu()
                namen_panel(a, gid)
        knopf("Eingefügte Namen übernehmen", einfuegen, "", "content_paste")

        ui.label("Oder: Liste als Datei (CSV oder Excel)").classes("m-abschnitt")
        ui.label("Spalten: Nachname, Vorname, Geschlecht, Anreise, Abreise, Bemerkung – An-/Abreise nur, wenn sie von "
                 "der Gruppe abweichen. Fehler werden mit Zeilennummer gemeldet; dann wird nichts übernommen.").classes(
            "m-zweite")
        ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

        async def hochgeladen(e):
            f = e.file if hasattr(e, "file") else e.files[0]
            ordner.mkdir(parents=True, exist_ok=True)
            ziel = ordner / Path(f.name).name
            await f.save(ziel)
            up.reset()
            try:
                zeilen = await run.io_bound(gg.datei_lesen, ziel)
            except Exception as exc:              # noqa: BLE001
                a.toast(f"Datei nicht lesbar: {exc}", fehler=True)
                return
            if await a.aendern(gg.namen_uebernehmen, gid, zeilen):
                a.panel_zu()
                namen_panel(a, gid)
        up = ui.upload(auto_upload=True, on_upload=hochgeladen).props('accept=".csv,.xlsx,.txt"').classes("hidden")
        with ui.element("div").classes("m-paktionen"):
            knopf("Datei wählen …", lambda: up.run_method("pickFiles"), "", "upload_file")
            b = knopf("Vorlage herunterladen", lambda: ui.download(gg.vorlage_csv(), "Vorlage_Gaestegruppe.csv"),
                      "leise", "download")
            attr(b, title="CSV-Vorlage – öffnet sich in Excel; ausfüllen, speichern, hier hochladen")
        ui.label("Oder einzeln je Platz").classes("m-abschnitt")
        with ui.element("div").classes("m-raster m-tkopf").style("grid-template-columns:44px 90px 1fr 1fr 70px 36px"):
            for t in ("Platz", "Zimmer", "Nachname", "Vorname", "m/w/d", ""):
                ui.label(t)
        felder = []
        for p in g.plaetze:
            nach, _, vor = p.name.partition(",")
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:44px 90px 1fr 1fr 70px 36px"):
                ui.label(str(p.platz)).classes("m-mono")
                ui.label(kurz(p.zimmer)).classes("m-mono")
                fn = ui.input(value=nach.strip()).props("dense outlined dark").classes("m-feld")
                fv = ui.input(value=vor.strip()).props("dense outlined dark").classes("m-feld")
                fg = ui.select({"": "–", "m": "m", "w": "w", "d": "d"}, value="").props(
                    'dense outlined dark options-dense popup-content-class="m-popup"').classes("m-feld")
                if p.schluessel:
                    knopf("", lambda p=p: a.aendern(gg.name_entfernen, gid, p.platz), "leise", "close",
                          "Namen von diesem Platz nehmen (Platz bleibt blockiert)")
                else:
                    ui.label("")
                felder.append((p, fn, fv, fg))

        async def speichern():
            zeilen = []
            for p, fn, fv, fg in felder:
                name = f"{(fn.value or '').strip()}, {(fv.value or '').strip()}".strip(", ")
                if not (fn.value or "").strip():
                    continue
                if p.schluessel and name.lower() == p.name.lower() and not fg.value:
                    continue                                  # unverändert
                zeilen.append({"zeile": p.platz, "platz": p.platz, "nachname": fn.value, "vorname": fv.value,
                               "geschlecht": fg.value or ""})
            if not zeilen:
                a.toast("Keine neuen oder geänderten Namen.", rueck=False)
                return
            if await a.aendern(gg.namen_uebernehmen, gid, zeilen):
                a.panel_zu()
                namen_panel(a, gid)

        with ui.element("div").classes("m-paktionen"):
            knopf("Namen speichern", speichern, "primaer", "check")

    a.panel(f"Namen – {g.name}", bauen)


def anreise_hinweis(a, kennung: str) -> None:
    """4.22: In der Anreise: Gästegruppen dieses Tages – Plätze mit/ohne Namen, Zimmer reserviert, Namen nachtragen."""
    from datetime import date

    from . import gruppen_kern as gg

    try:
        tag = date.fromisoformat(kennung)
        gruppen = gg.anreisetage(tag).get(tag, [])
    except Exception:                                  # noqa: BLE001 – Zusatz
        return
    for g in gruppen:
        offen = len(gg.offene_plaetze(g))
        with ui.element("div").classes("m-merk-zeile m-paktionen").style(
                "align-items:center;margin:0 0 6px;padding:8px 12px;border:1px solid var(--rand);border-radius:8px"):
            ui.icon("groups")
            with ui.element("div").style("flex:1;min-width:0"):
                ui.label(f"Gästegruppe {g.name} · {g.personen} Personen · {g.von:%d.%m.} – {g.bis:%d.%m.%Y}").classes(
                    "m-name")
                ui.label(f"{g.benannt} mit Namen (stehen unten in der Liste)"
                         + (f" · {offen} Plätze ohne Namen – Zimmer reserviert, stehen als „Name folgt“ auf der "
                            "Anreiseliste" if offen else "") + f" · {g.stufen_text()}").classes("m-zweite").style(
                    "white-space:normal")
            if offen:
                knopf("Namen eintragen", lambda g=g: namen_panel(a, g.id), "leise", "person_add",
                      "Namen der Gäste einfügen oder als Datei einlesen")
            knopf("Gruppe", lambda: a.oeffnen("mieter", ansicht="gruppen"), "leise", "open_in_new",
                  "Zur Übersicht der Gästegruppen")

