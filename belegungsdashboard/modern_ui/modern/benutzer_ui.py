"""1.33: Anmelden, Konto, Benutzer verwalten. Logik in ``benutzer_kern``."""

from __future__ import annotations

from nicegui import run, ui

from . import benutzer_kern as bk
from .ui_bausteine import attr, knopf

FELD = "dense outlined dark"
STANDORT_NAMEN = {"GS": "Goslar", "BP": "Bad Pyrmont", "WE": "Weser-Ems"}


def _fehler(lbl, text: str) -> None:
    lbl.set_text(text)
    lbl.set_visibility(bool(text))


# ---- Beim Start ----------------------------------------------------------------------------------------------------

async def anmelden(windows_erlaubt: bool = True) -> bk.Konto | None:
    """Windows-Konto zugeordnet → sofort angemeldet; sonst Dialog (Anmeldename + Passwort), bis es klappt.
    Danach – falls verlangt – neues Passwort festlegen. None = Dialog abgebrochen (Seite neu geladen), niemand angemeldet."""
    from . import netz_kern

    k = await run.io_bound(bk.windows_konto) if windows_erlaubt else None
    if k is None:
        win = netz_kern.benutzer()
        with ui.dialog().props("persistent") as dlg, ui.element("div").classes("m-frage m-anmelden"):
            attr(dlg, role="dialog", aria_label="Anmelden")
            ui.label("Anmelden").classes("m-titel")
            ui.label("Bitte mit Ihrem INNternat-Konto anmelden. Ein Konto legt der Administrator an."
                     + (f" Soll die Anmeldung künftig automatisch über das Windows-Konto „{win}“ laufen, kann er es "
                        "Ihrem Konto zuordnen." if win else "")).classes("m-ptext")
            name = ui.input("Anmeldename").classes("m-feld w-full").props(FELD + " autofocus")
            pw = ui.input("Passwort", password=True, password_toggle_button=True).classes("m-feld w-full").props(FELD)
            fehler = ui.label("").classes("m-zweite m-warn").style("white-space:normal")
            fehler.set_visibility(False)

            async def los():
                try:
                    k_ = await run.io_bound(bk.anmelden, name.value or "", pw.value or "")
                except ValueError as exc:
                    _fehler(fehler, str(exc))
                    pw.set_value("")
                    return
                dlg.submit(k_)
            pw.on("keydown.enter", los)
            name.on("keydown.enter", lambda: pw.run_method("focus"))
            with ui.element("div").classes("m-paktionen"):
                knopf("Anmelden", los, "primaer", "login")
        dlg.open()
        k = await dlg
        if k is None:                          # 5.2: Fenster neu geladen oder geschlossen – das ist keine Anmeldung
            return None
    k = await run.io_bound(bk.angemeldet, k)
    if k.muss_aendern:
        await passwort_dialog(pflicht=True)
    return bk.aktuell() or k


async def passwort_dialog(pflicht: bool = False) -> bool:
    k = bk.aktuell()
    with ui.dialog().props("persistent" if pflicht else "") as dlg, ui.element("div").classes("m-frage"):
        attr(dlg, role="dialog", aria_label="Passwort ändern")
        ui.label("Neues Passwort festlegen" if pflicht else "Passwort ändern").classes("m-titel")
        if pflicht:
            ui.label("Das Passwort hat der Administrator vergeben – bitte jetzt ein eigenes festlegen "
                     f"(mindestens {bk.MIN_LAENGE} Zeichen).").classes("m-ptext")
        alt = None
        if not pflicht and k and k.pw:
            alt = ui.input("Bisheriges Passwort", password=True).classes("m-feld w-full").props(FELD + " autofocus")
        neu = ui.input("Neues Passwort", password=True, password_toggle_button=True).classes("m-feld w-full").props(FELD)
        wdh = ui.input("Neues Passwort wiederholen", password=True).classes("m-feld w-full").props(FELD)
        fehler = ui.label("").classes("m-zweite m-warn").style("white-space:normal")
        fehler.set_visibility(False)

        async def los():
            try:
                await run.io_bound(bk.passwort_aendern, alt.value if alt else "", neu.value or "", wdh.value or "")
            except ValueError as exc:
                _fehler(fehler, str(exc))
                return
            dlg.submit(True)
        wdh.on("keydown.enter", los)
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", los, "primaer", "key")
            if not pflicht:
                knopf("Abbrechen", lambda: dlg.submit(False), "leise")
    dlg.open()
    return bool(await dlg)


def _optionen(a) -> None:
    """1.39: Optionen (Darstellung) stehen im Konto – „Datei → Optionen“ gibt es nicht mehr."""
    from . import optionen_ui

    a.panel_zu()
    optionen_ui.oeffnen(a, "farben")


# ---- Konto (Datei → Konto, Statusleiste) -----------------------------------------------------------------------------

def konto_panel(a) -> None:
    k = bk.aktuell()

    async def verwalten():
        a.panel_zu()
        await a.oeffnen("einstellungen", "benutzer")

    def bauen():
        if k is None:
            ui.label("Es gibt noch keine Benutzerkonten – INNternat läuft ohne Anmeldung. Den ersten Administrator legen "
                     "Sie unter Verwaltung → Benutzer & Rechte an.").classes("m-ptext")
            _startseite(a)
            with ui.element("div").classes("m-paktionen"):
                knopf("Benutzer einrichten", verwalten, "primaer", "manage_accounts")
                knopf("Optionen", lambda: _optionen(a), "", "tune", "Darstellung, Farben, Diagramme")
                knopf("Schließen", a.panel_zu, "leise")
            return
        ui.label(k.name).classes("m-titel")
        ui.label(f"Anmeldename: {k.kennung}").classes("m-zweite")
        ui.label(f"Rolle: {bk.ROLLEN.get(k.rolle, k.rolle)}").classes("m-zweite")
        ui.label("Standorte: " + ", ".join(STANDORT_NAMEN[s] for s in k.erlaubt())).classes("m-zweite")
        ui.label(f"Windows-Konto: {k.windows}" if k.windows else "Anmeldung mit Passwort").classes("m-zweite")
        if not k.admin:                                # 1.75: was darf ich?
            from . import rechte_kern as rk

            r = rk.von_konto(k)
            ui.label("Sie dürfen: " + (", ".join(rk.NAMEN[x] for x in rk.KEYS if x in r) or "nur lesen")).classes(
                "m-zweite").style("white-space:normal")

        _startseite(a)

        async def pw():
            if await passwort_dialog():
                a.toast("Passwort geändert", rueck=False)
        with ui.element("div").classes("m-paktionen"):
            knopf("Passwort ändern", pw, "", "key")
            knopf("Abmelden", lambda: abmelden(a), "", "logout", "Abmelden – z. B. wenn jemand anderes an diesem PC weiterarbeitet")
            if k.admin:
                knopf("Benutzer verwalten", verwalten, "primaer", "manage_accounts")
            knopf("Optionen", lambda: _optionen(a), "", "tune", "Darstellung, Farben, Diagramme – für Sie persönlich")
            knopf("Schließen", a.panel_zu, "leise")

    a.panel("Konto", bauen)


def _startseite(a) -> None:
    """1.75: eigene Startansicht beim Programmstart (je Person bzw. je PC)."""
    start = ui.select(bk.STARTSEITEN, value=bk.startseite(), label="Startansicht beim Programmstart").classes(
        "m-feld w-full").props('dense outlined dark options-dense popup-content-class="m-popup"')

    async def setzen(e):
        try:
            a.toast(await run.io_bound(bk.startseite_setzen, e.value), rueck=False)
        except ValueError as exc:
            a.toast(str(exc), fehler=True, rueck=False)
    start.on_value_change(setzen)


def abmelden(a) -> None:
    from .oberflaeche import _START

    bk.abmelden()
    _START["manuell"] = True                   # nicht gleich wieder automatisch über Windows anmelden
    ui.navigate.reload()


# ---- Einstellungen → Benutzer --------------------------------------------------------------------------------------

def daten(a) -> None:
    a.daten = {"konten": bk.konten(), "eingerichtet": bk.eingerichtet(), "notfall": bk.notfall()}


async def _tun(a, fn, *args) -> bool:
    try:
        text = await run.io_bound(fn, *args)
    except ValueError as exc:
        a.toast(str(exc), fehler=True)
        return False
    a.toast(text, rueck=False)
    await a.laden()
    return True


def zeichnen(a) -> None:
    d = a.daten or {}
    with a.inhalt:
        if not d.get("eingerichtet") or d.get("notfall"):
            _erster_admin(a, d.get("notfall") and d.get("eingerichtet"))
            return
        if not bk.ist_admin():
            ui.label("Benutzer verwalten darf nur ein Administrator.").classes("m-ptext").style("padding:14px 20px")
            return
        sp = "minmax(140px,1.2fr) minmax(120px,1fr) 130px minmax(150px,1fr) minmax(130px,1fr) minmax(110px,.8fr) 120px"
        with ui.element("div").classes("m-zeile-flex").style("padding: 14px 20px 4px"):
            ui.label("Jede Person meldet sich mit ihrem Konto an und arbeitet nur an ihren Standorten. Klick auf eine "
                     "Zeile zum Ändern, Sperren oder für ein neues Startpasswort. Änderungen gelten sofort, auch wenn die "
                     "Person gerade angemeldet ist.").classes("m-ptext")
            knopf("Mehrere anlegen …", lambda: _mehrere(a), "", "group_add",
                  "Namen einfügen, zum Beispiel aus Excel").style("margin-left:auto")
            knopf("Neuer Benutzer …", lambda: _panel(a, None), "primaer", "person_add")
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Name", "Anmeldename", "Rolle", "Standorte", "Rechte", "Windows-Konto", "Zuletzt"):
                ui.label(t)
        for k in sorted(d.get("konten") or [], key=lambda k: (not k.admin, k.name.lower())):
            r = ui.element("div").classes("m-raster m-zeile m-klick" + ("" if k.aktiv else " fertig")).style(
                f"grid-template-columns:{sp}")
            with r:
                ui.label(k.name + ("" if k.aktiv else " (gesperrt)")).classes("m-name")
                ui.label(k.kennung).classes("m-zweite")
                ui.label(bk.ROLLEN.get(k.rolle, k.rolle)).classes("m-zweite")
                ui.label("alle" if k.admin else ", ".join(STANDORT_NAMEN[s] for s in k.erlaubt())).classes("m-zweite")
                ui.label(_rechte_text(k)).classes("m-zweite")
                ui.label(k.windows or "–").classes("m-zweite")
                ui.label(_zeit(k.zuletzt) + (" · Passwort neu" if k.muss_aendern else "")).classes("m-zweite")
            r.on("click", lambda k=k: _panel(a, k))


def _rechte_text(k: bk.Konto) -> str:
    """1.75: „alle“ · Name der Vorlage · „angepasst (7)“."""
    from . import rechte_kern as rk

    if k.admin:
        return "alle"
    if k.rolle == "leitung":                            # 5.0
        return "nur Kennzahlen"
    if k.rolle == "vorgesetzt":                         # 4.12, 5.2
        from . import standort_schutz

        return "Rolle" if standort_schutz.alle(k) else "Rolle, ohne Prognose"
    r = sorted(rk.von_konto(k))
    v = rk.passende_vorlage(r)
    return "Rolle" if v == rk.STANDARD else rk.VORLAGEN[v][0].split(" (")[0] if v else "mit Ausnahmen"


def _zeit(t: str) -> str:
    from datetime import datetime

    try:
        return f"{datetime.fromisoformat(t):%d.%m.%y %H:%M}"
    except (TypeError, ValueError):
        return "–"


def _erster_admin(a, notfall: bool) -> None:
    from . import netz_kern

    with ui.element("section").classes("m-block").style("max-width:560px; margin:14px 20px"):
        ui.label("Notfall: neuen Administrator anlegen" if notfall else "Ersten Administrator anlegen").classes("m-btitel")
        ui.label(("Im Datenordner liegt ADMIN_ZURUECKSETZEN.txt – deshalb darf hier ein Administrator angelegt werden. Die "
                  "Datei wird danach entfernt. " if notfall else
                  "Noch gibt es keine Benutzerkonten, INNternat läuft ohne Anmeldung. Sobald hier der erste Administrator "
                  "angelegt ist, meldet sich jede Person an; Mitarbeitende legen Sie danach hier an. ")
                 + "Passwörter werden nur verschlüsselt (als Hash) gespeichert.").classes("m-ptext")
        name = ui.input("Ihr Name (steht im Verlauf)").classes("m-feld w-full").props(FELD)
        kennung = ui.input("Anmeldename (z. B. Vorname.Nachname oder E-Mail)").classes("m-feld w-full").props(FELD)
        pw = ui.input("Passwort", password=True, password_toggle_button=True).classes("m-feld w-full").props(FELD)
        wdh = ui.input("Passwort wiederholen", password=True).classes("m-feld w-full").props(FELD)
        win = netz_kern.benutzer()
        auto = ui.checkbox(f"An diesem PC automatisch über mein Windows-Konto „{win}“ anmelden", value=bool(win))
        auto.set_visibility(bool(win))

        async def los():
            try:
                await run.io_bound(bk.ersten_admin_anlegen, kennung.value or "", name.value or "", pw.value or "",
                                   wdh.value or "", win if auto.value else "")
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            ui.navigate.reload()               # Name in der Statusleiste, Liste der Benutzer
        knopf("Administrator anlegen", los, "primaer", "admin_panel_settings")


def _panel(a, k: bk.Konto | None) -> None:
    neu = k is None

    def bauen():
        name = ui.input("Name (steht im Verlauf)", value=k.name if k else "").classes("m-feld w-full").props(FELD)
        kennung = ui.input("Anmeldename", value=k.kennung if k else "").classes("m-feld w-full").props(FELD)
        if not neu:
            kennung.props("readonly")
        rolle = ui.select(bk.ROLLEN, value=k.rolle if k else "mitarbeiter", label="Rolle").classes("m-feld w-full")
        rtext = ui.label(bk.ROLLEN_TEXT[rolle.value]).classes("m-zweite").style("white-space:normal")
        orte_titel = ui.label("Standorte – nur dort kann die Person etwas sehen und ändern").classes("m-abschnitt")
        haken = {s: ui.checkbox(n, value=bool(k and s in k.standorte)) for s, n in STANDORT_NAMEN.items()}
        orte_hinweis = ui.label("Prognose, Maßnahmen und Renovierung zeigen alle Standorte zusammen. Sie sind nur mit allen drei "
                                "Standorten sichtbar.").classes("m-zweite").style("white-space:normal")

        def rolle_gewechselt(_e=None):                 # 5.2: Strategisch und Unternehmensleitung: alle Standorte vorschlagen
            r = rolle.value
            rtext.set_text(bk.ROLLEN_TEXT[r])
            if r in ("vorgesetzt", "leitung") and not any(h.value for h in haken.values()):
                for h in haken.values():
                    h.set_value(True)
            for x in (orte_titel, *haken.values()):
                x.set_visibility(r != "admin")
            orte_hinweis.set_visibility(r == "vorgesetzt" and not all(h.value for h in haken.values()))
        rolle.on_value_change(rolle_gewechselt)
        for h in haken.values():
            h.on_value_change(rolle_gewechselt)
        rolle_gewechselt()
        ui.label("Automatisch anmelden über Windows (empfohlen)").classes("m-abschnitt")
        ui.label("Windows-Anmeldename der Person, so wie er beim Anmelden am PC steht (ohne Domäne). Dann braucht sie "
                 "in INNternat kein Passwort. Leer lassen, wenn sich mehrere Personen ein Windows-Konto teilen.") \
            .classes("m-ptext")
        windows = ui.input("Windows-Anmeldename", value=k.windows if k else "").classes("m-feld w-full").props(FELD)
        # 1.75: Rechte per Häkchen – eine Vorlage belegt sie vor, danach jedes einzeln änderbar
        from . import rechte_kern as rk

        rechte_box = ui.expansion("Ausnahmen – einzelne Rechte anders als in der Rolle").classes("w-full").props("dense")
        with rechte_box:
            ist = sorted(rk.von_konto(k)) if k and not k.admin else rk.vorlage(rk.STANDARD)
            vorlage = ui.select({n: t for n, (t, _r) in rk.VORLAGEN.items()
                                 if n not in ("leitung", "gr_vorgesetzt", "gr_admin") or n == rk.passende_vorlage(ist)}
                                | {"": "angepasst"},
                                value=rk.passende_vorlage(ist), label="Vorlage").classes("m-feld w-full").props(FELD)
            r_haken: dict = {}
            gruppe = None
            for r in rk.RECHTE:
                if r.gruppe != gruppe:
                    gruppe = r.gruppe
                    ui.label(gruppe).classes("m-zweite").style("margin-top:6px; font-weight:600")
                r_haken[r.key] = ui.checkbox(r.text, value=r.key in ist).props("dense")
                attr(r_haken[r.key], title=r.hilfe)
            ui.label("Heikle Stammdaten, Sicherungen und Benutzer bleiben immer beim Administrator. Die Rechte schützen "
                     "das Programm, nicht die Dateien im Netzwerkordner.").classes("m-zweite").style("white-space:normal")

        def vorlage_setzen(e):
            if e.value:
                for key, h in r_haken.items():
                    h.value = key in rk.vorlage(e.value)
        vorlage.on_value_change(vorlage_setzen)

        def haken_geaendert(_e=None):
            v = rk.passende_vorlage([key for key, h in r_haken.items() if h.value])
            v = v if v in vorlage.options else ""
            if vorlage.value != v:
                vorlage.set_value(v)
        for h in r_haken.values():
            h.on_value_change(haken_geaendert)
        rechte_box.bind_visibility_from(rolle, "value", backward=lambda v: v == "mitarbeiter")   # 4.12
        start = None
        aktiv = None
        if neu:
            ui.label("Startpasswort (muss beim ersten Anmelden geändert werden)").classes("m-abschnitt")
            start = ui.input("Startpasswort", value=bk.start_passwort()).classes("m-feld w-full").props(FELD)
            ui.label("Nur nötig ohne Windows-Konto. Bitte der Person persönlich geben, nicht per Mail.").classes("m-zweite")
        else:
            aktiv = ui.switch("Konto aktiv (aus = gesperrt)", value=k.aktiv).props("dense color=primary")

        def standorte():
            return [s for s, h in haken.items() if h.value]

        def rechte():
            return [key for key, h in r_haken.items() if h.value]

        async def speichern():
            if neu:
                ok = await _tun(a, bk.anlegen, kennung.value or "", name.value or "", rolle.value, standorte(),
                                windows.value or "", start.value or "", rechte())
            else:
                ok = await _tun(a, bk.bearbeiten, k.kennung, name.value or "", rolle.value, standorte(),
                                windows.value or "", aktiv.value, rechte())
            if ok:
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Anlegen" if neu else "Speichern", speichern, "primaer", "save")
            knopf("Abbrechen", a.panel_zu, "leise")
        if not neu:
            _sieht(k)
            ui.label("Passwort").classes("m-abschnitt")
            pw = ui.input("Neues Startpasswort", value=bk.start_passwort()).classes("m-feld w-full").props(FELD)

            async def zuruecksetzen():
                if await _tun(a, bk.passwort_zuruecksetzen, k.kennung, pw.value or ""):
                    a.panel_zu()

            async def weg():
                if await _tun(a, bk.loeschen, k.kennung):
                    a.panel_zu()
            with ui.element("div").classes("m-paktionen"):
                knopf("Startpasswort setzen", zuruecksetzen, "", "key", "Die Person muss es beim nächsten Anmelden ändern")
                knopf("Benutzer löschen", weg, "leise", "person_remove",
                      "Konto entfernen (im Verlauf bleibt der Name stehen). Sperren geht oben mit „Konto aktiv“.")

    a.panel("Neuer Benutzer" if neu else f"Benutzer · {k.name}", bauen)


def _sieht(k: bk.Konto) -> None:
    """5.2: Zur Kontrolle – das Menü, das diese Person bekommt (gespeicherter Stand)."""
    from . import seitenmenue as sm

    ui.label("Das sieht diese Person").classes("m-abschnitt")
    ui.label("Standorte: " + ", ".join(STANDORT_NAMEN[s] for s in k.erlaubt())).classes("m-zweite")
    for p in sm.menue(k):
        tabs = [t.text for t in p.tabs if t.text != p.text]
        ui.label(p.text + (": " + ", ".join(tabs) if tabs else "")).classes("m-zweite").style("white-space:normal")
    if ps := sm.programme(k):
        ui.label("Programme: " + ", ".join(p.text for p in ps)).classes("m-zweite")


BEISPIEL = "Muster, Kim; Goslar; Anwender; kmuster\nBeispiel, Alex; Bad Pyrmont\nProbe, Robin; alle; Strategisch"


def _mehrere(a) -> None:
    """5.2: Konten für viele Personen auf einmal – Liste einfügen, prüfen, anlegen, Startpasswörter ausgeben."""
    def bauen():
        ui.label("Eine Person je Zeile: Name; Standort; Rolle; Windows-Name. Du kannst die Spalten auch aus Excel kopieren. Ohne "
                 "Rolle wird es Anwender/in. Mit Windows-Name meldet sich die Person ohne Passwort an.").classes("m-ptext")
        feld = ui.textarea("Personen", placeholder=BEISPIEL).classes("m-feld w-full").props(FELD + " rows=8")
        ergebnis = ui.element("div").classes("w-full")

        async def pruefen():
            zeilen = await run.io_bound(bk.liste_lesen, feld.value or "")
            ergebnis.clear()
            with ergebnis:
                gut = [z for z in zeilen if not z.fehler]
                for z in zeilen:
                    with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:minmax(0,1.2fr) minmax(0,1.6fr)"):
                        ui.label(z.name or "–").classes("m-name")
                        ui.label(z.fehler or f"{z.kennung} · {bk.ROLLEN[z.rolle]} · "
                                 + ", ".join(STANDORT_NAMEN[s] for s in z.standorte)
                                 + (f" · Windows: {z.windows}" if z.windows else "")).classes(
                            "m-zweite" + (" m-warn" if z.fehler else "")).style("white-space:normal")
                if not zeilen:
                    ui.label("Noch keine Namen eingetragen.").classes("m-zweite")
                if len(gut) < len(zeilen):
                    ui.label(f"{len(zeilen) - len(gut)} Zeile(n) mit Fehler werden nicht angelegt.").classes("m-zweite m-warn")
                if gut:
                    with ui.element("div").classes("m-paktionen"):
                        knopf(f"{len(gut)} Konten anlegen", lambda: anlegen(gut), "primaer", "group_add")

        async def anlegen(gut):
            try:
                fertig = await run.io_bound(bk.liste_anlegen, gut)
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                await a.laden()
                return
            await a.laden()
            _passwoerter(a, fertig)

        with ui.element("div").classes("m-paktionen"):
            knopf("Prüfen", pruefen, "", "fact_check")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Mehrere Benutzer anlegen", bauen, breit=True)


def _passwoerter(a, zeilen: list[bk.Zeile]) -> None:
    text = "\n".join(["Name\tAnmeldename\tStartpasswort", *(f"{z.name}\t{z.kennung}\t{z.passwort}" for z in zeilen)])

    def bauen():
        ui.label("Die Startpasswörter stehen nur jetzt hier, gespeichert sind sie nicht. Bitte jeder Person ihr Passwort "
                 "persönlich geben. Beim ersten Anmelden legt sie ein eigenes fest.").classes("m-ptext")
        for z in zeilen:
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1fr 1.1fr 170px"):
                ui.label(z.name).classes("m-name")
                ui.label(z.kennung).classes("m-zweite")
                ui.label(z.passwort).classes("m-mono")

        def kopieren():
            ui.clipboard.write(text)
            a.toast("Kopiert – zum Beispiel in Excel einfügen", rueck=False)
        with ui.element("div").classes("m-paktionen"):
            knopf("Liste kopieren", kopieren, "primaer", "content_copy")
            knopf("Fertig", a.panel_zu, "leise")
    a.panel(f"{len(zeilen)} Konten angelegt", bauen, breit=True)
