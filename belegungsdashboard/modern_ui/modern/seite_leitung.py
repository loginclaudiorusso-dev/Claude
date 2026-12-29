"""5.0: Ansicht der Unternehmensleitung – sechs Kennzahlen, ein Verlauf über sechs Monate, sonst nichts."""

from __future__ import annotations

from nicegui import ui

from . import gestaltung as g
from . import leitung_kern as lk
from .ui_bausteine import knopf, leer


def _eur(x) -> str:
    from .gebaeudereinigung_kern import eur

    return eur(x).replace(",00 €", " €") if abs(x) >= 1000 and x == int(x) else eur(x)


def _euro(x) -> str:
    """Große Beträge ohne Cent – die Karte soll auf einen Blick lesbar sein."""
    return f"{round(x):,} €".replace(",", ".")


def _pp(x: float | None) -> tuple[str, str] | None:
    if x is None:
        return None
    if not x:
        return "unverändert zum Vorzeitraum", ""
    return f"{'▲' if x > 0 else '▼'} {abs(x):.1f} Prozentpunkte zum Vorzeitraum".replace(".", ","), "gut" if x > 0 else "schlecht"


def _proz(x: float | None, laeuft: bool) -> tuple[str, str] | None:
    if x is None:
        return ("Zeitraum läuft noch – kein Trend", "") if laeuft else ("Trend: keine vollständigen Vergleichsdaten", "")
    return f"{'▲' if x > 0 else '▼' if x < 0 else ''} {abs(x):.1f} % zum Vorzeitraum".replace(".", ",").strip(), \
        "gut" if x > 0 else "schlecht" if x < 0 else ""


def _standorte(a) -> list[str]:
    from . import benutzer_kern as bk

    erlaubt = bk.erlaubte_standorte()
    w = getattr(a, "le_standort", "alle")
    return [w] if w in erlaubt else erlaubt


def daten(a) -> None:
    from .reinigungskosten_ui import weiter

    spanne = getattr(a, "le_spanne", "monat")
    if getattr(a, "le_monat", None) is None:           # Start: der letzte abgeschlossene Monat
        a.le_monat = weiter("monat", f"{a.heute:%Y-%m}", -1)
    a.daten = {"bericht": lk.bericht(spanne, a.le_monat, _standorte(a), a.heute), "spanne": spanne}


def zeichnen(a) -> None:
    from . import benutzer_kern as bk
    from . import standort_kern as sk
    from .reinigungskosten_ui import spanne_text, weiter

    if not a.daten or "bericht" not in a.daten:
        with a.inhalt:
            leer("Diese Kennzahlen sind der Unternehmensleitung vorbehalten.")
        return
    b, spanne = a.daten["bericht"], a.daten["spanne"]
    k = b.jetzt

    def setzen(**w):
        for x, y in w.items():
            setattr(a, x, y)
        return a.laden(voll=False)
    with a.inhalt, g.seite():
        with g.werkzeuge():
            g.chips([(s, t, None) for s, t in lk.SPANNEN.items()], spanne, lambda s: setzen(le_spanne=s))
            with ui.element("div").classes("n-zeitraum"):
                knopf("", lambda: setzen(le_monat=weiter(spanne, a.le_monat, -1)), "leise", "chevron_left", "Früher")
                ui.label(spanne_text(spanne, a.le_monat)).classes("n-zr")
                if weiter(spanne, a.le_monat, 1)[:7] <= f"{a.heute:%Y-%m}" or lk.monate_von(spanne, weiter(
                        spanne, a.le_monat, 1))[0] <= f"{a.heute:%Y-%m}":
                    knopf("", lambda: setzen(le_monat=weiter(spanne, a.le_monat, 1)), "leise", "chevron_right", "Später")
            if k.laeuft:
                ui.html(g.marke("läuft noch – Stand gestern", "warn"), sanitize=False)
            g.luecke()
            erlaubt = bk.erlaubte_standorte()
            if len(erlaubt) > 1:
                ui.select({"alle": "Alle Standorte" if len(erlaubt) == 3 else "Meine Standorte"} | {s: sk.STANDORTE[s].name for s in erlaubt},
                          value=getattr(a, "le_standort", "alle") if getattr(a, "le_standort", "alle") in (*erlaubt, "alle")
                          else "alle", label="Standort", on_change=lambda e: setzen(le_standort=e.value)).props(
                    g.FELD).style("width:200px")
        _karten(b)
        _hinweise(k)
        with g.abschnitt("Belegungsquote und Reinigungskosten", "die letzten sechs Monate"):
            _verlauf(a, b.verlauf)


KEINE = "keine Daten"


def _karten(b) -> None:
    k, v = b.jetzt, b.vorher
    with ui.element("div").classes("n-karten drei"):
        g.karte("Belegungsquote", KEINE if k.quote is None else f"{k.quote:.1f} %".replace(".", ","),
                trend=_pp(lk.trend_punkte(k, v)), zusatz="Belegte von nutzbaren Zimmern, ohne gesperrte", leer=k.quote is None)
        g.karte("Belegte Zimmer", KEINE if k.belegt is None else f"{k.belegt} / {k.nutzbar}", leer=k.belegt is None,
                zusatz="" if k.belegt is None else "im Durchschnitt je Nacht",
                teile=None if k.belegt is None else [("Internat", str(k.internat)), ("Gäste", str(k.gaeste)),
                                                    ("Leerstand", str(k.nutzbar - k.belegt))])
        g.karte("Erlöse netto", KEINE if k.erloes is None else _euro(k.erloes), leer=k.erloes is None,
                trend=None if k.erloes is None else _proz(lk.trend_prozent(k, v), k.laeuft),
                zusatz="Preisliste und Mieten" if k.erloes is not None else "Für diesen Zeitraum ist keine Preisliste hinterlegt.")
        c = k.kosten
        g.karte("Reinigungskosten netto", KEINE if c is None else _euro(k.kosten_summe), leer=c is None, teile=None if c is None else [
            ("Laufend", _euro(c["laufend"])), ("Grundreinigung", _euro(c["grund"])), ("Wasserhygiene", _euro(c["wasser"])),
            ("Sonderreinigung", _euro(c["sonder"]))] + ([("Abzüge und Malus", _euro(c["abzuege"] + c["malus"]))]
                                                        if c["abzuege"] + c["malus"] else []))
        e = k.ergebnis
        g.karte("Ergebnis", KEINE if e is None else _euro(e), leer=e is None, zusatz="Erlöse minus Reinigungskosten",
                teile=None if k.kostenquote is None else [("Anteil Reinigungskosten an den Erlösen",
                                                          f"{k.kostenquote:.1f} %".replace(".", ","))])
        g.karte("Malus-Abzüge", KEINE if c is None else _eur(-c["malus"]), leer=c is None,
                zusatz="" if c is None else f"{k.malus_faelle} freigegebene{'r' if k.malus_faelle == 1 else ''} "
                                            f"{'Fall' if k.malus_faelle == 1 else 'Fälle'}")


def _hinweise(k) -> None:
    from . import standort_kern as sk

    def namen(s) -> str:
        return ", ".join(sk.STANDORTE[x].name for x in sorted(s))
    t = []
    if k.fehlt:
        t.append(f"Belegung nicht vollständig: {namen(k.fehlt)}")
    if k.kosten_fehlt:
        t.append(f"Reinigungskosten nicht vollständig: {namen(k.kosten_fehlt)}")
    if k.ohne_preis:
        t.append(f"{k.ohne_preis} Übernachtungen ohne hinterlegten Preis fehlen in den Erlösen")
    if k.ust_unklar:
        t.append("Bei einigen Preisen fehlt der USt-Satz, sie sind brutto enthalten")
    if t:
        ui.label(". ".join(t) + ".").classes("n-beiwerk")


def verlauf_option(ms: list[lk.Monat], f: dict) -> dict:
    """Ein Diagramm, zwei Bereiche mit gemeinsamer Zeitachse: oben die Quote als Linie, unten die Kosten als Säulen.
    So lassen sich beide vergleichen, ohne dass zwei Skalen übereinander liegen. Rein."""
    from .reinigungskosten_ui import MONATE

    x = [f"{MONATE[int(m.monat[5:7]) - 1][:3]} {m.monat[2:4]}" for m in ms]
    q = [None if m.quote is None else round(m.quote, 1) for m in ms]
    kk = [None if m.kosten_summe is None else round(float(m.kosten_summe)) for m in ms]
    da = [w for w in q if w is not None]
    text = {"color": f["text2"], "fontSize": 12.5, "fontFamily": "inherit"}
    achse = {"type": "category", "data": x, "axisTick": {"show": False}, "axisLine": {"lineStyle": {"color": f["rand2"]}}}
    return {
        "animation": False, "textStyle": {"fontFamily": "inherit"},
        "title": [{"text": "Belegungsquote in %", "left": 0, "top": 0, "textStyle": {**text, "fontWeight": 600}},
                  {"text": "Reinigungskosten netto in €", "left": 0, "top": "50%", "textStyle": {**text, "fontWeight": 600}}],
        "grid": [{"left": 8, "right": 8, "top": 52, "height": "27%"}, {"left": 8, "right": 8, "top": "66%", "bottom": 28}],
        "xAxis": [{**achse, "gridIndex": 0, "axisLabel": {"show": False}}, {**achse, "gridIndex": 1, "axisLabel": text}],
        "yAxis": [{"gridIndex": 0, "show": False, "min": max(0, min(da) - 12) if da else 0, "max": min(104, max(da) + 6) if da else 100},
                  {"gridIndex": 1, "show": False, "min": 0}],
        "series": [
            {"type": "line", "data": q, "symbol": "circle", "symbolSize": 8, "lineStyle": {"width": 3, "color": f["akzent"]},
             "itemStyle": {"color": f["akzent"]}, "label": {"show": True, "position": "top", "distance": 8, "color": f["text"],
                                                           "fontSize": 12.5, "fontWeight": 600, ":formatter":
                                                           "p => p.value == null ? '' : p.value.toLocaleString('de-DE', {minimumFractionDigits: 1}) + ' %'"}},
            {"type": "bar", "xAxisIndex": 1, "yAxisIndex": 1, "data": kk, "barWidth": "46%",
             "itemStyle": {"color": f["text3"], "borderRadius": [4, 4, 0, 0]},
             "label": {"show": True, "position": "top", "color": f["text"], "fontSize": 12.5, "fontWeight": 600,
                       ":formatter": "p => p.value == null ? '' : p.value.toLocaleString('de-DE') + ' €'"}}]}


def _verlauf(a, ms: list[lk.Monat]) -> None:
    from . import themes

    if all(m.quote is None and m.kosten_summe is None for m in ms):
        ui.label("Für diese Monate gibt es noch keine Daten.").classes("n-leer")
        return
    with ui.element("div").classes("n-karte"):
        ui.echart(verlauf_option(ms, themes.farben(themes.AKTIV)), renderer="svg").style("height:320px;width:100%").props(
            'role="img" aria-label="Belegungsquote und Reinigungskosten der letzten sechs Monate"')
