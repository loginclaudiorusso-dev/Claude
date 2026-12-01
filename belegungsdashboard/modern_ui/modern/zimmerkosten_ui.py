"""1.87: Fenster „Kosten je Zimmer“ – Abschreibung (kalkulatorisch und bilanziell), laufende Kosten, Kosten je
Übernachtung und Ergebnis je Gruppe (z. B. UWT), mit Formeln in LaTeX und Legende.
1.88: rechnet sofort beim Tippen (vorher erst nach „Speichern“), speichert beim Schließen; Möbel/Ausstattung mit eigener
Nutzungsdauer; Amortisationsdauer."""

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
    r"W = \mathrm{BGF} \cdot k_{\mathrm{Bau}} \cdot \left(1 + \frac{p_{\mathrm{NK}}}{100}\right), \qquad "
    r"M = n_{\mathrm{EZ}} \cdot m_{\mathrm{EZ}} + n_{\mathrm{DZ}} \cdot m_{\mathrm{DZ}}",
    r"A_{\mathrm{kalk}} = \frac{W}{N_{\mathrm{kalk}}}, \qquad A_{M} = \frac{M}{N_{M}}, \qquad "
    r"Z_{\mathrm{kalk}} = \frac{W + M}{2} \cdot \frac{i}{100}",
    r"A_{\mathrm{bil}} = \frac{\mathrm{AHK}}{N_{\mathrm{bil}}} \quad \text{solange } t < t_{\mathrm{Bau}} + N_{\mathrm{bil}}, "
    r"\text{ sonst } 0",
    r"K_{\mathrm{fix}} = \left(A_{\mathrm{kalk}} + A_{M} + Z_{\mathrm{kalk}} + I \cdot W + b \cdot \mathrm{BGF} + P\right) "
    r"\cdot \left(1 + \frac{g}{100}\right)",
    r"u = \frac{\sum_{G} n_G}{B \cdot 365}, \qquad k_{\mathrm{Nacht}} = \frac{K_{\mathrm{fix}}}{\sum_{G} n_G} + v",
    r"E_G = e_G - k_{\mathrm{Nacht}}, \qquad \mathrm{DB}_G = e_G - v, \qquad "
    r"u^{*}_G = \frac{K_{\mathrm{fix}} / B}{365 \cdot \mathrm{DB}_G}",
    r"T_{\mathrm{amort}} = \frac{W + M}{\sum_{G} e_G \, n_G - \left(I \cdot W + b \cdot \mathrm{BGF} + P\right)"
    r"\left(1 + \frac{g}{100}\right) - v \sum_{G} n_G}",
]
LEGENDE = [
    (r"\mathrm{BGF}", "Bruttogrundfläche (m²)"), (r"n_{\mathrm{EZ}}, n_{\mathrm{DZ}}", "Anzahl Einzel-/Doppelzimmer"),
    (r"f_{\mathrm{EZ}}, f_{\mathrm{DZ}}", "Fläche je Zimmer inkl. Anteil Flure, Technik, Gemeinschaft"),
    (r"W", "Wiederbeschaffungswert Gebäude – was es heute neu kosten würde"),
    (r"k_{\mathrm{Bau}}", "Baukosten je m² BGF (heute)"), (r"p_{\mathrm{NK}}", "Baunebenkosten in %"),
    (r"M", "Möbel/Ausstattung (Wiederbeschaffung)"), (r"m_{\mathrm{EZ}}, m_{\mathrm{DZ}}", "Möbel je Einzel-/Doppelzimmer"),
    (r"A_{\mathrm{kalk}}", "kalkulatorische Abschreibung Gebäude je Jahr"), (r"A_{M}", "Abschreibung Möbel je Jahr"),
    (r"N_{\mathrm{kalk}}, N_{\mathrm{bil}}, N_{M}", "Nutzungsdauer in Jahren (Gebäude kalk./bilanziell, Möbel)"),
    (r"Z_{\mathrm{kalk}}", "kalkulatorische Zinsen (gebundenes Kapital)"), (r"i", "Zinssatz in %"),
    (r"A_{\mathrm{bil}}", "bilanzielle Abschreibung (Anlagenbuchhaltung)"), (r"\mathrm{AHK}", "Anschaffungs-/Herstellungskosten"),
    (r"t_{\mathrm{Bau}}", "Baujahr"), (r"I", "Instandhaltung (Anteil von W je Jahr)"),
    (r"b", "Betriebskosten je m² BGF und Jahr"), (r"P", "Personalkosten Internat je Jahr"), (r"g", "Gemeinkosten-Zuschlag in %"),
    (r"K_{\mathrm{fix}}", "Fixkosten je Jahr"), (r"B", "Betten"), (r"n_G", "belegte Nächte der Gruppe G je Jahr"),
    (r"u", "Auslastung"), (r"v", "variable Kosten je belegter Nacht"), (r"k_{\mathrm{Nacht}}", "Vollkosten je belegter Nacht"),
    (r"e_G", "Erlös je Nacht der Gruppe G"), (r"E_G", "Ergebnis je Nacht"), (r"\mathrm{DB}_G", "Deckungsbeitrag je Nacht"),
    (r"u^{*}_G", "Auslastung, ab der der Erlös die Vollkosten deckt (Break-even)"),
    (r"T_{\mathrm{amort}}", "Amortisationsdauer: Jahre, bis Gebäude und Möbel aus dem Überschuss zurückverdient sind"),
]

SP_G = "minmax(120px,1.2fr) 110px 130px 110px 120px 130px 120px"
SP_K = "minmax(220px,1.5fr) 140px 120px 130px"
SP_H = "60px 80px 60px 90px 120px 110px 110px 140px 90px minmax(150px,1fr)"


def _kopf(sp: str, spalten) -> None:
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp};position:static"):
        for t in spalten:
            ui.label(t)


async def panel(a) -> None:
    if a.stand is None:
        a.toast("Erst Daten laden.", fehler=True)
        return
    gespeichert = await run.io_bound(zk.laden)
    naechte, tage, quelle = await run.io_bound(_belegung, a)
    haeuser = zk.haeuser_aus(a.stand.zimmer)
    sicht = gespeichert["sicht"]
    bloecke = [dict(b) for b in gespeichert["bloecke"]]
    st = {"e": zk.rechnen(haeuser, gespeichert["p"], gespeichert["haeuser"], naechte, tage, gespeichert["erloese"],
                          a.heute, bloecke, sicht), "geaendert": False}
    ein: dict = {"p": {}, "erloese": {}, "haeuser": {}, "bloecke": {}}
    lbl: dict = {"g": {}, "h": {}}

    def zahl(label, wert, schritt=1.0, breite="150px", hilfe=""):
        f = ui.number(label, value=wert, step=schritt, min=0).classes("m-feld").props(
            "dense outlined dark debounce=250").style(f"max-width:{breite}")
        if hilfe:
            f.tooltip(hilfe)
        f.on_value_change(lambda _e: neu_rechnen())
        return f

    def werte() -> tuple[dict, dict, dict]:
        p = {k: (f.value if f.value not in (None, "") else 0) for k, f in ein["p"].items()} or gespeichert["p"]
        e_ = {g: f.value for g, f in ein["erloese"].items() if f.value not in (None, "")}
        h_ = {h: {"ahk": fa.value or None, "baujahr": int(fb.value) if fb.value else None}
              for h, (fa, fb) in ein["haeuser"].items()}
        for key, (sw, fm, fs, _l) in ein["bloecke"].items():          # 1.89: Kostenblöcke
            b = next(x for x in bloecke if x["key"] == key)
            b["an"], b["menge"] = bool(sw.value), float(fm.value or 0)
            if fs is not None:
                b["satz"] = float(fs.value or 0)
        return p, h_, e_

    def neu_rechnen() -> None:
        p, h_, e_ = werte()
        if not p.get("nd_kalk") or not p.get("nd_bil"):
            return
        st["e"], st["geaendert"] = zk.rechnen(haeuser, {**zk.STANDARD, **p}, h_, naechte, tage, e_, a.heute,
                                              bloecke, sicht), True
        for key, (_sw, _fm, _fs, lb) in ein["bloecke"].items():
            b = next(x for x in bloecke if x["key"] == key)
            lb.text = zk.eur(zk.block_betrag(b), 2 if b["art"] == "nacht" else 0) + (" je Nacht" if b["art"] == "nacht"
                                                                                     else " im Jahr")
        e = st["e"]
        kurz.refresh()
        kosten.refresh()
        for g in e.gruppen:
            if g.name in lbl["g"]:
                k_, er, j, be = lbl["g"][g.name]
                k_.text = zk.eur(g.kosten, 2)
                er.text = zk.eur(g.ergebnis, 2) if g.ergebnis is not None else "–"
                er.classes(replace="m-mono " + ("m-ok" if (g.ergebnis or 0) >= 0 else "m-warn"))
                j.text = zk.eur(g.jahr) if g.jahr is not None else "–"
                be.text = f"{g.break_even * 100:.0f} %" if g.break_even is not None else "–"
        for h in e.haeuser:
            if h.haus in lbl["h"]:
                bgf, wbw, afa, mo, bil = lbl["h"][h.haus]
                bgf.text, wbw.text, afa.text = f"{h.bgf:,.0f}".replace(",", "."), zk.eur(h.wbw), zk.eur(h.afa_kalk)
                mo.text = f"{zk.eur(h.moebel)} · {zk.eur(h.afa_moebel)}/J."
                bil.text = (zk.eur(h.afa_bil) + f" · {h.bil_text}") if h.afa_bil is not None else "AHK/Baujahr eintragen"

    @ui.refreshable
    def kurz() -> None:
        e = st["e"]
        with ui.element("section").classes("m-block m-rb-kurz"):
            ui.label("Kurz gesagt").classes("m-rb-mk")
            ui.label(zk.kurz_gesagt(e)).classes("m-rb-satz")
            bgf, ausl = f"{e.bgf:,.0f}".replace(",", "."), f"{e.auslastung * 100:.1f}".replace(".", ",")
            ui.label(f"{e.zimmer} Zimmer · {e.betten} Betten · {bgf} m² BGF (geschätzt) · Auslastung {ausl} % · {quelle}"
                     ).classes("m-zweite")
            if e.amortisation is not None:
                jahre = f"{e.amortisation:.1f}".replace(".", ",")
                ui.label(f"Amortisation: Investition {zk.eur(e.investition)} ÷ Überschuss vor Abschreibung "
                         f"{zk.eur(e.rueckfluss)} je Jahr = {jahre} Jahre").classes("m-ptext")
            elif any(g.naechte and g.erloes is None for g in e.gruppen):
                ui.label("Amortisation: erst wenn jede Gruppe einen Erlös hat.").classes("m-zweite")
            if not any(n.startswith(("Internatsdienst", "Pforte", "Hausmeister", "Personal")) and w for n, w in e.posten):
                ui.label("Personalkosten sind noch 0 € – bitte bei den Kostenblöcken Stellen eintragen, sonst ist die "
                         "Übernachtung zu billig gerechnet.").classes("m-zweite m-warn")

    @ui.refreshable
    def kosten() -> None:
        e = st["e"]
        _kopf(SP_K, ("Posten", "gesamt", "je Zimmer", "je belegte Nacht"))
        n = e.naechte or 1
        for name, w in e.posten + [("Variable Kosten", e.naechte * e.p["variabel_nacht"])]:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{SP_K}"):
                ui.label(name)
                ui.label(zk.eur(w)).classes("m-mono")
                ui.label(zk.eur(w / e.zimmer) if e.zimmer else "–").classes("m-mono")
                ui.label(zk.eur(w / n, 2)).classes("m-mono")
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{SP_K};font-weight:700"):
            ui.label("Summe")
            ui.label(zk.eur(e.jahr_gesamt)).classes("m-mono")
            ui.label(zk.eur(e.jahr_gesamt / e.zimmer) if e.zimmer else "–").classes("m-mono")
            ui.label(zk.eur(e.kosten_nacht, 2)).classes("m-mono")
        if e.kosten_nacht_bil is not None:
            ui.label(f"Mit bilanzieller statt kalkulatorischer Abschreibung und ohne kalkulatorische Zinsen: "
                     f"{zk.eur(e.kosten_nacht_bil, 2)} je belegter Nacht.").classes("m-ptext")

    async def speichern(neu_gruppe: str = "", neue_sicht: str | None = None) -> bool:
        p, h_, e_ = werte()
        if neu_gruppe:
            e_[neu_gruppe] = 0.0
        ok = await a.aendern(zk.speichern, p, h_, e_, bloecke, neue_sicht)
        if ok:
            st["geaendert"] = False
        return bool(ok)

    def bauen():
        from .prognose_berechnung_ui import _mathml

        e = st["e"]

        async def sicht_wechseln(ev):
            if ev.value and ev.value != sicht and await speichern(neue_sicht=ev.value):
                halter["dlg"].close()
                await panel(a)
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.toggle(zk.SICHTEN, value=sicht, on_change=sicht_wechseln).props("no-caps toggle-color=primary")
            ui.label("Internat: nur was das Internat kostet. Gesamt: zusätzlich Verpflegung, Sozialdienst, Verwaltung, IT … "
                     "(je Block zuschaltbar) – mit eigenen Erlösen je Sicht.").classes("m-zweite").style("white-space:normal")
        kurz()
        ui.label("Erlös und Ergebnis je Gruppe (je belegter Nacht) – rechnet sofort beim Tippen").classes("m-abschnitt")
        _kopf(SP_G, ("Gruppe", "Nächte/Jahr", "Erlös €/Nacht", "Kosten", "Ergebnis", "Ergebnis/Jahr", "Break-even"))
        for g in e.gruppen:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{SP_G}"):
                ui.label(g.name).classes("m-name")
                ui.label(f"{g.naechte:,.0f}".replace(",", ".")).classes("m-mono")
                ein["erloese"][g.name] = zahl("", g.erloes, 0.5, "120px", "Erlös je Übernachtung (Internat)")
                lbl["g"][g.name] = (ui.label(zk.eur(g.kosten, 2)).classes("m-mono"),
                                    ui.label(zk.eur(g.ergebnis, 2) if g.ergebnis is not None else "–").classes(
                                        "m-mono " + ("m-ok" if (g.ergebnis or 0) >= 0 else "m-warn")),
                                    ui.label(zk.eur(g.jahr) if g.jahr is not None else "–").classes("m-mono"),
                                    ui.label(f"{g.break_even * 100:.0f} %" if g.break_even is not None else "–")
                                    .classes("m-mono"))
        if not e.gruppen:
            leer("Keine Belegungsdaten – Auslastung unten fest eintragen und Erlöse je Gruppe ergänzen.")
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            neu_g = ui.input("Weitere Gruppe (z. B. Gäste)").classes("m-feld").props("dense outlined dark").style(
                "max-width:260px")

            async def gruppe_dazu():
                name = (neu_g.value or "").strip()
                if name and await speichern(name):
                    halter["dlg"].close()
                    await panel(a)
            knopf("Hinzufügen", gruppe_dazu, "leise", "add")

        ui.label("Kostenblöcke – Personal und laufende Kosten" + (" (Internat)" if sicht == "internat" else " (Gesamt)"))\
            .classes("m-abschnitt")
        sp_b = "60px minmax(220px,1.6fr) 150px 150px 150px"
        _kopf(SP_B := sp_b, ("an", "Block", "Menge", "€ je Stelle", "Betrag"))
        for b in bloecke:
            if b["bereich"] == "gesamt" and sicht != "gesamt":
                continue
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{SP_B}"):
                sw = ui.switch(value=bool(b["an"])).props("dense color=primary")
                sw.on_value_change(lambda _e: neu_rechnen())
                with ui.element("div"):
                    ui.label(b["name"]).classes("m-name")
                    ui.label(("Internat" if b["bereich"] == "internat" else "Gesamt – optional") + " · "
                             + zk.EINHEIT[b["art"]]).classes("m-zweite")
                fm = zahl("", b["menge"], 0.25 if b["art"] == "personal" else 100 if b["art"] == "sach" else 0.5,
                          "130px", zk.EINHEIT[b["art"]])
                fs = zahl("", b["satz"], 1000, "130px", "Arbeitgeber-Brutto je Vollzeitstelle und Jahr") \
                    if b["art"] == "personal" else None
                if fs is None:
                    ui.label("")
                lb = ui.label(zk.eur(zk.block_betrag(b), 2 if b["art"] == "nacht" else 0)
                              + (" je Nacht" if b["art"] == "nacht" else " im Jahr")).classes("m-mono")
                ein["bloecke"][b["key"]] = (sw, fm, fs, lb)
        if sicht == "internat":
            ui.label("Weitere Blöcke (Verpflegung, Sozialdienst, Verwaltung, IT, Fahrdienst …) in der Sicht „Gesamt“.")\
                .classes("m-zweite")

        ui.label("Kosten im Jahr (kalkulatorisch)").classes("m-abschnitt")
        kosten()

        ui.label("Gebäude und Möbel je Haus – Abschreibung").classes("m-abschnitt")
        ui.label("Gebäude kalkulatorisch aus dem Wiederbeschaffungswert (geschätzt aus Zimmerzahl und Fläche), Möbel über "
                 "ihre eigene Nutzungsdauer. Bilanziell nur mit AHK und Baujahr aus der Anlagenbuchhaltung – ein voll "
                 "abgeschriebenes Haus hat bilanziell 0 €, kalkulatorisch kostet es weiter.").classes("m-zweite")
        _kopf(SP_H, ("Haus", "EZ / DZ", "Betten", "BGF m²", "Wiederbeschaff.", "AfA Gebäude", "Möbel · AfA",
                     "AHK (bilanziell)", "Baujahr", "AfA bilanziell"))
        for h in e.haeuser:
            with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{SP_H}"):
                ui.label(h.haus).classes("m-name")
                ui.label(f"{h.ez} / {h.dz}").classes("m-mono")
                ui.label(str(h.betten)).classes("m-mono")
                l_bgf = ui.label(f"{h.bgf:,.0f}".replace(",", ".")).classes("m-mono")
                l_wbw = ui.label(zk.eur(h.wbw)).classes("m-mono")
                l_afa = ui.label(zk.eur(h.afa_kalk)).classes("m-mono")
                l_mo = ui.label(f"{zk.eur(h.moebel)} · {zk.eur(h.afa_moebel)}/J.").classes("m-zweite").style(
                    "white-space:normal")
                ein["haeuser"][h.haus] = (zahl("", h.ahk, 1000, "130px"), zahl("", h.baujahr, 1, "85px"))
                l_bil = ui.label((zk.eur(h.afa_bil) + f" · {h.bil_text}") if h.afa_bil is not None
                                 else "AHK/Baujahr eintragen").classes("m-zweite").style("white-space:normal")
                lbl["h"][h.haus] = (l_bgf, l_wbw, l_afa, l_mo, l_bil)

        ui.label("Annahmen (Richtwerte – bitte mit eigenen Zahlen ersetzen)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px"):
            for k, (titel, einheit, hilfe) in zk.TEXTE.items():
                ein["p"][k] = zahl(f"{titel} ({einheit})", gespeichert["p"][k], 0.1 if "prozent" in k else 1, "100%",
                                   hilfe)

        async def jetzt_speichern():
            if await speichern():
                a.toast("Gespeichert", rueck=False)

        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", jetzt_speichern, "primaer", "save", "Wird beim Schließen auch automatisch gespeichert")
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
                 "Wohngebäude: 2 % linear (§ 7 Abs. 4 EStG). Amortisation statisch (ohne Zinseszins). Erlöse und Ergebnis "
                 "nur für das Internat (ohne Maßnahmekosten).").classes("m-zweite").style("white-space:normal")

    halter: dict = {}
    ablage = getattr(a, "dialog_ablage", None)          # wie hilfe_ui._rahmen – aber erst speichern, dann aufräumen
    with ablage if ablage is not None else ui.element("div"):
        dlg = ui.dialog()
    with dlg, ui.element("div").classes("m-opt m-hilfe").style("width:min(1360px,97vw);height:min(920px,94vh)"):
        with ui.element("div").classes("m-opt-kopf"):
            ui.label("Kosten je Zimmer und Übernachtung").classes("m-opt-titel")
            ui.label("Abschreibung, laufende Kosten und Ergebnis je Übernachtung – "
                     + ("nur das Internat" if sicht == "internat" else "gesamt mit den zugeschalteten Blöcken"))\
                .classes("m-opt-unter")
            ui.element("div").style("flex:1")
            knopf("", dlg.close, "leise", "close", "Schließen (Esc) – Eingaben werden gespeichert")
        koerper = ui.element("div").classes("m-opt-koerper m-zk").style(
            "display:flex;flex-direction:column;gap:10px;overflow-y:auto;padding:16px 22px")
    halter["dlg"] = dlg
    with koerper:
        bauen()

    async def beim_schliessen():
        try:
            if st["geaendert"]:
                await speichern()                       # Eingaben gehen beim Schließen nicht verloren
        finally:
            if not dlg.is_deleted:
                dlg.delete()
    dlg.on("hide", beim_schliessen)
    dlg.open()
