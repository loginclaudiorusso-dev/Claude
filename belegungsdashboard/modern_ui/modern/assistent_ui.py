"""4.23: KI-Assistent → Schnellauskunft als Vollflächen-Oberfläche.

* **Seitenleiste:** Neues Gespräch, Suche, *Angepinnt*, *Verlauf* (Heute, Gestern, Diese Woche, Älter) und
  *Schnellzugriff* – nur Fragen, die der Assistent sicher aus den Daten beantwortet (Belegung, Prognose, Anreisen,
  Mieter, Standortvergleich), mit dem oben gewählten Standort.
* **Hauptbereich:** Kopf (Titel, Standort, woher die Antworten kommen), Nachrichten (Frage rechts, Antwort als Karte
  mit Hauptzahl, Text, Tabelle, Herkunft, Folgefragen, Kopieren), Eingabe unten (Enter senden, Shift+Enter Zeile).
* Verläufe nur auf diesem PC (``assistent_verlauf``). Antworten wie bisher: erst aus den Daten, dann die lokale KI.
"""

from __future__ import annotations

import html
import re
from datetime import date, datetime

from nicegui import run, ui

from . import assistent_verlauf as av
from .ui_bausteine import attr, knopf

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember"]
STANDORTE = {"": "Alle", "Goslar": "Goslar", "Bad Pyrmont": "Bad Pyrmont", "Weser-Ems": "Weser-Ems"}
QUELLE_TEXT = {"aus den Daten berechnet": "aus den Daten berechnet", "KI": "lokale KI", "hinweis": "Hinweis"}


def _standorte() -> dict[str, str]:
    """5.2: nur freigegebene Standorte; „Alle“ nur, wer für alle freigegeben ist."""
    from . import standort_schutz as ss

    return STANDORTE if ss.alle() else {n: n for n in ss.namen().values()}


def _in(st: str) -> str:
    return f" in {st}" if st else ""


def schnellzugriff(st: str, heute: date) -> list[tuple[str, str, list[tuple[str, str]]]]:
    """[(Thema, Symbol, [(Beschriftung, Frage)])] – Fragen im Umfang des Assistenten, mit Standort. Rein."""
    naechster = MONATE[heute.month % 12]
    entw = st or "Goslar"
    return [
        ("Belegung", "hotel", [("Belegung heute", f"Wie ist die Belegung heute{_in(st)}?"),
                               ("Freie Plätze", f"Wie viele Plätze sind{_in(st)} frei?"),
                               ("Vollstes Haus", "Welches Haus ist am vollsten?")]),
        ("Prognose", "trending_up", [(f"Prognose {naechster}", f"Prognose für {naechster}{_in(st)}"),
                                     ("Nächste 3 Monate", "Prognose nächste 3 Monate"),
                                     ("Wie gut ist die Prognose?", "Wie gut ist die Prognose?")]),
        ("Anreisen", "flight_land", [("Nächste Woche", f"Anreisen nächste Woche{_in(st)}"),
                                     ("Nächste 4 Wochen", f"Anreisen nächste 4 Wochen{_in(st)}")]),
        ("Mieter & Vergleich", "compare_arrows", [("Mieter", "Wie viele Mieter haben wir?"),
                                                  ("Standorte vergleichen", "Vergleich der Standorte"),
                                                  (f"Entwicklung {entw}",
                                                   f"Wie hat sich {entw} in den letzten 6 Monaten entwickelt?")]),
    ]


def hauptzahl(text: str) -> tuple[str, str]:
    """Die erste fette, kurze Angabe mit einer Zahl als Hauptzahl – (Zahl, Rest-Text). Rein."""
    m = re.search(r"\*\*([^*\n]{1,24})\*\*", text or "")
    if m and re.search(r"\d", m.group(1)) and m.start() < 160:
        return m.group(1), text
    return "", text


def md(text: str) -> str:
    t = html.escape(text or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace("\n", "<br>")


def _tabelle(tab: list) -> str:
    if not tab:
        return ""
    kopf, *zeilen = tab
    return ("<div class='m-ka-tabwrap'><table class='m-ka-tab'><tr>"
            + "".join(f"<th>{html.escape(str(k))}</th>" for k in kopf) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in z) + "</tr>" for z in zeilen)
            + "</table></div>")


def _zeit(iso: str) -> str:
    try:
        return f"{datetime.fromisoformat(iso):%H:%M}"
    except (TypeError, ValueError):
        return ""


# ---- Seite -----------------------------------------------------------------------------------------------------------

def zeichnen(a) -> None:
    for k, v in (("ka_id", ""), ("ka_suche", ""), ("ka_standort", ""), ("ka_leiste", False), ("ka_denkt", "")):
        if not hasattr(a, k):
            setattr(a, k, v)
    if a.ka_standort not in (orte := _standorte()):
        a.ka_standort = next(iter(orte), "")

    @ui.refreshable
    def seite():
        liste = av.alle()
        g = next((x for x in liste if x["id"] == a.ka_id), None)
        with ui.element("div").classes("m-ka" + (" leiste-offen" if a.ka_leiste else "")):
            with ui.element("aside").classes("m-ka-leiste"):
                _leiste(a, liste, g, seite, senden)
            with ui.element("main").classes("m-ka-haupt"):
                _kopf(a, g, seite)
                verlauf = ui.element("div").classes("m-ka-verlauf")
                with verlauf, ui.element("div").classes("m-ka-spalte"):
                    _nachrichten(a, g, senden)
                _eingabe(a, senden)
        ui.run_javascript("(()=>{const v=document.querySelector('.m-ka-verlauf'); if(v) v.scrollTop=v.scrollHeight;})()")

    async def senden(frage: str) -> None:
        from .seite_assistenz import _antwort

        frage = " ".join((frage or "").split())
        if not frage or a.ka_denkt:
            return
        jetzt = datetime.now()
        g = av.gespraech(a.ka_id) if a.ka_id else None
        if g is None:
            g = av.neu(frage, jetzt)
            a.ka_id = g["id"]
        verlauf = av.fuer_ki(g)
        av.anhaengen(g, "nutzer", frage, jetzt)
        await run.io_bound(av.ablegen, g)
        a.ka_denkt, a.ka_leiste = frage, False
        seite.refresh()
        try:
            text, quelle, tab, vorschl = await run.io_bound(_antwort, frage, verlauf)
        except Exception as exc:                       # noqa: BLE001
            text, quelle, tab, vorschl = f"Das hat nicht geklappt: {exc}", "hinweis", [], []
        av.anhaengen(g, "assistent", text, datetime.now(), quelle, tab, vorschl)
        await run.io_bound(av.ablegen, g)
        a.ka_denkt = ""
        seite.refresh()

    with a.inhalt:
        seite()
    if (neu := getattr(a, "as_frage_neu", "")):        # 0.71: Frage aus der Befehlssuche (Strg+K)
        a.as_frage_neu = ""
        a.ka_id = ""
        ui.timer(0.05, lambda: senden(neu), once=True)


def _leiste(a, liste: list[dict], g, seite, senden) -> None:
    with ui.element("div").classes("m-ka-leiste-oben"):
        b = ui.element("button").classes("m-ka-neu")
        with b:
            ui.icon("add")
            ui.label("Neues Gespräch")
        b.on("click", lambda: (setattr(a, "ka_id", ""), setattr(a, "ka_leiste", False), seite.refresh()))
        such = ui.input(placeholder="Verläufe durchsuchen", value=a.ka_suche).props(
            "dense outlined dark clearable debounce=250").classes("m-ka-suche")
        with such.add_slot("prepend"):
            ui.icon("search").style("font-size:18px")
        such.on_value_change(lambda e: (setattr(a, "ka_suche", e.value or ""), seite.refresh()))
    with ui.element("div").classes("m-ka-leiste-mitte"):
        treffer = av.suchen(liste, a.ka_suche)
        if a.ka_suche and not treffer:
            ui.label("Keine Treffer.").classes("m-ka-leer")
        for titel, gs in av.gruppieren(treffer, date.today()):
            ui.label(titel).classes("m-ka-gruppe")
            for x in gs[:30]:
                _eintrag(a, x, g, seite)
        if not liste:
            ui.label("Noch keine Gespräche. Stell eine Frage oder nimm unten einen Schnellzugriff.").classes(
                "m-ka-leer")
        ui.label("Schnellzugriff").classes("m-ka-gruppe")
        from .standort_schutz import frage_passt

        for thema, sym, punkte in schnellzugriff(a.ka_standort, date.today()):
            punkte = [p for p in punkte if frage_passt(p[1])]              # 5.2
            if not punkte:
                continue
            with ui.element("div").classes("m-ka-thema"):
                with ui.element("div").classes("m-ka-thema-kopf"):
                    ui.icon(sym)
                    ui.label(thema)
                with ui.element("div").classes("m-ka-chips"):
                    for text, frage in punkte:
                        c = ui.element("button").classes("m-ka-chip")
                        attr(c, title=frage)
                        with c:
                            ui.label(text)
                        c.on("click", lambda frage=frage: senden(frage))


def _eintrag(a, x: dict, g, seite) -> None:
    aktiv = g is not None and x["id"] == g["id"]
    with ui.element("div").classes("m-ka-eintrag" + (" aktiv" if aktiv else "")) as z:
        if x.get("angeheftet"):
            ui.icon("push_pin").classes("m-ka-pin")
        ui.label(x.get("titel") or "Gespräch").classes("m-ka-eintrag-titel")
        mehr = ui.element("button").classes("m-ka-mehr")
        attr(mehr, title="Anheften, umbenennen, löschen", onclick="event.stopPropagation()")
        with mehr:
            ui.icon("more_horiz")
            with ui.menu().props('class="m-menue"'):
                ui.menu_item("Lösen" if x.get("angeheftet") else "Anheften",
                             lambda x=x: (av.anheften(x["id"], not x.get("angeheftet")), seite.refresh()))
                ui.menu_item("Umbenennen …", lambda x=x: _umbenennen(a, x, seite))
                ui.menu_item("Löschen", lambda x=x: _loeschen(a, x, seite))
    z.on("click", lambda x=x: (setattr(a, "ka_id", x["id"]), setattr(a, "ka_leiste", False), seite.refresh()))


def _umbenennen(a, x: dict, seite) -> None:
    def bauen():
        feld = ui.input("Name", value=x.get("titel", "")).classes("m-feld").props("dense outlined dark autofocus")

        def ok():
            try:
                av.umbenennen(x["id"], feld.value or "")
            except ValueError as exc:
                a.toast(str(exc), fehler=True, rueck=False)
                return
            a.panel_zu()
            seite.refresh()
        feld.on("keydown.enter", ok)
        with ui.element("div").classes("m-paktionen"):
            knopf("Speichern", ok, "primaer", "check")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Gespräch umbenennen", bauen)


def _loeschen(a, x: dict, seite) -> None:
    av.loeschen(x["id"])
    if a.ka_id == x["id"]:
        a.ka_id = ""
    a.toast(f"„{x.get('titel', 'Gespräch')}“ gelöscht", rueck=False)
    seite.refresh()


def _kopf(a, g, seite) -> None:
    from belegung import speicher

    try:
        ki = (speicher.einstellungen().get("ki") or {}).get("backend") or ""
    except Exception:                                  # noqa: BLE001
        ki = ""
    with ui.element("div").classes("m-ka-kopf"):
        menue = ui.element("button").classes("m-ka-leiste-knopf")
        attr(menue, title="Verläufe und Schnellzugriff")
        with menue:
            ui.icon("menu")
        menue.on("click", lambda: (setattr(a, "ka_leiste", not a.ka_leiste), seite.refresh()))
        with ui.element("div").classes("m-ka-kopf-text"):
            ui.label(g["titel"] if g else "Schnellauskunft").classes("m-ka-titel")
            ui.label("Antworten aus den Daten" + (" · bei freien Fragen die lokale KI" if ki and ki != "aus" else
                                                  " · KI aus")).classes("m-ka-unter")
        with ui.element("div").classes("m-ka-standorte"):
            for k, t in _standorte().items():
                b = ui.element("button").classes("m-ka-st" + (" an" if a.ka_standort == k else ""))
                attr(b, title="Standort für den Schnellzugriff" if k else "Alle Standorte")
                with b:
                    ui.label(t)
                b.on("click", lambda k=k: (setattr(a, "ka_standort", k), seite.refresh()))


def _nachrichten(a, g, senden) -> None:
    from belegung.assistent.antworten import BEISPIELE

    from . import standort_schutz as ss

    if g is None or not g["nachrichten"]:
        with ui.element("div").classes("m-ka-start"):
            ui.icon("auto_awesome").classes("m-ka-start-sym")
            ui.label("Was möchtest du wissen?").classes("m-ka-start-titel")
            ui.label("Belegung, freie Plätze, " + ("Prognose, " if ss.alle() else "") + "Anreisen, Mieter und Häuser – die "
                     "Zahlen kommen direkt aus den Daten.").classes("m-ka-start-text")
            with ui.element("div").classes("m-ka-karten"):
                from .standort_schutz import frage_passt

                for frage in [f for f in BEISPIELE if frage_passt(f)][:6]:
                    k = ui.element("button").classes("m-ka-karte")
                    with k:
                        ui.label(frage)
                        ui.icon("arrow_forward")
                    k.on("click", lambda frage=frage: senden(frage))
        return
    letzte = len(g["nachrichten"]) - 1
    for i, n in enumerate(g["nachrichten"]):
        if n["rolle"] == "nutzer":
            with ui.element("div").classes("m-ka-frage"):
                ui.label(n["text"])
            continue
        zahl, text = hauptzahl(n["text"])
        with ui.element("div").classes("m-ka-antwort" + (" hinweis" if n.get("quelle") == "hinweis" else "")):
            if zahl:
                ui.label(zahl).classes("m-ka-zahl")
            ui.html(md(text), sanitize=False).classes("m-ka-text")
            if n.get("tabelle"):
                ui.html(_tabelle(n["tabelle"]), sanitize=False)
            with ui.element("div").classes("m-ka-fuss"):
                q = n.get("quelle", "")
                ui.label(QUELLE_TEXT.get(q, q)).classes("m-ka-quelle " + ("daten" if "Daten" in q else
                                                                          "ki" if q == "KI" else ""))
                ui.label(_zeit(n.get("zeit", ""))).classes("m-ka-zeit")
                kop = ui.element("button").classes("m-ka-aktion")
                attr(kop, title="Antwort kopieren")
                with kop:
                    ui.icon("content_copy")
                kop.on("click", lambda n=n: (ui.clipboard.write(n["text"].replace("**", "")),
                                             a.toast("Kopiert", rueck=False)))
            if i == letzte and n.get("vorschlaege"):
                with ui.element("div").classes("m-ka-folge"):
                    for v in n["vorschlaege"]:
                        c = ui.element("button").classes("m-ka-chip")
                        with c:
                            ui.icon("subdirectory_arrow_right")
                            ui.label(v)
                        c.on("click", lambda v=v: senden(v))
    if a.ka_denkt:
        with ui.element("div").classes("m-ka-antwort denkt"):
            ui.label("Rechne …").classes("m-ka-text")


def _eingabe(a, senden) -> None:
    from . import standort_schutz as ss

    ort = "Goslar" if ss.alle() else next(iter(ss.namen().values()), "Goslar")
    with ui.element("div").classes("m-ka-eingabe"):
        with ui.element("div").classes("m-ka-eingabe-box"):
            feld = ui.textarea(placeholder=f"Frage stellen … z. B. „Wie viele Plätze sind im März in {ort} frei?“") \
                .props("borderless autogrow dense rows=1").classes("m-ka-feld")

            async def los():
                text = feld.value or ""
                feld.value = ""
                await senden(text)
            feld.on("keydown.enter.exact.prevent", los)
            b = ui.element("button").classes("m-ka-senden")
            attr(b, title="Senden (Enter)")
            with b:
                ui.icon("arrow_upward")
            b.on("click", los)
        ui.label("Enter senden · Shift+Enter neue Zeile · Antworten nur zu Belegung, Plätzen, "
                 + ("Prognose, " if ss.alle() else "") + "Anreisen, Mietern und Häusern").classes("m-ka-hinweis")


CSS = r"""
.m-ka { display: grid; grid-template-columns: 280px minmax(0, 1fr); height: 100%; min-height: 520px; background: var(--bg); }
.m-ka-leiste { display: flex; flex-direction: column; min-height: 0; border-right: 1px solid var(--rand); background: var(--fl); }
.m-ka-leiste-oben { padding: 16px 14px 10px; display: flex; flex-direction: column; gap: 10px; }
.m-ka-neu { display: flex; align-items: center; gap: 8px; height: 38px; padding: 0 14px; border-radius: 10px; cursor: pointer;
  border: 1px solid var(--rand2); background: var(--bg); color: var(--text); font: inherit; font-weight: 600; }
.m-ka-neu:hover { border-color: var(--akzent); color: var(--akzent); }
.m-ka-suche .q-field__control { border-radius: 10px; }
.m-ka-leiste-mitte { flex: 1; overflow: auto; padding: 0 10px 18px; }
.m-ka-gruppe { font-size: 11.5px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--text3);
  margin: 16px 6px 6px; }
.m-ka-leer { color: var(--text3); font-size: 13px; margin: 6px; white-space: normal; }
.m-ka-eintrag { display: flex; align-items: center; gap: 6px; padding: 7px 8px 7px 10px; border-radius: 8px; cursor: pointer;
  color: var(--text2); min-width: 0; }
.m-ka-eintrag:hover { background: var(--fl2); color: var(--text); }
.m-ka-eintrag.aktiv { background: color-mix(in srgb, var(--akzent) 14%, transparent); color: var(--text); font-weight: 600; }
.m-ka-eintrag-titel { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 13.5px; }
.m-ka-pin { font-size: 15px; color: var(--akzent); }
.m-ka-mehr { border: 0; background: transparent; color: var(--text3); cursor: pointer; padding: 2px; border-radius: 6px;
  visibility: hidden; display: inline-flex; }
.m-ka-eintrag:hover .m-ka-mehr, .m-ka-eintrag.aktiv .m-ka-mehr { visibility: visible; }
.m-ka-mehr:hover { background: var(--rand); color: var(--text); }
.m-ka-thema { margin: 4px 2px 10px; }
.m-ka-thema-kopf { display: flex; align-items: center; gap: 6px; color: var(--text2); font-size: 13px; font-weight: 600; margin: 0 6px 6px; }
.m-ka-thema-kopf .q-icon { font-size: 17px; color: var(--akzent); }
.m-ka-chips, .m-ka-folge { display: flex; flex-wrap: wrap; gap: 6px; }
.m-ka-chips { padding: 0 4px; }
.m-ka-chip { display: inline-flex; align-items: center; gap: 4px; border: 1px solid var(--rand2); background: var(--bg);
  color: var(--text2); border-radius: 999px; padding: 4px 11px; font: inherit; font-size: 12.5px; cursor: pointer; }
.m-ka-chip:hover { border-color: var(--akzent); color: var(--akzent); }
.m-ka-chip .q-icon { font-size: 15px; }
.m-ka-haupt { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.m-ka-kopf { display: flex; align-items: center; gap: 14px; padding: 14px 28px; border-bottom: 1px solid var(--rand); }
.m-ka-leiste-knopf { display: none; border: 1px solid var(--rand2); background: var(--bg); color: var(--text2); border-radius: 8px;
  width: 36px; height: 36px; cursor: pointer; align-items: center; justify-content: center; }
.m-ka-kopf-text { flex: 1; min-width: 0; }
.m-ka-titel { font-size: 17px; font-weight: 650; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.m-ka-unter { font-size: 12.5px; color: var(--text3); }
.m-ka-standorte { display: inline-flex; gap: 2px; padding: 3px; border-radius: 10px; background: var(--fl); border: 1px solid var(--rand); }
.m-ka-st { border: 0; background: transparent; color: var(--text2); font: inherit; font-size: 12.5px; padding: 5px 10px;
  border-radius: 7px; cursor: pointer; white-space: nowrap; }
.m-ka-st.an { background: var(--bg); color: var(--text); font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,.12); }
.m-ka-verlauf { flex: 1; overflow: auto; min-height: 0; }
.m-ka-spalte { max-width: 820px; margin: 0 auto; padding: 28px 28px 12px; display: flex; flex-direction: column; gap: 18px; }
.m-ka-frage { align-self: flex-end; max-width: 75%; background: color-mix(in srgb, var(--akzent) 16%, transparent);
  color: var(--text); padding: 10px 14px; border-radius: 14px 14px 4px 14px; line-height: 1.5; white-space: pre-wrap; }
.m-ka-antwort { align-self: stretch; background: var(--fl); border: 1px solid var(--rand); border-radius: 14px; padding: 18px 20px;
  display: flex; flex-direction: column; gap: 10px; line-height: 1.6; }
.m-ka-antwort.hinweis { background: transparent; border-style: dashed; }
.m-ka-antwort.denkt { color: var(--text3); }
.m-ka-zahl { font-size: 28px; font-weight: 700; color: var(--text); line-height: 1.15; font-variant-numeric: tabular-nums; }
.m-ka-text { color: var(--text); }
.m-ka-tabwrap { overflow: auto; max-height: 320px; border: 1px solid var(--rand); border-radius: 10px; background: var(--bg); }
.m-ka-tab { border-collapse: separate; border-spacing: 0; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
.m-ka-tab th, .m-ka-tab td { padding: 7px 14px; text-align: left; border-bottom: 1px solid var(--rand); white-space: nowrap; }
.m-ka-tab th { color: var(--text3); font-weight: 600; position: sticky; top: 0; background: var(--fl); z-index: 1; }
.m-ka-tab tr:last-child td { border-bottom: 0; }
.m-ka-fuss { display: flex; align-items: center; gap: 10px; margin-top: 2px; }
.m-ka-quelle { font-size: 11.5px; padding: 2px 8px; border-radius: 999px; background: var(--fl2); color: var(--text2); }
.m-ka-quelle.daten { background: color-mix(in srgb, #2e9d6a 16%, transparent); color: var(--text); }
.m-ka-quelle.ki { background: color-mix(in srgb, var(--akzent) 16%, transparent); color: var(--text); }
.m-ka-zeit { font-size: 11.5px; color: var(--text3); flex: 1; }
.m-ka-aktion { border: 0; background: transparent; color: var(--text3); cursor: pointer; border-radius: 6px; padding: 4px; display: inline-flex; }
.m-ka-aktion:hover { background: var(--rand); color: var(--text); }
.m-ka-start { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px; padding: 6vh 0 10px; }
.m-ka-start-sym { font-size: 36px; color: var(--akzent); }
.m-ka-start-titel { font-size: 24px; font-weight: 700; color: var(--text); }
.m-ka-start-text { color: var(--text2); max-width: 520px; }
.m-ka-karten { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px; width: 100%; margin-top: 18px; }
.m-ka-karte { display: flex; align-items: center; justify-content: space-between; gap: 10px; text-align: left; padding: 14px 16px;
  border: 1px solid var(--rand); border-radius: 12px; background: var(--fl); color: var(--text); font: inherit; cursor: pointer; }
.m-ka-karte:hover { border-color: var(--akzent); }
.m-ka-karte .q-icon { color: var(--text3); font-size: 18px; }
.m-ka-eingabe { padding: 10px 28px 16px; }
.m-ka-eingabe-box { max-width: 820px; margin: 0 auto; display: flex; align-items: flex-end; gap: 8px; border: 1px solid var(--rand2);
  border-radius: 16px; padding: 6px 6px 6px 16px; background: var(--fl); box-shadow: 0 2px 10px rgba(0,0,0,.06); }
.m-ka-eingabe-box:focus-within { border-color: var(--akzent); }
.m-ka-feld { flex: 1; }
.m-ka-feld textarea { max-height: 160px; line-height: 1.5 !important; }
.m-ka-senden { width: 38px; height: 38px; border-radius: 11px; border: 0; background: var(--akzent); color: var(--akzent-text, #fff);
  cursor: pointer; display: inline-flex; align-items: center; justify-content: center; flex: none; }
.m-ka-hinweis { max-width: 820px; margin: 6px auto 0; font-size: 11.5px; color: var(--text3); text-align: center; }
@media (max-width: 1200px) { .m-ka { grid-template-columns: 248px minmax(0, 1fr); } }
@media (max-width: 900px) {
  .m-ka { grid-template-columns: minmax(0, 1fr); position: relative; }
  .m-ka-leiste { display: none; position: absolute; z-index: 5; left: 0; top: 0; bottom: 0; width: min(300px, 86vw);
    box-shadow: 4px 0 18px rgba(0,0,0,.18); }
  .m-ka.leiste-offen .m-ka-leiste { display: flex; }
  .m-ka-leiste-knopf { display: inline-flex; }
  .m-ka-kopf { padding: 12px 16px; flex-wrap: wrap; }
  .m-ka-spalte { padding: 18px 16px 10px; }
  .m-ka-eingabe { padding: 8px 16px 12px; }
  .m-ka-frage { max-width: 90%; }
}
"""
