"""Oberfläche für Meldungen per QR-Code. Logik in ``qr_meldungen_kern``.

1.31: eigener Unterpunkt „QR-Meldungen“ (Zimmer & Haus → Betrieb): oben die Prüfanzeige (kommt alles an?), darunter die
Meldungen (neu / übernommen / verworfen). Ein Klick auf eine Meldung öffnet rechts das Fenster mit Zimmerinfo, Zimmer-
und Artwahl, Übernehmen und Verwerfen. „Defekte Zimmer“ zeigt nur noch einen Hinweis mit Sprung dorthin. Das Fenster
„QR-Codes“ (Formular-Link, Antwortdatei, Etiketten drucken) bleibt."""

from __future__ import annotations

from datetime import date, timedelta

from belegung import maengel as mg
from nicegui import run, ui

from . import qr_meldungen_kern as qm
from .standort_kern import kurz as zkurz
from .ui_bausteine import attr, kennzahlen, knopf, leer

POPUP = 'dense outlined dark popup-content-class="m-popup"'
EILE_TEXT = {"sofort": "sofort", "bald": "bald", "warten": "kann warten"}          # 1.81
EILE_FARBE = {"sofort": "krit", "bald": "warn", "warten": "neutral"}


def daten(a) -> None:
    """Im Hintergrund (mit den übrigen Daten der Seite)."""
    try:
        a.qr_neu = qm.neue()
    except Exception:                                   # noqa: BLE001 – Zusatz, darf die Seite nie blockieren
        a.qr_neu = []


def bereich(a) -> None:
    """In „Defekte Zimmer“: nur ein Hinweis mit Sprung zum Unterpunkt QR-Meldungen."""
    ms: list[qm.Meldung] = getattr(a, "qr_neu", None) or []
    if not ms:
        return
    with ui.element("div").classes("m-ue-filter").style("cursor:pointer") as h:
        ui.icon("qr_code_2")
        ui.label(f"{len(ms)} neue Meldung{'en' if len(ms) > 1 else ''} per QR-Code – zum Prüfen öffnen")
    h.on("click", lambda: a.oeffnen("zimmer", ansicht="qr"))


def knopf_leiste(a) -> None:
    n = len(getattr(a, "qr_neu", None) or [])
    knopf(f"QR-Meldungen{f' · {n} neu' if n else ''}", lambda: a.oeffnen("zimmer", ansicht="qr"),
          "akzent" if n else "leise", "qr_code_2", "Meldungen per QR-Code prüfen und übernehmen")


# ---- 1.31: Unterpunkt „QR-Meldungen“ --------------------------------------------------------------------------------

# 3.1: Arbeitsübersicht – Filter nach dem, was zu tun ist (die frühere Aufteilung neu/übernommen/verworfen steckt im
# Status und in „Abgeschlossen“)
FILTER = {"offen": "Offen", "meine": "Meine", "ohne": "Ohne Bearbeiter", "dringend": "Dringend",
          "ueberfaellig": "Überfällig", "fertig": "Abgeschlossen", qm.ARCHIV: "Archiv"}
STUFE_FARBE = {"normal": "neutral", "bald": "warn", "dringend": "krit", "ueberfaellig": "krit"}
AMPEL_FARBE = STUFE_FARBE                                                          # (3.0)
STUFE_RANG = {"ueberfaellig": 0, "dringend": 1, "bald": 2, "normal": 3, "": 4}
AMPEL_RANG = STUFE_RANG
STATUS_FARBE = {"neu": "warn", "zugewiesen": "blau", "arbeit": "blau", "beantwortet": "ok", "erledigt": "ok",
                "verworfen": "neutral"}
HAUSORDNUNG = "hausordnung"                         # 1.51: Bestätigungen der Hausordnung (eigener QR-Code)
STUFE_SYMBOL = {"ok": ("check_circle", "m-ok"), "warn": ("warning_amber", "m-warn"), "krit": ("error", "m-krit"),
                "info": ("info", "m-zweite")}


def ansicht_daten(a) -> None:
    """Im Hintergrund: alle Meldungen und die Prüfanzeige (liest die Antwortdatei, übernimmt nichts)."""
    try:
        alle = qm.meldungen()
    except Exception:                                   # noqa: BLE001
        alle = []
    try:
        diag = qm.diagnose()
    except Exception as exc:                            # noqa: BLE001 – die Prüfung selbst darf nie die Seite blockieren
        diag = [qm.Punkt("krit", "Prüfung", f"Prüfung nicht möglich: {exc}")]
    a.qr_neu = [m for m in alle if m.status == "neu"]
    from . import hausordnung_kern as hk

    try:
        ho = hk.status(a.stand, a.heute) if a.stand is not None else []
    except Exception:                                   # noqa: BLE001
        ho = []
    try:
        offene = mg.offen_je_zimmer()                   # 1.86: Stand (in Bearbeitung / erledigt) je Meldung
    except Exception:                                   # noqa: BLE001
        offene = {}
    a.daten = {"alle": alle, "diag": diag, "ho": ho, "ho_formular": bool(hk.link()), "offene": offene}


async def _jetzt_einlesen(a) -> None:
    from . import hausordnung_kern as hk

    erg = await run.io_bound(qm.einlesen, None, True)
    if erg is None:
        return
    ho = await run.io_bound(hk.einlesen)
    if ho and ho[0]:
        a.toast(f"{ho[0]} Bestätigung(en) der Hausordnung eingelesen", rueck=False)
    neu, fehler = erg
    if fehler:
        a.toast(fehler, fehler=True)
    else:
        a.toast(f"{len(neu)} neue Meldung(en) eingelesen" if neu else "Keine neuen Meldungen",
                rueck=False)
    await a.laden()


def ansicht_zeichnen(a) -> None:
    """3.1: Arbeits- und Prioritätenübersicht – was ist dringend, wer kümmert sich, was liegt herum."""
    d = a.daten or {}
    alle: list[qm.Meldung] = d.get("alle") or []
    diag: list[qm.Punkt] = d.get("diag") or []
    filt = getattr(a, "qr_filter", "offen")
    if filt not in FILTER and filt != HAUSORDNUNG:
        filt = "offen"
    offene = d.get("offene") or {}
    fr = qm.fristen()
    prio = {m.id: qm.prioritaet(m, a.heute, offene, fr) for m in alle}
    ich_k, _ich_n = qm.ich()

    def passt(m, k):
        p = prio[m.id]
        return {"offen": bool(p), "meine": bool(p) and bool(ich_k) and m.bearbeiter == ich_k,
                "ohne": bool(p) and not m.bearbeiter, "dringend": p == "dringend", "ueberfaellig": p == "ueberfaellig",
                "fertig": not p and not m.archiviert, qm.ARCHIV: bool(m.archiviert)}.get(k, False)
    n = {k: sum(1 for m in alle if passt(m, k)) for k in FILTER}
    ho = d.get("ho") or []
    ho_offen = [z for z in ho if not z.bestaetigt and z.von <= a.heute]
    with a.leiste:
        farbe = {"offen": "warn" if n["offen"] else "neutral", "meine": "blau", "ohne": "krit" if n["ohne"] else "ok",
                 "dringend": "krit" if n["dringend"] else "ok", "ueberfaellig": "krit" if n["ueberfaellig"] else "ok",
                 "fertig": "neutral", qm.ARCHIV: "neutral"}
        kennzahlen([(k, n[k], t, farbe[k]) for k, t in FILTER.items() if k != "meine" or ich_k]
                   + ([(HAUSORDNUNG, len(ho_offen), "Hausordnung offen", "warn" if ho_offen else "ok")]
                      if d.get("ho_formular") else []),                # 1.52: nur mit Bestätigungs-Formular
                   filt, lambda k: a.setzen(qr_filter=k, laden=False))
        a.status_info = f"{n['offen']} offene Meldung(en) · {n['ohne']} ohne Bearbeiter"
        knopf("Einrichten & Etiketten", lambda: fenster(a), "leise", "settings",
              "Formular-Link, Eingang, Fristen der Stufen, Etiketten drucken")
        knopf("Jetzt einlesen", lambda: _jetzt_einlesen(a), "primaer", "sync", "QR-Ordner, Outlook-Ordner bzw. Antwortdatei sofort lesen")
        with knopf("Rückmeldung", None, "leise", "campaign", "Den Meldenden zeigen, was erledigt ist (1.86)"):
            with ui.menu().props('dark class="m-menue"'):
                ui.menu_item("Aushang „Stand der Meldungen“ drucken (Pforte/Flur)", lambda: _aushang(a, alle, d))
                ui.menu_item("Rückmeldezettel für erledigte Meldungen drucken (ins Zimmer)", lambda: _zettel(a, alle, d))
                offen_rm = [m for m in alle if qm.rueckmeldung_offen(m, offene)]
                ui.menu_item(f"Offene E-Mail-Rückmeldungen ({len(offen_rm)})",
                             lambda: a.setzen(qr_filter="fertig", laden=False))
                if n["fertig"]:
                    ui.menu_item(f"Abgeschlossene archivieren ({n['fertig']})",
                                 lambda: a.aendern(qm.archivieren, qm.erledigte_ids()))
    if filt == HAUSORDNUNG:
        with a.inhalt:
            _hausordnung(a, ho)
        return
    with a.inhalt:
        _pruefanzeige(diag)                                  # 3.1: eingeklappt – eine Zeile
        _zusatzfilter(a, alle)
        zeigen = [m for m in alle if passt(m, filt) and _zusatz_passt(a, m, offene)]
        zeigen.sort(key=lambda m: (STUFE_RANG[prio[m.id]], -(qm.tage_offen(m, a.heute) or 0), -m.nr))
        if not zeigen:
            leer({"offen": "Keine offenen Meldungen – alles bearbeitet.", "meine": "Dir ist gerade nichts zugewiesen.",
                  "ohne": "Alle offenen Meldungen haben einen Bearbeiter.", "dringend": "Nichts Dringendes.",
                  "ueberfaellig": "Nichts überfällig."}.get(filt, f"Keine Meldungen „{FILTER.get(filt, filt)}“."))
            return
        sp = ("118px 104px 84px minmax(200px, 2fr) minmax(120px, 1fr) minmax(176px, 1.1fr) 112px 118px 82px")
        with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{sp}"):
            for t in ("Priorität", "Eingang", "Zimmer", "Meldung", "Mangelart", "Bearbeiter", "Offen seit", "Status", ""):
                ui.label(t)
        for m in zeigen:
            _ticket_zeile(a, m, prio[m.id], sp, offene, fr)


def _zusatz_passt(a, m: qm.Meldung, offene: dict) -> bool:
    b, art, st = getattr(a, "qr_bearb", ""), getattr(a, "qr_art", ""), getattr(a, "qr_status", "")
    q = (getattr(a, "qr_suche", "") or "").strip().lower()
    if b and (m.bearbeiter or "-") != b:
        return False
    if art and m.art != art:
        return False
    if st and qm.status(m, offene) != st:
        return False
    if q and q not in f"{m.nr} {zkurz(m.zimmer) if m.zimmer else m.zimmer_text} {m.text} {m.art_text}".lower():
        return False
    return True


def _zusatzfilter(a, alle: list) -> None:
    """3.1: Bearbeiter, Mangelart, Status, Suche (Zimmer, Nr., Text) – eine schmale Zeile."""
    bearb = {"": "alle Bearbeiter", "-": "ohne Bearbeiter"} | dict(qm.bearbeiter_liste())
    arten = {"": "alle Mangelarten"} | {m.art: mg.NAMEN.get(m.art, m.art) for m in alle if m.art}
    stati = {"": "alle Status"} | qm.STATUS_TEXT
    with ui.element("div").classes("m-qr-filter"):
        for feld, opts in (("qr_bearb", bearb), ("qr_art", arten), ("qr_status", stati)):
            wert = getattr(a, feld, "") or ""
            ui.select(opts, value=wert if wert in opts else "",
                      on_change=lambda e, feld=feld: a.setzen(laden=False, **{feld: e.value or ""})).classes(
                "m-feld").props('dense outlined dark options-dense popup-content-class="m-popup"').style("min-width:170px")
        such = ui.input(placeholder="Zimmer, Nr. oder Text …", value=getattr(a, "qr_suche", "") or "").classes(
            "m-feld m-qr-suche").props("dense outlined dark clearable").style("min-width:220px")
        such.on("keydown.enter", lambda: a.setzen(qr_suche=such.value or "", laden=False))
        such.on("clear", lambda: a.setzen(qr_suche="", laden=False))


def avatar(name: str, kennung: str = "") -> None:
    """Initialen-Kreis + Name."""
    with ui.element("div").classes("m-qr-person"):
        ui.label(qm.initialen(name)).classes("m-qr-avatar" + (" fm" if kennung == qm.FM else ""))
        ui.label(name).classes("m-qr-pname")


def _zuweisen_menue(a, m: qm.Meldung) -> None:
    with ui.menu().props('dark class="m-menue"'):
        ui.label("Zuweisen an").classes("m-menue-kopf")
        for k, name in qm.bearbeiter_liste():
            if k != m.bearbeiter:
                ui.menu_item(name, lambda k=k, name=name: a.aendern(qm.zuweisen, m.id, k, name))
        if m.bearbeiter:
            ui.menu_item("Zuweisung aufheben", lambda: a.aendern(qm.zuweisen, m.id, "", ""))


def _ticket_zeile(a, m: qm.Meldung, p: str, sp: str, offene: dict, fr: dict) -> None:
    st = qm.status(m, offene)
    z_ = ui.element("div").classes(f"m-raster m-zeile m-qr-zeile prio-{p or 'zu'}"
                                   + (" ohne" if p and not m.bearbeiter else "")).style(
        f"grid-template-columns:{sp};cursor:pointer")
    with z_:
        with ui.element("div"):                              # Priorität: Text + Farbe (nicht nur Farbe)
            if p:
                ui.label(("! " if p in ("dringend", "ueberfaellig") else "") + qm.STUFE_TEXT[p]).classes(
                    f"m-qr-prio {p}")
                if m.dringend:
                    ui.label("Notfall-Frist").classes("m-zweite")
            else:
                ui.label("–").classes("m-zweite")
        with ui.element("div"):
            ui.label(m.zeit_text).classes("m-mono")
            ui.label(m.nr_text).classes("m-zweite")
        ui.label(zkurz(m.zimmer) if m.zimmer else f"„{m.zimmer_text or '?'}“").classes(
            "m-name" + ("" if m.zimmer else " m-warn"))
        with ui.element("div"):
            ui.label(m.text or m.art_text or "(ohne Text)").classes("m-ptext")
            if m.wiederholt or m.eile or m.notiz:
                with ui.element("div").style("display:flex;gap:6px;align-items:center;flex-wrap:wrap"):
                    if m.wiederholt:
                        ui.label(f"erneut gemeldet · zuerst Nr. {m.wiederholt}").classes("m-pille krit")
                    if m.eile:
                        ui.label(EILE_TEXT[m.eile]).classes(f"m-pille {EILE_FARBE[m.eile]}")
                    if m.notiz:
                        attr(ui.label("✎ " + m.notiz[:40] + ("…" if len(m.notiz) > 40 else "")).classes("m-zweite"),
                             title=m.notiz)
        ui.label(mg.NAMEN.get(m.art, m.art)).classes("m-zweite")
        zelle = ui.element("div").classes("m-qr-bearb")
        zelle.on("click.stop", lambda: None)                 # Klick hier öffnet nicht das Ticket
        with zelle:
            if m.bearbeiter:
                avatar(m.bearbeiter_name or m.bearbeiter, m.bearbeiter)
                with knopf("", None, "leise m-qr-mini", "expand_more", "Anderen Bearbeiter wählen"):
                    _zuweisen_menue(a, m)
            elif p:
                ich_k, ich_n = qm.ich()
                if ich_k:
                    knopf("Übernehmen", lambda: a.aendern(qm.zuweisen, m.id, ich_k, ich_n), "m-qr-uebern", "add",
                          f"Ich ({ich_n}) kümmere mich darum")
                else:
                    ui.label("nicht zugewiesen").classes("m-zweite m-warn")
                with knopf("", None, "leise m-qr-mini", "expand_more", "An jemand anderen zuweisen"):
                    _zuweisen_menue(a, m)
            else:
                ui.label("–").classes("m-zweite")
        with ui.element("div"):
            ui.label(qm.alter_text(m, a.heute) if p else "–").classes("m-mono" if p else "m-zweite")
            if p:
                with ui.element("div").classes("m-qr-balken"):
                    ui.element("div").classes(f"m-qr-balken-f {p}").style(
                        f"width:{round(100 * qm.fortschritt(m, a.heute, fr))}%")
        ui.label(qm.STATUS_TEXT[st]).classes(f"m-pille {STATUS_FARBE[st]}")
        ui.label("Öffnen ›").classes("m-link")
    z_.on("click", lambda m=m: meldung_panel(a, m))


STAND_FARBE = {"neu": "warn", "arbeit": "blau", "erledigt": "ok", "verworfen": "neutral"}


def _beantwortet_block(a, m: qm.Meldung) -> None:
    """3.1: Bearbeitung – Priorität (mit Frist), Bearbeiter, Notiz, „beantwortet“ und der Verlauf des Tickets."""
    fr = qm.fristen()
    p = qm.prioritaet(m, a.heute, None, fr)
    ui.label("Bearbeitung").classes("m-abschnitt")
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        if p:
            ui.label(qm.STUFE_TEXT[p]).classes(f"m-qr-prio {p}")
            ui.label(f"offen seit {qm.alter_text(m, a.heute)}" + (" (ab der ersten Meldung)" if m.wiederholt else "")) \
                .classes("m-zweite")
        ui.label(qm.STATUS_TEXT[qm.status(m)]).classes(f"m-pille {STATUS_FARBE[qm.status(m)]}")
    if p:
        g = ("notfall_dringend", "notfall_ueberfaellig") if m.dringend else ("dringend", "ueberfaellig")
        ui.label(("Notfall-Frist" if m.dringend else f"Bald fällig ab Tag {fr['bald']}") +
                 f" · dringend ab Tag {fr[g[0]]} · überfällig ab Tag {fr[g[1]]} (Kalendertage seit Eingang)") \
            .classes("m-zweite")
    if m.wiederholt:
        ui.label(f"Erneut gemeldet – dieselbe Sache wie Nr. {m.wiederholt}. Die Frist zählt ab der ersten Meldung.") \
            .classes("m-zweite m-warn").style("white-space:normal")
    # Bearbeiter
    namen = dict(qm.bearbeiter_liste())
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        wahl = ui.select({"": "– nicht zugewiesen –"} | namen, value=m.bearbeiter if m.bearbeiter in namen else "",
                         label="Bearbeiter").classes("m-feld").props(POPUP).style("min-width:220px")

        async def zuweisen_():
            if (wahl.value or "") != m.bearbeiter and await a.aendern(qm.zuweisen, m.id, wahl.value or "",
                                                                      namen.get(wahl.value or "", "")):
                a.panel_zu()
        knopf("Zuweisen", zuweisen_, "", "person_add")
        ich_k, ich_n = qm.ich()
        if ich_k and m.bearbeiter != ich_k:
            async def ich_():
                if await a.aendern(qm.zuweisen, m.id, ich_k, ich_n):
                    a.panel_zu()
            knopf("Ich übernehme", ich_, "primaer" if not m.bearbeiter else "leise", "front_hand")
    notiz = ui.input("Notiz (intern)", value=m.notiz).classes("m-feld w-full").props("dense outlined dark")

    async def notiz_():
        if (notiz.value or "") != m.notiz and await a.aendern(qm.notiz_setzen, m.id, notiz.value or ""):
            a.panel_zu()
    notiz.on("keydown.enter", notiz_)
    with ui.element("div").classes("m-paktionen").style("align-items:center"):
        knopf("Notiz speichern", notiz_, "leise", "edit_note")
        if m.beantwortet:
            ui.label(f"Beantwortet am {_datum(m.beantwortet)}").classes("m-pille ok")
            knopf("Doch nicht beantwortet", lambda: _beantworten(a, m, False), "leise", "undo")
        else:
            knopf("Als beantwortet abhaken", lambda: _beantworten(a, m, True), "primaer" if p in ("dringend", "ueberfaellig")
                  else "", "task_alt", "Die meldende Person hat eine Antwort bekommen bzw. es ist geklärt – das Ticket "
                                       "ist abgeschlossen. Meldet sie dieselbe Sache erneut, erscheint die neue Meldung "
                                       "als „erneut gemeldet“.")
    # Verlauf
    with ui.expansion(f"Verlauf ({len(m.verlauf) + 1})", icon="history").classes("m-feld w-full"):
        for zeit, wer, was in [(m.zeit, "", "Meldung eingegangen" + (" (per QR-Code)" if m.code else ""))] + \
                [(v.get("zeit", ""), v.get("wer", ""), v.get("was", "")) for v in m.verlauf if isinstance(v, dict)]:
            with ui.element("div").classes("m-qr-verlauf"):
                ui.label(_zeit(zeit)).classes("m-mono")
                ui.label(was).classes("m-ptext").style("white-space:normal")
                ui.label(wer.split(" an ")[0]).classes("m-zweite")


async def _beantworten(a, m: qm.Meldung, an: bool) -> None:
    if await a.aendern(qm.beantworten, m.id, an):
        a.panel_zu()


def _aushang(a, alle, d) -> None:
    from .seiten import html_drucken

    html = qm.aushang_html(alle, d.get("offene") or {}, heute=a.heute, kurz=zkurz, telefon_=qm.telefon())
    html_drucken(a, html, "Aushang_Meldungen")


def _zettel(a, alle, d) -> None:
    from .seiten import html_drucken

    offene = d.get("offene") or {}
    grenze = (a.heute - timedelta(days=14)).isoformat()
    fertig = [m for m in alle if qm.stand(m, offene) == "erledigt" and (m.zeit or "") >= grenze]
    if not fertig:
        a.toast("Keine erledigten Meldungen der letzten 14 Tage.", rueck=False)
        return
    html_drucken(a, qm.zettel_html(fertig, offene, a.heute, zkurz, qm.telefon()), "Rueckmeldezettel")


async def rueckmelden(a, m: qm.Meldung, stufe: str) -> None:
    """1.86: Rückmeldung per Outlook-Entwurf an die freiwillig angegebene Adresse – danach vermerken."""
    from . import fm_mail_kern as fk

    betreff, text = qm.rueckmeldung_text(m, stufe, zkurz, qm.telefon())
    grund = await run.io_bound(fk.entwurf, m.kontakt, betreff, text)
    if grund:
        ui.navigate.to(fk.mailto(m.kontakt, betreff, text))
    await a.aendern(qm.rueckmeldung_vermerken, m.id, stufe)


def _pruefanzeige(diag: list) -> None:
    """Kommt alles an? – 3.1: „Systemstatus“ als EINE Zeile (eingeklappt); Details auf Klick."""
    probleme = [p for p in diag if p.stufe in ("warn", "krit")]
    kasten = ui.element("details").classes("m-qr-pruef")
    with kasten:
        with ui.element("summary").style("cursor:pointer;padding:4px 0"):
            sym, kl = STUFE_SYMBOL["krit" if any(p.stufe == "krit" for p in probleme) else "warn" if probleme else "ok"]
            ui.icon(sym).classes(kl)
            ui.label("Systemstatus: " + (f"{len(probleme)} Hinweis{'e' if len(probleme) > 1 else ''} ("
                                         + ", ".join(p.titel for p in probleme[:2]) + (" …" if len(probleme) > 2 else "")
                                         + ") · Details" if probleme else "Eingang läuft") ) \
                .classes("m-zweite").style("display:inline;margin-left:6px")
        for p in diag:
            sym, kl = STUFE_SYMBOL.get(p.stufe, STUFE_SYMBOL["info"])
            with ui.element("div").style("display:flex;gap:8px;align-items:flex-start;padding:3px 0 3px 4px"):
                ui.icon(sym).classes(kl)
                with ui.element("div"):
                    ui.label(p.titel).classes("m-name")
                    ui.label(p.text).classes("m-zweite").style("white-space:normal;word-break:break-word")


async def meldung_panel(a, m: qm.Meldung) -> None:
    """Rechts: die Meldung mit Zimmerinfo – Zimmer und Art korrigieren, übernehmen oder verwerfen."""
    from . import zimmer_kern as zk

    karte = None
    if m.zimmer:
        try:
            karte = await run.io_bound(zk.karte, a.stand, m.zimmer, a.heute)
        except ValueError:
            karte = None
    arten = dict(mg.KATALOG)
    zimmer = {z.id: z.kurz for z in a.stand.zimmer if z.aktiv}
    wahl = {"zimmer": m.zimmer, "art": m.art}

    def bauen():
        ui.label(m.text or m.art_text or "(ohne Text)").classes("m-ptext" + (" m-warn" if m.dringend else "")) \
            .style("font-size:1.05em")
        info = [m.nr_text, f"Eingang {m.zeit_text}"] + ([f"Wie dringend: {m.dringlichkeit}"] if m.dringlichkeit else []) \
            + ([f"Auswahl im Formular: {m.art_text}"] if m.art_text else []) \
            + ([f"Im Formular eingetragen: „{m.zimmer_text}“"] if m.zimmer_text else []) \
            + ([f"Prüfcode {m.code}"] if m.code else [])
        ui.label(" · ".join(info)).classes("m-zweite").style("white-space:normal")
        if m.hinweis:
            with ui.element("div").style("display:flex;gap:6px;align-items:center;margin-top:6px"):
                ui.icon("warning_amber").classes("m-warn")
                ui.label(m.hinweis).classes("m-ptext m-warn").style("white-space:normal")

        ui.label("Zimmer").classes("m-abschnitt")
        if karte is not None:
            ui.label(f"{karte.kurz} · {karte.lage} · {karte.betten} Bett{'en' if karte.betten != 1 else ''}"
                     + (f" · {karte.merkmale}" if karte.merkmale else "")).classes("m-ptext")
            heute = [p for p in karte.personen if not p.kommt]
            ui.label("Heute: " + (", ".join(f"{p.name} (bis {p.bis:%d.%m.})" for p in heute) if heute else "frei")) \
                .classes("m-zweite").style("white-space:normal")
            if karte.maengel:
                ui.label("Offene Mängel: " + ", ".join(f"{n} (seit {s_:%d.%m.})" for _a, n, _st, _u, s_, *_r in karte.maengel)) \
                    .classes("m-zweite m-warn").style("white-space:normal")
            else:
                ui.label("Keine offenen Mängel.").classes("m-zweite")
        elif m.status == "neu":
            ui.label("Das Zimmer aus dem Formular wurde nicht erkannt – bitte unten wählen.").classes("m-zweite m-warn")

        if m.status != "neu":
            ui.label({"uebernommen": f"Als Mangel übernommen am {m.erledigt}", "verworfen": f"Verworfen am {m.erledigt}"}
                     .get(m.status, m.status) + (f" – {m.hinweis}" if m.hinweis and m.status == "uebernommen" else "")) \
                .classes("m-ptext").style("margin-top:10px")
        else:
            ui.label("Übernehmen als").classes("m-abschnitt")
            s_ = ui.select(zimmer, value=m.zimmer if m.zimmer in zimmer else None, with_input=True, label="Zimmer") \
                .classes("m-feld w-full").props(POPUP)
            s_.on_value_change(lambda e: wahl.update(zimmer=e.value or ""))
            art = ui.select(arten, value=m.art, label="Mangelart").classes("m-feld w-full").props(POPUP)
            art.on_value_change(lambda e: wahl.update(art=e.value))

            async def uebernehmen():
                if await a.aendern(qm.uebernehmen, m.id, wahl["art"], wahl["zimmer"]):
                    a.panel_zu()

            async def verwerfen():
                if await a.aendern(qm.verwerfen, m.id):
                    a.panel_zu()
            async def uebernehmen_fm():
                if await a.aendern(qm.uebernehmen, m.id, wahl["art"], wahl["zimmer"]):
                    m.zimmer, m.art = wahl["zimmer"], wahl["art"]
                    an_fm(a, m)
            with ui.element("div").classes("m-paktionen"):
                knopf("Übernehmen & an FM", uebernehmen_fm, "primaer", "forward_to_inbox",
                      "Als Mangel anlegen und gleich als Mail an FM schicken (über Ihr Outlook)")
                knopf("Nur übernehmen", uebernehmen, "", "add_task", "Als Mangel im Zimmer anlegen (mit Rückgängig)")
                knopf("Verwerfen", verwerfen, "leise", "close", "Spaß, doppelt oder schon erledigt")
        if m.fm:
            ui.label(f"An FM weitergeleitet am {_datum(m.fm)}").classes("m-zweite").style("margin-top:6px")
        _beantwortet_block(a, m)                          # 3.0: Haken „beantwortet“ und Ampel
        st = qm.stand(m)                                 # 1.86: Stand und Rückmeldung an die meldende Person
        ui.label("Rückmeldung").classes("m-abschnitt")
        ui.label(f"Stand: {qm.STAND_TEXT[st]}" + (f" · zuletzt zurückgemeldet: {qm.STAND_TEXT.get(m.rueckmeldung.split('|')[0], '')}"
                                                   f" am {_datum(m.rueckmeldung.split('|')[-1])}" if m.rueckmeldung else ""))\
            .classes("m-ptext")
        if m.kontakt:
            ui.label(f"Die meldende Person möchte eine Rückmeldung an {m.kontakt}.").classes("m-zweite")
            with ui.element("div").classes("m-paktionen"):
                knopf(f"Rückmeldung „{qm.STAND_TEXT[st]}“ senden", lambda: rueckmelden(a, m, st),
                      "primaer" if qm.rueckmeldung_offen(m) else "", "mail",
                      "Öffnet eine fertige Mail in Outlook (Nummer, Zimmer, Stand – ohne Namen); danach vermerkt")
        else:
            ui.label("Keine E-Mail angegeben – Rückmeldung über den Aushang oder den Zettel ins Zimmer "
                     "(QR-Meldungen → „Rückmeldung“).").classes("m-zweite")
        if m.archiviert:
            ui.label(f"Archiviert am {_datum(m.archiviert)}").classes("m-zweite")
        with ui.element("div").classes("m-paktionen"):
            if m.status == "uebernommen":
                knopf("An FM weiterleiten" if not m.fm else "Noch einmal an FM", lambda: an_fm(a, m), "",
                      "forward_to_inbox", "Mail an FM mit Zimmer, Mangel und Text der Meldung (über Ihr Outlook)")
            if m.status != "neu":
                async def archiv():
                    if await a.aendern(qm.archivieren, [m.id], not m.archiviert):
                        a.panel_zu()
                knopf("Zurückholen" if m.archiviert else "Archivieren", archiv, "leise",
                      "unarchive" if m.archiviert else "inventory_2")
        with ui.element("div").classes("m-paktionen"):
            if m.zimmer:
                from .seite_zimmer import karte_oeffnen

                knopf("Zimmerkarte öffnen", lambda: karte_oeffnen(a, wahl["zimmer"] or m.zimmer), "leise", "open_in_new")
            knopf("Schließen", a.panel_zu, "leise")

    a.panel(f"QR-Meldung {m.nr_text} · {zkurz(m.zimmer) if m.zimmer else 'Zimmer ?'}", bauen)


def fenster(a) -> None:
    """Einrichten und Drucken – drei Schritte."""
    def bauen():
        ui.label("Gäste melden Mängel anonym per Handy: QR-Code am Zimmer → Microsoft-Forms-Formular mit "
                 "eingetragener Zimmernummer → Power Automate legt die Antwort als Datei in OneDrive ab oder schickt sie als Mail → INNternat liest sie alle paar Minuten ein und zeigt sie hier "
                 "zum Prüfen. Ein Mangel entsteht erst, wenn Sie „Übernehmen“ klicken.").classes("m-ptext")

        ui.label("1 · Formular-Link (gilt für alle PCs)").classes("m-abschnitt")
        ui.label(f"In Forms: Formular öffnen → „…“ → „Vorausgefüllte URL abrufen“ → bei „Zimmer“ {qm.PLATZHALTER} und bei "
                 f"„Code (bitte nicht ändern)“ {qm.CODE_PLATZHALTER} eintragen → „Vorausgefüllten Link abrufen“ → Kopieren "
                 "und hier einfügen. Der Code zeigt später, ob jemand die Zimmernummer geändert hat.").classes("m-ptext")
        with ui.expansion("Fragen im Formular – mit Kategorie und Dringlichkeit (1.81)", icon="checklist").classes(
                "m-feld w-full"):
            ui.label("So heißen die Fragen am besten (Reihenfolge wie hier). INNternat erkennt sie am Namen – „Was ist "
                     "betroffen?“ gibt die Mangelart vor, „Wie dringend?“ = „Sofort“ macht die Meldung im Cockpit "
                     "dringend.").classes("m-ptext")
            for frage, art, antworten in (
                    ("Zimmer", "Text", "wird vom QR-Code ausgefüllt"),
                    ("Code (bitte nicht ändern)", "Text", "wird vom QR-Code ausgefüllt"),
                    ("Was ist betroffen?", "Auswahl, eine Antwort", " · ".join(qm.KATEGORIEN)),
                    ("Wie dringend?", "Auswahl, eine Antwort", " · ".join(qm.DRINGLICHKEIT.values())),
                    ("Beschreibung", "Text, lange Antwort", "was genau ist kaputt?")):
                with ui.element("div").style("padding:6px 0;border-bottom:1px solid var(--rand)"):
                    ui.label(f"{frage}  ·  {art}").classes("m-name")
                    ui.label(antworten).classes("m-zweite").style("white-space:normal")
            ui.label("Power Automate: in der Mail bzw. Datei zusätzlich die Zeile „Dringlichkeit: [Wie dringend?]“ "
                     "(Anleitung: ANLEITUNG_QR_POWER_AUTOMATE.md). „Art:“ = Antwort auf „Was ist betroffen?“.").classes(
                "m-zweite").style("white-space:normal")
        if (l_ := qm.link()) and qm.CODE_PLATZHALTER not in l_:
            ui.label("Der gespeicherte Link enthält noch keinen Prüfcode (CODE).").classes("m-zweite m-warn")
        link = ui.input(value=qm.link(), label="Vorausgefüllter Link mit ZIMMER und CODE").classes("m-feld w-full").props(
            "dense outlined dark")
        knopf("Link speichern", lambda: a.aendern(qm.link_setzen, link.value or ""), "", "link")

        ui.label("2 · Eingang auf diesem PC").classes("m-abschnitt")
        ui.label("Weg A – OneDrive-Ordner (ohne Mail-Verbindung): Power Automate legt je Antwort mit „OneDrive for "
                 "Business – Datei erstellen“ eine Textdatei in einen Ordner, z. B. „INNternat-QR“. Diesen Ordner im "
                 "Explorer öffnen (unter OneDrive), Adresszeile kopieren und hier einfügen. Tipp: Rechtsklick auf den "
                 "Ordner → „Immer auf diesem Gerät beibehalten“.").classes("m-ptext")
        dordner = ui.input(value=qm.dateiordner(), label="QR-Ordner in OneDrive").classes("m-feld w-full").props(
            "dense outlined dark")

        async def dordner_speichern():
            try:
                a.toast(await run.io_bound(qm.dateiordner_setzen, dordner.value or ""), rueck=False)
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
        knopf("QR-Ordner speichern", dordner_speichern, "", "save")
        ui.label("Weg B – Outlook: Power Automate schickt je Antwort eine Mail mit festem Aufbau; eine Outlook-Regel legt sie "
                 "in einen eigenen Ordner (z. B. „QR-Meldungen“). Hier den Ordner eintragen – Schreibweise wie bei der "
                 "Outlook-Vorschau, z. B. „Posteingang/QR-Meldungen“ oder „Internatsdienst/Posteingang/QR-Meldungen“. "
                 "INNternat liest diesen Ordner nur (nichts wird verschoben oder gelöscht). Es reicht ein PC mit Outlook.") \
            .classes("m-ptext")
        ordner = ui.input(value=qm.outlook_ordner(), label="Outlook-Ordner für QR-Mails").classes("m-feld w-full").props(
            "dense outlined dark")

        async def ordner_speichern():
            a.toast(await run.io_bound(qm.outlook_ordner_setzen, ordner.value or ""), rueck=False)
        knopf("Ordner speichern", ordner_speichern, "", "save")
        ui.label("Alternativ: die Forms-Excel-Datei (Forms → „Antworten“ → „In Excel öffnen“; Datei in OneDrive, im "
                 "Explorer Umschalt + Rechtsklick → „Als Pfad kopieren“). Achtung: die Datei auf dem PC wird nur "
                 "aktualisiert, wenn OneDrive sie synchronisiert.").classes("m-ptext")
        datei = ui.input(value=qm.antwortdatei(), label="Pfad der Excel-Datei (.xlsx)").classes("m-feld w-full").props(
            "dense outlined dark")

        async def datei_speichern():
            try:
                a.toast(await run.io_bound(qm.antwortdatei_setzen, datei.value or ""), rueck=False)
            except ValueError as exc:
                a.toast(str(exc), fehler=True)

        async def jetzt():
            neu, fehler = await run.io_bound(qm.einlesen, None, True)
            if fehler:
                a.toast(fehler, fehler=True)
                return
            a.toast(f"{len(neu)} neue Meldung(en) eingelesen" if neu else "Keine neuen Meldungen", rueck=False)
            if neu:
                await a.laden()

        with ui.element("div").classes("m-paktionen"):
            knopf("Pfad speichern", datei_speichern, "", "save")
            knopf("Jetzt einlesen", jetzt, "leise", "sync")

        ui.label("3 · Etiketten drucken").classes("m-abschnitt")
        haeuser = sorted({z.haus for z in a.stand.zimmer if z.aktiv})
        auswahl = {"probe": "Probe: 1 Etikett (erst mit dem Handy testen)", "": "Alle Zimmer"}
        auswahl.update({h: f"Haus {h}" for h in haeuser})
        was = ui.select(auswahl, value="probe", label="Welche Zimmer").classes("m-feld").props(POPUP)

        async def drucken():
            zs = [(z.id, z.kurz) for z in a.stand.zimmer if z.aktiv and (was.value in ("", "probe") or z.haus == was.value)]
            if was.value == "probe":
                zs = zs[:1]
            try:
                html = await run.io_bound(qm.etiketten_html, qm.link(), zs)
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            from .seiten import html_drucken

            html_drucken(a, html, "QR-Etiketten")

        # 1.74: Nummer, die immer erreichbar ist (Pforte) – steht auf Etiketten und Aushängen
        tel = ui.input(value=qm.telefon(), label="Telefon Pforte (immer erreichbar) – steht auf Etiketten und Aushängen",
                       placeholder="z. B. 01234/567-0").classes("m-feld w-full").props("dense outlined dark")

        async def tel_speichern():
            if (tel.value or "").strip() == qm.telefon():
                return True
            return await a.aendern(qm.telefon_setzen, tel.value or "")

        async def drucken_mit_tel():
            if await tel_speichern():
                await drucken()

        with ui.element("div").classes("m-paktionen"):
            knopf("Nummer speichern", tel_speichern, "", "call")
            knopf("Etiketten drucken", drucken_mit_tel, "primaer", "print")
        ui.label("A4, 12 Etiketten je Seite (6 × 6 cm). Tipp: laminieren oder auf wetterfeste Etiketten drucken.") \
            .classes("m-ptext")

        # 1.52: Hausordnung und Internatsordnung als Aushang im Flur (QR-Code zum Dokument, kein Abhaken)
        from . import hausordnung_kern as hk

        ui.label("4 · Hausordnung und Internatsordnung (Aushang im Flur)").classes("m-abschnitt")
        ui.label("Dokumente als PDF in SharePoint oder OneDrive ablegen → „Freigeben“ → „Jeder mit dem Link kann "
                 "anzeigen“ → Link kopieren und hier einfügen. „Aushang drucken“ erstellt ein A4-Blatt mit großem "
                 "QR-Code je Dokument. Ändert sich das Dokument, bleibt der Link gleich – der Aushang muss nicht neu "
                 "gedruckt werden (in SharePoint „Neue Version hochladen“ statt neue Datei).").classes("m-ptext")
        links = hk.aushang()
        f_ho = ui.input(value=links["hausordnung"], label="Link Hausordnung").classes("m-feld w-full").props(
            "dense outlined dark")
        f_io = ui.input(value=links["internatsordnung"], label="Link Internatsordnung").classes("m-feld w-full").props(
            "dense outlined dark")

        async def aushang_drucken():
            from . import icon_kern

            from .standort_kern import aktiv

            if (f_ho.value or "", f_io.value or "") != (links["hausordnung"], links["internatsordnung"]):
                if not await a.aendern(hk.aushang_setzen, f_ho.value or "", f_io.value or ""):
                    return
                links.update(hausordnung=f_ho.value or "", internatsordnung=f_io.value or "")
            try:
                html = await run.io_bound(hk.aushang_html, hk.aushang(), await run.io_bound(icon_kern.data_uri),
                                          f"Internat {aktiv().name}")
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            from .seiten import html_drucken

            html_drucken(a, html, "Aushang_Hausordnung")

        async def zimmer_aushang():
            """1.53: je Zimmer ein Blatt – Mängel-QR und Hausordnung/Internatsordnung, mit Träger-Logo."""
            from . import icon_kern
            from .standort_kern import aktiv

            zs = [(z.id, z.kurz) for z in a.stand.zimmer if z.aktiv and (was.value in ("", "probe") or z.haus == was.value)]
            if was.value == "probe":
                zs = zs[:1]
            logo = await run.io_bound(icon_kern.bild_uri, icon_kern.TRAEGER_DATEI) or await run.io_bound(icon_kern.data_uri)
            try:
                html = await run.io_bound(hk.zimmer_aushang_html, qm.link(), zs, hk.aushang(), logo,
                                          f"Internat {aktiv().name}", None, list(auf_zimmer.value or []))
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return
            from .seiten import html_drucken

            html_drucken(a, html, "Zimmer_Aushang")

        # 1.80: Was aufs Zimmerblatt kommt – Standard nur die Internatsordnung (2 QR-Codes, nicht überladen);
        # die Hausordnung hängt im Flur („Aushang Flur“ zeigt beide)
        auf_zimmer = ui.select(dict(hk.AUSHANG), value=hk.zimmer_ordnungen(), multiple=True,
                               label="Auf dem Zimmer-Aushang zusätzlich zu „Etwas kaputt?“").classes(
            "m-feld w-full").props(POPUP + " use-chips")

        async def auf_zimmer_setzen(e):
            await a.aendern(hk.zimmer_ordnungen_setzen, list(e.value or []))
        auf_zimmer.on_value_change(auf_zimmer_setzen)
        with ui.element("div").classes("m-paktionen"):
            knopf("Links speichern", lambda: a.aendern(hk.aushang_setzen, f_ho.value or "", f_io.value or ""), "",
                  "link")
            knopf("Aushang Flur", aushang_drucken, "primaer", "print", "A4-Aushang für den Flur: je Dokument ein QR-Code")
            knopf("Zimmer-Aushang", zimmer_aushang, "", "print",
                  "Je Zimmer ein halbes A4-Blatt: QR „Etwas kaputt?“ und – wie oben gewählt – die Internatsordnung "
                  "(Standard) – Auswahl der Zimmer wie bei den Etiketten (3)")
            knopf("Schließen", a.panel_zu, "leise")
        ui.label("Zimmer-Aushang: zwei Zimmer je A4-Seite (an der Linie teilen), oben das Logo des Trägers – dafür "
                 "„INNtegrativ_Logo.png“ in den Ordner „Daten“ legen.").classes("m-zweite")
        ui.label("Tipp: Die Links lassen sich zusätzlich in die Beschreibung des Mängel-Formulars setzen – dann sind "
                 "die Ordnungen auch über das Etikett am Zimmer erreichbar.").classes("m-zweite")

        _fristen_abschnitt(a)                              # 3.1

    a.panel("QR-Codes: Mängel und Hausordnung", bauen)


def _fristen_abschnitt(a) -> None:
    """3.1: Ab wie vielen Tagen eine offene Meldung bald fällig, dringend bzw. überfällig ist (gilt für alle PCs)."""
    ui.label("5 · Fristen der Tickets (gilt für alle PCs)").classes("m-abschnitt")
    ui.label("Kalendertage seit Eingang, solange ein Ticket offen ist. Notfälle („Sofort“ im Formular, Rauchmelder) "
             "haben eigene, kürzere Fristen.").classes("m-ptext")
    fr = qm.fristen()
    felder = {}
    with ui.element("div").classes("m-zweispaltig"):
        for k, t in qm.FRISTEN_TEXT.items():
            felder[k] = ui.number(t, value=fr[k], min=0, max=60, step=1, format="%d").classes("m-feld").props(
                "dense outlined dark")

    async def speichern():
        await a.aendern(qm.fristen_setzen, {k: int(f.value or 0) for k, f in felder.items()})
    with ui.element("div").classes("m-paktionen"):
        knopf("Fristen speichern", speichern, "", "check")


CSS = r"""
.m-qr-zeile { border-left: 4px solid transparent; }
.m-qr-zeile.prio-bald { border-left-color: var(--orange); }
.m-qr-zeile.prio-dringend { border-left-color: var(--rot, #dc2626); }
.m-qr-zeile.prio-ueberfaellig { border-left-color: var(--rot, #dc2626);
  background: color-mix(in srgb, var(--rot, #dc2626) 6%, transparent); }
.m-qr-prio { display: inline-block; padding: 2px 8px; border-radius: 10px; font-weight: 600; font-size: 12.5px;
  border: 1px solid var(--rand); color: var(--text2); white-space: nowrap; }
.m-qr-prio.bald { background: color-mix(in srgb, var(--orange) 18%, transparent); color: var(--text);
  border-color: var(--orange); }
.m-qr-prio.dringend { background: var(--rot, #dc2626); color: #fff; border-color: var(--rot, #dc2626); }
.m-qr-prio.ueberfaellig { background: #7f1d1d; color: #fff; border-color: #7f1d1d; }
.m-qr-bearb { display: flex; align-items: center; gap: 4px; min-width: 0; }
.m-qr-person { display: flex; align-items: center; gap: 6px; min-width: 0; }
.m-qr-avatar { width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center;
  justify-content: center; font-size: 11px; font-weight: 700; background: var(--akzent); color: #fff; flex: none; }
.m-qr-avatar.fm { background: var(--text2); }
.m-qr-pname { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.m-qr-zeile.ohne .m-qr-uebern { border: 1.5px dashed var(--rot, #dc2626) !important; }
.m-qr-mini { min-width: 0 !important; padding: 0 4px !important; }
.m-qr-balken { height: 5px; border-radius: 3px; background: color-mix(in srgb, var(--text2) 18%, transparent);
  margin-top: 4px; overflow: hidden; width: 90px; }
.m-qr-balken-f { height: 100%; background: var(--akzent); }
.m-qr-balken-f.bald { background: var(--orange); }
.m-qr-balken-f.dringend, .m-qr-balken-f.ueberfaellig { background: var(--rot, #dc2626); }
.m-qr-filter { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 4px 0 8px; }
.m-qr-filter > .m-feld { flex: 0 0 190px; width: 190px !important; max-width: 190px; }
.m-qr-filter > .m-feld.m-qr-suche { flex: 0 1 260px; width: 260px !important; max-width: 260px; }
.m-qr-verlauf { display: grid; grid-template-columns: 130px minmax(0, 1fr) auto; gap: 8px; padding: 4px 0;
  border-bottom: 1px solid var(--rand); align-items: baseline; }
"""


async def takt() -> None:
    """Alle 5 Minuten: Antwortdatei lesen (falls auf diesem PC eingetragen) und neue Meldungen als Windows-Meldung
    zeigen – auf jedem PC genau einmal (auch auf PCs ohne Antwortdatei: sie sehen, was ein anderer PC eingelesen hat)."""
    import asyncio
    import logging

    from . import melder

    log = logging.getLogger(__name__)
    await asyncio.sleep(40)
    while True:
        from .oberflaeche import _anmeldung_fehlt

        if await run.io_bound(_anmeldung_fehlt):       # 5.2: vor der Anmeldung nichts melden
            await asyncio.sleep(20)
            continue
        try:
            erg = await run.io_bound(qm.einlesen)
            if erg is None:                # 1.29.1: Programm wird gerade beendet
                return
            from . import hausordnung_kern as hk

            ho = await run.io_bound(hk.einlesen)          # 1.51: Bestätigungen der Hausordnung
            if ho and ho[1]:
                log.warning("Hausordnung: %s", ho[1])
            from . import hilfsmittel_handy as hh

            hm = await run.io_bound(hh.einlesen)          # 3.4: Hilfsmittel-Buchungen per Handy
            if hm and hm[1]:
                log.warning("Hilfsmittel per Handy: %s", hm[1])
            from . import hilfsmittel_uebersicht as hu

            if (ue := await run.io_bound(hu.schreiben)) and "nicht geschrieben" in ue:   # 4.1: Übersicht fürs Handy
                log.warning("Hilfsmittel-Übersicht: %s", ue)
            if (ue := await run.io_bound(hu.senden)) and "aktualisiert" not in ue:         # 4.2: Google-Tabelle
                log.warning("Hilfsmittel-Übersicht (Google): %s", ue)
            from . import pivot_ordner

            pv = await run.io_bound(pivot_ordner.pruefen)  # 3.7: Cubes-Pivot im Ordner „Pivot“
            if pv:
                log.info("Pivot-Ordner: %s", pv)
            from . import hilfsmittel_ende

            if he := await run.io_bound(hilfsmittel_ende.pruefen):   # 4.6: Maßnahmeende → Hilfsmittel zurückholen
                log.info("Hilfsmittel/Maßnahmeende: %s", he)
            from . import gebaeudereinigung_kern as grk

            try:                                          # 4.8: Fristen der Gebäudereinigung im Takt
                if any((esk := await run.io_bound(grk.eskalieren)).values()):
                    log.info("Gebäudereinigung: %s", esk)
            except Exception:                             # noqa: BLE001 – der Rest des Takts läuft weiter
                log.exception("Gebäudereinigung: Fristen nicht geprüft")
            try:                                          # 4.11: Formular-Antworten lesen, Mails senden
                from . import gr_rueckmeldung as grm

                n_rm, f_rm = await run.io_bound(grm.einlesen)
                if n_rm or f_rm:
                    log.info("Gebäudereinigung: %s Rückmeldung(en) %s", n_rm, f_rm)
                from . import gr_mail_antwort as gma          # 4.21: Antworten direkt per Mail

                n_ma, f_ma = await run.io_bound(gma.einlesen)
                if n_ma or f_ma:
                    log.info("Gebäudereinigung: %s Mail-Antwort(en) %s", n_ma, f_ma)
                n_m, f_m = await run.io_bound(grm.mails_senden)
                if n_m or f_m:
                    log.info("Gebäudereinigung: %s Mail(s) gesendet %s", n_m, f_m)
            except Exception:                             # noqa: BLE001
                log.exception("Gebäudereinigung: Rückmeldungen/Mails")
            try:                                          # 4.22: Rückmeldung an das Internat (Reinigungskosten)
                from . import gr_austausch

                await run.io_bound(gr_austausch.rueckmeldung_ablegen)
            except Exception:                             # noqa: BLE001
                log.exception("Gebäudereinigung: Rückmeldung an das Internat")
            from . import notfall_ablage

            if nf := await run.io_bound(notfall_ablage.pruefen):   # 4.5: Notfallliste nach Zeitplan in Ordner
                (log.warning if "nicht" in nf else log.info)("Notfallliste: %s", nf)
            _, fehler = erg
            if fehler:
                log.warning("QR-Meldungen: %s", fehler)
            if await run.io_bound(melder.an):
                neu = await run.io_bound(qm.noch_nicht_gemeldet)
                if len(neu) == 1:
                    melder.windows_zeigen("Neue Meldung per QR-Code", qm.kurztext(neu[0], zkurz))
                elif neu:
                    melder.windows_zeigen(f"{len(neu)} neue Meldungen per QR-Code",
                                          "; ".join(qm.kurztext(m, zkurz) for m in neu[:3]) + (" …" if len(neu) > 3 else ""))
        except Exception:                               # noqa: BLE001 – der Takt läuft weiter
            log.exception("QR-Meldungen nicht geprüft")
        await asyncio.sleep(qm.TAKT_MINUTEN * 60)


def _datum(iso: str) -> str:
    try:
        return f"{date.fromisoformat(iso):%d.%m.%Y}"
    except ValueError:
        return iso


def an_fm(a, m: qm.Meldung) -> None:
    """1.46: QR-Meldung als Mail an FM – Zimmer, Mangel und Text vorausgefüllt; nach dem Senden vermerkt."""
    from .seite_heute import fm_mail

    wo, art, notiz = qm.fm_vorlage(m, zkurz)

    async def nach():
        await a.aendern(qm.fm_vermerken, m.id)
    fm_mail(a, wo, art, notiz, nach=nach)


# ---- 1.51: Hausordnung ----------------------------------------------------------------------------------------------

HO_SPALTEN = "110px minmax(180px, 1.5fr) 190px minmax(170px, 1fr) 190px"


def _hausordnung(a, zeilen: list) -> None:
    from . import hausordnung_kern as hk

    ui.label("Hausordnung und Internatsordnung – eigener QR-Code je Zimmer (Einrichten & Etiketten → 4). Die Bestätigung "
             "gilt für den Aufenthalt: Zieht jemand aus, ist das Zimmer für die nächste Person wieder offen. Mieter sind "
             "ausgenommen (Mietvertrag).").classes("m-ptext")
    if not hk.link():
        ui.label("Noch kein Hausordnung-Formular eingetragen – unter „Einrichten & Etiketten“ → 4.").classes("m-zweite m-warn")
    if not zeilen:
        leer("Niemand im Haus oder in den nächsten 7 Tagen erwartet.")
        return
    with ui.element("div").classes("m-raster m-tkopf").style(f"grid-template-columns:{HO_SPALTEN}"):
        for t in ("Zimmer", "Name", "Aufenthalt", "Hausordnung", ""):
            ui.label(t)
    for z in zeilen:
        with ui.element("div").classes("m-raster m-zeile").style(f"grid-template-columns:{HO_SPALTEN}"):
            ui.label(zkurz(z.zimmer)).classes("m-mono")
            ui.label(z.name).classes("m-name")
            ui.label(f"{z.von:%d.%m.} – {z.bis:%d.%m.%Y}").classes("m-mono")
            if z.bestaetigt:
                ui.label(f"bestätigt {_zeit(z.bestaetigt)} ({z.quelle})").classes("m-zweite m-ok")
            else:
                ui.label("offen" if z.von <= a.heute else f"offen · zieht {z.von:%d.%m.} ein").classes(
                    "m-zweite" + (" m-warn" if z.von <= a.heute else ""))
            with ui.element("div").classes("m-paktionen").style("padding:0"):
                if z.bestaetigt:
                    knopf("Zurücknehmen", lambda z=z: a.aendern(hk.zuruecknehmen, z.bid), "leise", "undo",
                          "Bestätigung entfernen – die Person steht wieder auf „offen“")
                else:
                    knopf("Von Hand bestätigen", lambda z=z: a.aendern(hk.von_hand, z.zimmer, z.person, z.name), "leise",
                          "task_alt", "z. B. auf Papier unterschrieben")


def _zeit(iso: str) -> str:
    from datetime import datetime

    try:
        return f"{datetime.fromisoformat(iso):%d.%m.%Y %H:%M}"
    except ValueError:
        return iso
