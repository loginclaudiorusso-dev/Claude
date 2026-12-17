"""4.13: KI-Meldungen auf „Heute“ (Lesespalte) – wie ein Newsfeed; die KI meldet nur, geändert wird nichts."""

from __future__ import annotations

from datetime import datetime

from nicegui import run, ui

from .ui_bausteine import attr, knopf, leer

PRIO = {"hoch": ("Wichtig", "krit"), "mittel": ("Normal", "warn"), "niedrig": ("Zur Info", "ok")}


def _zeit(iso: str) -> str:
    try:
        z = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    return f"{z:%H:%M}" if z.date() == datetime.now().date() else f"{z:%d.%m. %H:%M}"


def zeigen(a, t, fuellen, waehlen) -> None:
    from . import ki_feed
    from .seite_heute import UEBERBLICK

    alle = getattr(a, "ki_alle", False)
    eintraege = list(getattr(t, "ki", None) or [])
    if alle:
        try:
            eintraege = ki_feed.sichtbar(alle=True)
        except Exception:                      # noqa: BLE001
            pass
    wort, text = getattr(t, "ki_status", ("aus", ""))
    with ui.element("div").classes("m-pf-dkopf"):
        ui.icon("auto_awesome").classes("m-pf-symbol info m-ki-symbol")
        with ui.element("div").classes("m-pf-text"):
            ui.label("KI-Meldungen").classes("m-pf-dtitel")
            ui.label({"bereit": "KI bereit", "pause": "KI pausiert", "wartet": "KI auf dem Rechen-PC",
                      "aus": "KI aus"}.get(wort, wort)).classes(
                "m-kstufe " + {"bereit": "ok", "pause": "krit"}.get(wort, "warn"))
    hinweis = ui.label("Die lokale KI meldet nur – geändert wird nichts automatisch. „Öffnen“ führt zur Aufgabe; "
                       "ohne KI steht hier der Text der Regeln.").classes("m-zweite")
    if text:
        attr(hinweis, title=text)

    async def umschalten():
        a.ki_alle = not alle
        fuellen()

    with ui.element("div").classes("m-paktionen"):
        knopf("Nur offene zeigen" if alle else "Auch Erledigtes zeigen", umschalten, "leise",
              "filter_alt" if alle else "history")
    if not eintraege:
        leer("Keine KI-Meldungen – alles ruhig.")
    for e in eintraege:
        _karte(a, e, waehlen, UEBERBLICK)

    ungelesen = [e["id"] for e in eintraege if e.get("status") == "neu"]
    if getattr(t, "ki_neu", 0) and ungelesen:
        async def merken():
            try:
                await run.io_bound(ki_feed.gelesen, ungelesen)
            except Exception:                  # noqa: BLE001 – gelesen ist Komfort
                return
            t.ki_neu = 0
            if hasattr(a, "_ki_zaehler"):
                await a._ki_zaehler()
        ui.timer(1.5, merken, once=True)


def mail_oeffnen(a, e: dict) -> None:
    """4.17: Die Mail aus Outlook öffnen – mit Erkennen & Übernehmen (wie im Postfach)."""
    from datetime import datetime

    from . import outlook_kern

    x = e.get("eingabe") or {}
    try:
        zeit = datetime.fromisoformat(x.get("zeit", ""))
    except ValueError:
        zeit = datetime.now()
    outlook_kern.mail_panel(a, outlook_kern.Mail(zeit, x.get("betreff", ""), x.get("absender", ""), False,
                                                 x.get("eintrag", ""), x.get("ablage", "")))


def _karte(a, e: dict, waehlen, ueberblick: str) -> None:
    from . import ki_feed, ki_kern

    prio_text, prio_kl = PRIO.get(e.get("prioritaet"), PRIO["mittel"])
    aktiv = e.get("status") == "neu"
    with ui.element("article").classes(f"m-ki-karte {prio_kl}" + ("" if aktiv else " m-ki-erledigt")):
        with ui.element("div").classes("m-ki-kopf"):
            ui.label(ki_kern.BEREICHE.get(e["bereich"], e["bereich"])).classes("m-ki-bereich")
            ui.label(prio_text).classes(f"m-kstufe {prio_kl}")
            if e.get("ki") == "fertig":
                m = ui.label("✨ KI").classes("m-ki-marke")
                attr(m, title="Text von der lokalen KI – bitte prüfen; die Zahlen stammen aus INNternat")
            else:
                m = ui.label(ki_feed.KI_STATUS.get(e.get("ki"), "")).classes("m-zweite")
                if e.get("ki_grund"):
                    attr(m, title=e["ki_grund"])
            ui.label(_zeit(e.get("zeit", "")) + ("" if aktiv else f" · {ki_feed.STATUS.get(e['status'], '')}")).classes(
                "m-zweite m-ki-zeit")
        ui.label(e["titel"]).classes("m-ki-titel")
        if e.get("ki_text"):
            ui.label(e["ki_text"]).classes("m-ki-text")
            if e.get("ki_schritt"):
                ui.label(f"Nächster Schritt: {e['ki_schritt']}").classes("m-ki-schritt")
            for h in e.get("ki_hinweise", []):
                with ui.element("div").classes("m-ki-hinweis"):
                    ui.label("• " + h["text"])
                    if h.get("beleg"):
                        ui.label("Beleg: " + ", ".join(h["beleg"])).classes("m-zweite")
            if e["bereich"] == "briefing":
                with ui.expansion("Zahlen des Tages (Regel)").classes("m-ki-regel"):
                    ui.label(e["text"]).classes("m-ki-vor")
        else:
            ui.label(e["text"]).classes("m-ki-vor")
        if not aktiv:
            with ui.element("div").classes("m-paktionen"):
                knopf("Wieder aktiv", lambda e=e: a.aendern_leicht(ki_feed.wiederherstellen, e["id"]), "leise", "undo")
            return
        with ui.element("div").classes("m-paktionen"):
            ziel = e.get("ziel", "")
            if ziel.startswith("karte:"):
                kid = ziel.split(":", 1)[1]
                if any(k.id == kid for k in getattr(a, "karten", []) or []):
                    knopf("Öffnen", lambda kid=kid: waehlen(kid), "primaer", "open_in_new", "Zur Aufgabe springen")
            elif ziel == "heute":
                knopf("Überblick", lambda: waehlen(ueberblick), "", "insights")
            elif ziel.startswith("mail:"):                        # 4.17: Mail mit „Erkennen & übernehmen“
                knopf("Mail öffnen & übernehmen", lambda e=e: mail_oeffnen(a, e), "primaer", "mail",
                      "Mail lesen, Vorschlag prüfen und mit „Umsetzen“ übernehmen (auf einem PC mit Outlook)")
            elif ziel == "seite:hilfsmittel":
                knopf("Hilfsmittel öffnen", lambda: a.oeffnen("hilfsmittel"), "primaer", "medical_services",
                      "Ausgaben prüfen und Rückgabe eintragen")
            knopf("Archivieren", lambda e=e: a.aendern_leicht(ki_feed.erledigt, e["id"]), "", "inventory_2",
                  "Aus dem Feed nehmen – steht dann im Archiv")
            knopf("Verwerfen", lambda e=e: a.aendern_leicht(ki_feed.verwerfen, e["id"]), "leise", "close",
                  "Meldung passt nicht – heute nicht wieder zeigen")
