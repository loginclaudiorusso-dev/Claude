"""Brücke zwischen der neuen Oberfläche und der bestehenden Logik in ``belegung`` – ohne NiceGUI, damit testbar.

Gelesen und geschrieben wird ausschließlich über die Funktionen des Hauptprogramms (``zimmerplan``, ``vorgaenge``,
``reinigungsliste``, ``termine``, ``aenderungen``). Jede Änderung ist ein Schritt mit Schnappschuss, den
``rueckgaengig`` zurücknimmt – wie Strg+Z im Hauptprogramm.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
import re
from datetime import date, timedelta
from typing import Callable

from belegung import aenderungen, speicher
from belegung import reinigungsliste as rl
from belegung import termine as tm
from belegung import zimmerplan as zp

WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
FILTER = {"alle": "Alle", "handeln": "Handlungsbedarf", "maengel": "Mängel", "ohne": "Ohne Zimmer"}
ZUSTAND = "modern_ui.json"           # eigene Ablage der neuen Oberfläche (z. B. „Später“), getrennt von den alten Dateien


def kurz(zid: str) -> str:
    from .standort_kern import kurz as zkurz

    return zkurz(zid)


# ---------------------------------------------------------------------------------------
# Anreisen und Tabellenzeilen
# ---------------------------------------------------------------------------------------

@dataclass
class Anreise:
    kennung: str          # ISO-Datum
    tag: date
    titel: str
    personen: int
    zugeteilt: int

    @property
    def text(self) -> str:
        stand = "zugeteilt" if self.zugeteilt == self.personen else f"{self.zugeteilt}/{self.personen} zugeteilt"
        return f"{WT[self.tag.weekday()]} {self.tag:%d.%m.%Y} · {self.titel} · {stand}"


def anreisen(stand: zp.Planstand, heute: date, vergangene: bool = False) -> list[Anreise]:
    ab = heute - timedelta(days=365 if vergangene else 3)
    erg = [Anreise(k, tag, titel, len(bs), sum(1 for b in bs if stand.zugewiesen(b.schluessel)))
           for k, tag, titel, bs in stand.anreisen(ab)]
    return gruppen_anreisen(erg, ab)


def gruppen_anreisen(erg: list[Anreise], ab: date, gs=None) -> list[Anreise]:
    """4.22: Gästegruppen stehen an ihrem Anreisetag in den Anreisen – auch ohne Namen. Plätze ohne Namen zählen als
    zugeteilt (ihre Zimmer hält das Kontingent der Gruppe)."""
    try:
        from . import gruppen_kern as gg

        tage = gg.anreisetage(ab, gs)
    except Exception:                          # noqa: BLE001 – Zusatz, die Anreisen bleiben
        return erg
    je = {a.tag: a for a in erg}
    for tag, gruppen in tage.items():
        offen = sum(len(gg.offene_plaetze(g)) for g in gruppen)
        namen = ", ".join(f"Gästegruppe {g.name}" for g in gruppen)
        if tag in je:
            a = je[tag]
            a.personen += offen
            a.zugeteilt += offen
            if namen not in a.titel:
                a.titel = f"{a.titel}, {namen}" if a.titel else namen
        elif offen:
            je[tag] = Anreise(tag.isoformat(), tag, namen, offen, offen)
    return sorted(je.values(), key=lambda a: a.tag)


def erste_offene(liste: list[Anreise]) -> str | None:
    """Wie im Hauptprogramm: die nächste Anreise, die noch nicht vollständig zugeteilt ist."""
    offen = [a.kennung for a in liste if a.zugeteilt < a.personen]
    return (offen or [a.kennung for a in liste] or [None])[0]


@dataclass
class Option:
    zimmer: str           # Zimmer-ID
    text: str
    art: str = "frei"     # frei | vorschlag | aktuell | ausnahme


# Spalte „Gruppe“: kurz und in den Begriffen des Internatsdienstes
GRUPPE_KURZ = {"Reha": "Haupt", "RVT": "Vorb.", "RVL": "Vorb.", "ASS": "ASS", "EMR": "EMR", "UWT": "UWT", "Gast": "Gast",
               "Mieter": "Mieter"}


@dataclass
class Zeile:
    schluessel: str
    name: str
    zweite: str
    gruppe: str
    von: date
    bis: date
    gespeichert: str | None           # Zimmer-ID, die schon gespeichert ist
    status: str                       # ok | handeln | maengel | ohne
    stufe: str                        # ok | warn | krit  (Ampelpunkt)
    grund: str = ""
    vorschlag: str | None = None      # grüne Ausweich-/Vorschlags-Option (Zimmer-ID)
    optionen: list[Option] = field(default_factory=list)
    maengel: str = ""
    hinweise: list = field(default_factory=list)   # erkannte Hinweise aus der Bemerkung (hinweise_kern.Hinweis)
    bemerkung: str = ""

    @property
    def zeitraum(self) -> str:
        return f"{self.von:%d.%m.}–{self.bis:%d.%m.%y}"

    def filter(self, f: str, neu: dict | None = None) -> bool:
        if f == "alle":
            return True
        if f == "neu":
            return self.schluessel in (neu or {})
        if f == "maengel":
            return bool(self.maengel)
        return self.status == f


def _maengel_text() -> dict[str, str]:
    from belegung import maengel as mg

    try:
        return {zid: ", ".join(sorted({mg.NAMEN.get(m.art, m.art) for m in ms})) for zid, ms in mg.offen_je_zimmer().items()}
    except Exception:                      # noqa: BLE001 – ohne Mängelliste geht die Tabelle trotzdem
        return {}


def _bezeichnung(z: zp.Zimmer) -> str:
    return z.kurz + (" · DZ" if z.betten > 1 else "")


def zeilen_gemerkt(stand: zp.Planstand, kennung: str | None, heute: date | None = None) -> list[Zeile]:
    """2.8: wie ``zeilen`` – aber je Planstand nur einmal gerechnet (Cockpit-Meldungen und Wochenübersicht fragen
    dieselben Anreisetage ab; jede Zimmerwahl rechnet 30 Zimmer × alle Personen durch). Nur für lesende Anzeigen:
    nach jeder Änderung am Plan wird ein neuer Planstand geladen, der Zwischenspeicher gilt dann nicht mehr.
    3.3: am Planstand selbst gemerkt – der bisherige WeakKeyDictionary-Schlüssel ging nicht (Planstand ist als
    Datenklasse nicht hashbar), es wurde also jedes Mal neu gerechnet."""
    heute = heute or date.today()
    try:
        je = stand.__dict__.setdefault("_m_zeilen", {})
    except AttributeError:                     # Test-Attrappe ohne __dict__ – einfach rechnen
        return zeilen(stand, kennung, heute)
    k = (kennung, heute, _maengel_stempel())
    if k not in je:
        je[k] = zeilen(stand, kennung, heute)
    return je[k]


def _maengel_stempel():
    """Was die Zeilen außer dem Planstand lesen (Mängel, Einstellungen, „gleiche Person“, Allergie-Bestätigungen):
    ändert sich davon etwas, neu rechnen – der Planstand bleibt derselbe."""
    from belegung import maengel as mg
    from belegung import speicher

    from . import gleiche_person, hinweise_kern
    from .planstand_merken import stempel

    return stempel([speicher.pfad(n) for n in (mg.DATEI, speicher.EINSTELLUNGEN, gleiche_person.DATEI,
                                                hinweise_kern.BESTAETIGT)])


def zeilen(stand: zp.Planstand, kennung: str | None, heute: date | None = None) -> list[Zeile]:
    """Alle Personen einer Anreise mit gespeichertem Zimmer, Status und Vorschlag (Logik des Hauptprogramms)."""
    if not kennung:
        return []
    heute = heute or date.today()
    bedarf = sorted((b for b in stand.bedarf if b.von.isoformat() == kennung), key=lambda b: (b.anreise_kennung, b.name))
    if not bedarf:
        return []
    fest = {b.schluessel: z["zimmer"] for b in bedarf if (z := stand.zugewiesen(b.schluessel))}
    konflikte = {k.person: k.grund for k in zp.konflikte(stand.lage, heute)}
    maengel = _maengel_text()
    from . import hinweise_kern as hk

    zuteilungen = list(zp.vorschlagen(stand.lage, bedarf, fest))
    reserviert = strittige(stand)
    from belegung import maengel as mg

    fuer_allergiker_nicht = hk.meiden(mg.offen_je_zimmer())
    schnell = schnell_zimmer()
    vergeben = set(fest.values()) | {zt.zimmer.id for zt in zuteilungen if zt.zimmer}
    gleich = _gleich_je_person(stand, heute)
    erg = []
    for zt in zuteilungen:
        b = zt.bedarf
        gespeichert = fest.get(b.schluessel)
        neu = zt.zimmer.id if zt.zimmer else None
        hinweise = [h for h in hk.erkennen(b.bemerkung) if not (h.art == "vortag" and b.gruppe == "EMR")]  # EMR: Vortag ist Standard
        allergie = any(h.art == "allergie" for h in hinweise)
        if allergie and not gespeichert and (alt := hk.allergie_vorschlag(zt, vergeben, fuer_allergiker_nicht, stand.lage)) is not None:
            vergeben.discard(neu)
            vergeben.add(alt.id)
            neu = alt.id                      # Allergiker: freies, zulässiges Zimmer auf der Allergiker-Etage bevorzugen
        vorschlag, grund = None, ""
        hart = (konflikte.get(b.schluessel) or (f"unbewohnbar: {stand.lage.unbewohnbar[gespeichert]}"
                                                 if gespeichert in stand.lage.unbewohnbar else "")) if gespeichert else ""
        if gespeichert and not konflikte.get(b.schluessel) and _noch_zeit(gespeichert, b.von, heute, schnell):
            status, stufe = "handeln", "warn"              # Schloss/Schlüssel: FM bis zur Anreise, nicht umplanen
            grund = f"{stand.lage.unbewohnbar[gespeichert]} – FM-Auftrag, muss bis {b.von:%d.%m.} behoben sein"
        elif gespeichert and (hart or neu != gespeichert):
            status, stufe = "handeln", "krit"
            grund = hart or "Zimmer passt nicht mehr"
            vorschlag = neu if neu and neu != gespeichert else next(
                (z.id for z in zt.alternativen if z.id != gespeichert and z.id not in stand.lage.unbewohnbar), None)
        elif not gespeichert:
            status, stufe = "ohne", "krit"
            vorschlag = neu
            grund = "noch kein Zimmer" + (f" – {zt.grund}" if neu is None and zt.grund else "")
        elif warnungen := [w for w in zt.warnungen if not (allergie and hk.auf_allergie_etage(zt.zimmer)
                                                          and hk._etagenregel(w.removeprefix("Regel verletzt: "), zt.zimmer))]:
            status, stufe, grund = "handeln", "warn", "; ".join(warnungen)    # Allergiker: Etagen-Regeln gelten nicht
        else:
            status, stufe = "ok", "ok"
        zimmer_jetzt = gespeichert or vorschlag
        if allergie and zimmer_jetzt in fuer_allergiker_nicht:
            if gespeichert and not vorschlag and (alt := hk.allergie_vorschlag(zt, vergeben, fuer_allergiker_nicht, stand.lage)) is not None:
                vorschlag = alt.id
                vergeben.add(alt.id)
            text = "Allergiker – im Zimmer ist Schimmel, Ungeziefer, Geruch oder Schmutz gemeldet"
            grund = f"{grund}; {text}" if grund else text
            if status == "ok":
                status, stufe = "handeln", "krit"
        elif allergie and zimmer_jetzt and not hk.auf_allergie_etage(stand.lage.zimmer.get(zimmer_jetzt)):
            frei = any(hk.auf_allergie_etage(z) for z in zt.alternativen)
            if gespeichert and not vorschlag and (alt := hk.allergie_vorschlag(zt, vergeben, fuer_allergiker_nicht, stand.lage)) is not None:
                vorschlag = alt.id
                vergeben.add(alt.id)
            text = f"Allergiker – nicht auf der {hk.ALLERGIE_TEXT}" + ("" if frei else ", dort ist für diese Person kein Zimmer frei bzw. zulässig")
            grund = f"{grund}; {text}" if grund else text
            if status == "ok":
                status, stufe = "handeln", "warn"
        m = maengel.get(zimmer_jetzt or "", "")
        if status == "ok" and m:
            status, stufe = "maengel", "warn"
        opts: list[Option] = []
        gesehen: set[str] = set()

        def dazu(zid: str, art: str, text: str | None = None) -> None:
            if zid in gesehen or zid not in stand.lage.zimmer:  # noqa: B023 – im selben Durchlauf aufgerufen
                return
            gesehen.add(zid)  # noqa: B023 – im selben Durchlauf aufgerufen
            z = stand.lage.zimmer[zid]
            zusatz = {"vorschlag": " · passt", "aktuell": (" · " + grund) if status == "handeln" and stufe == "krit" else ""}  # noqa: B023 – im selben Durchlauf aufgerufen
            opts.append(Option(zid, text or (_bezeichnung(z) + zusatz.get(art, "")), art))  # noqa: B023 – im selben Durchlauf aufgerufen

        if vorschlag:
            dazu(vorschlag, "vorschlag")
        if gespeichert:
            dazu(gespeichert, "aktuell")
        for z in zt.alternativen:
            dazu(z.id, "frei")
        if allergie:
            for z in hk.allergie_zimmer(stand.lage, b, set(), fuer_allergiker_nicht)[:8]:
                dazu(z.id, "frei", f"{_bezeichnung(z)} · Allergiker-Etage")
        for z in zt.ausnahmen:
            dazu(z.id, "ausnahme", f"{_bezeichnung(z)} · {zp.ausnahme_grund(stand.lage, z, b)}")
        if reserviert:
            opts = [o for o in opts if not any(r.geplant == o.zimmer and r.person != b.schluessel and r.von <= b.bis
                                               and b.von <= r.bis for r in reserviert)]
            if vorschlag and vorschlag not in {o.zimmer for o in opts}:
                vorschlag = None
        if (eigen := next((r for r in reserviert if r.person == b.schluessel), None)) is not None:
            status, stufe = "handeln", "krit"
            grund = (f"Gebäudeplan: {kurz(eigen.gebucht)} · eigene Planung: {kurz(eigen.geplant)} – widerspricht sich, "
                     "bitte klären (Heute)")
        if (gv := gleich.get(b.schluessel)) is not None:          # 1.67: steht vermutlich schon im Gebäudeplan
            status, stufe = "handeln", "krit"
            grund = gleich_text(gv)
        zweite = b.massnahme.removeprefix("UWT ") if b.gruppe == "UWT" else b.massnahme
        erg.append(Zeile(b.schluessel, b.name, zweite, GRUPPE_KURZ.get(b.gruppe, b.gruppe), b.von, b.bis, gespeichert, status,
                         stufe, grund,
                         vorschlag, opts, m, hinweise, b.bemerkung))
    return erg


def _gleich_je_person(stand: zp.Planstand, heute: date) -> dict:
    """1.67: Person → erster Vorschlag „Ist das dieselbe Person?“ (Gebäudeplan-Eintrag mit ähnlichem Namen)."""
    from . import gleiche_person as gp

    try:
        erg = {}
        for v in gp.vorschlaege(stand, heute):
            erg.setdefault(v.person, v)
        return erg
    except Exception:                          # noqa: BLE001 – Zusatzprüfung, das Zuteilen bleibt
        return {}


def gleich_text(v) -> str:
    return (f"Steht vermutlich schon im Gebäudeplan: „{v.gp_name}“ in {kurz(v.zimmer)} ({v.gp_von:%d.%m.} – "
            f"{v.gp_bis:%d.%m.}) – erst klären: Anreisen → Abgleich → Gleiche Person?")


@dataclass
class Bereitschaft:
    """Sind die Zimmer einer Anreise bezugsfertig? ``punkte``: (art, Name, Text) – art = blocker | vorbereiten."""
    n: int
    bereit: int
    punkte: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def stufe(self) -> str:
        return "ok" if self.bereit == self.n else ("krit" if self.bereit < self.n / 2 else "warn")


def bereitschaft(stand: zp.Planstand, zs: list[Zeile], tag: date) -> Bereitschaft:
    """Je Person: Zimmer gespeichert, kein Konflikt, Reinigung vor genau dieser Anreise erledigt, Allergiker auf der
    Allergiker-Etage → bereit. Hilfsmittel, Begleitung und offene (nicht sperrende) Mängel sind „vorbereiten“."""
    from .seiten_kern import _reinigungen

    fertig = rl.erledigt()
    offen = {r.zimmer.id: r for r in _reinigungen(stand, tag - timedelta(days=28), tag)
             if r.naechste_anreise == tag and rl.schluessel(r) not in fertig}
    erg = Bereitschaft(len(zs), 0)
    for z in zs:
        blocker = []
        if not z.gespeichert:
            blocker.append("noch kein Zimmer")
        elif z.status == "handeln":
            blocker.append(z.grund)
        elif z.gespeichert in offen:
            r = offen[z.gespeichert]
            blocker.append(f"{kurz(z.gespeichert)}: {r.art} vom {r.tag:%d.%m.} noch nicht erledigt")
        erg.punkte += [("blocker", z.name, t) for t in blocker]
        if not blocker:
            erg.bereit += 1
        wo = f" ({kurz(z.gespeichert)})" if z.gespeichert else ""
        for h in z.hinweise:
            if h.art == "hilfsmittel":
                erg.punkte.append(("vorbereiten", z.name, f"{h.text} bereitstellen{wo}"))
            elif h.art == "begleitung":
                erg.punkte.append(("vorbereiten", z.name, f"Begleitung angekündigt{wo} – {z.bemerkung}"))
        if z.maengel and z.gespeichert and not blocker:
            erg.punkte.append(("vorbereiten", z.name, f"Mangel{wo}: {z.maengel}"))
    return erg


def zaehlen(zs: list[Zeile]) -> dict[str, int]:
    return {f: sum(1 for z in zs if z.filter(f)) for f in FILTER}


def kennzahlen(stand: zp.Planstand, tag: date) -> dict[str, int]:
    """Internatszimmer (ohne Gästezimmer) am Tag nach den Zimmerzuständen (0.70): frei | belegt (inkl. geplant) |
    nicht_nutzbar (gesperrt oder unbewohnbar). „gesperrt“ bleibt als gleichwertiger Name für ältere Aufrufer."""
    from .zimmer_kern import zustand

    erg = {"frei": 0, "belegt": 0, "nicht_nutzbar": 0}
    for z in stand.zimmer:
        if not z.aktiv or z.gaeste:
            continue
        zu = zustand(stand.lage.status_am(z.id, tag)[0], z.id in stand.lage.unbewohnbar)
        erg["belegt" if zu in ("belegt", "geplant") else zu] += 1
    erg["gesperrt"] = erg["nicht_nutzbar"]
    return erg


# ---------------------------------------------------------------------------------------
# Ändern – jeder Aufruf ist ein Schritt, den „Rückgängig“ zurücknimmt
# ---------------------------------------------------------------------------------------

VERLOREN = "Ein anderer PC hat inzwischen gespeichert – bitte neu laden und den Schritt wiederholen."


def _schritt(titel: str, aktion: Callable[[], object], dateien: list[str] | None = None) -> object:
    """Alles oder nichts: bei einem Fehler wird der Stand davor zurückgeschrieben und der Fehler weitergereicht."""
    from . import netz_kern

    namen = aenderungen._dateien() + [n for n in (dateien or []) if n not in aenderungen._dateien()]
    with netz_kern.sperre():                  # 0.54: nie zwei PCs gleichzeitig (Netzwerkordner)
        if netz_kern.sperre_verloren():
            raise netz_kern.Besetzt(VERLOREN)
        vorher = aenderungen.schnappschuss(namen)
        try:
            erg = aktion()
            if netz_kern.sperre_verloren():   # 1.26 Fencing: Sperre währenddessen an einen anderen PC verloren
                raise netz_kern.Besetzt(VERLOREN)
        except Exception:
            for name, inhalt in vorher.items():
                if aenderungen.schnappschuss([name])[name] != inhalt:
                    aenderungen._roh_schreiben(name, inhalt)
            raise
        if aenderungen.merken(titel, vorher) is not None:
            netz_kern.notieren(titel)
    return erg


# ---- Eigene Planung widerspricht dem Gebäudeplan („strittig“) ------------------------------------------
# Das Hauptprogramm lässt bei einem Widerspruch stillschweigend den Gebäudeplan gelten: steht die Person dort in einem
# anderen Zimmer, entfällt unsere Zuweisung – das geplante Zimmer erscheint FREI, obwohl Zuteilen und Suche es weiter
# zeigen. Ist der Gebäudeplan veraltet, droht eine Doppelbelegung. Deshalb: sichtbar machen, das Zimmer bis zur Klärung
# für niemand anderen anbieten und per Klick klären (Gebäudeplan stimmt / Planung stimmt).

@dataclass
class Strittig:
    person: str
    name: str
    geplant: str              # Zimmer-ID laut eigener Planung (gilt bisher NICHT)
    gebucht: str              # Zimmer-ID laut Gebäudeplan (gilt bisher)
    von: date
    bis: date


def strittige(stand: zp.Planstand) -> list[Strittig]:
    zw = {z["person"]: z for z in stand.zuweisungen}
    erg = []
    for a in getattr(stand.lage, "abgleich", []) or []:
        z = zw.get(a.person)
        if a.art != "anders" or z is None or z.get("vorrang") == "plan":
            continue
        erg.append(Strittig(a.person, zp.anzeige_name(a.name), a.geplant, a.gebucht,
                            date.fromisoformat(z["von"]), date.fromisoformat(z["bis"])))
    return sorted(erg, key=lambda s: (s.von, s.name))


def strittig_im_weg(stand: zp.Planstand, zimmer: str, von: date, bis: date, ausser: str = "") -> Strittig | None:
    """Ist ``zimmer`` im Zeitraum laut eigener Planung (strittig) für jemand anderen vorgesehen?"""
    return next((s for s in strittige(stand) if s.geplant == zimmer and s.person != ausser
                 and s.von <= bis and von <= s.bis), None)


def strittig_text(s: Strittig) -> str:
    return (f"{kurz(s.geplant)} ist laut eigener Planung für {s.name} ({s.von:%d.%m.} – {s.bis:%d.%m.%Y}) vorgesehen, "
            f"im Gebäudeplan steht {s.name} aber in {kurz(s.gebucht)} – bitte erst klären (Übersicht → „Planung widerspricht "
            "dem Gebäudeplan“).")


def unter_sperre(fn):
    """0.90: Lesen, Prüfen UND Speichern unter derselben Schreibsperre. Sonst prüft PC A auf einem Stand, den PC B
    gerade ändert (A wartet bis zu 15 s auf die Sperre und schreibt dann auf altem Stand → Doppelbelegung)."""
    import functools

    @functools.wraps(fn)
    def mit(*args, **kwargs):
        from . import netz_kern

        with netz_kern.sperre():
            return fn(*args, **kwargs)
    mit.unter_sperre = True
    return mit


@unter_sperre                                  # 1.26: Laden, Prüfen und Speichern unter einer Sperre
def strittig_klaeren(person: str, wahl: str) -> str:
    """``wahl``: „plan“ = Gebäudeplan stimmt (eigene Zuweisung auf dessen Zimmer setzen) | „planung“ = unsere Planung
    stimmt (gilt dann auch gegen den Gebäudeplan; das Zimmer im Gebäudeplan wird frei). Ein Rückgängig-Schritt."""
    stand = zp.laden()
    s = next((x for x in strittige(stand) if x.person == person), None)
    if s is None:
        raise ValueError("Das ist schon geklärt.")
    if wahl not in ("plan", "planung"):
        raise ValueError("Unbekannte Auswahl.")

    def aendern():
        alle = zp.zuweisungen_laden()
        for z in alle:
            if z["person"] == person:
                z["vorrang"] = wahl
                if wahl == "plan":
                    z["zimmer"] = s.gebucht
        speicher.schreiben(zp.ZUWEISUNGEN, {"zuweisungen": alle})
        from belegung import protokoll

        protokoll.eintragen([{"aktion": "gilt: " + ("Gebäudeplan" if wahl == "plan" else "eigene Planung"), "name": s.name,
                              "person": person, "alt": s.geplant if wahl == "plan" else s.gebucht,
                              "neu": s.gebucht if wahl == "plan" else s.geplant, "von": s.von.isoformat(),
                              "quelle": "Neue Oberfläche – Klären"}])
    _schritt(f"{s.name}: " + ("Gebäudeplan gilt" if wahl == "plan" else "Planung gilt"), aendern, [zp.ZUWEISUNGEN])
    if wahl == "plan":
        return f"{s.name}: Gebäudeplan gilt – {kurz(s.gebucht)}; {kurz(s.geplant)} ist frei"
    return (f"{s.name}: Planung gilt – {kurz(s.geplant)}; {kurz(s.gebucht)} ist frei. Bitte auch im Belegungssystem "
            "umbuchen.")


def _zuteilung(stand: zp.Planstand, schluessel: str, zimmer: str) -> zp.Zuteilung:
    b = next((x for x in stand.bedarf if x.schluessel == schluessel), None)
    if b is None:
        raise ValueError("Die Person ist nicht mehr in den Listen.")
    if (gv := _gleich_je_person(stand, date.today()).get(schluessel)) is not None:
        raise ValueError(gleich_text(gv) + " – sonst stünde die Person doppelt im Plan.")
    if (st_ := strittig_im_weg(stand, zimmer, b.von, b.bis, schluessel)) is not None:
        raise ValueError(strittig_text(st_))
    zeile = next((z for z in zeilen(stand, b.von.isoformat()) if z.schluessel == schluessel), None)
    if zeile is None or zimmer not in {o.zimmer for o in zeile.optionen}:
        raise ValueError(f"Zimmer {kurz(zimmer)} ist für {b.name} nicht (mehr) frei.")
    return zp.Zuteilung(b, stand.lage.zimmer[zimmer])




@unter_sperre
def zuweisen(schluessel: str, zimmer: str) -> str:
    """Ein Zimmer für eine Person speichern – nur Zimmer, die die Auswahl auch anbietet (frei bzw. Ausnahme)."""
    stand = zp.laden()
    zt = _zuteilung(stand, schluessel, zimmer)
    _schritt(f"{zt.bedarf.name} → {kurz(zimmer)}", lambda: zp.zuweisungen_speichern([zt], "Neue Oberfläche"))
    return f"{zt.bedarf.name} → {kurz(zimmer)}"


@unter_sperre
def vorschlaege_uebernehmen(kennung: str, nur: str = "ohne") -> str:
    """Alle grünen Vorschläge einer Anreise speichern. ``nur``: ohne | handeln | alle (ohne + Konflikte)."""
    stand = zp.laden()
    zs = [z for z in zeilen(stand, kennung) if z.vorschlag and (nur == "alle" or z.status == nur)]
    if not zs:
        raise ValueError("Keine Vorschläge offen.")
    zts = [_zuteilung(stand, z.schluessel, z.vorschlag) for z in zs]
    tag = date.fromisoformat(kennung)
    _schritt(f"Anreise {tag:%d.%m.}: {len(zts)} Vorschläge", lambda: zp.zuweisungen_speichern(zts, "Neue Oberfläche"))
    return f"Anreise {tag:%d.%m.}: {len(zts)} Zimmer zugewiesen"


# Tür/Schloss/Schlüssel defekt: Das Zimmer ist unbewohnbar (man kommt nicht hinein), das FM behebt es aber schnell.
# Deshalb wird nicht umgeplant, solange die Anreise noch mindestens SCHNELL_VORLAUF Tage entfernt ist – stattdessen
# geht ein FM-Auftrag mit Frist raus. Erst wenn es knapp wird, kommt der Fall wieder zum Umplanen.
SCHNELL_BEHEBBAR = {"tuer"}
SCHNELL_VORLAUF = 3


def schnell_zimmer() -> dict[str, list]:
    """Zimmer, die nur wegen schnell behebbarer Mängel unbewohnbar sind → diese Mängel."""
    from belegung import maengel as mg

    erg: dict[str, list] = {}
    for zid, ms in mg.offen_je_zimmer().items():
        sperren = [m for m in ms if m.unbewohnbar]
        if sperren and all(m.art in SCHNELL_BEHEBBAR for m in sperren):
            erg[zid] = sperren
    return erg


def _noch_zeit(zid: str, von: date, heute: date, schnell: dict) -> bool:
    return zid in schnell and von >= heute + timedelta(days=SCHNELL_VORLAUF)


def problemfaelle(stand: zp.Planstand, heute: date, schnell: dict | None = None) -> dict[str, str]:
    """Person → Grund: Planungen mit Konflikt (belegt/gesperrt) oder in einem inzwischen unbewohnbaren Zimmer
    (schnell behebbare Mängel erst, wenn die Anreise näher als ``SCHNELL_VORLAUF`` Tage ist)."""
    schnell = schnell_zimmer() if schnell is None else schnell
    erg = {k.person: k.grund for k in zp.konflikte(stand.lage, heute)}
    for z in stand.zuweisungen:
        if z["zimmer"] in stand.lage.unbewohnbar and z.get("bis", "") >= heute.isoformat() and z["person"] not in erg:
            if _noch_zeit(z["zimmer"], date.fromisoformat(z["von"]), heute, schnell):
                continue                              # FM-Auftrag statt Umplanen
            erg[z["person"]] = f"unbewohnbar: {stand.lage.unbewohnbar[z['zimmer']]}"
    return erg


@dataclass
class FmFall:
    zimmer: str
    maengel: str          # z. B. „Tür/Schloss/Schlüssel defekt“
    seit: date
    frist: date | None    # bis wann behoben sein muss (nächster Einzug; bewohnt = heute)
    wer: str              # wer dann einzieht bzw. wohnt (Name) oder ""
    arten: list[str] = field(default_factory=list)

    @property
    def knapp(self) -> bool:
        return self.frist is not None and self.frist <= date.today() + timedelta(days=SCHNELL_VORLAUF)


def fm_faelle(stand: zp.Planstand, heute: date) -> list[FmFall]:
    """Schnell behebbare Sperr-Mängel (Schloss/Schlüssel) mit Frist bis zum nächsten Einzug – dringendste zuerst."""
    erg = []
    for zid, ms in schnell_zimmer().items():
        naechste = sorted((b for b in stand.lage.belegungen.get(zid, []) if b.art in ("belegt", "geplant") and b.bis >= heute
                           and b.name != zp.PIVOT_NAME), key=lambda b: b.von)
        b = naechste[0] if naechste else None
        frist = (max(b.von, heute) if b else None)
        erg.append(FmFall(zid, "; ".join(dict.fromkeys(m.text for m in ms)), min(m.seit for m in ms), frist,
                          zp.anzeige_name(b.name) if b and b.name else "", [m.art for m in ms]))
    return sorted(erg, key=lambda f: (f.frist is None, f.frist or heute, f.zimmer))


def fm_text(faelle: list[FmFall]) -> str:
    """Auftrag ans FM (für Mail/Teams) – ohne Namen, mit Frist."""
    zeilen = ["Bitte schnellstmöglich beheben (Zimmer derzeit nicht nutzbar):", ""]
    for f in faelle:
        zeilen.append(f"- Zimmer {kurz(f.zimmer)}: {f.maengel} (seit {f.seit:%d.%m.})"
                      + (f" – benötigt ab {f.frist:%d.%m.%Y}" if f.frist else ""))
    return "\n".join(zeilen)


def fm_behoben(zimmer: list[str]) -> str:
    """Schloss/Schlüssel in den gewählten Zimmern als behoben markieren – ein Schritt, ein Rückgängig."""
    from belegung import maengel as mg

    schnell = schnell_zimmer()
    ziele = [(z, m.art) for z in zimmer for m in schnell.get(z, [])]
    if not ziele:
        raise ValueError("Nichts ausgewählt.")
    _schritt(f"{len(set(z for z, _ in ziele))} Zimmer: Schloss/Schlüssel behoben",
             lambda: [mg.setzen(z, art, False) for z, art in ziele], [mg.DATEI])
    return f"{len(set(z for z, _ in ziele))} Zimmer wieder nutzbar"


@dataclass
class ZimmerPruefung:
    zimmer: str | None        # Zimmer-ID, wenn erkannt
    art: str                  # passt | ausnahme | nein
    text: str
    gruende: list[str] = field(default_factory=list)   # wer/was im Zeitraum im Weg ist


def _zimmer_aus_text(stand: zp.Planstand, text: str) -> str | None:
    """„3.2 111“, „3.2-111“, „GS-3.2-111“, „2-104“ → Zimmer-ID."""
    from . import standort_kern

    if not standort_kern.ist_goslar():             # Bad Pyrmont „A 103“, Weser-Ems „A 202 R“ …
        return standort_kern.zimmer_aus_text([z.id for z in stand.zimmer], text)
    t = re.sub(r"\s+", " ", (text or "").strip().upper()).removeprefix("GS-").removeprefix("GS ")
    m = re.match(r"^(\d(?:\.\d)?)\s*[- /]?\s*([A-Z]?\d{2,4}[A-Z]?)$", t)
    if not m:
        return None
    kurz_ = f"{m.group(1)}-{m.group(2)}"
    return next((z.id for z in stand.zimmer if z.kurz.upper() == kurz_), None)


def _beispiel() -> str:
    from .standort_kern import aktiv

    return aktiv().beispiel


def zimmer_pruefen(stand: zp.Planstand, schluessel: str, eingabe: str) -> ZimmerPruefung:
    """Warum ist ein bestimmtes Zimmer für diese Person (nicht) wählbar? Mit allem, was im Zeitraum im Weg ist."""
    b = next((x for x in stand.bedarf if x.schluessel == schluessel), None)
    if b is None:
        return ZimmerPruefung(None, "nein", "Die Person steht nicht (mehr) in den Listen.")
    zid = _zimmer_aus_text(stand, eingabe)
    if zid is None:
        return ZimmerPruefung(None, "nein", f"Zimmer „{eingabe}“ nicht gefunden – bitte z. B. „{_beispiel()}“ eingeben.")
    lage, z, ohne = stand.lage, stand.lage.zimmer[zid], frozenset({schluessel})
    if (stand.zugewiesen(schluessel) or {}).get("zimmer") == zid:
        return ZimmerPruefung(zid, "nein", f"{z.kurz} ist schon für diese Person gespeichert.")
    if not z.aktiv:
        return ZimmerPruefung(zid, "nein", f"{z.kurz} gehört nicht (mehr) zum Internat (außer Betrieb).")
    if zid in lage.unbewohnbar:
        return ZimmerPruefung(zid, "nein", f"{z.kurz} ist unbewohnbar: {lage.unbewohnbar[zid]} – erst den Mangel beheben.")
    if (st_ := strittig_im_weg(stand, zid, b.von, b.bis, schluessel)) is not None:
        return ZimmerPruefung(zid, "nein", strittig_text(st_))
    if zp.nur_doppel(z, b.gruppe):
        return ZimmerPruefung(zid, "nein", f"{z.kurz} ist ein Doppelzimmer ({z.betten} Betten) – {zp.DOPPEL_GRUND}. "
                              "Das ist eine feste Regel des Hauptprogramms (auch nicht von Hand). Ist das Zimmer in "
                              "Wirklichkeit ein Einzelzimmer: unter Einstellungen → Zimmer-Stammdaten die Betten ändern.")
    puffer = timedelta(days=max(lage.puffer - 1, 0))
    im_weg = sorted((x for x in lage.belegungen.get(zid, []) if x.art in ("belegt", "geplant", "gesperrt")
                     and x.person != schluessel and x.von <= b.bis + puffer and b.von <= x.bis + puffer), key=lambda x: x.von)
    gruende = [f"{(zp.anzeige_name(x.name) if x.name else x.grund or 'gesperrt')} · {x.von:%d.%m.%Y} – {x.bis:%d.%m.%Y} · "
               + {"belegt": "laut Gebäudeplan", "geplant": "im Programm geplant", "gesperrt": "gesperrt"}[x.art]
               for x in im_weg]
    if lage.freie_betten(zid, b.von, b.bis, ohne) <= 0:
        extra = f" (mit {lage.puffer} Tag{'en' if lage.puffer != 1 else ''} Abstand für die Reinigung)" if lage.puffer else ""
        return ZimmerPruefung(zid, "nein", f"{z.kurz} ist vom {b.von:%d.%m.} bis {b.bis:%d.%m.%Y}{extra} belegt oder gesperrt.",
                              gruende)
    grund = zp.passt(lage, z, b, ohne)
    if grund and lage.mitbewohner(zid, b.von, b.bis, ohne):
        return ZimmerPruefung(zid, "nein", f"In {z.kurz} wohnt im Zeitraum schon jemand – dorthin geht es nicht ({grund}).",
                              gruende)
    if grund:
        return ZimmerPruefung(zid, "ausnahme", f"{z.kurz} ist frei, verletzt aber eine Regel: {grund}. "
                              "Von Hand trotzdem möglich.", gruende)
    return ZimmerPruefung(zid, "passt", f"{z.kurz} ist frei und passt.", gruende)


@dataclass
class Fall:
    """Eine Planung mit Konflikt bzw. in einem unbewohnbaren Zimmer – zum Prüfen vor dem Umplanen."""
    schluessel: str
    name: str
    zimmer: str               # Zimmer-ID der Planung
    grund: str
    von: date
    bis: date
    wohnt: bool               # schon eingezogen → kein Ausweichzimmer hier, sondern Umzug (Zimmerkarte)
    vorschlag: str | None     # freies Ausweichzimmer (Zimmer-ID) oder None


def faelle(stand: zp.Planstand, heute: date, nur_unbewohnbar: bool = False) -> list[Fall]:
    """Alle Problemfälle mit Ausweichvorschlag – ändert nichts (Entscheidung im Panel „Prüfen und zuweisen“)."""
    pf = {p: g for p, g in problemfaelle(stand, heute).items() if not nur_unbewohnbar or g.startswith("unbewohnbar")}
    bedarf = {b.schluessel: b for b in stand.bedarf if b.schluessel in pf}
    kandidaten: dict[str, list[str]] = {}            # je Person: Vorschlag, dann die übrigen freien Zimmer
    for tag in sorted({b.von.isoformat() for b in bedarf.values()}):
        for z in zeilen(stand, tag, heute):
            if z.schluessel in pf:
                liste = ([z.vorschlag] if z.vorschlag else []) + [o.zimmer for o in z.optionen if o.art == "frei"]
                kandidaten[z.schluessel] = [x for i, x in enumerate(liste) if x and x != z.gespeichert
                                            and x not in stand.lage.unbewohnbar and x not in liste[:i]]
    namen = {z["person"]: z for z in stand.zuweisungen}
    erg = []
    for p, grund in pf.items():
        b, zw = bedarf.get(p), namen.get(p, {})
        if b is None and not zw:
            continue
        von = b.von if b else date.fromisoformat(zw.get("von", heute.isoformat()))
        bis = b.bis if b else date.fromisoformat(zw.get("bis", heute.isoformat()))
        zimmer = (stand.zugewiesen(p) or {}).get("zimmer", "") or zw.get("zimmer", "")
        erg.append(Fall(p, zp.anzeige_name(b.name if b else zw.get("name", "")), zimmer,
                        grund.split(": ", 1)[-1] if grund.startswith("unbewohnbar") else grund, von, bis, von < heute,
                        None))
    erg.sort(key=lambda f: (f.wohnt, f.von, f.zimmer))
    # gemeinsam verteilen: kein Ausweichzimmer zweimal für überlappende Zeiträume (jeder Fall einzeln hätte oft dasselbe)
    vergeben: list[tuple[str, date, date]] = []
    for f in erg:
        if f.wohnt:
            continue
        f.vorschlag = next((x for x in kandidaten.get(f.schluessel, [])
                            if not any(x == z and f.von <= b and v <= f.bis for z, v, b in vergeben)), None)
        if f.vorschlag:
            vergeben.append((f.vorschlag, f.von, f.bis))
    return erg


@unter_sperre
def ausweich_uebernehmen(personen: list[str], heute: date | None = None) -> str:
    """Nur die ausgewählten Planungen bekommen ihr Ausweichzimmer – ein Schritt, ein Rückgängig."""
    heute = heute or date.today()
    stand = zp.laden()
    gewaehlt = {f.schluessel: f for f in faelle(stand, heute) if f.schluessel in set(personen) and f.vorschlag}
    if not gewaehlt:
        raise ValueError("Nichts ausgewählt, das ein freies Ausweichzimmer hat.")
    zts = [_zuteilung(stand, p, f.vorschlag) for p, f in gewaehlt.items()]
    _schritt(f"{len(zts)} Ausweichzimmer", lambda: zp.zuweisungen_speichern(zts, "Neue Oberfläche"))
    rest = len(set(personen)) - len(zts)
    return f"{len(zts)} Ausweichzimmer zugewiesen" + (f", {rest} ohne freies Zimmer" if rest else "")


def konflikte_loesen(heute: date | None = None) -> str:
    """Jede Planung mit Konflikt bekommt ihr (gemeinsam verteiltes) Ausweichzimmer – Bewohner und Fälle ohne freies
    Zimmer bleiben. In der Oberfläche läuft das über „Prüfen und zuweisen“ (nur das Angehakte)."""
    heute = heute or date.today()
    fs = [f.schluessel for f in faelle(zp.laden(), heute) if f.vorschlag]
    if not fs:
        raise ValueError("Für die Konflikte gibt es gerade kein freies Ausweichzimmer – bitte im Hauptprogramm lösen.")
    return ausweich_uebernehmen(fs, heute)


@unter_sperre                                  # 1.26: Laden, Prüfen und Speichern unter einer Sperre
def reinigung_erledigt(dringend: bool, heute: date | None = None) -> str:
    from belegung import cockpit

    heute = heute or date.today()
    kon, offen = cockpit.reinigung_heute(zp.laden(), heute)
    rs = kon if dringend else offen
    if not rs:
        raise ValueError("Keine offenen Reinigungen.")
    _schritt(f"{len(rs)} Reinigungen erledigt", lambda: [rl.erledigt_setzen(r) for r in rs], [rl.DATEI])
    return f"{len(rs)} Zimmer als gereinigt markiert"


def reinigungen_offen(dringend: bool, heute: date | None = None) -> list:
    """Offene Reinigungen von heute (``dringend``: vor einem Einzug heute/morgen) – für das Postfach."""
    from belegung import cockpit

    heute = heute or date.today()
    kon, offen = cockpit.reinigung_heute(zp.laden(), heute)
    return kon if dringend else offen


def reinigung_einzeln(zimmer: str, dringend: bool, heute: date | None = None) -> str:
    rs = [r for r in reinigungen_offen(dringend, heute) if r.zimmer.id == zimmer]
    if not rs:
        raise ValueError("Diese Reinigung ist schon erledigt.")
    _schritt(f"{kurz(zimmer)} gereinigt", lambda: [rl.erledigt_setzen(r) for r in rs], [rl.DATEI])
    return f"{kurz(zimmer)} als gereinigt markiert"


def termin_erledigt(tid: str) -> str:
    from belegung import anreiseliste

    t = next((x for x in tm.alle() if x.id == tid), None)
    if t is None:
        raise ValueError("Den Termin gibt es nicht mehr.")
    _schritt(f"Erledigt: {t.titel}", lambda: tm.erledigt_setzen(t), [tm.DATEI, anreiseliste.DATEI])
    return f"Erledigt: {t.titel}"


def rueckgaengig() -> tuple[bool, str]:
    from . import netz_kern, regeln_kern

    with netz_kern.sperre():
        erg = aenderungen.rueckgaengig("Neue Oberfläche")
        if erg[0]:
            netz_kern.notieren(f"Rückgängig: {erg[1]}")

    regeln_kern.neu_lesen()                   # z. B. Haus-6-Aufteilung zurückgeschaltet
    return erg


# ---------------------------------------------------------------------------------------
# Aufgaben-Center: Karten mit 1-Klick-Lösung
# ---------------------------------------------------------------------------------------

@dataclass
class Aktion:
    schluessel: str       # z. B. „vorschlaege:2026-10-26“, „konflikte“, „reinigung:dringend“, „termin:<id>“
    text: str
    zeigen: str = ""      # Anreise, die die Tabelle danach zeigen soll


@dataclass
class Karte:
    id: str
    stufe: str            # dringend | bald | info
    titel: str
    detail: str
    aktion: Aktion | None = None
    zweite: Aktion | None = None
    hinweis: str = ""     # wenn es hier keine 1-Klick-Lösung gibt
    fall: object = None   # 0.91: genau ein Konfliktfall mit Ausweichzimmer → Knopf „6-301 zuweisen“, Detail als Vergleich
    zimmer: list = field(default_factory=list)   # 1.63: An-/Abreise-Termin → [(Name, Zimmer-Kurz, Zimmer-ID)]


HAUPTPROGRAMM = "Im Hauptprogramm erledigen"
# Vorgang-Ziel → Seite der neuen Oberfläche („Seite/Ansicht“), für den zweiten Knopf einer Karte
ZIELE = {"konflikte": "anreisen", "eintragen": "anreisen/eintragen", "reinigung": "reinigung", "abreisen": "anreisen/abreisen",
         "facility": "reinigung/facility", "maengel": "zimmer/liste", "engpaesse": "auswertung/zimmer", "gebaeudeplan": "daten",
         "termin": "termine", "posteingang": "assistenz", "mail": "assistenz", "mieterende": "mieter", "umzug": "zimmer"}


def _karte(v, stand: zp.Planstand | None) -> Karte:
    k = Karte(v.id, v.stufe, v.titel, v.detail)
    art = v.id.split(":")[0]
    if art == "anreise" and stand is not None:
        kennung = v.id.split(":", 1)[1]
        alle = zeilen_gemerkt(stand, kennung)          # 2.8: mit der Wochenübersicht geteilt
        try:
            b = bereitschaft(stand, alle, date.fromisoformat(kennung))
            k.detail += f" · {b.bereit} von {b.n} Zimmern bezugsfertig"
        except Exception:                      # noqa: BLE001 – Zusatzinfo, die Karte bleibt
            pass
        zs = [z for z in alle if z.status == "ohne"]
        mit = sum(1 for z in zs if z.vorschlag)
        if mit:
            k.aktion = Aktion(f"vorschlaege:{kennung}", f"{mit} Vorschläge übernehmen", kennung)
        k.zweite = Aktion(f"zeigen:{kennung}", "Anzeigen", kennung)
    elif art == "konflikte":
        k.aktion = Aktion("konflikte", "Prüfen und zuweisen")
        if stand is not None:                 # 0.91: ein einzelner Fall → ein Klick statt „anhaken, auswählen, übernehmen“
            try:
                fs = faelle(stand, date.today())
            except Exception:                  # noqa: BLE001 – dann bleibt die Prüfliste
                fs = []
            if len(fs) == 1 and fs[0].vorschlag and not fs[0].wohnt:
                k.fall = fs[0]
                k.aktion = Aktion(f"ausweich:{fs[0].schluessel}", f"{kurz(fs[0].vorschlag)} zuweisen")
    elif v.id == "reinigung_dringend":
        k.aktion = Aktion("reinigung:dringend", "Alle als gereinigt markieren")
    elif v.id == "reinigung":
        k.aktion = Aktion("reinigung:heute", "Alle als gereinigt markieren")
    elif v.erledigen:
        k.aktion = Aktion(f"termin:{v.erledigen}", "Erledigt")
    if k.zweite is None:
        ziel = ZIELE.get(v.ziel.split(":")[0])
        if ziel:
            k.zweite = Aktion(f"zeigen:{v.ziel}", v.aktion.rstrip(" …") if k.aktion is None else "Ansehen", ziel)
    if k.aktion is None and k.zweite is None:
        k.hinweis = f"{HAUPTPROGRAMM}: {v.aktion.rstrip(' …')}"
    return k


def karten(stand: zp.Planstand | None, heute: date | None = None, vorgaenge_: list | None = None) -> list[Karte]:
    """Offene Vorgänge (wie „Heute“ im Hauptprogramm) als Karten – ohne die heute auf „Später“ gesetzten."""
    from belegung import vorgaenge

    heute = heute or date.today()
    if vorgaenge_ is None:
        try:
            termine = tm.alle()
        except Exception:                  # noqa: BLE001 – Termine sind optional
            termine = []
        try:
            from belegung import gebaeudeplan

            neuer_plan = gebaeudeplan.neuer_plan_da()
        except Exception:                  # noqa: BLE001 – Ordner fehlt o. Ä.
            neuer_plan = False
        vorgaenge_ = vorgaenge.sammeln(stand, heute, termine, neuer_plan=neuer_plan)
    weg = spaeter(heute)
    erg = [_karte(v, stand) for v in vorgaenge_ if v.id not in weg]
    if stand is not None and not any(k.id == "konflikte" for k in erg):
        # Planungen in inzwischen unbewohnbaren Zimmern meldet „Heute“ nicht – hier schon, mit 1-Klick-Lösung
        unb = {p: g for p, g in problemfaelle(stand, heute).items() if g.startswith("unbewohnbar")}
        if unb and "unbewohnbar" not in weg:
            namen = {z["person"]: z.get("name", "") for z in stand.zuweisungen}
            erg.insert(0, Karte("unbewohnbar", "dringend",
                                f"{len(unb)} Planung{'en' if len(unb) > 1 else ''} in unbewohnbarem Zimmer",
                                "; ".join(f"{namen.get(p, '')} ({g.split(': ', 1)[1]})" for p, g in list(unb.items())[:2])
                                + (" …" if len(unb) > 2 else ""), Aktion("konflikte", "Prüfen und zuweisen")))
    if stand is not None and "fm" not in weg and (fms := fm_faelle(stand, heute)):
        knapp = [f for f in fms if f.knapp]
        erg.insert(0 if knapp else len([x for x in erg if x.stufe == "dringend"]),
                   Karte("fm", "dringend" if knapp else "bald",
                         f"{len(fms)} Zimmer nicht nutzbar (Schloss/Schlüssel) – FM-Auftrag",
                         ", ".join(f"{kurz(f.zimmer)}" + (f" bis {f.frist:%d.%m.}" if f.frist else "") for f in fms[:4])
                         + (" …" if len(fms) > 4 else "") + " – wird nicht umgeplant, solange die Anreise noch "
                         f"{SCHNELL_VORLAUF} Tage oder mehr entfernt ist",
                         Aktion("fm", "FM-Auftrag …"), Aktion("fm_liste", "Defekte Zimmer", "zimmer/maengel")))
    if stand is not None and "strittig" not in weg and (sts := strittige(stand)):
        erg.insert(0, Karte("strittig", "dringend",
                            f"{len(sts)} Planung{'en widersprechen' if len(sts) > 1 else ' widerspricht'} dem Gebäudeplan",
                            "; ".join(f"{x.name}: Planung {kurz(x.geplant)}, Gebäudeplan {kurz(x.gebucht)}" for x in sts[:2])
                            + (" …" if len(sts) > 2 else "") + " – bis zur Klärung wird das geplante Zimmer niemandem angeboten",
                            Aktion("strittig", "Klären")))
    if stand is not None and "rios" not in weg:                                  # 1.83: RIOS-Abgleich
        from . import rios_abgleich_kern as rak

        if rios := rak.offen(stand, heute):
            erg.insert(0, Karte("rios", "dringend",
                                f"{len(rios)} Person{'en' if len(rios) > 1 else ''} in RIOS in anderem Zimmer als in INNternat",
                                "; ".join(x.text(kurz) for x in rios[:2]) + (" …" if len(rios) > 2 else "")
                                + " – bitte klären, sonst stimmen Schlüssel, Reinigung und Notfallliste nicht",
                                Aktion("rios", "Klären")))
    if stand is not None and "gleich" not in weg and (gvs := _gleich_liste(stand, heute)):   # 1.67
        erg.insert(len([x for x in erg if x.stufe == "dringend"]) if all(v.von > heute + timedelta(days=2) for v in gvs)
                   else 0,
                   Karte("gleich", "bald" if all(v.von > heute + timedelta(days=2) for v in gvs) else "dringend",
                         f"{len({v.person for v in gvs})} Anreise{'n' if len({v.person for v in gvs}) > 1 else ''} "
                         "vermutlich schon im Gebäudeplan – gleiche Person?",
                         "; ".join(f"{v.name} ↔ {v.gp_name} ({kurz(v.zimmer)})" for v in gvs[:2])
                         + (" …" if len(gvs) > 2 else "") + " – bitte bestätigen, sonst steht die Person doppelt im Plan",
                         Aktion("gleich", "Prüfen")))
    if stand is not None and "mieter_plan" not in weg and (k := mieter_plan_karte(stand, heute)) is not None:
        erg.insert(len([x for x in erg if x.stufe == "dringend"]), k)
    if "mieter_check" not in weg and (k := mieter_check_karte(heute)) is not None:     # 1.74
        erg.append(k)
    if stand is not None and "feiertag" not in weg and (k := feiertag_karte(stand, heute)) is not None:   # 1.75
        erg.append(k)
    for k in checkliste_karten(stand, heute) if stand is not None else []:                    # 2.5; 2.6 Gäste dringend
        if k.id not in weg:
            erg.insert(0 if k.stufe == "dringend" else len([x for x in erg if x.stufe == "dringend"]), k)
    if "mieter_auto" not in weg and (k := mieter_auto_karte(heute)) is not None:
        erg.insert(len([x for x in erg if x.stufe == "dringend"]), k)
    if "qr" not in weg and (k := qr_karte(heute)) is not None:          # 1.28: Meldungen per QR-Code
        erg.insert(len([x for x in erg if x.stufe == "dringend"]) if k.stufe == "dringend" else len(erg), k)
    if stand is not None and "allergie" not in weg:
        k = allergie_karte(stand, heute)
        if k is not None:
            erg.insert(0 if k.stufe == "dringend" else len([x for x in erg if x.stufe == "dringend"]), k)
    if "tierzimmer" not in weg and (k := tierzimmer_karte(heute)) is not None:   # 4.20: Rücklauf Tierzimmer
        erg.insert(0 if k.stufe == "dringend" else len([x for x in erg if x.stufe == "dringend"]), k)
    for k in routinen_karten(stand, heute):                       # 4.7: wiederkehrende Erinnerungen
        if k.id not in weg:
            erg.insert(0 if k.stufe == "dringend" else len([x for x in erg if x.stufe == "dringend"]), k)
    if "zweitsicherung" not in weg and (k := zweitsicherung_karte()) is not None:               # 4.29
        erg.insert(0, k)
    termin_zimmer_setzen(erg, stand)
    return erg


def zweitsicherung_karte() -> Karte | None:
    """4.29: Die zweite Sicherung bleibt aus oder ist auffällig klein – nur für Administratoren."""
    from datetime import datetime

    from . import benutzer_kern
    from . import zweitsicherung_kern as zs

    text = zs.problem(zs.laden(), datetime.now()) if benutzer_kern.ist_admin() else ""
    return Karte("zweitsicherung", "dringend", "Zweite Sicherung prüfen", text, None,
                 Aktion("zeigen:einstellungen/sicherung", "Sicherung öffnen", "einstellungen/sicherung")) if text else None


def tierzimmer_karte(heute: date) -> Karte | None:
    """4.20: Tierzimmer-Bewohner, deren unterschriebene Unterlagen noch fehlen."""
    from . import tierzimmer_kern as tk

    try:
        offen = tk.offen(heute)
    except Exception:                          # noqa: BLE001 – Zusatz
        return None
    if not offen:
        return None
    stufe, titel, detail = tk.karte_text(offen)
    return Karte("tierzimmer", stufe, titel, detail)


def routinen_karten(stand: zp.Planstand | None, heute: date) -> list[Karte]:
    """4.7: Fällige Routinen (z. B. FM-Liste montags) – mit „Erledigt“ und Knopf zur passenden Seite."""
    from datetime import datetime, time

    from . import routinen_kern as rk

    jetzt = datetime.now() if heute == date.today() else datetime.combine(heute, time(23, 59))

    def abreisen(tag: date) -> int:
        from . import abreise_kern

        von, bis = rk.abreise_tage(tag)
        return len(abreise_kern.abreisen(stand, von, bis)) if stand is not None else -1
    try:
        fs = rk.faellige(jetzt, abreisen=abreisen)
    except Exception:                          # noqa: BLE001 – Zusatz
        logging.getLogger(__name__).exception("Routinen")
        return []
    return [Karte(f"routine:{f.routine.id}", "dringend" if f.ueberfaellig else "bald",
                  f.routine.titel + (" (überfällig)" if f.ueberfaellig else ""),
                  f"{f.text} · fällig seit {f.termin:%d.%m. %H:%M}".lstrip(" ·"),
                  Aktion(f"routine:{f.routine.id}", "Erledigt"),
                  Aktion(f"zeigen:{f.routine.ziel}", rk.ZIELE.get(f.routine.ziel, "Öffnen"), f.routine.ziel)
                  if f.routine.ziel else None) for f in fs]


def _gleich_liste(stand: zp.Planstand, heute: date) -> list:
    from . import gleiche_person as gp

    try:
        return gp.vorschlaege(stand, heute)
    except Exception:                          # noqa: BLE001 – Zusatz
        return []


def termin_zimmer_setzen(karten_: list, stand: zp.Planstand | None) -> None:
    """1.63: An- und Abreise-Termine bekommen ihre Zimmer (für Tooltip, Zeile und Menü im Cockpit)."""
    ts = [k for k in karten_ if k.id.startswith("termin:")]
    if not ts or stand is None:
        return
    try:
        from belegung import anreiseliste

        from . import termin_zimmer as tz

        personen, _ = anreiseliste.laden()
        for k in ts:
            k.zimmer = tz.zeilen(k.id, personen, stand.lage, kurz)
    except Exception:                          # noqa: BLE001 – Zusatzinfo, die Karte bleibt
        pass


def mieter_plan_karte(stand: zp.Planstand, heute: date) -> Karte | None:
    """1.48: Der Gebäudeplan führt Mieter in einem anderen Zimmer als im Vertrag – es gilt der Vertrag."""
    from belegung import mieter as mt

    from . import mietbindung as mb

    try:
        ab = mb.abweichungen(stand.plan, mt.laden(), heute)
    except Exception:                          # noqa: BLE001 – Zusatz
        return None
    if not ab:
        return None
    return Karte("mieter_plan", "bald",
                 f"{len(ab)} Mieter{'n' if len(ab) == 1 else ''} im Gebäudeplan in anderem Zimmer als im Mietvertrag",
                 "; ".join(f"{x.name}: Vertrag {kurz(x.vertrag)}, Gebäudeplan {kurz(x.gebaeudeplan)}" for x in ab[:3])
                 + (" …" if len(ab) > 3 else "") + " – im Programm gilt der Mietvertrag; bitte den Gebäudeplan korrigieren",
                 zweite=Aktion("mieter_plan", "Mieter ansehen", "mieter"))


def checkliste_karten(stand: zp.Planstand, heute: date) -> list[Karte]:
    """2.5/2.6: Anreise-Checkliste. Gäste: Zimmerabnahme offen → eigene Meldung, immer dringend (Vortag und Anreisetag).
    Übrige Pflichtpunkte (Stammblätter vorn) → eine Meldung „bald“ – nicht ganz so dringend."""
    from . import anreise_checkliste as ac

    try:
        heute_, morgen = ac.faellig(ac.aus_stand(stand, heute, tage=1), heute)
    except Exception:                          # noqa: BLE001 – Zusatz
        return []
    oeffnen = Aktion("checkliste", "Checkliste öffnen", "anreisen/checkliste")
    erg = []
    if gs := ac.gaeste_offen(heute_ + morgen):
        erg.append(Karte("checkliste_gast", "dringend", ac.gaeste_titel(gs, heute), ac.gaeste_text(gs, heute, kurz),
                         zweite=oeffnen))
    rest_h, rest_m = ac.uebrige_offen(heute_), ac.uebrige_offen(morgen)
    if rest := rest_h + rest_m:
        wann = "heute und morgen" if rest_h and rest_m else "heute" if rest_h else "morgen"
        erg.append(Karte("checkliste", "bald", ac.erinnerung_titel(rest, wann), ac.erinnerung_text(rest), zweite=oeffnen))
    return erg


def mieter_check_karte(heute: date) -> Karte | None:
    """1.74: Mietverträge, bei denen zwei Wochen nach Einzug noch Punkte der Checkliste offen sind."""
    from belegung import mieter as mt

    from . import mieter_checkliste as mc

    try:
        fs = mc.offen_im_cockpit(mt.laden(), heute)
    except Exception:                          # noqa: BLE001
        return None
    if not fs:
        return None
    return Karte("mieter_check", "bald",
                 f"{len(fs)} Mietvertr{'ag' if len(fs) == 1 else 'äge'}: Checkliste zum Einzug noch offen",
                 "; ".join(f"MV {mv.nr} {mv.nachname}: {', '.join(p.text for p in offen[:2])}"
                           + (" …" if len(offen) > 2 else "") for mv, offen in fs[:2]) + (" …" if len(fs) > 2 else ""),
                 zweite=Aktion("mieter_check", "Mieter ansehen", "mieter"))


def feiertag_karte(stand, heute: date) -> Karte | None:
    """1.75: An- oder Abreisen der nächsten zwei Wochen an einem Feiertag oder in einer Schließzeit."""
    from . import feiertage_kern as fk

    try:
        termine = []
        ende = heute + timedelta(days=fk.VORSCHAU_TAGE)
        for bs in stand.lage.belegungen.values():
            for b in bs:
                if b.art not in ("belegt", "geplant") or not b.name or b.name == zp.PIVOT_NAME:
                    continue
                if (b.person or "").startswith(("kontingent:", "mv:")) or (b.grund or "").startswith("gehalten"):
                    continue
                if heute <= b.von <= ende:
                    termine.append((b.von, "Anreise", zp.anzeige_name(b.name)))
                if heute <= b.bis <= ende:
                    termine.append((b.bis, "Abreise", zp.anzeige_name(b.name)))
        treffer = fk.termine_im_zeitraum(termine, heute)
    except Exception:                          # noqa: BLE001
        return None
    if not treffer:
        return None
    n = sum(len(x[2]) for x in treffer)
    return Karte("feiertag", "bald",
                 f"{n} An-/Abreise{'n' if n > 1 else ''} an Feiertag oder Schließtag",
                 "; ".join(f"{t:%d.%m.} {name.split(' · ')[0]}: "
                           + ", ".join(f"{sum(1 for a, _n in ps if a == art)} {art}{'n' if sum(1 for a, _n in ps if a == art) > 1 else ''}"
                                       for art in ("Anreise", "Abreise") if any(a == art for a, _n in ps))
                           for t, name, ps in treffer[:3]) + (" …" if len(treffer) > 3 else "")
                 + " – Pforte, Schlüssel und Reinigung rechtzeitig klären",
                 zweite=Aktion("feiertag", "Kalender ansehen", "termine/liste"))


def mieter_auto_karte(heute: date) -> Karte | None:
    """1.48: Verträge mit „automatisch verlängern“, deren Ende näher rückt."""
    from belegung import mieter as mt

    from . import mietbindung as mb

    try:
        fs = mb.auto_faellig(mt.laden(), heute)
    except Exception:                          # noqa: BLE001
        return None
    if not fs:
        return None
    return Karte("mieter_auto", "bald",
                 f"{len(fs)} Mietvertr{'ag' if len(fs) == 1 else 'äge'} automatisch verlängern",
                 "; ".join(f"MV {f.nr} {f.name} ({kurz(f.zimmer)}) bis {f.bis:%d.%m.} → {f.neu:%d.%m.%Y}" for f in fs[:3])
                 + (" …" if len(fs) > 3 else "") + " – unter Mieter mit einem Klick die Nebenabrede erstellen",
                 zweite=Aktion("mieter_auto", "Zu den Mietern", "mieter"))


def qr_karte(heute: date | None = None) -> Karte | None:
    """1.28: Neue Meldungen per QR-Code. 3.0/3.1: mit Stufen – überfällig oder dringend → „Dringend“, bald fällig →
    „Als Nächstes“; dazu, wie viele noch keinen Bearbeiter haben."""
    from . import qr_meldungen_kern as qm

    try:
        ms = qm.neue()
        amp = qm.ampel_offen(heute)
    except Exception:                          # noqa: BLE001 – Zusatz
        return None
    ueber, dringend, bald = amp["ueberfaellig"], amp["dringend"], amp["bald"]
    offen = [m for k in qm.STUFEN for m in amp[k]]
    ohne = [m for m in offen if not m.bearbeiter]
    if not ms and not ueber and not dringend and not bald:
        return None
    teile = ([f"{len(ueber)} überfällig"] if ueber else []) + ([f"{len(dringend)} dringend"] if dringend else []) + \
            ([f"{len(bald)} bald fällig"] if bald else []) + ([f"{len(ohne)} ohne Bearbeiter"] if ohne else [])
    zuerst = (ueber + dringend + bald or ms)[:3]
    return Karte("qr", "dringend" if ueber or dringend or any(m.dringend for m in ms) else "bald",
                 "QR-Meldungen: " + (", ".join(teile) if teile else f"{len(ms)} neu"),
                 "; ".join(f"{m.nr_text} {qm.kurztext(m, kurz)} ({qm.alter_text(m, heute)}"
                           + (f", {m.bearbeiter_name}" if m.bearbeiter_name else ", ohne Bearbeiter") + ")"
                           for m in zuerst) + (" …" if len(ueber + dringend + bald or ms) > 3 else ""),
                 zweite=Aktion("qr", "Zu den Tickets", "zimmer/qr"))


def allergie_karte(stand: zp.Planstand, heute: date) -> Karte | None:
    """Eigene Meldung für Allergiker (Hinweis in der Anreiseliste): gehören auf die Allergiker-Etage (Haus 2, 1. OG).
    Dringend, wenn jemand in den nächsten 7 Tagen anreist und dort (noch) kein Zimmer hat."""
    from . import hinweise_kern as hk

    faelle = hk.allergie_faelle(stand, heute)
    falsch = [f for f in faelle if not f.auf_etage]
    if not faelle:
        return None
    if not falsch:
        return Karte("allergie", "info", f"{len(faelle)} Allergiker – alle auf der {hk.ALLERGIE_TEXT} oder geprüft",
                     ", ".join(f"{f.name} ({f.anreise:%d.%m.}, {kurz(f.zimmer)})" for f in faelle[:3])
                     + (" …" if len(faelle) > 3 else ""),
                     zweite=Aktion(f"zeigen:{faelle[0].anreise.isoformat()}", "Ansehen", faelle[0].anreise.isoformat()))
    bald = any(f.anreise <= heute + timedelta(days=7) for f in falsch)
    return Karte("allergie", "dringend" if bald else "bald",
                 f"{len(falsch)} Allergiker nicht auf der {hk.ALLERGIE_TEXT}",
                 "; ".join(f"{f.name}: Anreise {f.anreise:%d.%m.}, " + (f"geplant {kurz(f.zimmer)}" if f.zimmer else "noch ohne Zimmer")
                           for f in falsch[:3]) + (" …" if len(falsch) > 3 else ""),
                 zweite=Aktion(f"zeigen:{falsch[0].anreise.isoformat()}", "Zur Anreise", falsch[0].anreise.isoformat()))


def ausfuehren(schluessel: str, heute: date | None = None) -> str:
    """Hauptknopf einer Karte. Gibt die Meldung für den Toast zurück; ValueError = fachlich nicht möglich."""
    art, _, wert = schluessel.partition(":")
    if art == "vorschlaege":
        return vorschlaege_uebernehmen(wert)
    if art == "konflikte":
        return konflikte_loesen(heute)
    if art == "reinigung":
        return reinigung_erledigt(wert == "dringend", heute)
    if art == "termin":
        return termin_erledigt(wert)
    if art == "routine":                                      # 4.7
        from . import routinen_kern

        return routinen_kern.erledigt(wert)
    raise ValueError(f"Unbekannte Aktion: {schluessel}")


def spaeter(heute: date | None = None) -> set[str]:
    from .netz_kern import persoenlich

    heute = heute or date.today()
    roh = persoenlich("spaeter", {}) or {}
    return {k for k, bis in roh.items() if bis > heute.isoformat()}


def spaeter_setzen(kid: str, an: bool = True, heute: date | None = None) -> None:
    """„Später“: Karte bis morgen ausblenden (an=False holt sie zurück)."""
    from .netz_kern import persoenlich, persoenlich_setzen

    heute = heute or date.today()
    s = {k: v for k, v in (persoenlich("spaeter", {}) or {}).items() if v > heute.isoformat()}
    if an:
        s[kid] = (heute + timedelta(days=1)).isoformat()
    else:
        s.pop(kid, None)
    persoenlich_setzen("spaeter", s)


def automatisch_oeffnen(ks: list[Karte], heute: date | None = None) -> bool:
    """Das Center öffnet sich von selbst, wenn Dringendes da ist, das heute noch nicht gezeigt wurde."""
    from .netz_kern import persoenlich, persoenlich_setzen

    heute = heute or date.today()
    gezeigt = set((persoenlich("gezeigt", {}) or {}).get(heute.isoformat(), []))
    neu = {k.id for k in ks if k.stufe == "dringend"} - gezeigt
    if neu:
        persoenlich_setzen("gezeigt", {heute.isoformat(): sorted(gezeigt | neu)})
    return bool(neu)


# ---------------------------------------------------------------------------------------
# Frei nach Planung
# ---------------------------------------------------------------------------------------

@dataclass
class NachPlanung:
    wochen: list          # (Woche-Text, frei jetzt, frei nach Planung, EMR, Doppel, Stufe gesamt, Stufen je Art)
    tiefst: tuple | None  # (Woche-Text, frei nach Planung, Stufe)
    offen: int
    ohne_platz: int


def nach_planung(stand: zp.Planstand, heute: date | None = None, wochen: int = 12) -> NachPlanung:
    """Freie Zimmer je Woche, wenn alle bekannten Anreisen (auch die ohne Zimmer) nach den Regeln ein Zimmer hätten."""
    from belegung import eintragen

    heute = heute or date.today()
    np_ = eintragen.nach_planung(stand, heute, wochen)
    zeilen = [(n.text, j.gesamt, n.gesamt, n.emr, n.doppel, n.gesamtstufe,
               {a: n.stufe(a) for a in ("gesamt", "emr", "doppel")}) for j, n in np_.wochen]
    t = np_.tiefst
    return NachPlanung(zeilen, (t.text, t.gesamt, t.stufe("gesamt")) if t else None, np_.offen, np_.ohne_platz)


SYMBOL = {"fm": "key_off", "anreise": "flight_land", "konflikte": "warning", "unbewohnbar": "report", "strittig": "sync_problem", "rios": "compare_arrows", "eintragen": "edit_note",
          "reinigung": "cleaning_services", "abreisen": "flight_takeoff", "facility": "electrical_services",
          "maengel": "build", "engpass": "trending_down", "termin": "event", "mail": "mail", "posteingang": "mail",
          "mieterende": "key", "gebaeudeplan": "description", "umzug": "swap_horiz", "n": "campaign",
          "tierzimmer": "pets", "zweitsicherung": "backup"}


# 1.36: „Was ist zu tun?“ – ein kurzer Satz je Aufgabentyp in der Lesespalte der Startseite
ANLEITUNG = {
    "zweitsicherung": "Die Kopie aller Daten an einem anderen Ort ist nicht aktuell. Prüfen, ob der Ordner erreichbar ist "
                      "und Platz hat, dann „Sicherung öffnen“ und „Jetzt an zweitem Ort sichern“.",
    "tierzimmer": "Wer in einem Tierzimmer wohnt, braucht die unterschriebenen Unterlagen zur Unterbringung mit Tier. "
                  "Das Dokument wurde vorbefüllt und liegt in der Akte. Per E-Mail senden oder erinnern – kommt es "
                  "unterschrieben zurück, in der Akte der Person unter „Tierzimmer-Unterlagen“ hochladen.",
    "anreise": "Für diese Anreise fehlen noch Zimmer. Die Vorschläge prüfen und mit einem Klick übernehmen – oder "
               "einzelne Personen unter Anreisen → Zuteilen von Hand umsetzen.",
    "konflikte": "Geplante Zimmer passen nicht mehr (z. B. belegt, gesperrt, Mangel). Für jeden Fall das vorgeschlagene "
                 "Ausweichzimmer übernehmen oder ein anderes wählen.",
    "unbewohnbar": "In diesen Zimmern ist ein Mangel offen, der das Zimmer sperrt. Die betroffenen Personen umplanen; "
                   "ist der Mangel behoben, unter Defekte Zimmer „behoben“ setzen.",
    "fm": "Für diese Zimmer braucht es das Facility-Management (Schlüssel, Schloss, Reparatur). Auftrag an FM geben "
          "und nach Erledigung abhaken.",
    "strittig": "Gebäudeplan und Planung sagen Verschiedenes. Je Person entscheiden, welche Angabe stimmt.",
    "rios": "Laut RIOS wohnt die Person in einem anderen Zimmer als in INNternat. Klären, was stimmt – im Zweifel, wo "
            "der Schlüssel ausgegeben wurde. Stimmt INNternat, kommt der Fall auf die Liste „in RIOS ändern“.",
    "allergie": "Allergiker gehören auf die Allergiker-Etage. Zimmer dort zuteilen – oder, wenn es schon stimmt bzw. "
                "bewusst anders ist, „Passt so“ wählen. Dann verschwindet die Meldung für alle.",
    "qr": ("Gäste haben per QR-Code etwas gemeldet. Jedes Ticket braucht einen Bearbeiter („Übernehmen“). Solange es "
           "offen ist: normal, ab 3 Tagen bald fällig, ab 5 dringend, ab 7 überfällig (Notfälle schneller). "
           "„Als beantwortet abhaken“, Verwerfen oder ein erledigter Mangel schließen es ab. Meldet jemand dieselbe "
           "Sache erneut, zählt sie ab der ersten Meldung."),
    "eintragen": "Belegungen sind geplant, aber noch nicht im Gebäudeplan eingetragen. Im Gebäudeplan nachtragen.",
    "reinigung": "Diese Zimmer müssen vor dem nächsten Einzug gereinigt werden. Reinigung beauftragen und abhaken.",
    "abreisen": "Heute bzw. bald reisen Personen ab. Schlüssel zurücknehmen, Zimmer zur Reinigung geben.",
    "facility": "Nach einem langen Aufenthalt Elektrik prüfen und Fenster warten lassen. Auftrag geben und abhaken.",
    "maengel": "Offene Mängel in Zimmern. Behebung beauftragen (z. B. Mail an FM) und erledigte Mängel abhaken.",
    "engpass": "In diesen Wochen wird es knapp. Unter Belegung → Zimmer-Engpässe sehen, welche Gruppen betroffen sind, "
               "und früh umplanen.",
    "termin": "Ein Termin oder eine Wiedervorlage ist fällig. Erledigen oder verschieben.",
    "mail": "Eine Mail im Postfach betrifft eine Anreise oder Abreise. Lesen und übernehmen.",
    "mieterende": "Ein Mietvertrag läuft aus. Verlängern oder Auszug planen.",
    "gebaeudeplan": "Im Ordner liegt ein neuer Gebäudeplan. Importieren, damit die Belegung aktuell ist.",
    "umzug": "Ein Umzug steht an. Neues Zimmer vorbereiten und den Umzug bestätigen.",
}


def anleitung(kid: str) -> str:
    return ANLEITUNG.get(kid.split(":")[0].split("_")[0], "")


def symbol(kid: str) -> str:
    """Kleines Symbol je Aufgabentyp (aus der Kennung, z. B. „anreise:2026-10-26“, „reinigung_dringend“)."""
    art = kid.split(":")[0].split("_")[0]
    return SYMBOL.get(art, "task_alt")


def willkommen_zeigen() -> bool:
    from .netz_kern import persoenlich

    return not persoenlich("willkommen_gesehen", False)


def willkommen_weg() -> None:
    from .netz_kern import persoenlich_setzen

    persoenlich_setzen("willkommen_gesehen", True)


# ---------------------------------------------------------------------------------------
# Neue Personen: Das Hauptprogramm speichert kein Anlagedatum – die neue Oberfläche merkt sich daher selbst, wann
# eine Person zum ersten Mal in den Listen stand (eigene Datei, die alten Dateien bleiben unberührt).
# ---------------------------------------------------------------------------------------

NEU_DATEI = "modern_ui_neu.json"
NEU_TAGE = 7


def neue_personen(stand: zp.Planstand, heute: date | None = None, tage: int = NEU_TAGE) -> dict[str, date]:
    """Schlüssel → Tag, an dem die Person zuerst auftauchte – nur die der letzten ``tage`` Tage.

    Beim allerersten Aufruf gilt für Personen aus einer Anreiseliste deren Importdatum (sonst „schon länger da“),
    danach zählt der Tag, an dem die neue Oberfläche die Person zum ersten Mal sieht."""
    from belegung import anreiseliste

    heute = heute or date.today()
    roh = speicher.lesen(NEU_DATEI, {})
    gesehen: dict[str, str] = roh.get("gesehen", {})
    schluessel = {b.schluessel for b in stand.bedarf}
    neu = schluessel - set(gesehen)
    if neu:
        if not gesehen:                      # erster Start: Importdatum der Liste, sonst „alt“
            personen, listen = anreiseliste.laden()
            liste_von = {p.schluessel: p.liste for p in personen}
            for k in neu:
                am = (listen.get(liste_von.get(k, ""), {}) or {}).get("importiert_am", "")
                gesehen[k] = am[:10] if am else "2000-01-01"
        else:
            for k in neu:
                gesehen[k] = heute.isoformat()
        speicher.schreiben(NEU_DATEI, {"gesehen": gesehen})
    grenze = heute - timedelta(days=tage - 1)
    erg = {}
    for k in schluessel:
        try:
            tag = date.fromisoformat(gesehen.get(k, "2000-01-01"))
        except ValueError:
            continue
        if tag >= grenze:
            erg[k] = tag
    return erg



# ---------------------------------------------------------------------------------------
# Design (Theme) und Navigation – gespeichert in der eigenen Datei, wirkt nach dem Neustart weiter
# ---------------------------------------------------------------------------------------

def design_lesen() -> dict:
    """Darstellung dieses PCs – geprüft (1.35: immer Menüband; neue PCs hell)."""
    from .netz_kern import persoenlich
    from .themes import bereinigen

    # 0.54: je PC (persönlich), gilt für alle Standorte; beim ersten Mal aus der gemeinsamen Datei übernommen
    d = persoenlich("design", None, je_standort=False)
    return bereinigen(d or {})


def design_setzen(d: dict) -> dict:
    from .netz_kern import persoenlich_setzen
    from .themes import bereinigen

    neu = bereinigen(d)
    persoenlich_setzen("design", neu, je_standort=False)
    persoenlich_setzen("design_038", True, je_standort=False)
    return neu


def kontingent_lesen(standort: str) -> dict | None:
    """Geplante Aufteilung der Kapazität in % ({"UWT": 20, "Mieter": 10}) – Planungsannahme, keine Belegungsdaten."""
    k = speicher.lesen(ZUSTAND, {}).get("kontingente", {}).get(standort)
    return {"UWT": float(k.get("UWT", 0)), "Mieter": float(k.get("Mieter", 0))} if isinstance(k, dict) else None


def kontingent_setzen(standort: str, werte: dict | None) -> None:
    roh = speicher.lesen(ZUSTAND, {})
    alle = roh.setdefault("kontingente", {})
    if werte is None:
        alle.pop(standort, None)
    else:
        alle[standort] = {"UWT": float(werte["UWT"]), "Mieter": float(werte["Mieter"])}
    speicher.schreiben(ZUSTAND, roh)


# ---------------------------------------------------------------------------------------
# Zähler an den Menüpunkten und Glocke (ungelesene Neuigkeiten) – wie in der Seitenleiste des Hauptprogramms
# ---------------------------------------------------------------------------------------

@dataclass
class NavZahl:
    n: int
    tipp: str
    rot: bool = False


def nav_zahlen(stand: zp.Planstand | None, heute: date | None = None) -> dict[str, NavZahl]:
    """Seite → Zähler: fällige Termine, bald endende Mietverträge, offene Mails, offene Reinigungen vor einer Anreise,
    geplante Zimmer, die laut Gebäudeplan inzwischen belegt/gesperrt sind. Jede Quelle für sich – ein Fehler in einer
    lässt die anderen stehen."""
    from belegung import mails
    from belegung import mieter as mt

    log = logging.getLogger(__name__)
    heute = heute or date.today()
    erg: dict[str, NavZahl] = {}

    def setzen(seite, fn):
        try:
            z = fn()
        except Exception:                      # noqa: BLE001
            log.exception("Zähler %s", seite)
            return
        if z and z.n:
            erg[seite] = z

    setzen("termine", lambda: NavZahl(n := sum(1 for t in tm.alle() if t.faellig(heute)),
                                      f"{n} Erinnerung{'en' if n != 1 else ''} fällig"))
    setzen("mieter", lambda: NavZahl(n := sum(1 for m in mt.laden() if mt.status(m, heute)[1] == "knapp"),
                                     f"{n} Mietvertr{'äge enden' if n != 1 else 'ag endet'} in den nächsten "
                                     f"{mt.BALD_TAGE // 7} Wochen"))
    setzen("assistenz", lambda: NavZahl(n := mails.offen_anzahl(), f"{n} Mail{'s' if n != 1 else ''} offen oder zu prüfen"))
    if stand is not None:
        def reinigung():
            zpv = stand.zimmer_pivot
            rs = zp.reinigungen(stand.lage, heute - timedelta(days=14), heute + timedelta(days=1),
                                zpv.zeitraum[1] if zpv else None, zpv.zeitraum[0] if zpv else None,
                                bool(speicher.einstellungen().get("reinigung_anreisetag", False)))
            n = len(rl.konflikte(rs, heute, rl.erledigt()))
            return NavZahl(n, f"{n} Reinigung{'en' if n != 1 else ''} offen, obwohl jemand einzieht", True)

        setzen("reinigung", reinigung)
        setzen("anreisen", lambda: NavZahl(n := len(zp.konflikte(stand.lage, heute)),
                                           f"{n} geplante{'s' if n == 1 else ''} Zimmer laut Gebäudeplan inzwischen "
                                           "belegt/gesperrt", True))
    return erg


@dataclass
class Neu:
    id: str
    zeit: str
    text: str
    art: str
    gelesen: bool
    seite: str            # wohin ein Klick führt ("" = nirgends)
    ansicht: str = ""


# Ziele des Hauptprogramms („zimmerplan:Reinigung“ …) → Seiten der neuen Oberfläche
_NEU_ZIELE = {"zimmerplan:reinigung": ("reinigung", ""), "zimmerplan:aufgaben": ("reinigung", "facility"),
              "zimmerplan": ("zimmer", ""), "posteingang": ("assistenz", ""), "start": ("heute", ""),
              "belegung": ("auswertung", ""), "prognose": ("auswertung", "prognose")}


def neu_ziel(ziel: str) -> tuple[str, str]:
    z = (ziel or "").strip().lower()
    if z in _NEU_ZIELE:
        return _NEU_ZIELE[z]
    kopf = z.split(":")[0]
    if kopf in _NEU_ZIELE:
        return _NEU_ZIELE[kopf]
    from .register import TITEL

    return (kopf, "") if kopf in TITEL else ("", "")


def neuigkeiten(anzahl: int = 40) -> tuple[list[Neu], int]:
    """Die letzten Neuigkeiten (gemeinsam mit dem Hauptprogramm) und wie viele davon ungelesen sind."""
    from belegung import neuigkeiten as nk

    alle = nk.laden()
    try:                                       # 4.14: archivierte (von Hand oder automatisch) nicht in der Glocke
        from . import meldungen_archiv as ma

        heute, einst, d = date.today(), ma.einstellungen(), ma._lesen()
        alle = [n for n in alle if not ma.neuigkeit_eintrag(n, heute, einst, d).archiviert]
    except Exception:                          # noqa: BLE001 – Archiv ist Zusatz
        logging.getLogger(__name__).debug("Archiv", exc_info=True)
    erg = [Neu(n.id, f"{n.zeit:%d.%m. %H:%M}", n.text, n.art, n.gelesen, *neu_ziel(n.ziel)) for n in alle[:anzahl]]
    return erg, sum(1 for n in alle if not n.gelesen)


def neu_gelesen(nid: str | None = None) -> None:
    from belegung import neuigkeiten as nk

    nk.gelesen_setzen(nid)


# 0.53: selbst angelegte Zimmer gehören zur Zimmerliste (einmal beim ersten Import der neuen Oberfläche)
from . import zimmer_zusatz_kern as _zusatz  # noqa: E402

_zusatz.installieren()

from . import netz_kern as _netz  # noqa: E402

_netz.installieren()

from . import regeln_kern as _regeln  # noqa: E402

_regeln.mieter_ausnahme_installieren()      # 0.59: Mieterinnen dürfen in Zimmer mit Bad über den Flur

from . import sperre_kern as _sperre  # noqa: E402

_sperre.installieren()                       # 0.61: Sperre laut Gebäudeplan früher beenden (fertig renoviert)

from . import nichtanreise_kern as _nichtanreise  # noqa: E402

_nichtanreise.nichtanreise_installieren()          # 0.90: Nichtanreise übersteht einen neuen Import der Anreiseliste

from . import absage_kern as _absage  # noqa: E402

_absage.installieren()                             # 1.97: Absagen vor der Anreise übersteht einen neuen Import

from . import dz_einzeln_kern as _dz_einzeln  # noqa: E402

_dz_einzeln.installieren()                         # 1.21: Doppelzimmer je Anreise einzeln vergeben (DZ-Liste falsch)

from . import prognose_fix_kern as _prognose_fix  # noqa: E402

_prognose_fix.installieren()                       # 1.26: Prognose am Monatsletzten nicht um 2 Monate verschoben

from . import leistung_kern as _leistung  # noqa: E402

_leistung.installieren()                           # 1.36: schneller (Zimmer-Vergleich, nach_planung nur einmal je Stand)

from . import mietbindung as _mietbindung  # noqa: E402

_mietbindung.einrichten()                          # 1.48: Mietvertrag gilt – Gebäudeplan überstimmt Mieter-Zimmer nicht mehr

from . import gaeste_kern as _gaeste  # noqa: E402

_gaeste.installieren()                             # 1.49: Gäste-Paare im Doppelzimmer (Begleitperson)

from . import gleiche_person as _gleiche_person  # noqa: E402

_gleiche_person.installieren()                     # 1.67: bestätigte „gleiche Person“ (Gebäudeplan ↔ Anreiseliste)

from . import vorlagen_mieter as _vorlagen_mieter  # noqa: E402

_vorlagen_mieter.installieren()                    # 1.68: Vertragsvorlagen im gemeinsamen Datenordner, nur Vertragstext Pflicht

from . import aufenthalt_zusammen as _aufenthalt_zusammen  # noqa: E402

_aufenthalt_zusammen.installieren()                # 1.84: lückenlos anschließende Buchungen = ein Aufenthalt (vor dem Halten)

from . import zimmer_halten as _zimmer_halten  # noqa: E402

_zimmer_halten.installieren()                      # 1.74: Zimmer bei Unterbrechung (Praktikum) gehalten, nicht frei

from . import kontingent_kern as _kontingent  # noqa: E402

_kontingent.installieren()                         # 1.75: Zimmer für Gruppen blockiert (Kontingent, ohne Namen)

from . import gruppen_kern as _gruppen  # noqa: E402

_gruppen.installieren()                            # 4.15: Gäste einer Gruppe dürfen in die Zimmer ihrer Gruppe

from . import tierzimmer_kern as _tierzimmer  # noqa: E402

_tierzimmer.installieren()                         # 4.20: Tierzimmer-Unterlagen bei Zuweisung in ein Tierzimmer
