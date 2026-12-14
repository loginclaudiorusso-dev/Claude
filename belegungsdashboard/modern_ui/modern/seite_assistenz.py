"""Seite „Assistenz“: Aufträge in normalen Sätzen (verstehen → prüfen → ausführen), Mails (erkennen → zuordnen →
umsetzen, Posteingang) und Fragen an die Zahlen (offline aus den Daten, optional mit KI)."""

from __future__ import annotations

from datetime import date, datetime

from nicegui import run, ui

from belegung import anreiseliste, assistenz, mails
from belegung import termine as tm
from belegung import zimmerplan as zp

from . import mail_kern
from .kern import _schritt, unter_sperre
from .ui_bausteine import attr, knopf, segmente
from .standort_kern import kurz as zkurz

ANSICHTEN = {"auftraege": "Aufträge", "mails": "Outlook-Mails", "fragen": "Schnellauskunft"}   # 1.39
BEISPIEL = ("z. B.  6-403 Fliegen beseitigen bis 1.11.26\n        Nachname, Vorname vom 26.06.2025 bis 24.06.2027 in 2-408\n"
            "        2-115 Heizung erledigt\n        Freitag 10 Uhr Teambesprechung")


def daten(a) -> None:
    ansicht = a.ansicht_von("assistenz", "auftraege")
    if ansicht == "auftraege":
        a.daten = {"verlauf": assistenz.verlauf()[:20]}
    elif ansicht == "mails":
        a.daten = {"eingaenge": mails.eingaenge()}
    else:
        from belegung.assistent.antworten import BEISPIELE

        a.daten = {"beispiele": BEISPIELE[:6]}


def zeichnen(a) -> None:
    ansicht = a.ansicht_von("assistenz", "auftraege")
    with a.werkzeuge:
        segmente(ANSICHTEN, ansicht, lambda v: a.oeffnen("assistenz", ansicht=v), ansicht=True)
    {"auftraege": _auftraege, "mails": _mails, "fragen": _fragen}[ansicht](a)


# =======================================================================================
# Aufträge
# =======================================================================================

def _auftraege(a) -> None:
    with a.inhalt:
        with ui.element("div").classes("m-zwei"):
            with ui.element("section").classes("m-block"):
                ui.label("Was ist zu tun?").classes("m-btitel")
                ui.label("Ganz normal eintippen – eine Zeile je Auftrag. Zimmer, Datum, Mangel und Personen werden "
                         "erkannt; vor dem Ausführen sehen Sie alles und können abwählen. „bis …“ = Frist, „am …“ = "
                         "Termin, „erledigt“ hakt ab, „Name, Vorname vom … bis … in 2-408“ pflegt ein.").classes("m-ptext")
                eingabe = ui.textarea(placeholder=BEISPIEL, value=a.as_text).classes("m-feld").props("outlined dark autogrow")
                vorschau = ui.element("div").classes("m-plan-liste")

                async def verstehen():
                    a.as_text = eingabe.value or ""
                    zeilen = [z.strip() for z in a.as_text.splitlines() if z.strip()]
                    if not zeilen:
                        return
                    bekannt = {z.id for z in a.stand.zimmer}
                    vs = await run.io_bound(assistenz.verstehen_alle, "\n".join(zeilen), bekannt)
                    fragen = [v.eingabe for v in vs if assistenz.ist_frage(v.eingabe) and not (v.name or v.reservierung or v.kopf)]
                    a.as_verstanden = [v for v in vs if v.eingabe not in fragen]
                    _vorschau(a, vorschau, eingabe)
                    if fragen:
                        a.toast(f"{len(fragen)} Frage(n) – bitte unter „Schnellauskunft“ stellen.", rueck=False)

                eingabe.on("keydown.ctrl.enter", verstehen)
                with ui.element("div").classes("m-paktionen"):
                    knopf("Verstehen", verstehen, "primaer", "auto_awesome")
                    ui.label("Strg+Enter").classes("m-taste")
                if a.as_verstanden:
                    _vorschau(a, vorschau, eingabe)
            with ui.element("section").classes("m-block"):
                ui.label("Zuletzt erledigt").classes("m-btitel")
                ui.label("Was die Assistenz eingetragen hat – „Rückgängig“ nimmt einen Auftrag ganz zurück.").classes("m-ptext")
                if not a.daten["verlauf"]:
                    ui.label("Noch nichts.").classes("m-ptext")
                for e in a.daten["verlauf"]:
                    with ui.element("div").classes("m-notiz"):
                        attr(ui.label(" / ".join(e["eingaben"])).classes("m-ptext").style("color:var(--text)"),
                             title=" · ".join(e["erledigt"]))
                        ui.label(f"{datetime.fromisoformat(e['zeit']):%d.%m. %H:%M} · " + (" · ".join(e["erledigt"]) or "–")
                                 ).classes("m-zweite")
                        if e.get("zurueck"):
                            ui.label("zurückgenommen").classes("m-zweite")
                        else:
                            knopf("", lambda i=e["id"]: _rueck(a, i), "leise", "undo", "Diesen Auftrag zurücknehmen")


def _vorschau(a, box, eingabe) -> None:
    box.clear()
    with box:
        if not a.as_verstanden:
            return
        ui.label("Verstanden – Häkchen entfernen, was nicht passieren soll").classes("m-ktitel")
        for v in a.as_verstanden:
            with ui.element("div").classes("m-plan-u"):
                teile = [v.eingabe]
                if v.zimmer:
                    teile.append("Zimmer " + ", ".join(zkurz(z) for z in v.zimmer))
                if v.datum:
                    teile.append(("Frist " if v.frist else "Termin ") + f"{v.datum:%d.%m.%Y}" + (f" {v.uhrzeit} Uhr" if v.uhrzeit else ""))
                ui.label(" · ".join(teile)).classes("m-name").style("white-space:normal")
                for h in v.hinweise:
                    ui.label(h).classes("m-zweite").style("color:var(--orange); white-space:normal")
                for akt in v.aktionen:
                    cb = ui.checkbox(akt.text, value=akt.an).props("dense dark color=primary")
                    cb.on_value_change(lambda e, akt=akt: setattr(akt, "an", e.value))

        async def ausfuehren():
            liste = a.as_verstanden
            if not any(akt.an for v in liste for akt in v.aktionen):
                a.toast("Nichts angehakt.", fehler=True)
                return
            try:
                e = await run.io_bound(assistenz.ausfuehren, liste)
            except Exception as exc:          # noqa: BLE001
                a.toast(f"Nicht ausgeführt: {exc}", fehler=True)
                return
            a.as_verstanden, a.as_text = [], ""
            await a.laden()
            a.toast(f"{len(e['erledigt'])} Schritte eingetragen – Rückgängig unter „Zuletzt erledigt“", rueck=False)

        def verwerfen():
            a.as_verstanden = []
            box.clear()

        with ui.element("div").classes("m-paktionen"):
            knopf("Ausführen", ausfuehren, "primaer", "check")
            knopf("Verwerfen", verwerfen, "leise")


async def _rueck(a, eid: str) -> None:
    n = await run.io_bound(assistenz.rueckgaengig, eid)
    await a.laden()
    a.toast(f"Zurückgenommen ({n} Schritte)", rueck=False)


# =======================================================================================
# Mails
# =======================================================================================

@unter_sperre                                  # 1.26: Stand erst in der Sperre laden (sonst Speichern auf altem Stand)
def _mail_umsetzen(e, schritte, betreff, text, absender, treffer) -> str:
    from . import hilfsmittel_ende as he
    from . import hilfsmittel_kern as hmk

    stand = zp.laden()
    hm: list[str] = []

    def tun():
        x = mails.umsetzen(e, schritte, stand, betreff, text, absender, treffer)
        for s in schritte:                     # 4.6: Abbruch → Hilfsmittel-Rückgabe auf den letzten Tag
            if s.art == "hilfsmittel" and s.an:
                hm.extend(he.mail_abbruch(s.daten["name"], s.daten.get("tn", ""),
                                          date.fromisoformat(s.daten["bis"])))
        return x
    x = _schritt(f"Mail umgesetzt: {e.name or mails.ARTEN.get(e.art, e.art)}", tun,
                 [mails.DATEI, anreiseliste.DATEI, tm.DATEI, zp.PERSONEN_ANGABEN, hmk.DATEI])
    return (f"{mails.ARTEN.get(x.art, x.art)} umgesetzt: {x.name or 'ohne Person'}"
            + (" – Prüfliste offen" if x.status == "zu prüfen" else "")
            + (f" – Hilfsmittel-Rückgabe gesetzt: {', '.join(hm)}" if hm else ""))


def _mails(a) -> None:
    with a.inhalt:
        with ui.element("div").classes("m-zwei"):
            with ui.element("section").classes("m-block"):
                ol_kasten = ui.element("div").classes("m-ol-kasten")      # 0.91: „Diese Mail übernehmen“
                ui.label("Reihenfolge: zuerst die Mail im eigenen Fenster, sonst die in Outlook markierte Mail. Ohne "
                         "Outlook: Betreff und Text hineinkopieren. Erkannt werden Anmeldung, Gästehaus, Storno, Abbruch – "
                         "mit Person, Zeitraum und Vorschlag.").classes("m-ptext")
                betreff = ui.input("Betreff").classes("m-feld").props("dense outlined dark")
                absender = ui.input("Absender (optional)").classes("m-feld").props("dense outlined dark")
                text = ui.textarea("Text").classes("m-feld").props("outlined dark autogrow")
                erg = ui.element("div").classes("m-plan-liste")

                async def erkennen():
                    await mail_erkennen(a, erg, betreff, absender, text)

                async def outlook():
                    from . import outlook_kern as _ok           # 0.91: ohne Starten von Outlook, mit COM-Anmeldung

                    try:
                        m = await run.io_bound(_ok.offene_mail)
                    except ValueError as exc:
                        a.toast(str(exc), fehler=True)
                        return
                    if not m:
                        a.toast("In Outlook ist keine Mail geöffnet oder markiert.", fehler=True)
                        return
                    betreff.value, absender.value, text.value = m["betreff"], m["absender"], m["text"]
                    await erkennen()

                from . import outlook_kern

                gefunden: dict = {}

                async def pruefen():
                    try:
                        m = await run.io_bound(outlook_kern.offene_mail)
                        fehler = ""
                    except ValueError as exc:
                        m, fehler = None, str(exc)
                    if ol_kasten.is_deleted:
                        return
                    schluessel = (m or {}).get("betreff"), (m or {}).get("zeit"), fehler
                    if gefunden.get("s") == schluessel:
                        return                                    # nichts Neues – Kasten nicht neu bauen
                    gefunden.update(s=schluessel, m=m)
                    ol_kasten.clear()
                    with ol_kasten:
                        if m:
                            with ui.element("div").classes("m-ol-mail"):
                                ui.icon("mail_outline").classes("m-ol-sym")
                                with ui.element("div").classes("m-ol-text"):
                                    ui.label("In Outlook gerade geöffnet").classes("m-ol-klein")
                                    attr(ui.label(m["betreff"] or "(ohne Betreff)").classes("m-ol-betreff"), title=m["betreff"])
                                    ui.label(f"{m['absender']} · {m['zeit']:%d.%m. %H:%M}").classes("m-zweite")
                                knopf("Diese Mail übernehmen", uebernehmen, "primaer")
                        else:
                            ui.label(fehler or "In Outlook ist gerade keine Mail geöffnet oder markiert.").classes(
                                "m-zweite m-ol-leer")

                async def uebernehmen():
                    m = gefunden.get("m")
                    if not m:
                        return
                    betreff.value, absender.value, text.value = m["betreff"], m["absender"], m["text"]
                    await erkennen()                              # nach dem Übernehmen startet das Erkennen von selbst

                with ui.element("div").classes("m-paktionen"):
                    knopf("Erkennen", erkennen, "", "auto_awesome")
                    knopf("Markierte aus Outlook", outlook, "leise", "mail")
                    ui.label("Nach dem Übernehmen startet das Erkennen von selbst.").classes("m-zweite")
                ui.timer(0.1, pruefen, once=True)
                ui.timer(5.0, pruefen)                            # Outlook-Auswahl wechselt → Kasten folgt
            with ui.element("section").classes("m-block"):
                ui.label("Posteingang").classes("m-btitel")
                offen = [x for x in a.daten["eingaenge"] if x.status in ("offen", "zu prüfen")]
                ui.label(f"{len(offen)} offen · {len(a.daten['eingaenge'])} insgesamt").classes("m-ptext")
                for x in a.daten["eingaenge"][:30]:
                    with ui.element("div").classes("m-notiz"):
                        ui.label(f"{mails.ARTEN.get(x.art, x.art)}: {x.name or '–'}").classes("m-name")
                        ui.label(f"{datetime.fromisoformat(x.eingang):%d.%m. %H:%M} · {x.status}" +
                                 (f" · offen: {', '.join(x.offen_zu_pruefen)}" if x.offen_zu_pruefen else "")).classes("m-zweite")
                        if x.status in ("offen", "zu prüfen"):
                            knopf("", lambda x=x: _eingang_erledigt(a, x), "leise", "check", "Als erledigt markieren")


async def _eingang_erledigt(a, x) -> None:
    from dataclasses import replace

    def aktion():
        mails.eingang_speichern(replace(x, status="erledigt"))
    await a.aendern(lambda: (_schritt("Mail erledigt", aktion, [mails.DATEI]), "Mail als erledigt markiert")[1])


async def mail_erkennen(a, box, betreff, absender, text, nach=None) -> None:
    """Mail erkennen und Vorschlag mit „Umsetzen“ in ``box`` zeigen. ``betreff``/``absender``/``text`` haben ``.value``
    (Eingabefelder oder einfache Halter). 1.57: ``nach(e, schritte, treffer)`` läuft nach erfolgreichem Umsetzen –
    z. B. die Antwort mit dem Zimmer vorbereiten (Postfach)."""
    if not (text.value or betreff.value):
        return
    liste = await run.io_bound(mail_kern.buchungen, betreff.value or "", text.value or "")
    if liste:                                         # 1.09: mehrere Gästehaus-Vormerkungen in einer Mail
        stand = await run.io_bound(zp.laden)
        sch = await run.io_bound(mail_kern.schritte, liste, stand)
        _buchungen_ergebnis(a, box, liste, sch, betreff, absender, text)
        return
    e = await run.io_bound(mail_kern.erkennen, betreff.value or "", text.value or "")
    personen, _ = await run.io_bound(anreiseliste.laden)
    e = await _ki_erkennen(e, betreff.value or "", text.value or "", personen, box)
    treffer = await run.io_bound(mails.zuordnen, e, zp.laden(), personen)
    _mail_ergebnis(a, box, e, treffer, betreff, absender, text, nach)


KI_WARTEN = 60                                        # Sekunden – lokale Modelle brauchen auf Büro-PCs etwas


async def _ki_erkennen(e, betreff: str, text: str, personen, box):
    """1.61: Ist die KI-Mail-Erkennung an (lokal, standardmäßig aus), das Regel-Ergebnis mit dem geprüften Formular
    des Modells zusammenführen. Fehler oder Zeitüberschreitung → Regel-Ergebnis mit Hinweis."""
    import asyncio

    from . import ki_erkennung

    if not await run.io_bound(ki_erkennung.an):
        return e
    with box:
        warte = ui.label("Die lokale KI liest die Mail …").classes("m-zweite m-ki-einschaetzung")
    massn = sorted({p.massnahme for p in personen if getattr(p, "massnahme", "")})
    try:
        ki = await asyncio.wait_for(run.io_bound(ki_erkennung.fragen, betreff, text, date.today(), massn), KI_WARTEN)
        return ki_erkennung.zusammenfuehren(e, ki, date.today(), massn)
    except Exception as exc:                          # noqa: BLE001 – Regeln bleiben immer als Rückfall
        grund = "Zeitüberschreitung" if isinstance(exc, asyncio.TimeoutError) else str(exc)[:120]
        e.unsicher.append(f"KI nicht erreichbar ({grund}) – Regel-Erkennung verwendet.")
        e.quelle = "Regeln"
        return e
    finally:
        warte.delete()


def _mail_ergebnis(a, box, e, treffer, betreff, absender, text, nach=None) -> None:
    box.clear()
    zustand = {"treffer": treffer[0] if treffer else None, "schritte": []}
    with box:
        h = date.today()                               # 1.41: welcher Tag ist heute – „heute“ in der Mail bezieht sich darauf
        ui.label(f"Heute ist {mail_kern.WOCHENTAGE[h.weekday()]}, {h:%d.%m.%Y}").classes("m-zweite")
        quelle = getattr(e, "quelle", "")
        if quelle:                                     # 1.61: woher kommt der Vorschlag
            ui.label("Erkannt mit KI (lokal) – geprüft" if quelle.startswith("KI") else "Erkannt mit Regeln").classes(
                "m-pille " + ("ok" if quelle.startswith("KI") else "warn"))
        ui.label(f"Erkannt: {mails.ARTEN.get(e.art, e.art)}" + (f" · {e.name}" if e.name else "") +
                 (f" · {e.massnahme}" if e.massnahme else "") + (f" · TN {e.tn_id}" if e.tn_id else "") +
                 (f" · {e.von:%d.%m.%Y}" if e.von else "") + (f" – {e.bis:%d.%m.%Y}" if e.bis else "")).classes("m-name")
        if e.zusammenfassung:
            ui.label(e.zusammenfassung).classes("m-ptext")
        for u in e.unsicher:
            ui.label(u).classes("m-zweite").style("color:var(--orange)")
        if mail_kern.ki_an():                           # 1.41: Einschätzung der KI (z. B. Qwen lokal), wenn eingeschaltet
            ki = ui.label("KI liest die Mail …").classes("m-zweite m-ki-einschaetzung")

            async def ki_lesen():
                t = await run.io_bound(mail_kern.ki_einschaetzung, betreff.value or "", text.value or "")
                ki.text = f"KI: {t}" if t and not t.startswith("KI") else (t or "")
            ui.timer(0.05, ki_lesen, once=True)
        if treffer:
            ui.select({i: t.text for i, t in enumerate(treffer)} | {-1: "Keine dieser Personen"}, value=0,
                      label="Person", on_change=lambda ev: neu_vorschlag(treffer[ev.value] if ev.value >= 0 else None)).classes(
                "m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
        schritte_box = ui.element("div").classes("m-plan-liste")

        def neu_vorschlag(t):
            zustand["treffer"] = t
            zustand["schritte"] = mail_kern.vorschlag(e, t, zp.laden())     # 1.41: mit „Schlüssel bereitlegen“
            schritte_box.clear()
            with schritte_box:
                for s in zustand["schritte"]:
                    cb = ui.checkbox(s.text, value=s.an).props("dense dark color=primary")
                    cb.on_value_change(lambda ev, s=s: setattr(s, "an", ev.value))

        neu_vorschlag(zustand["treffer"])

        async def umsetzen():
            if await a.aendern(_mail_umsetzen, e, zustand["schritte"], betreff.value or "", text.value or "",
                               absender.value or "", zustand["treffer"]):
                if getattr(e, "quelle", ""):          # 1.61: bestätigtes Ergebnis als Beispiel für die KI merken
                    from . import ki_erkennung

                    await run.io_bound(ki_erkennung.beispiel_merken, betreff.value or "", text.value or "", e)
                betreff.value = absender.value = text.value = ""
                box.clear()
                if nach is not None:                  # 1.57: z. B. Antwort mit Zimmer vorbereiten
                    await nach(e, zustand["schritte"], zustand["treffer"])

        async def ablegen(status: str):
            await run.io_bound(mails.ablegen, e, betreff.value or "", text.value or "", absender.value or "", status)
            betreff.value = absender.value = text.value = ""
            box.clear()
            await a.laden()
            a.toast("Mail abgelegt" if status == "offen" else "Mail verworfen", rueck=False)

        with ui.element("div").classes("m-paktionen"):
            knopf("Umsetzen", umsetzen, "primaer", "check")
            knopf("Nur ablegen", lambda: ablegen("offen"), "leise")
            knopf("Verwerfen", lambda: ablegen("verworfen"), "leise")


@unter_sperre                                  # 1.26: wie _mail_umsetzen
def _buchungen_umsetzen(liste, schritte, betreff, text, absender) -> str:
    """1.09: alle Buchungen einer Mail in EINEM Schritt (Rückgängig nimmt alles zurück); je Buchung ein Posteingang."""
    from . import mail_kern

    stand = zp.laden()
    n = 0

    def aktion():
        nonlocal n
        for b, sch in zip(liste, schritte):
            if any(x.an for x in sch):
                mails.umsetzen(mail_kern.erkannt_fuer(b, None), sch, stand, betreff, text, absender, None)
                n += 1
    _schritt(f"Mail umgesetzt: {len(liste)} Vormerkungen", aktion,
             [mails.DATEI, anreiseliste.DATEI, tm.DATEI, zp.PERSONEN_ANGABEN])
    return f"{n} Vormerkung(en) umgesetzt" if n else "Nichts angehakt – nichts umgesetzt"


def _buchungen_ergebnis(a, box, liste, schritte, betreff, absender, text) -> None:
    box.clear()
    with box:
        fest = sum(1 for b in liste if b.status == "fix")
        ui.label(f"Erkannt: {len(liste)} Gästehaus-Vormerkungen · {fest} fest · {len(liste) - fest} melden sich noch"
                 ).classes("m-name")
        for b, sch in zip(liste, schritte):
            with ui.element("div").classes("m-plan-u m-mail-buchung"):
                with ui.element("div").style("display:flex;gap:8px;align-items:center;flex-wrap:wrap"):
                    ui.label("fest" if b.status == "fix" else "vorgemerkt").classes(
                        "m-pille " + ("ok" if b.status == "fix" else "warn")).style("flex:none")
                    ui.label(b.text).classes("m-name").style("white-space:normal")
                for h in b.hinweise:
                    ui.label(h).classes("m-zweite").style("color:var(--orange);white-space:normal")
                for s_ in sch:
                    cb = ui.checkbox(s_.text, value=s_.an).props("dense dark color=primary")
                    cb.on_value_change(lambda ev, s_=s_: setattr(s_, "an", ev.value))

        async def umsetzen():
            if await a.aendern(_buchungen_umsetzen, liste, schritte, betreff.value or "", text.value or "",
                               absender.value or ""):
                betreff.value = absender.value = text.value = ""
                box.clear()

        with ui.element("div").classes("m-paktionen"):
            knopf("Alle angehakten umsetzen", umsetzen, "primaer", "check")
            knopf("Verwerfen", box.clear, "leise")


# =======================================================================================
# Fragen & Zahlen
# =======================================================================================

def _antwort(frage: str, verlauf: list) -> tuple[str, str, list, list]:
    """(Text, Quelle, Tabelle, Vorschläge) – erst aus den Daten, sonst KI (wenn eingeschaltet)."""
    from belegung import speicher
    from belegung.assistent import Assistent
    from belegung.assistent.llm import Einstellungen, backend_erstellen

    from . import auswertung_kern as ak

    ds, fehler = ak.datenstand()
    if ds is None:
        return fehler or "Es sind noch keine Daten geladen.", "hinweis", [], []
    ass = Assistent(ds)
    try:
        antwort = ass.beantworte(frage)
    except Exception as exc:                  # noqa: BLE001
        return f"Bei der Berechnung ist ein Fehler aufgetreten: {exc}", "hinweis", [], []
    if antwort is not None:
        tab = [antwort.tabelle[0]] + antwort.tabelle[1] if antwort.tabelle else []
        return antwort.text, "aus den Daten berechnet", tab, antwort.vorschlaege
    e = Einstellungen.aus_dict(speicher.einstellungen().get("ki", {}))
    try:
        backend = backend_erstellen(e)
    except Exception as exc:                  # noqa: BLE001
        return f"KI nicht verfügbar: {exc}", "hinweis", [], []
    if backend is None:
        return ("Das habe ich nicht sicher verstanden. Ich beantworte Fragen zu **Belegung, freien Plätzen, Auslastung, "
                "Kapazität, Prognose, Anreisen, Mietern und Häusern** – am besten mit Standort und Zeitraum. Für freie "
                "Fragen lässt sich unter Einstellungen eine KI zuschalten."), "hinweis", [], []
    try:
        return backend.antworte(frage, verlauf, ds, date.today()), "KI", [], []
    except Exception as exc:                  # noqa: BLE001
        return f"Die KI ist gerade nicht erreichbar: {exc}", "hinweis", [], []


def _md(text: str) -> str:
    import html
    import re

    t = html.escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace("\n", "<br>")


def _fragen(a) -> None:
    with a.inhalt:
        with ui.element("div").classes("m-chat"):
            verlauf_box = ui.element("div").classes("m-chat-verlauf")

            def zeichnen_verlauf():
                verlauf_box.clear()
                with verlauf_box:
                    if not a.as_chat:
                        ui.label("Fragen Sie nach Belegung, freien Plätzen, Auslastung, Prognose, Anreisen oder Mietern – "
                                 "die Zahlen kommen direkt aus den Daten.").classes("m-ptext")
                    for rolle, text, quelle, tab in a.as_chat:
                        with ui.element("div").classes(f"m-blase {rolle}"):
                            ui.html(_md(text), sanitize=False)
                            if tab:
                                import html as h_

                                kopf, *zeilen = tab
                                ui.html("<table class='m-chat-tab'><tr>" + "".join(f"<th>{h_.escape(str(k))}</th>" for k in kopf)
                                        + "</tr>" + "".join("<tr>" + "".join(f"<td>{h_.escape(str(c))}</td>" for c in z)
                                                            + "</tr>" for z in zeilen) + "</table>", sanitize=False)
                            if quelle:
                                ui.label(quelle).classes("m-zweite")

            zeichnen_verlauf()
            with ui.element("div").classes("m-paktionen"):
                for b in a.daten["beispiele"]:
                    knopf(b, lambda b=b: senden(b), "leise")
            with ui.element("div").classes("m-chat-ein"):
                feld = ui.input(placeholder="Frage stellen … z. B. „Wie viele Plätze sind im November in Goslar frei?“").classes(
                    "m-feld").props("dense outlined dark")

                async def senden(frage: str | None = None):
                    frage = (frage or feld.value or "").strip()
                    if not frage:
                        return
                    feld.value = ""
                    a.as_chat.append(("nutzer", frage, "", []))
                    zeichnen_verlauf()
                    verlauf = [("user" if r == "nutzer" else "assistant", t) for r, t, _q, _t in a.as_chat[:-1]]
                    text, quelle, tab, _v = await run.io_bound(_antwort, frage, verlauf)
                    a.as_chat.append(("assistent", text, quelle, tab))
                    zeichnen_verlauf()

                feld.on("keydown.enter", lambda: senden())
                if (neu := getattr(a, "as_frage_neu", "")):        # 0.71: Frage aus der Befehlssuche (Strg+K)
                    a.as_frage_neu = ""
                    ui.timer(0.05, lambda: senden(neu), once=True)
                knopf("Senden", lambda: senden(), "primaer", "send")
                knopf("Neues Gespräch", lambda: (a.as_chat.clear(), zeichnen_verlauf()), "leise")
