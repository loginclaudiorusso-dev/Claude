"""4.20: Tierzimmer-Unterlagen in der Oberfläche – Box in der Teilnehmer-Akte, Liste im Cockpit, Einstellungen."""

from __future__ import annotations

import tempfile
import uuid
from datetime import datetime
from pathlib import Path

from nicegui import run, ui

from . import tierzimmer_kern as tk
from .ui_bausteine import attr, knopf, leer


def _zeit(iso: str) -> str:
    try:
        return f"{datetime.fromisoformat(iso):%d.%m.%Y %H:%M}"
    except (TypeError, ValueError):
        return iso or ""


def _erinnert(r: dict) -> str:
    er = r.get("erinnerungen") or []
    if isinstance(er, int):
        return ""
    return f"Zuletzt erinnert am {_zeit(er[-1])} ({len(er)}×)" if er else "Noch nicht erinnert"


async def _senden(a, schluessel: str, art: str, danach=None) -> None:
    """Erstversand/Erinnerung: über Outlook – sonst .eml-Entwurf als Download."""
    erg: dict = {}

    def lauf():
        erg.update(tk.senden(schluessel, art))
        return erg["text"]
    lauf.recht = "anreisen"
    lauf.ohne_rueckgaengig = True
    if await a.aendern(lauf):
        if erg.get("eml"):
            ui.download(erg["eml"], erg["name"])
        if danach is not None:
            await danach()


async def _herunterladen(a, schluessel: str, unterschrieben: bool) -> None:
    p = await run.io_bound(tk.datei, schluessel, unterschrieben)
    if p is None:
        a.toast("Die Datei liegt nicht (mehr) in der Akte.", fehler=True, rueck=False)
        return
    ui.download(await run.io_bound(p.read_bytes), p.name)


def _knoepfe_senden(a, schluessel: str, r: dict, danach=None) -> None:
    ohne_mail = not r.get("email")
    tip_ohne = "Keine E-Mail-Adresse hinterlegt – bitte zuerst eintragen"
    if r.get("status") == "vorbefuellt":
        b = knopf("Per E-Mail senden", lambda: _senden(a, schluessel, "erst", danach), "primaer", "send",
                  tip_ohne if ohne_mail else f"Vorbefülltes Dokument an {r.get('email')} (Vorlage A)")
        if ohne_mail:
            b.props("disabled")
    if r.get("status") == "ausgehaendigt":
        b = knopf("Erinnerung senden", lambda: _senden(a, schluessel, "erinnerung", danach), "primaer",
                  "notifications_active", tip_ohne if ohne_mail else f"Erinnerung an {r.get('email')} (Vorlage B)")
        if ohne_mail:
            b.props("disabled")


def box(a, schluessel: str, name: str, r: dict, neu) -> None:
    """Box „Tierzimmer-Unterlagen“ oben in der Teilnehmer-Akte."""
    from . import tn_kontakt

    status = r.get("status", "")
    with ui.element("section").classes("m-block m-tierzimmer"):
        with ui.element("div").classes("m-paktionen"):
            ui.icon("pets")
            ui.label("Tierzimmer-Unterlagen").classes("m-btitel")
            stil = {"unterschrieben": "ok", "entfaellt": "ok", "ausgehaendigt": "warn"}.get(status, "krit")
            ui.label(tk.STATUS.get(status, status)).classes(f"m-kstufe {stil}")
        if r.get("fehlt"):
            ui.label(r["fehlt"]).classes("m-zweite")
        from .kern import kurz

        ui.label(f"Zimmer: {kurz(r.get('zimmer', ''))}" + (f" · {_erinnert(r)}" if status == "ausgehaendigt" else "")).classes(
            "m-zweite")
        if not r.get("email") and status in tk.OFFEN:
            ui.label("Keine E-Mail-Adresse hinterlegt – Senden ist erst danach möglich.").classes("m-zweite")
            with ui.element("div").classes("m-paktionen"):
                feld = ui.input("E-Mail-Adresse").classes("m-feld").props("dense outlined dark")

                async def mail_speichern():
                    if await a.aendern(tn_kontakt.email_setzen, schluessel, feld.value or ""):
                        await neu()
                knopf("Speichern", mail_speichern, "", "check")
        elif r.get("email"):
            ui.label(f"E-Mail: {r['email']}").classes("m-zweite")
        with ui.element("div").classes("m-paktionen"):
            if status in tk.OFFEN:
                _knoepfe_senden(a, schluessel, r, neu)
            if r.get("hat_datei"):
                knopf("Vorbefülltes", lambda: _herunterladen(a, schluessel, False), "leise", "download",
                      "Vorbefülltes Dokument herunterladen (zum Drucken oder Weitergeben)")
            if r.get("hat_unterschrieben"):
                knopf("Unterschriebenes", lambda: _herunterladen(a, schluessel, True), "leise", "download",
                      "Unterschriebenes Dokument herunterladen")
        if status in tk.OFFEN:
            up_ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

            async def hochgeladen(e):
                f = e.files[0] if hasattr(e, "files") else e.file
                up_ordner.mkdir(parents=True, exist_ok=True)
                ziel = up_ordner / Path(f.name).name
                await f.save(ziel)
                up.reset()
                if await a.aendern(tk.unterschrieben_hochladen, schluessel, Path(f.name).name, ziel.read_bytes()):
                    await neu()
            up = ui.upload(auto_upload=True, on_upload=hochgeladen).classes("hidden")
            with ui.element("div").classes("m-paktionen"):
                knopf("Unterschriebenes hochladen …", lambda: up.run_method("pickFiles"), "", "upload",
                      "Das unterschriebene Dokument (Scan/Foto/PDF) ablegen – danach ist es erledigt")
                if status == "vorbefuellt":
                    async def aus():
                        if await a.aendern(tk.aushaendigen, schluessel):
                            await neu()
                    knopf("Als ausgehändigt markieren", aus, "leise", "handshake",
                          "Persönlich übergeben oder selbst verschickt")
        if status in ("unterschrieben", "ausgehaendigt"):
            async def zurueck():
                if await a.aendern(tk.zuruecksetzen, schluessel):
                    await neu()
            knopf("Zurücksetzen", zurueck, "leise", "undo", "Status wieder auf „vorbefüllt“")
        verlauf = r.get("verlauf") or []
        if verlauf:
            with ui.element("details").classes("m-zweite"):
                ui.element("summary").classes("m-zweite").props('innerHTML="Verlauf"')
                for v in reversed(verlauf[-8:]):
                    ui.label(f"{_zeit(v.get('zeit', ''))} · {tk.STATUS.get(v.get('status'), v.get('status'))}"
                             + (f" · {v['notiz']}" if v.get("notiz") else "")
                             + (f" · {v['wer']}" if v.get("wer") else "")).classes("m-zweite")


# ---- Cockpit ----------------------------------------------------------------------------------------------------------

def _cockpit_daten() -> list[dict]:
    from . import tn_kontakt

    return [{**e, "email": tn_kontakt.email(e["schluessel"])} for e in tk.offen()]


def cockpit(a, fuellen) -> None:
    """Rechte Spalte der Karte „Tierzimmer“: je Person Status, letzte Erinnerung und die Knöpfe."""
    from .kern import kurz

    ziel = ui.element("div").classes("m-pf-faelle")

    async def laden():
        try:
            eintraege = await run.io_bound(_cockpit_daten)
        except Exception as exc:                       # noqa: BLE001
            with ziel:
                leer(f"Konnte die Liste nicht laden: {exc}")
            return

        async def danach():
            await a.laden()
            fuellen()
        with ziel:
            if not eintraege:
                leer("Alles da – keine Unterlagen offen.")
            for e in eintraege:
                with ui.element("div").classes("m-mzeile").style("grid-template-columns:minmax(0,1fr) auto;gap:8px"):
                    with ui.element("div").style("min-width:0"):
                        ui.label(f"{e['name']} · {kurz(e['zimmer'])}").classes("m-name")
                        zeile = tk.STATUS[e["status"]]
                        if e.get("anreise"):
                            zeile += f" · Anreise {e['anreise']:%d.%m.%Y}"
                        if e["status"] == "ausgehaendigt":
                            zeile += " · " + (f"Zuletzt erinnert am {_zeit(e['letzte_erinnerung'])} "
                                              f"({e['erinnerungen']}×)" if e["letzte_erinnerung"]
                                              else "Noch nicht erinnert")
                        if not e.get("email"):
                            zeile += " · keine E-Mail-Adresse"
                        if e.get("fehlt"):
                            zeile += " · " + e["fehlt"]
                        ui.label(zeile).classes("m-zweite")
                    with ui.element("div").classes("m-paktionen"):
                        _knoepfe_senden(a, e["schluessel"], e, danach)

                        async def akte(e=e):
                            from . import teilnehmer_akte_ui

                            await teilnehmer_akte_ui.panel(a, e["schluessel"], e["name"], kurz(e["zimmer"]))
                        b = knopf("", akte, "leise", "folder_shared", "Akte öffnen – hochladen, herunterladen, Verlauf")
                        attr(b, **{"aria-label": "Akte öffnen"})
    ui.timer(0.01, laden, once=True)


# ---- Einstellungen ----------------------------------------------------------------------------------------------------

def einstellungen_block(a, d: dict | None) -> None:
    if d is None:
        return
    e = d["einst"]
    with ui.element("section").classes("m-block"):
        ui.label("Tierzimmer-Unterlagen").classes("m-btitel")
        ui.label("Wer einem Tierzimmer zugewiesen wird, bekommt das Dokument „Unterbringung mit Tier“ vorbefüllt in "
                 "die Akte. Von dort per E-Mail senden, erinnern und das unterschriebene Dokument hochladen. Die "
                 "Vorlage liegt im gemeinsamen Datenordner und gilt für alle Standorte.").classes("m-ptext")
        ui.label(("Vorlage: " + d["pfad"]) if d["vorlage"] else "Noch keine Vorlage hochgeladen.").classes("m-zweite")
        up_ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

        async def hochgeladen(ev):
            f = ev.files[0] if hasattr(ev, "files") else ev.file
            up_ordner.mkdir(parents=True, exist_ok=True)
            ziel = up_ordner / Path(f.name).name
            await f.save(ziel)
            up.reset()
            await a.aendern(tk.vorlage_setzen, ziel.read_bytes())
        up = ui.upload(auto_upload=True, on_upload=hochgeladen).props('accept=".docx"').classes("hidden")
        knopf("Vorlage hochladen …" if not d["vorlage"] else "Vorlage ersetzen …", lambda: up.run_method("pickFiles"),
              "", "upload", "Word-Formular (.docx) mit Formularfeldern")
        selects = {}
        if d["felder"]:
            ui.label("Felder vorbefüllen").classes("m-abschnitt")
            ui.label("Links die Beschriftung im Dokument, rechts woher der Wert kommt. „leer lassen“ füllt die Person "
                     "selbst aus (z. B. alles zum Tier und die Nachweise).").classes("m-zweite")
            for f in d["felder"]:
                if not f["textfelder"]:
                    continue
                selects[f["schluessel"]] = ui.select(tk.QUELLEN, label=f["label"] or f["schluessel"],
                                                     value=e["mapping"].get(f["schluessel"], "")).classes(
                    "m-feld").props("dense outlined dark")
            platz = [f["label"] for f in d["felder"] if f["label"].startswith("{{")]
            if platz:
                ui.label("Platzhalter: " + ", ".join(platz) + " ({{MITARBEITER}} = angemeldetes Konto)").classes(
                    "m-zweite")
        ui.label("E-Mail-Vorlagen").classes("m-abschnitt")
        ui.label("Platzhalter: {{Vorname}}, {{Nachname}}, {{Zimmernummer}}").classes("m-zweite")
        felder_mail = {}
        for k, titel in (("mail_a", "Vorlage A – Erstversand"), ("mail_b", "Vorlage B – Erinnerung")):
            ui.label(titel).classes("m-name")
            b = ui.input("Betreff", value=e[k][0]).classes("m-feld").props("dense outlined dark")
            t = ui.textarea("Text", value=e[k][1]).classes("m-feld").props("dense outlined dark autogrow")
            felder_mail[k] = (b, t)
        ui.label("Versand").classes("m-abschnitt")
        entwurf = ui.switch("Nur als Entwurf in Outlook öffnen (selbst absenden)", value=e["entwurf"]).props("dense")
        absender = ui.input("Absender-Postfach (leer = eigenes)", value=e["absender"]).classes("m-feld").props(
            "dense outlined dark")
        tage = ui.number("Hinweis im Cockpit nach … Tagen (0 = sofort)", value=e["hinweis_tage"], min=0, max=60,
                         step=1).classes("m-feld").props("dense outlined dark")

        def werte():
            w = {k: [b.value or "", t.value or ""] for k, (b, t) in felder_mail.items()}
            w.update(entwurf=bool(entwurf.value), absender=absender.value or "", hinweis_tage=int(tage.value or 0))
            if selects:
                w["mapping"] = {k: s.value or "" for k, s in selects.items()}
            return w
        knopf("Speichern", lambda: a.aendern(tk.einstellungen_setzen, werte()), "", "check")
