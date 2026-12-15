"""Seite „Zimmer“: Ansichten Zeitstrahl und Liste. Klick auf ein Zimmer (oder eine Belegung) öffnet rechts die
Zimmerkarte mit Bewohnern, Mängeln, Hinweis, Notizen und Umzug."""

from __future__ import annotations

from datetime import date, timedelta

from nicegui import run, ui

from . import seiten, zimmer_kern as zk
from .ui_bausteine import attr, badge, kennzahlen, knopf, leer, segmente
from .standort_kern import kurz as zkurz

ANSICHTEN = {"uebersicht": "Zimmerübersicht", "karten": "Karten", "zeitstrahl": "Belegungsplan", "liste": "Zimmerliste",
             "maengel": "Defekte Zimmer", "qr": "QR-Meldungen", "aenderungen": "Änderungsverlauf"}   # 1.39: eindeutige Namen
DARSTELLUNG = {"uebersicht": "Raster", "karten": "Karten"}      # 1.39: zwei Darstellungen derselben Übersicht
# 0.41: „Renovierung“ ist nach Steuerung → Renovierung umgezogen (strategisch, selten genutzt).


def _ansicht(a) -> str:
    v = a.ansicht_von("zimmer", "uebersicht")
    return v if v in ANSICHTEN else "uebersicht"


def daten(a) -> None:
    ansicht = _ansicht(a)
    if ansicht == "uebersicht":
        hs = zk.uebersicht(a.stand, a.zu_tag)
        if a.zl_haus and a.zl_haus in hs:              # 1.82: Hauswahl wie im Belegungsplan (leer = alle Häuser)
            hs = {a.zl_haus: hs[a.zl_haus]}
        a.daten = {"haeuser": hs, "np": None}
        return
    if ansicht == "maengel":
        a.daten = zk.maengel_liste(a.stand, a.heute)
        from . import qr_ui

        qr_ui.daten(a)                     # 1.28: Meldungen per QR-Code
        return
    if ansicht == "qr":                    # 1.31: Meldungen per QR-Code als eigener Unterpunkt
        from . import qr_ui

        qr_ui.ansicht_daten(a)
        return
    if ansicht == "aenderungen":
        from . import aenderungen_kern as ak

        if getattr(a, "ae_von", None) is None:
            a.ae_von, a.ae_bis = ak.zeitraum("7", a.heute)
        a.daten = ak.liste(a.ae_von, a.ae_bis, getattr(a, "ae_art", "alle"))
        return
    if ansicht == "zeitstrahl":
        seiten.zs_daten(a)
        return
    f = zk.filter_bauen(a.zl_haus, a.zl_status, a.zl_schnell, a.zl_text, a.zl_mehr)
    tag = a.zu_tag
    a.daten = {"n": zk.zaehler(a.stand, a.zl_haus, tag, bool(a.zl_mehr.get("alle"))),
               "kpi": zk.kennzahl_text(zk._sortiert(a.stand, f, tag))}
    if ansicht == "karten":
        a.daten["haeuser"], a.daten["hinweis"] = zk.karten(a.stand, f, tag)
    else:
        a.daten["zeilen"] = zk.liste(a.stand, f, tag)


def zeichnen(a) -> None:
    ansicht = _ansicht(a)
    with a.werkzeuge:
        if ansicht in DARSTELLUNG:                     # 1.39: Raster | Karten in der Registerkarte „Zimmer“
            segmente(DARSTELLUNG, ansicht, lambda v: a.oeffnen("zimmer", ansicht=v))
    if ansicht == "uebersicht":
        _uebersicht(a)
    elif ansicht == "maengel":
        _maengel(a)
    elif ansicht == "qr":
        from . import qr_ui

        qr_ui.ansicht_zeichnen(a)
    elif ansicht == "aenderungen":
        _aenderungen(a)
    elif ansicht == "zeitstrahl":
        seiten.zs_zeichnen(a)
        _klickbar(a)
    elif ansicht == "karten":
        _karten(a)
    else:
        _liste(a)


def _aenderungen(a) -> None:
    """Was wurde im Zeitraum geändert – Zuteilungen, Umzüge, Auszüge, Mängel – mit Excel-Export."""
    from . import aenderungen_kern as ak

    zs: list[ak.Aenderung] = a.daten

    def zeitraum(vorgabe):
        von, bis = ak.zeitraum(vorgabe, a.heute)
        return a.setzen(ae_von=von, ae_bis=bis, nur_seite=True)

    def tag(feld, wert):
        try:
            d = date.fromisoformat(wert or "")
        except ValueError:
            return None
        return a.setzen(nur_seite=True, **{feld: d})

    with a.leiste:
        segmente(ak.ARTEN, getattr(a, "ae_art", "alle"), lambda v: a.setzen(ae_art=v, nur_seite=True), sofort=True)
        with ui.element("div").classes("m-ae-zeit"):
            for k, t in (("woche", "Diese Woche"), ("vorwoche", "Letzte Woche"), ("7", "7 Tage"), ("30", "30 Tage")):
                knopf(t, lambda k=k: zeitraum(k), "leise" if (a.ae_von, a.ae_bis) != ak.zeitraum(k, a.heute) else "")
            von = ui.input("von", value=a.ae_von.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            von.on_value_change(lambda e: tag("ae_von", e.value))
            bis = ui.input("bis", value=a.ae_bis.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            bis.on_value_change(lambda e: tag("ae_bis", e.value))
        a.status_info = f"{len(zs)} Änderung{'en' if len(zs) != 1 else ''} vom {a.ae_von:%d.%m.%Y} bis {a.ae_bis:%d.%m.%Y}"

        async def export():
            try:
                text, pfad = await run.io_bound(ak.excel_speichern, a.ae_von, a.ae_bis, getattr(a, "ae_art", "alle"))
            except Exception as exc:             # noqa: BLE001
                a.toast(f"Nicht gespeichert: {exc}", fehler=True)
                return
            a.toast(text if seiten._datei_oeffnen(str(pfad)) else f"{text}: {pfad}", rueck=False)
        with knopf("", None, "leise m-kz-mehr", "more_horiz", "Mehr: Excel"):
            with ui.menu().props('dark class="m-menue"'):
                ui.menu_item("Änderungen als Excel", export)
    sp = "140px 112px minmax(150px, 1fr) minmax(180px, 1.4fr) minmax(130px, 1fr) 100px 100px"
    with a.inhalt:
        if not zs:
            leer("Keine Änderungen in diesem Zeitraum.")
            return
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Zeitpunkt", "Art", "Aktion", "Person / Mangel", "Zimmer", "Ab", "Wer"):
                ui.label(t)
        for x in zs:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                ui.label(f"{x.zeit:%d.%m.%Y %H:%M}").classes("m-mono")
                ui.label(ak.ARTEN.get(x.art, "Sonstiges")).classes("m-zweite")
                attr(ui.label(x.aktion).classes("m-ptext"), title=x.quelle)
                ui.label(x.name).classes("m-name")
                z = ui.label(x.zimmer).classes("m-mono" + (" m-link" if x.neu or x.alt else ""))
                ziel = x.neu or x.alt
                if ziel:
                    zid = next((zz.id for zz in a.stand.zimmer if zkurz(zz.id) == ziel), None)
                    if zid:
                        z.on("click", lambda zid=zid: karte_oeffnen(a, zid))
                ui.label(f"{x.ab:%d.%m.%Y}" if x.ab else "").classes("m-mono")
                ui.label(x.wer).classes("m-zweite")


_ZIEL_WEG = "document.querySelectorAll('.m-zs-zeile.ziel').forEach(x => x.classList.remove('ziel'))"


def _klickbar(a) -> None:
    """Klick auf Zimmer oder Belegung im Zeitstrahl öffnet die Zimmerkarte. Geplante Personen lassen sich per Ziehen
    in eine andere Zimmerzeile verschieben (Prüfung und Bestätigung wie im Hauptprogramm)."""
    for el in a.inhalt.default_slot.children:
        el.on("click", lambda e: karte_oeffnen(a, e.args) if e.args else None,
              js_handler="(e) => { const t = e.target.closest('[data-z]'); emit(t ? t.dataset.z : null); }")
        el.on("dragstart", js_handler="(e) => { const b = e.target.closest('[data-p]'); if (!b) return; "
              "e.dataTransfer.setData('text/plain', b.dataset.p + '|' + b.dataset.z); e.dataTransfer.effectAllowed = 'move'; "
              "document.body.classList.add('m-zieht'); }")
        el.on("dragover", js_handler="(e) => { if (!document.body.classList.contains('m-zieht')) return; "
              "const z = e.target.closest('[data-zd]'); if (!z) return; e.preventDefault(); "
              f"if (!z.classList.contains('ziel')) {{ {_ZIEL_WEG}; z.classList.add('ziel'); }} }}")
        el.on("dragend", js_handler=f"(e) => {{ document.body.classList.remove('m-zieht'); {_ZIEL_WEG}; }}")
        el.on("drop", lambda e: _gezogen(a, e.args), js_handler="(e) => { const z = e.target.closest('[data-zd]'); "
              "const d = (e.dataTransfer.getData('text/plain') || '').split('|'); e.preventDefault(); "
              f"document.body.classList.remove('m-zieht'); {_ZIEL_WEG}; "
              "if (z && d[0] && d[1] !== z.dataset.zd) emit({p: d[0], z: z.dataset.zd}); }")


async def _gezogen(a, args) -> None:
    if not isinstance(args, dict) or not args.get("p") or not args.get("z"):
        return
    w = await run.io_bound(zk.wechsel_pruefen, args["p"], args["z"])
    if w.fehler:
        a.toast(f"Zimmerwechsel nicht möglich: {w.fehler}", fehler=True, rueck=False)
        return

    def bauen():
        ui.label(f"{w.name} ({w.zeitraum})").classes("m-name")
        with ui.element("div").classes("m-wechsel"):
            ui.label(w.vorher).classes("m-pille neutral")
            ui.icon("arrow_forward")
            ui.label(w.nach_kurz).classes("m-pille ok")
        ui.label(f"{w.vorher} wird dafür frei.").classes("m-ptext")
        if w.war_fest:
            ui.label("Die Planung war „fest“ – im neuen Zimmer gilt sie wieder als geplant.").classes("m-ptext")
        if w.hinweis:
            ui.label(f"Achtung – Ausnahme: {w.hinweis}").classes("m-ptext").style("color:var(--orange)")
        if w.partner:
            ui.label(f"DZ-Partner laut Liste: {', '.join(n for _, n in w.partner)}."
                     + ("" if w.partner_passt else " Für beide ist dort kein Platz.")).classes("m-ptext")
        ui.label("Danach im Belegungssystem umbuchen (steht unter Anreisen → RIOS-Daten).").classes("m-zweite")

        async def los(mit: bool):
            if await a.aendern(zk.wechseln, w.person, w.nach, mit):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            if w.partner and w.partner_passt:
                knopf("Beide wechseln", lambda: los(True), "primaer", "check")
                knopf(f"Nur {w.name.split(',')[0]}", lambda: los(False), "", "person")
            else:
                knopf("Zimmer wechseln", lambda: los(False), "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Zimmer wechseln", bauen)


ZL_SYMBOL = {"frei": ("checkmark_circle", "gruen"), "geplant": ("calendar_clock", "blau"), "belegt": ("person", "blau"),
             "nicht_nutzbar": ("prohibited", "rot")}


def _haeuser(a) -> list[str]:
    """1.61: Häuser des aktiven Standorts aus dem Gebäudeplan (vorher fest die Goslarer Häuser)."""
    from .seiten_kern import haeuser

    return haeuser(a.stand) if a.stand is not None else []


TAG_SPRUENGE = ((7, "in 1 Woche"), (14, "in 2 Wochen"), (28, "in 4 Wochen"))


def _haus_tag_band(a) -> None:
    """1.82: Haus und Stichtag wie im Belegungsplan – Haus als großer Knopf (mit „Alle Häuser“), daneben ‹ ›, Heute,
    Datum aus dem Kalender und Sprünge 1/2/4 Wochen ab heute."""
    from . import band_ui as bu
    from .seiten import _DE_LOCALE

    haeuser = {"": "Alle Häuser", **{h: f"Haus {h}" for h in _haeuser(a)}}
    with bu.gruppe("Haus"):
        with bu.gross(haeuser.get(a.zl_haus, "Alle Häuser"), "building_home" if a.zl_haus else "building_multiple",
                      "blau", pfeil=True, tipp="Haus wählen – oder alle Häuser"):
            with ui.menu().props('class="m-ob-menue"'):
                for k, t in haeuser.items():
                    ui.menu_item(t, lambda k=k: a.setzen(zl_haus=k)).classes(
                        "m-ob-mpunkt" + (" an" if k == a.zl_haus else ""))
    with bu.gruppe("Stichtag"):
        with bu.stapel():
            with ui.element("div").style("display:flex;gap:2px"):
                bu.klein("", "chevron_left", "", lambda: a.setzen(zu_tag=a.zu_tag - timedelta(days=1)), tipp="Einen Tag zurück")
                bu.klein("", "chevron_right", "", lambda: a.setzen(zu_tag=a.zu_tag + timedelta(days=1)), tipp="Einen Tag weiter")
            bu.klein("Heute", "calendar_today", "blau", lambda: a.setzen(zu_tag=a.heute), an=a.zu_tag == a.heute)

            async def gewaehlt(e) -> None:
                try:
                    d = date.fromisoformat(str(e.value or "").replace("/", "-"))
                except ValueError:
                    return
                await a.setzen(zu_tag=d)

            with bu.klein(f"{a.zu_tag:%d.%m.%Y}", "calendar_ltr", "blau", pfeil=True,
                          tipp="Datum wählen – Zustand der Zimmer an diesem Tag"):
                with ui.menu().props('class="m-menue"'):
                    ui.date(value=a.zu_tag.isoformat(), on_change=gewaehlt).props(
                        f"mask=YYYY-MM-DD minimal today-btn :locale='{_DE_LOCALE}'")
        with bu.stapel():
            for t, text in TAG_SPRUENGE:
                ziel = a.heute + timedelta(days=t)
                bu.klein(text, "calendar_date", "blau", lambda ziel=ziel: a.setzen(zu_tag=ziel), an=a.zu_tag == ziel,
                         tipp=f"Zimmer am {ziel:%d.%m.%Y} zeigen")


def _filterband(a, ansicht: str) -> None:
    """1.00: Werkzeuge von Liste und Karten als Office-Gruppen im Menüband."""
    from . import band_ui as bu
    from .ui_bausteine import live_suche

    n = a.daten["n"]
    with a.werkzeuge:
        _haus_tag_band(a)                                  # 1.82: wie im Belegungsplan
        with bu.gruppe("Zustand am Tag (Filter)"):
            for s_, t in zk.STATUS.items():
                if not s_:
                    continue
                sym, farbe = ZL_SYMBOL.get(s_, ("filter", ""))
                bu.gross(t, sym, farbe, lambda s_=s_: a.setzen(zl_status="" if s_ == a.zl_status else s_),
                         an=a.zl_status == s_, zahl=n.get(s_, 0), tipp=f"Nur Zimmer „{t}“ (nochmal klicken: alle)")
        with bu.gruppe("Suchen"):
            with bu.stapel():
                suche = ui.input(placeholder="Zimmer, Name, Hinweis …", value=a.zl_text).classes("m-feld").props(
                    "dense outlined clearable").style("width:200px")
                suche.on("keydown.enter", lambda: a.setzen(zl_text=suche.value or ""))
                suche.on("clear", lambda: a.setzen(zl_text=""))
                live_suche(suche, lambda t: a.setzen(zl_text=t), "zimmer")
                n_f = zk.mehr_aktiv(a.zl_mehr) + len(a.zl_schnell)
                with bu.klein(f"Weitere Filter · {n_f}" if n_f else "Weitere Filter", "filter", "", an=bool(n_f), pfeil=True):
                    _filter_menue_inhalt(a)
                if a.zl_schnell or a.zl_status or a.zl_text or zk.mehr_aktiv(a.zl_mehr):
                    bu.klein("Alle Filter aus", "prohibited", "",
                             lambda: a.setzen(zl_schnell=set(), zl_status="", zl_text="", zl_mehr={}))
        with bu.gruppe("Bearbeiten"):
            if ansicht == "liste":
                with bu.gross("Mehrere bearbeiten", "edit", "amber", pfeil=True,
                              tipp="Eigenschaften der markierten Zimmer, Renovierungsliste, Zimmer hinzufügen"):
                    _bearbeiten_menue(a)
            with bu.gross("Drucken & Export", "table_arrow_up", "gruen", pfeil=True, tipp="Drucken, Excel, Kopieren"):
                _mehr_menue(a)
    a.status_info = a.daten["kpi"]


def _filterleiste(a, ansicht: str) -> None:
    """Gemeinsame Such- und Filterleiste für Karten und Liste (wie „Zimmer finden“ im bisherigen Programm)."""
    from . import menueband_ui

    if menueband_ui.werkzeuge_oben(a):              # 1.00: Office-Gruppen im Menüband
        return _filterband(a, ansicht)
    # 0.74: EINE Kontextzeile – Haus als Auswahl, Stichtag ‹ › als Kontext, Zustände als Filter-Chips, seltene Filter
    # (auch die Schnellfilter Mängel, Vinyl …) unter „Filter“, Drucken/Export unter ⋯; die Zahlen stehen in der Statusleiste
    with a.werkzeuge:
        haeuser = {"": "Alle Häuser", **{h: f"Haus {h}" for h in _haeuser(a)}}
        ui.select(haeuser, value=a.zl_haus if a.zl_haus in haeuser else "", on_change=lambda e: a.setzen(zl_haus=e.value or "")
                  ).classes("m-hauswahl").props('dense outlined dark options-dense popup-content-class="m-popup"').style(
            "width: 150px")
        with ui.element("div").classes("m-tagwahl"):
            knopf("", lambda: a.setzen(zu_tag=a.zu_tag - timedelta(days=1)), "leise", "chevron_left", "Tag zurück")
            tag = ui.input(value=a.zu_tag.isoformat()).classes("m-feld").props("dense outlined dark type=date").style(
                "width:150px")
            attr(tag, title="Stichtag – Status und Bewohner an diesem Tag")
            tag.on_value_change(lambda e: a.setzen(zu_tag=date.fromisoformat(e.value)) if e.value else None)
            knopf("", lambda: a.setzen(zu_tag=a.zu_tag + timedelta(days=1)), "leise", "chevron_right", "Tag weiter")
            if a.zu_tag != a.heute:
                knopf("Heute", lambda: a.setzen(zu_tag=a.heute), "leise")
    n = a.daten["n"]
    with a.leiste:
        kennzahlen([(s, n.get(s, 0), t, {"frei": "ok", "geplant": "akzent", "belegt": "blau"}.get(s, "neutral"))
                    for s, t in zk.STATUS.items() if s],
                   a.zl_status, lambda s: a.setzen(zl_status="" if s == a.zl_status else s))
        suche = ui.input(placeholder="Zimmer, Name, Hinweis …", value=a.zl_text).classes("m-feld m-sucheingabe").props(
            "dense outlined dark clearable")
        suche.on("keydown.enter", lambda: a.setzen(zl_text=suche.value or ""))
        suche.on("clear", lambda: a.setzen(zl_text=""))
        from .ui_bausteine import live_suche

        live_suche(suche, lambda t: a.setzen(zl_text=t), "zimmer")
        _filter_menue(a)
        if a.zl_schnell or a.zl_status or a.zl_text or zk.mehr_aktiv(a.zl_mehr):
            knopf("", lambda: a.setzen(zl_schnell=set(), zl_status="", zl_text="", zl_mehr={}), "leise m-kz-rechts",
                  "filter_alt_off", "Alle Filter zurücksetzen")
        a.status_info = a.daten["kpi"]
        with knopf("", None, "leise m-kz-mehr", "more_horiz", "Mehr: Drucken, Excel, Kopieren"):
            _mehr_menue(a)
        if ansicht == "liste":
            with knopf("", None, "m-kz-rechts", "edit", "Bearbeiten: Eigenschaften, Renovierungsliste, Zimmer hinzufügen"):
                _bearbeiten_menue(a)


def _mehr_menue(a) -> None:
    """Menü „Mehr“: Drucken, Excel, Kopieren."""
    with ui.menu().props('dark class="m-menue"'):
        ui.menu_item("Zimmerliste drucken (mit Bewohnern)", lambda: _drucken(a, "liste"))
        ui.menu_item("Zimmerliste drucken (ohne Namen)", lambda: _drucken(a, "liste_ohne"))
        ui.menu_item("Als Excel – diese Auswahl mit „frei bis“", lambda: _auswahl_excel(a, True))
        ui.menu_item("Als Excel – ohne Namen", lambda: _auswahl_excel(a, False))
        ui.separator()
        ui.menu_item("Kopieren (für Excel)", lambda: _kopieren(a))
        ui.menu_item("Belegung am Tag als Excel …", lambda: _excel(a))
        ui.separator()
        ui.menu_item("FM-Mängelbericht drucken", lambda: _drucken(a, "fm"))


def _bearbeiten_menue(a) -> None:
    """Menü „Bearbeiten“ der Liste."""
    with ui.menu().props('dark class="m-menue"'):
        ui.menu_item("Eigenschaften der markierten Zimmer …", lambda: _eigenschaften_panel(a))
        ui.menu_item("Renovierungsliste einfügen …", lambda: _renovierungen_panel(a))
        ui.separator()
        ui.menu_item("Zimmer hinzufügen …", lambda: _zimmer_neu(a))
        ui.menu_item("Zimmer entfernen … (Zimmer-Stammdaten)", lambda: a.oeffnen("einstellungen", ansicht="stammdaten"))


def _filter_menue(a) -> None:
    """Seltenere Filter – Boden, Mangel, Renovierung, Gäste/Bad über Flur, Personengruppe, außer Betrieb."""
    n = zk.mehr_aktiv(a.zl_mehr) + len(a.zl_schnell)
    with knopf(f"Filter · {n}" if n else "Filter", None, "akzent m-kz-rechts" if n else "m-kz-rechts", "filter_list"):
        _filter_menue_inhalt(a)


def _filter_menue_inhalt(a) -> None:
    """Menü „Filter“ (in der Leiste und im Menüband dasselbe)."""
    m = {**zk.MEHR_LEER, **a.zl_mehr}
    opt = zk.filter_optionen(a.heute)

    def umschalten(art: str, wert: str):
        return a.setzen(zl_mehr={**m, art: sorted(set(m[art]) ^ {wert})})

    def setzen(art: str, wert):
        return a.setzen(zl_mehr={**m, art: wert})

    def eintrag(text: str, an: bool, fn):
        with ui.menu_item(on_click=fn, auto_close=False).classes("m-mpunkt"):
            ui.icon("check_box" if an else "check_box_outline_blank").classes("m-mhaken" + (" an" if an else ""))
            ui.label(text)

    with ui.menu().props('dark class="m-menue"').style("max-height:70vh"):
        ui.label("Schnellfilter").classes("m-mgruppe")              # 0.74: früher eine eigene Leiste
        for k, t in zk.MERKMALE.items():
            eintrag(t, k in a.zl_schnell, lambda k=k: a.setzen(zl_schnell=a.zl_schnell ^ {k}))
        ui.label("Boden").classes("m-mgruppe")
        for k, t in opt["boeden"].items():
            eintrag(t, k in m["boeden"], lambda k=k: umschalten("boeden", k))
        ui.label("Mangel").classes("m-mgruppe")
        for k, t in opt["maengel"].items():
            eintrag(t, k in m["maengel"], lambda k=k: umschalten("maengel", k))
        ui.label("Renovierung").classes("m-mgruppe")
        for k, t in opt["renoviert"].items():
            eintrag(t, m["renoviert"] == k, lambda k=k: setzen("renoviert", k))
        ui.label("Merkmale").classes("m-mgruppe")
        for k, t in opt["merkmale"].items():
            eintrag(t, k in m["merkmale"], lambda k=k: umschalten("merkmale", k))
        ui.label("Personengruppe").classes("m-mgruppe")
        for k, t in opt["modus"].items():
            eintrag(t, m["modus"] == k, lambda k=k: setzen("modus", k))
        for k, t in opt["gruppen"].items():
            eintrag(t, k in m["gruppen"], lambda k=k: umschalten("gruppen", k))
        ui.separator()
        eintrag("Auch Zimmer außer Betrieb (Lager, Jugendhilfe …)", bool(m["alle"]), lambda: setzen("alle", not m["alle"]))


def _mangel_menue(a) -> None:
    """Filter nach Mangelart/-stufe. Derselbe Zustand wie „Filter → Mangel“ in Karten und Liste – die Auswahl gilt also
    in allen Zimmer-Ansichten."""
    gewaehlt = list(a.zl_mehr.get("maengel") or [])
    opt = zk.filter_optionen(a.heute)["maengel"]

    def umschalten(k: str):
        return a.setzen(zl_mehr={**a.zl_mehr, "maengel": sorted(set(gewaehlt) ^ {k})}, laden=False)

    titel = "Mangelart" + (f" · {len(gewaehlt)}" if gewaehlt else "")
    with knopf(titel, None, "akzent" if gewaehlt else "", "handyman"):          # 1.13: Mangelart ≠ „mit Mangel“
        with ui.menu().props('dark class="m-menue"').style("max-height:70vh"):
            ui.label("Stufe").classes("m-mgruppe")
            for k, t in opt.items():
                if k == next((x for x in opt if not x.startswith("stufe:")), None):
                    ui.label("Mangelart").classes("m-mgruppe")
                an = k in gewaehlt
                with ui.menu_item(on_click=lambda k=k: umschalten(k), auto_close=False).classes("m-mpunkt"):
                    ui.icon("check_box" if an else "check_box_outline_blank").classes("m-mhaken" + (" an" if an else ""))
                    ui.label(t)
            if gewaehlt:
                ui.separator()
                ui.menu_item("Mangelart-Filter aufheben", lambda: a.setzen(zl_mehr={**a.zl_mehr, "maengel": []}, laden=False))


def tag_hinweis(a) -> None:
    """1.79: Zeigt die Übersicht/Liste nicht heute, steht es deutlich da – sonst wirkt ein heute belegtes Zimmer „frei“
    (z. B. nach „Lage am …“ aus Zuteilen, das die Übersicht für den Anreisetag öffnet)."""
    if a.zu_tag == a.heute:
        return
    wt = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")[a.zu_tag.weekday()]
    with ui.element("div").classes("m-hinweisbox").style("display:flex;align-items:center;gap:10px;flex-wrap:wrap"):
        ui.icon("event").style("font-size:20px")
        ui.label(f"Zimmer am {wt} {a.zu_tag:%d.%m.%Y} – nicht heute "
                 f"({'in ' + str((a.zu_tag - a.heute).days) + ' Tagen' if a.zu_tag > a.heute else 'vor ' + str((a.heute - a.zu_tag).days) + ' Tagen'}). "
                 "Farben und Zahlen gelten für diesen Tag.").classes("m-name")
        knopf("Heute zeigen", lambda: a.setzen(zu_tag=a.heute), "primaer", "today").style("margin-left:auto")


def _liste(a) -> None:
    _filterleiste(a, "liste")
    zs = a.daten["zeilen"]
    sichtbar = {z.zimmer for z in zs}
    a.zk_auswahl &= sichtbar
    spalten = ("34px 104px 76px minmax(110px, .9fr) 90px minmax(80px, .6fr) minmax(90px, .7fr) minmax(160px, 1.6fr) "
               "minmax(120px, 1.2fr)")
    with a.inhalt:
        tag_hinweis(a)                              # 1.79
        if not zs:
            leer("Keine Zimmer mit diesen Filtern – Filter lockern oder „Zurücksetzen“.")
            return
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{spalten}"):
            alle = ui.checkbox(value=bool(zs) and a.zk_auswahl == sichtbar).props("dense dark size=xs")
            attr(alle, title="Alle markieren (für „Bearbeiten“)")
            for t in ("Zustand", "Zimmer", "Lage", "Merkmale", "Renoviert", "Boden", "Am Tag", "Mängel / Hinweis"):
                ui.label(t)
        boxen = []
        for r in zs:
            stufe = {0: "", 1: "warn", 2: "warn", 3: "krit"}[r.stufe]
            z = ui.element("div").classes("m-raster m-zeile m-klick").style(f"grid-template-columns:{spalten}")
            with z:
                cb = ui.checkbox(value=r.zimmer in a.zk_auswahl).props("dense dark size=xs")
                cb.on_value_change(lambda e, zid=r.zimmer: a.zk_auswahl.add(zid) if e.value else a.zk_auswahl.discard(zid))
                boxen.append(cb)
                with ui.element("div"):
                    badge(r.status)
                ui.label(r.kurz).classes("m-name m-mono")
                ui.label(r.lage).classes("m-zweite")
                ui.label(r.merkmale or "–").classes("m-zweite")
                ui.label(r.reno or "–").classes("m-zweite")
                ui.label(r.boden or "–").classes("m-zweite")
                attr(ui.label(r.heute).classes("m-zweite"), title=r.heute)
                text = r.maengel or r.notiz
                attr(ui.label(text).classes(f"m-zweite {'m-' + stufe if stufe else ''}"), title=text)
            z.on("click", lambda e, r=r: karte_oeffnen(a, r.zimmer),
                 js_handler="(e) => { if (!e.target.closest('.q-checkbox')) emit(); }")

        def alle_umschalten(e):
            a.zk_auswahl.clear()
            if e.value:
                a.zk_auswahl.update(sichtbar)
            for cb in boxen:
                cb.set_value(e.value)
        alle.on_value_change(alle_umschalten)


def _karten(a) -> None:
    """Je Haus und Etage eine Spalte, je Zimmer eine Karte mit Zustand, Merkmalen, Mängeln und Bewohnern."""
    _filterleiste(a, "karten")
    haeuser = a.daten["haeuser"]
    with a.inhalt:
        tag_hinweis(a)                              # 1.79
        if a.daten["hinweis"]:
            ui.label(a.daten["hinweis"]).classes("m-hinweisbox")
        if not haeuser:
            leer("Keine Zimmer mit diesen Filtern – Filter lockern oder „Zurücksetzen“.")
            return
        for h in haeuser:
            with ui.element("section").classes("m-khaus"):
                with ui.element("div").classes("m-khaus-kopf"):
                    ui.icon("apartment")
                    ui.label(f"Haus {h.haus}").classes("m-btitel")
                    ui.label(h.unter).classes("m-kpi m-mono")
                with ui.element("div").classes("m-ketagen"):
                    for e in h.etagen:
                        with ui.element("div").classes("m-ketage"):
                            with ui.element("div").classes("m-ketage-kopf"):
                                ui.label(e.titel).classes("m-name")
                                ui.label(e.unter).classes("m-zweite")
                            for k in e.karten:
                                _zkarte(a, k)


def _zkarte(a, k) -> None:
    kl = "m-zkarte" + (" unbew" if k.unbewohnbar else "")
    el = ui.element("button").classes(kl)
    attr(el, title=f"Zimmer {k.kurz} – Klick: Zimmerkarte")
    with el:
        with ui.element("div").classes("m-zk-kopf"):
            ui.label(k.kurz).classes("m-zk-nr m-mono")
            ui.label(f"{k.betten} Bett{'en' if k.betten > 1 else ''}").classes("m-zweite")
            with ui.element("span").style("margin-left:auto"):
                badge(k.status)
        if k.merkmale:
            ui.label(k.merkmale).classes("m-zweite")
        if k.maengel:
            with ui.element("div").classes("m-zk-mangel " + ("krit" if k.stufe == 3 else "warn" if k.stufe == 2 else "")):
                ui.icon("priority_high")
                ui.label(k.maengel)
        for b in k.belegungen:
            with ui.element("div").classes(f"m-zk-bel {b.art}"):
                ui.icon({"gesperrt": "block", "geplant": "schedule"}.get(b.art, "person"))
                with ui.element("div"):
                    ui.label(b.titel).classes("m-zk-name")
                    ui.label(b.zeit + (" · geplant" if b.art == "geplant" else "")).classes("m-zweite m-mono")
        if k.frei_bis:
            ui.label(k.frei_bis).classes("m-zweite").style("color:var(--gruen)")
    el.on("click", lambda k=k: karte_oeffnen(a, k.zimmer))


async def _kopieren(a) -> None:
    import json

    f = zk.filter_bauen(a.zl_haus, a.zl_status, a.zl_schnell, a.zl_text, a.zl_mehr)
    text, n = await run.io_bound(zk.liste_tsv, a.stand, f, a.zu_tag)
    ui.run_javascript(f"navigator.clipboard.writeText({json.dumps(text)})")
    a.toast(f"{n} Zimmer kopiert – in Excel einfügen (Strg+V)", rueck=False)


async def _excel(a) -> None:
    try:
        text, pfad = await run.io_bound(zk.belegung_excel, a.stand, a.zu_tag)
    except PermissionError as exc:
        from .export_ziel import meldung

        a.toast(meldung(exc), fehler=True)   # 1.63
        return
    except Exception as exc:                # noqa: BLE001
        a.toast(f"Nicht gespeichert: {exc}", fehler=True)
        return
    a.toast(text if seiten._datei_oeffnen(str(pfad)) else f"{text} – {pfad}", rueck=False)


def _eigenschaften_panel(a) -> None:
    from .kern import kurz

    gewaehlt = sorted(a.zk_auswahl)
    if not gewaehlt:
        a.toast("Bitte zuerst in der Liste Zimmer markieren (Kästchen links).", fehler=True)
        return
    namen = ", ".join(kurz(z) for z in gewaehlt[:12])

    def bauen():
        ui.label(f"{len(gewaehlt)} Zimmer: {namen}" + (" …" if len(gewaehlt) > 12 else "")).classes("m-ptext")
        reno = ui.select({"gleich": "Renovierung: nicht ändern", "datum": "renoviert am …", "entfernen": "Renovierung entfernen"},
                         value="gleich").classes("m-feld").props('dense outlined dark popup-content-class="m-popup"')
        datum = ui.input("Renoviert am", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
        datum.bind_visibility_from(reno, "value", value="datum")
        boden = ui.select({"-": "Boden: nicht ändern", **{b: b for b in zk.boeden()}, "": "Boden entfernen (unbekannt)"},
                          value="-").classes("m-feld").props('dense outlined dark popup-content-class="m-popup"')
        vermutet = ui.checkbox("nur vermutet („ziemlich sicher“)").props("dark dense")

        async def speichern():
            d = date.fromisoformat(datum.value) if reno.value == "datum" and datum.value else None
            if await a.aendern(zk.eigenschaften_setzen, gewaehlt, reno.value, d,
                               None if boden.value == "-" else boden.value, vermutet.value):
                a.zk_auswahl.clear()
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Eigenschaften setzen", bauen)


def _renovierungen_panel(a) -> None:
    def bauen():
        ui.label("In Excel die Spalten Haus, Zimmer, (Notiz,) Datum markieren, kopieren (Strg+C) und hier einfügen "
                 "(Strg+V). Es gilt das neuere Datum; ein sicher eingetragener Boden bleibt.").classes("m-ptext")
        text = ui.textarea(placeholder="3.1\tE20\t\t27.09.2019\n2\t402\tfertigstellung\t07.01.2026").classes(
            "m-feld").props("outlined dark autogrow").style("min-height:180px")
        info = ui.label("").classes("m-zweite")
        boden = ui.select({"": "Boden nicht setzen", **{b: f"Boden: {b}" for b in zk.boeden()}}, value=zk.boeden()[0]
                          ).classes("m-feld").props('dense outlined dark popup-content-class="m-popup"')
        vermutet = ui.checkbox("nur vermutet („ziemlich sicher“)", value=True).props("dark dense")

        async def pruefen():
            n, fehler = await run.io_bound(zk.renovierungen_pruefen, a.stand, text.value or "")
            info.text = f"{n} Zimmer erkannt" + (f" · nicht zugeordnet: {', '.join(fehler[:6])}" if fehler else "")
        text.on("blur", pruefen)

        async def uebernehmen():
            if await a.aendern(zk.renovierungen_uebernehmen, text.value or "", boden.value, vermutet.value):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", uebernehmen, "primaer", "check")
            knopf("Prüfen", pruefen, "leise", "fact_check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Renovierungsliste einfügen", bauen, breit=True)


async def _drucken(a, art: str) -> None:
    if art == "fm":
        text = await run.io_bound(zk.fm_bericht)
        name = "Maengelbericht"
    else:
        f, kachel, mf = _auswahl(a, art.startswith("kachel"))
        namen = not art.endswith("_ohne")
        zeilen = await run.io_bound(zk.druck_zeilen, a.stand, a.zu_tag, f, kachel, namen, mf)
        text = zk.druck_html(zeilen, a.zu_tag, f, kachel, namen, mf)
        name = "Zimmerliste"
    seiten.html_drucken(a, text, name)


async def notfall_drucken(a) -> None:
    """0.89: Notfallliste – Stand JETZT (heute, aktuelle Uhrzeit), alle Häuser, jedes Haus auf eigener Seite."""
    from datetime import datetime

    from . import notfall_kern as nk
    from . import standort_kern

    try:
        zs = await run.io_bound(nk.zeilen, a.stand, a.heute)
        from . import haus_kern as hk

        ids = {z.kurz: z.id for z in a.stand.zimmer}             # 1.63: Abwesende getrennt, nicht als im Haus gezählt
        zs = nk.abwesende_markieren(zs, await run.io_bound(hk.abw_laden), a.heute, lambda k: ids.get(k, k))
    except Exception as exc:                     # noqa: BLE001
        a.toast(f"Notfallliste nicht erstellt: {exc}", fehler=True)
        return
    ort = getattr(standort_kern.aktiv(), "name", "")
    seiten.html_drucken(a, nk.druck_html(zs, datetime.now(), ort), f"Notfallliste_{a.heute:%Y-%m-%d}")


async def gp_pruefen_panel(a, rios: int | None = None, tag: date | None = None) -> None:
    """4.7: Zahlen des übernommenen Gebäudeplans aufschlüsseln – Personen, Betten, Zimmer, nicht erkannte Zeilen."""
    from . import gebaeudeplan_pruefung as gpp

    tag = tag or a.heute
    try:
        b = await run.io_bound(gpp.bericht, tag, rios)
    except Exception as exc:                     # noqa: BLE001
        a.toast(f"Prüfung nicht möglich: {exc}", fehler=True)
        return

    def bauen():
        if b.get("fehlt"):
            leer("Noch kein Gebäudeplan übernommen.")
            return
        z = b["zaehlung"]
        with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap;align-items:center"):
            feld = ui.number("Zahl in RIOS (Personen)", value=rios, min=0, step=1, format="%d").props(
                "dense outlined dark").style("width:200px")
            stichtag = ui.input("Stichtag", value=tag.isoformat()).props("dense outlined dark type=date").style(
                "width:170px")

            async def neu():
                try:
                    t = date.fromisoformat(stichtag.value)
                except (TypeError, ValueError):
                    t = a.heute
                await gp_pruefen_panel(a, int(feld.value) if feld.value else None, t)
            knopf("Vergleichen", neu, "primaer", "fact_check")
        for satz in b["saetze"]:
            ui.label(satz).classes("m-ptext").style("white-space:normal;margin:4px 0")
        ui.label(f"Gebäudeplan am {z.tag:%d.%m.%Y}").classes("m-abschnitt")
        for titel, wert in (("Personen (belegte Plätze)", z.personen), ("davon Mieter", z.mieter),
                            ("Betten gesamt", z.betten), ("Betten belegt", z.betten_belegt), ("Zimmer gesamt", z.zimmer),
                            ("Zimmer voll belegt („belegt“)", z.zimmer_voll),
                            ("Zimmer teilweise belegt", z.zimmer_teilweise), ("Zimmer frei", z.zimmer_frei),
                            ("Zimmer gesperrt", z.zimmer_gesperrt)):
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1fr 80px"):
                ui.label(titel)
                ui.label(str(wert)).classes("m-mono")
        r = b.get("roh")
        if r is not None and r.status:
            ui.label("Status-Wörter im Plan (alle Einträge · am Stichtag)").classes("m-abschnitt")
            for w, n in r.status.most_common():
                with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:1fr 80px 80px"):
                    ui.label(w)
                    ui.label(str(n)).classes("m-mono")
                    ui.label(str(r.status_am_tag.get(w, 0))).classes("m-mono")
        ui.label(f"Quelle: {b['quelle']}" + (f" · übernommen {b['importiert'][:16].replace('T', ' ')}"
                                             if b.get("importiert") else "")).classes("m-zweite")
        with ui.element("div").classes("m-paktionen"):
            knopf("Schließen", a.panel_zu, "leise")

    a.panel("Gebäudeplan prüfen", bauen)


def notfall_ablage_panel(a) -> None:
    """4.5: Notfallliste (Brandmeldeliste) wöchentlich oder täglich automatisch in Ordner speichern – je PC."""
    from . import notfall_ablage as na

    e = na.einstellung()

    def bauen():
        ui.label("INNternat speichert die Notfallliste („wer ist im Haus?“) automatisch in die Ordner unten – "
                 "dieselbe Liste wie beim Knopf „Notfallliste“, als PDF (unsichtbar mit Microsoft Edge erstellt; ohne "
                 "Edge als Datei zum Öffnen im Browser). Die Einstellung gilt für diesen PC und den gewählten Standort; INNternat muss auf "
                 "diesem PC laufen. War er zur Uhrzeit aus, wird beim nächsten Start nachgeholt.").classes(
            "m-ptext").style("white-space:normal")
        ordner = ui.textarea("Ordner – je Zeile einer (z. B. Laufwerk „Brandschutz“, OneDrive-Ordner)",
                             value="\n".join(e["ordner"])).classes("m-feld").props("dense outlined dark rows=3")
        with ui.element("div").classes("m-paktionen").style("flex-wrap:wrap"):
            rhythmus = ui.select(na.RHYTHMEN, value=e["rhythmus"], label="Rhythmus").props("dense outlined dark") \
                .style("min-width:150px")
            tag = ui.select(dict(enumerate(na.WOCHENTAGE)), value=e["wochentag"], label="Wochentag").props(
                "dense outlined dark").style("min-width:150px")
            uhr = ui.input("Uhrzeit", value=e["uhrzeit"]).props("dense outlined dark").style("width:100px")
            behalten = ui.number("Ältere behalten", value=e["behalten"], min=0, max=52, step=1, format="%d").props(
                "dense outlined dark").style("width:150px")
        tag.bind_visibility_from(rhythmus, "value", lambda v: v == "woche")
        ui.label("Datenschutz: Die Liste enthält Namen – nur Ordner nehmen, die für Mitarbeitende freigegeben sind. "
                 "Es bleiben nur die letzten Stände (Zahl oben; 0 = alle behalten), ältere löscht INNternat.").classes(
            "m-zweite").style("white-space:normal")
        stand = ui.label(na.stand_text()).classes("m-zweite").style("white-space:normal")

        async def sichern():
            if await a.aendern_leicht(na.einstellen, ordner.value or "", rhythmus.value, int(tag.value or 0),
                                      uhr.value or "", int(behalten.value or 0)):
                stand.set_text(na.stand_text())

        async def jetzt():
            text = await run.io_bound(na.jetzt_speichern)
            stand.set_text(na.stand_text())
            a.toast(text or "Erst einen Ordner eintragen und speichern", rueck=False,
                    fehler=not text or "nicht" in text)
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", sichern, "primaer", "save")
            knopf("Jetzt speichern", jetzt, "leise", "save")
            knopf("Schließen", a.panel_zu, "leise", "")

    a.panel("Notfallliste automatisch speichern", bauen)


def uebergabe_drucken(a, k, p, art: str) -> None:
    """0.89: Übergabeprotokoll (Einzug/Auszug) mit Inventar des Zimmers und bekannten Mängeln."""
    from belegung import inventar

    from . import notfall_kern as nk
    from . import standort_kern

    try:
        inv = inventar.laden()
        liste = [(g.name, n) for gid, n in (inv.zimmer.get(k.zimmer) or {}).items() if (g := inv.gegenstand(gid))]
    except Exception:                            # noqa: BLE001 – ohne Inventar: leere Zeilen zum Ausfüllen
        liste = []
    html = nk.uebergabe_html(k.kurz, k.lage, p.name, p.gruppe, p.von, p.bis, art, sorted(liste),
                             [m[1] for m in k.maengel], getattr(standort_kern.aktiv(), "name", ""))
    seiten.html_drucken(a, html, f"Uebergabe_{art}_{k.kurz}")


def _auswahl(a, kachel: bool):
    """(Filter, Kacheln, Mangelart) der sichtbaren Auswahl – Übersicht: die angeklickten Kacheln und die Mangelart,
    Liste/Karten: die Filterleiste (dort steckt die Mangelart schon im Filter)."""
    if kachel:
        return None, zk.kacheln(a.zu_filter), list(a.zl_mehr.get("maengel") or [])
    return zk.filter_bauen(a.zl_haus, a.zl_status, a.zl_schnell, a.zl_text, a.zl_mehr), None, None


async def _auswahl_excel(a, namen: bool, kachel: bool = False) -> None:
    f, k, mf = _auswahl(a, kachel)
    try:
        zeilen = await run.io_bound(zk.druck_zeilen, a.stand, a.zu_tag, f, k, namen, mf)
        text, pfad = await run.io_bound(zk.druck_excel, zeilen, a.zu_tag, f, k, namen, mf)
    except PermissionError as exc:
        from .export_ziel import meldung

        a.toast(meldung(exc), fehler=True)   # 1.63
        return
    except Exception as exc:                # noqa: BLE001
        a.toast(f"Nicht gespeichert: {exc}", fehler=True)
        return
    a.toast(text if seiten._datei_oeffnen(str(pfad)) else f"{text} – {pfad}", rueck=False)


# =======================================================================================
# Zimmerkarte im Panel
# =======================================================================================

async def karte_oeffnen(a, zimmer_id: str) -> None:
    try:
        k = await run.io_bound(zk.karte, a.stand, zimmer_id, a.heute)
    except ValueError as exc:
        a.toast(str(exc), fehler=True)
        return
    a.panel(f"Zimmer {k.kurz}", lambda: _karte(a, k), breit=True)


async def _nach(a, aktion, *args, zimmer: str) -> None:
    """Ändern und die Karte mit frischen Daten neu öffnen."""
    if await a.aendern(aktion, *args):
        await karte_oeffnen(a, zimmer)


def _strittig_kasten(a, x, zimmer: str) -> None:
    """Planung und Gebäudeplan widersprechen sich – hier sichtbar und per Klick zu klären."""
    from . import kern

    with ui.element("div").classes("m-strittig"):
        ui.label("Planung widerspricht dem Gebäudeplan").classes("m-name")
        ui.label(f"{x.name} ({x.von:%d.%m.} – {x.bis:%d.%m.%Y}): eigene Planung {kern.kurz(x.geplant)}, Gebäudeplan "
                 f"{kern.kurz(x.gebucht)}. Bis zur Klärung gilt der Gebäudeplan, {kern.kurz(x.geplant)} wird aber "
                 "niemand anderem angeboten.").classes("m-ptext")
        with ui.element("div").classes("m-paktionen"):
            knopf(f"Gebäudeplan stimmt ({kern.kurz(x.gebucht)})",
                  lambda: _nach(a, kern.strittig_klaeren, x.person, "plan", zimmer=zimmer), "", "description")
            knopf(f"Planung stimmt ({kern.kurz(x.geplant)})",
                  lambda: _nach(a, kern.strittig_klaeren, x.person, "planung", zimmer=zimmer), "", "event_available")


def _sperre_block(a, k: zk.Karte) -> None:
    """0.61: Sperre laut Gebäudeplan (z. B. Renovierung) früher beenden – „fertig renoviert ab …“, mit Bestätigung."""
    from . import sperre_kern as sk

    sperren = sk.sperren(a.stand, k.zimmer, a.heute) if a.stand is not None else []
    ab = sk.frei_ab(k.zimmer)
    if not sperren and ab is None:
        return
    ui.label("Sperre").classes("m-ktitel")
    for s in sperren:
        ui.label(s.text).classes("m-ptext")
    if ab is not None:
        with ui.element("div").classes("m-paktionen"):
            ui.label(f"Eigene Angabe: frei ab {ab:%d.%m.%Y} (der Gebäudeplan zeigt die Sperre weiter).").classes("m-zweite")
            knopf("Zurücknehmen", lambda: _nach(a, sk.setzen_schritt, k.zimmer, None, zimmer=k.zimmer), "leise", "undo",
                  "Sperre wieder so, wie sie im Gebäudeplan steht")
        return
    with ui.element("div").classes("m-sperre-frei"):
        tag = ui.input("Fertig renoviert – frei ab", value=a.heute.isoformat()).classes(
            "m-feld").props("dense outlined dark type=date")
        notiz = ui.input("Notiz (optional)", placeholder="z. B. Abnahme durch FM am …").classes("m-feld").props(
            "dense outlined dark")
        ok = ui.checkbox("Ich habe geprüft: Das Zimmer ist ab diesem Tag bezugsfertig").props("dense color=orange")

        async def speichern():
            if not ok.value:
                a.toast("Bitte zuerst bestätigen, dass das Zimmer ab dem Tag bezugsfertig ist.", fehler=True)
                return
            try:
                d = date.fromisoformat(tag.value)
            except (TypeError, ValueError):
                a.toast("Bitte ein Datum wählen.", fehler=True)
                return
            await _nach(a, sk.setzen_schritt, k.zimmer, d, notiz.value or "", zimmer=k.zimmer)
        knopf("Früher frei (fertig renoviert)", speichern, "", "event_available",
              "Die Sperre aus dem Gebäudeplan endet hier am Vortag – nur in dieser Oberfläche")


def _karte(a, k: zk.Karte) -> None:
    ui.label(f"{k.lage} · {k.betten} Bett{'en' if k.betten > 1 else ''}" + (f" · {k.merkmale}" if k.merkmale else "")
             ).classes("m-ptext")
    if a.seite == "zimmer" and a.zu_tag != a.heute:  # 1.79: Kachel (Tag der Übersicht) und Karte (heute) unterscheiden
        ui.label(f"Die Übersicht zeigt den {a.zu_tag:%d.%m.%Y} – hier steht der Stand ab heute.").classes(
            "m-zweite m-warn").style("white-space:normal")
    if k.unbewohnbar:
        badge("unbewohnbar", f"unbewohnbar: {k.unbewohnbar}")
    for x in k.strittig:
        _strittig_kasten(a, x, k.zimmer)
    # Bewohner
    with ui.element("div").classes("m-ktitelzeile"):
        ui.label("Bewohner").classes("m-ktitel")
        knopf("Person hinzufügen", lambda: person_hinzu_panel(a, k), "primaer", "person_add")
    if not k.personen:
        ui.label("Frei – niemand wohnt hier oder kommt.").classes("m-ptext")
    for p in k.personen:
        with ui.element("div").classes("m-plan-u"):
            ui.label(p.name).classes("m-name")
            ui.label(f"{p.gruppe} · {p.von:%d.%m.%Y} – {p.bis:%d.%m.%Y} · {p.quelle}" + (" · kommt" if p.kommt else "")
                     ).classes("m-zweite")
            if p.umzug is not None:
                u = p.umzug
                ui.label(f"Umzug: {u.text} · {u.status_text}").classes("m-zweite").style("color:var(--orange)")
            with ui.element("div").classes("m-paktionen"):
                if p.zimmer_waehlbar:
                    s = ui.select(p.zimmer_waehlbar, value=p.zimmer_jetzt, label="Zimmer").classes("m-feld").props(
                        'dense outlined dark options-dense popup-content-class="m-popup"').style("max-width:220px")
                    s.on_value_change(lambda e, p=p: _nach(a, zk.zimmer_setzen, p.schluessel, e.value, zimmer=e.value)
                                      if e.value and e.value != p.zimmer_jetzt else None)
                if p.fest_umschaltbar:
                    knopf("Wieder auf geplant" if p.fest else "Steht fest", lambda p=p: _nach(
                        a, zk.fest_setzen, p.schluessel, not p.fest, zimmer=k.zimmer), "", "check" if not p.fest else "")
                if p.umzug is not None:
                    knopf("Umzug zurücknehmen", lambda p=p: _nach(a, zk.umzug_entfernen, p.umzug.id, zimmer=k.zimmer), "leise")
                    knopf("Umzug steht fest" if not p.umzug.belegt else "Umzug wieder geplant", lambda p=p: _nach(
                        a, zk.umzug_fest, p.umzug.id, not p.umzug.belegt, zimmer=k.zimmer), "leise")
                elif p.umzug_moeglich:
                    knopf("Umzug planen …", lambda p=p: _umzug(a, k, p), "", "swap_horiz")
                knopf("Notiz", lambda p=p: _notiz(a, k, p.schluessel, p.name), "leise", "edit_note")
                knopf("Akte", lambda p=p: _ta_panel(a, p.schluessel, p.name, f"Zimmer {k.kurz}"), "leise", "attach_file",
                      "Teilnehmer-Akte: Dateien zur Person ablegen und öffnen")
                if not p.kommt:
                    knopf("Abwesend …", lambda p=p: _abwesend(a, p.name, k.zimmer), "leise", "event_busy",
                          "Abwesenheit eintragen (Praktikum, Heimfahrt, krank …) – Name und Zimmer sind schon ausgefüllt, "
                          "das Zimmer bleibt belegt")
                with knopf("Übergabe", None, "leise", "assignment", "Übergabeprotokoll drucken – Einzug oder Auszug"):
                    with ui.menu().props('dark class="m-menue"'):
                        ui.menu_item("Übergabeprotokoll Einzug", lambda p=p: uebergabe_drucken(a, k, p, "einzug"))
                        ui.menu_item("Übergabeprotokoll Auszug", lambda p=p: uebergabe_drucken(a, k, p, "auszug"))
                if p.art == "geplant" and p.von <= a.heute:      # 0.89: angemeldet, nicht erschienen
                    knopf("Nicht angereist", lambda p=p: _nach(a, zk.nichtanreise, p.schluessel, zimmer=k.zimmer), "leise",
                          "person_off", "Angemeldet, aber nicht erschienen – Zimmer wird frei (Rückgängig möglich)")
                if not p.kommt:
                    knopf("Auszug / Abbruch …", lambda p=p: _auszug(a, k, p), "leise", "logout",
                          "Abbruch oder vorzeitiger Auszug – das Zimmer wird danach frei")
            for n in p.notizen[:3]:
                _notiz_zeile(a, k, n)
    _sperre_block(a, k)
    # Mängel
    ui.label("Mängel").classes("m-ktitel")
    from belegung import maengel as mg

    offen = {m[0]: m for m in k.maengel}
    for art, name, stufe, unbew, seit in k.maengel:
        with ui.element("div").classes("m-mangel"):
            ui.label(f"{'!' * stufe} {name}").classes("m-name " + ("m-krit" if stufe == 3 else "m-warn"))
            ui.label(f"seit {seit:%d.%m.%Y}").classes("m-zweite")
            sw = ui.switch("unbewohnbar", value=unbew).props("dense color=red-4")
            sw.on_value_change(lambda e, art=art: _nach(a, zk.unbewohnbar_setzen, k.zimmer, art, e.value, zimmer=k.zimmer))
            knopf("behoben", lambda art=art: _nach(a, zk.mangel_setzen, k.zimmer, art, False, zimmer=k.zimmer), "leise", "check")
            knopf("FM", lambda art=art: _fm_mangel(a, k.zimmer, art), "leise", "mail",
                  "Mail an FM zu diesem Mangel (Outlook-Entwurf zum Prüfen und Senden)")   # 1.37
    neu = ui.select({art: name for art, name in mg.KATALOG if art not in offen}, label="Mangel melden …").classes(
        "m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')
    neu.on_value_change(lambda e: _nach(a, zk.mangel_setzen, k.zimmer, e.value, True, zimmer=k.zimmer) if e.value else None)
    # Hinweis + Notizen zum Zimmer
    ui.label("Hinweis zum Zimmer (dauerhaft)").classes("m-ktitel")
    h = ui.input(value=k.hinweis, placeholder="z. B. Rollo klemmt").classes("m-feld").props("dense outlined dark")
    h.on("blur", lambda: _nach(a, zk.hinweis_setzen, k.zimmer, h.value or "", zimmer=k.zimmer)
         if (h.value or "") != k.hinweis else None)
    from belegung import zimmerplan as zp

    with ui.element("div").classes("m-paktionen"):
        knopf("Notiz zum Zimmer", lambda: _notiz(a, k, zp.zimmer_schluessel(k.zimmer), f"Zimmer {k.kurz}"), "leise", "edit_note")
        knopf("Zur Reinigung", lambda: _reinigung(a, k), "leise", "cleaning_services")
    for n in k.notizen[:5]:
        _notiz_zeile(a, k, n)
    # Belegungen
    if k.belegungen:
        ui.label("Belegungen ab heute").classes("m-ktitel")
        for zeit, text, art in k.belegungen[:12]:
            with ui.element("div").classes("m-liste-zeile"):
                ui.element("div").classes(f"m-zs-punkt {art}")
                ui.label(text).classes("m-name")
                ui.label(zeit).classes("m-mono")
    _historie(k)


def _historie(k: zk.Karte) -> None:
    """Frühere Bewohner – auch wer längst nicht mehr im Gebäudeplan steht (Zimmerhistorie)."""
    if not k.historie:
        return
    ui.label(f"Früher in diesem Zimmer ({len(k.historie)})").classes("m-ktitel")
    sichtbar = ui.element("div")
    mehr = ui.element("div")

    def zeigen(n: int) -> None:
        sichtbar.clear()
        with sichtbar:
            for h in k.historie[:n]:
                with ui.element("div").classes("m-liste-zeile"):
                    ui.element("div").classes(f"m-zs-punkt {'belegt' if h.art == 'belegt' else 'geplant'}")
                    attr(ui.label(h.name).classes("m-name"), title=h.massnahme or "")
                    attr(ui.label(h.zeitraum).classes("m-mono"),
                         title="laut Gebäudeplan" if h.art == "belegt" else "laut eigener Planung")
        mehr.clear()
        if len(k.historie) > n:
            with mehr:
                knopf(f"Alle {len(k.historie)} anzeigen", lambda: zeigen(len(k.historie)), "leise", "expand_more")
    zeigen(8)


def _notiz_zeile(a, k: zk.Karte, n) -> None:
    with ui.element("div").classes("m-notiz"):
        ui.label(n.text).classes("m-ptext").style("color:var(--text)")
        ui.label(f"{n.erstellt:%d.%m.%Y}" + (f" · Wiedervorlage {n.wiedervorlage:%d.%m.%Y}" if n.wiedervorlage else "")
                 ).classes("m-zweite")
        knopf("", lambda: _nach(a, zk.notiz_loeschen, n.id, zimmer=k.zimmer), "leise", "close", "Notiz löschen")


def _notiz(a, k: zk.Karte, person: str, name: str) -> None:
    def bauen():
        ui.label(f"Notiz für {name}. Mit Wiedervorlage erscheint sie an dem Tag unter Heute.").classes("m-ptext")
        text = ui.textarea("Notiz").classes("m-feld").props("outlined dark autogrow")
        wv = ui.input("Wiedervorlage (optional)").classes("m-feld").props("dense outlined dark type=date")

        async def speichern():
            d = date.fromisoformat(wv.value) if wv.value else None
            if await a.aendern(zk.notiz_hinzu, person, name, text.value or "", d):
                await karte_oeffnen(a, k.zimmer)

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "check")
            knopf("Zurück", lambda: karte_oeffnen(a, k.zimmer), "leise")

    a.panel(f"Notiz · {name}", bauen)


def _auszug(a, k: zk.Karte, p: zk.Person) -> None:
    """Abbruch / vorzeitiger Auszug buchen."""
    def bauen():
        knopf("Zurück zur Zimmerkarte", lambda: karte_oeffnen(a, k.zimmer), "leise", "arrow_back")
        ui.label(f"{p.name} · {k.kurz} · bisher bis {p.bis:%d.%m.%Y}").classes("m-name")
        ui.label("Letzter Tag im Zimmer eintragen. Die Abreise wird überall gekürzt (Anreiseliste, eigene Planung und – "
                 "bis zum nächsten Gebäudeplan – auch dort), der Grund kommt in die Bemerkung. Danach ist das Zimmer "
                 "frei und kommt auf die Reinigungsliste. Rückgängig ist möglich.").classes("m-ptext")
        with ui.element("div").classes("m-zweispaltig"):
            tag = ui.input("Auszug am", value=gewaehlter_tag(a).isoformat()).classes("m-feld").props("dense outlined dark type=date")
            grund = ui.select(zk.AUSZUG_GRUENDE, value="Abbruch", label="Grund").classes("m-feld").props(
                'dense outlined dark popup-content-class="m-popup"')

        async def buchen():
            try:
                d = date.fromisoformat(tag.value)
            except (TypeError, ValueError):
                a.toast("Bitte ein Datum wählen.", fehler=True)
                return
            if await a.aendern(zk.auszug, k.zimmer, p.schluessel, d, grund.value or "Abbruch"):
                await karte_oeffnen(a, k.zimmer)

        with ui.element("div").classes("m-paktionen"):
            knopf("Auszug buchen", buchen, "primaer", "logout")
            knopf("Abbrechen", lambda: karte_oeffnen(a, k.zimmer), "leise")

    a.panel(f"Auszug / Abbruch · {k.kurz}", bauen)


def _umzug(a, k: zk.Karte, p: zk.Person) -> None:
    def bauen():
        ui.label(f"{p.name} zieht ab einem Tag aus {k.kurz} in ein anderes Zimmer. Angeboten werden nur Zimmer, die "
                 "ab dem Tag frei sind; Ausnahmen mit Grund.").classes("m-ptext")
        ab = ui.input("Umzug ab", value=max(a.heute, p.von).isoformat()).classes("m-feld").props("dense outlined dark type=date")
        ziel = ui.select({}, label="Neues Zimmer", with_input=True).classes("m-feld").props(
            'dense outlined dark options-dense popup-content-class="m-popup"')
        grund = ui.input("Grund (optional)").classes("m-feld").props("dense outlined dark")

        async def ziele():
            try:
                d = date.fromisoformat(ab.value)
            except (TypeError, ValueError):
                return
            ziel.set_options(await run.io_bound(zk.umzug_ziele, k.zimmer, p.schluessel, p.name, d), value=None)

        ab.on_value_change(ziele)

        async def speichern():
            if not ziel.value:
                a.toast("Bitte ein Zimmer wählen.", fehler=True)
                return
            if await a.aendern(zk.umzug_speichern, k.zimmer, p.schluessel, p.name, ziel.value,
                               date.fromisoformat(ab.value), grund.value or ""):
                await karte_oeffnen(a, k.zimmer)

        with ui.element("div").classes("m-paktionen"):
            knopf("Umzug speichern", speichern, "primaer", "swap_horiz")
            knopf("Zurück", lambda: karte_oeffnen(a, k.zimmer), "leise")
        ui.timer(0.05, ziele, once=True)

    a.panel(f"Umzug · {p.name}", bauen)


def _reinigung(a, k: zk.Karte) -> None:
    from belegung import zimmerplan as zp

    from . import seiten_kern as sk

    def bauen():
        tag = ui.input("Tag", value=gewaehlter_tag(a).isoformat()).classes("m-feld").props("dense outlined dark type=date")
        grund = ui.select(zp.REINIGUNG_GRUENDE, value=zp.REINIGUNG_GRUENDE[0], label="Grund", new_value_mode="add-unique",
                          with_input=True).classes("m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"')

        async def speichern():
            if await a.aendern(sk.reinigung_hinzu, k.kurz, date.fromisoformat(tag.value), grund.value or ""):
                await karte_oeffnen(a, k.zimmer)

        with ui.element("div").classes("m-paktionen"):
            knopf("Auf die Reinigungsliste", speichern, "primaer", "add")
            knopf("Zurück", lambda: karte_oeffnen(a, k.zimmer), "leise")

    a.panel(f"Reinigung · Zimmer {k.kurz}", bauen)


# =======================================================================================
# Übersicht (Kacheln) und defekte Zimmer
# =======================================================================================

def _tagwahl_alt(a) -> None:
    """Ohne Menüband-Werkzeuge: Haus als Auswahl und ‹ Datum › als Kontextzeile."""
    haeuser = {"": "Alle Häuser", **{h: f"Haus {h}" for h in _haeuser(a)}}
    with a.werkzeuge:
        ui.select(haeuser, value=a.zl_haus if a.zl_haus in haeuser else "", on_change=lambda e: a.setzen(zl_haus=e.value or "")
                  ).classes("m-hauswahl").props('dense outlined dark options-dense popup-content-class="m-popup"').style(
            "width: 150px")
        with ui.element("div").classes("m-tagwahl"):
            knopf("", lambda: a.setzen(zu_tag=a.zu_tag - timedelta(days=1)), "leise", "chevron_left", "Tag zurück")
            tag = ui.input(value=a.zu_tag.isoformat()).classes("m-feld").props("dense outlined dark type=date").style(
                "width:150px")
            attr(tag, title="Stichtag – Zustand der Zimmer an diesem Tag")
            tag.on_value_change(lambda e: a.setzen(zu_tag=date.fromisoformat(e.value)) if e.value else None)
            knopf("", lambda: a.setzen(zu_tag=a.zu_tag + timedelta(days=1)), "leise", "chevron_right", "Tag weiter")
            if a.zu_tag != a.heute:
                knopf("Heute", lambda: a.setzen(zu_tag=a.heute), "leise")


def _uebersicht(a) -> None:
    haeuser = a.daten["haeuser"]
    alle = [k for et in haeuser.values() for ks in et.values() for k in ks]
    # 0.70: vier Zustände (zusammen = alle Zimmer) und zwei Markierungen
    zu = {k.zimmer: zk.zustand(k.status, k.unbewohnbar) for k in alle}
    n = {s: sum(1 for v in zu.values() if v == s) for s in zk.ZUSTAENDE}
    n["teilweise"] = sum(1 for k in alle if k.status == "teilweise" and zu[k.zimmer] == "frei")
    defekt = sum(1 for k in alle if k.stufe)
    f = zk.kacheln(a.zu_filter)
    mf = a.zl_mehr.get("maengel") or []
    pf = zk.uebersicht_passend(a.stand, a.zl_schnell, a.zl_mehr, a.zu_tag)       # 1.11: Zimmerart, Tier, Boden …
    n_zf = len(a.zl_schnell) + zk.mehr_aktiv({**a.zl_mehr, "maengel": []})
    with a.leiste:
        unfertig = sum(1 for k in alle if k.nicht_fertig)
        unbew = sum(1 for k in alle if k.unbewohnbar and zu[k.zimmer] == "nicht_nutzbar")
        # Die Chips sind zugleich Legende und Filter: links die vier Zustände (zusammen = alle Zimmer), rechts die
        # zwei Markierungen, die auf jedem Zustand liegen können
        kennzahlen([("frei", n["frei"], "frei" + (f" · davon {n['teilweise']} mit 1 Bett" if n["teilweise"] else ""), "ok"),
                    ("geplant", n["geplant"], "geplant", "akzent"), ("belegt", n["belegt"], "belegt", "blau"),
                    ("nicht_nutzbar", n["nicht_nutzbar"], "nicht nutzbar", "neutral")], f,
                   lambda k: a.setzen(zu_filter=f ^ {k}, laden=False),
                   {"frei": f"Bewohnbar, mindestens ein Bett frei: {n['frei'] - n['teilweise']} ganz leer, {n['teilweise']} "
                            "Doppelzimmer mit einem freien Bett (halb gefüllt) – Klick: filtern (mehrere Zustände möglich)",
                    "geplant": "Nur geplant, noch nicht eingezogen (violett) – Klick: filtern",
                    "belegt": "Alle Betten belegt (blau) – Klick: filtern",
                    "nicht_nutzbar": f"Gesperrt laut Gebäudeplan oder wegen eines Mangels unbewohnbar ({unbew}) – gestreift; "
                                     "der Grund steht in der Zimmerkarte – Klick: filtern"})
        ui.element("div").classes("m-trennlinie")
        kennzahlen([("unfertig", unfertig, "nicht bezugsfertig", "warn"), ("maengel", defekt, "mit Mangel", "warn")], f,
                   lambda k: a.setzen(zu_filter=f ^ {k}, laden=False),
                   {"unfertig": "Markierung: Reinigung bis zu diesem Tag offen oder dringender Mangel (Besen an der Kachel) "
                                "– zuteilen geht trotzdem – Klick: nur diese",
                    "maengel": "Markierung: offener Mangel jeder Stufe (Marke „!“) – auch an belegten Zimmern – Klick: nur "
                               "diese"})
        _mangel_menue(a)
        # 1.11: Zimmerfilter wie in der Liste (Einzel-/Doppelzimmer, Tier, Bad über Flur, Boden, Renovierung, Gruppe …)
        with knopf(f"Filter · {n_zf}" if n_zf else "Filter", None, "leise", "filter_alt",
                   "Zimmerart (Einzel-/Doppelzimmer), Tier, Bad über Flur, Boden, Renovierung, Personengruppe …"):
            _filter_menue_inhalt(a)
        if f or mf or n_zf:
            knopf("Zurücksetzen", lambda: a.setzen(zu_filter=frozenset(), zl_schnell=set(), zl_mehr={}, laden=False),
                  "leise", "close")
        # 0.69: EINE Tagesauswahl ‹ Datum › – 0.74: als Kontext gleich hinter dem Titel; 1.82: im Menüband Haus und
        # Stichtag wie im Belegungsplan
        from . import menueband_ui

        if menueband_ui.werkzeuge_oben(a):
            with a.werkzeuge:
                _haus_tag_band(a)
        else:
            _tagwahl_alt(a)
        with knopf("", None, "leise m-kz-mehr", "more_horiz", "Mehr: Drucken, Excel"):
            with ui.menu().props('dark class="m-menue"'):
                was = f"nur „{zk.kachel_text(f, mf)}“" if f or mf else "alle Zimmer"
                ui.menu_item(f"Drucken – {was} (mit Bewohnern)", lambda: _drucken(a, "kachel"))
                ui.menu_item(f"Drucken – {was} (ohne Namen)", lambda: _drucken(a, "kachel_ohne"))
                ui.menu_item(f"Als Excel – {was} mit „frei bis“", lambda: _auswahl_excel(a, True, kachel=True))
                ui.menu_item("Als Excel – ohne Namen", lambda: _auswahl_excel(a, False, kachel=True))
                ui.separator()
                ui.menu_item("Notfallliste drucken – wer ist im Haus? (je Haus, zum Abhaken)", lambda: notfall_drucken(a))
                ui.menu_item("Notfallliste automatisch speichern (wöchentlich, in Ordner) …", lambda: notfall_ablage_panel(a))
                ui.separator()
                ui.menu_item("Gebäudeplan prüfen – warum andere Zahl als in RIOS? …", lambda: gp_pruefen_panel(a))
        knopf("Notfallliste", lambda: notfall_drucken(a), "leise", "emergency",
              "Wer ist laut Plan jetzt im Haus? Je Haus und Etage, mit Abhak-Spalte für den Sammelplatz – zum Drucken")
    with a.inhalt:
        tag_hinweis(a)                              # 1.79
        if pf is not None:
            namen = [zk.MERKMALE.get(x, x) for x in sorted(a.zl_schnell, key=list(zk.MERKMALE).index)
                     if x in zk.MERKMALE]
            frei_pf = sum(1 for k in alle if k.zimmer in pf and zu[k.zimmer] == "frei")
            with ui.element("div").classes("m-ue-filter"):
                ui.icon("filter_alt")
                ui.label(f"Gefiltert: {' · '.join(namen) or 'weitere Filter'}"
                         + (f" (+{n_zf - len(namen)} weitere)" if namen and n_zf > len(namen) else "")
                         + f" – {len(pf)} Zimmer passen, davon {frei_pf} frei am {a.zu_tag:%d.%m.%Y}")
                knopf("Filter aus", lambda: a.setzen(zl_schnell=set(), zl_mehr={**a.zl_mehr, "boeden": [], "merkmale": [],
                                                                                "gruppen": [], "renoviert": "alle",
                                                                                "alle": False}, laden=False),
                      "leise", "close")
        legende()                                   # 1.42: was die Farben und Zeichen bedeuten
        with ui.element("div").classes("m-haeuser"):
            for haus, etagen in haeuser.items():
                with ui.element("section").classes("m-block m-haus"):
                    ui.label(f"Haus {haus}").classes("m-btitel")
                    for etage, ks in etagen.items():
                        with ui.element("div").classes("m-etage"):
                            ui.label(etage).classes("m-zweite m-etage-titel")
                            with ui.element("div").classes("m-kacheln"):
                                for k in ks:
                                    passt = zk.kachel_passt(k.status, k.stufe, k.unbewohnbar, k.arten, f, mf, bool(k.nicht_fertig)) \
                                        and (pf is None or k.zimmer in pf)
                                    kl = f"m-kachel {k.status}" + (" unbew" if k.unbewohnbar else "") + ("" if passt else " aus") \
                                        + (" nn" if zu[k.zimmer] == "nicht_nutzbar" else "") \
                                        + (" strittig" if k.strittig else "") + (" emr" if k.emr else "") \
                                        + (f" g-{k.gruppe}" if k.gruppe else "")      # 1.66: Farbe je Personengruppe
                                    b = ui.element("button").classes(kl)
                                    attr(b, title=("Doppelzimmer: ein Bett belegt bzw. zugeteilt, ein Bett frei\n" if k.status == "teilweise"
                                                   else "") + k.titel)
                                    with b:
                                        ui.label(k.nr)
                                        if k.stufe:
                                            ui.label("!" * k.stufe).classes("m-kachel-m")
                                        if k.nicht_fertig:      # 0.86: Klick auf den Besen → die Liste, aus der er kommt
                                            besen = ui.icon("cleaning_services").classes("m-kachel-u m-kachel-klick")
                                            attr(besen, title=k.nicht_fertig + " – Klick: anzeigen")
                                            besen.on("click.stop", lambda k=k: _besen_oeffnen(a, k))
                                        if k.strittig:
                                            ui.label("?").classes("m-kachel-s")
                                    b.on("click", lambda k=k: karte_oeffnen(a, k.zimmer))


# 1.42: Legende der Zimmerkacheln (Klasse der Probe-Kachel, Zeichen darin, Erklärung)
LEGENDE = (("frei", "", "frei – mindestens ein Bett frei"),
           ("teilweise", "", "Doppelzimmer – ein Bett frei"),
           ("geplant", "", "geplant – Einzug steht bevor"),
           ("belegt g-tn", "", "belegt – Teilnehmende"),                     # 1.66: Farbe je Gruppe
           ("belegt g-uwt", "", "belegt – UWT"),
           ("belegt g-mieter", "", "belegt – Mieter"),
           ("belegt g-gast", "", "belegt – Gäste"),
           ("belegt emr", "", "EMR-Zimmer (schraffiert) – Farbe zeigt, ob belegt"),
           ("nn", "", "gesperrt – geplant laut Gebäudeplan (z. B. Renovierung)"),
           ("nn unbew", "", "unbewohnbar – Mangel (rot = handeln)"))
ZEICHEN = (("!", "offener Mangel (! leicht · !! mittel · !!! dringend)"),
           ("besen", "nicht bezugsfertig – Reinigung offen"),
           ("?", "Gebäudeplan widerspricht der Planung"))


def legende() -> None:
    with ui.element("div").classes("m-zi-legende"):
        ui.label("So lesen:").classes("m-zi-titel").style("font-weight:600")
        for klasse, _z, text in LEGENDE:
            with ui.element("span"):
                with ui.element("span").classes(f"m-kachel {klasse}"):
                    ui.label("101")
                ui.label(text)
        for zeichen, text in ZEICHEN:
            with ui.element("span"):
                if zeichen == "besen":
                    ui.icon("cleaning_services").classes("m-zi-besen")
                else:
                    ui.label(zeichen).classes("m-kachel-m" if zeichen == "!" else "m-kachel-s")
                ui.label(text)


def _besen_oeffnen(a, k):
    """Besen = Reinigung offen (→ Reinigungsliste „Offen – auch ältere“, nur dieses Zimmer) oder dringender Mangel."""
    if k.nicht_fertig.startswith("dringender Mangel"):
        return a.oeffnen("zimmer", ansicht="maengel")
    return a.oeffnen("reinigung", ansicht="liste", rg_zeitraum="offen", rg_filter="offen", rg_zimmer=k.zimmer)


def _maengel(a) -> None:
    zs: list[zk.MZeile] = a.daten
    mf = a.zl_mehr.get("maengel") or []
    with a.leiste:
        n = {st: sum(1 for z in zs if z.stufe == st) for st in (3, 2, 1)}
        kennzahlen([(3, n[3], "nicht bewohnbar", "krit"), (2, n[2], "dringend", "warn"), (1, n[1], "leicht", "neutral")],
                   a.dz_filter, lambda k: a.setzen(dz_filter=None if k == a.dz_filter else k, laden=False))
        a.status_info = f"{sum(len(z.maengel) for z in zs)} offene Mängel in {len(zs)} Zimmern"
        _mangel_menue(a)
        from . import qr_ui

        qr_ui.knopf_leiste(a)
        from .seite_daten import _hochladen

        _hochladen(a, "Erledigte aus FM-Liste", ".xlsx", lambda f: _fm_zurueck(a, f), art="leise")
        # 0.74: eine Hauptaktion rechts außen, Drucken/Excel unter ⋯ (auch Datei → Drucken/Exportieren)
        with knopf("", None, "leise m-kz-mehr", "more_horiz", "Mehr: FM-Bericht, FM-Liste"):
            with ui.menu().props('dark class="m-menue"'):
                ui.menu_item("FM-Bericht drucken", lambda: _fm(a, "druck"))
                ui.menu_item("FM-Liste als Excel", lambda: _fm(a, "excel"))
                ui.menu_item("Liste für Mail kopieren", lambda: _fm(a, "mail"))
                ui.menu_item("FM-Tickets …", lambda: _tickets(a))          # 1.60
        # 1.55: Sammelmail – markierte Mängel, sonst alle hier angezeigten, in EINER Mail an FM
        sichtbar = [(z.zimmer, m[0]) for st in zk.STUFEN for z in zs
                    if z.stufe == st and (a.dz_filter is None or a.dz_filter == st)
                    and zk.mangel_passt(z.stufe, {m[0] for m in z.maengel}, mf) for m in z.maengel]
        a.dz_auswahl &= set(sichtbar)
        zaehler = ui.label().classes("m-zweite")

        def zaehlen():
            n = len(a.dz_auswahl)
            zaehler.set_text(f"{n} markiert" if n else "")
        zaehlen()
        knopf("Sammelmail an FM", lambda: _fm_sammel(a, [e for e in sichtbar if e in a.dz_auswahl] or sichtbar),
              "primaer", "mail", "Eine Mail an FM mit allen markierten Mängeln – ohne Markierung mit allen angezeigten")
    sp = "116px 80px minmax(110px, .7fr) minmax(260px, 2.2fr) 120px 110px 40px"
    try:                                               # 1.60: FM-Ticket je Mangel (neuestes)
        from . import fm_ticket_kern as tk

        tickets = tk.je_mangel(tk.laden())
    except Exception:                                  # noqa: BLE001 – ohne Tickets weiter wie bisher
        tickets = {}
    with a.inhalt:
        qr_ui.bereich(a)
        if not zs:
            leer("Keine offenen Mängel – alle Zimmer in Ordnung.")
            return
        if mf and not any(zk.mangel_passt(z.stufe, {m[0] for m in z.maengel}, mf) for z in zs):
            leer("Kein Zimmer mit dieser Mangelart – Auswahl unter „Mangelart“ ändern.")
        for st, titel in zk.STUFEN.items():
            gruppe = [z for z in zs if z.stufe == st and (a.dz_filter is None or a.dz_filter == st)
                      and zk.mangel_passt(z.stufe, {m[0] for m in z.maengel}, mf)]
            if not gruppe:
                continue
            ui.label(f"{titel} ({len(gruppe)})").classes("m-abschnitt")
            with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                for t in ("", "Zimmer", "Lage", "Mängel", "Heute", "Nächste Anreise", ""):
                    ui.label(t)
            for z in gruppe:
                with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                    with ui.element("div"):
                        badge("unbewohnbar" if z.stufe == 3 else "maengel", {3: "unbewohnbar", 2: "Mängel", 1: "Hinweis"}[z.stufe])
                    n_ = ui.label(z.kurz).classes("m-name m-link")
                    n_.on("click", lambda z=z: karte_oeffnen(a, z.zimmer))
                    ui.label(z.lage).classes("m-zweite")
                    with ui.element("div").classes("m-mliste"):
                        for art, name, stufe, unbew, seit, notiz in z.maengel:
                            with ui.element("div").classes("m-mzeile"):
                                cb = ui.checkbox(value=(z.zimmer, art) in a.dz_auswahl).props("dense dark size=xs")
                                attr(cb, title="Für die Sammelmail an FM markieren")
                                cb.on_value_change(lambda e, k=(z.zimmer, art): (a.dz_auswahl.add(k) if e.value
                                                                                 else a.dz_auswahl.discard(k), zaehlen()))
                                attr(ui.label(f"{'!' * stufe} {name}").classes("m-ptext " + ("m-krit" if unbew else "m-warn" if stufe == 2 else "")),
                                     title=notiz or name)
                                nr_ = tickets.get((z.zimmer, art))
                                if nr_:
                                    tl = ui.label(nr_).classes("m-zweite m-link m-mono").style("font-size:11px")
                                    attr(tl, title="FM-Ticket öffnen")
                                    tl.on("click", lambda nr_=nr_: _ticket(a, nr_))
                                else:
                                    ui.label(f"seit {seit:%d.%m.}").classes("m-zweite")
                                knopf("", lambda z=z, art=art: a.aendern(zk.mangel_setzen, z.zimmer, art, False), "leise", "check",
                                      "Behoben")
                                knopf("", lambda z=z, art=art: _fm_mangel(a, z.zimmer, art),
                                      "leise", "mail", "Mail an FM zu diesem Mangel")
                    ui.label(z.heute).classes("m-zweite")
                    ui.label(f"{z.naechste:%d.%m.%Y}" if z.naechste else "–").classes("m-mono" + (" m-warn" if z.naechste and
                                                                                                  (z.naechste - a.heute).days <= 7 else ""))
                    knopf("", lambda z=z: karte_oeffnen(a, z.zimmer), "leise", "open_in_new", "Zimmerkarte")


async def _fm(a, art: str) -> None:
    import json

    if art == "druck":
        seiten.html_drucken(a, await run.io_bound(zk.fm_bericht_html, a.stand, a.heute), "Maengelbericht_FM")
    elif art == "mail":
        text = await run.io_bound(zk.fm_mailtext, a.stand)
        ui.run_javascript(f"navigator.clipboard.writeText({json.dumps(text)})")
        a.toast("Mängelliste für die Mail kopiert", rueck=False)
    else:
        try:
            text, pfad = await run.io_bound(zk.fm_excel, a.stand, a.heute)
        except Exception as exc:             # noqa: BLE001
            a.toast(f"Nicht gespeichert: {exc}", fehler=True)
            return
        if not seiten._datei_oeffnen(str(pfad)):
            a.toast(f"{text}: {pfad}", rueck=False)
        else:
            a.toast(text, rueck=False)


async def _fm_zurueck(a, dateien) -> None:
    eintraege, fehler = await run.io_bound(zk.fm_erledigte_lesen, dateien[0][0])

    def bauen():
        if fehler:
            for f in fehler[:10]:
                ui.label(f).classes("m-zweite").style("color:var(--orange)")
        if not eintraege:
            ui.label("In der Liste ist nichts als erledigt eingetragen (Spalte „erledigt am“).").classes("m-ptext")
            return
        ui.label(f"{len(eintraege)} offene Mängel sind laut FM erledigt:").classes("m-ptext")
        for zid, art, tag, bem in eintraege[:60]:
            from belegung import maengel as mg

            ui.label(f"{zkurz(zid)}: {mg.NAMEN.get(art, art)} – erledigt {tag:%d.%m.%Y}" + (f" ({bem})" if bem else "")
                     ).classes("m-zweite")

        async def los():
            if await a.aendern(zk.fm_erledigte_uebernehmen, eintraege):
                a.panel_zu()

        with ui.element("div").classes("m-paktionen"):
            knopf("Als behoben übernehmen", los, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")

    a.panel("Erledigte aus der FM-Liste", bauen)


# =======================================================================================
# Person in dieses Zimmer: aus den Anreisen ohne Zimmer wählen oder neu anlegen
# =======================================================================================

GESCHLECHT = {"": "unbekannt", "m": "männlich", "w": "weiblich", "d": "divers"}


def gewaehlter_tag(a) -> date:
    """1.11: In der Übersicht gewählter Tag (z. B. 10.12.) als Vorschlag für Anreise, Auszug, Reinigung –
    nur wenn man auf Zimmer & Haus → Übersicht ist und der Tag nicht in der Vergangenheit liegt, sonst heute."""
    tag = getattr(a, "zu_tag", None)
    if (isinstance(tag, date) and tag > a.heute and getattr(a, "seite", "") == "zimmer"
            and a.ansicht_von("zimmer", "uebersicht") == "uebersicht"):
        return tag
    return a.heute


async def person_hinzu_panel(a, k: zk.Karte) -> None:
    ab = gewaehlter_tag(a)
    kandidaten = await run.io_bound(zk.kandidaten, a.stand, k.zimmer, a.heute, 8 + (ab - a.heute).days // 7)

    def bauen():
        knopf("Zurück zur Zimmerkarte", lambda: karte_oeffnen(a, k.zimmer), "leise", "arrow_back")
        if kandidaten:
            ui.label("Aus den Anreisen – noch ohne Zimmer").classes("m-ktitel")
            ui.label("Diese Personen dürfen hier wohnen und das Zimmer ist in ihrem Zeitraum frei.").classes("m-ptext")
            for c in kandidaten[:12]:
                with ui.element("div").classes("m-kandidat"):
                    with ui.element("div"):
                        with ui.element("div").classes("m-namezeile"):
                            ui.label(c.name).classes("m-name")
                            if c.schluessel in a.neu:
                                from .ui_bausteine import badge_neu

                                badge_neu(a.neu[c.schluessel])
                        ui.label(f"{c.zweite} · {c.zeit}" + (" · passt am besten" if c.vorschlag else "")).classes("m-zweite")
                    knopf("Hier einziehen", lambda c=c: _nach(a, _zuweisen, c.schluessel, k.zimmer, zimmer=k.zimmer),
                          "gruen" if c.vorschlag else "", "login")
            if len(kandidaten) > 12:
                ui.label(f"… und {len(kandidaten) - 12} weitere – unter Anreisen → Zuteilen.").classes("m-zweite")
        ui.label("Neue Person anlegen").classes("m-ktitel")
        ui.label("Für Nachmeldungen, Gäste oder Mieter: die Person wird angelegt und gleich in dieses Zimmer geplant "
                 "(Rückgängig nimmt beides zurück).").classes("m-ptext")
        name = ui.input("Name (Nachname, Vorname)").classes("m-feld").props("dense outlined dark autofocus")
        gr = ui.select(zk.GRUPPEN_NEU, value="Reha", label="Gruppe").classes("m-feld").props(
            'dense outlined dark popup-content-class="m-popup"')
        attr(gr, title="Bestimmt, welche Zimmer erlaubt sind (z. B. Gast nur Gästezimmer, Mieter nur Haus 6)")
        with ui.element("div").classes("m-zweispaltig"):
            von = ui.input("Anreise", value=ab.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            bis = ui.input("Abreise", value=(ab + timedelta(days=28)).isoformat()).classes("m-feld").props(
                "dense outlined dark type=date")
        with ui.element("div").classes("m-zweispaltig"):
            ge = ui.select(GESCHLECHT, value="", label="Geschlecht").classes("m-feld").props(
                'dense outlined dark popup-content-class="m-popup"')
            tier = ui.checkbox("kommt mit Tier").props("dark dense")
        bem = ui.input("Bemerkung (optional)", placeholder="z. B. Maßnahme FIAE, Hospitation, barrierefrei").classes(
            "m-feld").props("dense outlined dark")
        tn = ui.input("TN-ID (optional)").classes("m-feld").props("dense outlined dark")

        async def speichern():
            try:
                d_von, d_bis = date.fromisoformat(von.value), date.fromisoformat(bis.value)
            except (TypeError, ValueError):
                a.toast("Bitte An- und Abreise wählen.", fehler=True)
                return
            if await a.aendern(zk.person_ins_zimmer, k.zimmer, name.value or "", "", gr.value or "",
                               d_von, d_bis, ge.value or "", bool(tier.value), bem.value or "", tn.value or ""):
                await karte_oeffnen(a, k.zimmer)

        with ui.element("div").classes("m-paktionen"):
            knopf(f"Anlegen und in {k.kurz} einplanen", speichern, "primaer", "person_add")
            knopf("Abbrechen", lambda: karte_oeffnen(a, k.zimmer), "leise")

    a.panel(f"Person in Zimmer {k.kurz}", bauen, breit=True)


def _zuweisen(schluessel: str, zimmer: str) -> str:
    from . import kern

    return kern.zuweisen(schluessel, zimmer)



def _zimmer_neu(a) -> None:
    from .seite_einstellungen import zimmer_neu_panel

    zimmer_neu_panel(a)


async def _fm_mangel(a, zimmer: str, art: str) -> None:
    """1.37: Mail an FM direkt am Mangel. 1.55: vollständiger Auftrag (Zimmer, Lage, Mangel, Dringlichkeit, gemeldet am,
    Beschreibung, Zimmer heute, nächste Anreise als Frist); ein Fehler erscheint als Hinweis statt still zu bleiben."""
    import logging

    from . import benutzer_kern
    from .seite_heute import fm_mail

    try:
        try:
            wer = benutzer_kern.anzeige()
        except Exception:                      # noqa: BLE001
            wer = ""
        vorlage = await run.io_bound(zk.fm_auftrag, a.stand, zimmer, art, a.heute, wer)
        fm_mail(a, vorlage=vorlage, ticket=[(zimmer, art)], ticket_zimmer=[_kurz_von(a, zimmer)])
    except Exception as exc:                   # noqa: BLE001
        logging.getLogger(__name__).exception("Mail an FM")
        a.toast(f"Mail an FM konnte nicht geöffnet werden: {exc}", fehler=True)


async def _ticket(a, nr: str) -> None:
    from . import fm_ticket_ui

    await fm_ticket_ui.ticket_panel(a, nr)


async def _tickets(a) -> None:
    from . import fm_ticket_ui

    await fm_ticket_ui.liste_panel(a)


def _kurz_von(a, zid: str) -> str:
    z = a.stand.lage.zimmer.get(zid) if a.stand is not None else None
    return z.kurz if z is not None else zid.removeprefix("GS-")


async def _fm_sammel(a, eintraege: list[tuple[str, str]]) -> None:
    """1.55: Sammelmail an FM – mehrere Mängel in EINER Mail, je Mangel alle Angaben, nach Dringlichkeit und Frist."""
    import logging

    from . import benutzer_kern
    from .seite_heute import fm_mail

    if not eintraege:
        a.toast("Keine offenen Mängel in dieser Ansicht.", fehler=True)
        return
    try:
        try:
            wer = benutzer_kern.anzeige()
        except Exception:                      # noqa: BLE001
            wer = ""
        vorlage = await run.io_bound(zk.fm_sammelauftrag, a.stand, eintraege, a.heute, wer)

        async def nach():                      # gesendet/geöffnet: Markierung zurücksetzen
            a.dz_auswahl.clear()
            await a.setzen(laden=False)
        fm_mail(a, vorlage=vorlage, nach=nach, ticket=list(eintraege),
                ticket_zimmer=sorted({_kurz_von(a, z) for z, _art in eintraege}))
    except Exception as exc:                   # noqa: BLE001
        logging.getLogger(__name__).exception("Sammelmail an FM")
        a.toast(f"Sammelmail an FM konnte nicht geöffnet werden: {exc}", fehler=True)


async def _ta_panel(a, schluessel: str, name: str, zusatz: str = "") -> None:
    from . import teilnehmer_akte_ui                    # 1.81

    await teilnehmer_akte_ui.panel(a, schluessel, name, zusatz)


def _abwesend(a, name: str, zimmer: str) -> None:
    from . import haus_ui                               # 1.85

    haus_ui.abwesend_panel(a, name, zimmer)
