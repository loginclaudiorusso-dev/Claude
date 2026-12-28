"""5.0: Bausteine und Maße der Oberfläche – jede neue Seite wird daraus gebaut, damit alles gleich aussieht.

Regeln: Abstände nur aus ``--a1 … --a6`` (4, 8, 12, 16, 24, 32 px). Vier Schriftstufen: Seitentitel 20, Abschnitt 15,
Text 14, Beiwerk 12,5. Farbe nur für Bedeutung (rot = handeln, orange = beachten, grün = in Ordnung), sonst Grau und
der Akzent. Genau EINE gefüllte Hauptaktion je Ansicht, Seltenes unter „Mehr“. Symbole nie ohne Text oder Tooltip."""

from __future__ import annotations

from nicegui import ui

from .ui_bausteine import attr, knopf

FELD = 'dense outlined dark options-dense popup-content-class="m-popup"'

CSS = """
:root { --a1: 4px; --a2: 8px; --a3: 12px; --a4: 16px; --a5: 24px; --a6: 32px; }
.n-seite { display: flex; flex-direction: column; gap: var(--a5); padding: var(--a4) var(--a5) var(--a6); max-width: 1560px; }
.n-werkzeuge { display: flex; align-items: center; gap: var(--a2); flex-wrap: wrap; }
.n-werkzeuge > .n-luecke { flex: 1; }
.n-werkzeuge .q-field, .n-filter .q-field { flex: none; }
.n-zeitraum { display: inline-flex; align-items: center; gap: 2px; }
.n-zeitraum .n-zr { min-width: 148px; text-align: center; font-size: 15px; font-weight: 600; }
.n-karten { display: grid; gap: var(--a4); grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
.n-karten.drei { grid-template-columns: repeat(3, minmax(0, 1fr)); }
@media (max-width: 1080px) { .n-karten.drei { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 680px) { .n-karten.drei { grid-template-columns: 1fr; } }
.n-karte { background: var(--fl); border: 1px solid var(--rand); border-radius: 12px; padding: var(--a4) 18px; display: flex;
  flex-direction: column; gap: var(--a1); min-width: 0; }
.n-karte .n-kt { font-size: 13px; color: var(--text2); font-weight: 500; }
.n-karte .n-kw { font-size: 28px; line-height: 1.2; font-weight: 650; letter-spacing: -.02em; font-variant-numeric: tabular-nums;
  color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.n-karte .n-kw.leer { color: var(--text3); font-size: 20px; line-height: 34px; font-weight: 500; }
.n-karte .n-kz { font-size: 12.5px; color: var(--text2); line-height: 1.45; }
.n-trend { font-size: 12.5px; color: var(--text2); }
.n-trend.gut { color: var(--gruen); font-weight: 600; } .n-trend.schlecht { color: var(--rot); font-weight: 600; }
.n-teile { display: grid; grid-template-columns: 1fr auto; gap: 2px var(--a3); font-size: 12.5px; color: var(--text2);
  border-top: 1px solid var(--rand); margin-top: var(--a2); padding-top: var(--a2); font-variant-numeric: tabular-nums; }
.n-teile > :nth-child(even) { text-align: right; color: var(--text); }
.n-abschnitt { display: flex; flex-direction: column; gap: var(--a3); min-width: 0; }
.n-abschnitt > .n-at { display: flex; align-items: baseline; gap: var(--a3); flex-wrap: wrap; }
.n-abschnitt > .n-at > :first-child { font-size: 15px; font-weight: 600; color: var(--text); }
.n-beiwerk { font-size: 12.5px; color: var(--text2); line-height: 1.45; }
.n-hinweis { border: 1px solid color-mix(in srgb, var(--orange) 40%, var(--rand)); background: color-mix(in srgb, var(--orange) 8%, var(--fl));
  border-radius: 10px; padding: var(--a3) var(--a4); display: flex; gap: var(--a3); align-items: center; flex-wrap: wrap; font-size: 13.5px; }
.n-hinweis > :first-child { flex: 1; min-width: 240px; white-space: normal; }
.n-tafel { border: 1px solid var(--rand); border-radius: 12px; background: var(--fl); overflow: auto; }
.n-tafel table { border-collapse: collapse; width: 100%; font-size: 13.5px; }
.n-tafel th { position: sticky; top: 0; z-index: 1; background: var(--fl2); text-align: left; font-size: 12.5px; font-weight: 600;
  color: var(--text2); padding: 9px var(--a3); border-bottom: 1px solid var(--rand); white-space: nowrap; }
.n-tafel td { padding: 9px var(--a3); border-bottom: 1px solid var(--rand); vertical-align: top; color: var(--text); }
.n-tafel tr:last-child td { border-bottom: 0; } .n-tafel tbody tr:hover td { background: color-mix(in srgb, var(--fl2) 60%, transparent); }
.n-tafel .r { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; } .n-tafel .g { color: var(--text2); }
.n-tafel tr.summe td { font-weight: 650; border-top: 1px solid var(--rand2); }
.n-marke { display: inline-block; font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 999px; background: var(--fl2);
  color: var(--text2); white-space: nowrap; }
.n-marke.ok { background: color-mix(in srgb, var(--gruen) 14%, transparent); color: var(--gruen); }
.n-marke.warn { background: color-mix(in srgb, var(--orange) 15%, transparent); color: var(--orange); }
.n-marke.krit { background: color-mix(in srgb, var(--rot) 13%, transparent); color: var(--rot); }
.n-chips { display: flex; gap: var(--a2); flex-wrap: wrap; }
.n-chip { font: inherit; font-size: 13px; border: 1px solid var(--rand2); background: var(--fl); color: var(--text2); border-radius: 999px;
  height: 30px; padding: 0 12px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
.n-chip:hover { color: var(--text); border-color: var(--text3); }
.n-chip.an { background: color-mix(in srgb, var(--akzent) 14%, var(--fl)); border-color: var(--akzent); color: var(--text); font-weight: 600; }
.n-chip b { font-weight: 600; font-variant-numeric: tabular-nums; }
.n-filter { display: flex; gap: var(--a2); align-items: center; flex-wrap: wrap; }
.n-pz, .n-ez { display: grid; align-items: center; gap: var(--a2); padding: 6px var(--a3); border-bottom: 1px solid var(--rand); font-size: 13.5px; }
.n-pz { grid-template-columns: minmax(200px, 1.6fr) repeat(4, minmax(104px, 1fr)) 96px; min-width: 760px; }
.n-ez { grid-template-columns: 90px minmax(140px, 1.4fr) minmax(170px, 1.4fr) 70px 110px 110px 40px; min-width: 760px; }
.n-pz .zwei { grid-column: span 2; } .n-pz:last-child, .n-ez:last-child { border-bottom: 0; } .n-pn { font-weight: 500; }
.n-pkopf { background: var(--fl2); color: var(--text2); font-size: 12.5px; font-weight: 600; } .n-ez.summe { font-weight: 650; }
.n-ez .r, .n-ez > :nth-child(4), .n-ez > :nth-child(5), .n-ez > :nth-child(6) { text-align: right; font-variant-numeric: tabular-nums; }
.n-ez > * { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.n-leer { border: 1px dashed var(--rand2); border-radius: 12px; padding: var(--a5); text-align: center; color: var(--text2); }
.n-menue .q-item { min-height: 38px; }
.n-post { grid-column: 1 / -1; } .n-post-kopf { display: flex; align-items: center; gap: var(--a1); }
.n-post-liste { display: flex; flex-direction: column; } .n-post-aus { padding: 4px 0 8px; color: var(--orange); }
.n-mail { display: flex; align-items: center; gap: var(--a3); padding: 8px 0; border-top: 1px solid var(--rand); flex-wrap: wrap; }
.n-mail:first-child { border-top: 0; }
.n-mail-text { font: inherit; flex: 1 1 260px; min-width: 0; border: 0; background: none; color: inherit; text-align: left; cursor: pointer; padding: 0; }
.n-mail-text.fest { cursor: default; } .n-mail-text:not(.fest):hover .n-mail-betreff { text-decoration: underline; }
.n-mail-betreff { font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.n-mail.neu .n-mail-betreff { font-weight: 650; }
.n-mail-bezug { display: flex; gap: 6px; flex-wrap: wrap; }
.n-bezug { font: inherit; font-size: 12.5px; display: inline-flex; align-items: center; gap: 5px; height: 26px; padding: 0 9px; border-radius: 999px;
  border: 1px solid var(--rand); background: var(--fl2); color: var(--text2); } .n-bezug .q-icon { font-size: 15px; }
.n-bezug.klick { cursor: pointer; color: var(--akzent); } .n-bezug.klick:hover { border-color: var(--akzent); }
"""


def seite():
    return ui.element("div").classes("n-seite")


def werkzeuge():
    return ui.element("div").classes("n-werkzeuge")


def luecke() -> None:
    ui.element("div").classes("n-luecke")


def karte(titel: str, wert: str, zusatz: str = "", trend: tuple[str, str] | None = None,
          teile: list[tuple[str, str]] | None = None, tipp: str = "", leer: bool = False):
    """Kennzahl-Karte. ``trend`` (Text, „gut“|„schlecht“|""), ``teile`` Aufschlüsselung [(Text, Wert)]."""
    k = ui.element("section").classes("n-karte")
    if tipp:
        attr(k, title=tipp)
    with k:
        ui.label(titel).classes("n-kt")
        ui.label(wert).classes("n-kw" + (" leer" if leer else ""))
        if trend and trend[0]:
            ui.label(trend[0]).classes(f"n-trend {trend[1]}")
        if zusatz:
            ui.label(zusatz).classes("n-kz")
        if teile:
            with ui.element("div").classes("n-teile"):
                for t, w in teile:
                    ui.label(t)
                    ui.label(w)
    return k


def abschnitt(titel: str, beiwerk: str = ""):
    s = ui.element("section").classes("n-abschnitt")
    with s, ui.element("div").classes("n-at"):
        ui.label(titel)
        if beiwerk:
            ui.label(beiwerk).classes("n-beiwerk")
    return s


def hinweis(text: str, knopf_text: str = "", bei_klick=None) -> None:
    with ui.element("div").classes("n-hinweis"):
        ui.label(text)
        if knopf_text:
            knopf(knopf_text, bei_klick)


def marke(text: str, ton: str = "") -> str:
    from html import escape

    return f'<span class="n-marke {ton}">{escape(text)}</span>'


def menueknopf(text: str, punkte: list[tuple], art: str = "", icon: str = "", titel: str = ""):
    """Knopf mit Menü: ``punkte`` [(Text, Symbol, Aktion, Hinweis)] – ``None`` = Trennlinie."""
    b = knopf(text, None, art, icon, titel or text)
    with b:
        ui.icon("expand_more")
        with ui.menu().props('class="m-ob-menue n-menue" anchor="bottom right" self="top right"'):
            for p in punkte:
                if p is None:
                    ui.separator()
                    continue
                t, sym, fn, hilfe = (*p, "")[:4]
                with ui.menu_item(on_click=fn).classes("m-ob-mpunkt") as m:
                    ui.icon(sym or "chevron_right")
                    ui.label(t)
                if hilfe:
                    attr(m, title=hilfe)
    return b


def chips(werte: list[tuple], aktiv: str, bei_klick) -> None:
    """Filter-Chips [(Schlüssel, Text, Zahl)]."""
    with ui.element("div").classes("n-chips").props('role="group"'):
        for key, text, zahl in werte:
            c = ui.element("button").classes("n-chip" + (" an" if key == aktiv else ""))
            attr(c, aria_pressed=str(key == aktiv).lower())
            with c:
                ui.label(text)
                if zahl is not None:
                    ui.html(f"<b>{zahl}</b>", sanitize=False)
            c.on("click", lambda k=key: bei_klick(k))


def tafel(kopf: list[tuple[str, str]], zeilen: list[list[str]], summe: list[str] | None = None):
    """Schnelle Tabelle aus fertigem HTML je Zelle (Aufrufer maskiert). ``kopf`` [(Text, Klasse)] – „r“ = rechts."""
    from html import escape

    t = "".join(f'<th class="{k}">{escape(x)}</th>' for x, k in kopf)
    z = "".join("<tr>" + "".join(f'<td class="{k[1]}">{x}</td>' for x, k in zip(r, kopf, strict=True)) + "</tr>" for r in zeilen)
    if summe:
        z += '<tr class="summe">' + "".join(f'<td class="{k[1]}">{x}</td>' for x, k in zip(summe, kopf, strict=True)) + "</tr>"
    return ui.html(f"<table><thead><tr>{t}</tr></thead><tbody>{z}</tbody></table>", sanitize=False).classes("n-tafel")
