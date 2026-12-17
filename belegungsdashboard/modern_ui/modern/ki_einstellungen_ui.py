"""4.13: Einstellungen → Allgemein → „KI-Meldungen (lokal)“ – Admin-Schalter je Bereich und der Rechen-PC."""

from __future__ import annotations

from nicegui import run, ui

from .ui_bausteine import knopf


def block(a, d: dict | None) -> None:
    from . import benutzer_kern, ki_kern

    if d is None:
        return
    einst, pc, (_wort, status_text) = d["einst"], d["pc"], d["status"]
    admin = benutzer_kern.ist_admin()
    with ui.element("section").classes("m-block"):
        ui.label("KI-Meldungen (lokal)").classes("m-btitel")
        ui.label("Eine KI auf diesem PC (Ollama) ergänzt die Meldungen auf „Heute“ – Tagesbriefing, Auffälligkeiten "
                 "aus Belegung und Gebäudeplan, neue Mails (Anmeldung, Gast, Storno, Abbruch) und Hilfsmittel, die "
                 "zurückkommen müssen. Sie meldet nur, geändert wird nie etwas automatisch. Es gibt keinen "
                 "freien Chat und keine Verbindung nach außen: nur Adressen auf diesem PC (localhost). Ohne KI läuft "
                 "alles wie bisher, die Meldungen stehen dann mit dem Text der Regeln da. Einschalten erst nach "
                 "Freigabe durch die Geschäftsführung.").classes("m-ptext")
        ui.label(f"Status: {status_text}").classes("m-zweite")
        if not admin:
            ui.label("Ändern darf nur ein Administrator.").classes("m-zweite")
            return
        sw = ui.switch("KI-Meldungen an diesem Standort einschalten", value=einst["an"]).props("dense")
        haken = {k: ui.checkbox(name, value=einst["bereiche"].get(k, True)).props("dense")
                 for k, name in ki_kern.BEREICHE.items()}
        knopf("Speichern", lambda: a.aendern(ki_kern.einstellungen_setzen, bool(sw.value),
                                             {k: bool(c.value) for k, c in haken.items()}), "", "check")
        ui.label("Dieser PC").classes("m-abschnitt")
        ui.label("Nur auf dem Rechen-PC muss Ollama installiert sein – die anderen PCs sehen die Meldungen trotzdem. "
                 "Empfohlen: qwen2.5:7b-instruct (auf schwachen PCs qwen2.5:3b). „Mails & Postfach“ liest auf dem "
                 "Rechen-PC den Outlook-Ordner, der unter Einstellungen → Outlook-Vorschau eingestellt ist (Outlook muss "
                 "dort laufen); die Mails werden nur gelesen.").classes("m-ptext")
        rechnet = ui.switch("Dieser PC rechnet KI-Meldungen", value=pc["rechnet"]).props("dense")
        url = ui.input("Adresse (nur localhost)", value=pc["url"]).classes("m-feld").props("dense outlined dark")
        modell = ui.input("Modell", value=pc["modell"]).classes("m-feld").props("dense outlined dark")

        async def testen():
            a.toast("Teste die lokale KI …", rueck=False)
            try:
                text = await run.io_bound(ki_kern.testen)
            except Exception as exc:          # noqa: BLE001
                a.toast(f"Test fehlgeschlagen: {exc}", fehler=True)
                return
            a.toast(text, rueck=False)

        with ui.element("div").classes("m-paktionen"):
            knopf("Für diesen PC speichern", lambda: a.aendern(ki_kern.pc_setzen, bool(rechnet.value), url.value or "",
                                                               modell.value or ""), "", "check")
            knopf("Verbindung testen", testen, "leise", "bolt")
