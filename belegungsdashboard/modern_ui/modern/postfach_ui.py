"""5.0: „Wichtige E-Mails“ auf dem Dashboard und die Regeln dazu (Einstellungen)."""

from __future__ import annotations

from nicegui import run, ui

from . import gestaltung as g
from . import postfach_kern as pk
from .ui_bausteine import attr, knopf

SYMBOL = {"ticket": "confirmation_number", "zimmer": "meeting_room", "person": "person", "stichwort": "label", "absender": "star"}
SICHTBAR = 8


def block(a) -> None:
    """Karte im Überblick. Lädt im Hintergrund – das Dashboard steht sofort."""
    with ui.element("section").classes("m-hz-karte n-post"):
        with ui.element("div").classes("m-hz-ab"):
            ui.label("Wichtige E-Mails").classes("m-hz-ktitel")
            kopf = ui.element("div").classes("n-post-kopf")
        inhalt = ui.element("div").classes("n-post-liste")
    alle = {"an": False}

    async def laden(neu: bool = False) -> None:
        s = await run.io_bound(pk.laden, a.stand, a.heute, neu)
        if s is None:                                          # Programm wird beendet
            return
        zeigen(s)

    def zeigen(s: pk.Stand) -> None:
        kopf.clear()
        inhalt.clear()
        with kopf:
            if s.zeit is not None:
                ui.label(("Letzter Stand " if s.alt else "Stand ") + (f"{s.zeit:%H:%M}" if s.zeit.date() == a.heute
                                                                     else f"{s.zeit:%d.%m. %H:%M}")).classes("n-beiwerk")
            knopf("", lambda: laden(True), "leise", "refresh", "E-Mails neu laden")
        with inhalt:
            if s.fehler:
                ui.label(s.fehler + (" Du siehst den letzten Stand." if s.alt and s.zeit else
                                     " Es gilt der Mail-Ordner." if s.quelle == "ordner" else "")).classes("n-beiwerk n-post-aus")
            if not s.mails:
                if not s.fehler:
                    ui.label("Keine E-Mails zu Personen, Zimmern oder Tickets.").classes("n-beiwerk")
                return
            for m in s.mails if alle["an"] else s.mails[:SICHTBAR]:
                _zeile(a, m)
            if len(s.mails) > SICHTBAR and not alle["an"]:
                def mehr():
                    alle["an"] = True
                    zeigen(s)
                knopf(f"{len(s.mails) - SICHTBAR} weitere", mehr, "leise", "expand_more")
    with inhalt:
        ui.label("Lädt …").classes("n-beiwerk")
    ui.timer(0.05, laden, once=True)


def _zeile(a, m: pk.Post) -> None:
    with ui.element("div").classes("n-mail" + (" neu" if m.ungelesen else "")):
        b = ui.element("button").classes("n-mail-text")
        attr(b, title="Mail lesen und beantworten" if m.eintrag else m.betreff)
        with b:
            ui.label(m.betreff).classes("n-mail-betreff")
            ui.label(f"{m.von} · {m.wann}").classes("n-beiwerk")
        if m.eintrag:
            b.on("click", lambda: _lesen(a, m))
        else:
            b.classes("fest")
        with ui.element("div").classes("n-mail-bezug"):
            for z in m.bezuege:
                _bezug(a, z)


def _bezug(a, z: pk.Bezug) -> None:
    klick = z.art in ("ticket", "zimmer", "person")
    if z.art == "ticket":
        from . import gr_zugriff as gz

        klick = gz.rolle() is not None
    e = ui.element("button" if klick else "span").classes("n-bezug" + (" klick" if klick else ""))
    with e:
        ui.icon(SYMBOL[z.art])
        ui.label(z.text)
    if klick:
        attr(e, title={"ticket": "Ticket öffnen", "zimmer": "Zimmer öffnen", "person": "Person suchen"}[z.art])
        e.on("click", lambda: oeffnen(a, z))


async def oeffnen(a, z: pk.Bezug) -> None:
    if z.art == "zimmer":
        await a.oeffnen("zimmer", karte=z.ziel)
    elif z.art == "ticket":
        await a.oeffnen("gebaeudereinigung", "tickets")
        from . import gebaeudereinigung_ui as gu

        if any(t["id"] == z.ziel for t in (a.daten or {}).get("v", {}).get("tickets", [])):
            gu.ticket_detail(a, z.ziel)
        else:
            a.toast(f"{z.ziel} gibt es nicht (mehr) oder es gehört zu einem anderen Standort.", fehler=True)
    else:
        zid = next((zid for zid, bs in a.stand.lage.belegungen.items() for b in bs
                    if b.name and b.name.startswith(z.ziel) and b.von <= a.heute <= b.bis), None)
        if zid:                                                # wohnt hier → Zimmerkarte
            await a.oeffnen("zimmer", karte=zid)
        else:
            await a.oeffnen("anreisen", "personen", ps_text=z.ziel, ps_filter="alle")


def _lesen(a, m: pk.Post) -> None:
    from . import outlook_kern as ok

    ok.mail_panel(a, ok.Mail(m.zeit, m.betreff, m.von, m.ungelesen, m.eintrag, m.ablage,
                             ", ".join(b.text for b in m.bezuege), m.adresse))


def einstellungen(a) -> None:
    """Regeln: was zählt als wichtig?"""
    r = pk.regeln()
    ui.label("Wichtige E-Mails auf dem Dashboard").classes("m-btitel").style("margin-top:14px")
    ui.label("Aus dem Outlook-Ordner oben. Eine Mail erscheint, wenn mindestens eine Regel passt. Ist Outlook nicht geöffnet, "
             "gilt der Mail-Ordner (gespeicherte .msg- oder .eml-Dateien), sonst der letzte Stand mit Uhrzeit. Absender lassen "
             "sich in der geöffneten Mail auf „immer“ oder „nie“ stellen.").classes("m-ptext")
    felder = {k: ui.switch(t, value=r[k]) for k, t in pk.ARTEN.items()}
    woerter = ui.input("Stichwörter (mit Komma getrennt)", value=", ".join(r["woerter"])).classes("m-feld").props(g.FELD)
    ordner = ui.input("Mail-Ordner als Reserve (leer = keiner)", value=r["ordner"]).classes("m-feld").props(g.FELD)

    async def speichern() -> None:
        neu = {k: bool(f.value) for k, f in felder.items()} | {"woerter": (woerter.value or "").split(","), "ordner": ordner.value or ""}
        try:
            a.toast(await run.io_bound(pk.regeln_setzen, neu), rueck=False)
        except ValueError as exc:
            a.toast(str(exc), fehler=True)
    with ui.element("div").classes("m-paktionen"):
        knopf("Regeln speichern", speichern, "", "check")
