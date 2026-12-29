"""1.75: Rechte je Benutzer – der Administrator legt per Häkchen fest, was jemand tun darf. Rein, ohne NiceGUI.

* **Katalog** (``RECHTE``): Was man im Programm ändern (oder bei „sehen“-Rechten öffnen) kann, in Gruppen.
* **Vorlagen** (``VORLAGEN``): Mitarbeiter/in (alles außer Verwaltung – wie bis 1.74), Leitung, Empfang/Pforte,
  Haustechnik, Nur lesen. Eine Vorlage belegt nur die Häkchen vor, danach lässt sich jedes Häkchen einzeln ändern.
* **Gespeichert** im Konto (``rechte``). Fehlt es (Konten bis 1.74), gilt die Vorlage „Mitarbeiter/in“ – also genau wie
  bisher. Administratoren dürfen immer alles. Ohne eingerichtete Konten ist alles erlaubt (wie bisher).
* **Wirkung:** beim Speichern (``pruefen`` – jede Änderung über ``Ansicht.aendern`` wird über ``recht_fuer`` einem Recht
  zugeordnet) und beim Öffnen von Seiten mit „sehen“-Recht (``seite_erlaubt``; Menüband blendet sie aus).
* Die Rechte schützen das Programm, nicht die Dateien im Netzwerkordner – das tut die Ordnerfreigabe.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Recht:
    key: str
    text: str
    gruppe: str
    hilfe: str = ""


RECHTE: list[Recht] = [
    # 1.90: Bereiche – bestimmen, welche Registerkarten jemand sieht (statt eines Umschalters)
    Recht("operativ", "Bereich Operativ – Tagesgeschäft", "Bereiche",
          "Übersicht, Anreisen, Zimmer & Haus, Belegung, Reinigung, Hilfsmittel"),
    Recht("strategisch", "Bereich Strategisch – Steuerung", "Bereiche",
          "Registerkarte „Steuerung“: Belegungsprognose, Maßnahmenprognose, Kosten je Zimmer, Renovierung"),
    Recht("zuteilen", "Zimmer zuteilen, umziehen, Belegung ändern", "Belegung",
          "Zuteilen, Zimmerwechsel, Umzüge, Vorschläge übernehmen, gleiche Person verbinden"),
    Recht("anreisen", "Anreisen und Abreisen bearbeiten", "Belegung",
          "Personen anlegen/ändern, Nichtanreise, Gruppen, UWT zuteilen, Erinnerungen"),
    Recht("blocken", "Zimmer für Gruppen blockieren", "Belegung", "Kontingente ohne Namen anlegen und auflösen"),
    Recht("haus", "Aktuell im Haus: Abwesenheiten und Schlüssel", "Belegung",
          "Abwesenheiten (auch für ganze Kurse), Schlüssel ausgeben und zurücknehmen"),
    Recht("mieter", "Mietverträge anlegen, ändern, kündigen", "Mieter",
          "Neuer Vertrag, Verlängern, Ändern, Unterlagen, Kündigung, Checkliste"),
    Recht("mieter_akte", "Mieter-Akte öffnen und Dateien ablegen", "Mieter", "Unterlagen je Mietvertrag"),
    Recht("teilnehmer_akte", "Teilnehmer-Akte öffnen und Dateien ablegen", "Belegung",
          "Dateianhänge je Teilnehmer/in (Zimmerkarte, Person in den Anreisen)"),
    Recht("reinigung", "Reinigung abhaken und planen", "Haus & Technik", "Reinigungsliste, einzelne Reinigungen"),
    Recht("maengel", "Mängel, defekte Zimmer, FM-Aufträge, QR-Meldungen", "Haus & Technik",
          "Mangel setzen/beheben, FM-Mail, QR-Meldungen übernehmen, Aushänge"),
    Recht("inventar", "Inventar und Gästezimmer pflegen", "Haus & Technik", "Gegenstände, Gästezimmer"),
    Recht("nachrichten", "Nachrichten und Mails schreiben", "Kommunikation", "Standort-Nachrichten, Mails übernehmen"),
    Recht("auswertung", "Auswertung und Prognose sehen", "Steuerung", "Belegungs- und Maßnahmenprognose, Auswertung"),
    Recht("planung", "Maßnahmen, Renovierung, Szenarien ändern", "Steuerung",
          "Maßnahmen-Prognose, Renovierung & Budget, Vorhaben, Szenarien, Kennzahlen"),
    # 1.95/4.10: Gebäudereinigung – drei Rollen, jede schließt die vorige ein (gr_zugriff)
    Recht("gr_nutzer", "Gebäudereinigung: Nutzer – Tickets und Reklamationen", "Gebäudereinigung",
          "Anlegen, sehen, kommentieren, Status, Abnahme, Malus vorschlagen – ohne Beträge und Kosten"),
    Recht("gr_vorgesetzt", "Gebäudereinigung: Vorgesetzte/r – prüfen, Malus freigeben, Auswertung", "Gebäudereinigung",
          "Wie Nutzer, dazu Beträge, Reklamationen abschließen, Fristen verlegen, Malus freigeben/verwerfen, "
          "Kosten, Abrechnung, Auswertung"),
    Recht("gr_admin", "Gebäudereinigung: Admin – Raumbuch, Fristen, Malus-Katalog, Einstellungen", "Gebäudereinigung",
          "Wie Vorgesetzte/r, dazu Kalkulationsmappe einlesen, Turnus, Fristen (SLA), Malus-Katalog, Stundensatz"),
    Recht("daten", "Daten einlesen und abgleichen", "Verwaltung",
          "Pivot, Klassenstärken, UWT, Anreiselisten übernehmen, Austauschdatei"),
    Recht("einstellungen", "Einstellungen ändern", "Verwaltung",
          "Zahlen, Grenzen, Termine, Feiertage, Ampel – heikle Stammdaten bleiben beim Administrator"),
]
KEYS = [r.key for r in RECHTE]
NAMEN = {r.key: r.text for r in RECHTE}
# 4.10: bisherige Rechte der Gebäudereinigung → Rollen (gespeicherte Konten werden beim Lesen übernommen)
ALIAS = {"gr_bearbeiten": "gr_nutzer", "gr_kosten": "gr_vorgesetzt", "gr_raumbuch": "gr_admin"}
# höhere Rolle schließt die niedrigere ein
EINSCHLIESSEN = {"gr_admin": ("gr_vorgesetzt", "gr_nutzer"), "gr_vorgesetzt": ("gr_nutzer",)}

VORLAGEN: dict[str, tuple[str, list[str]]] = {
    # 1.91: ohne Verwaltung (Daten einlesen, Einstellungen) – die Registerkarte „Verwaltung“ ist dann ausgeblendet
    # 5.2: „Daten einlesen“ gehört dazu (nur am eigenen Standort), Auswertung und Planung nicht mehr
    "mitarbeiter": ("Anwender/in (Tagesgeschäft am eigenen Standort)",
                    [k for k in KEYS if k not in ("strategisch", "auswertung", "planung", "einstellungen", "gr_vorgesetzt",
                                                  "gr_admin")]),
    "leitung": ("Leitung / GF (Steuerung und Überblick über das Tagesgeschäft)",
                ["operativ", "strategisch", "auswertung", "planung", "mieter_akte", "nachrichten", "blocken",
                 "teilnehmer_akte", "gr_vorgesetzt"]),
    "empfang": ("Empfang / Pforte (Tagesbetrieb)", ["operativ", "anreisen", "haus", "teilnehmer_akte", "reinigung", "maengel", "nachrichten"]),
    "haustechnik": ("Haustechnik (Reinigung, Mängel, Inventar)", ["operativ", "reinigung", "maengel", "inventar",
                                                                  "gr_nutzer"]),
    # 4.10: Rollen der Gebäudereinigung
    "gr_nutzer": ("Gebäudereinigung – Nutzer (Tickets und Reklamationen)", ["operativ", "gr_nutzer"]),
    "gr_vorgesetzt": ("Gebäudereinigung – Vorgesetzte/r (prüfen, Malus, Auswertung)", ["operativ", "gr_vorgesetzt"]),
    "gr_admin": ("Gebäudereinigung – Admin (Fristen, Katalog, Raumbuch)", ["operativ", "gr_admin"]),
    "lesen": ("Nur lesen", ["operativ"]),
}
STANDARD = "mitarbeiter"

# Welche Änderung braucht welches Recht – nach Modul der Aktion (ohne Eintrag: keine Prüfung)
MODUL_RECHT = {
    "kern": "zuteilen", "zimmer_kern": "zuteilen", "gleiche_person": "zuteilen", "mietbindung": "zuteilen",
    "gleiche_person_ui": "zuteilen", "rios_abgleich_kern": "zuteilen", "dz_einzeln_kern": "zuteilen", "cockpit_kern": "zuteilen",
    "anreisen_kern": "anreisen", "anreise_checkliste": "anreisen", "serien_kern": "anreisen", "absage_kern": "anreisen", "abreise_kern": "anreisen", "seite_assistenz": "anreisen",
    "kontingent_kern": "blocken",
    "gebaeudereinigung_kern": "gr_nutzer", "gr_malus": "gr_nutzer",
    "haus_kern": "haus", "haus_ui": "haus", "schluessel_kern": "haus", "kurs_abwesenheit": "haus",
    "mieter_kern": "mieter", "mieter_checkliste": "mieter", "kuendigung_kern": "mieter", "mieter_akte": "mieter_akte",
    "teilnehmer_akte": "teilnehmer_akte",
    "qr_meldungen_kern": "maengel", "hausordnung_kern": "maengel",
    "seite_inventar": "inventar", "gaeste_kern": "inventar",             # Termine/Wiedervorlagen: für alle
    "nachrichten_kern": "nachrichten",
    "massnahmen_kern": "planung", "renovierung_kern": "planung", "vorhaben_kern": "planung", "bestand_kern": "planung",
    "bestand_prognose": "planung", "steuerung_kern": "planung", "zimmerkosten_kern": "planung", "zimmer_zusatz_kern": "planung",
    "daten_kern": "daten", "austausch_dienst": "strategisch", "seite_daten": "daten",
    "seite_einstellungen": "einstellungen", "feiertage_kern": "einstellungen", "regeln_kern": "einstellungen",
}
NAME_RECHT = (("reinigung", "reinigung"), ("renovierung", "planung"), ("mangel", "maengel"), ("fm_", "maengel"), ("facility", "maengel"),
              ("mieter_mail", "mieter"), ("einstellung_setzen", "einstellungen"))

# Seiten, die man nur mit einem „sehen“-Recht öffnet: (Seite, Ansicht oder None für alle) → Recht
SEITEN_RECHT = {("leitung", None): "leitung", ("einstellungen", None): "einstellungen",            # 5.0, 5.2
                ("einstellungen", "benutzer"): "admin", ("einstellungen", "stammdaten"): "admin", ("daten", None): "daten",
                ("reinigung", "kosten"): "gr_vorgesetzt",
                ("auswertung", None): "auswertung", ("steuerung", None): "auswertung",
                # 4.10: Gebäudereinigung je Ansicht (gr_zugriff.ANSICHT_ROLLE)
                ("gebaeudereinigung", None): "gr_nutzer", ("gebaeudereinigung", "raumbuch"): "gr_vorgesetzt",
                ("gebaeudereinigung", "kosten"): "gr_vorgesetzt", ("gebaeudereinigung", "abrechnung"): "gr_vorgesetzt",
                ("gebaeudereinigung", "auswertung"): "gr_vorgesetzt",
                ("gebaeudereinigung", "einstellungen"): "gr_vorgesetzt"}


# 5.0: Rolle „Unternehmensleitung“ – genau eine Seite, kein Tagesgeschäft, keine Änderungen
LEITUNG = "leitung"


def nur_leitung(konto=None) -> bool:
    k = konto if konto is not None else _aktuell()
    return k is not None and getattr(k, "rolle", "") == LEITUNG


def vorlage(name: str) -> list[str]:
    return list(VORLAGEN.get(name, VORLAGEN[STANDARD])[1])


def bereinigt(rechte) -> list[str]:
    s = {ALIAS.get(r, r) for r in (rechte or [])}
    return [k for k in KEYS if k in s]


def _einschliessen(s: set[str]) -> set[str]:
    for k, dazu in EINSCHLIESSEN.items():
        if k in s:
            s |= set(dazu)
    return s


def von_konto(k) -> set[str]:
    """Rechte eines Kontos (Administrator: alle; ohne gespeicherte Rechte: Vorlage „Mitarbeiter/in“)."""
    if k is None or getattr(k, "admin", False):
        return set(KEYS)
    if getattr(k, "rolle", "") == LEITUNG:              # 5.0: sieht nur die Kennzahlen, ändert nichts
        return set()
    if getattr(k, "rolle", "") == "vorgesetzt":         # 4.12: alles – am eigenen Standort (Konto-Standorte)
        return _einschliessen(set(KEYS) - {"gr_admin"})
    r = getattr(k, "rechte", None)
    s = set(vorlage(STANDARD) if r is None else bereinigt(r))
    if r is not None and not {"operativ", "strategisch"} & set(r):      # Konten bis 1.89: Bereiche ableiten
        s.add("operativ")
        if "auswertung" in s:
            s.add("strategisch")
    return _einschliessen(s)


def passende_vorlage(rechte) -> str:
    s = set(bereinigt(rechte))
    return next((n for n, (_t, ks) in VORLAGEN.items() if set(ks) == s), "")


def _aktuell():
    """Angemeldetes Konto – ohne Konten ist niemand angemeldet (dann alles erlaubt). Liest keine Datei (schnell)."""
    from . import benutzer_kern as bk

    return bk.aktuell()


def _gesperrt(konto) -> bool:
    """5.2: Konten sind eingerichtet, aber niemand ist angemeldet."""
    from . import benutzer_kern as bk

    return konto is None and bk.gesperrt()


def darf(recht: str | None, konto=None) -> bool:
    if _gesperrt(konto):
        return False
    if nur_leitung(konto):
        return recht == LEITUNG
    if recht in (LEITUNG, "admin"):                     # Kennzahlen: Unternehmensleitung, Strategisch (5.2), Administrator
        k = konto if konto is not None else _aktuell()
        return k is None or bool(getattr(k, "admin", False)) or (recht == LEITUNG and getattr(k, "rolle", "") == "vorgesetzt")
    if not recht:
        return True
    recht = ALIAS.get(recht, recht)
    k = konto if konto is not None else _aktuell()
    if k is None:
        return True                    # ohne Konten (oder noch nicht angemeldet) wie bisher
    return recht in von_konto(k)


def pruefen(recht: str | None, konto=None) -> None:
    if not darf(recht, konto):
        raise ValueError(f"Dafür fehlt Ihnen das Recht „{NAMEN.get(recht, recht)}“ – bitte den Administrator fragen.")


KARTEN_RECHT = {"vorschlaege": "zuteilen", "konflikte": "zuteilen", "reinigung": "reinigung", "termin": None}


def recht_fuer(aktion, *args) -> str | None:
    """Welches Recht braucht diese Änderung? (Attribut ``recht`` an der Funktion › Karten-Knopf › Name › Modul.)"""
    r = getattr(aktion, "recht", None)
    if r:
        return r
    f = getattr(aktion, "func", aktion)                 # functools.partial
    name = getattr(f, "__name__", "") or ""
    if name == "ausfuehren" and args and isinstance(args[0], str):   # 1.78: Hauptknopf einer Cockpit-Karte
        return KARTEN_RECHT.get(args[0].partition(":")[0], "zuteilen")
    for teil, recht in NAME_RECHT:
        if teil in name:
            return recht
    modul = (getattr(f, "__module__", "") or "").rsplit(".", 1)[-1]
    return MODUL_RECHT.get(modul)


# 1.90: Belegung und Zimmer-Engpässe sind Tagesgeschäft (Registerkarte „Belegung“) – ohne „sehen“-Recht erlaubt
SEITEN_FREI = {("auswertung", "belegung"), ("auswertung", "lage"), ("auswertung", "zimmer")}


def bereiche(konto=None) -> set[str]:
    """Welche Bereiche (operativ, strategisch) jemand sieht. Ohne Konten/Administrator: beide."""
    if _gesperrt(konto) or nur_leitung(konto):
        return set()
    erg = {b for b in ("operativ", "strategisch") if darf(b, konto)}
    return erg or {"operativ"}


def verwaltung_sichtbar(konto=None) -> bool:
    """1.91: Registerkarte „Verwaltung“ nur für Administratoren und wer Daten einlesen oder Einstellungen ändern darf."""
    k = konto if konto is not None else _aktuell()
    if _gesperrt(konto):
        return False
    if k is None or getattr(k, "admin", False):
        return True
    if nur_leitung(k):
        return False
    return bool({"daten", "einstellungen"} & von_konto(k))


def seite_erlaubt(seite: str, ansicht: str | None = None, konto=None) -> bool:
    if _gesperrt(konto):
        return False
    if nur_leitung(konto):
        return seite == LEITUNG
    from . import standort_schutz

    if not standort_schutz.seite_erlaubt(seite, ansicht, konto):      # 5.2: zeigt alle Standorte zusammen
        return False
    if (seite, ansicht) in SEITEN_FREI:
        return True
    r = SEITEN_RECHT.get((seite, ansicht)) or SEITEN_RECHT.get((seite, None))
    return darf(r, konto)
