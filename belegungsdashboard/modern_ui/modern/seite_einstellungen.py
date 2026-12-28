"""Seite „Einstellungen“: Allgemein (Zimmerplanung, Erinnerungen, Engpass-Grenzen, KI), Zimmer-Stammdaten und
Sicherung & Verlauf. Gespeichert wird in denselben Einstellungen wie im Hauptprogramm."""

from __future__ import annotations

from datetime import date, datetime

from nicegui import run, ui

from belegung import datensicherung, eintragen, protokoll, speicher
from belegung import termine as tm
from belegung import zimmerplan as zp

from . import seiten_kern as sk
from .kern import _schritt
from .ui_bausteine import attr, knopf, segmente
from .standort_kern import kurz as zkurz

ANSICHTEN = {"allgemein": "Allgemein", "stammdaten": "Zimmer-Stammdaten", "sicherung": "Informationen & Sicherung",
             "benutzer": "Benutzer & Rechte", "preise": "Preise & Tarife"}                                   # 1.39
ZAHLEN = {   # Einstellung → (Text, Standard, min, max)
    "zimmer_puffer": ("Tage zwischen Abreise und nächster Belegung (1 = nicht am Abreisetag)", 1, 0, 7),
    "facility_monate": ("Facility-Check nach einem Aufenthalt ab … Monaten (Elektrik, Fenster)", 6, 1, 36),
    "anreise_standard_wochen": ("Anreisen ohne Abreise: angenommene Dauer in Wochen (0 = nur Termin)", 0, 0, 104),
    "zimmer_halten_monate": ("Zimmer bei Unterbrechung (z. B. Praktikum) halten – bis … Monate (0 = aus)", 9, 0, 24),  # 1.74
    "ampel_gelb_prozent": ("Auslastungs-Ampel: „wird knapp“ ab … % der Kapazität", 70, 40, 99),        # 1.75
    "ampel_rot_prozent": ("Auslastungs-Ampel: „kaum Reserve“ ab … % der Kapazität", 85, 41, 100),     # 1.75
}


def ampel_anwenden(e: dict | None = None) -> tuple[float, float]:
    """1.75: Ampel-Grenzen aus den Einstellungen übernehmen (gelten für Prognose, Auswertung, Engpässe)."""
    from belegung import konfig

    try:
        e = speicher.einstellungen() if e is None else e
        g = int(e.get("ampel_gelb_prozent") or 70)
        r = int(e.get("ampel_rot_prozent") or 85)
    except (TypeError, ValueError, OSError):
        g, r = 70, 85
    if not 40 <= g < r <= 100:
        g, r = 70, 85
    konfig.AMPEL_GELB, konfig.AMPEL_ROT = g / 100, r / 100
    return konfig.AMPEL_GELB, konfig.AMPEL_ROT
ERINNERUNG = {"notiz_tage": "Notiz zur Anreise … Tage vorher", "abreise_tage": "Abreise-Erinnerung … Tage vorher",
              "abreise_tage_emr": "Abreise-Erinnerung EMR … Tage vorher"}


def daten(a) -> None:
    ansicht = a.ansicht_von("einstellungen", "allgemein")
    if ansicht == "allgemein":
        e = speicher.einstellungen()
        a.daten = {"zahlen": {k: int(s if e.get(k) in (None, "") else e.get(k)) for k, (_t, s, _a, _b) in ZAHLEN.items()},
                   "bool": sk.einstellungen(), "termine": tm.einstellungen(), "grenzen": eintragen.grenzen(),
                   "ki": e.get("ki", {}), "ki_mail": bool((e.get("ki_mail") or {}).get("an"))}
        from . import ki_kern                      # 4.13: KI-Meldungen (nur lokal)

        a.daten["ki_meldungen"] = {"einst": ki_kern.einstellungen(), "pc": ki_kern.pc(), "status": ki_kern.status()}
        from . import tierzimmer_kern              # 4.20: Tierzimmer-Unterlagen

        a.daten["tierzimmer"] = tierzimmer_kern.einstellungen_daten()
    elif ansicht == "benutzer":                    # 1.33
        from . import benutzer_ui

        benutzer_ui.daten(a)
    elif ansicht == "preise":                      # 5.0
        from . import tarife_ui

        a.daten = tarife_ui.daten(a)
    elif ansicht == "stammdaten":
        a.daten = {"zimmer": [z for z in a.stand.zimmer]}
    else:
        a.daten = {"sicherungen": datensicherung.liste(), "verlauf": protokoll.laden(150)}


def zeichnen(a) -> None:
    ansicht = a.ansicht_von("einstellungen", "allgemein")
    with a.werkzeuge:
        segmente(ANSICHTEN, ansicht, lambda v: a.oeffnen("einstellungen", ansicht=v), ansicht=True)
    if ansicht == "benutzer":
        from . import benutzer_ui

        benutzer_ui.zeichnen(a)
        return
    if ansicht == "preise":
        from . import tarife_ui

        tarife_ui.zeichnen(a)
        return
    {"allgemein": _allgemein, "stammdaten": _stammdaten, "sicherung": _sicherung}[ansicht](a)


# ---- Allgemein --------------------------------------------------------------------------

def zahl_setzen(k: str, wert: int) -> str:
    text, _s, mi, ma = ZAHLEN[k]
    if not mi <= wert <= ma:
        raise ValueError(f"Bitte {mi} bis {ma}.")
    if k in ("ampel_gelb_prozent", "ampel_rot_prozent"):                    # 1.75: gelb muss unter rot liegen
        e = speicher.einstellungen()
        g = int(wert if k == "ampel_gelb_prozent" else e.get("ampel_gelb_prozent") or 70)
        r = int(wert if k == "ampel_rot_prozent" else e.get("ampel_rot_prozent") or 85)
        if g >= r:
            raise ValueError(f"„Wird knapp“ ({g} %) muss unter „kaum Reserve“ ({r} %) liegen.")
    _schritt(text, lambda: speicher.einstellung_setzen(k, int(wert)), [speicher.EINSTELLUNGEN])
    return "Gespeichert"


def termin_setzen(k: str, wert: int) -> str:
    if not 0 <= wert <= 60:
        raise ValueError("Bitte 0 bis 60 Tage.")
    _schritt(ERINNERUNG[k], lambda: tm.einstellung_setzen(**{k: int(wert)}), [speicher.EINSTELLUNGEN])
    return "Gespeichert"


def grenzen_setzen(werte: dict) -> str:
    _schritt("Engpass-Grenzen", lambda: eintragen.grenzen_speichern(werte), [speicher.EINSTELLUNGEN])
    return "Grenzen gespeichert"


def ki_setzen(backend: str, modell: str, effort: str, lokal_url: str, lokal_modell: str, schluessel: str | None) -> str:
    from belegung.assistent import llm

    e = llm.Einstellungen.aus_dict(speicher.einstellungen().get("ki", {}))
    e.backend, e.claude_modell, e.claude_effort, e.lokal_url, e.lokal_modell = backend, modell, effort, lokal_url, lokal_modell
    _schritt("KI-Einstellungen", lambda: speicher.einstellung_setzen("ki", e.__dict__), [speicher.EINSTELLUNGEN])
    if schluessel:
        if not llm.schluessel_speichern(schluessel.strip()):
            raise ValueError("Der API-Schlüssel konnte nicht sicher gespeichert werden (Windows-Anmeldeinformationen).")
        return "KI-Einstellungen und Schlüssel gespeichert (sicher in der Windows-Anmeldeinformationsverwaltung)"
    return "KI-Einstellungen gespeichert"


def _zahlfeld(a, text: str, wert: int, speichern) -> None:
    with ui.element("div").classes("m-einst"):
        ui.label(text).classes("m-ptext")
        n = ui.number(value=wert, step=1, format="%d").classes("m-feld klein").props("dense outlined dark")
        n.on("blur", lambda: speichern(int(n.value or 0)) if int(n.value or 0) != wert else None)


def meldungen_setzen(an: bool) -> str:
    from . import melder

    melder.setzen(an)
    return "Windows-Meldungen an" if an else "Windows-Meldungen aus (Fälliges steht weiter unter Heute)"


def autostart_setzen(an: bool) -> str:
    from pathlib import Path

    from . import melder

    return melder.autostart_setzen(an, Path(__file__).resolve().parent.parent)


async def _schalten(a, aktion, wert: bool) -> None:
    """Einstellung ohne Rückgängig-Schritt (betrifft nicht die Planungsdaten)."""
    from nicegui import run

    try:
        a.toast(await run.io_bound(aktion, wert), rueck=False)
    except Exception as exc:                   # noqa: BLE001
        a.toast(f"Nicht geändert: {exc}", fehler=True, rueck=False)


def _windows(a) -> None:
    """Meldungen unten rechts (Termine, Reinigung vor Anreise, Facility-Checks) und „Mit Windows starten“."""
    from . import melder

    with ui.element("div").classes("m-schalter"):
        ui.switch("Windows-Meldungen: fällige Termine, offene Reinigung vor Anreise, Facility-Checks",
                  value=melder.an(), on_change=lambda e: _schalten(a, meldungen_setzen, e.value)
                  ).props("dense color=primary")
    with ui.element("div").classes("m-schalter"):
        sw = ui.switch("Mit Windows starten (minimiert) – meldet Fälliges, ohne dass man das Programm öffnet",
                       value=melder.autostart_aktiv(), on_change=lambda e: _schalten(a, autostart_setzen, e.value)
                       ).props("dense color=primary")
        if not melder.autostart_moeglich():
            sw.props("disable")
            ui.label("Nur unter Windows.").classes("m-zweite")
    ui.label(f"Geprüft wird beim Start und alle {melder.TAKT_MINUTEN} Minuten, jede Meldung einmal – auch wenn das "
             "Hauptprogramm gleichzeitig läuft.").classes("m-zweite")
    _briefing(a)
    _outlook_vorschau(a)
    _haus6(a)


def _haus6(a) -> None:
    """Haus 6: Aufteilung je Etage (schaltbar) – mit Vorschau, was sich an den Vorschlägen ändert."""
    from . import regeln_kern as rk
    from . import standort_kern

    if not standort_kern.ist_goslar():
        return
    ui.label("Haus 6: Aufteilung je Etage").classes("m-btitel").style("margin-top:14px")
    ui.label("Je Etage 9 Zimmer: x01, x02, x08, x09 mit Bad über den Flur (nur Männer), die übrigen 5 mit eigenem Bad. "
             "Eingeschaltet dürfen Hauptmaßnahmen in die Zimmer mit eigenem Bad; auf renovierten Etagen bekommen Mieter "
             "bevorzugt x01/x02 und UWT x08/x09 (nicht reserviert, nur Vorrang). Das Hauptprogramm kennt diese Aufteilung "
             "nicht – zuteilen dann nur hier.").classes("m-ptext")
    renoviert = sorted(rk._RENOVIERT, key=lambda x: int(x[1]) if x[1].isdigit() else 0)
    ui.label("Renovierte Etagen (alle Zimmer mit Renovierungsvermerk): "
             + (", ".join(f"{e}. OG" for _h, e in renoviert) if renoviert else "noch keine")).classes("m-zweite").style(
        "white-space:normal")
    with ui.element("div").classes("m-schalter"):
        an = rk.an()
        ui.label("Eingeschaltet" if an else "Aus – bisherige Regeln (nur Mieter und UWT)").classes(
            "m-pille " + ("ok" if an else "neutral"))
        knopf("Vorschau und " + ("ausschalten" if an else "einschalten") + " …", lambda: _haus6_vorschau(a, not an),
              "primaer" if not an else "", "preview")


async def _haus6_vorschau(a, neu: bool) -> None:
    from . import regeln_kern as rk

    diff = await run.io_bound(rk.vorschau, a.stand, a.heute)

    def bauen():
        ui.label("Was sich an den Vorschlägen für Anreisen der nächsten 8 Wochen ohne Zimmer ändern würde "
                 "(gespeicherte Zimmer bleiben, wie sie sind):").classes("m-ptext")
        if not diff:
            ui.label("Keine Änderung an den aktuellen Vorschlägen.").classes("m-pille ok")
        for name, tag, vorher, nachher in diff[:40]:
            with ui.element("div").classes("m-liste-zeile"):
                ui.label(name).classes("m-name")
                ui.label(f"{date.fromisoformat(tag):%d.%m.} · ohne Regel {vorher} → mit Regel {nachher}").classes("m-mono")
        if len(diff) > 40:
            ui.label(f"+{len(diff) - 40} weitere").classes("m-zweite")

        async def los():
            if await a.aendern(rk.setzen, neu):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Einschalten" if neu else "Ausschalten", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")


    a.panel("Haus 6: Aufteilung je Etage", bauen, breit=True)


def _outlook_vorschau(a) -> None:
    """Ordner für die Outlook-Vorschau auf „Heute“ (nur lesen)."""
    from . import outlook_kern as ok

    ui.label("Outlook-Vorschau auf „Heute“").classes("m-btitel").style("margin-top:14px")
    ui.label("Zeigt die neuesten Mails eines Ordners (Betreff, Zeit, ungelesen) – nur lesen, es wird nichts gesendet, "
             "verschoben oder gelöscht. Postfach-Name wie in Outlook links, z. B. „Internatsdienst“ (dessen Posteingang) "
             "oder „Internatsdienst/Posteingang/Anreisen“. Leer = aus. Nur mit dem klassischen Outlook.").classes("m-ptext")
    with ui.element("div").classes("m-schalter"):
        feld = ui.input("Outlook-Ordner", value=ok.ordner()).classes("m-feld").props("dense outlined dark")

        async def speichern() -> None:
            a.toast(await run.io_bound(ok.einstellen, feld.value or ""), rueck=False)

        async def testen() -> None:
            await run.io_bound(ok.einstellen, feld.value or "")
            mails, fehler = await run.io_bound(ok.vorschau, True)
            a.toast(fehler or f"Verbindung klappt: {len(mails)} Mails gelesen", rueck=False, fehler=bool(fehler))
        knopf("Speichern", speichern, "", "check")
        knopf("Testen", testen, "leise", "bolt")
    from . import postfach_ui

    postfach_ui.einstellungen(a)                         # 5.0


def _briefing(a) -> None:
    """Tagesbriefing: einmal am Tag die wichtigsten Punkte als Outlook-Termin oder E-Mail an mich (ohne Namen)."""
    from . import briefing_kern as bk

    ui.label("Tagesbriefing per Outlook").classes("m-btitel").style("margin-top:14px")
    ui.label("Einmal am Tag ab der Uhrzeit: Dringendes, Anreisen (bezugsfertig?), Abreisen, Reinigung, Allergiker. "
             "Mit „Eckdaten“ zusätzlich die Anreisen von heute und morgen mit Namen, Maßnahme und Zimmer, was noch "
             "fehlt oder vorzubereiten ist, und die Reinigungsliste – auch als PDF im Anhang. Die Mail geht nur an Ihr "
             "eigenes Postfach.").classes("m-ptext")
    with ui.element("div").classes("m-schalter"):
        weg = ui.select(bk.KANAELE, value=bk.kanal(), label="Weg").classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        zeit = ui.input("Uhrzeit", value=f"{bk.uhrzeit():%H:%M}").classes("m-feld").props("dense outlined dark type=time")

        async def speichern() -> None:
            try:
                a.toast(await run.io_bound(bk.einstellen, weg.value, zeit.value), rueck=False)
            except Exception as exc:           # noqa: BLE001
                a.toast(f"Nicht geändert: {exc}", fehler=True, rueck=False)
        weg.on_value_change(speichern)
        zeit.on("change", speichern)
        eck = ui.switch("Eckdaten mit Namen + PDF", value=bk.details()).props("dense color=primary")   # 1.77

        async def eck_setzen(e) -> None:
            a.toast(await run.io_bound(bk.details_setzen, bool(e.value)), rueck=False)
        eck.on_value_change(eck_setzen)
    vorschau = ui.element("pre").classes("m-briefing")
    vorschau.set_visibility(False)

    async def zeigen() -> None:
        b = await run.io_bound(lambda: bk.erstellen(zp.laden(), a.heute))
        vorschau.clear()
        with vorschau:
            ui.html(f"<b>{_esc(b.betreff)}</b>\n\n{_esc(b.text)}", sanitize=False)
        vorschau.set_visibility(True)

    async def testen() -> None:
        art = weg.value if weg.value != "aus" else "mail"
        try:
            a.toast(await run.io_bound(lambda: bk.senden(zp.laden(), art=art, test=True)), rueck=False)
        except Exception as exc:               # noqa: BLE001
            a.toast(str(exc), fehler=True, rueck=False)
    async def pdf_zeigen() -> None:                 # 1.77: das Blatt, das angehängt wird
        from . import anreise_eckdaten as ae
        from .seiten import html_drucken
        from .standort_kern import aktiv

        e = await run.io_bound(lambda: ae.erstellen(zp.laden(), a.heute, 1))
        html_drucken(a, ae.html(e, f"Internat {aktiv().name}"), f"Anreisen_{a.heute:%Y-%m-%d}")

    with ui.element("div").classes("m-schalter"):
        knopf("Vorschau", zeigen, "", "visibility")
        knopf("Anhang ansehen", pdf_zeigen, "", "picture_as_pdf",
              titel="Das Blatt mit Anreisen und Reinigung, das als PDF angehängt wird – zum Ansehen oder Drucken")
        knopf("Jetzt testen", testen, "", "send", titel="Schickt das Briefing sofort (zählt nicht als heutiges)")
        st = bk.status()
        if st:
            ui.label(f"Zuletzt {st['datum'][8:10]}.{st['datum'][5:7]}. {st.get('zeit', '')} – "
                     + ("geschickt" if st.get("ok") else f"nicht geschickt: {st.get('fehler', '')}")).classes("m-zweite")


def _esc(t: str) -> str:
    import html

    return html.escape(t)


def _allgemein(a) -> None:
    d = a.daten
    with a.inhalt:
        with ui.element("div").classes("m-zwei"):
            _darstellung(a)
            with ui.element("section").classes("m-block"):          # 0.76: Zuordnungstabelle fürs Bestandsmodell
                from . import bestand_kern as bk
                from . import bestand_ui

                ui.label("Maßnahmearten (Bestandsmodell)").classes("m-btitel")
                ui.label(f"{len(bk.tabelle())} Einträge: Kursmuster → Maßnahmeart, Gruppe und Solldauer. Grundlage für "
                         "Verbleib und Übergänge der Maßnahmen-Prognose.").classes("m-ptext")
                knopf("Maßnahmearten zuordnen …", lambda: bestand_ui.zuordnung_panel(a), "", "rule")
            with ui.element("section").classes("m-block"):
                ui.label("Zimmerplanung").classes("m-btitel")
                for k, (text, _s, _mi, _ma) in ZAHLEN.items():
                    _zahlfeld(a, text, d["zahlen"][k], lambda w, k=k: a.aendern(zahl_setzen, k, w))
                with ui.element("div").classes("m-einst"):
                    ui.label(sk.EINSTELLUNGEN["reinigung_anreisetag"][0]).classes("m-ptext")
                    ui.switch(value=d["bool"]["reinigung_anreisetag"], on_change=lambda e: a.aendern(
                        sk.einstellung_setzen, "reinigung_anreisetag", e.value)).props("dense color=primary")
            with ui.element("section").classes("m-block"):
                ui.label("Erinnerungen").classes("m-btitel")
                for k, text in ERINNERUNG.items():
                    _zahlfeld(a, text, d["termine"][k], lambda w, k=k: a.aendern(termin_setzen, k, w))
                _windows(a)
                ui.label("Engpass-Grenzen (Auswertung, Heute)").classes("m-btitel").style("margin-top:14px")
                felder = {}
                with ui.element("div").classes("m-kap"):
                    ui.label("")
                    ui.label("knapp unter").classes("m-zweite")
                    ui.label("kritisch unter").classes("m-zweite")
                    for art, (k_, kr) in d["grenzen"].items():
                        ui.label(eintragen.ENGPASS_NAMEN[art]).classes("m-name")
                        felder[(art, 0)] = ui.number(value=k_, min=0, step=1, format="%d").classes("m-feld").props("dense outlined dark")
                        felder[(art, 1)] = ui.number(value=kr, min=0, step=1, format="%d").classes("m-feld").props("dense outlined dark")
                knopf("Grenzen speichern", lambda: a.aendern(grenzen_setzen, {
                    art: (int(felder[(art, 0)].value or 0), int(felder[(art, 1)].value or 0)) for art in d["grenzen"]}), "", "check")
            with ui.element("section").classes("m-block"):
                ui.label("KI für freie Fragen (Assistenz)").classes("m-btitel")
                ui.label("Zahlen kommen immer aus den Daten. Eine KI beantwortet nur, was die Datenantworten nicht "
                         "verstehen. Der Schlüssel liegt sicher in der Windows-Anmeldeinformationsverwaltung.").classes("m-ptext")
                ki = d["ki"]
                backend = ui.select({"aus": "aus (nur Datenantworten, offline)", "claude": "Claude (Anthropic)",
                                     "lokal": "lokales Modell (z. B. Ollama)"}, value=ki.get("backend", "aus"), label="KI").classes(
                    "m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
                from belegung.assistent import llm

                modell = ui.input("Claude-Modell", value=ki.get("claude_modell", llm.CLAUDE_STANDARDMODELL)).classes("m-feld").props(
                    "dense outlined dark")
                effort = ui.select({"low": "schnell", "medium": "ausgewogen", "high": "gründlich"}, value=ki.get("claude_effort", "medium"),
                                   label="Denktiefe").classes("m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
                schl = ui.input("API-Schlüssel (leer = unverändert)", password=True).classes("m-feld").props("dense outlined dark")
                url = ui.input("Lokales Modell: Adresse", value=ki.get("lokal_url", "http://localhost:11434/v1")).classes(
                    "m-feld").props("dense outlined dark")
                lmod = ui.input("Lokales Modell: Name", value=ki.get("lokal_modell", "qwen2.5:7b-instruct")).classes("m-feld").props(
                    "dense outlined dark")
                with ui.element("div").classes("m-paktionen"):
                    knopf("KI-Einstellungen speichern", lambda: a.aendern(ki_setzen, backend.value, modell.value or llm.CLAUDE_STANDARDMODELL,
                                                                          effort.value, url.value or "", lmod.value or "",
                                                                          schl.value or None), "", "check")
                    knopf("Verbindung testen", lambda: _ki_testen(a), "leise", "bolt")
                # 1.61: Mails mit dem lokalen Modell erkennen – standardmäßig aus, nur lokal (keine Mail verlässt den PC)
                ui.label("Mails mit KI erkennen").classes("m-abschnitt")
                ui.label("Statt nur fester Regeln liest das lokale Modell die Mail und füllt Art, Person, Zeitraum und "
                         "Maßnahme aus. Das Programm prüft jede Angabe (Datum plausibel, Maßnahme bekannt) und zeigt "
                         "Abweichungen zu den Regeln an. Übernommen wird nie automatisch. Nur mit „lokales Modell“ – "
                         "Einschalten erst nach Freigabe durch die Geschäftsführung.").classes("m-ptext")
                sw_mail = ui.switch("Mails mit lokaler KI erkennen", value=d.get("ki_mail", False)).props("dense")

                still = {"an": False}                   # Zurücksetzen des Schalters löst keine zweite Änderung aus

                async def mail_ki(ev):
                    from . import ki_erkennung

                    if still["an"]:
                        still["an"] = False
                        return
                    if ev.value and backend.value != "lokal":
                        still["an"] = True
                        sw_mail.value = False
                        a.toast("Erst oben „lokales Modell“ wählen und speichern – Mails gehen nicht in die Cloud.",
                                fehler=True)
                        return
                    await a.aendern(ki_erkennung.setzen, bool(ev.value))
                sw_mail.on_value_change(mail_ki)
            from . import meldungen_archiv_ui           # 4.14: Meldungen archivieren (Zeiträume)

            meldungen_archiv_ui.einstellungen_block(a)
            from . import ki_einstellungen_ui           # 4.13: KI-Meldungen (lokale KI, nur Vorschläge)

            ki_einstellungen_ui.block(a, d.get("ki_meldungen"))
            from . import tierzimmer_ui                 # 4.20: Tierzimmer-Unterlagen (Vorlage, Mapping, E-Mails)

            tierzimmer_ui.einstellungen_block(a, d.get("tierzimmer"))


# ---- Stammdaten -------------------------------------------------------------------------

FELDER = {"betten": "Betten", "flur": "Flur", "nur_maenner": "Bad über den Flur (nur Männer)", "tiere": "Tier-Zimmer",
          "gaeste": "Gästezimmer", "aktiv": "gehört zum Internat", "notiz": "Hinweis", "renoviert": "Renoviert (Datum/„ja“)",
          "boden": "Boden"}


def stammdaten_setzen(zid: str, werte: dict) -> str:
    from .benutzer_kern import admin_pruefen

    admin_pruefen("Stammdaten ändern")                  # 1.61

    def aktion():
        st = zp.laden()
        for z in st.zimmer:
            if z.id == zid:
                for k, v in werte.items():
                    setattr(z, k, v)
        zp.stammdaten_speichern(st.zimmer, st.plan)
    _schritt(f"Stammdaten {zkurz(zid)}", aktion, [zp.STAMM_DATEI])
    return f"Zimmer {zkurz(zid)} gespeichert"


def _stammdaten(a) -> None:
    sp = "80px minmax(110px, .8fr) 60px 70px minmax(160px, 1.2fr) minmax(120px, 1fr) 70px"
    with a.inhalt:
        with ui.element("div").classes("m-zeile-flex").style("padding: 14px 20px 4px"):
            ui.label("Eigenschaften der Zimmer – gelten für die Zuteil-Regeln. Klick auf ein Zimmer zum Ändern.").classes(
                "m-ptext")
            knopf("Zimmer hinzufügen …", lambda: zimmer_neu_panel(a), "primaer", "add").style("margin-left:auto")
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Zimmer", "Lage", "Betten", "Flur", "Merkmale", "Hinweis", ""):
                ui.label(t)
        for z in a.daten["zimmer"]:
            merk = ", ".join(t for k, t in (("tiere", "Tier"), ("nur_maenner", "Bad über Flur"), ("gaeste", "Gäste")) if getattr(z, k))
            r = ui.element("div").classes("m-raster m-zeile m-klick" + ("" if z.aktiv else " fertig")).style(f"grid-template-columns:{sp}")
            with r:
                ui.label(z.kurz).classes("m-name")
                ui.label(zp.flur_text(z)).classes("m-zweite")
                ui.label(str(z.betten)).classes("m-mono")
                ui.label(z.flur or "–").classes("m-zweite")
                ui.label(merk or "–").classes("m-zweite")
                attr(ui.label(z.notiz).classes("m-zweite"), title=z.notiz)
                ui.label("" if z.aktiv else "inaktiv").classes("m-zweite")
            r.on("click", lambda z=z: _stamm_panel(a, z))


def _stamm_panel(a, z) -> None:
    def bauen():
        betten = ui.number("Betten", value=z.betten, min=1, max=4, step=1, format="%d").classes("m-feld").props("dense outlined dark")
        flur = ui.input("Flur", value=z.flur).classes("m-feld").props("dense outlined dark")
        schalter = {k: ui.switch(FELDER[k], value=getattr(z, k)).props("dense color=primary")
                    for k in ("aktiv", "tiere", "nur_maenner", "gaeste")}
        notiz = ui.input("Hinweis", value=z.notiz).classes("m-feld").props("dense outlined dark")
        reno = ui.input(FELDER["renoviert"], value=z.renoviert).classes("m-feld").props("dense outlined dark")
        boden = ui.input("Boden", value=z.boden).classes("m-feld").props("dense outlined dark")

        async def speichern():
            werte = {"betten": int(betten.value or 1), "flur": flur.value or "", "notiz": notiz.value or "",
                     "renoviert": reno.value or "", "boden": boden.value or "", **{k: bool(s.value) for k, s in schalter.items()}}
            if await a.aendern(stammdaten_setzen, z.id, werte):
                a.panel_zu()

        from . import zimmer_zusatz_kern as zz

        eigen = zz.ist_zusatz(z.id)

        async def entfernen():
            if await a.aendern(zz.entfernen_schritt, z.id):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            if eigen or z.aktiv:
                knopf("Zimmer löschen" if eigen else "Zimmer entfernen", entfernen, "leise", "delete",
                      "Selbst angelegtes Zimmer löschen (nur ohne Planung)" if eigen else
                      "Aus dem Gebäudeplan: wird auf „gehört nicht zum Internat“ gesetzt – zurückholen über den Schalter oben")
            knopf("Abbrechen", a.panel_zu, "leise")
        if eigen:
            ui.label("Selbst angelegt – steht nicht im Gebäudeplan.").classes("m-zweite")

    a.panel(f"Stammdaten · {z.kurz}", bauen)


# ---- Sicherung & Verlauf ----------------------------------------------------------------

def _ueber() -> None:
    """1.50: Über INNternat – Logo, Version und wer das Programm erstellt hat."""
    from . import __version__, impressum
    from .ansicht_navigation import _logo

    with ui.element("section").classes("m-block m-ueber"):
        with ui.element("div").style("display:flex;gap:18px;align-items:center;flex-wrap:wrap"):
            if logo := _logo():
                ui.html(f'<img src="{logo}" alt="INNternat" style="height:84px;width:auto">')
            with ui.element("div"):
                ui.label("INNternat").classes("m-btitel").style("font-size:1.35em")
                ui.label(f"Version {__version__}").classes("m-zweite")
                ui.label(impressum.zeile()).classes("m-ptext").style("font-weight:600")
                ui.label(f"© {impressum.JAHR} {impressum.AUTOR}").classes("m-zweite")


def _sicherung(a) -> None:
    with a.inhalt:
        _ueber()
        with ui.element("div").classes("m-zwei"):
            with ui.element("section").classes("m-block"):
                ui.label("Datensicherung").classes("m-btitel")
                ui.label("Beim ersten Start des Tages sichert INNternat die Arbeitsdaten jedes Standorts automatisch (im "
                         "Netzwerk genau ein PC). Hier sichern Sie zusätzlich von Hand oder stellen einen Stand wieder her "
                         "(der aktuelle Stand wird vorher gesichert).").classes("m-ptext")
                from . import netz_kern, seite_netz

                ui.label(f"Datenordner: {netz_kern.basis()}").classes("m-zweite").style("word-break: break-all")
                ui.label(f"Persönliche Einstellungen dieses PCs: {netz_kern.lokal_ordner()}").classes("m-zweite").style(
                    "word-break: break-all")

                async def uebernehmen():
                    if await seite_netz.uebernahme_dialog(a):
                        seite_netz.neustart_hinweis()

                async def sichern():
                    s = await run.io_bound(datensicherung.sichern, "manuell (neue Oberfläche)")
                    await a.laden()
                    a.toast(f"Gesichert: {s.text}" if s else "Nichts zu sichern.", rueck=False)

                with ui.element("div").classes("m-zeile").style("gap: 8px; flex-wrap: wrap"):
                    knopf("Jetzt sichern", sichern, "primaer", "backup")
                    knopf("Daten aus bisherigem Ordner übernehmen …", uebernehmen, "", "drive_file_move",
                          "Einmalig beim Umzug in einen neuen (z. B. Netzwerk-)Ordner – nur in einen leeren Datenordner")
                from . import zweitsicherung_ui

                zweitsicherung_ui.block(a)                       # 4.29
                ui.label("Tägliche Sicherungen").classes("m-abschnitt")
                for s in a.daten["sicherungen"][:20]:
                    with ui.element("div").classes("m-notiz"):
                        ui.label(s.text).classes("m-ptext").style("color:var(--text)")
                        ui.label(str(s.pfad.name)).classes("m-zweite")
                        knopf("", lambda s=s: _wieder(a, s), "leise", "restore", "Diesen Stand wiederherstellen")
            with ui.element("section").classes("m-block"):
                ui.label("Verlauf – wer hat wann was geändert").classes("m-btitel")
                if not a.daten["verlauf"]:
                    ui.label("Noch keine Änderungen.").classes("m-ptext")
                for e in a.daten["verlauf"]:
                    zeit = e.get("zeit", "")
                    try:
                        zeit = f"{datetime.fromisoformat(zeit):%d.%m. %H:%M}"
                    except (TypeError, ValueError):
                        pass
                    with ui.element("div").classes("m-liste-zeile"):
                        ui.label(zeit).classes("m-zweite").style("width:84px")
                        attr(ui.label(f"{e.get('aktion', '')}: {e.get('name', '')}"
                                      + (f" · {zkurz(str(e.get('alt', '')))} → {zkurz(str(e.get('neu', '')))}"
                                         if e.get("alt") or e.get("neu") else "")).classes("m-name"), title=e.get("quelle", ""))
                        ui.label(e.get("wer", "")).classes("m-zweite")


def _wieder(a, s) -> None:
    def bauen():
        ui.label(f"Stand vom {s.text} wiederherstellen? Der aktuelle Stand wird vorher gesichert – Sie können also "
                 "zurück.").classes("m-ptext")

        async def los():
            from .benutzer_kern import admin_pruefen

            try:
                admin_pruefen("Eine Sicherung zurückspielen")       # 1.61
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            n = await run.io_bound(datensicherung.wiederherstellen, s)
            a.panel_zu()
            await a.laden()
            a.toast("Wiederhergestellt" + (f" – vorher gesichert: {n.text}" if n else ""), rueck=False)

        with ui.element("div").classes("m-paktionen"):
            knopf("Wiederherstellen", los, "primaer", "restore")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Wiederherstellen", bauen)


def ki_testen() -> str:
    """Eine kurze Frage an die eingestellte KI – wie „Verbindung testen“ im bisherigen Programm."""
    from datetime import date

    from belegung.assistent.llm import Einstellungen, backend_erstellen

    from . import auswertung_kern as ak

    ds, fehler = ak.datenstand()
    if ds is None:
        raise ValueError(fehler or "Erst Daten laden.")
    backend = backend_erstellen(Einstellungen.aus_dict(speicher.einstellungen().get("ki", {})))
    if backend is None:
        raise ValueError("Die KI ist ausgeschaltet – oben „Claude“ oder „lokales Modell“ wählen und speichern.")
    return backend.antworte("Wie hoch ist die Belegung insgesamt heute? Antworte in einem Satz.", [], ds, date.today())


async def _ki_testen(a) -> None:
    a.toast("Teste die Verbindung …", rueck=False)
    try:
        text = await run.io_bound(ki_testen)
    except Exception as exc:                  # noqa: BLE001
        a.toast(f"Test fehlgeschlagen: {exc}", fehler=True)
        return
    a.toast(f"Verbindung klappt: {text[:160]}", rueck=False)


def _darstellung(a) -> None:
    """Darstellung (1.35): es gibt nur noch das Menüband – alles Weitere steht in Datei → Optionen."""
    from . import optionen_ui

    with ui.element("section").classes("m-block m-breit"):
        ui.label("Darstellung").classes("m-btitel")
        ui.label("Menü").classes("m-ptext")
        from . import seitenmenue_ui

        seitenmenue_ui.wahl(a)                                    # 5.1
        ui.label("Hell, gedämpft oder dunkel, Farben, Schrift, Zoom, Symbole und Diagramme – je PC, wirkt sofort.").classes(
            "m-ptext")
        with ui.element("div").classes("m-paktionen"):
            knopf("Optionen … (Farben, Zoom, Schrift, Symbole, Diagramme)", lambda: optionen_ui.oeffnen(a), "",
                  "settings_suggest")


def zimmer_neu_panel(a) -> None:
    """Zimmer anlegen, das im Gebäudeplan fehlt (0.53). Merkmale danach wie gewohnt in den Stammdaten."""
    from belegung import zimmerplan as zp

    from . import zimmer_zusatz_kern as zz

    st = a.stand
    haeuser = sorted({z.haus for z in st.zimmer}, key=zp._haus_sort) if st else []
    w = {"haus": haeuser[0] if haeuser else "", "nr": "", "etage": "", "betten": 1}

    def bauen():
        ui.label("Für Zimmer, die im Gebäudeplan fehlen. Kennung wie im Gebäudeplan, damit Buchungen später passen. "
                 "Flur, Tier, Gäste, Boden usw. danach in den Zimmer-Stammdaten.").classes("m-ptext")
        with ui.element("div").classes("m-kap").style("grid-template-columns: repeat(4, 1fr)"):
            ui.select(haeuser, value=w["haus"] or None, label="Haus", new_value_mode="add-unique",
                      on_change=lambda e: w.__setitem__("haus", e.value or "")).classes("m-feld").props(
                'dense outlined dark use-input popup-content-class="m-popup"')
            nr = ui.input("Zimmernummer", on_change=lambda e: (w.__setitem__("nr", e.value or ""),
                                                             etage.set_value(zz.etage_vorschlag(e.value or "")))).classes(
                "m-feld").props("dense outlined dark")
            etage = ui.input("Etage", on_change=lambda e: w.__setitem__("etage", e.value or "")).classes("m-feld").props(
                "dense outlined dark")
            ui.number("Betten", value=1, min=1, max=4, step=1, format="%d",
                      on_change=lambda e: w.__setitem__("betten", int(e.value or 1))).classes("m-feld").props("dense outlined dark")
        vorschau = ui.label("").classes("m-zweite")
        nr.on("update:model-value", lambda: vorschau.set_text(f"Kennung: {zz.zimmer_id(w['haus'], w['nr'])}" if w["nr"] else ""))
        nr.props(f'placeholder="z. B. {standort_beispiel()}"')

        async def anlegen():
            if await a.aendern(zz.hinzufuegen_schritt, w["haus"], w["etage"], w["nr"], w["betten"]):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Anlegen", anlegen, "primaer", "add")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Zimmer hinzufügen", bauen)


def standort_beispiel() -> str:
    from . import standort_kern

    b = standort_kern.aktiv().beispiel
    return b.split("-", 1)[-1] if "-" in b else b.split(" ", 1)[-1]
