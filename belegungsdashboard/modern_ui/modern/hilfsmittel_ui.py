"""1.92: Programm „Hilfsmittel“ (über *Programme* oben rechts) – Übersicht, Geräte, Ausgaben, Bedarf & Reservierungen.
Daten und Regeln: ``hilfsmittel_kern``."""

from __future__ import annotations

from datetime import date, timedelta

from nicegui import run, ui

from . import hilfsmittel_kern as hk
from .ui_bausteine import attr, kennzahlen, knopf, leer

ANSICHTEN = {"uebersicht": "Start", "geraete": "Geräte", "ausgaben": "Ausgaben", "bedarf": "Bedarf & Reservierungen",
             "handy": "Handy & Etiketten"}                     # 3.4
PROP = 'dense outlined dark options-dense popup-content-class="m-popup"'
FARBE = {"verfuegbar": "ok", "ausgegeben": "blau", "aufbereitung": "warn", "defekt": "krit", "ausgesondert": ""}


def _datum(wert) -> date | None:
    try:
        return date.fromisoformat(str(wert)) if wert else None
    except ValueError:
        return None


def _d(s: str) -> str:
    x = _datum(s)
    return f"{x:%d.%m.%Y}" if x else "–"


def _kurz(z: str) -> str:
    from .kern import kurz

    return kurz(z) if z else ""


def _namen() -> list[str]:
    """Namen aus der Anreiseliste (alle – auch Pendler) und – 3.4 – der Teilnehmerliste als Vorschläge; freie Eingabe
    bleibt möglich."""
    namen: set[str] = set()
    try:
        from belegung import anreiseliste

        personen, _ = anreiseliste.laden()
        namen |= {p.name for p in personen if p.name}
    except Exception:                                     # noqa: BLE001 – Vorschläge sind Komfort
        pass
    try:
        from . import teilnehmer_kern as tk

        namen |= {p.name for p in tk.personen() if p.name}
    except Exception:                                     # noqa: BLE001
        pass
    return sorted(namen, key=str.lower)


# ---- Seite ----------------------------------------------------------------------------------------------------------

def daten(a) -> None:
    d = hk.laden()
    try:
        inv = hk.im_inventar()                          # 1.97: in INNternat auf Zimmer verteilte Hilfsmittel (nur lesen)
    except Exception:                                   # noqa: BLE001 – Inventar ist Zusatz
        inv = []
    from . import hilfsmittel_handy as hh
    from . import teilnehmer_kern as tk

    a.daten = {"d": d, "kz": hk.kennzahlen(a.heute, d), "verf": hk.verfuegbar(d),
               "bedarf": hk.bedarf(a.stand, a.heute, 14, d=d) if a.stand is not None else [], "inventar": inv,
               "pruefen": hh.zu_pruefen(d), "tn": tk.laden()}                     # 3.4
    from . import namen_abgleich as nm

    try:                                                # 4.0: Namen der Ausgaben ↔ Teilnehmerliste (Pivot)
        a.daten["namen"] = nm.vorschlaege(a.heute, d)
    except Exception:                                   # noqa: BLE001 – Zusatz
        a.daten["namen"] = []
    from . import hilfsmittel_ende as he

    try:                                                # 4.6: Maßnahme endet/beendet → zurückholen
        a.daten["ende"] = he.hinweise(a.heute, d, tk.personen(a.daten["tn"]))
    except Exception:                                   # noqa: BLE001 – Zusatz
        a.daten["ende"] = []


def zeichnen(a) -> None:
    ansicht = a.ansicht_von("hilfsmittel", "uebersicht")
    # 1.96: Knöpfe direkt über dem Inhalt (keine zusätzliche Registerkarte) – wie ein eigenes Programm
    with a.inhalt, ui.element("div").classes("m-paktionen").style("padding:10px 16px 0;align-items:center"):
        if ansicht == "geraete":
            knopf("Neues Gerät", lambda: geraet_panel(a, None), "primaer", "add")
            from .seite_daten import _hochladen

            _hochladen(a, "Inventarliste einlesen", ".xlsx,.xlsm,.csv", lambda f: import_panel(a, f), False, "")  # 2.1
            knopf("Namen vereinheitlichen", lambda: namen_panel(a), "", "merge_type",
                  "Gleiche Geräte mit verschiedenen Namen zusammenführen")
            knopf("Als CSV speichern", lambda: csv_speichern(a), "", "download")
        elif ansicht == "ausgaben":
            knopf("Ausgeben", lambda: ausgabe_panel(a), "primaer", "volunteer_activism")
        elif ansicht == "bedarf":
            knopf("Neue Reservierung", lambda: anfrage_panel(a), "primaer", "event_available")
    with a.inhalt, ui.element("div").style("padding:8px 16px 24px"):
        {"uebersicht": _uebersicht, "geraete": _geraete, "ausgaben": _ausgaben, "bedarf": _bedarf,
         "handy": _handy}.get(ansicht, _uebersicht)(a)


def _uebersicht(a) -> None:
    kz, d = a.daten["kz"], a.daten["d"]
    kennzahlen([("verfuegbar", kz["verfuegbar"], "verfügbar", "ok"), ("ausgegeben", kz["ausgegeben"], "ausgegeben", "blau"),
                ("aufbereitung", kz["aufbereitung"], "in Aufbereitung", "warn" if kz["aufbereitung"] else "neutral"),
                ("ueberfaellig", kz["ueberfaellig"], "überfällig", "krit" if kz["ueberfaellig"] else "neutral"),
                ("pruefung", kz["pruefung"], "Prüfung fällig", "warn" if kz["pruefung"] else "neutral"),
                ("reservierungen", kz["reservierungen"], "Reservierungen", "akzent")],
               bei_klick=lambda k: a.oeffnen("hilfsmittel", ansicht={"verfuegbar": "geraete", "aufbereitung": "geraete",
                                                                        "pruefung": "geraete", "reservierungen": "bedarf"
                                                                        }.get(k, "ausgaben")))
    with ui.element("div").classes("m-zweispaltig").style("align-items:start;gap:24px"):
        with ui.element("div"):
            ui.label("Zu tun").classes("m-abschnitt")
            leer_ = True
            if nv := a.daten.get("namen"):                       # 4.0
                leer_ = False
                n1 = sum(1 for v in nv if v.eindeutig is not None)
                _zeile(a, f"{len(nv)} Namen bei Ausgaben nicht mit der Teilnehmerliste abgeglichen",
                       f"{n1} eindeutig zuzuordnen · z. B. „{nv[0].ausgabe.name}“", "warn", "Abgleichen",
                       lambda: namen_panel_abgleich(a))
            for b in a.daten.get("pruefen", [])[:8]:            # 3.4: Handy-Buchungen, die jemand klären muss
                leer_ = False
                _zeile(a, f"Handy: {b.get('nr')} {b.get('art', '')} – {b.get('grund')}",
                       f"{_zeit_text(b.get('zeit'))} · {b.get('wer') or 'Handy'} · {hh_aktion(b)}"
                       + (f" · „{b.get('person')}“" if b.get("person") else "") + f" · {b.get('text')}", "warn",
                       "Geklärt", lambda b=b: a.aendern_leicht(_hh().erledigen, b["id"], a.heute))
            mit_hinweis = set()
            for h in a.daten.get("ende", []):                   # 4.6: Maßnahmeende (Cubes) bzw. Abbruch (Mail)
                leer_ = False
                mit_hinweis.add(h.ausgabe.id)
                quelle = he_quelle(h)
                if h.art == "frueher":
                    _zeile(a, h.text, f"{quelle} · bitte prüfen (Abbruch?)", "warn",
                           f"Rückgabe auf {h.ende:%d.%m.} setzen",
                           lambda h=h: a.aendern_leicht(_he().rueckgabe_setzen, h.ausgabe.id, h.ende))
                else:
                    _zeile(a, h.text, quelle + (f" · {_kurz(h.ausgabe.zimmer)}" if h.ausgabe.zimmer else ""),
                           "krit" if h.art == "beendet" else "warn", "Zurück erhalten",
                           lambda x=h.ausgabe: rueckgabe_panel(a, x))
            for x in hk.ueberfaellig(a.heute, d):
                if x.id in mit_hinweis:
                    continue
                leer_ = False
                _zeile(a, f"Überfällig: {x.art} bei {x.name}", f"zurück bis {_d(x.bis)}" + (
                    f" · {_kurz(x.zimmer)}" if x.zimmer else ""), "krit", "Zurück erhalten",
                    lambda x=x: rueckgabe_panel(a, x))
            for b in a.daten["bedarf"]:
                if b.fehlt and b.anreise <= a.heute + timedelta(days=7):
                    leer_ = False
                    _zeile(a, f"{', '.join(b.fehlt)} für {b.name}",
                           ("im Haus" if b.im_haus else f"Anreise {b.anreise:%d.%m.}") + (
                               f" · {_kurz(b.zimmer)}" if b.zimmer else "") + " · laut Anreiseliste", "warn", "Ausgeben",
                           lambda b=b: ausgabe_panel(a, b.fehlt[0], b.name, b.zimmer, b.abreise, "Internat"))
            for f in hk.anfragen(d):
                if f.offen and (_datum(f.ab) or a.heute) <= a.heute + timedelta(days=7):
                    leer_ = False
                    _zeile(a, f"Reserviert: {f.art} für {f.name}", f"ab {_d(f.ab)} · {f.gruppe}", "akzent", "Ausgeben",
                           lambda f=f: ausgabe_panel(a, f.art, f.name, f.zimmer, _datum(f.bis), f.gruppe, f.id))
            o = hk.offen_je_geraet(d)
            for g in hk.geraete(d):
                if hk.status(g, o) == "aufbereitung":
                    leer_ = False
                    _zeile(a, f"{g.nr} {g.art} aufbereiten", "nach der Rückgabe reinigen/desinfizieren", "warn",
                           "Aufbereitet", lambda g=g: _zustand(a, g.id, "verfuegbar"))
            for g in hk.pruefung_faellig(a.heute, d):
                leer_ = False
                _zeile(a, f"Prüfung {g.nr} {g.art}", f"fällig {_d(g.pruef_bis)}", "warn", "Geprüft",
                       lambda g=g: pruefung_panel(a, g))
            if leer_:
                leer("Nichts zu tun – alles ausgegeben, zurück und geprüft.")
        with ui.element("div"):
            ui.label("Verfügbar je Art").classes("m-abschnitt")
            sp = "minmax(150px,1fr) 70px 80px 80px 90px"
            in_zimmern = {}
            for x in a.daten.get("inventar", []):
                in_zimmern[x["art"]] = in_zimmern.get(x["art"], 0) + x["verteilt"]
            with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                for t in ("Hilfsmittel", "Bestand", "ausgegeben", "verfügbar", "in Zimmern"):
                    ui.label(t)
            arten = list(dict.fromkeys(list(a.daten["verf"]) + list(in_zimmern)))
            for art in arten:
                bestand, aus, verf = a.daten["verf"].get(art, (0, 0, 0))
                fest = in_zimmern.get(art, 0)
                if not bestand and not aus and not fest:
                    continue
                with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                    ui.label(art).classes("m-name")
                    ui.label(str(bestand)).classes("m-mono")
                    ui.label(str(aus)).classes("m-mono")
                    ui.label(str(verf)).classes("m-mono" + (" m-warn" if verf <= 0 and bestand else ""))
                    attr(ui.label(str(fest) if fest else "–").classes("m-mono"),
                         title="Fest in Internatszimmern (INNternat › Zimmer & Haus › Inventar)")
            if in_zimmern:
                ui.label("„in Zimmern“: im INNternat-Inventar fest auf Internatszimmer verteilt – Liste unter "
                         "„Geräte“.").classes("m-zweite").style("white-space:normal")
            if not any(b or x for b, x, _v in a.daten["verf"].values()) and not in_zimmern:
                leer("Noch keine Geräte – unter „Geräte“ → „Neues Gerät“ anlegen.")


def _hh():
    from . import hilfsmittel_handy as hh

    return hh


def _he():
    from . import hilfsmittel_ende as he

    return he


def he_quelle(h) -> str:
    """4.6: woher das Ende kommt."""
    if h.quelle == "mail":
        return "Abbruch laut Mail"
    return "laut Teilnehmerliste (Cubes)"


def hh_aktion(b: dict) -> str:
    return _hh().AKTIONEN.get(b.get("aktion", ""), b.get("aktion_text") or "?")


def _zeit_text(iso: str | None) -> str:
    try:
        from datetime import datetime

        return f"{datetime.fromisoformat(str(iso)):%d.%m. %H:%M}"
    except (TypeError, ValueError):
        return str(iso or "")


def _zeile(a, titel: str, zweite: str, farbe: str, knopf_text: str, aktion) -> None:
    with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr auto"):
        with ui.element("div"):
            ui.label(titel).classes("m-name" + (" m-warn" if farbe == "krit" else ""))
            ui.label(zweite).classes("m-zweite")
        knopf(knopf_text, aktion, "primaer" if farbe in ("krit", "warn") else "", "")


async def _zustand(a, gid: str, zustand: str) -> None:
    await a.aendern_leicht(hk.zustand_setzen, gid, zustand)


def _geraete(a) -> None:
    d = a.daten["d"]
    o = hk.offen_je_geraet(d)
    filt = getattr(a, "hm_filter", {"art": "", "zustand": "", "text": ""})
    gs = hk.geraete(d)
    arten = sorted({g.art for g in gs})
    with ui.element("div").style("display:grid;grid-template-columns:220px 240px minmax(200px,320px);gap:10px;"
                                 "margin-bottom:8px"):
        art = ui.select({"": "alle Arten", **{x: x for x in arten}}, value=filt["art"] if filt["art"] in arten else "",
                        label="Art").classes("m-feld").props(PROP)
        zst = ui.select({"": "alle (ohne ausgesondert)", **hk.ZUSTAENDE, "pruefung": "Prüfung fällig"},
                        value=filt["zustand"], label="Zustand").classes("m-feld").props(PROP)
        such = ui.input("Nr., Bezeichnung, Ort, Name", value=filt["text"]).classes("m-feld").props(
            "dense outlined dark clearable debounce=300")

    def neu():
        a.hm_filter = {"art": art.value or "", "zustand": zst.value or "", "text": such.value or ""}
        liste.refresh()
    for el in (art, zst, such):
        el.on_value_change(lambda _e: neu())

    @ui.refreshable
    def liste():
        f = getattr(a, "hm_filter", filt)
        t = (f["text"] or "").lower()
        zeigen = []
        for g in sorted(gs, key=lambda g: g.nr):
            s = hk.status(g, o)
            if f["art"] and g.art != f["art"]:
                continue
            if f["zustand"] == "pruefung":
                if not g.pruefung_faellig(a.heute):
                    continue
            elif f["zustand"] and s != f["zustand"]:
                continue
            elif not f["zustand"] and s == "ausgesondert":
                continue
            wer = o[g.id].name if g.id in o else ""
            if t and t not in " ".join((g.nr, g.art, g.bezeichnung, g.ort, wer)).lower():
                continue
            zeigen.append((g, s, wer))
        if not gs:
            leer("Noch keine Geräte – „Neues Gerät“ legt eins (oder gleich mehrere) an.")
            return
        if not zeigen:
            leer("Kein Gerät passt zum Filter.")
            return
        sp = "90px minmax(130px,1fr) minmax(120px,1fr) minmax(150px,170px) 130px minmax(140px,1fr) 110px"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for x in ("Nr.", "Art", "Bezeichnung", "Lagerort", "Zustand", "bei", "Prüfung"):
                ui.label(x)
        for g, s, wer in zeigen:
            with ui.element("div").classes("m-raster m-zeile m-klickbar").style(f"grid-template-columns:{sp}") as z:
                ui.label(g.nr).classes("m-mono m-link")
                ui.label(g.art).classes("m-name")
                ui.label(g.bezeichnung or "–").classes("m-zweite")
                ui.label(g.ort or "–").classes("m-zweite")
                ui.label(hk.ZUSTAENDE.get(s, s)).classes(f"m-pille {FARBE.get(s, '')}")
                ui.label(wer or "–").classes("m-zweite")
                ui.label(_d(g.pruef_bis)).classes("m-mono" + (" m-warn" if g.pruefung_faellig(a.heute) else ""))
            attr(z, title="Gerät öffnen: ändern, ausgeben, Zustand, Verlauf")
            z.on("click", lambda g=g: geraet_panel(a, g))
        ui.label(f"{len(zeigen)} von {len(gs)} Geräten").classes("m-zweite").style("margin-top:6px")
    liste()
    ui.label("Inventarliste aus dem Ordner").classes("m-abschnitt")      # 3.8
    from .seite_daten import pivot_ordner_zeile

    pivot_ordner_zeile(a)
    _inventar_abschnitt(a)


def _inventar_abschnitt(a) -> None:
    """1.97: Hilfsmittel, die in INNternat (Zimmer & Haus › Inventar) fest auf Internatszimmer verteilt sind – nur
    lesen; geändert wird im INNternat-Inventar."""
    inv = a.daten.get("inventar") or []
    ui.label("In Internatszimmern (aus dem INNternat-Inventar)").classes("m-abschnitt")
    if not inv:
        leer("Im INNternat-Inventar ist kein Hilfsmittel auf Zimmer verteilt (Kategorie „Hilfsmittel“ oder ein Name "
             "wie Duschhocker, Rollator …).")
        return
    sp = "minmax(160px,1fr) 90px 90px minmax(200px,2fr)"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for t in ("Gegenstand", "Bestand", "in Zimmern", "Zimmer"):
            ui.label(t)
    for x in inv:
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(x["name"]).classes("m-name")
            ui.label("–" if x["bestand"] is None else str(x["bestand"])).classes("m-mono")
            ui.label(str(x["verteilt"])).classes("m-mono")
            z = ", ".join(_kurz(zid) + (f" ({n}×)" if n > 1 else "") for zid, n in x["zimmer"]) or "noch keinem Zimmer"
            attr(ui.label(z).classes("m-zweite"), title=z)
    ui.label("Ändern im INNternat: Programme → INNternat → Zimmer & Haus → Inventar.").classes("m-zweite")


def _ausgaben(a) -> None:
    d = a.daten["d"]
    nur = getattr(a, "hm_nur_offen", True)
    sw = ui.switch("nur noch nicht zurück", value=nur).props("dense color=primary")

    async def umschalten(e):
        a.hm_nur_offen = bool(e.value)
        await a.laden(voll=False)
    sw.on_value_change(umschalten)
    if nv := a.daten.get("namen"):                       # 4.0
        with ui.element("div").classes("m-paktionen").style("margin:6px 0"):
            knopf(f"Namen mit der Teilnehmerliste abgleichen ({len(nv)})", lambda: namen_panel_abgleich(a), "primaer",
                  "how_to_reg", "Kurzformen wie „Fr. Muster“ der richtigen Person aus dem Pivot zuordnen")
    nrs = {g.id: g.nr for g in hk.geraete(d)}
    zeigen = [x for x in hk.ausgaben(d) if x.offen or not nur]
    if not zeigen:
        leer("Keine Hilfsmittel ausgegeben." if nur else "Noch keine Ausgaben.")
        return
    sp = "minmax(160px,1.2fr) 90px minmax(160px,1.3fr) 110px 100px 170px auto"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
        for t in ("Hilfsmittel", "Nr.", "an", "Gruppe", "seit", "zurück bis", ""):
            ui.label(t)
    for x in sorted(zeigen, key=lambda x: (not x.ueberfaellig(a.heute), not x.offen, x.bis or "9999", x.aus)):
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(x.art).classes("m-name")
            ui.label(nrs.get(x.geraet, "–")).classes("m-mono")
            ui.label(x.name + (f" · {_kurz(x.zimmer)}" if x.zimmer else "")).classes("m-zweite")
            ui.label(x.gruppe).classes("m-zweite")
            ui.label(_d(x.aus)).classes("m-mono")
            if x.offen:
                ui.label(_d(x.bis) + (" · überfällig" if x.ueberfaellig(a.heute) else "")
                         + {"massnahme": " · Maßnahmeende", "mail": " · Abbruch"}.get(x.bis_quelle, "")).classes(
                    "m-mono" + (" m-warn" if x.ueberfaellig(a.heute) else ""))
            else:
                ui.label(f"zurück {_d(x.zurueck)}").classes("m-zweite")
            with ui.element("div").classes("m-paktionen").style("margin:0;flex-wrap:nowrap"):
                if x.offen:
                    knopf("Zurück erhalten", lambda x=x: rueckgabe_panel(a, x), "primaer", "keyboard_return")
                knopf("", lambda x=x: beleg(a, x.id), "leise", "print", "Ausgabebeleg zum Unterschreiben drucken")


def _bedarf(a) -> None:
    d = a.daten["d"]
    ui.label("Laut Anreiseliste (im Haus und nächste 14 Tage)").classes("m-abschnitt")
    liste = a.daten["bedarf"]
    if a.stand is None:
        leer("Ohne geladenen Belegungsplan kein Bedarf aus der Anreiseliste.")
    elif not liste:
        leer("Kein Hilfsmittel-Bedarf in der Anreiseliste.")
    for b in liste:
        with ui.element("div").classes("m-strittig" if b.fehlt else "m-plan-u"):
            ui.label(f"{b.name}" + (f" · {_kurz(b.zimmer)}" if b.zimmer else " · ohne Zimmer")).classes("m-name")
            ui.label(("im Haus" if b.im_haus else f"Anreise {b.anreise:%d.%m.%Y}")
                     + (f" · Abreise {b.abreise:%d.%m.%Y}" if b.abreise else "") + f" · „{b.text}“").classes(
                "m-zweite").style("white-space:normal")
            with ui.element("div").classes("m-paktionen"):
                for art in b.arten:
                    if art in b.ausgegeben:
                        ui.label(f"✓ {art} ausgegeben").classes("m-pille ok")
                    else:
                        knopf(f"{art} ausgeben", lambda art=art, b=b: ausgabe_panel(a, art, b.name, b.zimmer, b.abreise,
                                                                                     "Internat"), "primaer",
                              "volunteer_activism")
    ui.label("Reservierungen").classes("m-abschnitt")
    offen = sorted((f for f in hk.anfragen(d) if f.offen), key=lambda f: f.ab)
    if not offen:
        leer("Keine offenen Reservierungen – „Neue Reservierung“ für Pendler, Mitarbeitende oder Gäste.")
    for f in offen:
        frei = a.daten["verf"].get(f.art, (0, 0, 0))[2]
        with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr auto"):
            with ui.element("div"):
                ui.label(f"{f.art} für {f.name}").classes("m-name")
                ui.label(f"ab {_d(f.ab)}" + (f" bis {_d(f.bis)}" if f.bis else "") + f" · {f.gruppe}"
                         + (f" · {f.notiz}" if f.notiz else "") + f" · {frei} frei").classes(
                    "m-zweite" + (" m-warn" if frei <= 0 else ""))
            with ui.element("div").classes("m-paktionen").style("margin:0;flex-wrap:nowrap"):
                knopf("Ausgeben", lambda f=f: ausgabe_panel(a, f.art, f.name, f.zimmer, _datum(f.bis), f.gruppe, f.id),
                      "primaer", "volunteer_activism")

                async def erledigt(f=f):
                    await a.aendern_leicht(hk.anfrage_erledigen, f.id, a.heute)
                knopf("Erledigt", erledigt, "leise", "check")


# ---- Formulare ------------------------------------------------------------------------------------------------------

async def ausgabe_panel(a, art: str = "", name: str = "", zimmer: str = "", bis: date | None = None,
                        gruppe: str = "Internat", anfrage: str = "", geraet: str = "") -> None:
    d = await run.io_bound(hk.laden)
    namen = await run.io_bound(_namen)
    gs = hk.geraete(d)
    o = hk.offen_je_geraet(d)
    arten = list(dict.fromkeys(hk.ARTEN + [g.art for g in gs]))
    if geraet:
        art = next((g.art for g in gs if g.id == geraet), art)
    if not art:                                       # ohne Vorgabe: die erste Art, von der etwas frei ist
        art = next((x for x in arten if any(g.art == x and hk.status(g, o) == "verfuegbar" for g in gs)), "")

    def bauen():
        ui.label("Gerät wählen oder „automatisch“ (das freie Gerät mit der niedrigsten Nummer). Ist keins frei, wird "
                 "die Ausgabe trotzdem eingetragen – z. B. für ein Leihgerät.").classes("m-ptext")
        a_ = ui.select(arten, value=art or arten[0], label="Hilfsmittel", new_value_mode="add-unique",
                       with_input=True).classes("m-feld").props(PROP)
        g_ = ui.select({"": "automatisch"}, label="Gerät", value="").classes("m-feld").props(PROP)

        def geraete_zeigen():
            fs = [g for g in gs if g.art == a_.value and hk.status(g, o) == "verfuegbar"]
            opt = {"": f"automatisch ({len(fs)} frei)"}
            opt.update({g.id: f"{g.nr}" + (f" · {g.bezeichnung}" if g.bezeichnung else "") + (f" · {g.ort}" if g.ort else "")
                        for g in sorted(fs, key=lambda g: g.nr)})
            g_.set_options(opt, value=geraet if geraet in opt else "")
        a_.on_value_change(lambda _e: geraete_zeigen())
        geraete_zeigen()
        n_ = ui.select(namen, value=name or None, label="An (Name)", new_value_mode="add-unique", with_input=True,
                       clearable=True).classes("m-feld").props(PROP)
        if name and name not in namen:
            n_.set_options([name] + namen, value=name)
        with ui.element("div").classes("m-zweispaltig"):
            gr = ui.select(hk.GRUPPEN, value=gruppe if gruppe in hk.GRUPPEN else "Internat", label="Gruppe").classes(
                "m-feld").props(PROP)
            zopt = {"": "– ohne Zimmer –"}
            if a.stand is not None:
                from .haus_ui import _zimmer_optionen

                zopt = _zimmer_optionen(a)
            zi = ui.select(zopt, value=zimmer if zimmer in zopt else "", label="Zimmer", with_input=True).classes(
                "m-feld").props(PROP)
        with ui.element("div").classes("m-zweispaltig"):
            am = ui.input("Ausgegeben am", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            bi = ui.input("Zurück bis (z. B. Abreise)", value=bis.isoformat() if bis else "").classes("m-feld").props(
                "dense outlined dark type=date")
        no = ui.input("Bemerkung").classes("m-feld").props("dense outlined dark")
        drucken = ui.checkbox("Ausgabebeleg zum Unterschreiben drucken", value=False)

        async def los():
            if await a.aendern_leicht(hk.ausgeben, a_.value or "", n_.value or "", zi.value or "", _datum(am.value) or a.heute,
                               _datum(bi.value), no.value or "", g_.value or "", gr.value or "Internat", anfrage):
                if drucken.value:
                    neu = await run.io_bound(hk.ausgaben)
                    if neu:
                        beleg(a, neu[-1].id)
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Ausgeben", los, "primaer", "volunteer_activism")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Hilfsmittel ausgeben", bauen)


def rueckgabe_panel(a, x: hk.Ausgabe) -> None:
    def bauen():
        ui.label(f"{x.art} von {x.name}" + (f" · {_kurz(x.zimmer)}" if x.zimmer else "")).classes("m-name")
        ui.label(f"ausgegeben {_d(x.aus)}" + (f" · zurück bis {_d(x.bis)}" if x.bis else "")).classes("m-zweite")
        am = ui.input("Zurück am", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
        z = ui.radio({"aufbereitung": "zur Aufbereitung (reinigen/desinfizieren)", "verfuegbar": "sofort wieder verfügbar",
                      "defekt": "defekt"}, value="aufbereitung").props("dense")

        async def los():
            if await a.aendern_leicht(hk.zuruecknehmen, x.id, _datum(am.value) or a.heute, z.value):
                a.panel_zu()
        ui.label("Rückgabedatum ändern statt zurücknehmen:").classes("m-zweite").style("margin-top:12px")
        bi = ui.input("Zurück bis", value=x.bis).classes("m-feld").props("dense outlined dark type=date")

        async def verlaengern():
            if await a.aendern_leicht(hk.verlaengern, x.id, _datum(bi.value)):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Zurück erhalten", los, "primaer", "keyboard_return")
            knopf("Datum ändern", verlaengern, "", "event")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Rückgabe", bauen)


async def geraet_panel(a, g: hk.Geraet | None) -> None:
    d = await run.io_bound(hk.laden)
    o = hk.offen_je_geraet(d)
    arten = list(dict.fromkeys(hk.ARTEN + [x.art for x in hk.geraete(d)]))
    orte = sorted({x.ort for x in hk.geraete(d) if x.ort})

    def bauen():
        s = hk.status(g, o) if g else ""
        if g:
            with ui.element("div").classes("m-paktionen").style("align-items:center"):
                ui.label(g.nr).classes("m-titel m-mono")
                ui.label(hk.ZUSTAENDE.get(s, s)).classes(f"m-pille {FARBE.get(s, '')}")
            if g.id in o:
                x = o[g.id]
                ui.label(f"bei {x.name} seit {_d(x.aus)}" + (f", zurück bis {_d(x.bis)}" if x.bis else "")).classes(
                    "m-zweite")
        else:
            ui.label("Die Inventarnummer (HM-…) wird vergeben. Bei mehreren gleichen Geräten die Anzahl angeben – jedes "
                     "bekommt eine eigene Nummer.").classes("m-ptext")
        art = ui.select(arten, value=g.art if g else arten[0], label="Art", new_value_mode="add-unique",
                        with_input=True).classes("m-feld").props(PROP)
        bez = ui.input("Bezeichnung / Modell", value=g.bezeichnung if g else "").classes("m-feld").props(
            "dense outlined dark")
        with ui.element("div").classes("m-zweispaltig"):
            ort = ui.select(orte, value=(g.ort or None) if g else None, label="Lagerort", new_value_mode="add-unique",
                            with_input=True, clearable=True).classes("m-feld").props(PROP)
            pr = ui.input("Nächste Prüfung", value=g.pruef_bis if g else "").classes("m-feld").props(
                "dense outlined dark type=date")
        no = ui.input("Notiz", value=g.notiz if g else "").classes("m-feld").props("dense outlined dark")
        anz = None
        if not g:
            anz = ui.number("Anzahl", value=1, min=1, max=200, step=1, format="%d").classes("m-feld").props(
                "dense outlined dark").style("max-width:140px")

        async def speichern():
            if g:
                ok = await a.aendern_leicht(hk.geraet_aendern, g.id, art.value or "", bez.value or "", ort.value or "",
                                     _datum(pr.value), no.value or "")
            else:
                ok = await a.aendern_leicht(hk.geraet_anlegen, art.value or "", bez.value or "", ort.value or "",
                                     _datum(pr.value), no.value or "", int(anz.value or 1), a.heute)
            if ok:
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern" if g else "Anlegen", speichern, "primaer", "save")
            if g and s == "verfuegbar":
                knopf("Ausgeben", lambda: ausgabe_panel(a, g.art, geraet=g.id), "", "volunteer_activism")
            knopf("Abbrechen", a.panel_schliessen, "leise")
        if not g:
            return
        ui.label("Zustand").classes("m-abschnitt")
        with ui.element("div").classes("m-paktionen"):
            async def setzen(z: str):
                if await a.aendern_leicht(hk.zustand_setzen, g.id, z):
                    a.panel_zu()
            if g.id not in o:
                for z, t, ic in (("verfuegbar", "Verfügbar / aufbereitet", "check_circle"),
                                 ("aufbereitung", "Zur Aufbereitung", "sanitizer"), ("defekt", "Defekt", "build"),
                                 ("ausgesondert", "Aussondern", "delete")):
                    if z != g.zustand:
                        knopf(t, lambda z=z: setzen(z), "leise", ic)
            else:
                ui.label("Ausgegeben – Zustand nach der Rückgabe.").classes("m-zweite")
            knopf("Geprüft …", lambda: pruefung_panel(a, g), "leise", "fact_check")
        ui.label("Verlauf").classes("m-abschnitt")
        h = hk.historie(g.id, d)
        if not h:
            leer("Noch nie ausgegeben.")
        for x in h:
            ui.label(f"{_d(x.aus)} – {_d(x.zurueck) if x.zurueck else 'heute'}: {x.name} ({x.gruppe})"
                     + (f" · zurück: {hk.ZUSTAENDE.get(x.rueck_zustand, x.rueck_zustand)}" if x.rueck_zustand else "")
                     ).classes("m-zweite")

    a.panel(f"Gerät {g.nr}" if g else "Neues Gerät", bauen)


def pruefung_panel(a, g: hk.Geraet) -> None:
    def bauen():
        ui.label(f"{g.nr} {g.art}" + (f" · {g.bezeichnung}" if g.bezeichnung else "")).classes("m-name")
        ui.label("Geprüft – wann ist die nächste Prüfung fällig?").classes("m-ptext")
        naechste = ui.input("Nächste Prüfung", value=(a.heute + timedelta(days=365)).isoformat()).classes(
            "m-feld").props("dense outlined dark type=date")

        async def los():
            if await a.aendern_leicht(hk.geprueft, g.id, _datum(naechste.value) or a.heute + timedelta(days=365)):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", los, "primaer", "save")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Prüfung eintragen", bauen)


async def anfrage_panel(a) -> None:
    d = await run.io_bound(hk.laden)
    namen = await run.io_bound(_namen)
    arten = list(dict.fromkeys(hk.ARTEN + [g.art for g in hk.geraete(d)]))

    def bauen():
        ui.label("Hilfsmittel für einen Termin vormerken – z. B. Pendler ab Montag, Gast für eine Woche. Erscheint "
                 "unter „Zu tun“, sobald es in 7 Tagen soweit ist.").classes("m-ptext")
        art = ui.select(arten, value=arten[0], label="Hilfsmittel", new_value_mode="add-unique", with_input=True) \
            .classes("m-feld").props(PROP)
        n_ = ui.select(namen, label="Für (Name)", new_value_mode="add-unique", with_input=True, clearable=True).classes(
            "m-feld").props(PROP)
        gr = ui.select(hk.GRUPPEN, value="Pendler", label="Gruppe").classes("m-feld").props(PROP)
        with ui.element("div").classes("m-zweispaltig"):
            ab = ui.input("Ab", value=a.heute.isoformat()).classes("m-feld").props("dense outlined dark type=date")
            bis = ui.input("Bis (freiwillig)").classes("m-feld").props("dense outlined dark type=date")
        no = ui.input("Bemerkung").classes("m-feld").props("dense outlined dark")

        async def los():
            if await a.aendern_leicht(hk.anfrage_anlegen, art.value or "", n_.value or "", _datum(ab.value) or a.heute,
                               _datum(bis.value), gr.value or "Pendler", "", no.value or ""):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Reservieren", los, "primaer", "event_available")
            knopf("Abbrechen", a.panel_schliessen, "leise")

    a.panel("Neue Reservierung", bauen)


def beleg(a, aid: str) -> None:
    from . import seiten
    from .standort_kern import aktiv

    try:
        seiten.html_drucken(a, hk.quittung_html(aid, f"Hilfsmittel · {aktiv().name}"), "Ausgabebeleg_Hilfsmittel")
    except ValueError as exc:
        a.toast(str(exc), fehler=True)


async def csv_speichern(a) -> None:
    from .seite_daten import _im_ordner_zeigen
    from .seiten import druck_ordner

    text = await run.io_bound(hk.geraete_csv)
    roh, name = ("\ufeff" + text).encode("utf-8"), f"Hilfsmittel_Geraete_{a.heute:%Y-%m-%d}.csv"
    pfad = druck_ordner() / name
    await run.io_bound(pfad.write_bytes, roh)
    if not _im_ordner_zeigen(pfad):
        ui.download(roh, name)
    a.toast(f"Geräteliste gespeichert (für Excel): {pfad}", rueck=False)


# ---- 2.1: Inventarliste einlesen, Namen vereinheitlichen -----------------------------------------------------------

async def import_panel(a, dateien) -> None:
    if not dateien:
        return
    pfad = dateien[0][0]
    try:
        liste = await run.io_bound(hk.liste_lesen, str(pfad))
    except Exception as exc:                            # noqa: BLE001 – Datei unlesbar: verständlich melden
        a.toast(f"Liste nicht lesbar: {exc}", fehler=True)
        return
    # 3.8: Namen, Mengen, Nummern, Benutzer werden automatisch bereinigt und mit dem Bestand abgeglichen (nichts doppelt)
    from . import inventar_abgleich as ia

    await a.aendern_leicht(ia.abgleichen, liste["zeilen"], dateien[0][1], a.heute)


async def namen_panel(a) -> None:
    d = await run.io_bound(hk.laden)
    arten = hk.arten_im_einsatz(d)
    paare = hk.namen_aehnlich(d)

    def bauen():
        ui.label("Gleiche Geräte mit verschiedenen Namen zusammenführen – alle Geräte, Ausgaben und Reservierungen "
                 "bekommen den einheitlichen Namen, die alte Schreibweise wird gemerkt (auch beim nächsten Einlesen)."
                 ).classes("m-ptext").style("white-space:normal")
        if paare:
            ui.label("Vermutlich dasselbe").classes("m-abschnitt")
            for x, y in paare:
                with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr auto auto;align-items:center"):
                    ui.label(f"„{x}“ ({arten.get(x, 0)}) und „{y}“ ({arten.get(y, 0)})").classes("m-name")

                    async def zu(alt, neu):
                        if await a.aendern_leicht(hk.arten_zusammenfuehren, alt, neu):
                            await namen_panel(a)
                    knopf(f"→ „{x}“", lambda x=x, y=y: zu(y, x), "leise", "")
                    knopf(f"→ „{y}“", lambda x=x, y=y: zu(x, y), "leise", "")
        ui.label("Von Hand").classes("m-abschnitt")
        if not arten:
            leer("Noch keine Geräte.")
            return
        opt = {k: f"{k} ({n})" for k, n in arten.items()}
        alt = ui.select(opt, label="Diesen Namen …").classes("m-feld").props(PROP)
        neu = ui.select(list(dict.fromkeys(list(arten) + hk.ARTEN)), label="… umbenennen in", new_value_mode="add-unique",
                        with_input=True).classes("m-feld").props(PROP)

        async def los():
            if await a.aendern_leicht(hk.arten_zusammenfuehren, alt.value or "", neu.value or ""):
                await namen_panel(a)
        knopf("Zusammenführen", los, "primaer", "merge_type")

    a.panel("Namen vereinheitlichen", bauen)


# ---- 3.4: Handy & Etiketten ------------------------------------------------------------------------------------------

def _handy(a) -> None:
    """Per Handy buchen: Formular einrichten, Antworten einlesen, Etiketten drucken, Teilnehmerliste, Buchungen."""
    from . import hilfsmittel_handy as hh
    from . import teilnehmer_kern as tk

    d = a.daten["d"]
    ui.label("Hilfsmittel per Handy buchen: Am Gerät klebt ein QR-Etikett. Die Handykamera öffnet ein Microsoft-"
             "Formular mit schon eingetragenem Gerät – Ausgabe, Rückgabe, Defekt oder Raumwechsel auswählen, absenden. "
             "INNternat liest die Antworten alle paar Minuten ein und bucht sie. Was nicht eindeutig ist, steht unter "
             "„Start“ → „Zu tun“.").classes("m-ptext").style("white-space:normal;max-width:900px")

    ui.label("1 · Formular anlegen (Microsoft Forms oder Google Formulare)").classes("m-abschnitt")
    with ui.expansion("Mit Google Formulare (Test mit dem Google-Konto, ohne Installation)").classes("m-zweite").style(
            "max-width:900px"):                         # 4.3
        for i, t in enumerate((
                "Zuerst Abschnitt 5 → „Google-Tabelle“ einrichten (Skript ab Version 4.3 – ältere Skripte ersetzen und "
                "unter Bereitstellen → Bereitstellungen verwalten → Bearbeiten → „Neue Version“ neu bereitstellen).",
                "Google Formulare → neues Formular „Hilfsmittel“ mit den Fragen aus der Tabelle unten (bei „Was ist "
                "das?“ den Fragetyp „Drop-down“ wählen und die Liste mit „Auswahl kopieren“ einfügen).",
                "Antworten → „Mit Google Tabellen verknüpfen“ → „Vorhandene Tabelle auswählen“ → die Google-Tabelle aus "
                "Abschnitt 5. Dort entsteht das Blatt „Formularantworten 1“ – INNternat holt die Antworten über das "
                "Skript ab (Schritt 2 braucht dann keinen Pfad).",
                "⋮ → „Vorausgefüllten Link abrufen“: bei „Gerät“ NR und bei „Code“ CODE eintragen → „Link abrufen“ → "
                "kopieren und unten einfügen."), 1):
            ui.label(f"{i}. {t}").style("margin:2px 0;white-space:normal")
        import json as _json

        auswahl = "\n".join(hh.WAS_AUSWAHL)
        knopf("Auswahl „Was ist das?“ kopieren",
              lambda: (ui.run_javascript(f"navigator.clipboard.writeText({_json.dumps(auswahl)})"),
                       a.toast("Auswahl kopiert – in Google Formulare in die erste Option einfügen", rueck=False)),
              "leise", "content_copy")
    ui.label("Mit Microsoft Forms:").classes("m-zweite").style("margin-top:6px")
    with ui.element("div").classes("m-zweite").style("white-space:normal;max-width:900px;margin:0 0 6px"):
        for i, t in enumerate(("Neues Formular „Hilfsmittel“. Einstellungen: „Nur Personen in meiner Organisation können antworten“ "
                  "und „Namen erfassen“ – dann steht fest, wer gebucht hat.",
                  "Diese Fragen anlegen (die Wörter „Gerät“, „Code“, „Was möchtest du tun“, „Name“, „Raum“, „Notiz“ "
                  "sollten in den Fragen vorkommen):",
                  "„…“ → „Vorausgefüllte URL abrufen“: bei „Gerät“ NR und bei „Code“ CODE eintragen, „Vorausgefüllte URL "
                  "abrufen“, Link kopieren und unten einfügen.",
                  "„Antworten“ → „In Excel öffnen“: die Excel-Datei liegt in OneDrive. Mit OneDrive auf einem PC "
                  "synchronisieren und ihren Pfad in Schritt 2 eintragen."), 1):
            ui.label(f"{i}. {t}").style("margin:2px 0")
    sp = "minmax(200px,1fr) minmax(220px,1.4fr)"
    with ui.element("div").style("max-width:820px;margin-bottom:8px"):
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            ui.label("Frage")
            ui.label("Art")
        for frage, art in hh.FRAGEN:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                ui.label(frage).classes("m-name")
                ui.label(art).classes("m-zweite")
    feld = ui.input("Vorausgefüllter Formular-Link (mit NR und CODE)", value=hh.link(d)).classes("m-feld").props(
        "dense outlined dark clearable").style("max-width:820px;width:100%")
    with ui.element("div").classes("m-paktionen"):
        knopf("Link speichern", lambda: a.aendern_leicht(hh.link_setzen, feld.value or ""), "primaer", "save")

    ui.label("2 · Antworten einlesen (reicht auf einem PC)").classes("m-abschnitt")
    pfad = ui.input("Pfad der Antwort-Excel-Datei auf diesem PC (OneDrive)", value=hh.antwortdatei()).classes(
        "m-feld").props("dense outlined dark clearable").style("max-width:820px;width:100%")
    stand = ui.label(hh.stand_text()).classes("m-zweite")

    async def jetzt():
        n, fehler = await run.io_bound(hh.einlesen, None, True, a.heute)
        stand.set_text(hh.stand_text())
        a.toast(fehler or (f"{n} neue Handy-Buchung(en)" if n else "Keine neuen Antworten"), fehler=bool(fehler))
        if n:
            await a.setzen(nur_seite=True)
    with ui.element("div").classes("m-paktionen"):
        knopf("Pfad speichern", lambda: a.aendern_leicht(hh.antwortdatei_setzen, pfad.value or ""), "", "save")
        knopf("Jetzt einlesen", jetzt, "leise", "sync")

    ui.label("3 · Etiketten drucken").classes("m-abschnitt")
    gs = [g for g in hk.geraete(d) if g.im_dienst]
    wahl = {"probe": "Probe: 1 Etikett (erst mit dem Handy testen)", "alle": f"Alle Geräte ({len(gs)})"}
    for h in sorted({g.haus for g in gs if g.haus}, key=lambda x: x.zfill(4)):
        wahl[f"h:{h}"] = f"Haus {h} ({sum(1 for g in gs if g.haus == h)})"
    for art in sorted({g.art for g in gs}):
        wahl[f"a:{art}"] = f"{art} ({sum(1 for g in gs if g.art == art)})"
    was = ui.select(wahl, value="probe", label="Welche Geräte").classes("m-feld").props(PROP).style("max-width:420px")
    ui.label("Bogen A4 mit 24 Etiketten 70 × 37 mm (3 × 8, randlos). Für Stühle und Tische wetterfeste Folien-"
             "Etiketten nehmen; Sitzbälle lieber als Menge führen statt bekleben.").classes("m-zweite").style(
        "white-space:normal;max-width:820px")

    async def drucken():
        v = was.value or "probe"
        auswahl = (gs[:1] if v == "probe" else gs if v == "alle" else
                   [g for g in gs if g.haus == v[2:]] if v.startswith("h:") else [g for g in gs if g.art == v[2:]])
        auswahl = sorted(auswahl, key=lambda g: (g.haus.zfill(4), g.raum, g.art, g.nr))
        try:
            html = await run.io_bound(hh.etiketten_html, hh.link(), auswahl)
        except ValueError as exc:
            a.toast(str(exc), fehler=True)
            return
        from .seiten import html_drucken

        html_drucken(a, html, "Hilfsmittel-Etiketten")
    knopf("Etiketten drucken", drucken, "primaer", "print")

    # 4.4: einzelne Etiketten nachdrucken (übermalt, zerkratzt, abgerissen) – gleiche Nummer, gleicher QR-Code
    with ui.element("div").style("display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px"):
        nach = ui.input("Nachdrucken: Nummern, z. B. HM-0012, HM-0015").classes("m-feld").props(
            "dense outlined dark clearable").style("min-width:320px")

        async def nachdrucken():
            gefunden, fehlt = hh.nummern_aus(nach.value or "", gs)
            if fehlt:
                a.toast("Unbekannt: " + ", ".join(fehlt[:5]), fehler=True)
                return
            if not gefunden:
                a.toast("Bitte Nummern eintragen", fehler=True)
                return
            try:
                html = await run.io_bound(hh.etiketten_html, hh.link(), gefunden)
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            from .seiten import html_drucken

            html_drucken(a, html, "Hilfsmittel-Etiketten-Nachdruck")
        knopf("Nachdrucken", nachdrucken, "leise", "print")

    # 4.3: Etiketten für Geräte, die es in INNternat noch nicht gibt – erfasst wird beim ersten Scannen („Erfassen“)
    ui.label("Neue Etiketten (Gerät wird beim ersten Scannen erfasst)").classes("m-name").style("margin-top:10px")
    ui.label(f"Legt neue Nummern als „{hh.NEU_ART}“ an und druckt ihre Etiketten. Etikett aufkleben, scannen, "
             "„Erfassen“ wählen und bei „Was ist das?“ z. B. „Stuhl Wellpoint“ angeben – dazu Raum und, falls "
             "vorhanden, die alte Inventarnummer.").classes("m-zweite").style("white-space:normal;max-width:820px")
    with ui.element("div").style("display:grid;grid-template-columns:120px 260px;gap:10px;max-width:420px"):
        anzahl = ui.number("Anzahl", value=24, min=1, max=200, step=1, format="%d").classes("m-feld").props(
            "dense outlined dark")
        lager = ui.input("Ort (z. B. Lager)", value="Lager").classes("m-feld").props("dense outlined dark")

    async def neu_drucken():
        n = int(anzahl.value or 0)
        if not 1 <= n <= 200:
            a.toast("Anzahl 1 bis 200", fehler=True)
            return
        if not hh.link():
            a.toast("Zuerst den Formular-Link eintragen (Schritt 1) – sonst führt der QR-Code ins Leere.", fehler=True)
            return
        vorher = {g.id for g in hk.geraete()}
        if not await a.aendern_leicht(hk.geraet_anlegen, hh.NEU_ART, "", lager.value or "", None,
                                      "Etikett gedruckt – noch nicht erfasst", n, a.heute):
            return
        neu = sorted((g for g in hk.geraete() if g.id not in vorher), key=lambda g: g.nr)
        try:
            html = await run.io_bound(hh.etiketten_html, hh.link(), neu)
        except ValueError as exc:
            a.toast(str(exc), fehler=True)
            return
        from .seiten import html_drucken

        html_drucken(a, html, "Hilfsmittel-Etiketten-neu")
    knopf("Neue Nummern anlegen und Etiketten drucken", neu_drucken, "", "qr_code_2")

    ui.label("4 · Teilnehmerliste (z. B. aus den Cubes)").classes("m-abschnitt")
    tn = a.daten.get("tn") or {}
    n = len(tn.get("personen") or [])
    ui.label(f"{n} Personen, eingelesen am {_d(tn.get('stand'))}" + (f" aus „{tn['quelle']}“" if tn.get("quelle") else "")
             if n else "Noch keine Teilnehmerliste – ohne sie wird der Name so gebucht, wie er eingetippt wurde."
             ).classes("m-name" if n else "m-zweite")
    ui.label("Der Pivot aus den Cubes (Zeilenbeschriftungen: Name → Maßnahme → TN-Nr.) wird direkt erkannt. Beginn "
             "und Ende stehen in der Datumszeile: erster und letzter Tag mit einer 1 – reicht die 1 bis zur letzten "
             "Spalte, läuft die Maßnahme noch (das Ende wird beim nächsten Einlesen nachgetragen, auch bei schon "
             "ausgegebenen Hilfsmitteln). Ohne Datumszeile gilt die Kennung am Ende der Maßnahme als Beginn (z. B. "
             "„… 261109“ = 09.11.2026). Eine andere Liste "
             "braucht eine Kopfzeile mit „Name“ (oder „Nachname“/„Vorname“), dazu am besten „TN-Nr.“, „Maßnahme“, "
             "„Beginn“ und „Ende“. Übernommen werden nur diese Spalten; Personen, deren Maßnahme länger "
             f"als {tk.AUFBEWAHREN_TAGE // 30} Monate vorbei ist (ohne Ende-Datum: Beginn älter als 2½ Jahre), "
             "fallen heraus. Bei einer Ausgabe per Handy sucht "
             "INNternat den Namen oder die TN-Nummer hier (auch Internatsgäste aus der Anreiseliste) und trägt das "
             "Maßnahmeende als Rückgabe ein.").classes("m-zweite").style("white-space:normal;max-width:900px")
    from .seite_daten import _hochladen, pivot_ordner_zeile

    pivot_ordner_zeile(a)                                 # 3.7: automatisch aus dem Ordner „Pivot“

    async def tn_einlesen(dateien):
        if dateien:
            await a.aendern_leicht(tk.einlesen, str(dateien[0][0]), dateien[0][1], a.heute)
    _hochladen(a, "Teilnehmerliste einlesen", ".xlsx,.xlsm,.csv", tn_einlesen, False, "")

    _uebersicht_abschnitt(a)                              # 4.1

    ui.label("Letzte Handy-Buchungen").classes("m-abschnitt")
    bs = hh.buchungen(d)[:40]
    if not bs:
        leer("Noch keine Buchungen per Handy.")
        return
    sp2 = "110px 110px 120px minmax(200px,2fr) minmax(120px,1fr) 150px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp2}"):
        for t in ("Zeit", "Gerät", "Aktion", "Ergebnis", "von", "Status"):
            ui.label(t)
    for b in bs:
        offen = b.get("status") == "pruefen" and not b.get("erledigt")
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp2};align-items:center"):
            ui.label(_zeit_text(b.get("zeit"))).classes("m-mono")
            ui.label(f"{b.get('nr')}").classes("m-mono")
            ui.label(hh_aktion(b))
            with ui.element("div"):
                ui.label((b.get("art", "") + " " + (b.get("text") or "")).strip()).classes("m-name")
                if b.get("grund"):
                    ui.label(b["grund"] + (f" – eingegeben: „{b['person']}“" if b.get("person") else "")).classes(
                        "m-zweite" + (" m-warn" if offen else ""))
            ui.label(b.get("wer") or "–").classes("m-zweite")
            if offen:
                knopf("Geklärt", lambda b=b: a.aendern_leicht(hh.erledigen, b["id"], a.heute), "", "check")
            else:
                ui.label("geklärt" if b.get("erledigt") else "gebucht").classes(
                    "m-pille " + ("" if b.get("erledigt") else "ok"))


# ---- 4.0: Namen der Ausgaben mit der Teilnehmerliste abgleichen ----------------------------------------------------------

def namen_panel_abgleich(a) -> None:
    from . import namen_abgleich as nm

    vs = nm.vorschlaege(a.heute)
    eindeutig = [v for v in vs if v.eindeutig is not None]

    def person_text(p) -> str:
        bis = _datum(p.bis)
        lauf = ("läuft" if p.aktiv(a.heute) and not bis else f"bis {bis:%d.%m.%Y}" if bis and bis >= a.heute
                else f"beendet {bis:%d.%m.%Y}" if bis else "")
        return " · ".join(x for x in (p.name, f"TN {p.tn}" if p.tn else "", p.massnahme, lauf) if x)

    def bauen():
        ui.label("Namen der ausgegebenen Hilfsmittel mit der Teilnehmerliste aus dem Pivot abgleichen – alle "
                 "Teilnehmenden, nicht nur das Internat. Übernommen werden voller Name, TN-Nummer und das "
                 "Maßnahmeende als Rückgabe.").classes("m-ptext").style("white-space:normal")
        if not vs:
            leer("Alles abgeglichen." if nm.tk.personen() else
                 "Noch keine Teilnehmerliste – der Pivot im Ordner „Pivot“ oder unter „Handy & Etiketten“ einlesen.")
            return
        if eindeutig:
            async def alle():
                if await a.aendern_leicht(nm.alle_eindeutigen, a.heute):
                    namen_panel_abgleich(a)
            knopf(f"Alle {len(eindeutig)} eindeutigen übernehmen", alle, "primaer", "done_all")
        for v in vs[:80]:
            with ui.element("div").classes("m-mzeile").style("grid-template-columns:1fr;gap:4px"):
                ui.label(f"„{v.ausgabe.name}“ · {v.ausgabe.art} {v.nr}" + (f" · {v.ort}" if v.ort else "")).classes("m-name")
                with ui.element("div").classes("m-paktionen").style("margin:0;flex-wrap:wrap"):
                    for p in v.kandidaten[:4]:
                        async def nimm(v=v, p=p):
                            if await a.aendern_leicht(nm.zuordnen, v.ausgabe.id, p.name, p.tn, p.bis, p.massnahme):
                                namen_panel_abgleich(a)
                        knopf("→ " + person_text(p), nimm, "" if v.eindeutig is None else "primaer", "")
                    if not v.kandidaten:
                        ui.label("nicht in der Teilnehmerliste").classes("m-zweite m-warn")

                    async def ma(v=v):
                        if await a.aendern_leicht(nm.kein_tn, v.ausgabe.id, "Mitarbeitende"):
                            namen_panel_abgleich(a)
                    knopf("Mitarbeitende/r", ma, "leise", "badge")

                    async def zurueck(v=v):
                        a.panel_zu()
                        rueckgabe_panel(a, v.ausgabe)
                    knopf("Zurück erhalten", zurueck, "leise", "keyboard_return")
        if len(vs) > 80:
            ui.label(f"… und {len(vs) - 80} weitere").classes("m-zweite")

    a.panel(f"Namen abgleichen ({len(vs)})", bauen, breit=True)


def _uebersicht_abschnitt(a) -> None:
    """4.1: Übersicht „Wer hat welches Gerät?“ als Excel in OneDrive/SharePoint – der Link steht im Formular."""
    from . import hilfsmittel_uebersicht as hu

    ui.label("5 · Am Handy sehen, wer welches Gerät hat").classes("m-abschnitt")
    with ui.element("div").classes("m-zweite").style("white-space:normal;max-width:900px;margin:0 0 6px"):
        for i, t in enumerate((
                "In OneDrive oder SharePoint einen Ordner anlegen (z. B. „Hilfsmittel“) und ihn nur für Mitarbeitende "
                "freigeben. Auf einem PC mit OneDrive synchronisieren und den Pfad unten eintragen.",
                f"INNternat schreibt dort alle paar Minuten die Datei „{hu.DATEINAME}“ – nur, wenn sich etwas "
                "geändert hat: Nummer, Hilfsmittel, Haus, Raum, Zustand, bei wem, seit wann, zurück bis.",
                "In OneDrive die Datei → „Link kopieren“ (Personen in eurer Organisation).",
                "In Forms die Beschreibung des Formulars ergänzen: „Wer hat welches Gerät? → Link“. Nach dem Scannen "
                "steht der Link oben im Formular; die Liste öffnet sich am Handy in Excel (Nummer suchen)."), 1):
            ui.label(f"{i}. {t}").style("margin:2px 0")
    pfad = ui.input("Ordner auf diesem PC (OneDrive/SharePoint, synchronisiert)", value=hu.ordner()).classes(
        "m-feld").props("dense outlined dark clearable").style("max-width:820px;width:100%")
    voll = ui.switch("Volle Namen zeigen (sonst „Nachname, V.“ – Datenschutz)", value=hu.voll()).props(
        "dense color=primary")
    stand = ui.label(hu.stand_text()).classes("m-zweite")

    async def speichern():
        if await a.aendern_leicht(hu.einstellen, pfad.value or "", bool(voll.value)):
            await jetzt()

    async def jetzt():
        text = await run.io_bound(hu.schreiben, None, None, True)
        stand.set_text(hu.stand_text())
        a.toast(text or "Kein Ordner eingetragen", rueck=False, fehler=not text or "nicht" in text)
    with ui.element("div").classes("m-paktionen"):
        knopf("Speichern", speichern, "", "save")
        knopf("Jetzt schreiben", jetzt, "leise", "sync")

    _google_abschnitt(a, voll)                             # 4.2


def _google_abschnitt(a, voll) -> None:
    """4.2: Ohne Installation – Google-Tabelle mit Apps-Script als Web-App."""
    import json

    from . import hilfsmittel_uebersicht as hu

    ui.label("Ohne Installation: Google-Tabelle (z. B. zum Testen)").classes("m-name").style("margin-top:12px")
    with ui.element("div").classes("m-zweite").style("white-space:normal;max-width:900px;margin:0 0 6px"):
        for i, t in enumerate((
                "In Google Drive (im Browser) eine neue Google-Tabelle anlegen, z. B. „INNternat-Hilfsmittel“.",
                "In der Tabelle: Erweiterungen → Apps Script. Den Inhalt dort löschen, das Skript unten einfügen "
                "(„Skript kopieren“) und speichern.",
                "Bereitstellen → Neue Bereitstellung → Typ „Web-App“ · Ausführen als: „Ich“ · Zugriff: „Jeder“ → "
                "Bereitstellen, Zugriff erlauben. Die Web-App-URL (endet auf /exec) kopieren und unten einfügen.",
                "„Verbinden“ – INNternat schickt die Liste sofort und danach bei jeder Änderung (alle paar Minuten).",
                "Die Tabelle freigeben: „Eingeschränkt“, nur die Testpersonen eintragen – Link kopieren und in die "
                "Beschreibung des Formulars setzen („Wer hat welches Gerät?“)."), 1):
            ui.label(f"{i}. {t}").style("margin:2px 0")
    ui.label("Das Skript schreibt nur, wenn der Schlüssel darin stimmt (er steht schon im Skript). Zugriff „Jeder“ "
             "betrifft nur das Senden an das Skript, nicht das Lesen der Tabelle.").classes("m-zweite").style(
        "white-space:normal;max-width:900px")
    text = hu.skript_text()
    with ui.element("div").classes("m-paktionen"):
        knopf("Skript kopieren", lambda: (ui.run_javascript(f"navigator.clipboard.writeText({json.dumps(text)})"),
                                          a.toast("Skript kopiert – in Apps Script einfügen", rueck=False)),
              "", "content_copy")
    with ui.expansion("Skript anzeigen (falls Kopieren nicht klappt: markieren und Strg+C)").classes("m-zweite").style(
            "max-width:820px"):
        ui.code(text, language="javascript").style("max-width:800px;font-size:12px")
    url = ui.input("Web-App-URL aus Apps Script (…/exec)", value=hu.webapp()).classes("m-feld").props(
        "dense outlined dark clearable").style("max-width:820px;width:100%")
    stand = ui.label(hu.google_stand()).classes("m-zweite")

    async def verbinden():
        if await a.aendern_leicht(hu.webapp_setzen, url.value or "", bool(voll.value)):
            erg = await run.io_bound(hu.senden, None, None, True)
            stand.set_text(hu.google_stand())
            if erg:
                a.toast(erg, rueck=False, fehler="aktualisiert" not in erg)
    with ui.element("div").classes("m-paktionen"):
        knopf("Verbinden", verbinden, "", "link")

        async def jetzt():
            erg = await run.io_bound(hu.senden, None, None, True)
            stand.set_text(hu.google_stand())
            a.toast(erg or "Keine Web-App-URL eingetragen", rueck=False, fehler=not erg or "aktualisiert" not in erg)
        knopf("Jetzt senden", jetzt, "leise", "sync")
