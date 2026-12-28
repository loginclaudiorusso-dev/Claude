"""Startseite „Heute“: links alles, was zu tun ist (Aufgaben-Karten mit 1-Klick-Lösung), rechts der Tag auf einen
Blick – Zimmer, Anreisen der nächsten Tage, Abreisen, Reinigung, Neuigkeiten."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta


from nicegui import run, ui

from .kern import WT, kurz
from .ui_bausteine import attr, knopf


@dataclass
class Tag:
    zimmer: dict
    anreisen: list = field(default_factory=list)        # (Kennung, Text, Personen, mit Zimmer)
    abreisen: list = field(default_factory=list)        # (Tag-Text, Name, Zimmer)
    reinigung: tuple = (0, 0)                            # (eilig, offen heute)
    neuigkeiten: list = field(default_factory=list)     # (Zeit-Text, Text, Art)
    np: object = None                                    # kern.NachPlanung
    willkommen: bool = False                             # „Erste Schritte“ zeigen (bis „Verstanden“)
    woche: list = field(default_factory=list)            # Tageszentrale: je Tag (Datum, Anreisen, mit Zimmer, bereit, Abreisen)
    nicht_nutzbar: int = 0                               # 0.70: Zustand „nicht nutzbar“ (gesperrt oder unbewohnbar)
    unbewohnbar: int = 0                                 # davon wegen eines Mangels (das ist der Alarm)
    mit_maengeln: int = 0                                # Zimmer mit offenen Mängeln


def tag_daten(stand, heute: date) -> Tag:
    from belegung import cockpit, neuigkeiten

    t = Tag(cockpit.zimmer_heute(stand, heute))
    for a in cockpit.anreisen(stand, heute, 7):
        t.anreisen.append((a.tag.isoformat(), f"{WT[a.tag.weekday()]} {a.tag:%d.%m.} · {a.text}", a.personen, a.mit_zimmer))
    from . import abreise_kern as abk                  # 1.65: auch Abreisen laut Anreiseliste

    for a in abk.abreisen(stand, heute, heute + timedelta(days=1)):
        t.abreisen.append(("heute" if a.tag == heute else "morgen", a.name, kurz(a.zimmer) if a.zimmer else "–"))
    dringend, offen = cockpit.reinigung_heute(stand, heute)
    t.reinigung = (len(dringend), len(offen))
    from .kern import kennzahlen

    t.nicht_nutzbar = kennzahlen(stand, heute)["nicht_nutzbar"]
    t.unbewohnbar = sum(1 for zid in stand.lage.unbewohnbar if zid in stand.lage.zimmer
                        and stand.lage.status_am(zid, heute)[0] in ("frei", "teilweise"))
    try:
        from belegung import maengel

        t.mit_maengeln = len(maengel.offen_je_zimmer())
    except Exception:                          # noqa: BLE001
        t.mit_maengeln = 0
    t.woche = _woche(stand, heute)
    grenze = datetime.now() - timedelta(hours=48)
    from . import meldungen_archiv as ma                # 4.14: archivierte nicht mehr als Warnung

    try:
        arch, einst = ma._lesen(), ma.einstellungen()
    except Exception:                          # noqa: BLE001
        arch, einst = {}, dict(ma.STANDARD)
    for n in neuigkeiten.laden()[:30]:
        if n.zeit >= grenze and not ma.neuigkeit_eintrag(n, heute, einst, arch).archiviert:
            t.neuigkeiten.append((f"{n.zeit:%d.%m. %H:%M}", n.text, n.art))
    t.neuigkeiten = t.neuigkeiten[:8]
    return t


def _woche(stand, heute: date) -> list[dict]:
    """Die nächsten 7 Tage: Anreisen (mit Zimmer, bezugsfertig) und Abreisen je Tag – aus den vorhandenen Regeln."""
    from belegung import cockpit

    from . import kern

    an: dict[date, list] = {}
    for a in cockpit.anreisen(stand, heute, 7):
        an.setdefault(a.tag, []).append(a)
    ab: dict[date, int] = {}
    from . import abreise_kern as abk

    for x in abk.abreisen(stand, heute, heute + timedelta(days=6)):
        ab[x.tag] = ab.get(x.tag, 0) + 1
    erg = []
    for i in range(7):
        tag = heute + timedelta(days=i)
        gruppen = an.get(tag, [])
        n, mit = sum(a.personen for a in gruppen), sum(a.mit_zimmer for a in gruppen)
        bereit = None
        if n and i <= 3:                       # bezugsfertig nur für die nächsten 3 Tage (teure Prüfung, dort zählt es)
            try:
                b = kern.bereitschaft(stand, kern.zeilen_gemerkt(stand, tag.isoformat(), heute), tag)   # 2.8
                bereit = (b.bereit, b.n)
            except Exception:                  # noqa: BLE001 – Zusatzinfo
                bereit = None
        if n or ab.get(tag):
            erg.append({"tag": tag, "an": n, "mit": mit, "bereit": bereit, "ab": ab.get(tag, 0),
                        "gruppen": ", ".join(dict.fromkeys(a.text for a in gruppen))})
    return erg


STUFE = {"ok": "ok", "knapp": "warn", "kritisch": "krit"}


def daten(a) -> None:
    from .kern import nach_planung

    a.daten = tag_daten(a.stand, a.heute)
    from .kern import willkommen_zeigen

    a.daten.willkommen = willkommen_zeigen()
    try:
        a.daten.np = nach_planung(a.stand, a.heute, 12)
    except Exception:                          # noqa: BLE001 – Anzeige darf Heute nie blockieren
        a.daten.np = None
    from . import nachrichten_kern as nk          # 1.36: Nachrichten im Programm

    a.daten.nachrichten = nk.offene()
    a.daten.ich = nk.ich()
    from . import protokoll_kern as pk            # 1.42: wer hat heute was geändert

    try:
        a.daten.protokoll = pk.heute(a.heute)
    except Exception:                          # noqa: BLE001 – Anzeige darf das Cockpit nie blockieren
        a.daten.protokoll = []
    ki_laden(a.daten)


def ki_laden(t) -> None:
    """4.13: KI-Meldungen (nur wenn eingeschaltet) – was dieses Konto sehen darf."""
    from . import ki_feed, ki_kern

    try:
        if not ki_kern.an():
            t.ki, t.ki_neu = None, 0
            return
        liste = ki_feed.laden()
        t.ki = ki_feed.sichtbar(liste=liste)
        t.ki_neu = ki_feed.ungelesen(liste=liste)
        t.ki_status = ki_kern.status()
    except Exception:                          # noqa: BLE001 – Zusatz, darf Heute nie blockieren
        t.ki, t.ki_neu = None, 0


MONATE_LANG = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
               "Dezember"]
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


def briefing(t: Tag, karten: list, heute: date) -> list[str]:
    """Morgen-Briefing in wenigen Sätzen (zum Vorlesen): Anreisen, Zimmer, Aufgaben – nur Zahlen und Aufgabentitel,
    keine Personennamen."""
    sz = [f"Guten Morgen. Das Briefing für {WOCHENTAGE[heute.weekday()]}, den {heute.day}. {MONATE_LANG[heute.month - 1]}."]
    heute_an = [x for x in t.anreisen if x[0] == heute.isoformat()]
    morgen_an = [x for x in t.anreisen if x[0] == (heute + timedelta(days=1)).isoformat()]
    if heute_an:
        n, mit = sum(x[2] for x in heute_an), sum(x[3] for x in heute_an)
        sz.append(f"Heute reisen {n} Personen an" + (f", {n - mit} davon haben noch kein Zimmer." if n > mit else
                                                       ", alle haben ein Zimmer."))
    elif morgen_an:
        n, mit = sum(x[2] for x in morgen_an), sum(x[3] for x in morgen_an)
        sz.append(f"Heute keine Anreisen. Morgen kommen {n} Personen" + (f", {n - mit} davon noch ohne Zimmer." if n > mit else
                                                                         ", alle mit Zimmer."))
    else:
        sz.append("Heute und morgen sind keine Anreisen geplant.")
    z = t.zimmer
    sz.append(f"{z['frei']} Zimmer sind heute frei" + (f", {z['ohne_zimmer']} Personen der nächsten Wochen warten noch auf ein "
                                                       "Zimmer." if z.get("ohne_zimmer") else "."))
    dringend = [k for k in karten if k.stufe == "dringend"]
    if dringend:
        sz.append(f"{len(dringend)} dringende Aufgabe{'n' if len(dringend) != 1 else ''}. Zuerst: {dringend[0].titel}.")
    else:
        sz.append("Keine dringenden Aufgaben – " + (f"{len(karten)} weitere stehen an." if karten else "alles erledigt."))
    sz.append("Ende des Briefings.")
    return sz


BRIEFING_JS = """<script>
window.mBriefing = (knopf, saetze) => {   // Sprachausgabe im Browser/Windows (Web Speech) – es verlässt nichts den Rechner
  const box = knopf.closest('.m-feed-kopf') || document; const text = box.querySelector('.m-briefing-text');
  if (text) text.classList.add('offen');
  const s = window.speechSynthesis;
  if (!s || typeof SpeechSynthesisUtterance === 'undefined') { knopf.classList.add('stumm'); return; }
  if (s.speaking || s.pending) { s.cancel(); knopf.classList.remove('spricht'); return; }
  const de = s.getVoices().find(v => (v.lang || '').toLowerCase().startsWith('de'));
  saetze.forEach((satz, i) => {
    const u = new SpeechSynthesisUtterance(satz); u.lang = 'de-DE'; if (de) u.voice = de; u.rate = 1.0;
    if (text) u.onstart = () => text.querySelectorAll('li').forEach((li, j) => li.classList.toggle('jetzt', j === i));
    if (i === saetze.length - 1) u.onend = u.onerror = () => { knopf.classList.remove('spricht');
      if (text) text.querySelectorAll('li').forEach(li => li.classList.remove('jetzt')); };
    s.speak(u);
  });
  knopf.classList.add('spricht');
};
</script>"""


def zeichnen(a) -> None:
    """1.39: Das Cockpit – EINE Startseite. Oben die Zahlen von heute (früher Tagesübersicht), darunter wie in Outlook
    links Überblick, Nachrichten und Aufgaben, rechts die Lesespalte."""
    with a.inhalt:
        if a.daten.willkommen:
            _willkommen(a)
        with ui.element("div").classes("m-cockpit-kopf"):
            ui.label("Heute").classes("m-cockpit-tag")
            _chips(a, a.daten)
        _postfach(a, a.daten)

def _defekte(a):
    from belegung import maengel as mg

    aktiv = {z.id for z in a.stand.zimmer if z.aktiv}
    return [zid for zid in mg.offen_je_zimmer() if zid in aktiv]


SCHRITTE = [
    ("today", "Aufgaben", "Links stehen die Aufgaben – der farbige Knopf löst sie mit einem Klick, „Später“ verschiebt "
                                      "auf morgen. Rot umrandet = dringend."),
    ("ads_click", "Kennzahlen", "Die Kacheln oben (frei, belegt, ohne Zimmer …) führen direkt zu den Zimmern oder filtern."),
    ("meeting_room", "Zimmer zuteilen", "Unter „Anreisen“ das Zimmer in der Zeile wählen – grün ist der passende Vorschlag. "
                                        "Gespeichert wird sofort."),
    ("undo", "Rückgängig", "Jede Änderung lässt sich mit „Rückgängig“ (unten im Hinweis) oder Strg+Z zurücknehmen."),
    ("search", "Suche", "Strg+K sucht Personen, Zimmer und Seiten."),
]


def _willkommen(a) -> None:
    from .kern import willkommen_weg

    leiste = ui.element("div").classes("m-w-leiste")
    with leiste:
        ui.icon("waving_hand")
        ui.label("Neu hier? Die wichtigsten Schritte in zwei Minuten – jederzeit auch mit F1.")

        async def weg_():
            await run.io_bound(willkommen_weg)
            leiste.delete()

        def zeigen():
            from . import hilfe_ui

            hilfe_ui.oeffnen(a, "start")
        knopf("Erste Schritte ansehen", zeigen, "leise", "school")
        knopf("", weg_, "leise", "close", "Nicht mehr zeigen")


# =======================================================================================
# Newsfeed (alle Layouts außer „Original“): nur das Wesentliche, chronologisch – jetzt · heute · morgen
# =======================================================================================

def feed_eintraege(t: Tag, karten: list, heute: date) -> dict:
    """Gruppiert, was heute zählt: dringende Aufgaben, Anreisen/Abreisen heute und morgen, eilige Reinigung, Warnungen."""
    tag_iso, morgen_iso = heute.isoformat(), (heute + timedelta(days=1)).isoformat()
    return {
        "jetzt": [k for k in karten if k.stufe == "dringend"],
        "heute_an": [x for x in t.anreisen if x[0] == tag_iso],
        "morgen_an": [x for x in t.anreisen if x[0] == morgen_iso],
        "heute_ab": [x for x in t.abreisen if x[0] == "heute"],
        "morgen_ab": [x for x in t.abreisen if x[0] == "morgen"],
        "reinigung": t.reinigung[0],
        "warnungen": [x for x in t.neuigkeiten if x[2] in ("warnung", "fehler")][:3],
        "weitere": [k for k in karten if k.stufe != "dringend"],
    }


UEBERBLICK = "ueberblick"
POSTFACH = "postfach_outlook"                               # 1.40: Outlook-Postfach als Eintrag links
AENDERUNGEN = "aenderungen_heute"                           # 1.42: wer hat heute was geändert
KI_FEED = "ki_feed"                                         # 4.13: KI-Meldungen (lokale KI, nur Vorschläge)
ARCHIV = "archiv"                                           # 4.14: archivierte Meldungen
NACHRICHTEN = "nachrichten"                               # 1.39: Sprung aus dem Menüband (= menueband.NACHRICHTEN)
STUFEN_PF = (("dringend", "Dringend"), ("bald", "Als Nächstes"), ("info", "Zur Info"))
LISTE_JE_STUFE = 15                    # 2.9: so viele Meldungen je Stufe sofort (Dringend immer alle)

ANSICHTEN = {"postfach": "Cockpit"}            # 1.39: eine Startseite – die Tagesübersicht ist Teil des Cockpits


def ansicht(a) -> str:
    """1.39: es gibt nur noch das Cockpit – gemerkte „zentrale“/„uebersicht“ landen dort."""
    return STANDARD


STANDARD = "postfach"                                     # 1.36: Startseite wie Outlook – Liste links, Lesespalte rechts


def postfach_an(a) -> bool:
    return ansicht(a) == "postfach"


def _chips(a, t: "Tag") -> None:
    """Kleine graue Chips statt großer Kacheln: Zahlen des Tages ohne Alarmfarbe; farbig nur, wenn etwas zu tun ist."""
    heute_w = next((w for w in t.woche if w["tag"] == a.heute), None)
    an, ab = (heute_w["an"], heute_w["ab"]) if heute_w else (0, 0)
    ohne = (heute_w["an"] - heute_w["mit"]) if heute_w else 0
    eilig, offen = t.reinigung
    werte = [(f"{an} Anreise{'n' if an != 1 else ''}", "krit" if ohne else "",
              f"{ohne} noch ohne Zimmer" if ohne else "Anreisen heute",
              lambda: a.oeffnen("anreisen", ansicht="zuteilen", kennung=a.heute.isoformat())),
             (f"{ab} Abreise{'n' if ab != 1 else ''}", "", "Abreisen heute", lambda: a.oeffnen("anreisen", ansicht="abreisen")),
             (f"{eilig + offen} Reinigung{'en' if eilig + offen != 1 else ''}", "warn" if eilig else "",
              f"{eilig} vor einem Einzug noch offen" if eilig else "Reinigungen heute",
              lambda: a.oeffnen("reinigung", rg_zeitraum="heute", rg_zimmer="")),
             (f"{t.nicht_nutzbar} Zimmer nicht nutzbar", "krit" if t.unbewohnbar else "",
              f"davon {t.unbewohnbar} wegen eines Mangels" if t.unbewohnbar else "gesperrt laut Gebäudeplan – nichts zu tun",
              lambda: a.oeffnen("zimmer", ansicht="uebersicht", zu_tag=a.heute, zu_filter=frozenset({"nicht_nutzbar"})))]
    with ui.element("div").classes("m-hz-chips"):
        for text, stufe, tipp, klick in werte:
            c = ui.element("button").classes("m-hz-chip" + (f" {stufe}" if stufe else ""))
            attr(c, title=tipp)
            with c:
                ui.label(text)
            c.on("click", klick)


def auswahl(a) -> str:
    """Gewählte Aufgabe – bleibt nach dem Erledigen eines Falls stehen; ist die Aufgabe ganz erledigt, rückt die
    nächste nach (wie im Posteingang)."""
    ids = [k.id for k in a.karten]
    alt = getattr(a, "pf_auswahl", None)
    if alt is None:                                   # 1.36: Start mit dem Überblick (Auslastung, Zahlen des Tages)
        return UEBERBLICK
    if alt == NACHRICHTEN:                            # 1.39: Menüband „Nachrichten“ → erste (neueste) Nachricht
        ns = getattr(getattr(a, "daten", None), "nachrichten", None) or []
        return f"nachricht:{ns[0].id}" if ns else UEBERBLICK
    if alt in ids or alt in (UEBERBLICK, POSTFACH, AENDERUNGEN, KI_FEED, ARCHIV):
        return alt
    nachr = [f"nachricht:{n.id}" for n in getattr(getattr(a, "daten", None), "nachrichten", []) or []]
    if alt in nachr:
        return alt
    reihe = getattr(a, "pf_reihe", [])
    if alt in reihe:                                  # erledigt → die nächste in der alten Reihenfolge
        for kid in reihe[reihe.index(alt) + 1:] + list(reversed(reihe[:reihe.index(alt)])):
            if kid in ids:
                return kid
    return ids[0] if ids else UEBERBLICK


def _postfach(a, t: Tag) -> None:
    a.pf_auswahl = auswahl(a)
    a.pf_reihe = [k.id for k in a.karten]
    with ui.element("div").classes("m-pf"):
        liste = ui.element("nav").classes("m-pf-liste")
        attr(liste, aria_label="Aufgaben")
        with ui.element("div").classes("m-pf-rechts"):
            detail = ui.element("section").classes("m-pf-detail")

    zeilen_el: dict = {}                       # 2.9: Aufgabe → Zeile links (Klick verschiebt nur die Markierung)

    def zeigen(kid: str) -> None:
        alt = a.pf_auswahl
        a.pf_auswahl = kid
        if alt in zeilen_el and kid in zeilen_el:  # 2.9: nur rechts neu aufbauen – nicht die ganze Liste (bis 90 Zeilen)
            zeilen_el[alt].classes(remove="an")
            zeilen_el[kid].classes(add="an")
            detail.clear()
            with detail:
                detail_fuellen()
            return
        fuellen()

    def schritt(richtung: int) -> None:
        reihe = [UEBERBLICK, KI_FEED, AENDERUNGEN, POSTFACH] + [f"nachricht:{n.id}" for n in getattr(t, "nachrichten", [])] + [k.id for k in a.karten]
        i = reihe.index(a.pf_auswahl) if a.pf_auswahl in reihe else 0
        zeigen(reihe[max(0, min(len(reihe) - 1, i + richtung))])

    a.pf_schritt = schritt

    def fuellen() -> None:
        liste.clear()
        detail.clear()
        zeilen_el.clear()
        with liste:
            _liste_kopf(a, t, zeigen)
            if not a.karten:
                ui.label("Keine Aufgaben – alles erledigt.").classes("m-pf-leer")
            for stufe, titel in STUFEN_PF:
                ks = [k for k in a.karten if k.stufe == stufe]
                if not ks:
                    continue
                ui.label(f"{titel} · {len(ks)}").classes("m-pf-gruppe " + stufe)
                alle_ = stufe == "dringend" or stufe in getattr(a, "pf_alle", set())
                rest = 0 if alle_ else max(0, len(ks) - LISTE_JE_STUFE)
                if rest and not any(k.id == a.pf_auswahl for k in ks[LISTE_JE_STUFE:]):
                    ks = ks[:LISTE_JE_STUFE]                 # 2.9: lange Listen erst auf Wunsch ganz aufbauen
                else:
                    rest = 0
                for k in ks:
                    z = ui.element("button").classes(f"m-pf-zeile {k.stufe}" + (" an" if a.pf_auswahl == k.id else ""))
                    zeilen_el[k.id] = z
                    zs = getattr(k, "zimmer", None) or []
                    from . import termin_zimmer as tz

                    attr(z, title=k.titel + ("\n\n" + tz.tooltip(zs) if zs else ""))     # 1.63: Zimmer beim Überfahren
                    with z:
                        ui.icon(_symbol(k.id)).classes(f"m-pf-symbol {k.stufe}")
                        with ui.element("div").classes("m-pf-text"):
                            ui.label(k.titel).classes("m-pf-titel")
                            ui.label(k.detail).classes("m-pf-unter")
                            if zs:
                                ui.label(tz.kurztext(zs)).classes("m-pf-unter m-mono")
                    z.on("click", lambda k=k: zeigen(k.id))
                if rest:
                    def mehr(stufe=stufe):
                        a.pf_alle = getattr(a, "pf_alle", set()) | {stufe}
                        fuellen()
                    knopf(f"{rest} weitere anzeigen", mehr, "leise m-pf-mehr", "expand_more")
        with detail:
            detail_fuellen()

    def detail_fuellen() -> None:
        if True:                                   # (Einrückung wie bisher unter „with detail:“)
            if a.pf_auswahl == UEBERBLICK:
                ui.label("Überblick heute").classes("m-pf-dtitel")
                with ui.element("div").classes("m-pf-ueberblick"):
                    _woche_tabelle(a, t)          # 1.40: nur zwei Karten – Abreisen und Reinigung stehen oben als Zahl
                    _frei_saeulen(a, t)
                    from . import postfach_kern, postfach_ui

                    if postfach_kern.eingerichtet():     # 5.0: Mails mit Bezug zu Person, Zimmer oder Ticket
                        postfach_ui.block(a)
                return
            if a.pf_auswahl == AENDERUNGEN:
                _aenderungen(a, t, fuellen)
                return
            if a.pf_auswahl == KI_FEED:
                ki_feed_zeigen(a, t, fuellen, zeigen)
                return
            if a.pf_auswahl == ARCHIV:
                from . import meldungen_archiv_ui

                meldungen_archiv_ui.zeigen(a, fuellen)
                return
            if a.pf_auswahl == POSTFACH:          # 1.40: Outlook-Postfach (z. B. Internatsdienst) auf Klick
                from . import outlook_kern

                outlook_kern.block(a, anzahl=15, postfach=True)
                return
            if str(a.pf_auswahl).startswith("nachricht:"):
                _nachricht_lesen(a, t, a.pf_auswahl.split(":", 1)[1], fuellen)
                return
            k = next(k for k in a.karten if k.id == a.pf_auswahl)
            with ui.element("div").classes("m-pf-dkopf"):
                ui.icon(_symbol(k.id)).classes(f"m-pf-symbol {k.stufe}")
                with ui.element("div").classes("m-pf-text"):
                    ui.label(k.titel).classes("m-pf-dtitel")
                    ui.label({"dringend": "Dringend", "bald": "Als Nächstes", "info": "Zur Info"}[k.stufe]).classes(
                        "m-kstufe " + {"dringend": "krit", "bald": "warn", "info": "ok"}[k.stufe])
                knopf("", lambda k=k: a._spaeter(k), "leise", "snooze", "Später – bis morgen ausblenden (Taste S)")
            tasten = {"s": lambda k=k: a._spaeter(k)}
            if k.aktion:
                tasten["l"] = lambda k=k: a._karte_loesen(k)
            a.tasten = (lambda kid=k.id: a.seite == "heute" and postfach_an(a) and getattr(a, "pf_auswahl", None) == kid,
                        tasten)
            _anleitung(a, k)                          # 1.36: „Was ist zu tun?“ – damit jeder weiß, was gemeint ist
            ui.label("Tasten: ↑ ↓ Aufgabe wählen" + (" · L lösen" if k.aktion else "") + " · S später").classes(
                "m-tasten-hinweis")
            if k.id == "tierzimmer":                    # 4.20: Liste mit Senden/Erinnern je Person
                from . import tierzimmer_ui

                tierzimmer_ui.cockpit(a, fuellen)
                _danach(a, k)
                return
            if getattr(k, "fall", None) is not None:          # 0.91: ein Fall → Vergleich geplant ↔ Vorschlag
                _fall_vergleich(a, k)
                _danach(a, k)
                return
            if not a.pf_hat_liste(k):                   # keine Fall-Liste: Text und die Knöpfe der Aufgabe
                ui.label(k.detail).classes("m-ptext")
                if getattr(k, "zimmer", None):          # 1.63: Zimmer der Personen – Klick öffnet die Zimmerkarte
                    _zimmer_liste(a, k.zimmer)
                with ui.element("div").classes("m-paktionen"):
                    if k.aktion:
                        knopf(k.aktion.text, lambda k=k: a._karte_loesen(k), "primaer")
                    if k.zweite:
                        knopf(k.zweite.text, lambda k=k: a._zeigen(k.zweite.zeigen), "")
                    if k.hinweis:
                        ui.label(k.hinweis).classes("m-zweite")
            koerper = ui.element("div").classes("m-pf-faelle")
            ui.timer(0.01, lambda k=k: a.pf_detail(k, koerper), once=True)
            _danach(a, k)

    fuellen()


# ---- 1.36: Überblick, Nachrichten und „Was ist zu tun?“ im Postfach ------------------------------------------------

def _liste_kopf(a, t: Tag, zeigen) -> None:
    """Oben in der Liste: der Überblick (Auslastung, Zahlen des Tages) und die Nachrichten am Standort."""
    heute_w = next((w for w in t.woche if w["tag"] == a.heute), None)
    an = heute_w["an"] if heute_w else 0
    frei = t.frei_heute if hasattr(t, "frei_heute") else None
    z = ui.element("button").classes("m-pf-zeile info m-pf-ueberblick-zeile" + (" an" if a.pf_auswahl == UEBERBLICK else ""))
    with z:
        ui.icon("insights").classes("m-pf-symbol info")
        with ui.element("div").classes("m-pf-text"):
            ui.label("Überblick heute").classes("m-pf-titel")
            ui.label(f"{an} Anreise{'n' if an != 1 else ''} · Auslastung und freie Zimmer"
                     + (f" · {frei} frei" if frei is not None else "")).classes("m-pf-unter")
    z.on("click", lambda: zeigen(UEBERBLICK))
    if getattr(t, "ki", None) is not None:            # 4.13: KI-Meldungen (Newsfeed der lokalen KI)
        ki = t.ki
        neu = getattr(t, "ki_neu", 0)
        z = ui.element("button").classes("m-pf-zeile info m-ki-zeile" + (" an" if a.pf_auswahl == KI_FEED else "")
                                         + (" m-pf-neu" if neu else ""))
        attr(z, title="Meldungen der lokalen KI – sie meldet nur, geändert wird nichts automatisch")
        with z:
            ui.icon("auto_awesome").classes("m-pf-symbol info m-ki-symbol")
            with ui.element("div").classes("m-pf-text"):
                ui.label(f"KI-Meldungen · {len(ki)}" + (f" ({neu} neu)" if neu else "")).classes("m-pf-titel")
                ui.label(ki[0]["titel"] if ki else "Keine offenen Meldungen").classes("m-pf-unter")
        z.on("click", lambda: zeigen(KI_FEED))
    prot = getattr(t, "protokoll", []) or []
    if prot:                                          # 1.42: „Anna: 5 Änderungen · Ben: 2 Änderungen“
        from . import protokoll_kern as pk

        z = ui.element("button").classes("m-pf-zeile info" + (" an" if a.pf_auswahl == AENDERUNGEN else ""))
        attr(z, title="Was heute an diesem Standort geändert wurde – und von wem")
        with z:
            ui.icon("history").classes("m-pf-symbol info")
            with ui.element("div").classes("m-pf-text"):
                ui.label(f"Heute geändert · {len(prot)}").classes("m-pf-titel")
                ui.label(pk.zusammenfassung(prot)).classes("m-pf-unter")
        z.on("click", lambda: zeigen(AENDERUNGEN))
    from . import outlook_kern

    if pfad := outlook_kern.ordner():                 # 1.40: Postfach nur auf Klick (vorher immer unter der Lesespalte)
        z = ui.element("button").classes("m-pf-zeile info" + (" an" if a.pf_auswahl == POSTFACH else ""))
        with z:
            ui.icon("mail").classes("m-pf-symbol info")
            with ui.element("div").classes("m-pf-text"):
                ui.label("Postfach").classes("m-pf-titel")
                ui.label(pfad).classes("m-pf-unter")
        z.on("click", lambda: zeigen(POSTFACH))
    ns = getattr(t, "nachrichten", []) or []
    ich = getattr(t, "ich", "")
    neu = sum(1 for n in ns if n.ungelesen_fuer(ich))
    if ns:                                            # 1.40: ohne Nachrichten keine leere Überschrift
        ui.label(f"Nachrichten · {len(ns)}" + (f" ({neu} neu)" if neu else "")).classes("m-pf-gruppe info")
    for n in ns[:12]:
        kid = f"nachricht:{n.id}"
        z = ui.element("button").classes("m-pf-zeile info" + (" an" if a.pf_auswahl == kid else "")
                                         + (" m-pf-neu" if n.ungelesen_fuer(ich) else ""))
        attr(z, title=n.betreff)
        with z:
            ui.icon("forum").classes("m-pf-symbol info")
            with ui.element("div").classes("m-pf-text"):
                ui.label(n.betreff).classes("m-pf-titel")
                letzte = n.antworten[-1] if n.antworten else n
                ui.label(f"{letzte.von} · {_zeit_kurz(letzte.zeit)} · {letzte.text[:70]}").classes("m-pf-unter")
        z.on("click", lambda kid=kid: zeigen(kid))
    z = ui.element("button").classes("m-pf-zeile info m-arch-eintrag" + (" an" if a.pf_auswahl == ARCHIV else ""))
    attr(z, title="Archivierte Nachrichten, Neuigkeiten und KI-Meldungen – wiederherstellen möglich")
    with z:
        ui.icon("inventory_2").classes("m-pf-symbol info")
        with ui.element("div").classes("m-pf-text"):
            ui.label("Archiv").classes("m-pf-titel")
            ui.label("Archivierte Meldungen ansehen").classes("m-pf-unter")
    z.on("click", lambda: zeigen(ARCHIV))


def ki_feed_zeigen(a, t: Tag, fuellen, zeigen) -> None:
    from . import ki_feed_ui

    ki_feed_ui.zeigen(a, t, fuellen, zeigen)


def _aenderungen(a, t: Tag, fuellen) -> None:
    """1.42: Was heute geändert wurde – je Person; Klick öffnet die Stelle, × nimmt eine falsche Meldung aus der Liste."""
    from . import protokoll_kern as pk

    ui.label("Heute geändert").classes("m-pf-dtitel")
    ui.label("Je Person, neueste zuerst. „Ansehen“ öffnet die Stelle; dort lässt sich ein Fehler korrigieren oder "
             "die Person bzw. der Eintrag entfernen. „Aus der Liste“ blendet nur die Meldung aus.").classes("m-zweite")

    async def weg(e):
        if await a.aendern(pk.ausblenden, e.id):
            t.protokoll = [x for x in t.protokoll if x.id != e.id]
            fuellen()

    for wer, es in pk.je_person(getattr(t, "protokoll", []) or []).items():
        with ui.element("section").classes("m-pf-wer"):
            ui.label(f"{wer} · {len(es)} Änderung{'en' if len(es) != 1 else ''}").classes("m-btitel")
            for e in es:
                with ui.element("div").classes("m-pf-prot"):
                    ui.label(e.uhr).classes("m-mono m-zweite")
                    attr(ui.label(e.titel).classes("m-pf-prot-t"), title=e.titel)
                    seite, ansicht = pk.ziel(e.titel)
                    knopf("Ansehen", lambda s_=seite, v=ansicht: a.oeffnen(s_, ansicht=v) if v else a.oeffnen(s_),
                          "leise", "open_in_new", "Die Stelle öffnen, an der sich die Änderung zeigt")
                    knopf("", lambda e=e: weg(e), "leise", "close", "Aus der Liste – falsche oder unwichtige Meldung")


def _zeit_kurz(iso: str) -> str:
    from datetime import datetime

    try:
        d = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    return f"{d:%H:%M}" if d.date() == date.today() else f"{d:%d.%m. %H:%M}"


def _nachricht_lesen(a, t: Tag, nid: str, fuellen) -> None:
    from nicegui import run

    from . import nachrichten_kern as nk

    n = next((x for x in getattr(t, "nachrichten", []) if x.id == nid), None)
    if n is None:
        ui.label("Diese Nachricht gibt es nicht mehr.").classes("m-ptext")
        return
    if n.ungelesen_fuer(getattr(t, "ich", "")):
        ui.timer(0.5, lambda: run.io_bound(nk.gelesen, nid), once=True)
    ui.label(n.betreff).classes("m-pf-dtitel")
    if getattr(n, "gueltig_bis", ""):
        ui.label(f"gültig bis {n.gueltig_bis[8:10]}.{n.gueltig_bis[5:7]}.{n.gueltig_bis[:4]} – danach im Archiv").classes(
            "m-zweite")
    with ui.element("div").classes("m-pf-verlauf"):
        for x in [n] + n.antworten:
            with ui.element("div").classes("m-pf-msg"):
                ui.label(f"{x.von} · {_zeit_kurz(x.zeit)}").classes("m-zweite")
                ui.label(x.text).classes("m-ptext").style("white-space:pre-wrap")
    feld = ui.textarea(placeholder="Antworten …").props("outlined autogrow dense").classes("w-full m-feld")

    async def antworten():
        if await a.aendern(nk.antworten, nid, feld.value or ""):
            a.pf_auswahl = f"nachricht:{nid}"

    async def erledigt():
        if await a.aendern(nk.erledigen, nid, True):
            a.pf_auswahl = UEBERBLICK
    with ui.element("div").classes("m-paktionen"):
        knopf("Antworten", antworten, "primaer", "send")
        knopf("Archivieren", erledigt, "", "inventory_2", "Aus dem Cockpit nehmen – bleibt im Archiv und lässt sich "
              "wiederherstellen")


def nachricht_neu(a) -> None:
    from . import nachrichten_kern as nk

    def bauen():
        ui.label("Eine kurze Nachricht an alle am Standort – erscheint auf der Startseite aller PCs (ohne Outlook).") \
            .classes("m-ptext")
        betreff = ui.input("Betreff").classes("m-feld w-full").props("dense outlined dark")
        text = ui.textarea("Nachricht").classes("m-feld w-full").props("dense outlined dark autogrow")
        bis = ui.input("Gültig bis (optional, danach automatisch im Archiv)").classes("m-feld").props(
            "dense outlined dark type=date stack-label")

        async def los():
            from datetime import date as _d

            try:
                gb = _d.fromisoformat(bis.value) if bis.value else None
            except ValueError:
                a.toast("„Gültig bis“ ist kein Datum.", fehler=True)
                return
            if await a.aendern(nk.schreiben, betreff.value or "", text.value or "", gb):
                a.panel_zu()
        with ui.element("div").classes("m-paktionen"):
            knopf("Senden", los, "primaer", "send")
            knopf("Abbrechen", a.panel_zu, "leise")
    a.panel("Neue Nachricht", bauen)


FM_WARTEN = 25          # 1.55: Sekunden – antwortet Outlook nicht (z. B. Sicherheitsabfrage hinter dem Fenster)


def fm_mail(a, zimmer: str = "", art: str = "", notiz: str = "", nach=None, vorlage: tuple[str, str] | None = None,
            ticket: list | None = None, ticket_zimmer: list | None = None) -> None:
    """1.36: Mail an FM – Entwurf in Outlook (zum Prüfen und Senden), sonst Standard-Mailprogramm.
    1.55: ``vorlage`` = fertiger (Betreff, Text), z. B. der vollständige Auftrag zu einem Mangel.
    1.60: ``ticket`` = [(Zimmer-ID, Mangelart), …] – beim Senden bzw. Öffnen bekommt die Mail eine FM-Ticketnummer
    (Betreff und Text); schlägt der Versand fehl, wird die Nummer zurückgenommen."""
    import asyncio
    import json
    import logging

    from nicegui import run

    from . import benutzer_kern
    from . import fm_mail_kern as fk
    from . import fm_ticket_kern as tk
    from . import versand_protokoll as vp

    try:
        absender_name = benutzer_kern.anzeige()
    except Exception:                          # noqa: BLE001 – Name ist nur Komfort
        absender_name = ""
    betreff0, text0 = vorlage or fk.vorlage(zimmer, art, notiz, absender_name)

    async def outlook(fn, *args) -> str:
        """Outlook-Aufruf mit Zeitlimit und Hinweis – nie mehr „es passiert nichts“."""
        a.toast("Wird an Outlook übergeben …", rueck=False)
        try:
            return await asyncio.wait_for(run.io_bound(fn, *args), FM_WARTEN)
        except asyncio.TimeoutError:
            return ("Outlook antwortet nicht. Bitte in der Taskleiste nach Outlook sehen (evtl. wartet dort eine "
                    "Sicherheitsabfrage) – oder „Text kopieren“ und die Mail selbst in Outlook einfügen.")
        except Exception as exc:               # noqa: BLE001
            logging.getLogger(__name__).exception("Mail an FM")
            return f"Outlook-Fehler: {exc}"

    def bauen():
        ui.label("Gesendet wird über Ihr Outlook – aus dem gemeinsamen Postfach, wenn unten eins eingetragen ist, "
                 "sonst aus Ihrem Konto. „In Outlook öffnen“ zeigt die Mail vorher noch in Outlook an.").classes("m-ptext")
        von = ui.input("Senden aus Postfach (z. B. Internatsdienst)", value=fk.absender(),
                       placeholder="leer = eigenes Konto").classes("m-feld w-full").props("dense outlined dark")
        an = ui.input("An (FM)", value=fk.adresse()).classes("m-feld w-full").props("dense outlined dark")
        betreff = ui.input("Betreff", value=betreff0).classes("m-feld w-full").props("dense outlined dark")
        text = ui.textarea("Text", value=text0).classes("m-feld w-full").props("dense outlined dark autogrow")

        async def merken() -> bool:
            try:
                if (an.value or "").strip() != fk.adresse():
                    await run.io_bound(fk.adresse_setzen, an.value or "")
                if (von.value or "").strip() != fk.absender():
                    await run.io_bound(fk.absender_setzen, von.value or "")
            except ValueError as exc:
                a.toast(str(exc), fehler=True)
                return False
            return True

        async def nummer_vergeben():
            """1.60: Ticketnummer holen und in Betreff/Text setzen – None ohne Ticket (z. B. allgemeine Mail)."""
            if not ticket:
                return None
            try:
                t = await run.io_bound(tk.anlegen, ticket, ticket_zimmer or [], betreff.value or "", an.value or "",
                                       absender_name)
            except Exception as exc:           # noqa: BLE001 – ohne Nummer ginge die Mail trotzdem raus
                a.toast(f"Ticketnummer konnte nicht vergeben werden ({exc}) – die Mail geht ohne Nummer.", fehler=True)
                return None
            vorher["b"], vorher["t"] = betreff.value, text.value
            betreff.value, text.value = tk.mit_nummer(t.nr, betreff.value or "", text.value or "")
            return t.nr

        vorher: dict = {}

        async def zuruecknehmen(nr) -> None:
            await run.io_bound(tk.zuruecknehmen, nr)
            betreff.value, text.value = vorher.get("b", betreff.value), vorher.get("t", text.value)

        async def senden():                    # 1.38: direkt über das eigene Outlook senden (landet in „Gesendet“)
            if not await merken():
                return
            nr = await nummer_vergeben()
            fehler = await outlook(fk.senden, an.value or "", betreff.value or "", text.value or "",
                                   (von.value or "").strip())
            if fehler and nr:
                await zuruecknehmen(nr)
            await run.io_bound(vp.eintragen, "fm", "Outlook gesendet", an.value or "", betreff.value or "",
                               text.value or "", f"Fehler: {fehler}" if fehler else "ok", (von.value or "").strip())
            if fehler:
                a.toast(fehler, fehler=True)
                return
            a.toast((f"{nr} · " if nr else "") + (f"Gesendet aus {von.value.strip()}" if (von.value or "").strip() else
                    "Gesendet über Ihr Outlook – die Mail steht in „Gesendete Elemente“"), rueck=False)
            a.panel_zu()
            if nach:                           # 1.46: z. B. QR-Meldung „an FM weitergeleitet“ vermerken
                await nach()

        async def los():
            if not await merken():
                return
            nr = await nummer_vergeben()
            fehler = await outlook(fk.entwurf, an.value or "", betreff.value or "", text.value or "",
                                   (von.value or "").strip())
            if fehler and not fk.adresse() and nr:
                await zuruecknehmen(nr)
            await run.io_bound(vp.eintragen, "fm", "Standard-Mailprogramm" if fehler and fk.adresse() else
                               "Outlook-Entwurf", an.value or "", betreff.value or "", text.value or "",
                               "ok" if not fehler or fk.adresse() else f"Fehler: {fehler}", (von.value or "").strip())
            if fehler and fk.adresse():
                ui.navigate.to(fk.mailto(an.value or "", betreff.value or "", text.value or ""))
                a.toast(f"{fehler} Geöffnet im Standard-Mailprogramm.", rueck=False)
            elif fehler:
                a.toast(fehler, fehler=True)
                return
            else:
                a.toast((f"{nr} · " if nr else "") + "Mail in Outlook geöffnet – bitte prüfen und senden", rueck=False)
            a.panel_zu()
            if nach:
                await nach()
        def kopieren():
            t = json.dumps((betreff.value or "") + "\n\n" + (text.value or ""))
            ui.run_javascript("(t=>{const f=()=>{const e=document.createElement('textarea');e.value=t;"
                              "document.body.appendChild(e);e.select();document.execCommand('copy');e.remove();};"
                              f"try{{navigator.clipboard.writeText(t).catch(f);}}catch(_){{f();}}}})({t})")
            a.toast("Betreff und Text kopiert – in Outlook mit Strg+V einfügen", rueck=False)
        with ui.element("div").classes("m-paktionen"):
            knopf("Senden", senden, "primaer", "send", "Direkt über Ihr Outlook senden")
            knopf("In Outlook öffnen", los, "", "open_in_new", "Erst in Outlook ansehen, dort senden")
            knopf("Text kopieren", kopieren, "leise", "content_copy", "Betreff und Text in die Zwischenablage")
            knopf("Abbrechen", a.panel_zu, "leise")
        ui.label("Postfach und FM-Adresse werden für den Standort gemerkt (gilt für alle PCs).").classes("m-zweite")
    a.panel("Mail an FM", bauen)


def _anleitung(a, k) -> None:
    from .kern import anleitung

    text = anleitung(k.id)
    if not text:
        return
    with ui.element("div").classes("m-pf-anleitung"):
        ui.icon("lightbulb").classes("m-pf-anl-symbol")
        with ui.element("div"):
            ui.label("Was ist zu tun?").classes("m-name")
            ui.label(text).classes("m-ptext")
    if k.id.split(":")[0].split("_")[0] in ("fm", "maengel", "unbewohnbar", "facility", "qr"):
        knopf("Mail an FM …", lambda: fm_mail(a), "leise", "mail", "Mail an das Facility-Management (Outlook)")


def _fall_vergleich(a, k) -> None:
    """0.91: Geplant (durchgestrichen) → Vorschlag; „6-301 zuweisen“, „Anderes Zimmer wählen“, „Später“."""
    from . import kern

    f = k.fall
    ui.label(f"{f.name} braucht ein anderes Zimmer").classes("m-hz-dtitel")
    ui.label(f"Anreise {f.von:%d.%m.%Y} · geplant bis {f.bis:%d.%m.%Y}").classes("m-zweite")
    with ui.element("div").classes("m-hz-vergleich"):
        with ui.element("div").classes("m-hz-vk alt"):
            ui.label("Geplant").classes("m-zweite")
            ui.label(kern.kurz(f.zimmer)).classes("m-hz-vzimmer")
            ui.label(f.grund).classes("m-zweite")
        ui.icon("arrow_forward").classes("m-hz-vpfeil")
        with ui.element("div").classes("m-hz-vk neu"):
            ui.label("Vorschlag").classes("m-zweite")
            ui.label(kern.kurz(f.vorschlag)).classes("m-hz-vzimmer")
            ui.label("frei im ganzen Zeitraum").classes("m-zweite")
    with ui.element("div").classes("m-paktionen"):
        knopf(k.aktion.text, lambda: a._karte_loesen(k), "primaer")
        knopf("Anderes Zimmer wählen", lambda: a._faelle_panel(False), "")
        knopf("Später", lambda: a._spaeter(k), "leise")


def _danach(a, k) -> None:
    ids = [x.id for x in a.karten]
    if k.id in ids and ids.index(k.id) + 1 < len(ids):
        n = a.karten[ids.index(k.id) + 1]
        ui.label(f"Danach geht es weiter mit: {n.titel}").classes("m-hz-danach")


def _symbol(kid: str) -> str:
    from .kern import symbol

    return symbol(kid)



# ---------------------------------------------------------------------------------------
# Tageszentrale: der Tag auf einer Seite – priorisiert, mit direkter Aktion
# ---------------------------------------------------------------------------------------

KATEGORIE = {"zweitsicherung": "Sicherung", "anreise": "Anreise", "reinigung": "Reinigung", "strittig": "Gebäudeplan", "rios": "Gebäudeplan", "gleich": "Gebäudeplan", "unbewohnbar": "Zimmer",
             "konflikte": "Zimmer", "fm": "FM-Auftrag", "allergie": "Allergiker", "eintragen": "Belegungssystem",
             "mail": "Mail", "termin": "Termin", "maengel": "Mängel", "facility": "Facility", "abreisen": "Abreise",
             "umzug": "Umzug", "mieterende": "Mieter", "engpass": "Engpass", "gebaeudeplan": "Gebäudeplan",
             "feiertag": "Feiertag"}
STUFE_TEXT = {"dringend": "dringend", "bald": "als Nächstes", "info": "zur Info"}
STUFE_ICON = {"dringend": "priority_high", "bald": "schedule", "info": "info"}


def _kategorie(kid: str) -> str:
    return KATEGORIE.get(kid.split(":")[0].split("_")[0], "Aufgabe")


def untertitel(dringend: int, weitere: int) -> str:
    """Sachliche Zeile unter „Tagesübersicht“ (0.65)."""
    if dringend:
        return (f"{dringend} dringende Aufgabe{'n' if dringend != 1 else ''}"
                + (f", {weitere} weitere offen." if weitere else "."))
    return f"Keine dringenden Aufgaben – {weitere} weitere offen." if weitere else "Keine offenen Aufgaben."


def _woche_tabelle(a, t: Tag) -> None:
    with ui.element("section").classes("m-hz-karte"):
        with ui.element("div").classes("m-hz-ab"):
            ui.label("Die nächsten 7 Tage").classes("m-hz-ktitel")
            l_ = ui.label("Alle Anreisen").classes("m-link")
            l_.on("click", lambda: a.oeffnen("anreisen"))
        if not t.woche:
            ui.label("Keine An- oder Abreisen in den nächsten 7 Tagen.").classes("m-ptext")
            return
        with ui.element("div").classes("m-hz-tabelle"):
            for kopf in ("Tag", "Anreisen", "Abreisen"):
                ui.label(kopf).classes("m-hz-th")
            for w in t.woche:
                tag = w["tag"]
                ui.label("Heute" if tag == a.heute else f"{WT[tag.weekday()]} {tag:%d.%m.}").classes(
                    "m-hz-td" + (" fett" if tag == a.heute else ""))
                z = ui.element("button").classes("m-hz-td m-hz-tdk")
                with z:
                    if w["an"]:
                        ohne = w["an"] - w["mit"]
                        ui.label(f"{w['an']}" + (f" · {w['gruppen']}" if w["gruppen"] and not ohne and len(w["gruppen"]) < 18
                                                 else "")).classes("")
                        if ohne:
                            ui.label("·")
                            ui.label(f"{ohne} ohne Zimmer").classes("m-hz-ohne")
                    else:
                        ui.label("–")
                z.on("click", lambda tag=tag, w=w: a.oeffnen("anreisen", ansicht="zuteilen", kennung=tag.isoformat())
                     if w["an"] else None)
                ui.label(str(w["ab"]) if w["ab"] else "–").classes("m-hz-td")


def _frei_saeulen(a, t: Tag) -> None:
    np_ = t.np
    if not np_ or not np_.wochen:
        return
    wochen = np_.wochen[:5]
    tief = min(wochen, key=lambda w: w[2])
    engpass = next((w for w in wochen if w[6].get("emr") != "ok" or w[6].get("doppel") != "ok"), None)
    hoch = max([w[2] for w in wochen] + [1])
    with ui.element("section").classes("m-hz-karte"):
        with ui.element("div").classes("m-hz-ab"):
            ui.label(f"Freie Zimmer nach Planung – nächste {len(wochen)} Wochen").classes("m-hz-ktitel")
            l_ = ui.label("alle 12 Wochen").classes("m-link")
            l_.on("click", lambda: a.oeffnen("auswertung", ansicht="zimmer"))
        with ui.element("div").classes("m-hz-kopf"):
            ui.label(str(tief[2])).classes("m-hz-gross " + STUFE.get(tief[5], "ok"))
            ui.label(f"am Tiefstand in {tief[0].split(' · ')[0]} · "
                     + (f"Engpass zuerst in {engpass[0].split(' · ')[0]}" if engpass else "kein Engpass")).classes("m-zweite")
        with ui.element("div").classes("m-hz-saeulen"):
            for w in wochen:
                st = STUFE.get(w[5], "ok")
                with ui.element("div").classes("m-hz-saeule"):
                    with ui.element("div").classes("m-hz-sbox"):
                        ui.element("i").classes(st + (" tief" if w is tief else "")).style(
                            f"height:{max(4, round(100 * w[2] / hoch))}%")
                    ui.label(str(w[2])).classes("m-hz-swert")
                    ui.label(w[0].split(" · ")[0]).classes("m-zweite")


# 0.91: Heute als eine Seite (Entwurf „Heute neu gedacht“) – ruhige Karten, ein Blickfang, graue Chips
CSS = r"""
/* 1.36: Startseite wie Outlook – „Was ist zu tun?“, Nachrichten */
.m-pf-anleitung { display: flex; gap: 10px; align-items: flex-start; padding: 10px 12px; margin: 10px 0 6px;
  border-radius: var(--r, 6px); background: color-mix(in srgb, var(--akzent) 8%, transparent);
  border-left: 3px solid var(--akzent); }
.m-pf-anleitung .m-pf-anl-symbol { color: var(--akzent); font-size: 20px; margin-top: 2px; }
.m-pf-gruppe-zeile { display: flex; align-items: center; justify-content: space-between; }
.m-pf-zeile.m-pf-neu .m-pf-titel { font-weight: 700; }
.m-pf-verlauf { display: flex; flex-direction: column; gap: 8px; margin: 8px 0 10px; }
.m-pf-msg { padding: 8px 12px; border-radius: var(--r, 6px); background: var(--fl2, rgba(0,0,0,.04)); }
.m-pf-verlauf + .q-textarea textarea { min-height: 60px !important; max-height: 220px; }
.m-hz { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(300px, 1fr); gap: 18px; align-items: start;
  margin: 4px 20px 24px; }
@media (max-width: 1100px) { .m-hz { grid-template-columns: minmax(0, 1fr); } }
.m-hz-karte { background: var(--ob-fl, var(--fl)); border: 1px solid var(--ob-rand, var(--rand)); border-radius: 8px;
  padding: 16px 20px; display: flex; flex-direction: column; gap: 4px; }
.m-hz-rechts { display: flex; flex-direction: column; gap: 18px; }
.m-hz-aufgaben { padding: 0; gap: 0; overflow: hidden; }
.m-hz-kopf { display: flex; align-items: center; gap: 14px; padding: 4px 0 10px; }
.m-hz-aufgaben > .m-hz-kopf { padding: 16px 20px 14px; border-bottom: 1px solid var(--ob-rand, var(--rand)); }
.m-hz-gross { font-size: 34px; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; color: var(--text); }
.m-hz-gross.krit { color: var(--rot); } .m-hz-gross.ok { color: var(--gruen); } .m-hz-gross.warn { color: var(--orange); }
.m-hz-ktitel { font-size: 16px; font-weight: 600; color: var(--text); }
.m-hz-zeile { display: flex; align-items: center; gap: 12px; padding: 12px 20px; border-bottom: 1px solid var(--ob-rand, var(--rand)); }
.m-hz-zeile.dringend { background: color-mix(in srgb, var(--rot) 7%, transparent); }
.m-hz-zeile.dringend + .m-hz-zeile.dringend { background: transparent; }
.m-hz-sym { color: var(--rot); font-size: 20px; }
.m-hz-text { flex: 1; min-width: 0; text-align: left; border: 0; background: transparent; font: inherit; cursor: pointer;
  padding: 0; color: inherit; display: flex; flex-direction: column; gap: 2px; }
.m-hz-text:hover .m-hz-ztitel { text-decoration: underline; }
.m-hz-ztitel { font-size: 14.5px; font-weight: 500; color: var(--text); }
.m-hz-zeile.dringend .m-hz-ztitel { font-weight: 600; }
.m-hz-zdetail { font-size: 13px; color: var(--text2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.m-hz-abschnitt { font-size: 14px; font-weight: 600; color: var(--text); padding: 14px 20px 8px; border-bottom: 1px solid var(--ob-rand, var(--rand)); }
.m-hz-fuss { display: flex; gap: 18px; padding: 14px 20px; }
.m-hz-ab { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; margin-bottom: 6px; }
.m-hz .m-link, .m-hz-fuss .m-link { color: var(--ob-akzent, var(--akzent)); text-decoration: underline; cursor: pointer; font-size: 13.5px; }
.m-hz-tabelle { display: grid; grid-template-columns: 90px minmax(0, 1.4fr) minmax(0, 1fr); }
.m-hz-th { font-size: 13px; color: var(--text2); padding: 6px 4px; border-bottom: 1px solid var(--ob-rand, var(--rand)); }
.m-hz-td { font-size: 13.5px; color: var(--text); padding: 7px 4px; border-bottom: 1px solid var(--ob-rand, var(--rand));
  text-align: left; background: transparent; border-left: 0; border-right: 0; border-top: 0; font-family: inherit; display: flex; gap: 4px; flex-wrap: wrap; }
.m-hz-td.fett { font-weight: 600; } .m-hz-tdk { cursor: pointer; } .m-hz-tdk:hover { background: var(--ob-hover, var(--fl2)); }
.m-hz-ohne { color: var(--orange); font-weight: 500; }
.m-hz-saeulen { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.m-hz-saeule { display: flex; flex-direction: column; align-items: center; gap: 2px; }
.m-hz-sbox { height: 110px; width: 100%; display: flex; align-items: flex-end; }
.m-hz-sbox i { display: block; width: 100%; border-radius: 3px 3px 0 0; background: color-mix(in srgb, var(--gruen) 45%, transparent); }
.m-hz-sbox i.tief { background: var(--gruen); }
.m-hz-sbox i.warn { background: color-mix(in srgb, var(--orange) 55%, transparent); }
.m-hz-sbox i.krit { background: var(--rot); }
.m-hz-swert { font-weight: 600; font-variant-numeric: tabular-nums; }
.m-werkzeuge:has(.m-hz-chips) { margin-left: auto; }
.m-hz-chips { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; margin-left: auto; }
/* 1.42: Heute geändert – je Person */
.m-pf-wer { margin-top: 14px; }
.m-pf-prot { display: grid; grid-template-columns: 44px minmax(0, 1fr) auto auto; align-items: center; gap: 8px;
  padding: 3px 0; border-bottom: 1px solid var(--rand); }
.m-pf-prot-t { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* 1.39: Cockpit – Zahlen von heute über Liste und Lesespalte */
.m-cockpit-kopf { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin: 0 0 10px; padding: 0 20px; }
.m-cockpit-tag { font-weight: 600; color: var(--text2); font-size: 13px; letter-spacing: .02em; }
.m-cockpit-kopf .m-hz-chips { justify-content: flex-start; margin-left: 0; }
.m-hz-chip { border: 1px solid var(--ob-rand, var(--rand)); background: var(--ob-fl, var(--fl)); color: var(--text2);
  border-radius: 999px; padding: 4px 12px; font: inherit; font-size: 13.5px; cursor: pointer; }
.m-hz-chip:hover { background: var(--ob-hover, var(--fl2)); }
.m-hz-chip.warn { color: var(--orange); border-color: var(--orange); }
.m-hz-chip.krit { color: var(--rot); border-color: var(--rot); }
.m-pf-gruppe.dringend { color: var(--rot); font-weight: 600; }
.m-hz-dtitel { font-size: 22px; font-weight: 600; color: var(--text); margin-top: 6px; }
.m-hz-vergleich { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 14px; margin: 18px 0; }
.m-hz-vk { border-radius: 8px; padding: 14px 16px; border: 1px solid var(--ob-rand, var(--rand)); display: flex; flex-direction: column; gap: 2px; }
.m-hz-vk.alt { background: var(--fl2); } .m-hz-vk.alt .m-hz-vzimmer { text-decoration: line-through; color: var(--text2); }
.m-hz-vk.neu { background: color-mix(in srgb, var(--gruen) 10%, transparent); border-color: color-mix(in srgb, var(--gruen) 45%, transparent); }
.m-hz-vk.neu .m-hz-vzimmer { color: var(--gruen); }
.m-hz-vzimmer { font-size: 30px; font-weight: 600; font-variant-numeric: tabular-nums; }
.m-hz-vpfeil { color: var(--text2); }
.m-ol-mail { display: flex; align-items: center; gap: 14px; padding: 14px 16px; border-radius: 8px; margin-bottom: 8px;
  background: color-mix(in srgb, var(--ob-akzent, var(--akzent)) 9%, transparent);
  border: 1px solid color-mix(in srgb, var(--ob-akzent, var(--akzent)) 40%, transparent); }
.m-ol-sym { font-size: 26px; color: var(--ob-akzent, var(--akzent)); }
.m-ol-text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.m-ol-klein { font-size: 12.5px; color: var(--ob-akzent, var(--akzent)); }
.m-ol-betreff { font-size: 16px; font-weight: 600; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.m-ol-leer { padding: 6px 0 8px; white-space: normal !important; }
.m-hz-danach { color: var(--text2); font-size: 13.5px; border-top: 1px solid var(--ob-rand, var(--rand)); padding-top: 12px; margin-top: 16px; }
"""


def _zimmer_liste(a, zs: list) -> None:
    """1.63: Name → Zimmer zu einem An-/Abreise-Termin, je Zimmer ein Knopf zur Zimmerkarte."""
    ui.label("Zimmer").classes("m-abschnitt")
    for name, zim, zid in zs:
        with ui.element("div").classes("m-paktionen").style("align-items:center"):
            ui.label(zim).classes("m-mono m-name").style("min-width:90px")
            ui.label(name).classes("m-ptext")
            if zid:
                async def karte(zid=zid):
                    from .seite_zimmer import karte_oeffnen

                    await karte_oeffnen(a, zid)
                knopf("", karte, "leise", "open_in_new", "Zimmerkarte öffnen")
