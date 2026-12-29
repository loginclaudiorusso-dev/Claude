"""4.22: Reinigung → Reinigungskosten – die zusammengeführte Monatsaufstellung (Internat + Gebäudereinigung),
Kostensätze, Excel, Monat abschließen. Rechnung in ``reinigungskosten_kern``."""

from __future__ import annotations

from datetime import date

from nicegui import run, ui

from .ui_bausteine import knopf, leer

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
FARBE = {"gezaehlt": "ok", "nachtrag": "ok", "offen": "warn", "abnahme": "warn", "prognose": "", "entfallen": "",
         "satz_fehlt": "krit"}
PROP = 'dense outlined dark options-dense popup-content-class="m-popup"'


def _eur(x) -> str:
    from . import gebaeudereinigung_kern as gr

    return gr.eur(x) if x not in ("", None) else "–"


def _d(s: str) -> str:
    try:
        return f"{date.fromisoformat(s[:10]):%d.%m.%Y}"
    except (TypeError, ValueError):
        return s or ""


def _standorte(a) -> list[str]:
    """4.24: Standort aus der Auswahl (Standard: der aktive Standort); „alle“ = alle drei."""
    from . import standort_kern
    from . import standort_schutz as ss                # 5.2: nur freigegebene Standorte

    w = getattr(a, "rk_standort", "") or standort_kern.aktiv().kurz
    return ss.erlaubt() if w == "alle" else (ss.nur([w]) or ss.nur([standort_kern.aktiv().kurz]))


SPANNEN = {"monat": "Monat", "quartal": "Quartal", "jahr": "Jahr"}
SEITE = 100                                            # so viele Posten auf einmal


def zeitraum(spanne: str, monat: str) -> tuple[str, str]:
    """(erster, letzter Monat) der Spanne, in der ``monat`` liegt. Rein."""
    j, m = int(monat[:4]), int(monat[5:7])
    if spanne == "jahr":
        return f"{j}-01", f"{j}-12"
    if spanne == "quartal":
        q = (m - 1) // 3 * 3 + 1
        return f"{j}-{q:02d}", f"{j}-{q + 2:02d}"
    return monat, monat


def weiter(spanne: str, monat: str, x: int) -> str:
    n = int(monat[:4]) * 12 + int(monat[5:7]) - 1 + x * {"monat": 1, "quartal": 3, "jahr": 12}[spanne]
    return f"{n // 12}-{n % 12 + 1:02d}"


def spanne_text(spanne: str, monat: str) -> str:
    j, m = monat[:4], int(monat[5:7])
    return j if spanne == "jahr" else f"{(m - 1) // 3 + 1}. Quartal {j}" if spanne == "quartal" else f"{MONATE[m - 1]} {j}"


def daten(a):
    """Im Hintergrund: eigene Planleistungen auffrischen, wenn sie älter als eine Stunde sind; dann rechnen."""
    from . import gr_zugriff as gz
    from . import internat_reinigung as ir
    from . import rechnungspruefung_kern as rpk
    from . import reinigung_austausch as ra
    from . import reinigungskosten_bericht as rb
    from . import reinigungskosten_kern as rk
    from . import standort_kern

    if not gz.hat("vorgesetzt"):
        return None
    monat = getattr(a, "rk_monat", None) or f"{a.heute:%Y-%m}"
    spanne = getattr(a, "rk_spanne", "monat")
    akt = standort_kern.aktiv().kurz
    g = ra.lesen(ra.PLAN.format(st=akt), ra.pruefen_plan)
    if g.quelle != "aktuell" or (g.alter_stunden() or 99) > 1 or not ra.gemeinsam(f"auftraege_{akt}.json").exists():
        try:
            ir.ablegen()
        except Exception:                              # noqa: BLE001 – dann bleibt der letzte Stand
            pass
    sts = _standorte(a)
    try:
        rechnungen = rpk.fuer(monat, sts) if spanne == "monat" else []
    except ValueError:                                 # gerade gesperrt: die Seite geht trotzdem auf
        rechnungen = []
    von, bis = zeitraum(spanne, monat)
    return {"rechnungen": rechnungen, "monat": monat, "spanne": spanne, "saetze": rk.saetze(monat),
            "auf": rk.aufstellung(monat, sts, a.heute) if spanne == "monat" else None,
            "bericht": rb.laden(von, bis, sts, a.heute)}


def zeichnen(a) -> None:
    from . import gestaltung as g
    from . import rechnungspruefung_ui as rpu
    from . import reinigungskosten_kern as rk

    d = a.daten
    with a.inhalt, g.seite():
        if d is None:
            leer("Die Reinigungskosten sehen nur die Rollen Strategisch und Administrator.")
            return
        auf, b = d["auf"], d["bericht"]
        _kopf(a, d)
        _karten(b)
        zu_beachten = [h for h in b.hinweise if not h.startswith(rk.HINWEIS_SATZ)]
        fehlen = rk.fehlende_saetze(auf) if auf is not None else []
        if fehlen:
            _fehlende_saetze(a, fehlen, d["saetze"], d["monat"])
        for h in zu_beachten:
            g.hinweis(h)
        if auf is not None:
            if getattr(a, "rk_rechnung", None):
                rpu.pruefung(a, auf)
            else:
                rpu.liste(a, d["rechnungen"])
        _einzelposten(a, b)
        if auf is not None:
            with ui.expansion("Aufstellung nach Bereichen: abgerechnet, offen, Prognose", icon="table_rows").classes("m-exp"):
                _uebersicht(auf)
                staende = ["Gebäudereinigung: " + auf.stand_reinigung] + [f"Internat {st}: {s}" for st, s in
                                                                         auf.stand_internat.items()]
                ui.label(" · ".join(staende)).classes("n-beiwerk").style("margin-top:8px")


def _kopf(a, d: dict) -> None:
    from . import gestaltung as g
    from . import gr_zugriff as gz
    from . import rechnungspruefung_ui as rpu
    from . import reinigungskosten_kern as rk
    from . import standort_kern
    from . import standort_schutz as ss

    auf, monat, spanne = d["auf"], d["monat"], d["spanne"]

    def setzen(**werte):
        for k, w in werte.items():
            setattr(a, k, w)
        a.rk_mehr = 1
        return a.laden(voll=False)
    with g.werkzeuge():
        ui.select(SPANNEN, value=spanne, label="Zeitraum", on_change=lambda e: setzen(rk_spanne=e.value)).props(
            PROP).style("width:120px")
        with ui.element("div").classes("n-zeitraum"):
            knopf("", lambda: setzen(rk_monat=weiter(spanne, monat, -1)), "leise", "chevron_left", "Zurück")
            ui.label(spanne_text(spanne, monat)).classes("n-zr")
            knopf("", lambda: setzen(rk_monat=weiter(spanne, monat, 1)), "leise", "chevron_right", "Weiter")
        ui.select(ss.namen(mit_alle=True),
                  value=getattr(a, "rk_standort", "") or standort_kern.aktiv().kurz, label="Standort",
                  on_change=lambda e: setzen(rk_standort=e.value or "")).props(PROP).style("width:180px")
        punkte = []
        if auf is not None:
            offen = [st for st in auf.standorte if st not in auf.geschlossen]
            if auf.geschlossen:
                ui.label("Abgeschlossen: " + ", ".join(auf.geschlossen) + (f" · offen: {', '.join(offen)}" if offen else "")
                         ).classes("n-marke " + ("warn" if offen else "ok"))
            hoch = rpu.hochladen(a, monat, auf.standorte)
            punkte.append(("Rechnung prüfen …", "fact_check", hoch, "Rechnung der Reinigungsfirma (PDF, E-Rechnung, Excel) "
                                                                    "mit dieser Aufstellung vergleichen"))
            if offen and monat < f"{a.heute:%Y-%m}":
                punkte.append((f"Monat abschließen ({', '.join(offen)})", "lock",
                               lambda: a.aendern_leicht(rk.abschliessen, monat, offen),
                               "Beträge einfrieren – später Bestätigtes kommt als Nachtrag in den nächsten offenen Monat"))
            if gz.hat("admin") and len(auf.standorte) == 1 and auf.geschlossen:
                punkte.append(("Abschluss aufheben", "lock_open",
                               lambda: a.aendern_leicht(rk.abschluss_aufheben, monat, auf.standorte[0]),
                               "Nur bei Fehlern – der Monat wird für diesen Standort neu gerechnet"))
        punkte.append(("Kostensätze …", "tune", lambda: saetze_panel(a, d["saetze"], monat), "Preise und Regeln"))
        g.luecke()
        g.menueknopf("Mehr", punkte, "leise", "more_horiz", "Rechnung prüfen, Monat abschließen, Kostensätze")
        g.menueknopf("Exportieren", [("Excel (.xlsx)", "table_view", lambda: _export(a, "xlsx")),
                                     ("PDF", "picture_as_pdf", lambda: _export(a, "pdf")),
                                     ("CSV", "description", lambda: _export(a, "csv"))], "primaer", "download",
                     "Zusammenfassung und alle Einzelposten der aktuellen Auswahl speichern")


def _karten(b) -> None:
    from . import gestaltung as g

    def st(art: str) -> str:
        n = b.storniert(art)
        return f"{_eur(b.summe(art))} abgerechnet" + (f" · {n} storniert" if n else "")
    with ui.element("div").classes("n-karten"):
        g.karte("Grundreinigungen beauftragt", str(b.anzahl("grundreinigung")), st("grundreinigung"),
                tipp="Fällige Grundreinigungen (Auszug, Vorbereiten, von Hand) – jede genau einmal, ohne Stornos")
        g.karte("Wasserhygiene beauftragt", str(b.anzahl("wasserhygiene")), st("wasserhygiene"),
                tipp="Spülungen leer stehender Zimmer")
        g.karte("Sonderreinigungen beauftragt", str(b.anzahl("sonder")), st("sonder"),
                tipp="Tickets an die Reinigungsfirma: erledigt im Zeitraum oder angelegt und noch offen")
        malus, abz = b.summe("malus"), b.summe("abzuege")
        n = sum(1 for p in b.posten if p.art == "malus")
        g.karte("Gesamtbetrag netto", _eur(b.summe()), teile=[
            ("Laufende Unterhaltsreinigung", _eur(b.summe("turnus", "unterhalt"))),
            (f"Malus freigegeben ({n})", _eur(malus)), ("Abzüge / Gutschriften", _eur(abz))])


def _einzelposten(a, b) -> None:
    from html import escape

    from . import gestaltung as g
    from . import reinigungskosten_bericht as rb
    from .rechnungspruefung_kern import _eur as rp_eur          # Sätze mit bis zu 4 Nachkommastellen

    a.rk_filter = getattr(a, "rk_filter", None) or {"art": "", "status": "", "suche": ""}
    f = a.rk_filter
    arten = {x: sum(1 for p in b.posten if p.art == x) for x in rb.ARTEN}
    if f["art"] and not arten.get(f["art"]):
        f["art"] = ""
    with g.abschnitt("Einzelposten"):
        with ui.element("div").classes("n-filter"):
            chips = ui.element("div")
            status = ui.select({"": "Alle Status"} | {s: rb.STATUS[s] for s in rb.STATUS if any(p.status == s for p in b.posten)},
                               value=f["status"] if any(p.status == f["status"] for p in b.posten) else "").props(PROP).style(
                "width:210px")
            ui.input(placeholder="Zimmer, Nummer, Auslöser …", value=f["suche"], on_change=lambda e: neu(suche=e.value or "")
                     ).props("dense outlined dark debounce=350 clearable").style("width:230px")
        ort = ui.element("div").classes("n-abschnitt")

        def neu(**w):
            f.update(w)
            a.rk_mehr = 1
            zeigen()

        def zeigen():
            c = rb.filtern(b, **f)
            chips.clear()
            with chips:
                g.chips([("", "Alle", len(b.posten))] + [(x, t, arten[x]) for x, t in rb.ARTEN.items() if arten[x]], f["art"],
                        lambda k: neu(art=k))
            ort.clear()
            with ort:
                if not c.posten:
                    ui.label("Keine Posten für diese Auswahl.").classes("n-leer")
                    return
                n = SEITE * getattr(a, "rk_mehr", 1)
                zeilen = [[escape(p.nr) or "–", escape(rb.ARTEN[p.art]), escape(f"{p.standort} {p.ort}".strip()), rb._datum(p.datum),
                           escape(p.ausloeser), g.marke(rb.STATUS.get(p.status, p.status), FARBE.get(p.status, "")), str(p.menge),
                           rp_eur(p.einzel) if p.einzel else "–", _eur(p.betrag) if p.status in rb.ZAEHLT else "–"]
                          for p in c.posten[:n]]
                g.tafel([("Nr.", "g"), ("Leistungsart", ""), ("Zimmer / Raum", ""), ("Datum", ""), ("Auslöser", "g"),
                         ("Status", ""), ("Menge", "r"), ("Einzelpreis", "r"), ("Betrag", "r")], zeilen,
                        [f"{len(c.posten)} Posten", "", "", "", "", "", "", "", _eur(c.summe())])
                if len(c.posten) > n:
                    def mehr():
                        a.rk_mehr = getattr(a, "rk_mehr", 1) + 1
                        zeigen()
                    knopf(f"Weitere anzeigen ({n} von {len(c.posten)})", mehr, "leise", "expand_more")
        status.on_value_change(lambda e: neu(status=e.value or ""))
        zeigen()


async def _export(a, art: str) -> None:
    from . import reinigungskosten_bericht as rb
    from . import seiten

    f = getattr(a, "rk_filter", None) or {}
    text = " · ".join(x for x in (rb.ARTEN.get(f.get("art", ""), ""), rb.STATUS.get(f.get("status", ""), ""),
                                  f"„{f['suche']}“" if f.get("suche") else "") if x)
    b = rb.filtern(a.daten["bericht"], **f) if f else a.daten["bericht"]
    try:
        meldung, pfad = await run.io_bound(rb.export, b, art, text)
    except (PermissionError, ValueError, OSError) as exc:
        a.toast(f"Nicht gespeichert: {exc}", fehler=True, rueck=False)
        return
    a.toast(meldung if seiten._datei_oeffnen(str(pfad)) else f"{meldung} – {pfad}", rueck=False)


def _fehlende_saetze(a, fehlen: list[tuple[str, int]], s: dict, monat: str) -> None:
    """4.26.1: Welche Kostensätze fehlen – mit Weg zum Eintragen bzw. zur Kalkulationsmappe. 5.0: eine Zeile."""
    from . import gestaltung as g
    from . import gr_zugriff as gz

    text = "Kostensatz fehlt, deshalb nicht im Gesamtbetrag: " + ", ".join(f"{t} ({n})" for t, n in fehlen)
    if gz.hat("admin"):
        g.hinweis(text, "Kostensätze eintragen …", lambda: saetze_panel(a, s, monat))
    else:
        g.hinweis(text + ". Eintragen kann ein Administrator.")


def _uebersicht(auf) -> None:
    from . import reinigungskosten_kern as rk

    sp = "minmax(220px,1.6fr) 130px 130px 130px 90px"
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp};margin-top:10px"):
        for t in ("", "abgerechnet", "offen", "Prognose", "ohne Satz"):
            ui.label(t)
    for b, titel in rk.BLOECKE.items():
        minus = b in rk.MINUS
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
            ui.label(("− " if minus else "+ ") + titel).classes("m-name")
            wert = rk.D(auf.summen.get(b))             # 4.28.1: überwiegt die Gutschrift, steht ein Plus davor
            ui.label((("− " if wert > 0 else "+ ") if minus and wert else "") + _eur(str(abs(wert)) if minus else str(
                auf.summen.get(b)))).classes("m-mono")
            ui.label(_eur(auf.offen.get(b)) if rk.D(auf.offen.get(b)) else "").classes("m-mono m-zweite")
            ui.label(_eur(auf.prognose.get(b)) if rk.D(auf.prognose.get(b)) else "").classes("m-mono m-zweite")
            ui.label(str(auf.fehlt.get(b) or "")).classes("m-mono" + (" m-warn-text" if auf.fehlt.get(b) else ""))
    with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp};font-weight:700"):
        ui.label("= Gesamt")
        ui.label(_eur(auf.gesamt)).classes("m-mono")
    ui.label("Unterhaltsreinigung Zimmer: je bewohnter Woche; Liegenschaft aus dem Raumbuch ohne Zimmer. "
             "Grundreinigung zählt, sobald sie in der Reinigungsliste abgehakt oder von der Gebäudereinigung "
             "bestätigt ist; Wasserhygiene laut Plan (vergangene Spültermine); Sonderreinigung nach Abnahme. "
             "„offen“ = noch nicht erledigt/abgenommen, „Prognose“ = laut Planung, „ohne Satz“ = Kostensatz fehlt. "
             "Malus nur, wenn von Vorgesetzten freigegeben.").classes("m-zweite").style("white-space:normal;margin-top:4px")


def _positionen(auf) -> None:
    from . import reinigungskosten_kern as rk

    sp = "104px 70px minmax(80px,.7fr) minmax(150px,1fr) minmax(160px,2fr) 56px 90px 100px 160px"
    for b, titel in rk.BLOECKE.items():
        zs = [z for z in auf.zeilen if z.block == b]
        if not zs:
            continue
        with ui.expansion(f"{titel} · {len(zs)} Positionen", icon="receipt_long").classes("m-exp").style(
                "margin-top:6px"):
            with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
                for t in ("Datum", "Standort", "Zimmer / Raum", "Kennung", "Leistung", "Menge", "Satz", "Betrag",
                          "Status"):
                    ui.label(t)
            for z in zs:
                with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{sp}"):
                    ui.label(_d(z.datum)).classes("m-mono")
                    ui.label(z.standort).classes("m-mono")
                    ui.label(z.ort).classes("m-mono").style("white-space:normal")
                    ui.label(z.kennung.replace("|", " · ")).classes("m-mono m-zweite").style(
                        "white-space:normal;word-break:break-word")
                    ui.label(z.text).classes("m-zweite").style("white-space:normal")
                    ui.label(str(z.menge)).classes("m-mono")
                    ui.label(_eur(z.satz) if z.satz else "").classes("m-mono m-zweite")
                    ui.label(_eur(z.betrag) if z.betrag else "Satz fehlt").classes(
                        "m-mono" + ("" if z.betrag else " m-warn-text"))
                    ui.label(rk.STATUS.get(z.status, z.status)).classes(f"m-kstufe {FARBE.get(z.status, '')}")


# ---- Kostensätze -----------------------------------------------------------------------------------------------------

def _preis_da(s: dict) -> bool:
    return bool(s["unterhalt"]["satz"] or s["wasserhygiene"]["preis"] or any(s["grundreinigung"]["saetze"].values()))


def _ab_feld(a, s: dict, monat: str):
    """4.27: Ab wann die eingegebenen Preise gelten – berichtigen oder neuer Preisstand ab einem Monat."""
    from . import reinigungskosten_kern as rk

    wahl = {s["ab"]: f"Stand „{rk.stand_text(s['ab'])}“ berichtigen"}
    n = a.heute.year * 12 + a.heute.month - 1
    monate = {f"{x // 12}-{x % 12 + 1:02d}" for x in range(n - 12, n + 13)} | {monat}
    for m in sorted(monate):
        wahl.setdefault(m, f"Neue Preise ab {MONATE[int(m[5:7]) - 1]} {m[:4]}")
    return ui.select(wahl, value=monat if _preis_da(s) else s["ab"], label="Preise gelten").classes("m-feld").props(PROP)


def _preisstaende(a, s: dict, darf: bool) -> None:
    from . import reinigungskosten_kern as rk

    st = rk.preisstaende()
    if len(st) < 2:
        return
    ui.label("Preisstände").classes("m-abschnitt")
    for ab in reversed(st):
        with ui.element("div").classes("m-paktionen m-rk-stand").style("align-items:center"):
            ui.label(rk.stand_text(ab) + (" – hier angezeigt" if ab == s["ab"] else "")).classes("m-name").style("flex:1")
            if ab != s["ab"]:
                knopf("Ansehen", lambda ab=ab: saetze_panel(a, rk.saetze("0" if ab == rk.ANFANG else ab),
                                                            f"{a.heute:%Y-%m}" if ab == rk.ANFANG else ab), "leise")
            if darf and ab != rk.ANFANG:
                async def weg(ab=ab):
                    if await a.aendern_leicht(rk.preisstand_loeschen, ab):
                        a.panel_zu()
                knopf("Löschen", weg, "leise", "delete", "Danach gilt wieder der Preisstand davor")


def saetze_panel(a, s: dict, monat: str = "") -> None:
    monat = monat or f"{a.heute:%Y-%m}"

    from . import gr_zugriff as gz
    from . import internat_reinigung as ir
    from . import reinigungskosten_kern as rk

    def k(w: str) -> str:
        return (w or "").replace(".", ",")

    def bauen():
        darf = gz.hat("admin")
        ui.label("Gelten für alle Standorte. Leer = Satz fehlt (die Leistung wird gezählt, aber nicht berechnet). "
                 "Ändern dürfen Admins.").classes("m-ptext")
        ui.label(f"Angezeigt: Preise {rk.stand_text(s['ab'])}.").classes("m-name")
        ab = _ab_feld(a, s, monat)
        ui.label("Der Monat gilt für alle Preise unten. „Berichtigen“ ändert auch zurückliegende offene Monate. Regeln (Tage, Zählweise, Schalter, Raumgruppen) gelten immer "
                 "für alle offenen Monate. Abgeschlossene Monate ändern sich nie.").classes("m-zweite").style(
            "white-space:normal")
        _preisstaende(a, s, darf)
        ui.label("Unterhaltsreinigung").classes("m-abschnitt")                     # 4.25
        ui.label("Zimmer: 1× pro Woche, wenn das Zimmer in der Woche an mindestens einem Tag bewohnt ist (eine Woche "
                 "mit Grundreinigung zählt nicht). Liegenschaft: Raumbuch der Gebäudereinigung ohne die Zimmer.").classes(
            "m-zweite").style("white-space:normal")
        uh = ui.input("€ je Zimmer und Woche", value=k((s.get("unterhalt") or {}).get("satz", ""))).classes(
            "m-feld").props("dense outlined dark")
        try:
            from . import gebaeudereinigung_kern as gr

            rgs = gr.raumbuch()["raumgruppen"]
        except Exception:                              # noqa: BLE001
            rgs = {}
        zrg = None
        if rgs:
            zrg = ui.select({c: f"{c} – {v.get('bezeichnung', c)}" for c, v in sorted(rgs.items())},
                            value=sorted(rk.zimmer_raumgruppen(rgs, s)), multiple=True,
                            label="Raumgruppen im Raumbuch, die Zimmer sind").classes("m-feld").props(
                PROP + " use-chips")
        ui.label("Grundreinigung (jede beauftragte Reinigung aus der Reinigungsliste)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(2,minmax(160px,1fr));gap:8px"):
            gr_f = {kat: ui.input(f"{t} €", value=k(s["grundreinigung"]["saetze"].get(kat, ""))).classes(
                "m-feld").props("dense outlined dark") for kat, t in ir.KATEGORIEN.items()}
            zw = ui.select(ir.ZAEHLWEISE, value=s["grundreinigung"]["zaehlweise"], label="Zählweise").classes(
                "m-feld").props(PROP)
        ui.label("Wasserhygiene (Spülung bei Leerstand)").classes("m-abschnitt")
        w = s["wasserhygiene"]
        with ui.element("div").style("display:grid;grid-template-columns:repeat(3,minmax(120px,1fr));gap:8px"):
            sw = ui.number("leer ab (Tage)", value=w["schwelle_tage"], min=1, max=365, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            iv = ui.number("danach alle (Tage)", value=w["intervall_tage"], min=1, max=90, step=1, format="%d").classes(
                "m-feld").props("dense outlined dark")
            ws_ = ui.input("€ je Stunde (Vertrag)", value=k(w.get("stundensatz", ""))).classes("m-feld").props(
                "dense outlined dark")
            wm = ui.number("Minuten je Zimmer und Spülung", value=w.get("minuten") or 0, min=0, max=240, step=1,
                           format="%d").classes("m-feld").props("dense outlined dark")
            pr = ui.input("€ je Spülung (oder aus Stunde × Minuten)", value=k(w["preis"])).classes("m-feld").props(
                "dense outlined dark")
            prg = ui.input("€ je Spülung Gästezimmer (leer = wie oben)", value=k(w.get("preis_gaeste", ""))).classes(
                "m-feld").props("dense outlined dark")
        fb = ui.switch("Zimmer mit Bad über den Flur nicht zählen", value=w["flurbad_ausnehmen"]).props("dense")
        ui.label("Sonderreinigung (Tickets ohne eigenen Preis)").classes("m-abschnitt")
        with ui.element("div").style("display:grid;grid-template-columns:repeat(2,minmax(160px,1fr));gap:8px"):
            so_std = ui.input("Standard € je Ticket", value=k(s["sonder"]["standard"])).classes("m-feld").props(
                "dense outlined dark")
            so = {kat: ui.input(f"{t} €", value=k(s["sonder"]["je_kategorie"].get(kat, ""))).classes(
                "m-feld").props("dense outlined dark") for kat, t in rk.SONDER_KATEGORIEN.items()}
        ui.label("Regeln").classes("m-abschnitt")
        wp = ui.switch("Wasserhygiene laut Plan abrechnen (vergangene Spültermine zählen ohne Bestätigung; "
                       "„entfallen“ in der Gebäudereinigung zählt nicht)", value=s.get("wh_laut_plan", True)).props("dense")
        nb = ui.switch("Grundreinigung nur abrechnen, wenn erledigt – in der Reinigungsliste des Internats abgehakt "
                       "oder von der Gebäudereinigung bestätigt",
                       value=s["nur_bestaetigt"]).props("dense")
        na = ui.switch("Sonderreinigung erst nach Abnahme „in Ordnung“ abrechnen",
                       value=s["sonder_nach_abnahme"]).props("dense")

        async def speichern():
            if await a.aendern_leicht(rk.saetze_setzen, {
                    "unterhalt": {"satz": uh.value or ""},
                    **({"zimmer_raumgruppen": list(zrg.value or [])} if zrg is not None else {}),
                    "grundreinigung": {"saetze": {kat: f.value or "" for kat, f in gr_f.items()},
                                       "zaehlweise": zw.value},
                    "wasserhygiene": {"schwelle_tage": int(sw.value or 0), "intervall_tage": int(iv.value or 0),
                                      "preis": pr.value or "", "flurbad_ausnehmen": bool(fb.value),
                                      "preis_gaeste": prg.value or "", "stundensatz": ws_.value or "",
                                      "minuten": int(wm.value or 0)},
                    "sonder": {"standard": so_std.value or "", "je_kategorie": {kat: f.value or ""
                                                                                for kat, f in so.items()}},
                    "nur_bestaetigt": bool(nb.value), "sonder_nach_abnahme": bool(na.value),
                    "wh_laut_plan": bool(wp.value)}, ab.value):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            if darf:
                knopf("Speichern", speichern, "primaer", "save")
            knopf("Schließen", a.panel_zu, "leise")

    def oben():
        if not gz.hat("admin"):
            return
        import tempfile
        import uuid
        from pathlib import Path

        ordner = Path(tempfile.gettempdir()) / "belegung_uploads" / uuid.uuid4().hex[:8]

        async def hochgeladen(e):
            f = e.files[0] if hasattr(e, "files") else e.file
            ordner.mkdir(parents=True, exist_ok=True)
            ziel = ordner / "kalkulation.xlsx"
            await f.save(ziel)
            up.reset()
            await kalkulation_vorschau(a, ziel, s, monat)
        up = ui.upload(auto_upload=True, on_upload=hochgeladen).props('accept=".xlsx,.xlsm"').classes("hidden")
        knopf("Aus Kalkulationsmappe übernehmen …", lambda: up.run_method("pickFiles"), "", "upload_file",
              "Preise aus der Kalkulationsmappe des Reinigungsvertrags (Sonderleistungen, Raumlisten) übernehmen")

    def alles():
        oben()
        bauen()
    a.panel("Kostensätze der Reinigung", alles)


async def kalkulation_vorschau(a, pfad, s: dict, monat: str) -> None:
    """4.26: Werte aus der Kalkulationsmappe zeigen – erst nach „Übernehmen“ wird gespeichert."""
    from . import kalkulation_import as ki
    from . import reinigungskosten_kern as rk
    from . import standort_kern

    from . import standort_schutz

    st = getattr(a, "rk_kalk_standort", "GS")
    if st not in standort_schutz.erlaubt():             # 5.2
        st = standort_kern.aktiv().kurz
    try:
        kal = await run.io_bound(ki.lesen, pfad, st)
    except ValueError as exc:
        a.toast(str(exc), fehler=True, rueck=False)
        return
    zustand = {"minuten": int(s["wasserhygiene"].get("minuten") or 5)}

    def e(x: str) -> str:
        return _eur(x) + (f" ({x.replace('.', ',')} €)" if x and len(x.split(".")[-1]) > 2 else "") if x else "– nicht gefunden"

    def bauen():
        ui.label("Gefunden in der Kalkulationsmappe. Gespeichert wird erst mit „Übernehmen“; Mieter-Apartments und "
                 "die übrigen Einstellungen bleiben, wie sie sind.").classes("m-ptext")
        name = standort_kern.STANDORTE.get(st).name if st in standort_kern.STANDORTE else st

        async def anderer(ev):
            a.rk_kalk_standort = ev.value
            await kalkulation_vorschau(a, pfad, s, monat)
        ui.select(standort_schutz.namen(), value=st,
                  label="Unterhaltsreinigung berechnen aus den Zimmern von", on_change=anderer).classes(
            "m-feld").props(PROP)
        for titel, wert in (("Grundreinigung (Auszug / vor Einzug)", e(kal.grund)),
                            ("  + Betten beziehen", e(kal.betten)), ("  + Service-Zimmer", e(kal.service)),
                            ("Grundreinigung Gästezimmer", e(kal.gaeste)),
                            ("Wasserhygiene je Stunde", e(kal.wh_stunde)),
                            (f"Unterhaltsreinigung je Zimmer und Woche (Ø {name})", e(kal.uhr_satz))):
            with ui.element("div").classes("m-raster m-zeile").style("grid-template-columns:minmax(0,1fr) 220px"):
                ui.label(titel).classes("m-name" if not titel.startswith("  ") else "m-zweite").style(
                    "white-space:normal")
                ui.label(wert).classes("m-mono")
        if kal.zimmer:
            ui.label(f"Ø aus {kal.zimmer} Teilnehmerzimmern in der Kalkulation (Ø {kal.flaeche_schnitt.replace('.', ',')} "
                     f"m², Fläche ÷ Leistung × Stundensatz){f'; {kal.ohne_reinigung} mit „keine Reinigung“ nicht gezählt' if kal.ohne_reinigung else ''}. "
                     "Abgerechnet werden nur die belegten Zimmer aus INNternat – je Woche ein Satz.").classes(
                "m-zweite").style("white-space:normal")
        mi = ui.number("Minuten Wasserhygiene je Zimmer und Spülung", value=zustand["minuten"], min=1, max=240,
                       step=1, format="%d").classes("m-feld").props("dense outlined dark")
        ab = _ab_feld(a, s, monat)
        if kal.fehlt:
            ui.label("Nicht gefunden: " + ", ".join(kal.fehlt)).classes("m-warn-text")

        async def uebernehmen():
            werte = ki.saetze_werte(kal, rk.saetze("0" if ab.value == rk.ANFANG else ab.value), int(mi.value or 0))
            if await a.aendern_leicht(rk.saetze_setzen, werte, ab.value):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Übernehmen", uebernehmen, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Kostensätze aus der Kalkulationsmappe", bauen)
