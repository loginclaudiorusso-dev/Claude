"""Seite „Daten & Import“: je Quelle eine Karte mit Stand und „Hochladen“. Gelesen wird erst als Vorschau im Panel
rechts; übernommen wird nach Bestätigung (Rückgängig möglich). Dazu Gebäudeplan prüfen, ZKL-Abgleich, Pivot und
Kapazitäten, Statistik-Listen und manuelle Einträge."""

from __future__ import annotations

import tempfile
import uuid
from datetime import date
from pathlib import Path

from fastapi import Request
from nicegui import app, run, ui

from belegung import importe, konfig

from . import daten_kern as dk
from . import standort_kern
from . import seiten
from .ui_bausteine import knopf
from . import rechte_kern, standort_schutz
from .standort_kern import kurz as zkurz

UPLOAD = Path(tempfile.gettempdir()) / "belegung_uploads"
EINGEFUEGT: dict[str, dict] = {}          # Kennung → {"text", "html"} (eingefügter Gebäudeplan, kurz zwischengelagert)


@app.post("/einfuegen")
async def _einfuegen_empfangen(request: Request) -> dict:
    """Eingefügter Inhalt kommt per POST (kann größer sein als eine Socket-Nachricht); nur vom eigenen Rechner."""
    if request.client is None or request.client.host not in ("127.0.0.1", "::1", "localhost"):
        return {"id": ""}
    daten = await request.json()
    kennung = uuid.uuid4().hex
    EINGEFUEGT.clear()
    EINGEFUEGT[kennung] = {"text": str(daten.get("text") or ""), "html": str(daten.get("html") or "")}
    return {"id": kennung}


def daten(a) -> None:
    a.daten = {"quellen": dk.uebersicht(), "plan": seiten.sk.neuer_plan(), "kap": dk.kapazitaeten(),
               "manuell": dk.manuelle(), "bloecke": dk.uwt_bloecke()}


def _hochladen(a, text: str, endungen: str, bei_dateien, mehrere: bool = False, art: str = ""):
    """Knopf, der den Dateidialog öffnet; ``bei_dateien(liste[(Pfad, Name)])`` bekommt die gespeicherten Dateien."""
    ordner = UPLOAD / uuid.uuid4().hex[:8]

    async def fertig(e):
        dateien = []
        for f in (e.files if hasattr(e, "files") else [e.file]):
            ziel = ordner / Path(f.name).name
            await f.save(ziel)
            dateien.append((ziel, Path(f.name).name))
        up.reset()
        await bei_dateien(dateien)

    up = ui.upload(multiple=mehrere, auto_upload=True, on_multi_upload=fertig if mehrere else None,
                   on_upload=None if mehrere else fertig).props(f'accept="{endungen}"').classes("hidden")
    return knopf(text, lambda: up.run_method("pickFiles"), art, "upload")


def zeichnen(a) -> None:
    d = a.daten
    q = {x.schluessel: x for x in d["quellen"]}
    with a.inhalt:
        with ui.element("div").classes("m-zwei"):
            goslar = standort_kern.ist_goslar()
            _karte(a, q["anreisen"], lambda: _hochladen(a, "Anreiselisten hochladen",
                                                        ".xlsx,.xlsm,.csv" if goslar else ".pdf,.xlsx,.xlsm,.csv",
                                                        lambda f: _anreisen_vorschau(a, f), True, "primaer"),
                   "Je Kurs eine Liste oder die Einheitsliste. Personen werden über die TN-ID wiedererkannt – Abreisen und "
                   "Erinnerungen bleiben bei einem neuen Upload erhalten. Neue Dateien in den Ordnern „Listen“ und „UWT“ "
                   "werden beim Start automatisch eingelesen." if goslar else
                   "PDF „Teilnehmer Beginn“ aus der Teilnehmerverwaltung: P = Pendler, ohne P Internat (K = Kostenzusage). Anreise ist der Eintritt, "
                   "Abreise das Ende der Maßnahme. Personen werden über Name und Anreisetag wiedererkannt – Abreisen und "
                   "Erinnerungen bleiben bei einem neuen Upload erhalten.",
                   lambda: knopf("Ordner jetzt einlesen", lambda: _ordner(a), "leise", "folder_open",
                                 " · ".join(f"{k}: {v}" for k, v in dk.eingangsordner().items())))
            gemeinsam = standort_schutz.gemeinsam_darf()        # 5.2: Quellen für alle Standorte nur strategisch
            if rechte_kern.darf("strategisch"):
                _austausch_block(a)                # 1.05: Austausch mit dem anderen Programm
            if not standort_kern.ist_goslar():     # UWT, Schlüssellisten, ZKL und Prognose-Quellen: nur Goslar
                _gebaeudeplan_block(a, d, q)
                _standort_hinweis()
                return
            _karte(a, q["uwt"], lambda: _hochladen(a, "UWT-Plan oder Klassenliste hochladen", ".xlsx,.xlsm,.pdf",
                                                   lambda f: _uwt_vorschau(a, f)),
                   "Blockschulplan (PDF), Anreisekalender (Excel) oder Klassenübersicht mit DZ-Partnern.",
                   lambda: _uwt_bloecke(a))
            _gebaeudeplan_block(a, d, q)
            with ui.element("section").classes("m-block"):
                ui.label("Schlüssellisten (An- und Abreisen vom Empfang)").classes("m-btitel")
                ui.label("Wo der Schlüssel ausgegeben wurde, wohnt die Person. Die Listen werden mit Planung und "
                         "Gebäudeplan verglichen; Abweichungen übernehmen Sie nach Prüfung – die Planung gilt dann auch "
                         "gegen einen veralteten Gebäudeplan.").classes("m-ptext")
                with ui.element("div").classes("m-paktionen"):
                    _hochladen(a, "Schlüssellisten abgleichen", ".xlsx,.xlsm", lambda f: _schluessel_panel(a, f), True,
                               "primaer")
            with ui.element("section").classes("m-block"):
                ui.label("Zimmerkontrollliste (ZKL) und Zimmer-Pivot").classes("m-btitel")
                ui.label(f"ZKL: {q['zkl'].stand}").classes("m-name")
                ui.label(f"Zimmer-Pivot: {q['zimmerpivot'].stand}").classes("m-name")
                with ui.element("div").classes("m-paktionen"):
                    _hochladen(a, "ZKL hochladen", ".xlsx,.xlsm", lambda f: _einfach(a, dk.zkl_importieren, f, zkl=True))
                    knopf("ZKL-Abgleich …", lambda: _zkl_panel(a), "leise", "compare_arrows")
                    _hochladen(a, "Zimmer-Pivot hochladen", ".xlsx,.xlsm", lambda f: _einfach(a, dk.zimmerpivot_importieren, f))
            if not gemeinsam:
                return
            with ui.element("section").classes("m-block"):
                ui.label(q["pivot"].titel).classes("m-btitel")
                ui.label(q["pivot"].stand).classes("m-name")
                if q["pivot"].hinweis:
                    ui.label(q["pivot"].hinweis).classes("m-zweite")
                with ui.element("div").classes("m-paktionen"):
                    _hochladen(a, "Andere Pivot-Datei …", ".xlsx,.xlsm", lambda f: _pivot(a, f))
                    knopf("Vom Server aktualisieren", lambda: a.aendern(dk.pivot_vom_server), "leise", "cloud_download")
                    knopf("Pivot-Struktur …", lambda: _pivot_struktur(a), "leise", "table_chart",
                          "Nur nötig, wenn eine Datei anders aufgebaut ist als üblich")
                ui.label("Kapazitäten (Plätze)").classes("m-ktitel")
                felder = {}
                with ui.element("div").classes("m-kap"):
                    ui.label("")
                    ui.label("Netto").classes("m-zweite")
                    ui.label("Brutto").classes("m-zweite")
                    for s, w in d["kap"].items():
                        ui.label(konfig.STANDORT_LABEL[s]).classes("m-name")
                        felder[(s, "netto")] = ui.number(value=w["netto"], min=0, step=1, format="%d").classes("m-feld").props(
                            "dense outlined dark")
                        felder[(s, "brutto")] = ui.number(value=w["brutto"], min=0, step=1, format="%d").classes("m-feld").props(
                            "dense outlined dark")
                knopf("Kapazitäten speichern", lambda: a.aendern(dk.kapazitaeten_speichern, {
                    s: {"netto": int(felder[(s, "netto")].value or 0), "brutto": int(felder[(s, "brutto")].value or 0)}
                    for s in d["kap"]}), "", "check")
            for art in importe.ARTEN:
                x = q[f"import:{art}"]
                _karte(a, x, lambda art=art: _hochladen(a, "Excel hochladen", ".xlsx,.xlsm,.csv",
                                                        lambda f, art=art: _statistik(a, art, f)),
                       "Für Statistik und Prognose. Ein neuer Import ersetzt den bisherigen vollständig.",
                       (lambda art=art: knopf("Entfernen", lambda: a.aendern(dk.statistik_loeschen, art), "leise", "delete"))
                       if "noch keine" not in x.stand else None)
            _manuell(a, q["manuell"])
            _massnahmen_block(a)


def _massnahmen_block(a) -> None:
    """0.50: Quellen der Maßnahmen-Prognose – Maßnahmen-Pivot und Anreiselisten (Word/PDF) für Pendler/Internat."""
    from . import massnahmen_kern as mk

    st = mk.stand()
    pv, li = st["pivot"], st["listen"]
    with ui.element("section").classes("m-block"):
        ui.label("Maßnahmen-Prognose").classes("m-btitel")
        ui.label(f"Maßnahmen-Pivot: {pv['kurse']} Kurse, {pv['von'][:10]} – {pv['bis'][:10]} (eingelesen {pv['importiert_am'][:10]})"
                 if pv else "Maßnahmen-Pivot: noch keiner").classes("m-name")
        ui.label(f"Anreiselisten: {li['kurse']} Kurse aus {len(li['dateien'])} Datei(en)" if li else
                 "Anreiselisten (Pendler/Internat): noch keine").classes("m-name")
        ui.label("Pivot mit Personen und ihren Maßnahmen je Tag (z. B. „pivot_TNHM.xlsx“). Gespeichert werden die "
                 "Teilnehmerzahlen je Kurs und Tag und – fürs Bestandsmodell – je Teilnahme nur eine fortlaufende Nummer "
                 "(bei jedem Einlesen neu vergeben), Kurs, Ein- und Austritt; keine Namen. Anreiselisten „Teilnehmer Beginn“ als Word oder PDF: "
                 "P = Pendler, ohne P Internat, K = Kostenzusage; übernommen werden nur Zählwerte je Kurs. Große Pivots "
                 "brauchen ein paar Minuten.").classes("m-ptext")
        pivot_ordner_zeile(a)                           # 3.7: automatisch aus dem Ordner „Pivot“

        def laeuft(titel: str, text: str) -> None:
            def bauen():
                with ui.element("div").classes("m-zeile-flex"):
                    ui.spinner(size="md")
                    ui.label(text).classes("m-ptext")
                ui.label("Das Fenster kann offen bleiben – die Bestätigung erscheint hier.").classes("m-zweite")
            a.panel(titel, bauen)

        def fertig(titel: str, zeilen: list[tuple[str, str]], fehler: list[str]) -> None:
            def bauen():
                if zeilen:
                    ui.label("Eingelesen ✓" if not fehler else "Teilweise eingelesen").classes("m-pille ok" if not fehler else "m-pille warn")
                for name, text in zeilen:
                    with ui.element("div").classes("m-liste-zeile"):
                        ui.label(name).classes("m-name")
                        ui.label(text).classes("m-zweite").style("white-space:normal")
                for f in fehler:
                    ui.label(f).classes("m-pille krit").style("white-space:normal")
                async def hin():
                    a.panel_zu()
                    await a.oeffnen("auswertung", ansicht="massnahmen")
                with ui.element("div").classes("m-paktionen"):
                    knopf("Zur Maßnahmen-Prognose", hin, "primaer", "insights")
                    knopf("Schließen", a.panel_zu, "leise")
            a.panel(titel, bauen)

        async def pivot(dateien):
            ok, fehler = [], []
            for pfad, name in dateien:
                laeuft("Maßnahmen-Pivot wird eingelesen", f"{name} wird gelesen – bei großen Dateien einige Minuten …")
                try:
                    erg = await run.io_bound(mk.pivot_lesen, pfad)
                    try:                              # 3.7: dieselbe Datei liefert die Teilnehmerliste (Hilfsmittel)
                        from . import teilnehmer_kern as tk

                        ok.append(("Teilnehmerliste", await run.io_bound(tk.einlesen, str(pfad), name, a.heute)))
                    except Exception:                 # noqa: BLE001 – ohne TN-Nummern: nur die Prognose
                        pass
                except Exception as exc:          # noqa: BLE001
                    fehler.append(f"{name}: {exc}")
                    continue
                finally:
                    Path(pfad).unlink(missing_ok=True)
                if await a.aendern(mk.pivot_schritt, erg, name):
                    ok.append((name, erg.text + f" · {len(erg.bestand.get('aufenthalte', []))} Aufenthalte (nur Nummern, "
                                                "keine Namen) – Prüfbericht unter Steuerung → Prüfbericht"))
            fertig("Maßnahmen-Pivot", ok, fehler)

        async def listen(dateien):
            ok, fehler = [], []
            laeuft("Anreiselisten werden eingelesen", f"{len(dateien)} Datei(en) …")
            for pfad, name in dateien:
                try:
                    kurse = await run.io_bound(mk.listen_lesen, pfad)
                except Exception as exc:          # noqa: BLE001
                    fehler.append(f"{name}: {exc}")
                    continue
                finally:
                    Path(pfad).unlink(missing_ok=True)
                if await a.aendern(mk.listen_schritt, kurse, name):
                    tn = sum(k["tn"] for k in kurse.values())
                    pe = sum(k["pendler"] for k in kurse.values())
                    ok.append((name, f"{len(kurse)} Kurse, {tn} Teilnehmende, davon {pe} Pendler "
                                     f"({round(100 * pe / tn) if tn else 0} %) · nur Zählwerte gespeichert"))
            fertig("Anreiselisten", ok, fehler)

        with ui.element("div").classes("m-paktionen"):
            _hochladen(a, "Maßnahmen-Pivot hochladen", ".xlsx,.xlsm", pivot, False, "primaer")
            _hochladen(a, "Anreiselisten (Word/PDF)", ".docx,.pdf", listen, True)
            knopf("Zur Maßnahmen-Prognose", lambda: a.oeffnen("auswertung", ansicht="massnahmen"), "leise", "insights")


def pivot_ordner_zeile(a) -> None:
    """3.7: Ordner, aus dem INNternat den Cubes-Pivot von selbst liest (Maßnahmen-Prognose + Teilnehmerliste)."""
    from . import pivot_ordner as po

    st = po.stand()
    z = st["zuletzt"]
    ui.label("Automatisch: Liegt im Ordner unten eine neue oder geänderte Excel-Datei, liest INNternat sie innerhalb von "
             "5 Minuten ein – die Inventarliste in die Hilfsmittel (abgleichen, nichts doppelt), den Cubes-Pivot in "
             "die Maßnahmen-Prognose und die Teilnehmerliste. Hochladen ist dann nicht mehr nötig."
             ).classes("m-zweite").style("white-space:normal;max-width:900px")
    ui.label(f"Ordner: {st['ordner']}" + ("" if st["dateien"] else " · noch keine Excel-Datei darin")).classes(
        "m-name").style("white-space:normal")
    je = st.get("je_datei") or {}
    for name in st["dateien"]:
        x = je.get(name) or {}
        ui.label(f"{name}: " + (f"eingelesen {x.get('zeit', '')[:16].replace('T', ' ')} – {x.get('text', '')}"
                                if x else "noch nicht eingelesen")).classes("m-zweite").style(
            "white-space:normal;max-width:900px")
    if z and not st["dateien"]:
        ui.label(f"Zuletzt: {z.get('datei')} – {z.get('text', '')}").classes("m-zweite")
    feld = ui.input("Anderer Ordner (leer = „Pivot“ im Datenordner)", value=st["ordner"] if st["eigen"] else "").classes(
        "m-feld").props("dense outlined dark clearable").style("max-width:720px;width:100%")

    async def jetzt():
        a.toast("Dateien werden gelesen – bei großen Pivots einige Minuten …", rueck=False)
        text = await run.io_bound(po.pruefen, True, a.heute)
        a.toast(text or "Keine Excel-Datei im Ordner", rueck=False,
                fehler=not text or "nicht gelesen" in text or "nicht erkannt" in text)
        await a.laden()
    with ui.element("div").classes("m-paktionen"):
        knopf("Ordner speichern", lambda: a.aendern_leicht(po.ordner_setzen, feld.value or ""), "", "save")
        knopf("Jetzt aus dem Ordner einlesen", jetzt, "leise", "sync")


def _gebaeudeplan_block(a, d, q) -> None:
    with ui.element("section").classes("m-block"):
        ui.label(q["gebaeudeplan"].titel).classes("m-btitel")
        ui.label(q["gebaeudeplan"].stand).classes("m-name")
        if q["gebaeudeplan"].hinweis:
            ui.label(q["gebaeudeplan"].hinweis).classes("m-zweite")
        ui.label("Neuer Export aus dem Belegungssystem (Word). Er wird erst mit dem Zimmerplan verglichen; bei "
                 "Unterschieden wählen Sie, was gilt.").classes("m-ptext")
        with ui.element("div").classes("m-paktionen"):
            _hochladen(a, "Gebäudeplan hochladen", ".docx", lambda f: _plan_lesen(a, f), art="primaer")
            knopf("Aus Zwischenablage einfügen …", lambda: _plan_einfuegen(a), "leise", "content_paste",
                  "Gebäudeansicht im Belegungssystem markieren (Strg+A), kopieren (Strg+C) und hier einfügen")
            if d["plan"] is not None:
                plan, kennung, unterschiede = d["plan"]
                knopf(f"Neu im Ordner: {plan.datei} prüfen …", lambda: seiten._plan_panel(a, plan, kennung, unterschiede)
                      if unterschiede else seiten.plan_uebernehmen(a, plan, [], kennung), "gruen")


def _standort_hinweis() -> None:
    s = standort_kern.aktiv()
    with ui.element("section").classes("m-block"):
        ui.label(f"Standort {s.name}").classes("m-btitel")
        ui.label("Hier gibt es zunächst Anreiselisten und den Gebäudeplan des Standorts. UWT, Schlüssellisten, ZKL und "
                 "Zimmer-Pivot sind auf die Goslarer Listen zugeschnitten und kommen dazu, sobald es die Listen von hier "
                 "gibt. Die Quellen der Prognose (Belegungs-Pivot, Kapazitäten, Statistik) gelten für alle Standorte und "
                 "werden im Standort Goslar gepflegt.").classes("m-ptext")

def _karte(a, q: dk.Quelle, knopf_bauen, text: str, extra=None) -> None:
    with ui.element("section").classes("m-block"):
        ui.label(q.titel).classes("m-btitel")
        ui.label(q.stand).classes("m-name")
        if q.hinweis:
            ui.label(q.hinweis).classes("m-zweite")
        ui.label(text).classes("m-ptext")
        with ui.element("div").classes("m-paktionen"):
            knopf_bauen()
            if extra:
                extra()


async def _schluessel_panel(a, dateien) -> None:
    """Schlüssellisten gegen Planung und Gebäudeplan – Korrekturen ankreuzen (laufende Aufenthalte vorausgewählt)."""
    from belegung import zimmerplan as zp

    from . import schluessel_kern as sk

    def lesen_und_vergleichen():
        stand, eintraege, fehler = zp.laden(), [], []
        for pfad, name in dateien:
            try:
                eintraege += sk.lesen(pfad, name, stand)
            except Exception as exc:           # noqa: BLE001 – andere Dateien trotzdem
                fehler.append(str(exc))
        return sk.vergleichen(stand, eintraege), fehler

    punkte, fehler = await run.io_bound(lesen_und_vergleichen)
    wahl = {i: p.art == "korrigieren" and p.laeuft for i, p in enumerate(punkte)}

    def bauen():
        for f in fehler:
            ui.label(f).classes("m-pille krit").style("white-space:normal")
        zahl = {k: sum(1 for p in punkte if p.art == k) for k in ("stimmt", "korrigieren", "nur_plan", "unbekannt",
                                                                  "zimmer_unbekannt")}
        ui.label(f"{len(punkte)} Zeilen · {zahl['stimmt']} stimmen · {zahl['korrigieren']} zu korrigieren · "
                 f"{zahl['nur_plan'] + zahl['unbekannt'] + zahl['zimmer_unbekannt']} nur zur Info. Vorausgewählt sind "
                 "Korrekturen für Aufenthalte, die noch laufen.").classes("m-ptext")
        sp = "34px minmax(150px, 1.2fr) 150px 90px minmax(220px, 2fr)"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("", "Name", "Zeitraum", "Schlüssel", "Ergebnis"):
                ui.label(t)
        for i, p in enumerate(punkte):
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                cb = ui.checkbox(value=wahl[i]).props("dark dense")
                if p.art != "korrigieren":
                    cb.props("disable")
                cb.on_value_change(lambda e, i=i: wahl.__setitem__(i, bool(e.value)))
                with ui.element("div"):
                    ui.label(p.e.name).classes("m-name")
                    ui.label(p.e.datei).classes("m-zweite")
                ui.label(f"{p.e.anreise:%d.%m.}–{p.e.abreise:%d.%m.%y}" if p.e.abreise else f"ab {p.e.anreise:%d.%m.%y}"
                         ).classes("m-mono")
                ui.label(p.e.zimmer_text).classes("m-mono")
                with ui.element("div"):
                    ui.label(p.text).classes("m-ptext " + {"stimmt": "", "korrigieren": "m-warn"}.get(p.art, "m-zweite"))
                    for h in p.hinweise:
                        ui.label(f"⚠ {h}").classes("m-zweite").style("white-space:normal")

        async def los():
            gewaehlt = [p for i, p in enumerate(punkte) if wahl[i]]
            if gewaehlt and await a.aendern(sk.uebernehmen, gewaehlt):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Angehakte Korrekturen übernehmen", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Schlüssellisten abgleichen", bauen, breit=True)


async def _ordner(a) -> None:
    meldungen, aenderungen = await run.io_bound(dk.ordner_importieren_bericht)
    if not meldungen:
        a.toast("Keine neuen Dateien in den Ordnern „Listen“ und „UWT“.", rueck=False)
        return
    await a.laden()
    eingelesen_melden(a, meldungen, aenderungen)


def eingelesen_melden(a, meldungen: list[str], aenderungen: list) -> None:
    """Nach dem Einlesen aus den Ordnern (auch beim Start): Hinweis mit „Was hat sich geändert?“ und Rückgängig."""
    n = sum(1 for x in aenderungen if x.art in ("geaendert", "entfernt"))
    betroffen = sum(1 for x in aenderungen if x.zimmer)
    text = f"Neu eingelesen: {len(meldungen)} Datei(en)"
    if aenderungen:
        text += f" – {len(aenderungen) - n} neu, {n} geändert/entfallen" + (f", {betroffen} Zimmer betroffen" if betroffen else "")
    a.toast(text, extra=("Was hat sich geändert?", lambda: bericht_panel(a, meldungen, aenderungen)), dauer=20)


def bericht_panel(a, meldungen: list[str], aenderungen: list) -> None:
    def bauen():
        ui.label("Aus den Ordnern „Listen“ und „UWT“ automatisch eingelesen (wie im Hauptprogramm):").classes("m-ptext")
        for m in meldungen:
            ui.label(m).classes("m-zweite").style("white-space:normal")
        _aenderungen_zeigen(aenderungen, nachher=True)

        async def zurueck():
            a.panel_zu()
            await a.rueckgaengig()
        with ui.element("div").classes("m-paktionen"):
            knopf("Passt", a.panel_zu, "primaer", "check")
            knopf("Rückgängig machen", zurueck, "", "undo")
            if any(x.zimmer for x in aenderungen):
                knopf("Zu den Anreisen", lambda: a.seite_wechseln("anreisen"), "leise")

    a.panel("Neu eingelesen – was sich geändert hat", bauen, breit=True)


# ---- Anreiselisten ----------------------------------------------------------------------

async def _anreisen_vorschau(a, dateien) -> None:
    v = await run.io_bound(dk.anreisen_lesen, [p for p, _ in dateien], [n for _, n in dateien])
    try:
        aenderungen = await run.io_bound(dk.anreisen_aenderungen, v) if v.listen else []
    except Exception:                          # noqa: BLE001 – der Bericht ist Zusatz, der Import geht trotzdem
        aenderungen = []

    def bauen():
        if v.fehler:
            for f in v.fehler:
                ui.label(f).classes("m-pille krit").style("white-space:normal")
        if not v.listen:
            ui.label("Keine Anreiseliste erkannt.").classes("m-ptext")
            return
        ui.label(f"{len(v.listen)} Liste(n) – das wird übernommen:").classes("m-ptext")
        for datei, tag, gruppe, n, internat in v.zeilen:
            with ui.element("div").classes("m-plan-u"):
                ui.label(f"{tag:%d.%m.%Y} · {gruppe}").classes("m-name")
                ui.label(f"{n} Personen, davon {internat} mit Internat · {datei}").classes("m-zweite")
        for h in v.hinweise[:12]:
            ui.label(h).classes("m-zweite").style("color:var(--orange); white-space:normal")
        _aenderungen_zeigen(aenderungen)

        async def los():
            if await a.aendern(dk.anreisen_uebernehmen, v):
                a.panel_zu()
                tage = sorted({z[1] for z in v.zeilen if z[1] >= a.heute})
                if tage:
                    a.toast(f"Importiert – Zimmer für {tage[0]:%d.%m.} jetzt unter Anreisen zuteilen", rueck=True)

        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Anreiselisten importieren", bauen, breit=True)


def _aenderungen_zeigen(aenderungen: list, nachher: bool = False) -> None:
    """Änderungsbericht vor dem Import (bzw. ``nachher``: nach dem Einlesen aus den Ordnern): geänderte An-/Abreisen
    (mit betroffener Zimmerplanung), entfallene, neue."""
    if not aenderungen:
        ui.label("An den Personen hat sich nichts geändert." if nachher else
                 "Gegenüber dem jetzigen Stand ändert sich an bekannten Personen nichts.").classes("m-zweite")
        return
    n = {art: sum(1 for x in aenderungen if x.art == art) for art in ("geaendert", "entfernt", "neu")}
    betroffen = sum(1 for x in aenderungen if x.zimmer)
    ui.label("Was sich geändert hat" if nachher else "Was sich gegenüber dem jetzigen Stand ändert").classes("m-ktitel")
    ui.label(f"{n['geaendert']} geändert · {n['entfernt']} nicht mehr auf der Liste · {n['neu']} neu"
             + (f" · {betroffen} geplante Zimmer betroffen – " + ("unter Anreisen prüfen" if nachher else
                                                                  "nach dem Import unter Anreisen prüfen") if betroffen else "")
             ).classes("m-ptext")
    titel = {"geaendert": "Geändert", "entfernt": "Nicht mehr auf der Liste", "neu": "Neu"}
    for art in ("geaendert", "entfernt", "neu"):
        liste = [x for x in aenderungen if x.art == art]
        if not liste:
            continue
        ui.label(titel[art]).classes("m-mgruppe")
        for x in liste[:25]:
            with ui.element("div").classes("m-aenderung" + (" betroffen" if x.zimmer else "")):
                ui.label(x.name).classes("m-name")
                ui.label(x.text + (f" · Zimmer {x.zimmer} geplant" if x.zimmer else "")).classes("m-zweite").style(
                    "white-space:normal")
        if len(liste) > 25:
            ui.label(f"+{len(liste) - 25} weitere").classes("m-zweite")


# ---- UWT --------------------------------------------------------------------------------

async def _uwt_vorschau(a, dateien) -> None:
    pfad, name = dateien[0]
    try:
        art, daten_ = await run.io_bound(dk.uwt_lesen, pfad)
    except Exception as exc:                  # noqa: BLE001
        a.toast(f"„{name}“ konnte nicht gelesen werden: {exc}", fehler=True)
        return

    # Blockplan ohne Personenliste: die Anzahl je Klasse kommt aus den Klassenstärken – hier vor dem Import einstellbar
    staerken = dk.klassen_der_liste(daten_) if art == "bloecke" and not daten_.personen else {}

    @ui.refreshable
    def bloecke_zeigen():
        if staerken:
            dk.klassen_anwenden(daten_, staerken)
        zaehlen = [b for b in daten_.bloecke if b.anzahl > 0]
        ui.label(f"{len(zaehlen)} Blöcke zählen · {sum(b.anzahl for b in zaehlen)} Plätze"
                 + (f" · {len(daten_.bloecke) - len(zaehlen)} ohne Internat" if len(zaehlen) < len(daten_.bloecke) else "")
                 ).classes("m-name")
        for b in daten_.bloecke[:30]:
            ui.label(f"{b.klasse} · {b.anzahl} · {b.anreise:%d.%m.%Y} – {b.abreise:%d.%m.%Y} ({(b.abreise - b.anreise).days} Nächte)"
                     ).classes("m-zweite" + (" fertig" if b.anzahl <= 0 else ""))
        if len(daten_.bloecke) > 30:
            ui.label(f"+{len(daten_.bloecke) - 30} weitere").classes("m-zweite")

    def bauen():
        if art == "klassen":
            klassen, hinweise = daten_
            ui.label(f"Klassenübersicht: {len(klassen)} Klassen").classes("m-ptext")
            for k, ps in sorted(klassen.items()):
                ui.label(f"{k}: {len(ps)} Teilnehmende, {sum(1 for p in ps if p.partner)} mit DZ-Partner").classes("m-zweite")
        else:
            ui.label(f"{len(daten_.bloecke)} Blöcke" + (f", {len(daten_.personen)} Personen" if daten_.personen else "")).classes("m-ptext")
            if staerken:
                ui.label("Klassenstärken im Internat").classes("m-abschnitt")
                ui.label("Wie viele Schüler/-innen je Klasse im Internat wohnen – 0 = Klasse zählt nicht (z. B. Chemikanten). "
                         "Wird für die nächsten Importe gespeichert.").classes("m-zweite")
                with ui.element("div").classes("m-klassen"):
                    for k in staerken:
                        n = ui.number(k, value=staerken[k], min=0, max=60, step=1, format="%d").classes("m-feld").props(
                            "dense outlined dark")
                        n.on_value_change(lambda e, k=k: (staerken.__setitem__(k, int(e.value or 0)), bloecke_zeigen.refresh()))
            bloecke_zeigen()
            hinweise = daten_.hinweise
        for h in hinweise[:10]:
            ui.label(h).classes("m-zweite").style("color:var(--orange); white-space:normal")

        async def los():
            if await a.aendern(dk.uwt_uebernehmen, art, daten_, name, staerken or None):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel(f"UWT · {name}", bauen, breit=True)


def _uwt_bloecke(a) -> None:
    def zeigen():
        def bauen():
            bl = a.daten["bloecke"]
            if not bl:
                ui.label("Keine UWT-Blöcke.").classes("m-ptext")
            for b in bl:
                with ui.element("div").classes("m-notiz"):
                    ui.label(f"{b.get('klasse', '')} · {date.fromisoformat(b['anreise']):%d.%m.%Y} – "
                             f"{date.fromisoformat(b['abreise']):%d.%m.%Y}" if b.get("abreise") else b.get("klasse", "")).classes("m-name")
                    ui.label(f"{b.get('anzahl', '')} Personen · {b.get('datei', '')}").classes("m-zweite")
                    knopf("", lambda b=b: a.aendern(dk.uwt_block_loeschen, b["klasse"], b["anreise"]), "leise", "delete",
                          "Block entfernen")

        a.panel("UWT-Blöcke", bauen)

    knopf("Blöcke ansehen", zeigen, "leise", "list")
    knopf("Klassenstärken …", lambda: _klassen_panel(a), "leise", "groups")


def _klassen_panel(a) -> None:
    werte = dk.klassenstaerken()

    def bauen():
        ui.label("Wie viele Schüler/-innen je Klasse im Internat wohnen. Gilt beim nächsten Import eines Blockplans "
                 "(PDF ohne Personenliste); 0 = Klasse zählt nicht.").classes("m-ptext")
        with ui.element("div").classes("m-klassen"):
            for k in werte:
                n = ui.number(k, value=werte[k], min=0, max=60, step=1, format="%d").classes("m-feld").props("dense outlined dark")
                n.on_value_change(lambda e, k=k: werte.__setitem__(k, int(e.value or 0)))

        async def speichern():
            if await a.aendern(dk.klassenstaerken_setzen, dict(werte)):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Klassenstärken im Internat", bauen)


# ---- Gebäudeplan, ZKL, Pivot, Statistik --------------------------------------------------

async def _plan_lesen(a, dateien) -> None:
    pfad, name = dateien[0]
    try:
        plan, unterschiede = await run.io_bound(dk.gebaeudeplan_lesen, pfad)
        kennung = await run.io_bound(dk.gebaeudeplan_ablegen, pfad, name)
    except Exception as exc:                  # noqa: BLE001
        a.toast(f"Der Gebäudeplan konnte nicht gelesen werden: {exc}", fehler=True)
        return
    if not unterschiede:
        await seiten.plan_uebernehmen(a, plan, [], kennung)
        return
    seiten._plan_panel(a, plan, kennung, unterschiede)


def _plan_einfuegen(a) -> None:
    """Gebäudeplan aus der Zwischenablage: Feld anklicken, Strg+V – der Browser liest Text und HTML."""
    def bauen():
        ui.label("Im Belegungssystem die Gebäudeansicht öffnen, alles markieren (Strg+A) und kopieren (Strg+C). "
                 "Dann hier in das Feld klicken und Strg+V drücken. Danach wird wie beim Hochladen mit dem Zimmerplan "
                 "verglichen.").classes("m-ptext")
        feld = ui.element("div").classes("m-einfuegen").props('tabindex="0" contenteditable="true"')
        with feld:
            ui.label("Hier klicken und Strg+V").classes("m-zweite")
        feld.on("paste", lambda e: _plan_eingefuegt(a, e.args), js_handler=(
            "async (e) => { e.preventDefault(); const t = e.clipboardData.getData('text/plain'); "
            "const h = e.clipboardData.getData('text/html'); e.target.closest('.m-einfuegen').classList.add('liest'); "
            "const r = await fetch('/einfuegen', {method: 'POST', headers: {'Content-Type': 'application/json'}, "
            "body: JSON.stringify({text: t, html: h})}); emit((await r.json()).id); }"))
        with ui.element("div").classes("m-paktionen"):
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Gebäudeplan einfügen", bauen)


async def _plan_eingefuegt(a, kennung) -> None:
    daten = EINGEFUEGT.pop(kennung, None) if isinstance(kennung, str) else None
    if not daten or not (daten["text"].strip() or daten["html"].strip()):
        a.toast("Die Zwischenablage war leer – bitte erst im Belegungssystem kopieren.", fehler=True, rueck=False)
        return
    try:
        plan, unterschiede, quelle = await run.io_bound(dk.gebaeudeplan_aus_zwischenablage, daten["text"], daten["html"])
    except ValueError as exc:
        a.toast(str(exc), fehler=True, rueck=False)
        return
    a.panel_zu()
    if not unterschiede:
        await seiten.plan_uebernehmen(a, plan, [], quelle)
        return
    seiten._plan_panel(a, plan, quelle, unterschiede)


async def _einfach(a, aktion, dateien, zkl: bool = False) -> None:
    if await a.aendern(aktion, dateien[0][0]) and zkl:
        _zkl_panel(a)


async def _pivot(a, dateien) -> None:
    from . import auswertung_kern as ak

    if await a.aendern(dk.pivot_setzen, dateien[0][0], dateien[0][1]):
        await run.io_bound(ak.datenstand, True)


async def _pivot_struktur(a) -> None:
    """Aufbau der Pivot-Datei festlegen – mit Vorschau, die sofort zeigt, ob die Einstellungen passen."""
    try:
        st = await run.io_bound(dk.pivot_struktur)
    except ValueError as exc:
        a.toast(str(exc), fehler=True, rueck=False)
        return
    felder = dict(st["profil"])
    pfad = st["pfad"]
    zustand = {"ok": False, "text": "Datei wird gelesen …"}

    @ui.refreshable
    def ergebnis():
        ui.label(zustand["text"]).classes("m-ptext").style(
            "white-space:normal;" + ("" if zustand["ok"] else "color:var(--orange)"))

    async def pruefen():
        zustand["ok"], zustand["text"] = await run.io_bound(dk.pivot_vorschau, pfad, dict(felder))
        ergebnis.refresh()

    def setzen(k, v):
        felder[k] = v
        return pruefen()

    def bauen():
        ui.label(f"{pfad.name} – nur nötig, wenn eine Datei anders aufgebaut ist als üblich. Die Vorschau zeigt sofort, "
                 "ob die Einstellungen passen.").classes("m-ptext")
        props = 'dense outlined dark options-dense popup-content-class="m-popup"'
        ui.input("Profilname", value=felder["name"]).classes("m-feld").props("dense outlined dark").on_value_change(
            lambda e: felder.__setitem__("name", e.value))
        ui.select(dk.PIVOT_MODUS, value=felder["sheet_modus"], label="Tabellenblatt").classes("m-feld").props(
            props).on_value_change(lambda e: setzen("sheet_modus", e.value))
        if st["blaetter"]:
            ui.select(st["blaetter"], value=felder["sheet_name"] if felder["sheet_name"] in st["blaetter"] else None,
                      label="Blattname (bei festem Tabellenblatt)").classes("m-feld").props(props).on_value_change(
                lambda e: setzen("sheet_name", e.value))
        ui.select(dk.PIVOT_AUSRICHTUNG, value=felder["ausrichtung"], label="Ausrichtung").classes("m-feld").props(
            props).on_value_change(lambda e: setzen("ausrichtung", e.value))
        ui.select(dk.PIVOT_EBENEN, value=int(felder["hierarchie_ebenen"]), label="Ebenen").classes("m-feld").props(
            props).on_value_change(lambda e: setzen("hierarchie_ebenen", e.value))
        for k, t in (("kopfzeilen_marker", "Kopfzeilen-Text"), ("zwischensummen_suffix", "Zwischensummen-Endung"),
                     ("datumsformat", "Datumsformat")):
            i = ui.input(t, value=felder[k]).classes("m-feld").props("dense outlined dark")
            i.on("blur", lambda e, k=k, i=i: setzen(k, i.value))
            i.on("keydown.enter", lambda e, k=k, i=i: setzen(k, i.value))
        ui.label("Vorschau").classes("m-ktitel")
        ergebnis()

        async def speichern():
            from . import auswertung_kern as ak

            if await a.aendern(dk.pivot_struktur_speichern, pfad, dict(felder)):
                await run.io_bound(ak.datenstand, True)
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern und anwenden", speichern, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Pivot-Struktur", bauen)
    await pruefen()


def _zkl_panel(a) -> None:
    from belegung import zkl

    async def laden_(box):
        punkte = await run.io_bound(dk.zkl_abgleich)
        box.clear()
        gewaehlt = {p.schluessel for p in punkte if p.art in zkl.VORAUSWAHL}
        with box:
            if not punkte:
                ui.label("Keine offenen Abweichungen zur ZKL.").classes("m-ptext")
                return
            for art in sorted({p.art for p in punkte}):
                ui.label(zkl.ARTEN.get(art, art)).classes("m-ktitel")
                for p in (x for x in punkte if x.art == art):
                    cb = ui.checkbox(f"{zkurz(p.zimmer)}: {p.text}", value=p.schluessel in gewaehlt).props(
                        "dense dark color=primary")
                    cb.on_value_change(lambda e, k=p.schluessel: gewaehlt.add(k) if e.value else gewaehlt.discard(k))

            async def los():
                if await a.aendern(dk.zkl_umsetzen, set(gewaehlt)):
                    a.panel_zu()

            with ui.element("div").classes("m-paktionen"):
                knopf("Gewählte übernehmen, Rest als geprüft", los, "primaer", "check")
                knopf("Abbrechen", a.panel_zu, "leise")

    def bauen():
        ui.label("Abweichungen zwischen ZKL und Zimmerplan. Angehakte werden übernommen, die übrigen als geprüft abgelegt."
                 ).classes("m-ptext")
        box = ui.element("div").classes("m-plan-liste")
        with box:
            ui.label("Wird verglichen …").classes("m-ptext")
        ui.timer(0.05, lambda: laden_(box), once=True)

    a.panel("ZKL-Abgleich", bauen, breit=True)


async def _statistik(a, art: str, dateien) -> None:
    pfad, name = dateien[0]
    try:
        zu, eintraege, hinweise, je_standort = await run.io_bound(dk.statistik_lesen, pfad, name, art)
    except Exception as exc:                  # noqa: BLE001
        a.toast(f"„{name}“ konnte nicht gelesen werden: {exc}", fehler=True)
        return

    def bauen():
        ui.label(f"{len(eintraege)} Einträge erkannt (Spalten automatisch zugeordnet).").classes("m-ptext")
        for s, n in je_standort.items():
            ui.label(f"{konfig.STANDORT_LABEL.get(s, s)}: {n}").classes("m-zweite")
        for h in hinweise[:10]:
            ui.label(h).classes("m-zweite").style("color:var(--orange); white-space:normal")
        ui.label("Passt die Zuordnung nicht, die Datei bitte im Hauptprogramm importieren (dort mit Spaltenwahl).").classes("m-zweite")

        async def los():
            if await a.aendern(dk.statistik_uebernehmen, art, pfad, name, zu, eintraege):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen (ersetzt den bisherigen Import)", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel(f"{importe.ARTEN[art]} importieren", bauen)


def _manuell(a, q: dk.Quelle) -> None:
    with ui.element("section").classes("m-block"):
        ui.label(q.titel).classes("m-btitel")
        ui.label("Belegungen, die in keiner Liste stehen (z. B. Gäste, Jugendhilfe) – zählen in Statistik und Prognose."
                 ).classes("m-ptext")
        for i, e in enumerate(a.daten["manuell"]):
            with ui.element("div").classes("m-notiz"):
                ui.label(f"{e.get('typ', '')} · {konfig.STANDORT_LABEL.get(e.get('standort', ''), e.get('standort', ''))} · "
                         f"{e.get('anzahl', '')} Pers.").classes("m-name")
                ui.label(f"{date.fromisoformat(e['von']):%d.%m.%Y} – {date.fromisoformat(e['bis']):%d.%m.%Y}"
                         + (f" · {e['bezeichnung']}" if e.get("bezeichnung") else "")).classes("m-zweite")
                knopf("", lambda i=i: a.aendern(dk.manuell_loeschen, i), "leise", "delete", "Eintrag löschen")
        knopf("Eintrag hinzufügen …", lambda: _manuell_panel(a), "", "add")


def _manuell_panel(a) -> None:
    def bauen():
        typ = ui.select(konfig.MANUELLE_KATEGORIEN, value=konfig.MANUELLE_KATEGORIEN[0], label="Kategorie").classes(
            "m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
        ort = ui.select({s: konfig.STANDORT_LABEL[s] for s in konfig.STANDORTE}, value=konfig.STANDORTE[0],
                        label="Standort").classes("m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
        von = ui.input("Von", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
        bis = ui.input("Bis", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
        anz = ui.number("Anzahl Personen", value=1, min=1, step=1, format="%d").classes("m-feld").props("dense outlined dark")
        bez = ui.input("Bezeichnung (optional)").classes("m-feld").props("dense outlined dark")

        async def los():
            try:
                v, b = date.fromisoformat(von.value), date.fromisoformat(bis.value)
            except (TypeError, ValueError):
                a.toast("Bitte Von und Bis wählen.", fehler=True)
                return
            if await a.aendern(dk.manuell_hinzu, typ.value, ort.value, v, b, int(anz.value or 1), bez.value or ""):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Manueller Eintrag", bauen)


# ---- 1.05: Austauschdatei mit dem anderen Programm -------------------------------------------------------------------

def _austausch_block(a) -> None:
    from . import austausch_kern as ak

    with ui.element("section").classes("m-block"):
        ui.label("Austausch mit dem anderen Programm").classes("m-btitel")
        ui.label("Wer mit dem alten Programm arbeitet, bekommt Ihre Änderungen an Anreisen, Abreisen, Zimmerplanung, "
                 "Umzügen und Mietverträgen als Datei – und umgekehrt. Jeder Eintrag trägt einen Prüfwert; beim Einlesen "
                 "sehen Sie vorher, was übernommen wird, und entscheiden bei Konflikten selbst.").classes("m-ptext")
        from belegung import speicher

        basis = ak.basis_lesen(speicher.lesen)
        ui.label("Noch kein Austausch – der erste Export enthält den ganzen Stand." if basis is None else
                 "Export enthält alles, was sich seit dem letzten Austausch geändert hat.").classes("m-zweite")
        with ui.element("div").classes("m-paktionen"):
            knopf("Meine Änderungen exportieren", lambda: _austausch_export(a, False), "primaer", "download")
            _hochladen(a, "Austauschdatei einlesen", ".json", lambda f: _austausch_lesen(a, f))
            knopf("Ganzen Stand exportieren", lambda: _austausch_export(a, True), "leise", "download",
                  "Alles, unabhängig vom letzten Austausch – z. B. wenn eine Datei verloren ging")


async def _austausch_export(a, alles: bool) -> None:
    from . import austausch_dienst as ad

    roh, name, n, st = await run.io_bound(ad.export, alles)
    if not n:
        a.toast("Seit dem letzten Austausch hat sich nichts geändert.", rueck=False)
        return
    pfad = await run.io_bound(ad.speichern, roh, name)
    await run.io_bound(ad.export_gemerkt, st)
    if not _im_ordner_zeigen(pfad):
        ui.download(roh, name)                                  # im Browser zusätzlich als Download
    a.toast(f"{n} Änderung(en) exportiert – gespeichert unter {pfad}. Bitte diese Datei an die Kollegin bzw. den "
            "Kollegen weitergeben.", rueck=False)


def _im_ordner_zeigen(pfad) -> bool:
    """Windows: Explorer öffnen und die Datei markieren. False = nicht möglich (z. B. Browser auf anderem System)."""
    import subprocess
    import sys

    if sys.platform != "win32":
        return False
    try:
        subprocess.Popen(["explorer", f"/select,{pfad}"])       # noqa: S603,S607 – eigene Datei im Export-Ordner
        return True
    except OSError:
        return False


async def _austausch_lesen(a, dateien) -> None:
    from . import austausch_dienst as ad
    from . import austausch_kern as ak

    pfad, name = dateien[0]
    try:
        punkte, meta = await run.io_bound(ad.lesen, pfad.read_bytes())
    except ak.AustauschFehler as exc:
        a.toast(str(exc), fehler=True)
        return
    b = ak.bilanz(punkte)

    def bauen():
        ui.label(f"{name} · von {meta.get('von') or '–'} · {str(meta.get('erstellt') or '')[:16].replace('T', ' ')} · "
                 f"{'altes' if meta.get('programm') == 'alt' else 'neues'} Programm").classes("m-zweite")
        ui.label("Prüfwerte in Ordnung.").classes("m-pille ok")
        ui.label(f"{b.uebernehmen} werden übernommen · {b.schon_da} sind schon gleich · {b.konflikt} Konflikt(e)"
                 ).classes("m-name")
        haken: list = []
        if b.konflikt:
            ui.label("Konflikt: Der Eintrag ist hier anders als in der Datei, und es lässt sich nicht erkennen, wer zuletzt "
                     "geändert hat (z. B. beim ersten Austausch oder wenn beide Seiten geändert haben). Ohne Häkchen bleibt "
                     "Ihr Stand – er geht beim nächsten Export zurück.").classes("m-zweite").style("white-space:normal")

            def alle(wert: bool):
                for p_ in punkte:
                    if p_.status == "konflikt":
                        p_.uebernehmen = wert
                for h in haken:
                    h.value = wert

            with ui.element("div").classes("m-paktionen").style("justify-content:flex-start"):
                knopf(f"Alle {b.konflikt} Konflikte aus der Datei übernehmen", lambda: alle(True), "", "done_all",
                      "Die Planung der Person, die die Datei geschickt hat, gilt")
                knopf("Alle: meinen Stand behalten", lambda: alle(False), "leise", "undo")
        for bereich in ak.BEREICHE:
            xs = [p for p in punkte if p.aenderung.bereich == bereich.name and p.status != "schon_da"]
            if not xs:
                continue
            ui.label(f"{bereich.titel} · {len(xs)}").classes("m-btitel").style("margin-top:10px")
            for p in xs:
                x = p.aenderung
                text = ak.beschreibung(x.bereich, x.eintrag if x.eintrag is not None else p.hier, x.schluessel)
                with ui.element("div").classes("m-plan-u"):
                    with ui.element("div").classes("m-zeile-kopf").style("display:flex;gap:8px;align-items:center"):
                        etikett = ("Konflikt" if p.status == "konflikt" else
                                   "neu" if x.art == "stand" and p.hier is None else ak.ART_TEXT.get(x.art, x.art))
                        ui.label(etikett).classes("m-pille " + ("krit" if p.status == "konflikt" else "akzent")).style(
                            "flex:none")
                        ui.label(text).classes("m-name").style("white-space:normal")
                    if p.status == "konflikt":
                        if p.hier is not None:
                            ui.label("hier: " + ak.beschreibung(x.bereich, p.hier, x.schluessel)).classes("m-zweite")
                        haken.append(ui.checkbox("aus der Datei übernehmen", value=p.uebernehmen,
                                                 on_change=lambda e, p=p: setattr(p, "uebernehmen", bool(e.value))))

        async def los():
            if await a.aendern(ad.uebernehmen, punkte):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Austauschdatei einlesen", bauen, breit=True)
