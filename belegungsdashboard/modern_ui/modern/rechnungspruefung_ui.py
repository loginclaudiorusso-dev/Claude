"""4.30: Rechnungsprüfung auf der Seite Reinigungskosten – hochladen, zuordnen, vergleichen, entscheiden."""

from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from nicegui import run, ui

from . import rechnungspruefung_kern as rp
from .ui_bausteine import knopf

FELD = "dense outlined dark"
FARBE = {"ok": "ok", "mehr": "krit", "weniger": "warn", "fremd": "krit"}
STUFE = {"ok": "stimmt", "mehr": "zu viel berechnet", "weniger": "weniger berechnet", "fremd": "unklar"}
STATUS_FARBE = {"offen": "warn", "ok": "ok", "reklamiert": "krit"}


def _komma(x) -> str:
    return str(x or "").replace(".", ",")


def hochladen_knopf(a, monat: str, standorte: list[str]) -> None:
    ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

    async def fertig(e):
        f = e.files[0] if hasattr(e, "files") else e.file
        ordner.mkdir(parents=True, exist_ok=True)
        ziel = ordner / ("rechnung" + Path(f.name).suffix.lower())
        await f.save(ziel)
        up.reset()
        try:
            r = await run.io_bound(rp.einlesen, ziel, monat, standorte)
        except (ValueError, OSError) as exc:
            a.toast(str(exc), fehler=True, rueck=False)
            return
        a.rk_rechnung = r
        a.rk_monat = r["monat"]
        await a.laden(voll=False)
    up = ui.upload(auto_upload=True, on_upload=fertig).props('accept=".pdf,.xml,.xlsx,.xlsm"').classes("hidden")
    knopf("Rechnung prüfen …", lambda: up.run_method("pickFiles"), "leise", "fact_check",
          "Rechnung der Reinigungsfirma (PDF, E-Rechnung oder Excel) mit dieser Aufstellung vergleichen")


def _tabelle(vs) -> None:
    sp = "minmax(200px,1.2fr) 120px 120px 120px 150px minmax(200px,1.4fr)"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp};margin-top:10px"):
        for t in ("", "INNternat", "Rechnung", "Differenz", "Ergebnis", "Grund"):
            ui.label(t)
    soll, ist = rp.summe(vs)
    for v in vs:
        with ui.element("div").classes("m-raster m-zeile m-re-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(v.titel).classes("m-name").style("white-space:normal")
            ui.label(rp._eur(v.soll)).classes("m-mono")
            ui.label(rp._eur(v.ist)).classes("m-mono")
            ui.label(("+" if v.diff > 0 else "") + rp._eur(v.diff) if v.diff else "–").classes("m-mono")
            ui.label(STUFE[v.stufe]).classes(f"m-kstufe {FARBE[v.stufe]}")
            ui.label(v.text).classes("m-zweite").style("white-space:normal")
    with ui.element("div").classes("m-raster m-zeile m-re-zeile").style(f"grid-template-columns:{sp};font-weight:700"):
        ui.label("Gesamt netto")
        ui.label(rp._eur(soll)).classes("m-mono")
        ui.label(rp._eur(ist)).classes("m-mono")
        ui.label(("+" if ist > soll else "") + rp._eur(ist - soll) if ist != soll else "–").classes("m-mono")


def pruefung(a, auf) -> None:
    """Die offene Rechnung (``a.rk_rechnung``) über der Aufstellung des Monats."""
    r = a.rk_rechnung
    r["standorte"], r["monat"] = list(auf.standorte), auf.monat          # Auswahl oben auf der Seite gilt
    try:
        andere = rp.fuer(auf.monat, auf.standorte, r["id"])
    except ValueError as exc:
        ui.label(str(exc)).classes("m-warn-text")
        return

    async def weg():
        a.rk_rechnung = None
        await a.laden(voll=False)

    async def speichern(status: str):
        def aktion() -> str:                           # erst schließen, dann lädt die Seite einmal mit der Liste
            text = rp.speichern(r, status)
            a.rk_rechnung = None
            return text
        aktion.recht, aktion.ohne_rueckgaengig = rp.speichern.recht, True
        await a.aendern_leicht(aktion)

    def alle() -> list[dict]:
        return [p for x in andere for p in x["positionen"]] + r["positionen"]

    async def rueckfrage():
        betreff, text = rp.rueckfrage(r | {"positionen": alle()}, rp.vergleichen(auf, alle()))
        _rueckfrage_panel(a, betreff, text)

    with ui.element("section").classes("m-block m-re").style("margin:12px 0;padding:14px"):
        with ui.element("div").classes("m-paktionen").style("align-items:center;flex-wrap:wrap"):
            ui.label("Rechnung prüfen").classes("m-btitel").style("flex:1")
            ui.input("Rechnungsnummer", value=r["nummer"], on_change=lambda e: r.update(nummer=e.value)).classes(
                "m-feld").props(FELD).style("width:220px;flex:none")
            ui.label(" · ".join(x for x in (r["art"], f"vom {r['datum'][8:10]}.{r['datum'][5:7]}.{r['datum'][:4]}"
                                            if r["datum"] else "") if x)).classes("m-zweite")
        ui.label("Verglichen wird mit dem Monat und Standort, die oben gewählt sind. Alle Beträge netto.").classes("m-zweite")
        for h in r.get("hinweise") or []:
            ui.label(h).classes("m-warn-text").style("white-space:normal")
        if andere:
            ui.label("Dazu gerechnet: " + ", ".join(x["nummer"] or x["id"] for x in andere)
                     + " (schon erfasst für denselben Monat)").classes("m-zweite").style("white-space:normal")
        netto = ui.label().classes("m-warn-text").style("white-space:normal")
        ui.label("Positionen der Rechnung").classes("m-abschnitt")
        kasten = ui.element("div")
        ergebnis = ui.element("div")

        def rechnen():
            netto.set_text(rp.netto_hinweis(r))
            ergebnis.clear()
            with ergebnis:
                ui.label("Vergleich").classes("m-abschnitt")
                _tabelle(rp.vergleichen(auf, alle()))

        def zeilen():
            kasten.clear()
            sp = "minmax(220px,1.6fr) 90px 110px 120px minmax(220px,1fr) 44px"
            with kasten:
                with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                    for t in ("Text", "Menge", "Einzelpreis", "Betrag netto", "Gehört zu", ""):
                        ui.label(t)
                for p in r["positionen"]:
                    def setzen(e, p=p, k="text"):
                        p[k] = e.value or ""
                        rechnen()
                    with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp};align-items:center"):
                        ui.input(value=p["text"], on_change=lambda e, p=p: p.update(text=e.value or "")).props(FELD)
                        for k in ("menge", "einzel", "betrag"):
                            ui.input(value=_komma(p[k]), on_change=lambda e, s=setzen, k=k: s(e, k=k)).props(
                                FELD + " debounce=400")
                        ui.select(rp.WAHL, value=p["block"], on_change=lambda e, s=setzen: s(e, k="block")).props(
                            FELD + ' options-dense popup-content-class="m-popup"')

                        def raus(p=p):
                            r["positionen"].remove(p)
                            zeilen()
                            rechnen()
                        knopf("", raus, "leise", "delete", "Position entfernen")

                def dazu():
                    r["positionen"].append({"text": "", "menge": "", "einzel": "", "betrag": "", "block": rp.OHNE})
                    zeilen()
                    rechnen()
                knopf("Position hinzufügen", dazu, "leise", "add")
        zeilen()
        rechnen()
        ui.input("Notiz", value=r["notiz"], on_change=lambda e: r.update(notiz=e.value or "")).classes("m-feld").props(FELD)
        with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
            knopf("In Ordnung", lambda: speichern("ok"), "primaer", "check", "Als geprüft und in Ordnung speichern")
            knopf("Reklamieren", lambda: speichern("reklamiert"), "", "report", "Als reklamiert speichern")
            knopf("Zwischenspeichern", lambda: speichern("offen"), "leise", "save")
            knopf("Rückfrage an die Firma …", rueckfrage, "leise", "mail", "Text mit den Abweichungen – wird nicht gesendet")
            knopf("Schließen", weg, "leise", "", "Ohne Speichern schließen")


def _rueckfrage_panel(a, betreff: str, text: str) -> None:
    def bauen():
        ui.label("Wird nicht von selbst gesendet. Bitte vorher durchlesen.").classes("m-ptext")
        b = ui.input("Betreff", value=betreff).classes("m-feld").props(FELD)
        t = ui.textarea("Text", value=text).classes("m-feld").props(FELD + " rows=16 autogrow")

        async def outlook():
            from . import fm_mail_kern
            from . import gebaeudereinigung_kern as gr

            an = gr.einstellungen().get("auftragnehmer_mail") or ""
            if not an:
                a.toast("Die E-Mail der Reinigungsfirma fehlt (Gebäudereinigung → Einstellungen).", fehler=True, rueck=False)
                return
            if grund := await run.io_bound(fm_mail_kern.entwurf, an, b.value, t.value):
                a.toast(grund, fehler=True, rueck=False)
        with ui.element("div").classes("m-paktionen"):
            knopf("Als Outlook-Entwurf öffnen", outlook, "primaer", "mail")
            knopf("Kopieren", lambda: (ui.clipboard.write(f"{b.value}\n\n{t.value}"), a.toast("Kopiert", rueck=False)), "",
                  "content_copy")
            knopf("Schließen", a.panel_zu, "leise")
    a.panel("Rückfrage an die Reinigungsfirma", bauen)


def liste(a, rechnungen: list[dict]) -> None:
    """Gespeicherte Rechnungen des angezeigten Monats."""
    if not rechnungen:
        return
    from . import netz_kern, seiten

    ui.label("Rechnungen zu diesem Monat").classes("m-abschnitt")
    for r in rechnungen:
        async def oeffnen(r=r):
            import copy

            a.rk_rechnung = copy.deepcopy(r) | {"hinweise": [], "quelle": ""}
            await a.laden(voll=False)

        def original(r=r):
            p = netz_kern.basis() / r["datei"]
            if not seiten._datei_oeffnen(str(p)):
                ui.download(p)
        diff = rp.Decimal(r["ist"]) - rp.Decimal(r["soll"])
        with ui.element("div").classes("m-paktionen m-re-liste").style("align-items:center;flex-wrap:wrap"):
            ui.label(f"{r['nummer'] or r['id']} · {rp._eur(sum((rp._betrag(p) for p in r['positionen']), rp.Decimal(0)))} netto").classes(
                "m-name")
            ui.label(rp.STATUS[r["status"]]).classes(f"m-kstufe {STATUS_FARBE[r['status']]}")
            ui.label(f"Differenz bei der Prüfung {rp._eur(diff)} · {r['am'][8:10]}.{r['am'][5:7]}.{r['am'][:4]} {r['von']}"
                     + (f" · {r['notiz']}" if r["notiz"] else "")).classes("m-zweite").style("white-space:normal;flex:1")
            knopf("Öffnen", oeffnen, "leise", "edit")
            if r["datei"]:
                knopf("Original", original, "leise", "description")
            knopf("", lambda r=r: a.aendern_leicht(rp.loeschen, r["id"]), "leise", "delete",
                  "Aus der Prüfung entfernen – das Original bleibt im Ordner")
