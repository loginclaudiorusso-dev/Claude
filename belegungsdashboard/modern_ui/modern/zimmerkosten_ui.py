"""1.87: Panel „Kosten je Zimmer“ – Abschreibung (kalkulatorisch und bilanziell), laufende Kosten, Kosten je
Übernachtung und Ergebnis je Gruppe (z. B. UWT), mit Formeln in LaTeX und Legende."""

from __future__ import annotations

from datetime import timedelta

from nicegui import run, ui

from . import zimmerkosten_kern as zk
from .ui_bausteine import knopf, leer


def _belegung(a) -> tuple[dict, int, str]:
    """Belegte Personen-Nächte je Gruppe der letzten 12 Monate (Pivot) – ({Gruppe: Nächte}, Tage, Hinweis)."""
    from . import auswertung_kern as ak
    from . import standort_kern

    try:
        ds, fehler = ak.datenstand()
        if ds is None:
            return {}, 365, fehler or "Keine Belegungsdaten."
        bis = min(a.heute - timedelta(days=1), getattr(ds, "stichtag", a.heute))
        von = bis - timedelta(days=364)
        zr = ak.zeitraum(ds, standort_kern.aktiv().schluessel, von, bis, False)
        return dict(zr.personentage), zr.tage, f"Belegung {von:%d.%m.%Y} – {bis:%d.%m.%Y} (Pivot, netto)"
    except Exception as exc:                            # noqa: BLE001 – dann Auslastung von Hand
        return {}, 365, f"Belegungsdaten nicht lesbar: {exc}"


TEX = [
    r"\mathrm{BGF} = n_{\mathrm{EZ}} \cdot f_{\mathrm{EZ}} + n_{\mathrm{DZ}} \cdot f_{\mathrm{DZ}}",
    r"W = \mathrm{BGF} \cdot k_{\mathrm{Bau}} \cdot \left(1 + \frac{p_{\mathrm{NK}}}{100}\right)",
    r"A_{\mathrm{kalk}} = \frac{W}{N_{\mathrm{kalk}}}, \qquad Z_{\mathrm{kalk}} = \frac{W}{2} \cdot \frac{i}{100}",
    r"A_{\mathrm{bil}} = \frac{\mathrm{AHK}}{N_{\mathrm{bil}}} \quad \text{solange } t < t_{\mathrm{Bau}} + N_{\mathrm{bil}}, "
    r"\text{ sonst } 0",
    r"K_{\mathrm{fix}} = \left(A_{\mathrm{kalk}} + Z_{\mathrm{kalk}} + I \cdot W + b \cdot \mathrm{BGF} + P\right) "
    r"\cdot \left(1 + \frac{g}{100}\right)",
    r"u = \frac{\sum_{G} n_G}{B \cdot 365}, \qquad k_{\mathrm{Nacht}} = \frac{K_{\mathrm{fix}}}{\sum_{G} n_G} + v",
    r"E_G = e_G - k_{\mathrm{Nacht}}, \qquad \mathrm{DB}_G = e_G - v, \qquad "
    r"u^{*}_G = \frac{K_{\mathrm{fix}} / B}{365 \cdot \mathrm{DB}_G}",
]
LEGENDE = [
    (r"\mathrm{BGF}", "Bruttogrundfläche (m²)"), (r"n_{\mathrm{EZ}}, n_{\mathrm{DZ}}", "Anzahl Einzel-/Doppelzimmer"),
    (r"f_{\mathrm{EZ}}, f_{\mathrm{DZ}}", "Fläche je Zimmer inkl. Anteil Flure, Technik, Gemeinschaft"),
    (r"W", "Wiederbeschaffungswert – was das Gebäude heute neu kosten würde"),
    (r"k_{\mathrm{Bau}}", "Baukosten je m² BGF (heute)"), (r"p_{\mathrm{NK}}", "Baunebenkosten in %"),
    (r"A_{\mathrm{kalk}}", "kalkulatorische Abschreibung je Jahr"), (r"N_{\mathrm{kalk}}, N_{\mathrm{bil}}", "Nutzungsdauer in Jahren"),
    (r"Z_{\mathrm{kalk}}", "kalkulatorische Zinsen (gebundenes Kapital)"), (r"i", "Zinssatz in %"),
    (r"A_{\mathrm{bil}}", "bilanzielle Abschreibung (Anlagenbuchhaltung)"), (r"\mathrm{AHK}", "Anschaffungs-/Herstellungskosten"),
    (r"t_{\mathrm{Bau}}", "Baujahr"), (r"I", "Instandhaltung (Anteil von W je Jahr)"),
    (r"b", "Betriebskosten je m² BGF und Jahr"), (r"P", "Personalkosten Internat je Jahr"), (r"g", "Gemeinkosten-Zuschlag in %"),
    (r"K_{\mathrm{fix}}", "Fixkosten je Jahr"), (r"B", "Betten"), (r"n_G", "belegte Nächte der Gruppe G je Jahr"),
    (r"u", "Auslastung"), (r"v", "variable Kosten je belegter Nacht"), (r"k_{\mathrm{Nacht}}", "Vollkosten je belegter Nacht"),
    (r"e_G", "Erlös je Nacht der Gruppe G"), (r"E_G", "Ergebnis je Nacht"), (r"\mathrm{DB}_G", "Deckungsbeitrag je Nacht"),
    (r"u^{*}_G", "Auslastung, ab der der Erlös die Vollkosten deckt (Break-even)"),
]


async def panel(a) -> None:
    if a.stand is None:
        a.toast("Erst Daten laden.", fehler=True)
        return
    gespeichert = await run.io_bound(zk.laden)
    naechte, tage, quelle = await run.io_bound(_belegung, a)
    haeuser = zk.haeuser_aus(a.stand.zimmer)
    p = dict(gespeichert["p"])
    erloese = dict(gespeichert["erloese"])
    gebaeude = dict(gespeichert["haeuser"])
    e = zk.rechnen(haeuser, p, gebaeude, naechte, tage, erloese, a.heute)
    eingaben = {"p": {}, "erloese": {}, "haeuser": {}}

    def zahl(label, wert, schritt=1.0, breite="150px", hilfe=""):
        f = ui.number(label, value=wert, step=schritt, min=0).classes("m-feld").props("dense outlined dark").style(
            f"max-width:{breite}")
        if hilfe:
            f.tooltip(hilfe)
        return f

    def bauen():
        from .prognose_berechnung_ui import _mathml

        with ui.element("section").classes("m-block m-rb-kurz"):
            ui.label("Kurz gesagt").classes("m-rb-mk")
            ui.label(zk.kurz_gesagt(e)).classes("m-rb-satz")
            ui.label(f"{e.zimmer} Zimmer · {e.betten} Betten · {e.bgf:,.0f} m² BGF (geschätzt) · Auslastung "
                     f"{e.auslastung * 100:.1f} % · {quelle}".replace(",", ".")).classes("m-zweite")
            if not e.p["personal_jahr"]:
                ui.label("Personalkosten sind noch 0 € – bitte unten eintragen, sonst ist die Übernachtung zu billig "
                         "gerechnet.").classes("m-zweite m-warn")

        ui.label("Erlös und Ergebnis je Gruppe (je belegter Nacht)").classes("m-abschnitt")
        sp = "minmax(120px,1.2fr) 110px 130px 110px 120px 130px 120px"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp};position:static"):
            for t in ("Gruppe", "Nächte/Jahr", "Erlös €/Nacht", "Kosten", "Ergebnis", "Ergebnis/Jahr", "Break-even"):
                ui.label(t)
        for g in e.gruppen:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                ui.label(g.name).classes("m-name")
                ui.label(f"{g.naechte:,.0f}".replace(",", ".")).classes("m-mono")
                eingaben["erloese"][g.name] = zahl("", g.erloes, 0.5, "120px", "Erlös je Übernachtung (Internat)")
                ui.label(zk.eur(g.kosten, 2)).classes("m-mono")
                ui.label(zk.eur(g.ergebnis, 2) if g.ergebnis is not None else "–").classes(
                    "m-mono " + ("m-ok" if (g.ergebnis or 0) >= 0 else "m-warn"))
                ui.label(zk.eur(g.jahr) if g.jahr is not None else "–").classes("m-mono")
                ui.label(f"{g.break_even * 100:.0f} %" if g.break_even is not None else "–").classes("m-mono")
        neu_g = ui.input("Weitere Gruppe (z. B. Gäste)").classes("m-feld").props("dense outlined dark").style(
            "max-width:260px")
        if not e.gruppen:
            leer("Keine Belegungsdaten – Auslastung unten fest eintragen und Erlöse je Gruppe ergänzen.")

        ui.label("Kosten im Jahr (kalkulatorisch)").classes("m-abschnitt")
        sp2 = "minmax(200px,1.5fr) 140px 120px 130px"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp2};position:static"):
            for t in ("Posten", "gesamt", "je Zimmer", "je belegte Nacht"):
                ui.label(t)
        n = e.naechte or 1
        for name, w in e.posten + [("Variable Kosten", e.naechte * e.p["variabel_nacht"])]:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp2}"):
                ui.label(name)
                ui.label(zk.eur(w)).classes("m-mono")
                ui.label(zk.eur(w / e.zimmer) if e.zimmer else "–").classes("m-mono")
                ui.label(zk.eur(w / n, 2)).classes("m-mono")
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp2};font-weight:700"):
            ui.label("Summe")
            ui.label(zk.eur(e.jahr_gesamt)).classes("m-mono")
            ui.label(zk.eur(e.jahr_gesamt / e.zimmer) if e.zimmer else "–").classes("m-mono")
            ui.label(zk.eur(e.kosten_nacht, 2)).classes("m-mono")
        if e.kosten_nacht_bil is not None:
            ui.label(f"Mit bilanzieller statt kalkulatorischer Abschreibung und ohne kalkulatorische Zinsen: "
                     f"{zk.eur(e.kosten_nacht_bil, 2)} je belegter Nacht.").classes("m-ptext")

        ui.label("Gebäude je Haus – Abschreibung").classes("m-abschnitt")
        ui.label("Kalkulatorisch aus dem Wiederbeschaffungswert (geschätzt aus Zimmerzahl und Fläche). Bilanziell nur mit "
                 "AHK und Baujahr aus der Anlagenbuchhaltung – ein voll abgeschriebenes Haus hat bilanziell 0 €, "
                 "kalkulatorisch kostet es weiter.").classes("m-zweite")
        sp3 = "70px 90px 60px 100px 130px 120px 150px 100px minmax(150px,1fr)"
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp3};position:static"):
            for t in ("Haus", "EZ / DZ", "Betten", "BGF m²", "Wiederbeschaff.", "AfA kalk.", "AHK (bilanziell)",
                      "Baujahr", "AfA bilanziell"):
                ui.label(t)
        for h in e.haeuser:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp3}"):
                ui.label(h.haus).classes("m-name")
                ui.label(f"{h.ez} / {h.dz}").classes("m-mono")
                ui.label(str(h.betten)).classes("m-mono")
                ui.label(f"{h.bgf:,.0f}".replace(",", ".")).classes("m-mono")
                ui.label(zk.eur(h.wbw)).classes("m-mono")
                ui.label(zk.eur(h.afa_kalk)).classes("m-mono")
                f_ahk = zahl("", h.ahk, 1000, "140px")
                f_bj = zahl("", h.baujahr, 1, "90px")
                eingaben["haeuser"][h.haus] = (f_ahk, f_bj)
                ui.label((zk.eur(h.afa_bil) + f" · {h.bil_text}") if h.afa_bil is not None else "AHK/Baujahr eintragen") \
                    .classes("m-zweite").style("white-space:normal")

        ui.label("Annahmen (Richtwerte – bitte mit eigenen Zahlen ersetzen)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px"):
            for k, (titel, einheit, hilfe) in zk.TEXTE.items():
                eingaben["p"][k] = zahl(f"{titel} ({einheit})", e.p[k], 0.1 if "prozent" in k else 1, "100%", hilfe)

        async def speichern():
            pw = {k: f.value for k, f in eingaben["p"].items()}
            ew = {g: f.value for g, f in eingaben["erloese"].items()}
            if (neu_g.value or "").strip():
                ew[neu_g.value.strip()] = 0.0
            hw = {h: {"ahk": fa.value, "baujahr": fb.value} for h, (fa, fb) in eingaben["haeuser"].items()}
            if await a.aendern(zk.speichern, pw, hw, ew):
                halter["dlg"].close()
                await panel(a)

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern und neu rechnen", speichern, "primaer", "calculate")
            knopf("Schließen", lambda: halter["dlg"].close(), "leise")

        ui.label("So wird gerechnet").classes("m-abschnitt")
        ui.html('<div class="m-rb-tex">' + "".join(_mathml(t) for t in TEX) + "</div>", sanitize=False)
        ui.label("Zeichen").classes("m-rb-mk")
        with ui.element("div").classes("m-rb-leg"):
            for z, t in LEGENDE:
                ui.html(_mathml(z, block=False), sanitize=False).classes("m-rb-leg-z")
                ui.label(t).classes("m-rb-leg-t")
        ui.label("Richtwert Baukosten: BKI „Wohnheime und Internate“ (Bauwerk KG 300+400, Mittelwert je m² BGF), mit dem "
                 "Baupreisindex für Wohngebäude (Statistisches Bundesamt) auf heute hochgerechnet. Bilanzielle Nutzungsdauer "
                 "Wohngebäude: 2 % linear (§ 7 Abs. 4 EStG). Erlöse und Ergebnis nur für das Internat (ohne Maßnahmekosten).")\
            .classes("m-zweite").style("white-space:normal")

    from .hilfe_ui import _rahmen                       # großes Fenster: die Tabellen brauchen Breite

    halter: dict = {}
    dlg, koerper = _rahmen(a, "Kosten je Zimmer und Übernachtung",
                           "Abschreibung, laufende Kosten und Ergebnis je Übernachtung – nur das Internat")
    halter["dlg"] = dlg
    koerper.parent_slot.parent.style("width:min(1360px,97vw);height:min(920px,94vh)")
    koerper.classes("m-zk").style("display:flex;flex-direction:column;gap:10px;overflow-y:auto;padding:16px 22px")
    with koerper:
        bauen()
    dlg.open()
