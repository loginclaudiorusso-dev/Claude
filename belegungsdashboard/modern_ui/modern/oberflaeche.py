"""Die neue Oberfläche (NiceGUI): Seitenleiste, Kopf, Aufgaben-Center rechts und die Seiten. „Anreisen“ ist hier
gebaut, die übrigen Seiten in ``seiten``. Alle Daten und Regeln kommen aus dem Hauptprogramm (``kern``)."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta

from nicegui import app, run, ui
from nicegui.elements.mixins.value_element import ValueElement


from . import __version__, kern, register, seite_anreisen, seite_heute, suche_palette, themes
from .stil import CSS
from . import standort_kern
from .ansicht_anreisen import AnreisenMixin               # 1.29: Teile von Ansicht (Mixins, nur verschoben)
from .ansicht_navigation import LOGO_DATEI, NavigationMixin, _logo  # noqa: F401 – _logo/LOGO_DATEI hier weiter erreichbar
from .ansicht_postfach import PostfachMixin
from .ui_bausteine import attr, knopf, leer


def knopf_zahlen(karten, ungelesen: int) -> dict:
    """0.64: Was der eine Kopf-Knopf (Aufgaben + Neuigkeiten) anzeigt – rote Zahl nur für dringende Aufgaben,
    ungelesene Neuigkeiten nur als Punkt."""
    dringend = sum(1 for k in karten if k.stufe == "dringend")
    teile = [f"{len(karten)} Aufgabe{'n' if len(karten) != 1 else ''}" + (f", davon {dringend} dringend" if dringend else "")]
    if ungelesen:
        teile.append(f"{ungelesen} neue Neuigkeit{'en' if ungelesen != 1 else ''}")
    return {"dringend": dringend, "neu": ungelesen, "tipp": "Aufgaben & Neuigkeiten (A) – " + " · ".join(teile)}

log = logging.getLogger(__name__)

TOAST_S = 6
# 1.36: so lange gilt ein voll geladener Stand beim reinen Seitenwechsel. 2.9: 15 Minuten statt 60 Sekunden – mit echten
# Daten kostet ein volles Laden 4–5 s, und Änderungen (auch von anderen PCs) erkennt der Datei-Stempel ohnehin sofort.
WIEDER_S = 900
_AKTIV = {"t": 0.0}         # 2.9: letzte Bedienung – das Vorladen im Hintergrund wartet auf eine ruhige Minute
PRUEF_S = 30                # so oft wird geprüft, ob das Hauptprogramm etwas gespeichert hat
STUFEN = [("dringend", "Dringend"), ("bald", "Als Nächstes"), ("info", "Zur Info")]
AMPEL = {"dringend": "krit", "bald": "warn", "info": "ok"}


def _ki_ungelesen() -> int:
    """4.13: Ungelesene KI-Meldungen (0, wenn die KI aus ist)."""
    from . import ki_feed, ki_kern

    try:
        return ki_feed.ungelesen() if ki_kern.an() else 0
    except Exception:                          # noqa: BLE001 – Komfort
        return 0


def _stempel() -> tuple:
    """Änderungszeit der Daten – ändert sie sich, wird neu geladen."""
    from belegung import aenderungen, speicher
    from belegung import mieter as mt
    from belegung import reinigungsliste as rl
    from belegung import termine as tm
    from belegung import zimmerplan as zp

    erg = []
    from belegung import neuigkeiten as nk

    from belegung import maengel as mg

    from . import hausordnung_kern, mietbindung, qr_meldungen_kern

    # 1.48: auch Mängel, QR-Meldungen und die automatische Verlängerung – Änderungen anderer PCs erscheinen live
    for name in aenderungen.dateien_mit_plan() + [rl.DATEI, tm.DATEI, mt.DATEI, zp.REINIGUNG_MANUELL, nk.DATEI, mg.DATEI,
                                                  qr_meldungen_kern.DATEI, mietbindung.AUTO_DATEI, hausordnung_kern.DATEI,
                                                  "modern_absagen.json", "modern_nichtanreise.json"]:      # 1.97
        p = speicher.pfad(name)
        erg.append(p.stat().st_mtime if p.exists() else 0)
    return tuple(erg)


_VORGEWAERMT = {"an": False}



def _vorwaermen_ruhig(fn, ruhe: float = 20.0, hoechstens: float = 600.0) -> None:
    """2.9: ``fn`` im Hintergrund ausführen, sobald ``ruhe`` Sekunden niemand etwas geladen hat."""
    import time

    start = time.monotonic()
    time.sleep(ruhe)
    while time.monotonic() - _AKTIV["t"] < ruhe and time.monotonic() - start < hoechstens:
        time.sleep(2.0)
    fn()


def _recht_pruefen(aktion, *args) -> None:
    """1.75: Darf der angemeldete Benutzer diese Änderung? Sonst ValueError mit Text (erscheint als Hinweis)."""
    from . import rechte_kern

    rechte_kern.pruefen(rechte_kern.recht_fuer(aktion, *args))


def _nur_leitung() -> bool:
    from . import rechte_kern

    return rechte_kern.nur_leitung()


def _seite_erlaubt(seite: str, ansicht: str | None = None) -> bool:
    from . import rechte_kern

    try:
        return rechte_kern.seite_erlaubt(seite, ansicht)
    except Exception:                                  # noqa: BLE001 – Benutzerdatei nicht lesbar: nicht aussperren
        return not _gesperrt()


def _gesperrt() -> bool:
    """5.2: Anmeldung nötig und noch niemand angemeldet – keine Daten, keine Kürzel, keine Suche."""
    from . import benutzer_kern

    return benutzer_kern.gesperrt()


class Ansicht(NavigationMixin, AnreisenMixin, PostfachMixin):
    def __init__(self) -> None:
        self.heute = date.today()
        self.seite = "leitung" if _nur_leitung() else "heute"
        self.zurueck = None                     # 1.12: Rückweg nach einem Sprung zwischen Seiten
        self.ansicht: dict[str, str] = {}      # Unteransicht je Seite (z. B. Zimmer → Zeitstrahl)
        self.stand = None
        self.anreisen: list[kern.Anreise] = []
        self.kennung: str | None = None
        self.zeilen: list[kern.Zeile] = []
        self.neu: dict = {}                    # neue Personen (Schlüssel → erstmals gesehen)
        try:
            self.design = kern.design_lesen()
        except Exception:                      # noqa: BLE001 – im Zweifel der Original-Zustand
            self.design = themes.bereinigen({})
        if _nur_leitung():
            self.design["navigation"] = "neu"
        themes.AKTIV = self.design
        from . import symbole as _sy

        _sy.VARIANTE["art"] = self.design.get("symbole", "fluent")
        self.filter = "alle"
        self.karten: list[kern.Karte] = []
        self.nav_zahl: dict[str, kern.NavZahl] = {}   # Zähler an den Menüpunkten (Termine, Mieter, Assistenz …)
        self.neu_liste: list[kern.Neu] = []            # Glocke: letzte Neuigkeiten …
        self.ungelesen = 0                              # … und wie viele davon ungelesen sind
        self.daten = None                      # Daten der aktuellen Seite (außer Anreisen)
        self.center_offen = False
        self.panel_def = None                  # (Titel, Baufunktion) – Formular im Panel rechts statt Aufgaben
        self.stempel: tuple = ()
        self.fehler = ""
        self.ohne_daten = False
        # Zustand der Seiten
        self.zs_haus, self.zs_tage, self.zs_haeuser = "", 28, []
        self.zs_start = self.heute - timedelta(days=self.heute.weekday())
        self.zs_modus, self.zs_flur, self.fl_wochen = "zimmer", "", 8   # Zeitstrahl: Zimmer | Flure (Abreisewellen)
        # 1.56: „Frei“ – freie Zimmer der nächsten Monate (Monate, Sortierung, nur freie, mind. Wochen am Stück, Haus)
        self.fr_monate, self.fr_sort, self.fr_nur, self.fr_min, self.fr_haus = 6, "frueh", True, 0, ""
        self.rg_zeitraum, self.rg_filter = "woche", "offen"
        self.rg_zimmer = ""
        self.dg_details = False                   # 0.89: „Einfach“ – Details (Diagramm-Karte) eingeblendet?                       # 0.86: Reinigungsliste nur für ein Zimmer (Klick auf den Besen)
        self.rg_von = self.rg_bis = self.heute
        self.fc_zeitraum, self.fc_filter = "sechs", "offen"          # 0.82: Facility-Checks mit Zeitraum und Filter
        self.fc_von, self.fc_bis = self.heute - timedelta(days=14), self.heute + timedelta(days=45)
        self.zl_haus, self.zl_status, self.zl_text = "", "", ""
        self.zl_schnell: set[str] = set()
        self.zl_mehr: dict = {}                # seltenere Zimmerfilter (Boden, Mangel, Renovierung, Gruppe …)
        self.zk_auswahl: set[str] = set()      # markierte Zimmer in der Liste (für „Eigenschaften setzen“)
        self.dz_auswahl: set[tuple[str, str]] = set()   # 1.55: markierte Mängel (Zimmer, Art) für die Sammelmail an FM
        self.ps_filter, self.ps_text = "alle", ""
        self.iv_haus, self.iv_text, self.iv_ohne = "", "", False
        self.zu_vergangene = False             # Zuteilen: auch vergangene Anreisen (letztes Jahr) zur Auswahl
        self.ein_alle = False                  # RIOS-Daten: auch abgehakte zeigen
        self.ein_abtipp, self.ein_pos = False, 0   # 0.55: Abtipp-Modus (ein Eintrag nach dem anderen)
        self.ab_zeitraum, self.ein_tage = "heute", 14
        self.tm_tage, self.tm_monat = 30, self.heute.replace(day=1)
        self.as_text, self.as_verstanden, self.as_chat = "", [], []
        self.zu_tag = self.heute
        self.zu_filter = self.dz_filter = self.mt_filter = None
        from belegung import konfig

        self.aw_standort, self.aw_brutto, self.aw_horizont = konfig.GESAMT, False, 12   # 0.94: 12 Monate Standard
        self.aw_95, self.aw_backtest = True, False           # 1.23: 95 %-Band an (abschaltbar) – in jeder Darstellung gleich
        self.aw_rw_monat = None                 # 1.75: Prognose → Berechnung: gewählter Monat (Index)
        self.aw_chart, self.aw_summary = "trend", True          # Prognose: Diagrammart, Kernaussagen offen
        self.aw_kap, self.aw_kap_basis, self.aw_offset = None, None, 0.0   # Was-wäre-wenn (Kapazität, Auslastung ±%)
        self.aw_von, self.aw_bis = self.heute.replace(day=1), self.heute
        self.aw_modus, self.aw_schritt = "analyse", 4                     # Prognose: Analyse/Präsentation, Aufbauschritt
        self.aw_anim, self.aw_anim_gezeigt, self._anim_jetzt = True, False, False   # Aufbau-Animation nur beim ersten Öffnen
        self.aw_uwt, self.aw_mieter = True, True   # Prognose: UWTler / Mieter in Kurve und Kennzahlen einbeziehen
        self.aw_status = False
        self.aw_nur_tn = False                    # 1.58: Leitungsansicht standardmäßig mit UWT und Mietern
        self.gf_95 = False                        # 1.58: Leitungsansicht zeigt standardmäßig nur das 80-%-Band
        self.aw_parallel = False
        self.aw_bereich = "dashboard"           # Prognose: Dashboard · Szenarien & Simulation · Details & Protokoll               # bei „Gesamt“: die drei Standorte parallel                 # Prognosegraph: Gesamt oder gestapelt nach Status (UWTler · Mieter · übrige)
        self.aw_details, self.aw_vergleich_praes = False, False           # Tabelle ausführlich, Standorte in der Präsentation
        self.weniger_bewegung = False          # System-Einstellung „Bewegung reduzieren“ (prefers-reduced-motion)
        self._prognose_chart = None

    # ---- Daten ---------------------------------------------------------------------------

    def _laden(self, voll: bool = True) -> None:
        """Daten laden. 1.36: ``voll=False`` (Seitenwechsel): Zimmerplan, Aufgaben und Zähler nur neu, wenn sich Dateien
        geändert haben, der Tag gewechselt hat oder der letzte volle Stand älter als ``WIEDER_S`` ist – sonst nur die
        Daten der Seite. Nach jeder Änderung wird weiter voll geladen."""
        import time

        stempel = _stempel()
        if (not voll and self.stand is not None and stempel == getattr(self, "stempel", None)
                and self.heute == date.today() and time.monotonic() - getattr(self, "_voll_um", 0.0) < WIEDER_S):
            self._seite_laden()
            return
        self._voll_start = time.monotonic()
        self._voll_laden()
        self._voll_um = time.monotonic()
        self._seite_laden()
        self.stempel = stempel

    def _voll_laden(self) -> None:
        alt_heute, self.heute = self.heute, date.today()
        if self.heute != alt_heute and getattr(self, "zu_tag", None) == alt_heute:
            self.zu_tag = self.heute           # 1.79: über Mitternacht offen – die Zimmerübersicht wandert mit
        try:                                   # 1.75: Ampel-Grenzen aus den Einstellungen
            from .seite_einstellungen import ampel_anwenden

            ampel_anwenden()
        except Exception:                      # noqa: BLE001
            log.exception("Ampel-Grenzen")
        from . import planstand_merken

        self.stand = planstand_merken.laden()          # 3.3: unverändert → derselbe Planstand (schnell)
        try:
            from . import regeln_kern

            regeln_kern.aktualisieren(self.stand)          # Haus 6: welche Etagen sind renoviert?
        except Exception:                      # noqa: BLE001 – Zusatz, darf das Laden nie verhindern
            log.exception("Haus-6-Regel")
        self.ohne_daten = self.stand.plan is None and not self.stand.bedarf
        # 3.9: Außerhalb des Cockpits erst die Seite zeigen und die Meldungen danach im Hintergrund neu rechnen
        # (bis dahin gelten die bisherigen) – nach einer Zuweisung sparte das mit echten Daten mehrere Sekunden
        if self.karten and self.seite != "heute" and getattr(self, "_karten_tag", None) == self.heute:
            self._karten_spaeter = True
        else:
            self.karten = kern.karten(self.stand, self.heute)
            self._karten_tag = self.heute
        try:
            self.neu = kern.neue_personen(self.stand, self.heute)
        except Exception:                      # noqa: BLE001 – Merkhilfe darf nie das Laden verhindern
            self.neu = {}
        self.nav_zahl = kern.nav_zahlen(self.stand, self.heute)
        try:
            from . import historie_kern

            historie_kern.erfassen(self.stand, self.heute)      # Zimmerhistorie: wer wann wo gewohnt hat
        except Exception:                      # noqa: BLE001 – darf das Laden nie verhindern
            log.exception("Zimmerhistorie")
        try:
            self.neu_liste, self.ungelesen = kern.neuigkeiten()
        except Exception:                      # noqa: BLE001
            self.neu_liste, self.ungelesen = [], 0
        self.ki_neu = _ki_ungelesen()          # 4.13: ungelesene KI-Meldungen (Punkt am Aufgaben-Knopf)

    def _seite_laden(self) -> None:
        if not _seite_erlaubt(self.seite, self.ansicht.get(self.seite)):     # 1.75: ohne Recht nichts laden (z. B. Pivot der Auswertung)
            self.daten = {}
            return
        if self.seite == "anreisen" and self.ansicht_von("anreisen", "zuteilen") != "zuteilen":
            seite_anreisen.daten(self)
        elif self.seite == "anreisen":
            self.anreisen = kern.anreisen(self.stand, self.heute, self.zu_vergangene)
            if self.kennung not in {a.kennung for a in self.anreisen}:
                self.kennung = kern.erste_offene(self.anreisen)
            self.zeilen = list(kern.zeilen_gemerkt(self.stand, self.kennung, self.heute))   # 3.9: geteilt
            try:
                self.bereit = kern.bereitschaft(self.stand, self.zeilen, date.fromisoformat(self.kennung)) if self.kennung else None
            except Exception:                  # noqa: BLE001 – Zusatzinfo darf das Zuteilen nie blockieren
                log.exception("Bereitschaft")
                self.bereit = None
            try:
                self.np = kern.nach_planung(self.stand, self.heute, 12)
            except Exception:                  # noqa: BLE001 – Kennzahl darf das Zuteilen nie blockieren
                self.np = None
            try:                               # 2.8: Checkliste je Person (Plakette in der Zuteil-Tabelle)
                from . import anreise_checkliste as _ac

                self.cl_je = ({e.person: e for e in _ac.aus_stand(self.stand, date.fromisoformat(self.kennung), tage=0)}
                              if self.kennung else {})
            except Exception:                  # noqa: BLE001 – Zusatz
                log.exception("Checkliste")
                self.cl_je = {}
        else:
            register.SEITEN[self.seite][0](self)

    async def laden(self, zeichnen: bool = True, voll: bool = True) -> None:
        """1.91: Ladevorgänge laufen nacheinander (vorher liefen beim Start und bei schnellen Klicks zwei bis drei volle
        Ladevorgänge gleichzeitig und bremsten sich gegenseitig aus). Hat ein voller Ladevorgang erst *nach* dieser
        Anfrage begonnen, enthält er schon alles – dann nur noch die Seitendaten."""
        import asyncio
        import time

        if _gesperrt():                         # 5.2
            return
        if getattr(self, "_lade_sperre", None) is None:
            self._lade_sperre = asyncio.Lock()
        angefragt = time.monotonic()
        _AKTIV["t"] = angefragt
        async with self._lade_sperre:
            if voll and self.stand is not None and getattr(self, "_voll_start", -1.0) >= angefragt:
                voll = False
            await self._laden_ohne_sperre(zeichnen, voll)

    async def _laden_ohne_sperre(self, zeichnen: bool, voll: bool) -> None:
        try:
            await run.io_bound(self._laden, voll)
            self.fehler = ""
            if not _VORGEWAERMT["an"]:                    # 1.72: Auswertung/Prognose im Hintergrund vorladen
                _VORGEWAERMT["an"] = True
                import threading

                from . import auswertung_kern

                # 1.91: nicht gleich beim Start. 2.9: erst, wenn 20 s lang niemand geklickt hat (höchstens 10 Minuten
                # gewartet) – das Einlesen dauert mit echten Daten bis 10 s und bremst in dieser Zeit die Oberfläche
                t = threading.Thread(target=_vorwaermen_ruhig, args=(auswertung_kern.vorwaermen,), name="vorwaermen",
                                     daemon=True)
                t.start()
        except Exception as exc:              # noqa: BLE001 – Fehler sichtbar machen statt leerer Seite
            log.exception("Laden fehlgeschlagen")
            self.fehler = f"Die Daten konnten nicht geladen werden: {exc}"
        self._datenstand()
        if zeichnen:
            self.zeichnen()
        if getattr(self, "_karten_spaeter", False):
            self._karten_spaeter = False
            from nicegui import background_tasks

            background_tasks.create(self._karten_nachrechnen(), name="karten")

    async def _karten_nachrechnen(self) -> None:
        """3.9: Cockpit-Meldungen nach dem Zeichnen rechnen; danach Zähler im Menüband (bzw. das Cockpit) auffrischen."""
        stand, heute = self.stand, self.heute
        try:
            ks = await run.io_bound(kern.karten, stand, heute)
        except Exception:                      # noqa: BLE001 – beim nächsten Laden wieder
            log.exception("Meldungen im Hintergrund")
            return
        if self.stand is not stand:             # inzwischen neu geladen – das Ergebnis ist überholt
            return
        self.karten, self._karten_tag = ks, heute
        try:
            from . import menueband_ui

            if self.seite == "heute":
                self.zeichnen()
            else:
                menueband_ui.fuellen(self)
        except Exception:                      # noqa: BLE001 – nur Anzeige
            log.exception("Menüband nach den Meldungen")

    def _datenstand(self, extern: bool = False, wartet: bool = False) -> None:
        """„Stand 14:32“ in der Kopfzeile – wann die Daten zuletzt geladen wurden. Blinkt kurz, wenn das Hauptprogramm
        gespeichert hat; „neue Daten“, solange ein offenes Formular das Neuladen aufhält."""
        el = getattr(self, "stand_anzeige", None)
        if el is None:
            return
        if not wartet:
            self.geladen_um = datetime.now()
        um = getattr(self, "geladen_um", None) or datetime.now()
        el.set_text(f"Stand {um:%H:%M}" + (" · neue Daten" if wartet else ""))
        attr(el, title=(f"Daten zuletzt geladen um {um:%H:%M:%S}. "
                        + ("Ein anderer PC (oder das Hauptprogramm) hat inzwischen gespeichert – nach dem Schließen des Formulars wird neu geladen."
                           if wartet else f"Speichert ein anderer PC (oder das Hauptprogramm), wird innerhalb von {PRUEF_S} s neu geladen.")))
        el.classes(remove="neu warten")
        if extern or wartet:
            el.classes(add="warten" if wartet else "neu")

    async def pruefen(self) -> None:
        """Hat das Hauptprogramm (oder ein anderer PC) inzwischen gespeichert? Dann neu laden."""
        from . import netz_kern

        if not getattr(self, "_version_gemeldet", False):   # 0.54: Update im Netzwerkordner eingespielt?
            v = await run.io_bound(netz_kern.version_auf_platte)
            if v and v != __version__:
                self._version_gemeldet = True
                self.toast(f"Neue Version {v} ist eingespielt – bitte INNternat schließen und neu starten.",
                           rueck=False, dauer=120)
        if _gesperrt():
            return
        from . import benutzer_kern as bk

        if await run.io_bound(bk.auffrischen):  # 5.2: Rolle, Standorte oder Sperre vom Administrator geändert → gilt sofort
            ui.navigate.reload()
            return
        if _nur_leitung():                      # 5.0: keine Meldungen über Änderungen, Nachrichten oder KI (Namen)
            return
        await self._ki_pruefen()
        try:
            neu = await run.io_bound(_stempel)
        except OSError:
            return
        if neu == self.stempel:
            return
        sperre = getattr(self, "_lade_sperre", None)
        if self.stand is None or (sperre is not None and sperre.locked()):    # 1.91: Start lädt selbst          # 1.91: es wird gerade geladen – der nächste Blick reicht
            return
        if self.panel_def is not None:                     # offenes Formular nicht unter den Händen neu bauen
            self._datenstand(wartet=True)
            return
        await self.laden()
        self._datenstand(extern=True)
        await self._fremd_melden()
        await self._nachrichten_melden()

    async def _ki_pruefen(self) -> None:
        """4.13: Neue KI-Meldungen (vom Rechen-PC oder vom Takt) – Zähler, kurzer Hinweis und der Feed auf „Heute“."""
        from . import ki_feed

        try:
            zeit = await run.io_bound(ki_feed.aenderungszeit)
        except Exception:                      # noqa: BLE001 – Komfort
            return
        alt = getattr(self, "_ki_zeit", None)
        self._ki_zeit = zeit
        if alt is None or zeit == alt:
            return
        try:
            sichtbar = await run.io_bound(ki_feed.sichtbar)
        except Exception:                      # noqa: BLE001
            return
        bekannt = getattr(self, "_ki_ids", None)
        self._ki_ids = {e["id"] for e in sichtbar}
        await self._ki_zaehler()
        frisch = [e for e in sichtbar if bekannt is not None and e["id"] not in bekannt]
        if frisch:
            self.toast(f"✨ KI-Meldung: {frisch[0]['titel']}" + (f" (+{len(frisch) - 1})" if len(frisch) > 1 else ""),
                       rueck=False, dauer=8)
        if self.seite == "heute" and self.panel_def is None and getattr(self, "daten", None) is not None \
                and hasattr(self.daten, "anreisen"):
            from . import seite_heute

            await run.io_bound(seite_heute.ki_laden, self.daten)
            self.zeichnen()

    async def _ki_zaehler(self) -> None:
        self.ki_neu = await run.io_bound(_ki_ungelesen)
        self._aufgaben_knopf()

    async def _nachrichten_melden(self) -> None:
        """1.37: Neue Nachricht eines anderen → Hinweis im Programm und Windows-Meldung (je Nachricht einmal)."""
        from . import melder
        from . import nachrichten_kern as nk

        try:
            ich = nk.ich()
            neu = [n for n in await run.io_bound(nk.offene) if n.ungelesen_fuer(ich)]
        except Exception:                      # noqa: BLE001 – Hinweis ist Komfort
            return
        gemeldet = getattr(self, "_nachr_gemeldet", None)
        self._nachr_gemeldet = {(n.id, n.letzte) for n in neu}
        if gemeldet is None:                   # erster Blick: was schon da war, steht ohnehin in der Liste
            return
        frisch = [n for n in neu if (n.id, n.letzte) not in gemeldet]
        if not frisch:
            return
        n = frisch[0]
        von = n.antworten[-1].von if n.antworten else n.von
        text = f"{von}: {n.betreff}" + (f" (+{len(frisch) - 1} weitere)" if len(frisch) > 1 else "")
        self.toast(f"Neue Nachricht – {text}", rueck=False, dauer=12)
        try:
            if await run.io_bound(melder.an):
                melder.windows_zeigen("INNternat – neue Nachricht", text)
        except Exception:                      # noqa: BLE001
            pass

    async def _fremd_melden(self) -> None:
        """0.54: Hat ein anderer PC gespeichert, kurz zeigen, was und von wem."""
        from . import netz_kern

        d = await run.io_bound(netz_kern.letzte_aenderung)
        if not netz_kern.von_anderem(d) or d.get("zeit") == getattr(self, "_fremd_zeit", None):
            return
        self._fremd_zeit = d.get("zeit")
        try:
            alter = (datetime.now() - datetime.fromisoformat(d["zeit"])).total_seconds()
        except (KeyError, ValueError):
            return
        if abs(alter) <= 300:
            self.toast(f"Aktualisiert: {d.get('titel', '')} – gespeichert von {d.get('wer', 'einem anderen PC')} "
                       f"um {d['zeit'][11:16]}", rueck=False)

    async def setzen(self, laden: bool = True, nur_seite: bool = False, **werte) -> None:
        """Zustand der Seite ändern (z. B. Haus im Zeitstrahl) und neu zeichnen.

        ``nur_seite``: reiner Filterwechsel – nur die Daten der Seite neu rechnen, nicht Zimmerplan und Aufgaben (schnell)."""
        for k, v in werte.items():
            setattr(self, k, v)
        if laden and nur_seite and self.stand is not None:
            try:
                await run.io_bound(register.SEITEN[self.seite][0], self)
                self.fehler = ""
            except Exception as exc:          # noqa: BLE001 – Fehler sichtbar machen statt leerer Seite
                log.exception("Laden fehlgeschlagen")
                self.fehler = f"Die Daten konnten nicht geladen werden: {exc}"
            self.zeichnen()
        elif laden:
            await self.laden()
        else:
            self.zeichnen()

    async def seite_wechseln(self, seite: str) -> None:
        if seite != self.seite:
            await self.oeffnen(seite)

    async def oeffnen(self, seite: str, ansicht: str | None = None, **zustand) -> None:
        """Zu einer Seite springen (Seitenleiste, Suche, Karten) – optional mit Unteransicht und Zustand."""
        if _gesperrt() or _nur_leitung() and seite != "leitung":      # 5.0: für diese Rolle gibt es nur die Kennzahlen
            return
        karte = zustand.pop("karte", None)
        von = zustand.pop("von", None)          # 1.12: (Titel, Seite, Ansicht) – woher man gesprungen ist → „Zurück“
        self.zurueck = (*von, seite, ansicht or self.ansicht_von(seite, "")) if von else None
        if seite == "zimmer" and self.seite != "zimmer" and "zu_tag" not in zustand:
            self.zu_tag = self.heute            # 1.79: neu in „Zimmer“ → wieder heute (nicht der Tag eines früheren Sprungs)
        for k, v in zustand.items():
            setattr(self, k, v)
        if ansicht:
            self.ansicht[seite] = ansicht
        self.seite, self.daten = seite, None
        self.panel_zu()
        self.zeichnen()                        # sofort umschalten („Lädt …“), dann Daten
        await self.laden(voll=False)           # 1.36: Seitenwechsel – Zimmerplan nur neu, wenn sich etwas geändert hat
        if karte:
            from . import seite_zimmer

            await seite_zimmer.karte_oeffnen(self, karte)

    def _zurueck_knopf(self) -> None:
        """1.12: Nach einem Sprung (z. B. Belegungsprognose → Teilnehmer je Maßnahme) steht vorne „Zurück“ – solange
        man auf der angesprungenen Seite bleibt."""
        z = getattr(self, "zurueck", None)
        if not z:
            return
        titel, seite, ansicht, ziel_seite, ziel_ansicht = z
        if self.seite != ziel_seite or self.ansicht_von(ziel_seite, "") != ziel_ansicht:
            self.zurueck = None
            return
        from . import ui_bausteine as _ub

        zurueck = lambda: self.oeffnen(seite, ansicht)          # noqa: E731
        if _ub.BAND.get("an"):
            from . import band_ui, symbole

            with self.werkzeuge, band_ui.gruppe("Zurück"):
                band_ui.gross(titel, "arrow_left", symbole.BLAU, zurueck, tipp=f"Zurück zu: {titel}")
        else:
            with self.leiste:
                knopf(f"Zurück: {titel}", zurueck, "leise", "arrow_back")

    def ansicht_von(self, seite: str, standard: str) -> str:
        return self.ansicht.get(seite, standard)

    # ---- Aufbau --------------------------------------------------------------------------

    def aufbauen(self) -> None:
        ui.add_css(CSS)
        ui.add_css(themes.CSS)                 # greift nur mit body.pro – im Original-Zustand gilt allein das bisherige CSS
        from . import menueband_ui

        ui.add_css(menueband_ui.CSS)           # 0.65: Menüband wie in Office (nur mit body.lay-office)
        from . import hilfe_ui, optionen_ui

        ui.add_css(optionen_ui.CSS)            # 0.66: Optionen-Dialog
        ui.add_css(hilfe_ui.CSS)               # 0.68: Hilfe, Drucken (auch Druck-CSS für Strg+P)
        ui.add_css(suche_palette.CSS)          # 0.71: Befehlssuche
        from . import arbeitsflaeche

        ui.add_css(arbeitsflaeche.CSS)
        from . import cockpit_ui

        ui.add_css(cockpit_ui.CSS)              # 1.16: Cockpit (neu)         # 0.74: Arbeitsfläche – Kontextzeile, feste Größen, Detailpanel
        ui.add_body_html(arbeitsflaeche.JS)
        from . import diagramm_ui

        ui.add_css(diagramm_ui.CSS)            # 0.75: Diagramme – Größe ziehen, Tabelle, ƒx Berechnung, Klick → Panel
        from . import prognose_berechnung_ui

        ui.add_css(prognose_berechnung_ui.CSS)  # 1.75: Prognose → Berechnung
        from . import versand_ui

        ui.add_css(versand_ui.CSS)              # 1.59: Versandprotokoll
        from . import anreise_checkliste_ui

        ui.add_css(anreise_checkliste_ui.CSS)   # 2.5: Anreise-Checkliste
        from . import qr_ui as _qr_ui

        ui.add_css(_qr_ui.CSS)                  # 3.1: Ticket-Übersicht
        from . import anteile_ui

        ui.add_css(anteile_ui.CSS)             # 0.96: Anteils-Diagramme (Ring, Kreis, 100 %)
        from . import symbole as _symbole

        ui.add_css(_symbole.CSS)               # 1.00: Fluent-2-Symbole (zweifarbig)
        from . import piktogramme as _pk

        ui.add_css(_pk.CSS)                    # 1.39: eigene Piktogramme
        from . import band_ui as _band_ui

        ui.add_css(_band_ui.CSS)               # 1.00: Seiten-Werkzeuge als Office-Gruppen
        from . import seite_massnahmen as _mn_css

        ui.add_css(_mn_css.CSS)                # 1.04: Menü der Maßnahmen-Auswahl im Menüband
        from . import seite_heute as _heute_css

        ui.add_css(_heute_css.CSS)             # 0.91: Heute als eine Seite
        ui.add_body_html(diagramm_ui.JS)
        from . import bestand_ui

        ui.add_css(bestand_ui.CSS)             # 0.76: Bestandsmodell – Prüfbericht, Zuordnungstabelle
        from . import bestand_prognose_ui

        ui.add_css(bestand_prognose_ui.CSS)    # 0.79: Bestandsprognose – Planung und Leitung, Wenn-dann
        self.body = ui.query("body")           # einmal holen – später auch ohne Slot-Kontext nutzbar
        self.body.classes(" ".join(["dark"] + themes.klassen(self.design)))
        self.body.style(replace=themes.stil(self.design))            # 0.66: Akzentfarbe, Schrift, Zoom
        self.dialog_ablage = ui.element("div")                     # Dialoge, die ein Neuzeichnen überstehen
        with ui.element("div").classes("m-app"):
            self.seitenleiste = ui.element("nav").classes("s-leiste")          # 5.0: Hauptpunkte
            attr(self.seitenleiste, aria_label="Hauptmenü")
            with ui.element("div").classes("m-haupt"):
                self.topnav = ui.element("nav").classes("m-topnav")     # Menüband
                # 0.74: Kopf + Leiste bilden zusammen die EINE Kontextzeile (im Office-Layout eine Zeile, sonst wie bisher)
                self.kontextzeile = ui.element("div").classes("m-kz")
                with self.kontextzeile, ui.element("header").classes("m-kopf"):
                    self.titel = ui.label("Anreisen").classes("m-titel")
                    self.werkzeuge = ui.element("div").classes("m-werkzeuge")
                    ui.element("div").classes("m-kz-luft").style("flex: 1")
                    self.stand_anzeige = ui.label("").classes("m-datenstand m-kopf-doppelt")   # Menüband: Statusleiste
                    knopf("", self.rueckgaengig, "leise", "undo", "Letzte Änderung zurücknehmen (Strg+Z)").classes(
                        "m-kopf-doppelt")                            # im Menüband steht beides schon oben
                    self.glocke = ui.element("span")                 # 0.64: Neuigkeiten stecken im Aufgaben-Knopf
                    self.glocke.set_visibility(False)
                    self.aufgaben_knopf = ui.element("button").classes("m-knopf m-glocke m-kopf-doppelt")
                    attr(self.aufgaben_knopf, title="Aufgaben & Neuigkeiten (A)")
                    self.aufgaben_knopf.on("click", lambda: self.center_umschalten())
                with self.kontextzeile:
                    self.leiste = ui.element("div").classes("m-leiste")
                self.inhalt = ui.element("div").classes("m-inhalt")
            self.schleier = ui.element("div").classes("m-schleier")
            self.schleier.on("click", self._schliessen)
            self._frage_bauen()
            self.center = ui.element("aside").classes("m-center")
            attr(self.center, aria_label="Aufgaben")
        from .seite_prognose import GRAPH_JS

        ui.add_body_html(GRAPH_JS)            # Prognosegraph: Reiterwechsel im Browser
        from .seite_heute import BRIEFING_JS

        ui.add_body_html(BRIEFING_JS)         # Heute: Morgen-Briefing vorlesen (Sprachausgabe des Systems)
        ui.add_body_html(SORTIER_JS)          # alle Tabellen: Klick auf die Spaltenüberschrift sortiert
        self.toast_box = ui.element("div")
        from . import chat_ui                  # 1.43: Chat-Fenster unten rechts (bleibt beim Arbeiten offen)

        ui.add_css(chat_ui.CSS)
        from . import assistent_ui                     # 4.23

        ui.add_css(assistent_ui.CSS)
        from . import gestaltung                       # 5.0: gemeinsame Bausteine (n-…)
        ui.add_css(gestaltung.CSS)
        from . import seitenmenue_ui

        ui.add_css(seitenmenue_ui.CSS)
        if not _nur_leitung():
            chat_ui.einrichten(self)
        ui.keyboard(self._taste, ignore=["input", "select", "textarea"])   # Esc auch, wenn ein Knopf den Fokus hat
        ui.timer(PRUEF_S, self.pruefen)
        if self.design["vollbild"]:
            ui.timer(1.0, lambda: self._vollbild_nativ(True), once=True)


    # ---- Darstellung: Hell/Dunkel, Dichte, Vollbild ------------------------------------------

    def _vollbild_nativ(self, an: bool) -> bool:
        """Vollbild im eigenen Fenster (pywebview). False = kein natives Fenster (dann der Browser)."""
        fenster = getattr(app.native, "main_window", None)
        if fenster is None:
            return False
        try:
            fenster.toggle_fullscreen()
            return True
        except Exception:                      # noqa: BLE001
            return False

    async def vollbild_umschalten(self) -> None:
        an = not self.design["vollbild"]
        if not self._vollbild_nativ(an):
            ui.run_javascript("document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()")
        await self.design_setzen(vollbild=an)

    async def design_setzen(self, **aenderung) -> None:
        """Layout/Theme/Hell-Dunkel/Dichte/schmale Leiste sofort umschalten – nur Klassen am <body>, nichts wird neu
        geladen (keine Eingabe geht verloren). Diagramme und Canvas werden neu gezeichnet."""
        alt = dict(self.design)
        neu = {**self.design, **aenderung}            # 1.34: Layout und Theme sind fest – die Prüfung setzt sie
        if alt["vollbild"] and "vollbild" in aenderung and not aenderung["vollbild"]:
            if not self._vollbild_nativ(False):
                ui.run_javascript("document.fullscreenElement && document.exitFullscreen()")
        self.design = themes.bereinigen(neu)
        themes.AKTIV = self.design
        from . import symbole as _sy

        _sy.VARIANTE["art"] = self.design.get("symbole", "fluent")           # 1.34: Symbole klar | farbig
        self.body.classes(remove=" ".join(themes.ALLE_KLASSEN))
        if themes.klassen(self.design):
            self.body.classes(add=" ".join(themes.klassen(self.design)))
        self.body.style(replace=themes.stil(self.design))
        diagramm = ("farbe", "farbe_eigen", "helligkeit", "faerbung", "dg_modus", "dg_typ", "dg_glatt", "dg_punkte", "dg_werte", "dg_gitter", "dg_legende", "dg_anim",
                    "dg_anteil", "dg_anteil_zeit")
        farben_neu = ((alt["layout"], alt["theme"], alt["modus"]) != (self.design["layout"], self.design["theme"], self.design["modus"])
                      or any(alt.get(k) != self.design.get(k) for k in diagramm))
        if alt.get("symbole") != self.design.get("symbole") or (farben_neu and self.seite in ("auswertung", "steuerung")) \
                or self.seite == "einstellungen":
            self.zeichnen()
        else:
            self._nav_fuellen()
        try:
            await run.io_bound(kern.design_setzen, self.design)
        except Exception:                      # noqa: BLE001 – Merken ist Komfort, Umschalten klappt trotzdem
            log.exception("Darstellung nicht gespeichert")

    # ---- Zeichnen ------------------------------------------------------------------------

    def _praesentation(self) -> bool:
        return self.aw_modus == "praes" and self.seite == "auswertung" and self.ansicht_von("auswertung", "lage") == "prognose"

    def zeichnen(self) -> None:
        if self.aw_modus == "praes" and not self._praesentation():   # Seite verlassen → Präsentation endet
            self.aw_modus = "analyse"
            self.body.classes(remove="praesentation")
        self._nav_fuellen()
        self._aufgaben_knopf()
        self._glocke_fuellen()
        for c in (self.werkzeuge, self.leiste, self.inhalt):
            c.clear()
        from . import menueband_ui as _mbu_z
        from . import ui_bausteine as _ub

        _ub.BAND["an"] = _mbu_z.werkzeuge_oben(self)                    # 1.01
        self._zurueck_knopf()
        self.status_info = ""                   # 0.74: Zahlen der Ansicht für die Statusleiste (wie in Excel)
        titel = register.TITEL[self.seite]
        from . import menueband_ui

        self.titel.set_text(menueband_ui.seitentitel(self, titel))   # Menüband: „Auswertung · Maßnahmen“
        if self.fehler:
            with self.inhalt:
                leer(self.fehler)
        elif self.stand is None or (self.daten is None and (self.seite != "anreisen"
                                                            or self.ansicht_von("anreisen", "zuteilen") != "zuteilen")):
            with self.inhalt:
                leer("Lädt …")
        elif not _seite_erlaubt(self.seite, self.ansicht.get(self.seite)):     # 1.75: „sehen“-Recht fehlt
            with self.inhalt:
                leer("Diese Seite ist für Ihr Konto nicht freigegeben – bitte den Administrator fragen "
                     "(Verwaltung → Benutzer und Rechte).")
        elif self.seite == "anreisen":
            self._anreisen()
        else:
            register.SEITEN[self.seite][1](self)
        self.leiste.set_visibility(bool(self.leiste.default_slot.children))
        menueband_ui.fuellen(self, nach_zeichnen=True)   # 0.99: jetzt ist bekannt, ob die Seite Werkzeuge hat
        if (info := getattr(self, "_ob_info", None)) is not None:
            info.set_text(self.status_info)
        if self.panel_def is None:
            self._center()

    def _glocke_fuellen(self) -> None:
        """0.64: Keine eigene Glocke mehr – Neuigkeiten zeigt der Aufgaben-Knopf (Punkt) und das Aufgaben-Center."""
        self._aufgaben_knopf()
        if self.center_offen and self.panel_def is None:
            self._center()

    def _neuigkeiten_panel(self) -> None:
        """Glocke: letzte Neuigkeiten (gemeinsam mit dem Hauptprogramm); ungelesene hervorgehoben, Klick öffnet das Ziel."""
        async def oeffnen(n: kern.Neu):
            if not n.gelesen:
                await run.io_bound(kern.neu_gelesen, n.id)
            if n.seite:
                await self.oeffnen(n.seite, n.ansicht or None)
            else:
                await self._neu_aktualisieren()

        async def alle_gelesen():
            await run.io_bound(kern.neu_gelesen, None)
            await self._neu_aktualisieren()

        async def archivieren(n: kern.Neu):              # 4.14
            from . import meldungen_archiv as ma

            try:
                text = await run.io_bound(ma.archivieren, "neuigkeit", n.id)
            except ValueError as exc:
                self.toast(str(exc), fehler=True)
                return
            self.toast(text, rueck=False)
            await self._neu_aktualisieren()

        async def archiv_oeffnen():
            from . import seite_heute

            self.panel_zu()
            self.pf_auswahl = seite_heute.ARCHIV
            await self.oeffnen("heute")

        def bauen():
            if not self.neu_liste:
                leer("Keine Neuigkeiten.")
                return
            with ui.element("div").classes("m-paktionen"):
                if self.ungelesen:
                    knopf(f"Alle als gelesen markieren ({self.ungelesen})", alle_gelesen, "", "done_all")
                knopf("Archiv", archiv_oeffnen, "leise", "inventory_2", "Archivierte Meldungen ansehen")
            for n in self.neu_liste:
                with ui.element("div").classes("m-neu-reihe"):
                    with ui.element("button").classes("m-neu" + ("" if n.gelesen else " ungelesen") + f" {n.art}") as b:
                        ui.element("span").classes("m-neu-punkt")
                        with ui.element("div").classes("m-neu-text"):
                            ui.label(n.text)
                            ui.label(n.zeit + (" · öffnen" if n.seite else "")).classes("m-zweite")
                    b.on("click", lambda n=n: oeffnen(n))
                    knopf("", lambda n=n: archivieren(n), "leise m-neu-archiv", "inventory_2", "Archivieren")

        self.panel("Neuigkeiten", bauen)

    async def _neu_aktualisieren(self) -> None:
        self.neu_liste, self.ungelesen = await run.io_bound(kern.neuigkeiten)
        self._glocke_fuellen()
        if self.panel_def and self.panel_def[0] == "Neuigkeiten":
            self._neuigkeiten_panel()

    def _aufgaben_knopf(self) -> None:
        self.aufgaben_knopf.clear()
        z = knopf_zahlen(self.karten, self.ungelesen + getattr(self, "ki_neu", 0))
        with self.aufgaben_knopf:
            ui.icon("inbox")
            ui.label("Aufgaben")
            if z["dringend"]:                                   # 0.64: rote Zahl nur für Dringendes
                ui.label(str(z["dringend"])).classes("m-zahl rot")
            elif z["neu"]:
                ui.element("span").classes("m-neu-marke")
        attr(self.aufgaben_knopf, title=z["tipp"])


    # ---- Panel rechts: Aufgaben oder Formular --------------------------------------------

    def _schliessen(self) -> None:
        if self.panel_def is not None:
            self.panel_schliessen()
        else:
            self.center_umschalten(False)

    # ---- Formular-Schutz: nichts geht beim Schließen still verloren ------------------------

    def _werte(self) -> dict:
        return {el.id: el.value for el in self.center.descendants() if isinstance(el, ValueElement)}

    def panel_geaendert(self) -> bool:
        """Wurde im offenen Panel etwas eingegeben/angehakt, das noch nicht gespeichert ist?"""
        if self.panel_def is None:
            return False
        if self._panel_geaendert:
            return True
        jetzt = self._werte()
        return any(k in jetzt and jetzt[k] != v for k, v in self._panel_werte.items())

    def panel_schliessen(self) -> None:
        """Schließen durch Esc, ✕ oder Klick daneben – mit Eingaben erst nachfragen. (Nach dem Speichern: ``panel_zu``.)"""
        if self.panel_geaendert():
            self.frage.open()
        else:
            self.panel_zu()

    def _frage_bauen(self) -> None:
        with ui.dialog().props("no-esc-dismiss") as self.frage, ui.element("div").classes("m-frage"):
            attr(self.frage, role="alertdialog")
            ui.label("Eingaben verwerfen?").classes("m-titel")
            ui.label("Im Formular wurde etwas eingegeben, das noch nicht gespeichert ist.").classes("m-ptext")
            with ui.element("div").classes("m-paktionen"):
                knopf("Weiter bearbeiten", self.frage.close, "primaer")
                knopf("Verwerfen", self._verwerfen, "", "delete_outline")

    def _verwerfen(self) -> None:
        self.frage.close()
        self.panel_zu()

    def _schleier_setzen(self) -> None:
        self.schleier.classes(add="offen" if self.center_offen else "", remove="" if self.center_offen else "offen")

    def _center(self) -> None:
        self.center.clear()
        self.center.classes(add="offen" if self.center_offen else "", remove="" if self.center_offen else "offen")
        self._schleier_setzen()
        with self.center:
            with ui.element("div").classes("m-ckopf"):
                ui.label("Aufgaben").classes("m-titel")
                ui.label(str(len(self.karten))).classes("m-zahl")
                ui.element("div").style("flex: 1")
                knopf(f"Neuigkeiten ({self.ungelesen} neu)" if self.ungelesen else "Neuigkeiten", self._neuigkeiten_panel,
                      "leise", "notifications" if self.ungelesen else "notifications_none",
                      "Letzte Neuigkeiten aus dem Programm und dem Hauptprogramm")
                knopf("", lambda: self.center_umschalten(False), "leise", "close", "Schließen (Esc)")
            with ui.element("div").classes("m-cinhalt"):
                if not self.karten:
                    ui.label("Keine offenen Aufgaben.\nNeue Aufgaben erscheinen hier automatisch.").classes("m-cleer").style(
                        "white-space: pre-line")
                for stufe, titel in STUFEN:
                    ks = [k for k in self.karten if k.stufe == stufe]
                    if ks:
                        ui.label(titel).classes("m-cgruppe")
                    for k in ks:
                        self._karte(k)

    def _karte(self, k: kern.Karte) -> None:
        pro = True                                          # „Später“ als Symbol im Kartenkopf
        with ui.element("article").classes(f"m-karte {k.stufe}"):
            with ui.element("div").classes("k1"):
                with ui.element("span").classes(f"m-ksymbol {AMPEL[k.stufe]}"):
                    ui.icon(kern.symbol(k.id))
                with ui.element("div").classes("k1t"):
                    ui.label(k.titel)
                    ui.label({"dringend": "Dringend", "bald": "Als Nächstes", "info": "Zur Info"}[k.stufe]).classes(
                        f"m-kstufe {AMPEL[k.stufe]}")
                if pro:
                    knopf("", lambda k=k: self._spaeter(k), "leise m-kspaeter", "snooze", "Später – bis morgen ausblenden")
            if k.detail:
                d = attr(ui.label(k.detail).classes("k2"), title=k.detail)
                if self._hat_details(k):                        # Klick zeigt alle Fälle, nicht nur die ersten
                    d.classes(add="m-klickbar")
                    attr(d, title=k.detail + "\n\nKlick: alle anzeigen")
                    d.on("click", lambda k=k: self._karte_details(k))
            with ui.element("div").classes("k3"):
                if k.aktion:
                    knopf(k.aktion.text, lambda k=k: self._karte_loesen(k), "primaer")
                if k.zweite:
                    knopf(k.zweite.text, lambda k=k: self._zeigen(k.zweite.zeigen), "")
                if k.hinweis:
                    ui.label(k.hinweis).classes("k4")
                if not pro:
                    knopf("Später", lambda k=k: self._spaeter(k), "leise", titel="Bis morgen ausblenden").style(
                        "margin-left: auto")

    def panel(self, titel: str, bauen, breit: bool = False) -> None:
        """Formular im Panel rechts (gleitet über den abgedunkelten Inhalt, Klick daneben schließt). Im Postfach auf
        *Heute* erscheint es stattdessen direkt in der rechten Spalte."""
        if (ziel := getattr(self, "_pf_ziel", None)) is not None:
            self._pf_ziel = None
            ziel.clear()
            with ziel, ui.element("div").classes("m-formular m-pf-inhalt"):
                bauen()
            for el in ziel.descendants():           # „Schließen“/„Abbrechen“ gibt es im Postfach nicht
                if isinstance(el, ui.label) and el.text in ("Schließen", "Abbrechen") and el.parent_slot \
                        and "m-knopf" in el.parent_slot.parent.classes:
                    el.parent_slot.parent.set_visibility(False)
            return
        weiter = self.panel_def is not None and self.panel_def[0] == titel and self.panel_geaendert()
        self.panel_def = (titel, bauen)
        self.center_offen = True
        self.center.clear()
        self.center.classes(add="offen" + (" breit" if breit else ""), remove="" if breit else "breit")
        self._schleier_setzen()
        with self.center:
            with ui.element("div").classes("m-ckopf"):
                ui.label(titel).classes("m-titel")
                knopf("", self.panel_schliessen, "leise", "close", "Schließen (Esc)")
            with ui.element("div").classes("m-cinhalt m-formular"):
                bauen()
        self._panel_werte, self._panel_geaendert = self._werte(), weiter    # neu gezeichnet (z. B. nach „Prüfen“): bleibt geändert

    def panel_zu(self) -> None:
        if self.panel_def is not None:
            self.panel_def = None
            self.center_offen = False
            self.center.classes(remove="breit")
            self._center()

    # ---- Toast ---------------------------------------------------------------------------

    async def _extra(self, fn) -> None:
        """1.71: Zusatzknopf der Meldung – auch asynchrone Aktionen (z. B. „Chat öffnen“) wirklich ausführen."""
        import inspect

        self.toast_box.clear()
        erg = fn()
        if inspect.isawaitable(erg):
            await erg

    def toast(self, text: str, rueck: bool = True, fehler: bool = False, extra: tuple | None = None,
              dauer: int = TOAST_S) -> None:
        """Kurzer Hinweis unten; ``extra`` = (Text, Klick) für einen zusätzlichen Knopf, z. B. „Was hat sich geändert?“."""
        self.toast_box.clear()
        with self.toast_box:
            with ui.element("div").classes("m-toast" + (" fehler" if fehler else "")).props('role="status"'):
                if not fehler:
                    ui.icon("check_circle").classes("m-toast-ok")      # Haptik: die Bestätigung rastet ein
                ui.label(text)
                if extra:
                    knopf(extra[0], lambda: self._extra(extra[1]), "primaer")
                if rueck and not fehler:
                    knopf("Rückgängig", self.rueckgaengig, icon="undo")
            ui.timer(dauer, self.toast_box.clear, once=True)

    # ---- Handlungen ----------------------------------------------------------------------

    async def aendern(self, aktion, *args) -> bool:
        """Änderung im Hintergrund speichern, neu laden, Hinweis mit Rückgängig. True = gespeichert."""
        self.body.classes(add="m-arbeitet")       # Haptik: oben läuft ein Balken, bis gespeichert ist (nur in den Layouts)
        try:
            return await self._aendern(aktion, *args)
        finally:
            self.body.classes(remove="m-arbeitet")

    async def aendern_leicht(self, aktion, *args) -> bool:
        """1.73: Kleine Änderung, die nur die aktuelle Seite betrifft (z. B. Reinigung abhaken): speichern, dann nur
        die Seitendaten neu – ohne das volle Laden (Zimmerplan, Cockpit, Zähler) über das Netz. Die anderen Seiten
        holen den neuen Stand beim nächsten vollen Laden."""
        self.body.classes(add="m-arbeitet")
        try:
            try:
                _recht_pruefen(aktion, *args)          # 1.75
                text = await run.io_bound(aktion, *args)
            except ValueError as exc:
                self.toast(str(exc), fehler=True)
                await self.laden()
                return False
            except Exception as exc:                  # noqa: BLE001
                log.exception("Speichern fehlgeschlagen")
                self.toast(f"Nicht gespeichert: {exc}", fehler=True)
                await self.laden()
                return False
            try:
                self.stempel = await run.io_bound(_stempel)         # eigene Änderung – kein volles Neuladen auslösen
                await run.io_bound(self._seite_laden)
            except Exception:                          # noqa: BLE001 – dann eben voll
                await self.laden(zeichnen=False)
            self.zeichnen()
            self.toast(text, rueck=not getattr(aktion, "ohne_rueckgaengig", False))
            return True
        finally:
            self.body.classes(remove="m-arbeitet")

    async def _aendern(self, aktion, *args) -> bool:
        try:
            _recht_pruefen(aktion, *args)              # 1.75: Rechte je Benutzer
            text = await run.io_bound(aktion, *args)
        except ValueError as exc:
            self.toast(str(exc), fehler=True)
            await self.laden()
            return False
        except Exception as exc:              # noqa: BLE001
            log.exception("Speichern fehlgeschlagen")
            self.toast(f"Nicht gespeichert: {exc}", fehler=True)
            await self.laden()
            return False
        await self.laden()
        self.toast(text, rueck=not getattr(aktion, "ohne_rueckgaengig", False))   # 1.36: z. B. Nachrichten
        return True

    async def _zimmer_gewaehlt(self, z: kern.Zeile, zimmer: str | None) -> None:
        if not zimmer or zimmer == z.gespeichert:
            return
        await self.aendern(kern.zuweisen, z.schluessel, zimmer)

    async def _alle_vorschlaege(self) -> None:
        await self.aendern(kern.vorschlaege_uebernehmen, self.kennung, "alle")

    @staticmethod
    def _hat_details(k: kern.Karte) -> bool:
        return k.id in ("unbewohnbar", "konflikte", "allergie", "strittig", "fm", "gleich", "rios") or bool(k.zweite) or bool(k.aktion and k.aktion.zeigen)

    async def _karte_details(self, k: kern.Karte) -> None:
        if k.id in ("unbewohnbar", "konflikte"):
            await self._faelle_panel(k.id == "unbewohnbar")
        elif k.id == "allergie":
            await self._allergie_panel()
        elif k.id == "strittig":
            await self._strittig_panel()
        elif k.id == "rios":                                    # 1.83
            from . import rios_abgleich_ui

            await rios_abgleich_ui.panel(self)
        elif k.id == "gleich":                                  # 1.67
            from . import gleiche_person_ui

            await gleiche_person_ui.panel(self)
        elif k.id == "fm":
            await self._fm_panel()
        elif k.zweite:
            await self._zeigen(k.zweite.zeigen)
        elif k.aktion and k.aktion.zeigen:
            await self._zeigen(k.aktion.zeigen)

    # ---- Postfach auf „Heute“: Fälle der gewählten Aufgabe rechts ---------------------------

    PF_LISTEN = ("unbewohnbar", "konflikte", "allergie", "strittig", "fm", "gleich")


    async def _karte_loesen(self, k: kern.Karte) -> None:
        if k.aktion.schluessel.startswith("ausweich:"):          # 0.91: ein Fall, ein Klick
            await self.aendern(kern.ausweich_uebernehmen, [k.aktion.schluessel.split(":", 1)[1]], self.heute)
            return
        if k.aktion.schluessel == "strittig":
            await self._strittig_panel()
            return
        if k.aktion.schluessel == "rios":                      # 1.83
            from . import rios_abgleich_ui

            await rios_abgleich_ui.panel(self)
            return
        if k.aktion.schluessel == "gleich":                    # 1.67
            from . import gleiche_person_ui

            await gleiche_person_ui.panel(self)
            return
        if k.aktion.schluessel == "fm":
            await self._fm_panel()
            return
        if k.aktion.schluessel == "konflikte":                  # erst prüfen, dann nur das Angehakte umplanen
            await self._faelle_panel(k.id == "unbewohnbar")
            return
        if k.aktion.zeigen:
            self.kennung = k.aktion.zeigen
        await self.aendern(kern.ausfuehren, k.aktion.schluessel, self.heute)

    async def _spaeter(self, k: kern.Karte) -> None:
        await run.io_bound(kern.spaeter_setzen, k.id, True, self.heute)
        await self.laden()
        self.toast(f"„{k.titel}“ bis morgen ausgeblendet", rueck=False)

    async def _zeigen(self, ziel: str) -> None:
        """Zweiter Knopf einer Karte: Anreise (ISO-Datum) oder „Seite/Ansicht“ aus ``kern.ZIELE``."""
        if ziel[:4].isdigit():
            await self.oeffnen("anreisen", ansicht="zuteilen", kennung=ziel, filter="alle")
            return
        seite, _, ansicht = ziel.partition("/")
        zustand = {"zl_schnell": {"maengel"}} if ziel == "zimmer/liste" else {"cl_tage": 1} if ziel == "anreisen/checkliste" \
            else {}
        await self.oeffnen(seite, ansicht=ansicht or None, **zustand)

    async def rueckgaengig(self) -> None:
        ok, text = await run.io_bound(kern.rueckgaengig)
        await self.laden()
        self.toast(text, rueck=False, fehler=not ok)

    async def _anreise_gewaehlt(self, e) -> None:
        if e.value and e.value != self.kennung:
            self.kennung = e.value
            await self.laden()

    async def _schritt(self, n: int) -> None:
        ks = [a.kennung for a in self.anreisen]
        if self.kennung in ks:
            i = ks.index(self.kennung) + n
            if 0 <= i < len(ks):
                self.kennung = ks[i]
                await self.laden()

    def _filtern(self, f: str) -> None:
        self.filter = f
        self.zeichnen()

    def center_umschalten(self, an: bool | None = None) -> None:
        if _nur_leitung() or _gesperrt():
            return
        self.panel_def = None
        self.center_offen = (not self.center_offen) if an is None else an
        self._center()

    async def _taste(self, e) -> None:
        if not e.action.keydown or _gesperrt():
            return
        if e.modifiers.ctrl and e.modifiers.shift and e.key.name.lower() == "f":   # 0.96: Bildschirmfoto
            from . import menueband_ui

            await menueband_ui.bildschirmfoto(self)
            return
        if _nur_leitung():                      # 5.0: keine Kürzel ins Tagesgeschäft
            return
        if (extra := getattr(self, "_extra_taste", None)) is not None and await extra(e):
            return
        if e.modifiers.ctrl and e.key.name.lower() == "z":
            await self.rueckgaengig()
        elif e.modifiers.ctrl and e.key.name.lower() == "k":
            await self.suchen()
        elif e.key.name == "F1" and e.modifiers.ctrl:                   # 0.74: wie Office
            await self.design_setzen(band_zu=not self.design.get("band_zu"))
        elif e.key.name == "F1":                                         # 0.68: Hilfe zur offenen Seite
            from . import hilfe_ui

            hilfe_ui.oeffnen(self)
        elif self._praesentation() and e.key.name in ("Escape", "ArrowLeft", "ArrowRight"):
            from . import seite_prognose

            if e.key.name == "Escape":
                seite_prognose.praes_beenden(self)
            else:
                seite_prognose.praes_schritt(self, 1 if e.key.name == "ArrowRight" else -1)
        elif (e.key.name.lower() == "p" and not e.modifiers.ctrl and self.panel_def is None and self.seite == "auswertung"
              and self.ansicht_von("auswertung", "lage") == "prognose" and self.daten and self.daten.get("pg")):
            from . import seite_prognose

            seite_prognose.praes_umschalten(self)
        elif (e.key.name in ("ArrowDown", "ArrowUp") and self.seite == "heute" and self.panel_def is None
              and not self.center_offen and getattr(self, "pf_schritt", None) and seite_heute.postfach_an(self)):
            self.pf_schritt(1 if e.key.name == "ArrowDown" else -1)
        elif e.key.name == "Escape" and self.frage.value:
            self.frage.close()                   # Esc in der Rückfrage = weiter bearbeiten
        elif e.key.name == "Escape" and self.center_offen:
            if self.panel_def is not None:
                self.panel_schliessen()
            else:
                self.center_umschalten(False)
        elif (self.panel_def is None and not e.modifiers.ctrl and not e.modifiers.alt and getattr(self, "tasten", None)
              and self.tasten[0]() and e.key.name.lower() in self.tasten[1]):
            # 0.58: Ein-Tasten-Kürzel der gerade offenen Ansicht (Postfach, Abtipp-Modus) – nie in Eingabefeldern
            import inspect

            erg = self.tasten[1][e.key.name.lower()]()
            if inspect.isawaitable(erg):
                await erg
        elif e.key.name.lower() == "a" and not e.modifiers.ctrl and self.panel_def is None:
            self.center_umschalten()


SORTIER_JS = r"""<script>
(() => {   // Tabellen sortieren: Klick auf eine Spaltenüberschrift → aufsteigend, nochmal → absteigend, nochmal → wie vorher.
  // Nur Darstellung (CSS „order“), die Zeilen bleiben im DOM, wo sie sind – das Neuzeichnen der Seite stört nicht.
  let zustand = {};
  try { zustand = JSON.parse(sessionStorage.getItem('mSort') || '{}'); } catch (e) { zustand = {}; }
  const merken = () => { try { sessionStorage.setItem('mSort', JSON.stringify(zustand)); } catch (e) {} };
  const sig = (kopf) => [...kopf.children].map(c => c.innerText.trim()).join('|');
  const schluessel = (t) => {
    t = (t || '').trim();
    if (!t || t === '–' || t === '—') return [2, ''];
    const ds = [...t.matchAll(/(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})?/g)].slice(0, 2).map(d => {
      const tg = +d[1], m = +d[2], h = new Date();
      let j = d[3] ? +d[3] : h.getFullYear();
      if (d[3] && j < 100) j += 2000;
      if (!d[3]) { const x = new Date(j, m - 1, tg); if (x - h < -182 * 864e5) j++; else if (x - h > 182 * 864e5) j--; }
      return j * 10000 + m * 100 + tg;
    });
    if (ds.length) return [0, ds[0] * 1e8 + (ds[1] || 0)];     // Zeitraum: erst Beginn, dann Ende
    const n = t.replace(/\s/g, '').replace(',', '.').replace(/[%€]$/, '');
    if (/^-?\d+(\.\d+)?$/.test(n)) return [0, parseFloat(n)];
    return [1, t];
  };
  const zellText = (el) => {   // ohne die Namen der Symbole (Material-Icons stehen als Text im Element)
    if (!el) return '';
    let t = el.innerText;
    el.querySelectorAll('.q-icon, .material-icons').forEach(ic => { const x = ic.innerText.trim(); if (x) t = t.replace(x, ''); });
    return t;
  };
  const vergleich = (a, b) => (typeof a[1] === 'number' && typeof b[1] === 'number') ? a[1] - b[1]
    : String(a[1]).localeCompare(String(b[1]), 'de', { numeric: true, sensitivity: 'base' });
  // Zeilen einer Tabelle = die Zeilen direkt unter ihrer Kopfzeile, bis etwas anderes kommt (mehrere Tabellen untereinander,
  // z. B. „Defekte Zimmer“ je Dringlichkeit, sortieren jede für sich)
  const zeilenVon = (kopf) => {
    const k = [...kopf.parentElement.children], erg = [];
    for (let j = k.indexOf(kopf) + 1; j < k.length && k[j].classList.contains('m-zeile'); j++) erg.push(k[j]);
    return erg;
  };
  const kopfMarken = (kopf, sp, ri, ok) => [...kopf.children].forEach((c, i) => {
    c.classList.toggle('m-sort-auf', ri === 1 && i === sp); c.classList.toggle('m-sort-ab', ri === -1 && i === sp);
    if (!c.innerText.trim()) return;
    if (ok) {   // per Tab erreichbar, Enter/Leertaste sortiert; Bildschirmleser hören Spalte und Richtung
      if (c.getAttribute('tabindex') !== '0') c.setAttribute('tabindex', '0');
      if (c.getAttribute('role') !== 'columnheader') c.setAttribute('role', 'columnheader');
      c.setAttribute('aria-sort', i === sp && ri ? (ri === 1 ? 'ascending' : 'descending') : 'none');
    } else { c.removeAttribute('tabindex'); c.removeAttribute('aria-sort'); }
  });
  const anwenden = (kopf, sp, ri) => {   // die Plätze dieser Tabelle neu verteilen – alles andere bleibt, wo es ist
    const k = [...kopf.parentElement.children], zeilen = zeilenVon(kopf), plaetze = zeilen.map(z => k.indexOf(z));
    const mit = zeilen.map((z, i) => ({ z, i, k: schluessel(zellText(z.children[sp])) }));
    mit.sort((a, b) => a.k[0] !== b.k[0] ? a.k[0] - b.k[0] : (vergleich(a.k, b.k) * ri || a.i - b.i));
    mit.forEach((x, r) => { x.z.style.order = plaetze[r]; });
  };
  const sortierbar = (kopf) => {
    const eltern = kopf.parentElement;
    if (!eltern || zeilenVon(kopf).length < 2) return false;
    const st = getComputedStyle(eltern);
    return st.display === 'block' || (st.display === 'flex' && st.flexDirection === 'column') || eltern.classList.contains('m-sortiert')
      || eltern.classList.contains('m-tab');
  };
  let geplant = false;
  const pruefen = () => {
    geplant = false;
    const eltern = new Map();
    document.querySelectorAll('.m-tkopf').forEach(kopf => {
      const ok = sortierbar(kopf), s = ok ? zustand[sig(kopf)] : null;
      kopf.classList.toggle('m-sortbar', ok);
      kopfMarken(kopf, s ? s[0] : -1, s ? s[1] : 0, ok);
      if (kopf.parentElement) {
        if (!eltern.has(kopf.parentElement)) eltern.set(kopf.parentElement, []);
        if (s) eltern.get(kopf.parentElement).push([kopf, s]);
      }
    });
    eltern.forEach((sortiert, el) => {
      if (!sortiert.length) {
        if (el.classList.contains('m-sortiert')) { el.classList.remove('m-sortiert'); [...el.children].forEach(c => c.style.order = ''); }
        return;
      }
      el.classList.add('m-sortiert');
      [...el.children].forEach((c, i) => { c.style.order = i; });   // Grundordnung = Reihenfolge im Dokument
      sortiert.forEach(([kopf, s]) => anwenden(kopf, s[0], s[1]));
    });
  };
  new MutationObserver(() => { if (!geplant) { geplant = true; requestAnimationFrame(pruefen); } })
    .observe(document.body, { childList: true, subtree: true, characterData: true });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const zelle = e.target.closest && e.target.closest('.m-tkopf.m-sortbar > div');
    if (zelle && zelle === e.target) { e.preventDefault(); zelle.click(); }
  });
  document.addEventListener('click', (e) => {
    const zelle = e.target.closest('.m-tkopf.m-sortbar > div');
    if (!zelle || !zelle.innerText.trim()) return;
    const kopf = zelle.parentElement, sp = [...kopf.children].indexOf(zelle), s = zustand[sig(kopf)];
    const ri = !s || s[0] !== sp ? 1 : s[1] === 1 ? -1 : 0;
    if (ri) zustand[sig(kopf)] = [sp, ri]; else delete zustand[sig(kopf)];
    merken();
    pruefen();
  });
  requestAnimationFrame(pruefen);
})();
</script>"""


@app.get("/druck/{name}")
def druckansicht(name: str):
    """Druckansicht aus dem Temp-Ordner (nur eigene .html-Dateien) – wenn kein Standardbrowser geöffnet werden kann."""
    import tempfile
    from pathlib import Path

    from fastapi.responses import FileResponse, PlainTextResponse

    pfad = Path(tempfile.gettempdir()) / Path(name).name
    if pfad.suffix != ".html" or not pfad.exists():
        return PlainTextResponse("Nicht gefunden", status_code=404)
    return FileResponse(pfad, media_type="text/html")


def _anmeldung_fehlt() -> bool:
    from . import benutzer_kern as bk

    try:
        return bk.aktuell() is None and bk.eingerichtet()
    except (OSError, ValueError):
        return True


async def _melde_takt() -> None:
    """Wie im Hauptprogramm: 20 Sekunden nach dem Start und dann alle 15 Minuten Fälliges als Windows-Meldung zeigen
    (Termine, offene Reinigung vor Anreise, Facility-Checks) – jede Meldung nur einmal, auch neben dem Hauptprogramm.
    Im selben Takt: das Tagesbriefing (Outlook-Termin oder Mail), sobald die eingestellte Uhrzeit erreicht ist."""
    import asyncio

    from . import briefing_kern, melder

    await asyncio.sleep(20)                    # erst wenn der Start fertig ist – nicht mit dem ersten Laden konkurrieren
    while True:
        if await run.io_bound(_anmeldung_fehlt):   # 5.2: vor der Anmeldung keine Meldungen (Namen, falscher Standort)
            await asyncio.sleep(20)
            continue
        try:
            if await run.io_bound(melder.an):
                for m in await run.io_bound(melder.sammeln):
                    melder.windows_zeigen(m.titel, m.text)
        except Exception:                      # noqa: BLE001 – der Takt läuft weiter
            log.exception("Meldungen konnten nicht geprüft werden")
        try:
            await run.io_bound(briefing_kern.pruefen)  # Tagesbriefing per Outlook, einmal am Tag ab der Uhrzeit
        except Exception:                      # noqa: BLE001
            log.exception("Tagesbriefing nicht gesendet")
        try:                                   # 4.16: Wasserhygiene + Grundreinigung des Standorts ablegen
            from . import internat_reinigung

            await run.io_bound(internat_reinigung.ablegen)
        except Exception:                      # noqa: BLE001
            log.exception("Internat-Reinigung")
        try:                                   # 4.26.2: Kostensätze aus dem Paket (nur leere Sätze, einmalig)
            from . import reinigungskosten_kern as rk_vorgabe

            await run.io_bound(rk_vorgabe.vorgabe_uebernehmen)
            from . import tarife_kern                  # 5.0: Preisliste aus dem Paket

            await run.io_bound(tarife_kern.vorgabe_uebernehmen)
        except Exception:                      # noqa: BLE001
            log.exception("Kostensätze-Vorgabe")
        try:                                   # 4.20: Tierzimmer-Unterlagen für alle in Tierzimmern
            from . import tierzimmer_kern

            await run.io_bound(tierzimmer_kern.abgleichen)
        except Exception:                      # noqa: BLE001
            log.exception("Tierzimmer-Unterlagen")
        try:                                   # 4.14: Archiv aufräumen (Aufbewahrungszeit abgelaufen)
            from . import meldungen_archiv

            await run.io_bound(meldungen_archiv.aufraeumen)
        except Exception:                      # noqa: BLE001
            log.exception("Archiv aufräumen")
        try:                                   # 4.13: KI-Meldungen – Regeln eintragen, auf dem Rechen-PC mit KI ergänzen
            from . import ki_feed

            await run.io_bound(ki_feed.takt)
        except Exception:                      # noqa: BLE001
            log.exception("KI-Meldungen")
        await asyncio.sleep(melder.TAKT_MINUTEN * 60)


app.on_startup(_melde_takt)


async def _qr_takt() -> None:
    from . import qr_ui

    await qr_ui.takt()


async def _zweitsicherung_takt() -> None:
    """4.29: einmal am Tag die zweite Sicherung – eigener Takt, damit eine lange Kopie nichts anderes aufhält."""
    import asyncio

    from . import zweitsicherung_kern as zs

    await asyncio.sleep(120)
    while True:
        try:
            if t := await run.io_bound(zs.pruefen):
                log.info("%s", t)
        except Exception as exc:                # noqa: BLE001 – steht im Stand und im Cockpit
            log.warning("%s", exc)
        await asyncio.sleep(600)


app.on_startup(_zweitsicherung_takt)
app.on_startup(_qr_takt)                       # 1.28: Meldungen per QR-Code einlesen und melden


_START = {"gefragt": False}                    # Standort einmal je Programmstart abfragen (nicht bei jedem Neuladen)


@ui.page("/")
async def startseite() -> None:
    from . import benutzer_kern as bk

    try:                                                 # 5.2: vor allem anderen – ohne Anmeldung ist nichts erlaubt
        if bk.aktuell() is None and await run.io_bound(bk.eingerichtet):
            bk.sperren()
    except ValueError:
        bk.sperren()
    erster = not _START["gefragt"]
    erlaubt = bk.erlaubte_standorte()                    # 1.33: nur die Standorte des angemeldeten Kontos
    if erster or standort_kern.aktiv().kurz not in erlaubt:
        g = standort_kern.gemerkt()
        await run.io_bound(standort_kern.waehlen, g if g in erlaubt else erlaubt[0], False)
    ui.page_title(f"INNternat – {standort_kern.aktiv().name}")
    from . import icon_kern

    if uri := await run.io_bound(icon_kern.data_uri):     # 1.51.1: eigenes Logo als Symbol (Fenster, Taskleiste)
        ui.add_head_html(f'<link rel="icon" type="image/png" href="{uri}"><link rel="shortcut icon" href="{uri}">'
                         "<script>document.querySelectorAll('link[rel~=\"icon\"]').forEach(l => "
                         "{ if (!l.href.startsWith('data:')) l.remove(); });</script>")   # NiceGUI-Standardsymbol weg
    a = Ansicht()                                        # 1.34: nur noch das Menüband (Leitstand entfällt)
    a.aufbauen()
    try:
        anmelden = bk.aktuell() is None and await run.io_bound(bk.eingerichtet)   # 1.33: Anmeldung
    except ValueError as exc:                            # Benutzerdatei beschädigt: nicht ohne Anmeldung weiter
        await ui.context.client.connected()
        with ui.dialog().props("persistent") as dlg, ui.element("div").classes("m-frage"):
            ui.label("Anmeldung nicht möglich").classes("m-titel")
            ui.label(str(exc)).classes("m-ptext")
        dlg.open()
        return
    if anmelden:
        from . import benutzer_ui

        await ui.context.client.connected()
        manuell = _START.get("manuell", False)
        if await benutzer_ui.anmelden(windows_erlaubt=not manuell) is None:
            return                                       # 5.2: diese Seite gibt es nicht mehr; die neue fragt selbst
        _START.pop("manuell", None)
        ui.navigate.reload()                             # mit Name, Standorten und Darstellung (1.37) des Kontos neu
        return
    if (k := bk.aktuell()) is not None and k.muss_aendern:   # 5.2: Neuladen umgeht das eigene Passwort nicht
        from . import benutzer_ui

        await ui.context.client.connected()
        if not await benutzer_ui.passwort_dialog(pflicht=True):
            return
    if erster:
        await ui.context.client.connected()
        _START["gefragt"] = True
        from . import netz_kern, seite_netz

        # 0.54: neuer (leerer) Datenordner im Netzwerk → zuerst die bisherigen Daten übernehmen
        if netz_kern.netzbetrieb() and not await run.io_bound(netz_kern.hat_daten, netz_kern.basis()):
            if await seite_netz.uebernahme_dialog(a, beim_start=True):
                seite_netz.neustart_hinweis()
                return
        kurz = await a.standort_fragen()
        if kurz != standort_kern.aktiv().kurz:
            await run.io_bound(standort_kern.waehlen, kurz)
            ui.navigate.reload()
            return
        await run.io_bound(standort_kern.merken, kurz)
    try:                                       # 1.75: eigene Startansicht (wenn erlaubt)
        # 1.78: ohne await – eine Pause hier ließ den Start abbrechen, wenn die Seite gerade neu lud (Standortwechsel)
        start = bk.startseite()
        seite_, _, ansicht_ = start.partition("/")
        if start != "heute" and seite_ in register.SEITEN and _seite_erlaubt(seite_):
            a.seite = seite_
            if ansicht_:
                a.ansicht[seite_] = ansicht_
    except Exception:                          # noqa: BLE001 – Startansicht ist Zusatz
        log.exception("Startansicht")
    from . import rechte_kern, seitenmenue, seitenmenue_ui

    if seitenmenue_ui.an(a) and not rechte_kern.nur_leitung() and seitenmenue.ort(a.seite, a.ansicht.get(a.seite))[1] is None \
            and (m := seitenmenue.menue()):    # 5.0: Dashboard nicht erlaubt (z. B. nur Gebäudereinigung) → erster eigener Punkt
        z = m[0].tabs[0].ansichten[0].ziel
        a.seite = z[1]
        if z[2]:
            a.ansicht[z[1]] = z[2]
    a.zeichnen()                               # sofort Rahmen zeigen („Lädt …“), dann Daten
    await ui.context.client.connected()
    try:
        a.weniger_bewegung = bool(await ui.run_javascript("matchMedia('(prefers-reduced-motion: reduce)').matches", timeout=3))
    except Exception:                          # noqa: BLE001 – ohne Antwort: Animation wie gewohnt
        pass
    from . import daten_kern, netz_kern

    if erster:                                 # 0.54: einmal am Tag sichern (genau ein PC, unter der Schreibsperre)
        try:
            for z in await run.io_bound(netz_kern.tagessicherung):
                log.info("Tagessicherung %s", z)
        except Exception:                      # noqa: BLE001 – Sicherung darf den Start nie verhindern
            log.exception("Tagessicherung")
    if _nur_leitung():                         # 5.0: nur die Kennzahlen – kein Einlesen, keine Tagesmeldungen
        await a.laden()
        return
    # neue Dateien in „UWT“/„Listen“ (wie das Hauptprogramm) – mit Bericht, was sich dadurch geändert hat
    eingelesen, aenderungen = await run.io_bound(daten_kern.ordner_importieren_bericht)
    await a.laden()
    await a._nachrichten_melden()              # 1.37: Stand merken – ab jetzt werden neue Nachrichten gemeldet
    if eingelesen:
        from .seite_daten import eingelesen_melden

        eingelesen_melden(a, eingelesen, aenderungen)
    if await run.io_bound(kern.automatisch_oeffnen, a.karten, a.heute) and a.seite != "heute":
        a.center_umschalten(True)              # einmal am Tag von selbst, wenn Dringendes neu ist (Heute zeigt sie schon)

from . import leistung_messung as _leistung_messung  # noqa: E402

_leistung_messung.installieren()                     # 1.72: Ladezeiten messen (Hilfe für langsame PCs/Netze)
