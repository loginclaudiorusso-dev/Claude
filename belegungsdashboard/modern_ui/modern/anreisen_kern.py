"""Daten für „Anreisen“ über das Zuteilen hinaus: Abreisen, Liste fürs RIOS-Daten (Eintragen), Drucklisten,
Planung zurücknehmen, Optimieren, UWT automatisch, Personenangaben und Personen von Hand – ohne NiceGUI."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta

from belegung import anreiseliste, drucklisten, eintragen, speicher
from belegung import termine as tm
from belegung import umzug as um
from belegung import zimmerplan as zp

from . import suche_kern
from .kern import GRUPPE_KURZ, WT, _schritt, kurz, unter_sperre

ZEITRAEUME = {"heute": "Heute", "morgen": "Morgen", "woche": "Diese Woche", "naechste": "Nächste Woche"}


def zeitraum(wahl: str, heute: date) -> tuple[date, date]:
    if wahl == "heute":
        return heute, heute
    if wahl == "morgen":
        return heute + timedelta(days=1), heute + timedelta(days=1)
    montag = heute - timedelta(days=heute.weekday())
    if wahl == "naechste":
        montag += timedelta(days=7)
    return montag, montag + timedelta(days=6)


# ---- Abreisen ---------------------------------------------------------------------------

@dataclass
class AZeile:
    tag: str
    name: str
    massnahme: str
    zimmer: str
    zimmer_id: str
    naechste: str
    art: str
    hinweis: str = ""         # 1.65: z. B. „laut Anreiseliste – im Plan noch bis 28.12.“


def abreisen(stand: zp.Planstand, von: date, bis: date) -> list[AZeile]:
    """1.65: Plan UND Anreiseliste (abreise_kern) – EMR mit geänderter Abreise fehlen nicht mehr."""
    from . import abreise_kern as abk

    erg = []
    for a in abk.abreisen(stand, von, bis):
        hinweis = ""
        if a.art == abk.ART_LISTE:
            pb = abk.plan_bis(stand.lage, a.zimmer, a.schluessel, a.name) if a.zimmer else None
            hinweis = ("laut Anreiseliste" + (f" – im Plan noch bis {pb:%d.%m.}" if pb and pb != a.tag else "")
                       + ("" if a.zimmer else " – kein Zimmer im Plan"))
        erg.append(AZeile(f"{WT[a.tag.weekday()]} {a.tag:%d.%m.}", a.name, a.massnahme, kurz(a.zimmer) if a.zimmer else "–",
                          a.zimmer, f"{WT[a.naechste.weekday()]} {a.naechste:%d.%m.}" if a.naechste else "–", a.art,
                          hinweis))
    return erg


def abreisen_druck(stand: zp.Planstand, von: date, bis: date) -> str:
    titel = f"{von:%d.%m.%Y}" if von == bis else f"{von:%d.%m.} – {bis:%d.%m.%Y}"
    from . import abreise_kern as abk

    return drucklisten.abreiseliste_html(abk.abreisen(stand, von, bis), titel)


# ---- Eintragen ins RIOS-Daten -------------------------------------------------------

@dataclass
class EZeile:
    schluessel: str
    name: str
    massnahme: str
    zimmer: str
    von: date
    bis: date
    haken: bool

    @property
    def tn_id(self) -> str:
        """TN-ID aus der Personenkennung („id:…“), sonst leer."""
        p = self.schluessel.split("|", 1)[0]
        return p[3:] if p.startswith("id:") else ""

    def felder(self) -> list[tuple[str, str]]:
        """0.55: die Felder zum Abtippen ins Belegungssystem, in dieser Reihenfolge."""
        f = [("TN-ID", self.tn_id)] if self.tn_id else []
        return f + [("Name", self.name), ("Zimmer", self.zimmer), ("von", f"{self.von:%d.%m.%Y}"),
                    ("bis", f"{self.bis:%d.%m.%Y}"), ("Maßnahme", self.massnahme)]


def eintragen_liste(stand: zp.Planstand, heute: date, tage: int = 14) -> list[EZeile]:
    return [EZeile(z.schluessel, z.name, z.massnahme, kurz(z.zimmer), z.von, z.bis, z.haken)
            for z in eintragen.offen(stand.lage, heute, heute + timedelta(days=tage))]


@unter_sperre                                  # 1.26: Laden, Prüfen und Speichern unter einer Sperre
def eintragen_setzen(schluessel: list[str], an: bool, heute: date, tage: int = 14) -> str:
    from . import planstand_merken

    stand = planstand_merken.laden()               # 3.3: unveränderter Plan wird nicht neu gelesen
    zs = [z for z in eintragen.offen(stand.lage, heute, heute + timedelta(days=tage)) if z.schluessel in set(schluessel)]
    if not zs:
        raise ValueError("Diese Einträge gibt es nicht mehr.")
    _schritt("Eingetragen" if an else "Nicht eingetragen", lambda: eintragen.setzen(zs, an), [eintragen.DATEI])
    return f"{len(zs)} als eingetragen markiert" if an else f"{len(zs)} wieder offen"


def eintragen_text(stand: zp.Planstand, heute: date, tage: int = 14, nur_offen: bool = True) -> str:
    zs = [z for z in eintragen.offen(stand.lage, heute, heute + timedelta(days=tage)) if not (nur_offen and z.haken)]
    return eintragen.kopiertext(zs)


# ---- Drucken und Zurücknehmen je Anreise ------------------------------------------------

def _zuteilungen(stand: zp.Planstand, kennung: str) -> list[zp.Zuteilung]:
    bedarf = sorted((b for b in stand.bedarf if b.von.isoformat() == kennung), key=lambda b: (b.anreise_kennung, b.name))
    fest = {b.schluessel: z["zimmer"] for b in bedarf if (z := stand.zugewiesen(b.schluessel))}
    return [zt for zt in zp.vorschlagen(stand.lage, bedarf, fest) if zt.bedarf.schluessel in fest] if bedarf else []


def _mit_gruppen(stand: zp.Planstand, kennung: str) -> list[zp.Zuteilung]:
    """4.22: gespeicherte Zimmer der Anreise plus die Plätze der Gästegruppen ohne Namen (Zimmer reserviert)."""
    zts = _zuteilungen(stand, kennung)
    try:
        from . import gruppen_kern as gg

        zts += [z for z in gg.platzhalter_zuteilungen(kennung, stand.lage) if z.zimmer is not None]
    except Exception:                          # noqa: BLE001 – Zusatz
        pass
    return zts


def anreise_druck(stand: zp.Planstand, kennung: str, art: str, titel: str) -> str:
    """art: anreise | schluessel | schilder – nur gespeicherte Zimmer (4.22: dazu Gästegruppen ohne Namen)."""
    zts = _mit_gruppen(stand, kennung)
    if not zts:
        raise ValueError("Für diese Anreise ist noch kein Zimmer gespeichert.")
    tag = date.fromisoformat(kennung)
    kopf = f"{WT[tag.weekday()]} {tag:%d.%m.%Y}" + (f" · {titel}" if titel else "")
    if art == "anreise":
        return drucklisten.anreiseliste_html(zts, kopf)
    schilder = drucklisten.schilder(zts)
    return drucklisten.zimmerschilder_html(schilder) if art == "schilder" else drucklisten.schluesselliste_html(schilder, kopf)


@unter_sperre                                  # 1.26: Laden, Prüfen und Speichern unter einer Sperre
def anreise_zuruecknehmen(kennung: str) -> str:
    stand = zp.laden()
    personen = {b.schluessel for b in stand.bedarf if b.von.isoformat() == kennung and stand.zugewiesen(b.schluessel)}
    if not personen:
        raise ValueError("Für diese Anreise ist nichts geplant.")
    _schritt(f"Planung Anreise {kennung} zurückgenommen", lambda: zp.planung_zuruecknehmen(personen))
    return f"Planung von {len(personen)} Personen zurückgenommen"


# ---- UWT automatisch --------------------------------------------------------------------

def uwt_zuteilen(heute: date) -> str:
    erg = _schritt("UWT automatisch zugeteilt", lambda: zp.uwt_automatisch_zuteilen(zp.laden(), heute))
    if not erg:
        raise ValueError("Keine kommenden UWT-Teilnehmenden ohne Zimmer.")
    return f"{len(erg)} UWT-Teilnehmende automatisch zugeteilt"


@unter_sperre                                  # 1.26: Laden, Prüfen und Speichern unter einer Sperre
def uwt_zuruecknehmen(heute: date) -> str:
    stand = zp.laden()
    personen = {b.schluessel for b in stand.bedarf if b.gruppe == "UWT" and b.von >= heute and stand.zugewiesen(b.schluessel)}
    if not personen:
        raise ValueError("Keine kommenden UWT-Planungen.")
    _schritt("UWT-Planungen zurückgenommen", lambda: zp.planung_zuruecknehmen(personen))
    return f"{len(personen)} UWT-Planungen zurückgenommen (werden nicht wieder automatisch zugeteilt)"


# ---- Optimieren -------------------------------------------------------------------------

def optimieren_vorschlaege(heute: date):
    """Vorschläge des Hauptprogramms – ohne die, die einen Allergiker von der Allergiker-Etage holen würden (dort
    gelten für Allergiker die Etagen-Regeln nicht, siehe ``hinweise_kern``)."""
    from belegung import optimierung

    from . import hinweise_kern as hk

    stand = zp.laden()
    allergiker = {b.schluessel for b in stand.bedarf if hk.allergiker(b.bemerkung)}
    z = stand.lage.zimmer

    def holt_weg(v) -> bool:
        return any(p in allergiker and hk.auf_allergie_etage(z.get(von)) and not hk.auf_allergie_etage(z.get(nach))
                   for p, von, nach in zip(v.personen, v.von_zimmer, v.nach_zimmer))

    return [v for v in optimierung.vorschlaege(stand, heute) if not holt_weg(v)]


def _vorschlag_schluessel(v) -> tuple:
    return (v.art, tuple(v.personen), tuple(v.von_zimmer), tuple(v.nach_zimmer))


@unter_sperre
def optimieren_umsetzen(auswahl: list, heute: date) -> str:
    """1.26: Laden, Prüfen und Speichern unter EINER Sperre – und jeder gewählte Vorschlag wird auf dem frischen Stand
    neu gerechnet: nur, was dort noch genauso vorgeschlagen wird, wird umgesetzt (sonst übersprungen und gemeldet).
    Vorher wurden Vorschläge gespeichert, die vielleicht vor Minuten auf einem anderen Stand berechnet waren."""
    from belegung import optimierung

    stand = zp.laden()
    frisch = {_vorschlag_schluessel(v): v for v in optimierung.vorschlaege(stand, heute)}
    gueltig = [frisch[k] for k in (_vorschlag_schluessel(v) for v in auswahl) if k in frisch]
    veraltet = len(auswahl) - len(gueltig)
    erg = (_schritt("Optimierung", lambda: optimierung.umsetzen(stand, gueltig, heute), [tm.DATEI, um.DATEI])
           if gueltig else (0, 0, 0))
    geaendert, aufgaben, tausche = erg
    teile = [f"{geaendert} Planungen geändert"] * bool(geaendert) + [f"{tausche} Tausche"] * bool(tausche) + \
        [f"{aufgaben} Aufgaben fürs Belegungssystem"] * bool(aufgaben)
    text = ", ".join(teile) or "Nichts geändert"
    if veraltet:
        text += (f" – {veraltet} Vorschlag/Vorschläge übersprungen: Der Stand hat sich inzwischen geändert (z. B. an "
                 "einem anderen PC). Bitte die Vorschläge neu ansehen.")
    return text


# ---- Personen ---------------------------------------------------------------------------

@dataclass
class PersonInfo:
    schluessel: str
    name: str
    massnahme: str
    anreise: date
    abreise: date | None
    geschlecht: str
    geschlecht_geschaetzt: bool
    tier: bool
    bemerkung: str
    aus_liste: bool            # Anreiseliste (änderbar) – sonst UWT/Gebäudeplan
    tn_id: str = ""
    gruppe: str = ""
    erinnerung_tage: int | None = None
    erinnerung_kanal: str = ""


def person(stand: zp.Planstand, schluessel: str) -> PersonInfo:
    b = next((x for x in stand.bedarf if x.schluessel == schluessel), None)
    if b is None:
        raise ValueError("Die Person ist nicht mehr in den Listen.")
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    return PersonInfo(schluessel, b.name, b.massnahme, b.liste_anreise or b.von, p.abreise if p else b.abreise_liste,
                      b.geschlecht, b.geschlecht_geschaetzt, b.tier, p.bemerkung if p else b.bemerkung, p is not None,
                      p.tn_id if p else "", b.gruppe, p.erinnerung_tage if p else None, p.erinnerung_kanal if p else "")


def angaben_setzen(schluessel: str, geschlecht: str, tier: bool) -> str:
    _schritt("Angaben geändert", lambda: zp.angabe_setzen(schluessel, geschlecht=geschlecht, tier=tier),
             [zp.PERSONEN_ANGABEN])
    return "Angaben gespeichert – die Vorschläge berücksichtigen sie"


def person_aendern(schluessel: str, abreise: date | None, bemerkung: str) -> str:
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    if p is None:
        raise ValueError("Nur Personen aus der Anreiseliste lassen sich hier ändern.")
    if abreise is not None and abreise < p.anreise:
        raise ValueError("Die Abreise liegt vor der Anreise.")
    neu = replace(p, abreise=abreise, bemerkung=bemerkung.strip(),
                  abreise_quelle="hand" if abreise != p.abreise else p.abreise_quelle)

    def aktion():
        anreiseliste.person_speichern(neu, p.schluessel)
        zp.person_umbenannt(p.schluessel, neu.schluessel)
    _schritt(f"{p.name} geändert", aktion, [anreiseliste.DATEI])
    return f"{p.name} gespeichert"


def person_entfernen(schluessel: str) -> str:
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    if p is None:
        raise ValueError("Nur Personen aus der Anreiseliste lassen sich hier entfernen.")

    def aktion():
        anreiseliste.person_loeschen(schluessel)
        zp.person_geloescht(schluessel)
    _schritt(f"{p.name} entfernt", aktion, [anreiseliste.DATEI])
    return f"{p.name} entfernt"


def massnahmen() -> list[str]:
    personen, _ = anreiseliste.laden()
    return sorted({p.massnahme for p in personen if p.massnahme})


def schon_im_plan(stand, name: str, von: date, bis: date | None) -> list[tuple[str, str, date, date]]:
    """1.85: Steht die Person (gleicher oder ähnlicher Name) im Zeitraum schon im Plan? → (Name, Zimmer-ID, von, bis)."""
    from . import gleiche_person as gp

    ende = bis or von + timedelta(days=365)
    erg = []
    for zid, bs in stand.lage.belegungen.items():
        for b in bs:
            if b.art not in ("belegt", "geplant") or not b.name or b.name == zp.PIVOT_NAME:
                continue
            if b.bis < von - timedelta(days=3) or b.von > ende + timedelta(days=3):
                continue
            if gp.gleicher_name(b.name, name) or gp.aehnlich(name, b.name)[0] > 0:
                erg.append((zp.anzeige_name(b.name), zid, b.von, b.bis))
    return sorted(set(erg), key=lambda x: (x[2], x[0]))


@unter_sperre                                  # 1.85: Prüfen (schon im Plan?) und Speichern unter einer Sperre
def person_anlegen(name: str, massnahme: str, anreise: date, abreise: date | None, tn_id: str = "",
                   geschlecht: str = "", trotzdem: bool = False) -> str:
    name = " ".join(name.split())
    if not trotzdem and len(name) >= 4:                 # 1.85: keine zweite Person anlegen, die schon im Plan steht
        da = schon_im_plan(zp.laden(), name, anreise, abreise)
        if da:
            n, z, v, b = da[0]
            raise ValueError(f"{n} steht schon im Plan ({kurz(z)}, {v:%d.%m.%Y} – {b:%d.%m.%Y}). Bitte dort bearbeiten "
                             "(Zimmerkarte; für Praktikum/Heimfahrt „Abwesend …“) statt neu anzulegen – sonst steht "
                             "die Person doppelt im Plan.")
    if "," not in name or len(name) < 4:
        raise ValueError("Bitte den Namen als „Nachname, Vorname“ eingeben.")
    if not massnahme.strip():
        raise ValueError("Bitte eine Maßnahme angeben (z. B. „GS RVL“).")
    if abreise is not None and abreise < anreise:
        raise ValueError("Die Abreise liegt vor der Anreise.")
    p = anreiseliste.Person(name, massnahme.strip(), anreise, True, tn_id=tn_id.strip(), abreise=abreise,
                            geschlecht=geschlecht, abreise_quelle="hand" if abreise else "")
    _schritt(f"{name} angelegt", lambda: anreiseliste.person_speichern(p), [anreiseliste.DATEI])
    return f"{name} angelegt – Anreise {anreise:%d.%m.%Y}"


# ---------------------------------------------------------------------------------------
# Alle Personen der kommenden Anreisen – mit „neu“ (erstmals in den Listen) und Zimmer
# ---------------------------------------------------------------------------------------

@dataclass
class PZeile:
    schluessel: str
    name: str
    gruppe: str
    zeitraum: str
    kennung: str          # Anreise (für „Zuteilen“)
    anreise: date
    zimmer: str           # Kurzname oder ""
    neu_seit: date | None
    status: str           # ok | handeln | ohne | maengel


def personen_liste(stand: zp.Planstand, heute: date, neu: dict) -> list[PZeile]:
    from .kern import anreisen, kurz
    from .kern import zeilen_gemerkt as zeilen          # 3.9: mit Cockpit und Zuteilen geteilt (vorher je Tag neu)

    erg = []
    for an in anreisen(stand, heute):
        for z in zeilen(stand, an.kennung, heute):
            zid = suche_kern.zimmer_heute(stand.lage, z.schluessel, z.name, z.gespeichert, None, None, heute)  # 0.97
            erg.append(PZeile(z.schluessel, z.name, z.gruppe, z.zeitraum, an.kennung, an.tag,
                              kurz(zid) if zid else "", neu.get(z.schluessel), z.status))
    return erg


def anreise_excel(stand: zp.Planstand, kennung: str, titel: str = ""):
    """Zimmerliste einer Anreise als Excel (Zimmer, Etagen, freie Zimmer) – wie „Als Excel-Liste speichern“."""

    from belegung import zimmerexport

    zts = _mit_gruppen(stand, kennung)
    if not zts:
        raise ValueError("Für diese Anreise ist noch nichts geplant.")
    tag = zts[0].bedarf.von
    from . import export_ziel as ez

    name = f"Zimmerliste_{tag:%Y-%m-%d}.xlsx"
    pfad = ez.speichern(name, lambda p: zimmerexport.exportieren(
        p, f"Zimmerliste Anreise {tag:%d.%m.%Y}" + (f" – {titel}" if titel else ""), zts, stand.lage, tag))
    return f"Excel gespeichert: {pfad.name}{ez.hinweis(pfad, name)}", str(pfad)


# ---------------------------------------------------------------------------------------
# Gruppe und Abreise-Erinnerung einer Person (wie im Personen-Dialog des Hauptprogramms)
# ---------------------------------------------------------------------------------------

# Gruppen in den Personenangaben (Details zur Maßnahme gehören in die Bemerkung). RVL bleibt erkannt und zählt als
# vorbereitende Maßnahme – mit seiner Vorliebe für Haus 3.1 –, steht aber nicht eigens in der Auswahl.
GRUPPEN = {"EMR": "EMR", "ASS": "Assessment", "RVT": "Vorbereitende Maßnahme", "Reha": "Hauptmaßnahme", "UWT": "UWT",
           "Gast": "Gast", "Mieter": "Mieter"}


def gruppe_auswahl(gruppe: str) -> str | None:
    """Welcher Eintrag der Auswahl zur Gruppe einer Person passt (RVL → vorbereitende Maßnahme)."""
    return "RVT" if gruppe == "RVL" else gruppe if gruppe in GRUPPEN else None


def gruppe_setzen(schluessel: str, gruppe: str) -> str:
    if gruppe not in zp.GRUPPEN:
        raise ValueError("Unbekannte Gruppe.")
    _schritt("Gruppe geändert", lambda: zp.angabe_setzen(schluessel, gruppe=gruppe), [zp.PERSONEN_ANGABEN])
    return f"Gruppe: {GRUPPEN.get(gruppe, zp.GRUPPE_LABEL.get(gruppe, gruppe))} – Zeitraum und erlaubte Zimmer richten sich danach"


def kanaele() -> dict[str, str]:
    from belegung import erinnerung

    return {k: t for k, t in erinnerung.KANAELE.items() if k not in ("outlook", "mail") or erinnerung.outlook_moeglich()}


def _erinnerung_abgleichen(alt, neu) -> str:
    """Outlook-Termin/Mail bzw. .ics an den neuen Stand anpassen (wie ``erinnerung_abgleichen`` im Hauptprogramm,
    hier ohne Fenster – Outlook wird im Hintergrund-Thread über COM angesprochen)."""
    from belegung import erinnerung

    com = False
    if (alt.erinnerung_kanal in ("outlook", "mail") or neu.erinnerung_kanal in ("outlook", "mail")):
        try:
            import pythoncom

            pythoncom.CoInitialize()
            com = True
        except ImportError:
            pass
    try:
        if alt.erinnerung_id and alt.erinnerung_kanal in ("outlook", "mail"):
            erinnerung.outlook_entfernen(alt.erinnerung_id)
        neu.erinnerung_id = ""
        if neu.erinnerung_tage is None or neu.abreise is None:
            return "Keine Erinnerung"
        titel = erinnerung.betreff(neu.name, neu.abreise)
        text = (f"{neu.name} ({neu.massnahme or neu.gruppe}) reist am {neu.abreise:%d.%m.%Y} ab "
                f"(Anreise {neu.anreise:%d.%m.%Y}, Internat Goslar).\n\nEingetragen im Belegungsdashboard.")
        am = neu.erinnerung_am
        try:
            if neu.erinnerung_kanal == "outlook":
                neu.erinnerung_id = erinnerung.outlook_termin(titel, neu.abreise, neu.erinnerung_tage, text)
                return f"Outlook-Termin am {neu.abreise:%d.%m.%Y}, Erinnerung am {am:%d.%m.%Y}"
            if neu.erinnerung_kanal == "mail":
                empfaenger = speicher.einstellungen().get("erinnerung", {}).get("empfaenger", "")
                neu.erinnerung_id = erinnerung.outlook_mail(titel, am, text, empfaenger)
                return f"Erinnerungs-Mail wird am {am:%d.%m.%Y} um 8 Uhr verschickt"
            if neu.erinnerung_kanal == "ics":
                pfad = erinnerung.ics_speichern(titel, neu.abreise, neu.erinnerung_tage, text, f"abreise_{neu.schluessel}")
                erinnerung.ics_oeffnen(pfad)
                return f"Kalenderdatei erstellt: {pfad.name}"
        except Exception as exc:              # noqa: BLE001 – Outlook fehlt/blockiert: dann im Dashboard
            neu.erinnerung_kanal, neu.erinnerung_id = "app", ""
            return f"Outlook nicht erreichbar ({exc}) – die Erinnerung erscheint stattdessen unter Termine"
        return f"Erinnerung am {am:%d.%m.%Y} unter Termine"
    finally:
        if com:
            import pythoncom

            pythoncom.CoUninitialize()


def erinnerung_setzen(schluessel: str, an: bool, tage: int, kanal: str) -> str:
    personen, _ = anreiseliste.laden()
    p = next((x for x in personen if x.schluessel == schluessel), None)
    if p is None:
        raise ValueError("Nur Personen aus der Anreiseliste haben eine Abreise-Erinnerung.")
    if an and p.abreise is None:
        raise ValueError("Erst eine Abreise eintragen – dann lässt sich daran erinnern.")
    neu = replace(p, erinnerung_tage=int(tage) if an else None, erinnerung_kanal=kanal if an else "")
    if (neu.erinnerung_tage, neu.erinnerung_kanal) == (p.erinnerung_tage, p.erinnerung_kanal):
        raise ValueError("Die Erinnerung ist schon so eingestellt – nichts geändert.")
    neu.erledigt = False
    meldung = _erinnerung_abgleichen(p, neu)
    _schritt("Abreise-Erinnerung", lambda: anreiseliste.person_speichern(neu, p.schluessel), [anreiseliste.DATEI])
    return meldung



# ---- Archiv: frühere Anreisen mit Zuordnungen (0.49) -------------------------------------------------------------
# Personen und Zuweisungen werden nie automatisch gelöscht – die normale Auswahl zeigt nur ab 3 Tagen bzw. 12 Monaten
# zurück. Das Archiv sucht über jeden Zeitraum. Zimmer: eigene Planung › Gebäudeplan (gleicher Name, Zeitraum überlappt)
# › Zimmerhistorie.

@dataclass
class ArchivZeile:
    anreise: date
    name: str
    gruppe: str
    massnahme: str
    von: date
    bis: date
    zimmer: str           # kurz, z. B. „2-301“ – "" = keins bekannt
    quelle: str           # Planung | Gebäudeplan | Historie | ""


def _ueberlappt(a_von: date, a_bis: date, b_von: date, b_bis: date) -> bool:
    return a_von <= b_bis and b_von <= a_bis


def archiv(stand: zp.Planstand, von: date, bis: date, text: str = "") -> list[ArchivZeile]:
    """Alle Personen mit Anreise im Zeitraum (beide Tage eingeschlossen), nach Anreise und Name; ``text`` filtert nach
    Name, Maßnahme, Gruppe oder Zimmer."""
    from . import historie_kern as hk

    nach_name: dict[str, list] = {}
    for zid, bs in stand.lage.belegungen.items():
        for b in bs:
            if b.name:
                nach_name.setdefault(b.name.strip().lower(), []).append((zid, b))
    try:
        hist = hk.alle()
    except Exception:                      # noqa: BLE001 – Historie ist Zusatz
        hist = []
    erg = []
    for b in stand.bedarf:
        anr = b.liste_anreise or b.von
        if not (von <= anr <= bis):
            continue
        zimmer, quelle = "", ""
        if z := stand.zugewiesen(b.schluessel):
            zimmer = suche_kern.zimmer_heute(stand.lage, b.schluessel, b.name, z["zimmer"], b.von, b.bis, bis)   # 0.97
            zimmer, quelle = kurz(zimmer), "Planung"
        elif treffer := [zid for zid, x in nach_name.get(b.name.strip().lower(), []) if _ueberlappt(x.von, x.bis, b.von, b.bis)]:
            zimmer, quelle = kurz(treffer[0]), "Gebäudeplan"
        elif treffer := [h for h in hist if h.name.strip().lower() == b.name.strip().lower()
                         and _ueberlappt(date.fromisoformat(h.von), date.fromisoformat(h.bis), b.von, b.bis)]:
            zimmer, quelle = kurz(treffer[0].zimmer), "Historie"
        erg.append(ArchivZeile(anr, b.name, GRUPPE_KURZ.get(b.gruppe, b.gruppe), b.massnahme or "", b.von, b.bis, zimmer, quelle))
    if t := text.strip().lower():
        erg = [z for z in erg if any(t in s.lower() for s in (z.name, z.massnahme, z.gruppe, z.zimmer))]
    return sorted(erg, key=lambda z: (z.anreise, z.name.lower()))


def archiv_html(zeilen: list[ArchivZeile], von: date, bis: date) -> str:
    from html import escape as e

    tage: dict[date, list[ArchivZeile]] = {}
    for z in zeilen:
        tage.setdefault(z.anreise, []).append(z)
    teile = []
    for tag, zs in tage.items():
        teile.append(f"<h2>Anreise {WT[tag.weekday()]} {tag:%d.%m.%Y} ({len(zs)})</h2><table><tr><th>Name</th><th>Gruppe</th>"
                     "<th>Maßnahme</th><th>Zeitraum</th><th>Zimmer</th><th>laut</th></tr>"
                     + "".join(f"<tr><td>{e(z.name)}</td><td>{e(z.gruppe)}</td><td>{e(z.massnahme)}</td>"
                               f"<td>{z.von:%d.%m.%y} – {z.bis:%d.%m.%y}</td><td>{e(z.zimmer or '–')}</td><td>{e(z.quelle)}</td></tr>"
                               for z in zs) + "</table>")
    return (f"<html><head><meta charset='utf-8'><title>Anreisen {von:%d.%m.%Y} – {bis:%d.%m.%Y}</title><style>"
            "body{font-family:Segoe UI,Arial,sans-serif;font-size:12px;margin:18px} h1{font-size:17px} h2{font-size:13px;margin:16px 0 4px}"
            "table{border-collapse:collapse;width:100%} th,td{border-bottom:1px solid #ccc;padding:3px 6px;text-align:left}"
            "th{font-weight:600;color:#444}</style></head><body>"
            f"<h1>Frühere Anreisen {von:%d.%m.%Y} – {bis:%d.%m.%Y} · {len(zeilen)} Personen</h1>"
            + ("".join(teile) or "<p>Keine Anreisen in diesem Zeitraum.</p>") + "</body></html>")


def archiv_excel(zeilen: list[ArchivZeile], pfad) -> int:
    import openpyxl
    from openpyxl.styles import Font

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Anreisen"
    ws.append(["Anreise", "Name", "Gruppe", "Maßnahme", "von", "bis", "Zimmer", "laut"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for z in zeilen:
        ws.append([z.anreise, z.name, z.gruppe, z.massnahme, z.von, z.bis, z.zimmer, z.quelle])
    for spalte, breite in zip("ABCDEFGH", (11, 28, 9, 16, 11, 11, 9, 12)):
        ws.column_dimensions[spalte].width = breite
    for row in ws.iter_rows(min_row=2):
        for c in (row[0], row[4], row[5]):
            c.number_format = "DD.MM.YYYY"
    wb.save(pfad)
    return len(zeilen)


def archiv_speichern(stand: zp.Planstand, von: date, bis: date, text: str = "") -> tuple[str, object]:

    zs = archiv(stand, von, bis, text)
    from . import export_ziel as ez

    name = f"Anreisen_{von:%Y-%m-%d}_bis_{bis:%Y-%m-%d}.xlsx"
    pfad = ez.speichern(name, lambda p: archiv_excel(zs, p), "Exporte")
    return f"{len(zs)} Personen als Excel gespeichert{ez.hinweis(pfad, name, 'Exporte')}", pfad
