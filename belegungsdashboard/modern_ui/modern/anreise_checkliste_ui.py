"""2.5: Anreisen › Checkliste – je Anreise eine Zeile, je Pflichtpunkt eine Spalte zum Abhaken, nach Tagen gruppiert.
„Mehr“ zeigt alle Punkte einer Anreise (auch die freiwilligen) mit „nicht nötig“. Gäste: Zimmerabnahme mit Teilpunkten
im eigenen Fenster (jeder Teilpunkt einzeln, mit Name und Uhrzeit)."""

from __future__ import annotations

from datetime import date, datetime

from nicegui import ui

from . import anreise_checkliste as ac
from .ui_bausteine import attr, knopf, leer, segmente

TAGE = {0: "Heute", 1: "Bis morgen", 7: "7 Tage"}
MODI = {"zuteilen": "Zimmer zuteilen", "checkliste": "Checkliste"}     # 2.8: Umschalter in „Zuteilen“
WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
# Spalten der Tabelle: die Pflichtpunkte (kurz) – nur die, die bei den gezeigten Anreisen vorkommen
SPALTEN = {"zimmer": "Zimmer eingetragen", "defekt": "Ohne Defekt", "bereit": "Gereinigt & Wäsche",
           "abnahme": "Zimmerabnahme", "stammblatt": "Stammblätter", "pforte": "Schlüssel Pforte"}


def _anreisetag(a) -> date | None:
    try:
        return date.fromisoformat(getattr(a, "kennung", "") or "")
    except ValueError:
        return None


def daten(a) -> None:
    """2.8: Standard ist „Diese Anreise“ – die in „Zuteilen“ gewählte; sonst Heute / Bis morgen / 7 Tage."""
    tage = getattr(a, "cl_tage", "anreise")
    tag = _anreisetag(a)
    if tage == "anreise" and tag is not None:
        a.daten = {"eintraege": ac.aus_stand(a.stand, tag, tage=0)}
        return
    a.daten = {"eintraege": ac.aus_stand(a.stand, a.heute, tage=tage if tage in TAGE else 1)}


def umschalter(a, aktiv: str, offen: int | None = None) -> None:
    """2.8: „Zimmer zuteilen | Checkliste“ – dieselbe Anreise, zwei Arbeitsschritte. Zur Checkliste: „Diese Anreise“.
    2.9: mit Zahl der Personen, bei denen noch Pflichtpunkte offen sind („Checkliste · 4 offen“)."""
    modi = dict(MODI)
    if offen:
        modi["checkliste"] = f"Checkliste · {offen} offen"
    segmente(modi, aktiv, lambda v: a.oeffnen("anreisen", v, **({"cl_tage": "anreise"} if v == "checkliste" else {})),
             sofort=True)


def offen_zahl(es) -> int:
    """Personen mit offenen Pflichtpunkten. Rein."""
    return sum(1 for e in es if e.pflicht_offen)


def hinweis_zeile(a, es, tag: date) -> None:
    """2.9: In „Zimmer zuteilen“ für Anreisen heute und morgen: ein Balken über der Tabelle, solange Pflichtpunkte offen
    sind – Gäste ohne Zimmerabnahme rot. So geht die Checkliste beim Zuteilen nicht unter."""
    if not (0 <= (tag - a.heute).days <= 1):
        return
    offen = [e for e in es if e.pflicht_offen]
    if not offen:
        return
    gaeste = [e for e in offen if any(p.teile for p in e.pflicht_offen)]
    wann = "heute" if tag == a.heute else "morgen"
    text = (f"Checkliste für {wann}: {len(offen)} Anreise{'n' if len(offen) != 1 else ''} dieses Tages mit offenen Punkten"
            + (f" – {len(gaeste)} Gästezimmer noch nicht abgenommen" if gaeste else ""))
    with ui.element("div").classes("m-cl-balken" + (" krit" if gaeste else "")):
        ui.icon("fact_check")
        ui.label(text)
        knopf("Checkliste öffnen", lambda: a.oeffnen("anreisen", "checkliste", cl_tage="anreise"), "primaer" if gaeste
              else "", "arrow_forward")


def plakette(a, e: ac.Eintrag) -> None:
    """2.8: „Checkliste 3/6“ in der Zuteil-Tabelle – Klick: die Punkte der Person (Gäste: direkt die Zimmerabnahme)."""
    fertig, gesamt = e.stand
    offen = e.pflicht_offen
    gast = next((p for p in offen if p.teile), None)
    farbe = "ok" if not offen else "krit" if gast else "warn"
    with ui.element("span").classes(f"m-badge {farbe} m-cl-plakette") as k:
        ui.icon("fact_check")
        ui.label(f"{fertig}/{gesamt}")
    attr(k, title=("Checkliste vollständig" if not offen else
                   "Offen: " + ", ".join(p.text for p in offen[:3]) + (" …" if len(offen) > 3 else ""))
         + " – Klick: Checkliste dieser Person")
    k.on("click.stop", lambda: abnahme_panel(a, e, gast) if gast else details_panel(a, e.schluessel))


def tag_text(t: date, heute: date) -> str:
    """„Heute · Sa 05.12.“ – rein."""
    vor = {0: "Heute", 1: "Morgen"}.get((t - heute).days, "")
    return (f"{vor} · " if vor else "") + f"{WT[t.weekday()]} {t:%d.%m.}"


def wann_text(am: str, wer: str) -> str:
    if am == "auto":
        return "von INNternat geprüft"
    try:
        z = datetime.fromisoformat(am)
        return f"{wer + ', ' if wer else ''}{z:%d.%m. %H:%M}"
    except ValueError:
        return wer


def pille(text: str, farbe: str) -> None:
    """Kleines farbiges Schild ohne Symbol (ok | warn | akzent | neutral)."""
    with ui.element("span").classes(f"m-badge {farbe}"):
        ui.label(text)


def zeichnen(a) -> None:
    from .kern import kurz

    es: list[ac.Eintrag] = a.daten["eintraege"]
    nur_offen = bool(getattr(a, "cl_offen", False))
    offen = [e for e in es if e.pflicht_offen]
    tag = _anreisetag(a)
    tage = getattr(a, "cl_tage", "anreise")
    with a.werkzeuge:
        umschalter(a, "checkliste", offen_zahl(es) if tage == "anreise" else None)
    with a.leiste:
        wahl = ({"anreise": f"Diese Anreise ({tag_text(tag, a.heute)})"} if tag else {}) | TAGE
        segmente(wahl, tage if tage in wahl else next(iter(wahl)), lambda v: a.setzen(cl_tage=v), sofort=True)
        segmente({False: "Alle", True: "Nur mit Offenem"}, nur_offen, lambda v: a.setzen(cl_offen=v, laden=False),
                 sofort=True)
        ui.label(f"{len(es)} Anreise{'n' if len(es) != 1 else ''} · {len(offen)} mit offenen Pflichtpunkten").classes(
            "m-kpi")
    with a.inhalt, ui.element("div").classes("m-rv"):
        zeigen = [e for e in es if e.pflicht_offen or not nur_offen]
        if not zeigen:
            leer("Alles erledigt – keine offenen Punkte." if es else "Keine Anreisen in diesem Zeitraum.")
            return
        ids = [k for k in SPALTEN if any(p.id == k for e in zeigen for p in e.punkte)]
        sp = "minmax(220px, 1.6fr) " + " ".join("minmax(96px, 1fr)" for _ in ids) + " 120px"
        ui.label("Pflichtpunkte erinnern am Vortag und am Anreisetag, bis sie erledigt sind. Ein Haken speichert Name "
                 "und Uhrzeit. „Mehr“: weitere Punkte und „nicht nötig“.").classes("m-zweite").style(
            "white-space:normal;margin-bottom:4px")
        for tag in sorted({e.anreise for e in zeigen}):
            dringend = (tag - a.heute).days <= 1
            ui.label(tag_text(tag, a.heute)).classes("m-btitel m-cl-tag")
            with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                for t in ["Anreise"] + [SPALTEN[k] for k in ids] + [""]:
                    ui.label(t)
            for e in (x for x in zeigen if x.anreise == tag):
                _zeile(a, e, ids, sp, kurz, dringend)


def _zeile(a, e: ac.Eintrag, ids: list, sp: str, kurz, dringend: bool) -> None:
    je = {p.id: p for p in e.punkte}
    with ui.element("div").classes("m-raster m-zeile m-cl-zeile").style(f"grid-template-columns:{sp}"):
        with ui.element("div"):
            ui.label(e.name).classes("m-name")
            with ui.element("div").classes("m-cl-unter"):
                pille(e.art, "akzent")
                ui.label(kurz(e.zimmer) if e.zimmer else "noch kein Zimmer").classes(
                    "m-mono" if e.zimmer else "m-zweite m-warn")
        for k in ids:
            p = je.get(k)
            zustand = "" if p is None else " fertig" if p.erledigt else " offen-pflicht" if dringend else ""
            with ui.element("div").classes("m-cl-zelle" + zustand):
                if p is None:
                    ui.label("–").classes("m-zweite")
                elif p.teile:
                    attr(knopf("nicht nötig" if p.entfaellt else p.hinweis.replace(" geprüft", ""),
                               lambda p=p: abnahme_panel(a, e, p), "primaer" if not p.erledigt and dringend else "leise",
                               "check_circle" if p.erledigt else "fact_check"),
                         title="Zimmerabnahme – jeden Punkt im Zimmer einzeln abhaken")
                elif p.auto:
                    attr(ui.icon("check_circle" if p.erledigt else "remove" if not e.zimmer else "error_outline").classes(
                        "m-cl-sym"), title=p.hinweis)
                else:
                    async def umschalten(ev, p=p):
                        await a.aendern_leicht(ac.setzen, e.schluessel, p.id, bool(ev.value), False, e.name)
                    attr(ui.checkbox(value=p.erledigt, on_change=umschalten).props("dense"),
                         title=("nicht nötig · " if p.entfaellt else "") + (wann_text(p.am, p.wer) if p.am else "offen"))
        weitere = [p for p in e.punkte if p.id not in ids]
        n = sum(p.erledigt for p in weitere)
        knopf(f"Mehr {n}/{len(weitere)}" if weitere else "Mehr", lambda: details_panel(a, e.schluessel), "leise",
              "more_horiz", "Alle Punkte dieser Anreise – auch „nicht nötig“")


def _eintrag_frisch(a, k: str) -> ac.Eintrag | None:
    try:
        tag = date.fromisoformat(k.rsplit("|", 1)[-1])            # 2.8: auch Anreisen weiter in der Zukunft
    except ValueError:
        tag = a.heute
    return next((x for x in ac.aus_stand(a.stand, tag, tage=0) if x.schluessel == k), None)


def details_panel(a, k: str) -> None:
    """Alle Punkte einer Anreise (auch die freiwilligen) mit „nicht nötig“."""
    from .kern import kurz

    e = _eintrag_frisch(a, k)
    if e is None:
        a.toast("Diese Anreise ist nicht mehr in der Checkliste.", fehler=True)
        return

    def bauen():
        ui.label(f"{e.art} · {kurz(e.zimmer) if e.zimmer else 'noch kein Zimmer'} · Anreise "
                 f"{e.anreise:%d.%m.%Y}").classes("m-ptext")
        for p in e.punkte:
            _punkt(a, e, p, (e.anreise - a.heute).days <= 1, lambda: details_panel(a, k))
        with ui.element("div").classes("m-paktionen"):
            knopf("Fertig", a.panel_zu, "primaer", "check")
    a.panel(f"Checkliste · {e.name}", bauen)


def _punkt(a, e: ac.Eintrag, p: ac.Punkt, dringend: bool, nachher) -> None:
    klasse = "m-cl-punkt" + (" fertig" if p.erledigt else " offen-pflicht" if p.pflicht and dringend else "")

    async def tun(an: bool, nn: bool):
        if await a.aendern_leicht(ac.setzen, e.schluessel, p.id, an, nn, e.name):
            nachher()
    with ui.element("div").classes(klasse):
        if p.auto:
            ui.icon("check_circle" if p.erledigt else "error_outline").classes("m-cl-sym")
        elif p.teile:
            ui.icon("check_circle" if p.erledigt else "fact_check").classes("m-cl-sym")
        else:
            ui.checkbox(value=p.erledigt and not p.entfaellt, on_change=lambda ev: tun(bool(ev.value), False)).props(
                "dense")
        with ui.element("div").classes("m-cl-text"):
            ui.label(("● " if p.pflicht else "") + p.text).classes("m-cl-titel")
            if p.entfaellt:
                ui.label("nicht nötig · " + wann_text(p.am, p.wer)).classes("m-zweite")
            elif p.hinweis or p.am:
                ui.label(" · ".join(x for x in (p.hinweis, wann_text(p.am, p.wer) if p.am and not p.auto else "")
                                    if x)).classes("m-zweite")
        if p.teile:
            knopf("Abnahme …", lambda: abnahme_panel(a, e, p), "leise", "fact_check")
        if p.entfaellt:
            knopf("wieder offen", lambda: tun(False, False), "leise m-cl-nn")
        elif not p.erledigt and not p.teile and not (p.auto and not e.zimmer):
            attr(knopf("nicht nötig", lambda: tun(True, True), "leise m-cl-nn"),
                 title="Zählt als erledigt – z. B. wenn es für diese Anreise nicht zutrifft")


def abnahme_panel(a, e: ac.Eintrag, p: ac.Punkt, warnen: bool = False) -> None:
    """Zimmerabnahme eines Gastzimmers – Teilpunkte zur Selbstkontrolle. 3.2: Freigeben geht immer; sind nicht alle
    Punkte abgehakt, kommt erst eine Warnung, und festgehalten wird, welche Punkte offen waren."""
    from .kern import kurz

    def bauen():
        ui.label(f"{e.name} · {kurz(e.zimmer) if e.zimmer else 'noch kein Zimmer'} · Anreise "
                 f"{e.anreise:%d.%m.%Y}").classes("m-name")
        ui.label("Die Punkte helfen dir bei der Kontrolle im Zimmer. Freigeben kannst du das Zimmer auch, wenn nicht "
                 "alles abgehakt ist – dann wird festgehalten, welche Punkte offen waren.").classes(
            "m-ptext").style("white-space:normal")
        aktuell = _abnahme_stand(e, p)
        offen = [t for _i, t, am, _w in aktuell.teile if not am]
        if aktuell.vorbehalt:
            with ui.element("div").classes("m-cl-balken"):
                ui.icon("warning_amber")
                ui.label(f"Freigegeben ({wann_text(aktuell.am, aktuell.wer)}) – nicht abgehakt: "
                         + ", ".join(aktuell.vorbehalt)).style("white-space:normal")
        else:
            ui.label(aktuell.hinweis + (" – Abnahme vollständig" if aktuell.erledigt else "")).classes(
                "m-zweite" if not aktuell.erledigt else "m-name")
        for tid, text, am, wer in aktuell.teile:
            with ui.element("div").classes("m-cl-punkt" + (" fertig" if am else "")):
                async def um(ev, tid=tid):
                    if await a.aendern_leicht(ac.teil_setzen, e.schluessel, p.id, tid, bool(ev.value), e.name):
                        abnahme_panel(a, e, p)          # neu aufbauen: Name und Uhrzeit sofort sichtbar
                ui.checkbox(value=bool(am), on_change=um).props("dense")
                with ui.element("div").classes("m-cl-text"):
                    ui.label(text).classes("m-cl-titel")
                    if am:
                        ui.label(wann_text(am, wer)).classes("m-zweite")

        async def freigeben():
            if await a.aendern_leicht(ac.freigeben, e.schluessel, p.id, offen, e.name):
                a.panel_zu()

        async def zuruecknehmen():
            if await a.aendern_leicht(ac.setzen, e.schluessel, p.id, False, False, e.name):
                abnahme_panel(a, e, p)

        if warnen and offen:
            with ui.element("div").classes("m-cl-balken krit"):
                ui.icon("warning_amber")
                ui.label(f"Nicht abgehakt: {', '.join(offen)}. Trotzdem freigeben? Bei einer späteren Beschwerde ist "
                         "nachvollziehbar, welche Punkte nicht geprüft wurden.").style("white-space:normal")
        with ui.element("div").classes("m-paktionen"):
            if aktuell.erledigt and not aktuell.vorbehalt:
                knopf("Fertig", a.panel_zu, "primaer", "check")
            elif warnen and offen:
                knopf("Trotzdem freigeben", freigeben, "primaer", "warning_amber")
                knopf("Weiter prüfen", lambda: abnahme_panel(a, e, p), "leise")
            elif aktuell.vorbehalt:
                knopf("Schließen", a.panel_zu, "primaer", "check")
                knopf("Freigabe zurücknehmen", zuruecknehmen, "leise", "undo")
            else:
                knopf("Zimmer freigeben", lambda: abnahme_panel(a, e, p, True), "primaer", "check")
                knopf("Später weiter", a.panel_zu, "leise")

    a.panel("Zimmerabnahme", bauen)


def _abnahme_stand(e: ac.Eintrag, p: ac.Punkt) -> ac.Punkt:
    return {x.id: x for x in ac.punkte(e.art, _ort(), ac.laden().get(e.schluessel), e.zimmer)}.get(p.id, p)


def _ort() -> str:
    from . import standort_kern

    try:
        return standort_kern.aktiv().kurz
    except Exception:                              # noqa: BLE001
        return ""


CSS = r"""
.m-cl-tag { margin: 16px 0 4px; }
.m-cl-unter { display: flex; align-items: center; gap: 8px; margin-top: 2px; }
.m-cl-zelle { display: flex; align-items: center; padding: 2px 6px; border-radius: 6px; min-height: 34px; }
.m-cl-zelle.offen-pflicht { background: color-mix(in srgb, var(--orange) 12%, transparent); }
.m-cl-punkt { display: flex; align-items: flex-start; gap: 8px; padding: 6px; border-radius: 6px; }
.m-cl-punkt.offen-pflicht { background: color-mix(in srgb, var(--orange) 10%, transparent); }
.m-cl-punkt.fertig .m-cl-titel { color: var(--text2); }
.m-cl-sym { font-size: 20px; color: var(--text2); }
.m-cl-zelle.fertig .m-cl-sym, .m-cl-punkt.fertig .m-cl-sym { color: var(--gruen, #16a34a); }
.m-cl-text { flex: 1; min-width: 0; }
.m-cl-titel { white-space: normal; }
.m-cl-nn { opacity: .75; font-size: 12px !important; }
.m-cl-plakette { cursor: pointer; margin-left: 6px; }
.m-cl-balken { display: flex; align-items: center; gap: 10px; margin: 8px 0; padding: 8px 12px; border-radius: 8px;
  background: color-mix(in srgb, var(--orange) 12%, transparent); border-left: 3px solid var(--orange); }
.m-cl-balken.krit { background: color-mix(in srgb, var(--rot, #dc2626) 10%, transparent);
  border-left-color: var(--rot, #dc2626); }
.m-cl-balken > .q-icon { font-size: 20px; }
.m-cl-balken > .m-knopf { margin-left: auto; }
"""
