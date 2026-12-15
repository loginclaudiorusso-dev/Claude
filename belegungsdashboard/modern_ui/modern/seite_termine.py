"""Seite „Termine“: Liste (fällig, demnächst, erledigt) und Monatsansicht. Eigene Termine anlegen, ändern,
löschen; jede Erinnerung abhaken. Daten: ``belegung.termine`` (gleiche Termine wie im Hauptprogramm)."""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from nicegui import ui

from belegung import termine as tm

from .kern import WT, _schritt
from .ui_bausteine import attr, knopf, leer, segmente

ANSICHTEN = {"liste": "Liste", "monat": "Monat"}
FARBE = {"abreise": "warn", "anreise": "ok", "uwt": "akzent", "eigen": "akzent", "notiz": "neutral", "wiedervorlage": "neutral"}
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]


def daten(a) -> None:
    a.daten = {"termine": tm.alle(), "zimmer": termin_zimmer(a)}


def _feiertage_von(von: date, bis: date) -> dict:
    """1.75: Feiertage und Schließtage im Zeitraum (Fehler beim Lesen → keine)."""
    from . import feiertage_kern as fk

    try:
        return fk.tage(von, bis)
    except Exception:                             # noqa: BLE001
        return {}


def termin_zimmer(a) -> dict:
    """1.63: Termin-ID → [(Name, Zimmer, Zimmer-ID)] für An-/Abreisen und Notizen (nur wenn ein Plan geladen ist)."""
    if getattr(a, "stand", None) is None:
        return {}
    try:
        from belegung import anreiseliste

        from . import termin_zimmer as tz
        from .kern import kurz

        personen, _ = anreiseliste.laden()
        return {t.id: zs for t in tm.alle() if t.art in ("anreise", "abreise", "notiz")
                and (zs := tz.zeilen(t.id, personen, a.stand.lage, kurz))}
    except Exception:                          # noqa: BLE001 – Zusatzinfo
        return {}


def zimmer_menue(a, zs: list) -> None:
    """1.63: Knopf „Zimmer 2-101 ▾“ – Klick öffnet die Liste Name → Zimmer, Klick auf ein Zimmer öffnet die Zimmerkarte."""
    from . import termin_zimmer as tz

    b = ui.element("button").classes("m-tz-knopf")
    attr(b, title=tz.tooltip(zs))
    with b:
        ui.icon("meeting_room")
        ui.label(tz.kurztext(zs))
        with ui.menu().props('class="m-ob-menue"'):
            for name, zim, zid in zs:
                async def los(zid=zid):
                    from .seite_zimmer import karte_oeffnen

                    await karte_oeffnen(a, zid)
                with ui.menu_item(on_click=los if zid else None).classes("m-ob-mpunkt"):
                    ui.icon("meeting_room" if zid else "help_outline")
                    ui.label(f"{zim} – {name}")


# ---- Ändern -----------------------------------------------------------------------------

def erledigt_setzen(tid: str, an: bool) -> str:
    t = next((x for x in tm.alle() if x.id == tid), None)
    if t is None:
        raise ValueError("Den Termin gibt es nicht mehr.")
    from belegung import anreiseliste

    _schritt("Termin erledigt" if an else "Termin offen", lambda: tm.erledigt_setzen(t, an), [tm.DATEI, anreiseliste.DATEI])
    return f"„{t.titel}“ " + ("erledigt" if an else "wieder offen")


def eigener_speichern(tid: str, datum: date, titel: str, text: str, vorlauf: int) -> str:
    if not titel.strip():
        raise ValueError("Bitte einen Titel eingeben.")
    t = tm.Termin(tid, datum, titel.strip(), text.strip(), "eigen", vorlauf=vorlauf)
    _schritt("Termin gespeichert", lambda: tm.eigenen_speichern(t), [tm.DATEI])
    return f"Termin „{t.titel}“ am {datum:%d.%m.%Y} gespeichert"


def eigener_loeschen(tid: str) -> str:
    _schritt("Termin gelöscht", lambda: tm.eigenen_loeschen(tid), [tm.DATEI])
    return "Termin gelöscht"


# ---- Zeichnen ---------------------------------------------------------------------------

def zeichnen(a) -> None:
    ansicht = a.ansicht_von("termine", "liste")
    with a.werkzeuge:
        segmente(ANSICHTEN, ansicht, lambda v: a.oeffnen("termine", ansicht=v))   # 1.39: in der Registerkarte „Kalender“
        knopf("Neuer Termin", lambda: termin_panel(a, None, a.heute), "primaer", "add")
        knopf("Feiertage & Schließzeiten", lambda: _feiertage(a), "", "event_busy",
              "Bundesland für die Feiertage und eigene Schließzeiten (z. B. Weihnachtsschließung)")
        knopf("Wiederkehrende Erinnerungen", lambda: routinen_panel(a), "", "schedule",      # 4.7
              "Feste Erinnerungen, z. B. FM-Liste jeden Montag, Abreisen morgen vorbereiten")
    (_liste if ansicht == "liste" else _monat)(a)


def _zeile(a, t, heute: date) -> None:
    faellig = t.faellig(heute)
    with ui.element("div").classes("m-raster m-zeile" + (" fertig" if t.erledigt else "")).style(
            "grid-template-columns: 36px 100px minmax(180px, 1.4fr) minmax(160px, 1.6fr) 130px 40px"):
        with ui.element("div"):
            b = ui.element("button").classes("m-haken" + (" an" if t.erledigt else ""))
            attr(b, title="Erledigt", aria_pressed=str(t.erledigt).lower())
            with b:
                ui.icon("check")
            b.on("click", lambda t=t: a.aendern(erledigt_setzen, t.id, not t.erledigt))
        ui.label(f"{WT[t.datum.weekday()]} {t.datum:%d.%m.%y}").classes("m-mono" + (" m-warn" if faellig else ""))
        attr(ui.label(t.titel).classes("m-name"), title=t.titel)
        zs = (a.daten.get("zimmer") or {}).get(t.id) or []
        if zs:                                       # 1.63: Zimmer zum Termin – Tooltip und Menü
            from . import termin_zimmer as tz

            with ui.element("div").classes("m-tz-zelle"):
                attr(ui.label(t.text).classes("m-zweite"), title=t.text + "\n\n" + tz.tooltip(zs))
                zimmer_menue(a, zs)
        else:
            attr(ui.label(t.text).classes("m-zweite"), title=t.text)
        with ui.element("div"):
            ui.label(tm.ARTEN.get(t.art, t.art)).classes(f"m-pille {FARBE.get(t.art, '')}")
        with ui.element("div"):
            if t.art == "eigen":
                knopf("", lambda t=t: termin_panel(a, t, t.datum), "leise", "edit", "Bearbeiten")


def _liste(a) -> None:
    heute = a.heute
    alle = a.daten["termine"]
    faellig = [t for t in alle if t.faellig(heute)]
    bald = [t for t in alle if not t.erledigt and not t.faellig(heute) and heute <= t.datum <= heute + timedelta(days=a.tm_tage)]
    erledigt = [t for t in alle if t.erledigt and heute - timedelta(days=14) <= t.datum <= heute + timedelta(days=a.tm_tage)]
    with a.leiste:
        ui.html(f'<span class="m-kpi"><b style="color:var(--orange)">{len(faellig)}</b> fällig'
                f'<span class="m-punktt">·</span><b>{len(bald)}</b> in den nächsten {a.tm_tage} Tagen</span>', sanitize=False)
        segmente({14: "14 Tage", 30: "30 Tage", 90: "90 Tage"}, a.tm_tage, lambda d: a.setzen(tm_tage=d, laden=False))
    ft = list(_feiertage_von(heute, heute + timedelta(days=a.tm_tage)).items())
    with a.inhalt:
        if ft:                                    # 1.75
            ui.label("Feiertage und Schließzeiten").classes("m-abschnitt")
            for d, n in ft:
                with ui.element("div").classes("m-raster m-zeile").style(
                        "grid-template-columns: 36px 100px minmax(180px, 1.4fr) minmax(160px, 1.6fr) 130px 40px"):
                    ui.icon("event_busy").classes("m-zweite")
                    ui.label(f"{WT[d.weekday()]} {d:%d.%m.%y}").classes("m-mono")
                    ui.label(n).classes("m-name")
                    ui.label("An- und Abreisen an diesem Tag mit Pforte und Reinigung klären").classes("m-zweite")
                    with ui.element("div"):
                        ui.label("Schließzeit" if n.startswith("Schließzeit") else "Feiertag").classes("m-pille warn")
                    ui.label("")
        if not (faellig or bald or erledigt):
            if not ft:
                leer("Keine Termine.")
            return
        for titel, liste in (("Fällig – Erinnerung ist da", faellig), ("Demnächst", bald), ("Erledigt (letzte 14 Tage)", erledigt)):
            if liste:
                ui.label(titel).classes("m-abschnitt")
                for t in liste:
                    _zeile(a, t, heute)


def _monat(a) -> None:
    """Monatskalender: Klick auf einen Tag legt dort einen Termin an, Klick auf einen Eintrag öffnet ihn,
    „+N weitere“ zeigt den ganzen Tag."""
    m = a.tm_monat
    with a.leiste:
        with ui.element("div").classes("m-monat-nav"):
            knopf("", lambda: a.setzen(tm_monat=(m.replace(day=1) - timedelta(days=1)).replace(day=1), laden=False), "leise",
                  "chevron_left", "Voriger Monat")
            ui.label(f"{MONATE[m.month - 1]} {m.year}").classes("m-btitel")
            knopf("", lambda: a.setzen(tm_monat=(m.replace(day=28) + timedelta(days=4)).replace(day=1), laden=False), "leise",
                  "chevron_right", "Nächster Monat")
            knopf("Heute", lambda: a.setzen(tm_monat=a.heute.replace(day=1), laden=False), "leise")
        ui.label("Klick auf einen Tag: neuer Termin · Klick auf einen Eintrag: öffnen").classes("m-zweite m-monat-tipp")
    feiertage = _feiertage_von(m - timedelta(days=7), m + timedelta(days=45))     # 1.75
    je_tag: dict[date, list] = {}
    for t in a.daten["termine"]:
        je_tag.setdefault(t.datum, []).append(t)
    with a.inhalt:
        with ui.element("div").classes("m-monat"):
            for w in ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"):
                ui.label(w).classes("m-monat-kopf")
            for woche in calendar.Calendar().monthdatescalendar(m.year, m.month):
                for d in woche:
                    kl = "m-monat-tag" + (" fremd" if d.month != m.month else "") + (" heute" if d == a.heute else "") + \
                         (" we" if d.weekday() >= 5 else "")
                    zelle = ui.element("div").classes(kl)
                    attr(zelle, title=f"{WT[d.weekday()]} {d:%d.%m.%Y} – Klick: neuer Termin", role="button", tabindex="0")
                    with zelle:
                        with ui.element("div").classes("m-monat-zk"):
                            ui.label(str(d.day)).classes("m-monat-nr")
                            ui.icon("add").classes("m-monat-plus")
                        if (ft := feiertage.get(d)):      # 1.75
                            attr(ui.label(ft).classes("m-chip warn"), title=ft)
                        ts = je_tag.get(d, [])
                        for t in ts[:4]:
                            c = ui.label(t.titel).classes(f"m-chip {FARBE.get(t.art, '')}" + (" fertig" if t.erledigt else ""))
                            attr(c, title=f"{tm.ARTEN.get(t.art, t.art)}: {t.titel}\n{t.text}".strip())
                            c.on("click.stop", lambda t=t: termin_oeffnen(a, t))
                        if len(ts) > 4:
                            mehr = ui.label(f"+{len(ts) - 4} weitere").classes("m-zweite m-monat-mehr")
                            mehr.on("click.stop", lambda d=d: tag_panel(a, d))
                    zelle.on("click", lambda d=d: termin_panel(a, None, d))
                    zelle.on("keydown.enter", lambda d=d: termin_panel(a, None, d))


def _feiertage(a) -> None:
    from . import feiertage_ui

    feiertage_ui.panel(a)


def termin_oeffnen(a, t) -> None:
    """Eigene Termine zum Bearbeiten, alle anderen (Anreise, Abreise, UWT …) zum Ansehen und Abhaken."""
    if t.art == "eigen":
        return termin_panel(a, t, t.datum)

    def bauen():
        ui.label(f"{tm.ARTEN.get(t.art, t.art)} · {WT[t.datum.weekday()]} {t.datum:%d.%m.%Y}").classes("m-zweite")
        ui.label(t.titel).classes("m-name")
        if t.text:
            ui.label(t.text).classes("m-ptext")
        zs = (a.daten.get("zimmer") or {}).get(t.id) if isinstance(a.daten, dict) else None
        if zs:                                       # 1.63: Zimmer der Personen
            ui.label("Zimmer").classes("m-abschnitt")
            for name, zim, zid in zs:
                with ui.element("div").classes("m-paktionen").style("align-items:center"):
                    ui.label(zim).classes("m-mono m-name").style("min-width:90px")
                    ui.label(name).classes("m-ptext")
                    if zid:
                        async def karte(zid=zid):
                            from .seite_zimmer import karte_oeffnen

                            await karte_oeffnen(a, zid)
                        knopf("", karte, "leise", "open_in_new", "Zimmerkarte öffnen")
        ui.label("Dieser Eintrag kommt aus Anreiseliste/UWT und wird dort geändert – hier nur abhaken.").classes("m-zweite")

        async def umschalten():
            if await a.aendern(erledigt_setzen, t.id, not t.erledigt):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Wieder offen" if t.erledigt else "Erledigt", umschalten, "primaer", "check")
            knopf("Neuer Termin an diesem Tag", lambda: termin_panel(a, None, t.datum), "leise", "add")
            knopf("Schließen", a.panel_zu, "leise")

    a.panel(tm.ARTEN.get(t.art, "Termin"), bauen)


def tag_panel(a, d: date) -> None:
    """Alle Einträge eines Tages (wenn im Kalender nicht alle Platz haben)."""
    ts = [t for t in a.daten["termine"] if t.datum == d]

    def bauen():
        for t in ts:
            with ui.element("div").classes("m-mzeile"):
                ui.label(tm.ARTEN.get(t.art, t.art)).classes(f"m-pille {FARBE.get(t.art, '')}")
                c = ui.label(t.titel).classes("m-ptext m-link" + (" fertig" if t.erledigt else ""))
                c.on("click", lambda t=t: termin_oeffnen(a, t))
        with ui.element("div").classes("m-paktionen"):
            knopf("Neuer Termin an diesem Tag", lambda: termin_panel(a, None, d), "primaer", "add")
            knopf("Schließen", a.panel_zu, "leise")

    a.panel(f"{WT[d.weekday()]} {d:%d.%m.%Y} · {len(ts)} Einträge", bauen)


def termin_panel(a, t, tag: date) -> None:
    def bauen():
        ui.label("Eigener Termin mit Erinnerung – er erscheint an dem Tag (bzw. so viele Tage vorher) unter Heute."
                 ).classes("m-ptext")
        if not t:
            ui.label(f"für {WT[tag.weekday()]} {tag:%d.%m.%Y}").classes("m-zweite")
        titel = ui.input("Titel", value=t.titel if t else "").classes("m-feld").props("dense outlined dark autofocus")
        datum = ui.input("Datum", value=(t.datum if t else tag).isoformat()).classes("m-feld").props("dense outlined dark type=date")
        vorlauf = ui.select({0: "am Tag selbst", 1: "1 Tag vorher", 2: "2 Tage vorher", 3: "3 Tage vorher", 7: "1 Woche vorher",
                             -1: "keine Erinnerung"}, value=t.vorlauf if t else 1, label="Erinnern").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        text = ui.textarea("Notiz (optional)", value=t.text if t else "").classes("m-feld").props("outlined dark autogrow")

        async def speichern():
            try:
                d = date.fromisoformat(datum.value)
            except (TypeError, ValueError):
                a.toast("Bitte ein Datum wählen.", fehler=True)
                return
            if await a.aendern(eigener_speichern, t.id if t else "", d, titel.value or "", text.value or "", int(vorlauf.value)):
                a.panel_zu()

        async def loeschen():
            if await a.aendern(eigener_loeschen, t.id):
                a.panel_zu()

        titel.on("keydown.enter", speichern)

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            if t:
                knopf("Löschen", loeschen, "leise", "delete")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Termin bearbeiten" if t else "Neuer Termin", bauen)


# ---- 4.7: wiederkehrende Erinnerungen ---------------------------------------------------------------------------------

def routinen_panel(a) -> None:
    from datetime import datetime

    from . import routinen_kern as rk

    rs = rk.alle()
    jetzt = datetime.now()

    def bauen():
        ui.label("Feste Erinnerungen für das Team – ohne KI, nach festen Regeln. Ist der Termin erreicht, steht die "
                 "Erinnerung im Aufgaben-Center (mit „Erledigt“), in der Glocke und einmal als Windows-Meldung. Wer "
                 "erledigt, erledigt für alle – bis zum nächsten Termin.").classes("m-ptext").style("white-space:normal")
        for r in rs:
            with ui.element("div").classes("m-mzeile").style("grid-template-columns:minmax(0,1fr) auto"):
                with ui.element("div").style("min-width:0"):
                    ui.label(r.titel + ("" if r.aktiv else " (aus)")).classes("m-name")
                    ui.label(f"{rk.plan_text(r)}" + (f" · nächster Termin {rk.naechster_termin(r, jetzt):%d.%m. %H:%M}"
                                                      if r.aktiv else "")
                             + (" · nur wenn jemand abreist" if r.art == "abreisen" else "")).classes("m-zweite").style(
                        "white-space:normal")
                knopf("", lambda r=r: routine_panel(a, r), "leise", "edit", "Bearbeiten")
        with ui.element("div").classes("m-paktionen"):
            knopf("Neue Erinnerung", lambda: routine_panel(a, None), "primaer", "add")
            knopf("Schließen", a.panel_zu, "leise")

    a.panel("Wiederkehrende Erinnerungen", bauen)


def routine_panel(a, r) -> None:
    from . import routinen_kern as rk

    neu = r is None
    r = r or rk.Routine("", "")

    def bauen():
        titel = ui.input("Titel", value=r.titel).classes("m-feld").props("dense outlined dark autofocus")
        text = ui.input("Was ist zu tun? (optional)", value=r.text).classes("m-feld").props("dense outlined dark")
        with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
            rh = ui.select(rk.RHYTHMEN, value=r.rhythmus, label="Rhythmus").props("dense outlined dark").style(
                "min-width:170px")
            wt = ui.select(dict(enumerate(rk.WOCHENTAGE)), value=r.wochentag, label="Wochentag").props(
                "dense outlined dark").style("min-width:140px")
            mt = ui.number("Tag im Monat", value=r.monatstag, min=1, max=31, step=1, format="%d").props(
                "dense outlined dark").style("width:120px")
            uhr = ui.input("Uhrzeit", value=r.uhrzeit).props("dense outlined dark").style("width:100px")
        wt.bind_visibility_from(rh, "value", lambda v: v == "woche")
        mt.bind_visibility_from(rh, "value", lambda v: v == "monat")
        ziel = ui.select(rk.ZIELE, value=r.ziel if r.ziel in rk.ZIELE else "", label="Knopf öffnet").classes(
            "m-feld").props("dense outlined dark")
        aktiv = ui.switch("Aktiv", value=r.aktiv).props("dense color=primary")
        if r.art == "abreisen":
            ui.label("Erinnert nur, wenn am nächsten Tag (freitags: bis Montag) jemand abreist.").classes("m-zweite")

        async def speichern():
            n = rk.Routine(r.id, titel.value or "", text.value or "", rh.value, int(wt.value or 0),
                           int(mt.value or 1), uhr.value or "", ziel.value or "", r.art, bool(aktiv.value))
            if await a.aendern(rk.speichern_routine, n):
                routinen_panel(a)

        async def loeschen():
            if await a.aendern(rk.loeschen, r.id):
                routinen_panel(a)
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            if not neu:
                knopf("Löschen", loeschen, "leise", "delete")
            knopf("Zurück", lambda: routinen_panel(a), "leise")

    a.panel("Neue Erinnerung" if neu else "Erinnerung bearbeiten", bauen)
