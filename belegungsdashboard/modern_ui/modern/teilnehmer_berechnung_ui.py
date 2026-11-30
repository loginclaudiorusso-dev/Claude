"""1.82: Teilnehmer-Prognose → Ansicht „Berechnung“ – wie bei der Belegungsprognose: oben die Monate zum Auswählen,
darunter Schritt für Schritt in einfachen Worten, wie die Zahl entsteht – mit Formel (LaTeX/MathML), eingesetzten
Zahlen, Legende der Zeichen und dem Backtest."""

from __future__ import annotations

from nicegui import ui

from . import bestand_prognose as bp
from . import teilnehmer_rechenweg_kern as tr
from .prognose_berechnung_ui import _formel_block, _mathml, begriffe
from .ui_bausteine import knopf, leer

MONATE_VORAUS = 12
GLOSSAR = (("Planwert", "Der mittlere von 1000 durchgespielten Verläufen – die Hälfte liegt darunter, die Hälfte darüber."),
           ("Spanne", "In 8 von 10 Verläufen liegt die Zahl in diesem Bereich."),
           ("Bekannt", "Schon in der Maßnahme oder fest angemeldet."),
           ("Verbleibskurve", "Wie viele nach 30, 90, 180 Tagen noch da sind – gemessen an früheren Aufenthalten."),
           ("Übergang", "Wechsel aus Assessment oder Vorbereitung in eine Hauptmaßnahme."))


def monate(e: bp.Ergebnis, art: str) -> list[tuple[int, object, int, int, int]]:
    """(k, Monat, Planwert, von, bis) für die nächsten Monate – rein."""
    z = e.zeile(None if art in ("", "Alle") else art)
    return [(k, e.monate[k], round(float(e.median[z, k])), round(float(e.p10[z, k])), round(float(e.p90[z, k])))
            for k in range(1, min(MONATE_VORAUS + 1, len(e.monate)))]


def zeichnen(a, d: dict) -> None:
    from . import bestand_prognose_ui as bpu
    from .ui_bausteine import im_band

    erg = d["erg"]
    md: bp.Modell = erg["modell"]
    e: bp.Ergebnis = erg["szenarien"]["basis"]
    art = getattr(a, "mn_art", "Alle")
    if art not in md.arten:
        art = "Alle"
    with a.werkzeuge:
        if im_band():
            from . import band_ui

            with band_ui.gruppe("Maßnahme", "m-bg-auto"):
                bpu._art_band(a, md, art)
        else:
            ui.select({"Alle": "Alle Maßnahmen", **{x: bp.kurzname(x) for x in md.arten}}, value=art,
                      on_change=lambda ev: a.setzen(mn_art=ev.value, laden=False)).props(
                'dense outlined dark options-dense popup-content-class="m-popup"').style("width:230px")
    name = "Alle Maßnahmen" if art == "Alle" else bp.kurzname(art)
    ms = monate(e, art)
    a.status_info = f"Stichtag {erg['letzter']:%d.%m.%Y} · {len(md.faelle)} Aufenthalte · {bp.DURCHLAEUFE} Verläufe"
    with a.inhalt, ui.element("div").classes("m-ex m-rb"):
        if not ms:
            leer("Für diese Auswahl gibt es keine Prognosemonate.")
            return
        ks = [k for k, *_ in ms]
        if getattr(a, "mn_rw_monat", None) not in ks:
            a.mn_rw_monat = ks[5] if len(ks) > 5 else ks[0]
        with ui.element("section").classes("m-block"):
            with ui.element("div").classes("m-paktionen").style("align-items:center"):
                ui.html('<b class="m-fx-zeichen">ƒx</b>', sanitize=False)
                ui.label(f"So entsteht die Teilnehmer-Prognose · {name}").classes("m-btitel")
                ui.label(f"Szenario „normal“ · Datenstand {erg['letzter']:%d.%m.%Y}").classes("m-zweite")
                knopf("Zum Diagramm", lambda: a.oeffnen("auswertung", ansicht="massnahmen", mn_ansicht="prognose"),
                      "leise", "show_chart", "Zurück zur Teilnehmer-Prognose").style("margin-left:auto")
            ui.label("Wählen Sie einen Monat und oben im Menüband die Maßnahme. Darunter steht Schritt für Schritt in "
                     "einfachen Worten, wie die Zahl zustande kommt – Formel, eingesetzte Zahlen und eine Legende "
                     "der Zeichen stehen bei jedem Schritt direkt darunter.").classes("m-zweite")
            with ui.element("div").classes("m-rb-monate"):
                for k, mon, plan, lo, hi in ms:
                    b = ui.element("button").classes("m-rb-monat" + (" an" if k == a.mn_rw_monat else ""))
                    with b:
                        ui.label(tr._m(mon)).classes("m-name")
                        ui.label(f"rund {plan} ({lo}–{hi})").classes("m-zweite")
                    b.on("click", lambda k=k: a.setzen(mn_rw_monat=k, laden=False))
        k = a.mn_rw_monat
        try:
            faktor = float(((d.get("szen") or {}).get("basis") or {}).get("faktor") or 0)
            schritte = tr.rechenweg(md, e, art, k, faktor)
        except Exception as exc:                          # noqa: BLE001 – lieber erklären als abstürzen
            schritte = []
            ui.label(f"Der Rechenweg ließ sich nicht nachrechnen: {exc}").classes("m-zweite")
        if not schritte:
            leer("Für diesen Monat liegt kein Rechenweg vor.")
            return
        ergebnis = schritte[-1]
        with ui.element("section").classes("m-block m-rb-kurz"):
            ui.label(f"Kurz gesagt – {tr._m(e.monate[k])}").classes("m-rb-mk")
            ui.label(ergebnis.einfach or ergebnis.rechnung).classes("m-rb-satz")
        ui.label(f"So entsteht die Zahl – in {len(schritte)} Schritten").classes("m-abschnitt")
        for n, s in enumerate(schritte, 1):
            with ui.element("section").classes("m-block m-rb-schritt"):
                with ui.element("div").classes("m-rb-kopf"):
                    ui.label(str(n)).classes("m-rb-nr")
                    with ui.element("div"):
                        ui.label(s.kurz or s.titel).classes("m-name")
                        if s.kurz and s.kurz != s.titel:
                            ui.label(s.titel).classes("m-zweite")
                if s.einfach:
                    ui.label(s.einfach).classes("m-rb-text")
                if s.formel or s.rechnung or s.details or s.tex:
                    with ui.element("div").classes("m-rb-formel"):
                        _formel_block(s)
        _backtest(erg, art)
        begriffe(GLOSSAR)


def _backtest(erg: dict, art: str) -> None:
    """Rückblick: so lag die Simulation früher (blind gerechnet) – je Monat Ist und Planwert."""
    from . import bestand_prognose_ui as bpu

    ui.label("Backtest – so lag die Teilnehmer-Prognose früher").classes("m-abschnitt")
    rb = (erg.get("rueckblick_je") or {}).get(art) or erg.get("rueckblick")
    ui.html('<div class="m-rb-tex">' + "".join(_mathml(t) for t in (
        r"\mathrm{MAE}_h = \frac{1}{n} \sum_{i=1}^{n} \left\lvert \hat{x}_{i+h \mid i} - x_{i+h} \right\rvert",
        r"\mathrm{WAPE}_h = \frac{\sum_i \left\lvert \hat{x}_{i+h \mid i} - x_{i+h} \right\rvert}{\sum_i x_{i+h}}",
        r"\text{Treffer} = \#\left\{ i : x_{i+h} \in I_{80,\, i+h \mid i} \right\}")) + "</div>", sanitize=False)
    with ui.element("div").classes("m-rb-leg"):
        for z, t in ((r"\hat{x}_{i+h \mid i}", "Prognose vom früheren Stichtag i für h Monate voraus (blind gerechnet)"),
                     (r"x", "was wirklich kam (Ist)"), (r"n", "Anzahl früherer Stichtage"),
                     (r"\mathrm{MAE}", "mittlerer absoluter Fehler (Teilnehmende)"),
                     (r"\mathrm{WAPE}", "Fehler im Verhältnis zur Ist-Menge (Prozent)"),
                     (r"I_{80}", "80-%-Spanne der Prognose")):
            ui.html(_mathml(z, block=False), sanitize=False).classes("m-rb-leg-z")
            ui.label(t).classes("m-rb-leg-t")
    if rb:
        bpu._rueckblick(rb)
    else:
        leer("Für den Backtest braucht es mehr Monate Historie im Maßnahmen-Pivot.")
