"""5.0: Die neue Navigation – höchstens sechs Hauptpunkte in der Seitenleiste, darunter höchstens eine Reihe Tabs.

Rein (ohne NiceGUI). Jede Funktion hat genau einen Ort. Was jemand nicht darf, wird ausgeblendet – nicht ausgegraut:
:func:`menue` liefert nur, was das Konto öffnen darf (``rechte_kern.seite_erlaubt`` + Bereiche + Rollen).

* **Punkt** (Seitenleiste) → **Tab** → **Ansicht**: verschiedene Darstellungen desselben Inhalts (Zimmer als Übersicht,
  Liste, Plan) sind eine Auswahl in der Werkzeugzeile, kein eigenes Menü.
* **mehr**: seltene Aktionen des Tabs unter „Mehr“.
* „Programme“ (oben rechts): Hilfsmittel, Planung (Prognosen, Renovierung, Kosten je Zimmer), für Administratoren auch
  die Kennzahlen der Unternehmensleitung."""

from __future__ import annotations

from dataclasses import dataclass, field

from .menueband import A, S


@dataclass(frozen=True)
class Ansicht:
    text: str
    ziel: tuple                    # S(seite, ansicht)


@dataclass(frozen=True)
class Tab:
    key: str
    text: str
    ansichten: tuple[Ansicht, ...]
    mehr: tuple = ()               # (Text, Symbol, Ziel, Hinweis)
    recht: str = ""                # zusätzlich zum Seiten-Recht


@dataclass(frozen=True)
class Punkt:
    key: str
    text: str
    symbol: str                    # Material-Symbol
    tabs: tuple[Tab, ...]
    unten: bool = False            # abgesetzt am unteren Rand


@dataclass(frozen=True)
class Programm:
    key: str
    text: str
    symbol: str
    hinweis: str
    punkte: tuple[Punkt, ...] = field(default_factory=tuple)


def _t(key: str, text: str, *ansichten, mehr=(), recht="") -> Tab:
    return Tab(key, text, tuple(Ansicht(t, z) for t, z in ansichten), tuple(mehr), recht)


HAUPT: tuple[Punkt, ...] = (
    Punkt("dashboard", "Dashboard", "space_dashboard", (
        _t("dashboard", "Dashboard", ("Dashboard", S("heute", heute_ansicht="postfach")), mehr=(
            ("Neue Nachricht", "campaign", A("nachricht_neu"), "Nachricht an alle am Standort"),
            ("Mail an FM", "mail", A("fm_mail"), "Mail an das Facility-Management über Outlook"),
            ("Aktuell im Haus", "groups", A("im_haus"), "Wer ist heute im Haus – mit Notfallliste"),
            ("Abwesenheiten", "luggage", A("abwesenheiten"), "Heimfahrt, Urlaub, Krankenhaus"),
            ("Kurs abwesend", "event_busy", A("kurs_abwesend"), "Abwesenheit für einen ganzen Kurs"),
            ("Schlüssel", "key", A("schluessel_ausgabe"), "Schlüssel ausgeben und zurücknehmen"))),)),
    Punkt("belegung", "Belegung & Gäste", "bed", (
        _t("anreisen", "Anreisen", ("Zimmer zuteilen", S("anreisen", "zuteilen")), ("Abreisen", S("anreisen", "abreisen")),
           ("Abgleich mit RIOS", S("anreisen", "eintragen")), mehr=(
               ("Wiederkehrende Anreise", "event_repeat", A("serie"), "Personen, die in festen Abständen kommen"),
               ("Gruppe blockieren", "block", A("kontingent"), "Zimmer reservieren, auch ohne Namen"),
               ("Abgleich", "sync_alt", A("abgleich"), "RIOS, Schlüsselliste und Zimmerkontrollliste vergleichen"),
               ("Zimmer: RIOS und INNternat", "compare_arrows", A("rios_abgleich"), "Wer laut RIOS woanders wohnt"),
               ("Gleiche Person?", "people", A("gleiche_person"), "Ähnliche Namen bestätigen"))),
        _t("zimmer", "Zimmer & Etagen", ("Übersicht", S("zimmer", "uebersicht")), ("Liste", S("zimmer", "liste")),
           ("Belegungsplan", S("zimmer", "zeitstrahl")), ("Engpässe", S("auswertung", "zimmer")),
           ("Belegung im Zeitraum", S("auswertung", "belegung")), ("Kalender", S("termine", "liste")),
           ("Inventar", S("inventar", "gegenstaende")), mehr=(
               ("Feiertage", "celebration", A("feiertage"), "Feiertage und Schließzeiten"),
               ("Änderungsverlauf", "history", S("zimmer", "aenderungen"), "Wer hat wann was geändert"))),
        _t("personen", "Mieter & Teilnehmer", ("Teilnehmende", S("anreisen", "personen")), ("Mieter", S("mieter", "mieter"))),
        _t("gruppen", "Gästegruppen", ("Gruppen", S("mieter", "gruppen")), ("Einzelne Gäste", S("mieter", "gaeste"))))),
    Punkt("reinigung", "Reinigung & Tickets", "cleaning_services", (
        _t("tickets", "Tickets & Reklamationen", ("Tickets", S("gebaeudereinigung", "tickets")),
           ("Reklamationen", S("gebaeudereinigung", "reklamationen")), ("QR-Meldungen", S("zimmer", "qr")),
           ("Defekte Zimmer", S("zimmer", "maengel")), ("Überblick", S("gebaeudereinigung", "start"))),
        _t("plaene", "Reinigungspläne", ("Reinigungsliste", S("reinigung", "liste")), ("Vorschau 6 Wochen", S("reinigung", "last")),
           ("Facility-Checks", S("reinigung", "facility"))),
        _t("malus", "Malus-Freigabe", ("Prüfen und freigeben", S("gebaeudereinigung", "malus")),
           ("Auswertung", S("gebaeudereinigung", "auswertung")), recht="gr_vorgesetzt"))),
    Punkt("kosten", "Reinigungskosten", "payments", (
        _t("kosten", "Reinigungskosten", ("Einzelposten", S("reinigung", "kosten")),
           ("Kostenermittlung Liegenschaft", S("gebaeudereinigung", "kosten")), recht="gr_vorgesetzt"),)),
    Punkt("assistent", "Assistent", "auto_awesome", (
        _t("assistent", "Assistent", ("Schnellauskunft", S("assistenz", "fragen")), ("Aufträge", S("assistenz", "auftraege")),
           ("Outlook-Mails auswerten", S("assistenz", "mails"))),)),
    Punkt("einstellungen", "Einstellungen", "settings", (
        _t("allgemein", "Allgemein", ("Einstellungen", S("einstellungen", "allgemein")),
           ("Sicherung & Verlauf", S("einstellungen", "sicherung")),
           ("Gebäudereinigung", S("gebaeudereinigung", "einstellungen")), recht="einstellungen"),
        _t("preise", "Preise & Tarife", ("Preise", S("einstellungen", "preise")), recht="einstellungen"),
        _t("daten", "Daten & Zimmer", ("Daten einlesen", S("daten")), ("Zimmer-Stammdaten", S("einstellungen", "stammdaten")),
           ("Raumbuch", S("gebaeudereinigung", "raumbuch")), recht="daten"),
        _t("benutzer", "Benutzer", ("Benutzer & Rechte", S("einstellungen", "benutzer")), recht="admin")), unten=True),
)

LEITUNG = (Punkt("kennzahlen", "Kennzahlen", "query_stats", (_t("kennzahlen", "Kennzahlen", ("Kennzahlen", S("leitung"))),)),)

PROGRAMME: tuple[Programm, ...] = (
    Programm("hilfsmittel", "Hilfsmittel", "medical_services", "Ausgabe, Rückgabe, Bedarf und Bestand", (
        Punkt("hm_start", "Übersicht", "space_dashboard", (_t("hm_start", "Übersicht", ("Übersicht", S("hilfsmittel", "uebersicht")),
              mehr=(("Neues Gerät", "add_box", A("hm_geraet_neu"), "Gerät mit Inventarnummer anlegen"),
                    ("Reservieren", "event", A("hm_reservieren"), "Für einen Termin vormerken"),
                    ("Ausgeben", "output", A("hm_ausgeben"), "An eine Person ausgeben"))),)),
        Punkt("hm_geraete", "Geräte", "inventory_2", (_t("hm_geraete", "Geräte", ("Geräte", S("hilfsmittel", "geraete"))),)),
        Punkt("hm_ausgaben", "Ausgaben", "assignment_ind", (_t("hm_ausgaben", "Ausgaben", ("Ausgaben", S("hilfsmittel", "ausgaben"))),)),
        Punkt("hm_bedarf", "Bedarf", "playlist_add_check", (_t("hm_bedarf", "Bedarf", ("Bedarf", S("hilfsmittel", "bedarf"))),)),
        Punkt("hm_handy", "Handy & Etiketten", "qr_code_2", (_t("hm_handy", "Handy & Etiketten", ("Handy", S("hilfsmittel", "handy"))),)))),
    Programm("planung", "Planung", "insights", "Prognosen, Renovierung und Kosten je Zimmer", (
        Punkt("pl_prognose", "Belegungsprognose", "trending_up", (_t("pl_prognose", "Belegungsprognose", ("Prognose", S("auswertung", "prognose"))),)),
        Punkt("pl_massnahmen", "Maßnahmenprognose", "school", (_t("pl_massnahmen", "Maßnahmenprognose",
              ("Maßnahmen", S("auswertung", "massnahmen", mn_ansicht="neu"))),)),
        Punkt("pl_renovierung", "Renovierung & Budget", "construction", (
            _t("pl_ueberblick", "Überblick", ("Überblick", S("steuerung", "cockpit"))),
            _t("pl_vorhaben", "Vorhaben", ("Vorhaben", S("steuerung", "vorhaben"))),
            _t("pl_zeitplan", "Zeitplan & Kapazität", ("Zeitplan", S("steuerung", "zeitplan"))),
            _t("pl_finanzen", "Finanzen", ("Finanzen", S("steuerung", "finanzen"))),
            _t("pl_annahmen", "Annahmen", ("Annahmen", S("steuerung", "grundlagen"))))),
        Punkt("pl_kosten", "Kosten je Zimmer", "request_quote", (_t("pl_kosten", "Kosten je Zimmer",
              ("Kosten je Zimmer", A("zimmerkosten"))),)))),
    Programm("kennzahlen", "Kennzahlen", "query_stats", "Ansicht der Unternehmensleitung", LEITUNG),
)

# Unteransichten derselben Seite, die kein eigener Eintrag sind → zu welchem Eintrag sie gehören
GEHOERT_ZU = {("zimmer", "karten"): ("zimmer", "uebersicht"), ("zimmer", "aenderungen"): ("zimmer", "uebersicht"),
              ("anreisen", "checkliste"): ("anreisen", "zuteilen"), ("termine", "monat"): ("termine", "liste"),
              ("inventar", "zimmer"): ("inventar", "gegenstaende"), ("inventar", "haeuser"): ("inventar", "gegenstaende"),
              ("auswertung", "lage"): ("auswertung", "belegung"), ("gebaeudereinigung", "abrechnung"): ("reinigung", "kosten")}
AKTION_RECHT = {"zimmerkosten": "planung"}                      # 5.2: Aktionen, die mehr als das Tagesgeschäft zeigen
STANDARD = {"heute": None, "daten": None, "leitung": None}


def _darf(recht: str, konto) -> bool:
    from . import rechte_kern as rk

    if not recht:
        return True
    if recht == "admin":
        k = konto if konto is not None else rk._aktuell()
        return k is None or bool(getattr(k, "admin", False))
    return rk.darf(recht, konto)


def _ziel_erlaubt(ziel: tuple, konto) -> bool:
    from . import rechte_kern as rk

    if ziel[0] != "seite":
        return rk.darf(AKTION_RECHT.get(ziel[1]) or "operativ", konto) and not rk.nur_leitung(konto)
    seite, ansicht = ziel[1], ziel[2]
    if seite in ("heute", "anreisen", "zimmer", "mieter", "termine", "inventar", "assistenz", "hilfsmittel", "reinigung") \
            and "operativ" not in rk.bereiche(konto):
        return False
    if seite == "daten" and not _darf("daten", konto):
        return False
    return rk.seite_erlaubt(seite, ansicht, konto)


def _filtern(punkte, konto) -> list[Punkt]:
    erg = []
    for p in punkte:
        tabs = []
        for t in p.tabs:
            if not _darf(t.recht, konto):
                continue
            an = tuple(x for x in t.ansichten if _ziel_erlaubt(x.ziel, konto))
            if an:
                tabs.append(Tab(t.key, t.text, an, tuple(m for m in t.mehr if _ziel_erlaubt(m[2], konto)), t.recht))
        if tabs:
            erg.append(Punkt(p.key, p.text, p.symbol, tuple(tabs), p.unten))
    return erg


def menue(konto=None) -> list[Punkt]:
    """Die Hauptpunkte, die dieses Konto sieht."""
    from . import rechte_kern as rk

    return _filtern(LEITUNG if rk.nur_leitung(konto) else HAUPT, konto)


def programme(konto=None) -> list[Programm]:
    from . import rechte_kern as rk

    if rk.nur_leitung(konto):
        return []
    erg = []
    for p in PROGRAMME:
        if p.key == "planung" and "strategisch" not in rk.bereiche(konto):
            continue
        if ps := _filtern(p.punkte, konto):
            erg.append(Programm(p.key, p.text, p.symbol, p.hinweis, tuple(ps)))
    return erg


def _trifft(ziel: tuple, seite: str, ansicht: str | None) -> bool:
    return ziel[0] == "seite" and ziel[1] == seite and (ziel[2] is None or ziel[2] == ansicht)


def ort(seite: str, ansicht: str | None, konto=None) -> tuple[str, Punkt | None, Tab | None, Ansicht | None]:
    """Wo liegt die offene Seite? (Programm-Schlüssel oder "", Punkt, Tab, Ansicht)."""
    seite, ansicht = GEHOERT_ZU.get((seite, ansicht), (seite, ansicht))
    for prog, punkte in (("", menue(konto)), *((p.key, p.punkte) for p in programme(konto))):
        for p in punkte:
            for t in p.tabs:
                for x in t.ansichten:
                    if _trifft(x.ziel, seite, ansicht):
                        return prog, p, t, x
    return "", None, None, None


def alle_ziele() -> set[tuple]:
    """(Seite, Ansicht) aller Einträge – für die Prüfung, dass nichts verloren geht."""
    erg = set()
    for punkte in (HAUPT, *(p.punkte for p in PROGRAMME)):
        for p in punkte:
            for t in p.tabs:
                erg |= {(x.ziel[1], x.ziel[2]) if x.ziel[0] == "seite" else ("aktion", x.ziel[1]) for x in t.ansichten}
                erg |= {(m[2][1], m[2][2]) if m[2][0] == "seite" else ("aktion", m[2][1]) for m in t.mehr}
    return erg
