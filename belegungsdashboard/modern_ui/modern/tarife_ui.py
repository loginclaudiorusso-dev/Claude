"""5.0: Einstellungen → Preise & Tarife: Preisliste mit „gültig ab“, „Standard Plus“, Erlöse prüfen, eigene Preise."""

from __future__ import annotations

from datetime import date, timedelta
from html import escape

from nicegui import run, ui

from . import gestaltung as g
from . import tarife_kern as tk
from .ui_bausteine import knopf

KOPF = [("nacht_ez", "Einzelzimmer"), ("nacht_dz", "Doppelzimmer"), ("monat_ez", "Einzelzimmer"), ("monat_dz", "Doppelzimmer")]


def daten(a) -> dict:
    d = tk._roh()
    rs = tk.raten(d)
    monat = getattr(a, "tk_monat", None) or f"{a.heute:%Y-%m}"
    j, m = int(monat[:4]), int(monat[5:7])
    von, bis = date(j, m, 1), date(j + m // 12, m % 12 + 1, 1)
    try:
        erl = tk.erloese(a.stand, von, bis, a.heute)
    except Exception:                                  # noqa: BLE001 – die Preisliste bleibt bedienbar
        erl = None
    return {"raten": rs, "plus": tk.plus_zimmer(d), "ausnahmen": tk.ausnahmen(d), "monat": monat, "erloese": erl}


def _datum(s: str) -> str:
    return f"{s[8:10]}.{s[5:7]}.{s[:4]}"


def zeichnen(a) -> None:
    d = a.daten
    stand = tk.staende(d["raten"])
    ab = getattr(a, "tk_ab", None)
    if ab not in stand and ab != "neu":
        ab = stand[0] if stand else "neu"
    with a.inhalt, g.seite():
        _preisliste(a, d, stand, ab)
        _plus(a, d)
        _erloese(a, d)


def _preisliste(a, d: dict, stand: list[str], ab: str) -> None:
    werte = tk.liste(ab if ab != "neu" else (stand[0] if stand else ""), d["raten"])
    felder: dict[tuple[str, str], object] = {}
    with g.abschnitt("Preise der Unterbringung", "Bruttopreise wie auf der Preisliste. Leer = kein Preis."):
        with g.werkzeuge():
            def waehlen(e):
                a.tk_ab = e.value
                return a.laden(voll=False)
            ui.select({s: f"gültig ab {_datum(s)}" for s in stand} | {"neu": "Neue Preisliste …"}, value=ab, label="Preisliste",
                      on_change=waehlen).props(g.FELD).style("width:230px")
            tag = ui.input("Gültig ab", value=(a.heute.replace(day=1) + timedelta(days=32)).replace(day=1).isoformat()
                           if ab == "neu" else ab).props("dense outlined dark type=date").style("width:170px")
            if ab != "neu":
                tag.set_visibility(False)
            g.luecke()

            async def speichern():
                w = {k: {s: f.value or "" for (key, s), f in felder.items() if key == k} for k in tk.TARIFE}
                if await a.aendern_leicht(tk.liste_setzen, tag.value or "", w):
                    a.tk_ab = tag.value
            from . import benutzer_kern as bk

            if not bk.ist_admin():                     # 5.2: Strategisch sieht die Preise, ändert sie nicht
                ui.label("Nur ansehen – Preise ändert der Administrator.").classes("m-zweite")
            if bk.ist_admin() and ab != "neu" and len(stand) > 1:
                knopf("Liste löschen", lambda: a.aendern_leicht(tk.liste_loeschen, ab), "leise", "delete")
            if bk.ist_admin():
                knopf("Preise speichern", speichern, "primaer", "save")
        with ui.element("div").classes("n-tafel n-preise"):
            with ui.element("div").classes("n-pz n-pkopf"):
                for t, k in (("", ""), ("Je Nacht", "zwei"), ("Je Monat", "zwei"), ("USt", "")):
                    ui.label(t).classes(k)
            with ui.element("div").classes("n-pz n-pkopf"):
                for t in ("Tarif", *(t for _s, t in KOPF), "enthalten %"):
                    ui.label(t)
            for key, (_kat, name) in tk.TARIFE.items():
                with ui.element("div").classes("n-pz"):
                    ui.label(name).classes("n-pn")
                    for s, titel in KOPF:
                        if key == "beistellbett" and s != "nacht_ez" or key == "tier" and s.endswith("dz"):
                            ui.label("–").classes("n-beiwerk")
                            continue
                        felder[(key, s)] = ui.input(value=werte[key][s].replace(".", ",")).props(
                            f'dense outlined dark suffix="€" aria-label="{escape(name)}, {titel}"')
                    felder[(key, "ust")] = ui.input(value=werte[key]["ust"].replace(".00", "").replace(".", ",")).props(
                        f'dense outlined dark suffix="%" aria-label="{escape(name)}, Umsatzsteuer"')
        ui.label("Doppelzimmerpreis = Preis des Zimmers. Ohne Doppelzimmerpreis zahlt jede Person den Einzelpreis. Der "
                 "Monatspreis gilt für ganze Monate und ist sonst die Obergrenze. Der Abreisetag zählt nicht. Mieter zahlen "
                 "die Miete aus dem Vertrag. Ohne USt-Satz rechnet das Programm mit dem Bruttobetrag.").classes("n-beiwerk")
        if not any(werte["tier"][s] for s, _t in KOPF):
            async def vorlage():
                from .seite_termine import eigener_speichern

                await a.aendern_leicht(eigener_speichern, "", a.heute + timedelta(days=14), "Tierzimmer-Zuschlag klären",
                                       "Für Tierzimmer gibt es noch keinen Zuschlag. Danach unter Einstellungen → Preise "
                                       "& Tarife eintragen.", 0)
            g.hinweis("Tierzimmer haben noch keinen Zuschlag – sie zählen mit dem normalen Preis.",
                      "Wiedervorlage in 2 Wochen", vorlage)


def _plus(a, d: dict) -> None:
    from belegung import zimmerplan as zp

    with g.abschnitt("Zimmer mit „Standard Plus“", f"{len(d['plus'])} Zimmer – alle anderen gelten als Standard."):
        zimmer = [z for z in a.stand.zimmer if z.aktiv and not z.gaeste]
        etagen: dict[str, list[str]] = {}
        for z in zimmer:
            etagen.setdefault(f"Haus {z.haus} · {zp.etage_text(z.etage)}", []).append(z.id)
        ganz = [e for e, ids in etagen.items() if set(ids) <= set(d["plus"])]
        in_ganz = {x for e in ganz for x in etagen[e]}
        with ui.element("div").classes("n-filter").style("align-items:flex-start"):
            e = ui.select(list(etagen), value=ganz, multiple=True, label="Ganze Etagen").props(g.FELD + " use-chips").style(
                "min-width:320px;flex:1")
            z = ui.select({x.id: x.kurz for x in zimmer}, value=[x.id for x in zimmer if x.id in d["plus"] and x.id not in in_ganz],
                          multiple=True, label="Einzelne Zimmer", with_input=True).props(g.FELD + " use-chips").style(
                "min-width:320px;flex:1")
            from . import benutzer_kern as bk

            if bk.ist_admin():                         # 5.2
                knopf("Zimmer speichern", lambda: a.aendern_leicht(
                    tk.plus_setzen, [x for s in (e.value or []) for x in etagen[s]] + list(z.value or [])), "", "save")


def _erloese(a, d: dict) -> None:
    from .reinigungskosten_ui import spanne_text, weiter

    erl, monat = d["erloese"], d["monat"]
    with g.abschnitt("Erlöse prüfen", "Jede Belegung mit ihrem Preis – hier lassen sich einzelne Preise ändern."):
        with g.werkzeuge(), ui.element("div").classes("n-zeitraum"):
            def gehen(x: int):
                a.tk_monat, a.tk_mehr = weiter("monat", monat, x), 1
                return a.laden(voll=False)
            knopf("", lambda: gehen(-1), "leise", "chevron_left", "Vormonat")
            ui.label(spanne_text("monat", monat)).classes("n-zr")
            knopf("", lambda: gehen(1), "leise", "chevron_right", "Folgemonat")
        if erl is None:
            ui.label("Die Belegungen sind gerade nicht lesbar.").classes("n-leer")
            return
        if erl.ohne_preis:
            gruende = sorted({p.art for p in erl.ohne_preis})
            g.hinweis(f"{len(erl.ohne_preis)} Belegungen haben in diesem Monat keinen Preis ({', '.join(gruende)}) und fehlen in "
                      "der Summe.")
        if erl.ust_unklar:
            g.hinweis("Für einige Tarife fehlt der USt-Satz. Diese Erlöse sind brutto enthalten.")
        ort = ui.element("div").classes("n-abschnitt")

        def zeigen():
            from .gebaeudereinigung_kern import eur
            from .kern import kurz

            alle = [(p, True) for p in erl.ohne_preis] + [(p, False) for p in erl.posten]
            n = 50 * getattr(a, "tk_mehr", 1)
            ort.clear()
            with ort:
                if not alle:
                    ui.label("Keine Belegung in diesem Monat.").classes("n-leer")
                    return
                with ui.element("div").classes("n-tafel n-erl"):
                    with ui.element("div").classes("n-ez n-pkopf"):
                        for t in ("Zimmer", "Name", "Tarif", "Nächte", "Brutto", "Netto", ""):
                            ui.label(t)
                    for p, ohne in alle[:n]:
                        with ui.element("div").classes("n-ez"):
                            ui.label(kurz(p.zimmer))
                            ui.label(p.name)
                            ui.html(g.marke(p.art + (" – kein Preis" if ohne else ""), "warn" if ohne else ""), sanitize=False)
                            ui.label(str(p.naechte)).classes("r")
                            ui.label("–" if ohne else eur(p.brutto)).classes("r")
                            ui.label("–" if ohne else eur(p.netto)).classes("r")
                            knopf("", lambda p=p: ausnahme_panel(a, p.schluessel, p.name), "leise", "edit", "Preis dieser Belegung ändern")
                    with ui.element("div").classes("n-ez summe"):
                        for t in ("Summe", f"{len(alle)} Belegungen", "", str(sum(p.naechte for p, _o in alle)), eur(erl.brutto),
                                  eur(erl.netto), ""):
                            ui.label(t)
                if len(alle) > n:
                    def mehr():
                        a.tk_mehr = getattr(a, "tk_mehr", 1) + 1
                        zeigen()
                    knopf(f"Weitere anzeigen ({n} von {len(alle)})", mehr, "leise", "expand_more")
        zeigen()


def ausnahme_panel(a, schluessel: str, name: str) -> None:
    """Preis einer Belegung oder Gästegruppe: anderer Tarif, eigener Preis, nicht abrechnen."""
    if schluessel.startswith("gruppe|"):
        schluessel = "gruppe|" + schluessel.split("|")[1]
    x = tk.ausnahmen().get(schluessel) or tk.Ausnahme()

    def bauen():
        ui.label(name).classes("m-name")
        ab = ui.switch("Wird abgerechnet", value=x.isBillable).props("dense")
        tarif = ui.select({"": "automatisch"} | {k: t for k, (_c, t) in tk.TARIFE.items() if k not in ("beistellbett", "tier")},
                          value=x.tarif, label="Tarif").classes("m-feld").props(g.FELD)
        preis = ui.input("Eigener Preis brutto (leer = laut Tarif)", value=x.customRate.replace(".", ",")).classes(
            "m-feld").props('dense outlined dark suffix="€"')
        einheit = ui.select({"per_day": "je Nacht", "per_month": "je Monat"}, value=x.unit, label="Einheit").classes(
            "m-feld").props(g.FELD)
        bett = ui.switch("Mit Beistellbett", value=x.beistellbett).props("dense")
        notiz = ui.input("Notiz", value=x.notiz).classes("m-feld").props("dense outlined dark")
        if schluessel.startswith("gruppe|"):
            ui.label("Gilt für jedes Zimmer der Gruppe.").classes("n-beiwerk")

        async def speichern(leer: bool = False):
            neu = None if leer else tk.Ausnahme(tarif.value or "", preis.value or "", einheit.value, bool(ab.value),
                                                bool(bett.value), notiz.value or "")
            if await a.aendern_leicht(tk.ausnahme_setzen, schluessel, neu):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", speichern, "primaer", "save")
            if x != tk.Ausnahme():
                knopf("Normaler Tarif", lambda: speichern(True), "leise", "undo")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Preis der Belegung", bauen)


async def vorgabe(a=None) -> str:
    return await run.io_bound(tk.vorgabe_uebernehmen)
