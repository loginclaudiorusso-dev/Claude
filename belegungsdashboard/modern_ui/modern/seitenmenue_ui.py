"""5.0: Darstellung der neuen Navigation – Seitenleiste links, Titel mit Tabs, eine Werkzeugzeile. Aufbau:
``seitenmenue.py`` (rein). Ersetzt das Menüband (``menueband_ui``); dessen Aktionen (``ausfuehren``) gelten weiter."""

from __future__ import annotations

from nicegui import ui

from . import __version__, seitenmenue as sm
from . import menueband as mb
from . import standort_kern
from .ui_bausteine import attr


def an(a) -> bool:
    return (getattr(a, "design", None) or {}).get("navigation", "neu") == "neu"


def _ausfuehren(a, ziel):
    from .menueband_ui import ausfuehren

    return ausfuehren(a, ziel)


def _ansicht(a) -> str:
    from .menueband_ui import STANDARD_ANSICHT

    return a.ansicht_von(a.seite, STANDARD_ANSICHT.get(a.seite, ""))


def _zaehler(a, p: sm.Punkt) -> int:
    """Rote Zahl nur, wo gehandelt werden muss."""
    return sum(1 for k in a.karten if k.stufe == "dringend") if p.key == "dashboard" else 0


def _konto_menue(a) -> None:
    from . import benutzer_kern, rechte_kern
    from .menueband_ui import _datei_punkte

    leitung = rechte_kern.nur_leitung()
    wer = benutzer_kern.anzeige()
    b = ui.element("button").classes("s-kopfknopf")
    attr(b, title="Konto, Drucken, Darstellung", aria_label="Konto und Darstellung")
    with b:
        ui.icon("account_circle")
        if wer:
            ui.label(wer).classes("s-wer")
        ui.icon("expand_more").classes("s-pfeil")
        with ui.menu().props('class="m-ob-menue n-menue" anchor="bottom right" self="top right"'):
            def punkt(text: str, icon: str, fn, tipp: str = ""):
                with ui.menu_item(on_click=fn).classes("m-ob-mpunkt") as m:
                    ui.icon(icon)
                    ui.label(text)
                if tipp:
                    attr(m, title=tipp)
            punkt("Drucken …", "print", lambda: _ausfuehren(a, mb.A("drucken")))
            if not leitung:
                symb = {"exportieren": "download", "automatisierung": "smart_toy", "versandprotokoll": "outgoing_mail",
                        "ladezeiten": "speed"}
                for q in _datei_punkte():
                    if q.ziel[0] == "aktion" and q.ziel[1] in symb:
                        punkt(q.text, symb[q.ziel[1]], lambda q=q: _ausfuehren(a, q.ziel), q.tipp)
                punkt("Bildschirmfoto", "photo_camera", lambda: _ausfuehren(a, mb.A("foto")), "Strg+Umschalt+F")
            ui.separator()
            hell = a.design.get("helligkeit", "hell")
            punkt({"hell": "Darstellung: Hell", "gedaempft": "Darstellung: Gedämpft"}.get(hell, "Darstellung: Dunkel"),
                  "contrast", lambda: _ausfuehren(a, mb.A("modus")), "Hell, Gedämpft, Dunkel")
            with ui.element("div").classes("s-zoom"):
                ui.label("Schriftgröße")
                for t, z in (("−", "zoom:-"), (f"{a.design['zoom']} %", "zoom:100"), ("+", "zoom:+")):
                    k = ui.element("button")
                    attr(k, aria_label={"−": "Kleiner", "+": "Größer"}.get(t, "Zurücksetzen"))
                    with k:
                        ui.label(t)
                    k.on("click", lambda z=z: _ausfuehren(a, mb.A(z)))
            if not leitung:
                punkt("Zeilen enger/weiter", "density_small", lambda: _ausfuehren(a, mb.A("dichte")))
                punkt("Menüleiste oben (wie Word)", "view_day", lambda: umschalten(a, "band"),
                      "Statt des Menüs links – zurück über Datei → „Menü links anzeigen“")
            ui.separator()
            punkt("Konto und Abmelden", "manage_accounts", lambda: _ausfuehren(a, mb.A("konto")))
            ui.label(f"INNternat {__version__}").classes("s-version")


MENUES = {"neu": "Menü links", "band": "Menüleiste oben (wie Word)"}


def wahl(a, danach=None) -> None:
    """5.1: Auswahl der Menüform (Einstellungen → Allgemein, Optionen) – gilt nur für die eigene Person."""
    jetzt = "neu" if an(a) else "band"

    async def setzen(k: str) -> None:
        if danach is not None:
            danach()
        if k != jetzt:
            await umschalten(a, k)
    with ui.element("div").classes("m-opt-wahl"):
        for k, text in MENUES.items():
            b = ui.element("button").classes("m-opt-chip" + (" an" if k == jetzt else ""))
            attr(b, aria_pressed=str(k == jetzt).lower())
            with b:
                ui.icon("view_sidebar" if k == "neu" else "view_day")
                ui.label(text)
            b.on("click", lambda k=k: setzen(k))


async def umschalten(a, art: str) -> None:
    """Menü links ↔ Menüleiste oben (Menüband) – je Person gemerkt."""
    await a.design_setzen(navigation=art)
    a._ob_sig = a._sm_sig = None
    a.zeichnen()


def _kopfleiste(a, prog: str) -> None:
    from . import rechte_kern

    leitung = rechte_kern.nur_leitung()
    with ui.element("div").classes("s-kopf"):
        if not leitung:
            such = ui.element("button").classes("s-suche")
            attr(such, title="Suchen (Strg+K)")
            with such:
                ui.icon("search")
                ui.label("Name, Zimmer oder Befehl suchen")
                ui.label("Strg+K").classes("s-taste")
            such.on("click", a.suchen)
        ui.element("div").style("flex:1")
        if leitung:
            _konto_menue(a)
            return

        def knopf_(icon, text, titel, fn, zahl=0, nur_symbol=False):
            b = ui.element("button").classes("s-kopfknopf")
            attr(b, title=titel, aria_label=titel)
            with b:
                ui.icon(icon)
                if not nur_symbol:
                    ui.label(text)
                if zahl:
                    ui.label(str(zahl)).classes("s-zahl")
            b.on("click", fn)
            return b
        stand = getattr(a.stand_anzeige, "text", "")
        knopf_("undo", "", "Rückgängig (Strg+Z)", lambda: _ausfuehren(a, mb.A("rueckgaengig")), nur_symbol=True)
        knopf_("refresh", "", f"Neu laden – {stand}" if stand else "Neu laden", lambda: _ausfuehren(a, mb.A("aktualisieren")),
               nur_symbol=True)
        knopf_("location_on", standort_kern.aktiv().name, "Standort wechseln", lambda: _ausfuehren(a, mb.A("standort")))
        progs = sm.programme()
        if progs:
            b = ui.element("button").classes("s-kopfknopf")
            attr(b, title="Programme: " + ", ".join(p.text for p in progs), aria_label="Programme")
            with b:
                ui.icon("apps")
                ui.label("Programme")
                with ui.menu().props('class="m-ob-menue" anchor="bottom right" self="top right"'):
                    ziele = [("", "INNternat", "home", "Belegung, Reinigung und Kosten", sm.menue()[0].tabs[0].ansichten[0].ziel)]
                    ziele += [(p.key, p.text, p.symbol, p.hinweis, p.punkte[0].tabs[0].ansichten[0].ziel) for p in progs]
                    for key, text, icon, hilfe, ziel in ziele:
                        with ui.menu_item(on_click=lambda z=ziel: _ausfuehren(a, z)).classes(
                                "m-ob-mpunkt m-ob-prog" + (" an" if key == prog else "")):
                            ui.icon(icon).classes("m-ob-prog-icon")
                            with ui.element("div"):
                                ui.label(text).classes("m-ob-prog-titel")
                                ui.label(hilfe).classes("m-ob-prog-text")
        chat = (getattr(a, "chat", None) or {}).get("ungelesen", 0)
        knopf_("forum", "", f"Chat – {chat} neu" if chat else "Chat", lambda: _ausfuehren(a, mb.A("chat")), chat, True)
        knopf_("notifications", "", f"Neuigkeiten – {a.ungelesen} ungelesen" if a.ungelesen else "Neuigkeiten",
               lambda: _ausfuehren(a, mb.A("neuigkeiten")), a.ungelesen, True)
        knopf_("help_outline", "", "Hilfe zu dieser Seite (F1)", lambda: _ausfuehren(a, mb.A("hilfe")), nur_symbol=True)
        _konto_menue(a)


def _leiste(a, punkte: list[sm.Punkt], aktiv: sm.Punkt | None, prog: str) -> None:
    from . import icon_kern

    with ui.element("div").classes("s-marke"):
        if uri := icon_kern.data_uri():
            ui.html(f'<img src="{uri}" alt="">')
        with ui.element("div"):
            ui.label("INNternat").classes("s-name")
            if prog:
                ui.label(next(p.text for p in sm.PROGRAMME if p.key == prog)).classes("s-prog")
    if prog:
        z = ui.element("button").classes("s-punkt s-zurueck")
        with z:
            ui.icon("arrow_back")
            ui.label("Zurück zu INNternat")
        z.on("click", lambda: _ausfuehren(a, sm.menue()[0].tabs[0].ansichten[0].ziel))
    for p in punkte:
        if p.unten:
            ui.element("div").classes("s-luft")
        b = ui.element("button").classes("s-punkt" + (" an" if aktiv is not None and p.key == aktiv.key else ""))
        attr(b, title=p.text, **({"aria_current": "page"} if aktiv is not None and p.key == aktiv.key else {}))
        with b:
            ui.icon(p.symbol)
            ui.label(p.text)
            if n := _zaehler(a, p):
                ui.label(str(n)).classes("s-zahl")
        b.on("click", lambda p=p: _oeffnen(a, p.tabs[0]))


def _oeffnen(a, tab: sm.Tab, ansicht: sm.Ansicht | None = None):
    """Tab öffnen – mit der zuletzt dort gewählten Ansicht."""
    gemerkt = getattr(a, "_sm_ansicht", None) or {}
    x = ansicht or next((y for y in tab.ansichten if y.text == gemerkt.get(tab.key)), tab.ansichten[0])
    return _ausfuehren(a, x.ziel)


def _titelzeile(a, p: sm.Punkt | None, t: sm.Tab | None, x: sm.Ansicht | None) -> None:
    from . import gestaltung as g
    from . import register

    with ui.element("div").classes("s-titel"):
        with ui.element("div").classes("s-tz"):
            with ui.element("h1").classes("s-h1"):
                ui.label(p.text if p else register.TITEL.get(a.seite, ""))
            ui.element("div").style("flex:1")
            if t is not None and len(t.ansichten) > 1:
                ui.select({i: y.text for i, y in enumerate(t.ansichten)}, value=t.ansichten.index(x), label="Ansicht",
                          on_change=lambda e: _oeffnen(a, t, t.ansichten[e.value])).props(g.FELD).classes("s-ansicht")
            if t is not None and t.mehr:
                g.menueknopf("Mehr", [(text, icon, lambda z=ziel: _ausfuehren(a, z), hilfe) for text, icon, ziel, hilfe in t.mehr],
                             "leise", "more_horiz", "Weitere Aktionen")
        if p is not None and len(p.tabs) > 1:
            with ui.element("div").classes("s-tabs").props('role="tablist"'):
                for y in p.tabs:
                    ist = t is not None and y.key == t.key
                    b = ui.element("button").classes("s-tab" + (" an" if ist else ""))
                    attr(b, role="tab", aria_selected=str(ist).lower())
                    with b:
                        ui.label(y.text)
                    b.on("click", lambda y=y: _oeffnen(a, y))
        _kontext(a)


def _kontext(a) -> None:
    """Optionen der Diagramm-Seiten (Zeitraum, Vergleich, Diagrammform) – dieselben Punkte wie bisher im Menüband."""
    from . import menueband_ui as mbu

    if a.seite not in ("auswertung", "steuerung"):
        return
    ansicht = _ansicht(a)
    reiter = [r for r in mb.reiter(mbu._ansichten(), True, mbu._standorte()) if r.kontext and mb.sichtbar(r, a.seite, ansicht)]
    gruppen = [(r, gr) for r in reiter for gr in r.gruppen if mb.gruppe_sichtbar(gr, a.seite, ansicht)
               and not mbu.diagramm_ohne_wirkung(a, r.key, gr.titel)]
    if not gruppen:
        return
    with ui.element("div").classes("s-kontext"):
        for i, (_r, gr) in enumerate(gruppen):
            if i:
                ui.element("span").classes("s-strich")
            for q in gr.punkte:
                if not mb.punkt_sichtbar(q, a.seite, ansicht):
                    continue
                b = ui.element("button").classes("s-opt" + (" an" if not q.menue and mbu._menue_an(a, q) else ""))
                attr(b, title=q.tipp or q.text)
                with b:
                    ui.label(q.text.replace("\u00ad", ""))
                    if q.menue:
                        ui.icon("expand_more")
                        mbu._menue(a, q.menue)
                if not q.menue:
                    b.on("click", lambda q=q: _ausfuehren(a, q.ziel))


def fuellen(a, erzwingen: bool = False) -> None:
    """Seitenleiste, Kopfleiste und Titelzeile – nur neu, wenn sich etwas Sichtbares geändert hat."""
    from belegung import aenderungen as _ae

    from . import benutzer_kern
    from .menueband_ui import AW_KEYS

    konto = benutzer_kern.aktuell()
    ansicht = _ansicht(a)
    prog, p, t, x = sm.ort(a.seite, ansicht)
    if t is not None and x is not None:
        a._sm_ansicht = (getattr(a, "_sm_ansicht", None) or {}) | {t.key: x.text}
    letzt = _ae.letzter()
    sig = (a.seite, ansicht, repr(sorted(a.design.items())), sum(1 for k in a.karten if k.stufe == "dringend"), a.ungelesen,
           (getattr(a, "chat", None) or {}).get("ungelesen", 0), getattr(a.stand_anzeige, "text", ""), standort_kern.aktiv().kurz,
           letzt.titel if letzt else "", tuple(getattr(a, k, None) for k in AW_KEYS), getattr(konto, "kennung", ""),
           getattr(konto, "rolle", ""))
    if sig == getattr(a, "_sm_sig", None) and not erzwingen:
        return
    a._sm_sig, a._ob_sig = sig, None
    a._ob_info = None
    punkte = next((q.punkte for q in sm.programme() if q.key == prog), None) or sm.menue()
    a.seitenleiste.clear()
    with a.seitenleiste:
        _leiste(a, list(punkte), p, prog)
    a.topnav.clear()
    with a.topnav:
        _kopfleiste(a, prog)
        _titelzeile(a, p, t, x)


CSS = """
.s-leiste { display: none; }
body.nav-neu .s-leiste { display: flex; flex-direction: column; gap: 2px; width: 232px; flex: none; padding: 14px 12px; box-sizing: border-box;
  background: var(--s-bg); color: var(--s-text); overflow-y: auto; }
body.nav-neu { --s-bg: #12403E; --s-text: #D5E5E3; --s-hell: #FFFFFF; --s-an: rgba(255,255,255,.14); }
body.nav-neu.mod-dunkel { --s-bg: #0E2427; --s-an: rgba(94,214,198,.16); }
.s-leiste button { font: inherit; border: 0; background: none; color: inherit; cursor: pointer; text-align: left; }
.s-marke { display: flex; align-items: center; gap: 10px; padding: 4px 8px 18px; }
.s-marke img { width: 30px; height: 30px; object-fit: contain; background: #fff; border-radius: 7px; padding: 2px; display: block; }
.s-name { font-size: 16px; font-weight: 650; color: var(--s-hell); line-height: 1.2; } .s-prog { font-size: 12.5px; opacity: .85; }
.s-punkt { display: flex; align-items: center; gap: 12px; min-height: 42px; padding: 0 12px !important; border-radius: 8px; font-size: 14px !important;
  font-weight: 500; }
.s-punkt .q-icon { font-size: 21px; opacity: .9; } .s-punkt > div:nth-of-type(1) { flex: 1; }
.s-punkt:hover { background: rgba(255,255,255,.08); color: var(--s-hell); }
.s-punkt.an { background: var(--s-an); color: var(--s-hell); font-weight: 600; }
.s-punkt:focus-visible, .s-tab:focus-visible, .s-kopfknopf:focus-visible, .s-opt:focus-visible { outline: 2px solid var(--akzent); outline-offset: -2px; }
.s-leiste .s-punkt:focus-visible { outline-color: #fff; }
.s-luft { flex: 1; } .s-luft + .s-punkt { border-top: 0; }
.s-zurueck { opacity: .9; margin-bottom: 8px; }
.s-zahl { min-width: 20px; height: 20px; padding: 0 6px; border-radius: 10px; background: #C5362B; color: #fff; font-size: 12px; font-weight: 600;
  display: inline-grid; place-items: center; box-sizing: border-box; }
body.nav-neu .m-topnav { background: var(--bg) !important; }
.s-kopf { display: flex; align-items: center; gap: 4px; padding: 8px 24px; min-height: 50px; box-sizing: border-box; border-bottom: 1px solid var(--rand); background: var(--fl); }
.s-kopf button { font: inherit; background: none; border: 0; cursor: pointer; color: var(--text2); }
.s-suche { display: inline-flex; align-items: center; gap: 8px; height: 34px; width: min(420px, 38vw); padding: 0 12px !important; border: 1px solid var(--rand2) !important;
  border-radius: 8px; background: var(--bg) !important; text-align: left; font-size: 13.5px !important; }
.s-suche:hover { border-color: var(--text3) !important; } .s-suche > div:nth-of-type(1) { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.s-suche .q-icon { font-size: 18px; } .s-taste { font-size: 11.5px; color: var(--text3); }
.s-kopfknopf { display: inline-flex; align-items: center; gap: 6px; height: 34px; padding: 0 9px !important; border-radius: 8px; font-size: 13.5px !important; position: relative; white-space: nowrap; }
.s-kopfknopf:hover { background: var(--fl2) !important; color: var(--text); } .s-kopfknopf .q-icon { font-size: 20px; } .s-kopfknopf .s-pfeil { font-size: 16px; margin-left: -4px; }
.s-kopfknopf .s-zahl { position: absolute; top: 0; right: 0; min-width: 16px; height: 16px; font-size: 10.5px; padding: 0 4px; }
.s-wer { max-width: 160px; overflow: hidden; text-overflow: ellipsis; }
.s-zoom { display: flex; align-items: center; gap: 4px; padding: 6px 14px; font-size: 13px; } .s-zoom > div:first-child { flex: 1; }
.s-zoom button { font: inherit; border: 1px solid var(--rand2); background: none; color: inherit; border-radius: 6px; height: 26px; min-width: 28px; cursor: pointer; }
.s-version { padding: 6px 14px 4px; font-size: 12px; color: var(--text3); }
.s-titel { padding: 14px 24px 0; background: var(--bg); zoom: var(--m-zoom, 1); }
.s-tz { display: flex; align-items: center; gap: 10px; min-height: 36px; }
.s-h1 { font: 650 21px/1.25 var(--titel-schrift, inherit); letter-spacing: -.01em; margin: 0; color: var(--text); }
.s-ansicht { width: 220px; } .s-ansicht .q-field__control, .s-ansicht .q-field__marginal { min-height: 36px !important; height: 36px !important; }
.s-ansicht .q-field__label { display: none; } .s-ansicht .q-field__control-container { padding-top: 0 !important; }
.s-ansicht .q-field__native { padding: 0 !important; min-height: 34px !important; align-items: center; }
.s-tabs { display: flex; gap: 4px; margin: 10px 0 0 -10px; overflow-x: auto; }
.s-tab { font: inherit; font-size: 14px; font-weight: 500; border: 0; background: none; color: var(--text2); cursor: pointer; padding: 9px 10px 11px; white-space: nowrap;
  border-bottom: 3px solid transparent; border-radius: 6px 6px 0 0; }
.s-tab:hover { color: var(--text); background: var(--fl2); } .s-tab.an { color: var(--akzent); border-bottom-color: var(--akzent); font-weight: 650; }
.s-titel:has(.s-tabs) { border-bottom: 1px solid var(--rand); }
.s-kontext { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; padding: 8px 0; }
.s-opt { font: inherit; font-size: 13px; border: 1px solid transparent; background: none; color: var(--text2); height: 30px; padding: 0 10px; border-radius: 8px; cursor: pointer;
  display: inline-flex; align-items: center; gap: 4px; } .s-opt:hover { background: var(--fl2); color: var(--text); }
.s-opt.an { background: color-mix(in srgb, var(--akzent) 13%, var(--fl)); color: var(--text); font-weight: 600; }
.s-strich { width: 1px; height: 18px; background: var(--rand2); margin: 0 6px; }
/* Seitenkopf der bisherigen Seiten: nur noch die Werkzeugzeile – Titel und Tabs stehen darüber */
body.nav-neu .m-haupt { background: var(--bg) !important; }
body.nav-neu .m-kz { background: transparent !important; border-bottom: 0 !important; padding: 12px 24px 4px !important; min-height: 0 !important; gap: 8px !important; }
body.nav-neu .m-kz .m-kopf > .m-titel { display: none !important; }
body.nav-neu .m-kz:not(:has(.m-werkzeuge > *, .m-leiste > *)) { display: none !important; }
body.nav-neu .m-inhalt { padding-bottom: 32px !important; }
body.nav-neu .m-kz .m-knopf, body.nav-neu .m-kz .m-stat { border-radius: 8px; }
/* einheitliche Ränder: alles beginnt und endet 24 px vom Rand; Listen liegen auf einer weißen Fläche */
.m-gr-werkzeuge { padding: 10px 16px 0; align-items: center; } .m-gr-seite { padding: 8px 16px 24px; }
body.nav-neu .m-gr-werkzeuge { padding: 12px 24px 0; gap: 8px; } body.nav-neu .m-gr-seite { padding: 12px 24px 24px; }
body.nav-neu .m-gr-werkzeuge > .m-knopf { order: 1; } body.nav-neu .m-gr-werkzeuge > .m-knopf.primaer { order: 9; }
body.nav-neu .m-gr-werkzeuge > .m-feld { margin-right: auto !important; }
body.nav-neu .m-inhalt > .m-raster { margin: 0 24px; padding-left: 14px; padding-right: 14px; background: var(--fl); border-left: 1px solid var(--rand); border-right: 1px solid var(--rand); }
body.nav-neu .m-inhalt > .m-raster.m-tkopf { margin-top: 10px; border-top: 1px solid var(--rand); border-radius: 10px 10px 0 0; background: var(--fl2) !important; }
body.nav-neu .m-inhalt > .m-raster:last-child { border-radius: 0 0 10px 10px; }
body.nav-neu .m-inhalt > .m-ptext, body.nav-neu .m-inhalt > .m-zweite { margin-left: 24px; margin-right: 24px; }
body.nav-neu .m-gr-seite > .m-mzeile { background: var(--fl); border: 1px solid var(--rand); border-radius: 10px; padding: 10px 14px !important; margin-bottom: 8px;
  align-items: center; }
body.nav-neu .m-gr-seite > .m-mzeile .m-pille + .m-pille { margin-left: 6px; }
body.nav-neu .m-cockpit-kopf { padding: 0 24px; margin: 12px 0; } body.nav-neu .m-inhalt > .m-w-leiste { margin: 12px 24px 0; }
body.nav-neu .m-inhalt > .m-zi-legende { margin-left: 24px; margin-right: 24px; }
body.nav-neu .m-inhalt > .m-cl-balken, body.nav-neu .m-inhalt > .m-mzeile { margin: 12px 24px 0; border-radius: 10px; padding: 8px 14px; }
body.nav-neu .m-inhalt > .m-paktionen, body.nav-neu .m-inhalt > .m-qr-pruef, body.nav-neu .m-inhalt > .m-qr-filter { padding-left: 24px; padding-right: 24px; }
body.nav-neu .m-kz .m-knopf.primaer { margin-left: auto !important; }
@media (max-width: 1100px) { body.nav-neu .s-leiste { width: 64px; padding: 14px 8px; } .s-leiste .s-punkt > div, .s-marke > div { display: none; }
  .s-leiste .s-punkt { justify-content: center; position: relative; } .s-leiste .s-punkt .s-zahl { display: grid; position: absolute; top: 2px; right: 2px; min-width: 16px; height: 16px; font-size: 10.5px; padding: 0 4px; }
  .s-marke { padding: 4px 9px 18px; } .s-kopf, .s-titel { padding-left: 16px; padding-right: 16px; } .s-wer { display: none; } }
@media print { .s-leiste, .s-kopf, .s-titel { display: none !important; } }
"""
