"""Befehlssuche (0.71) in Strg+K – wie „Was möchten Sie tun?“ in Office. Rein, ohne NiceGUI.

Die Befehle kommen aus dem Menüband (jede Schaltfläche, Datei, Titel- und Statusleiste) – damit findet die Suche immer
genau das, was es im Band gibt – plus Aktionen, die nur in Seiten stecken (Neuer Termin, Neuer Mieter …). Dazu:
* Zimmernummer + Stichwort („2-408 Mangel“) → Zimmerkarte, dort Mangel, Sperre, Verlauf;
* eine Frage („Wie viele Zimmer sind im Dezember frei?“) → direkt an „Schnellauskunft“;
* sonst als letzter Vorschlag: „Als Auftrag an die Assistenz“.

Ziele: ("seite", seite, ansicht, zustand) · ("aktion", name) · ("panel", seite, ansicht, name) · ("frage", text) ·
("auftrag", text) · ("zimmer", kurzcode)
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


@dataclass
class Befehl:
    titel: str
    icon: str
    ziel: tuple
    bereich: str = ""                         # z. B. „Zimmer & Haus“ – wo es im Menüband steht
    worte: tuple = ()                         # weitere Suchwörter (Synonyme)
    taste: str = ""
    zusatz: str = field(default="")


# Zusätzliche Suchwörter je Ziel – was Kolleginnen und Kollegen tippen würden
WORTE = {
    ("anreisen", "zuteilen"): ("zimmer zuteilen", "zuweisen", "vorschläge", "anreise", "belegen", "einchecken"),
    ("anreisen", "personen"): ("teilnehmer", "tn", "leute", "neu", "personen"),
    ("anreisen", "abreisen"): ("auszug", "abreise", "auschecken", "schlüssel zurück"),
    ("anreisen", "eintragen"): ("rios", "rios-daten", "belegungssystem", "trägersystem", "übertragen", "abtippen", "abtipp", "eintragen"),
    ("zimmer", "uebersicht"): ("frei", "freie zimmer", "belegung", "gebäude", "kacheln", "karten", "raster"),
    ("zimmer", "zeitstrahl"): ("zeitstrahl", "gantt", "wochen", "zeitachse"),
    ("zimmer", "liste"): ("tabelle", "excel", "zimmerliste"),
    ("zimmer", "maengel"): ("mängel", "defekt", "kaputt", "fm", "hausmeister", "reparatur", "unbewohnbar"),
    ("zimmer", "qr"): ("qr", "qr-code", "meldung per handy", "forms", "gast meldet", "scannen"),
    ("zimmer", "aenderungen"): ("verlauf", "historie", "wer hat", "protokoll", "änderungen"),
    ("reinigung", "liste"): ("putzen", "sauber", "reinigungsliste"),
    ("reinigung", "last"): ("vorschau", "vorschau 6 wochen", "planung reinigung"),
    ("reinigung", "facility"): ("prüfungen", "checks", "wartung"),
    ("termine", "liste"): ("termine", "wiedervorlage", "erinnerung", "frist"),
    ("termine", "monat"): ("kalender", "monat"),
    ("assistenz", "auftraege"): ("auftrag", "ki", "assistent", "assistenz"),
    ("assistenz", "mails"): ("mail", "e-mail", "outlook", "posteingang"),
    ("assistenz", "fragen"): ("fragen & zahlen", "frage", "zahlen", "auskunft", "wie viele"),
    ("auswertung", "belegung"): ("kennzahlen", "überblick", "lage", "auslastung", "personentage"),   # 1.41
    ("auswertung", "prognose"): ("vorhersage", "zukunft", "präsentation", "forecast"),
    ("auswertung", "massnahmen"): ("neuanmeldungen", "kurse", "startwelle", "wirtschaftsplan"),
    ("auswertung", "zimmer"): ("engpass", "knapp", "kapazität"),
    ("steuerung", None): ("steuerung", "renovierung", "budget", "finanzen", "leitung", "vorhaben"),
    ("mieter", None): ("mietvertrag", "vertrag", "miete"),
    ("daten", None): ("import", "importieren", "daten & import", "einlesen", "hochladen", "pivot", "anreiseliste laden", "gebäudeplan"),
    ("einstellungen", "stammdaten"): ("zimmer anlegen", "stammdaten", "betten"),
    ("einstellungen", "sicherung"): ("backup", "sichern", "wiederherstellen", "sicherung", "version", "neuigkeiten"),
    ("einstellungen", "benutzer"): ("benutzer", "konten", "benutzerverwaltung", "mitarbeiter anlegen", "zugang", "rechte"),
    ("inventar", None): ("möbel", "gegenstand", "ausstattung", "lager"),
    ("heute", None): ("start", "heute", "tagesübersicht", "posteingang", "dashboard", "aufgaben", "übersicht"),
    "drucken": ("print", "ausdrucken", "liste drucken", "schilder", "schlüsselliste"),
    "exportieren": ("export", "excel", "pdf", "csv", "tabelle", "speichern unter", "herunterladen", "zwischenablage"),
    "optionen": ("einstellungen", "farbe", "farben", "schrift", "design", "theme", "layout"),
    "konto": ("abmelden", "anmelden", "passwort", "konto", "benutzer wechseln", "ausloggen"),
    "hilfe": ("anleitung", "tastenkürzel", "erste schritte", "f1", "?"),
    "neuigkeiten": ("glocke", "meldungen", "benachrichtigungen"),
    "chat": ("chat", "unterhalten", "kollegen fragen", "plaudern", "teams"),
    "automatisierung": ("power automate", "qr einrichten", "forms", "automatik"),
    "standort": ("goslar", "bad pyrmont", "weser-ems", "wechseln"),
    "rueckgaengig": ("undo", "zurück", "strg+z"),
    "aktualisieren": ("neu laden", "refresh"),
    "modus": ("dunkel", "hell", "nachtmodus", "dark"),
    "dichte": ("kompakt", "eng", "mehr zeilen"),
    "vollbild": ("fullscreen", "groß"),
    "zoom:+": ("größer", "vergrößern", "zoom"),
    "zoom:-": ("kleiner", "verkleinern", "zoom"),
    "zoom:100": ("normal", "100", "zoom zurücksetzen"),
}

# Aktionen, die nicht im Band stehen: (Titel, Symbol, Ziel, Suchwörter, Bereich)
EXTRA = [
    ("Neuer Termin", "event", ("panel", "termine", "liste", "termin_neu"), ("termin anlegen", "wiedervorlage anlegen",
                                                                          "erinnerung"), "Zimmer & Haus → Kalender"),
    ("Neuer Mieter / Mietvertrag", "person_add", ("panel", "mieter", "mieter", "mieter_neu"), ("mieter anlegen", "vertrag anlegen",
                                                                                           "mietvertrag neu"), "Anreisen → Gäste & Mieter"),
    ("Neuer Gast (auch Doppelzimmer)", "person_add", ("panel", "mieter", "gaeste", "gast_neu"),
     ("gast anlegen", "hospitant", "besuch", "doppelzimmer", "begleitperson"), "Anreisen → Gäste & Mieter"),
    ("Wochenblatt drucken", "print", ("panel", "reinigung", "liste", "wochenblatt"), ("aushang", "hausmeister", "wochenplan"),
     "Zimmer & Haus → Reinigung"),
    ("QR-Codes am Zimmer (Meldung per Handy)", "qr_code_2", ("panel", "zimmer", "qr", "qr"),
     ("qr", "qr-code", "etikett", "aufkleber", "forms", "umfrage", "scannen"), "Zimmer & Haus → QR-Meldungen"),
    ("Notfallliste drucken", "emergency", ("panel", "zimmer", "uebersicht", "notfall"),
     ("notfall", "evakuierung", "feuer", "brand", "feueralarm", "sammelplatz", "wer ist im haus", "anwesend"),
     "Zimmer & Haus → Zimmerübersicht"),
    ("Notfallliste automatisch speichern", "schedule", ("panel", "zimmer", "uebersicht", "notfall_ablage"),
     ("brandmeldeliste", "brandmelde", "notfallliste speichern", "wöchentlich speichern", "automatisch speichern",
      "brandschutz"), "Zimmer & Haus → Zimmerübersicht → Mehr"),
    ("Wiederkehrende Erinnerungen", "schedule", ("panel", "termine", "liste", "routinen"),
     ("routine", "wiederkehrend", "fm-liste", "fm liste", "erinnerung jede woche", "jeden montag", "erinnern"),
     "Kalender → Wiederkehrende Erinnerungen"),
    ("Gebäudeplan prüfen (Zahl wie in RIOS?)", "fact_check", ("panel", "zimmer", "uebersicht", "gp_pruefen"),
     ("auslastung", "rios zahl", "zahl stimmt nicht", "gebäudeplan prüfen", "personen im haus", "belegung zählen"),
     "Zimmer & Haus → Zimmerübersicht → Mehr"),
    ("Aufgaben-Center", "task_alt", ("aktion", "aufgaben"), ("aufgaben", "to do", "offen"), "Taste A"),
    ("Optionen", "settings", ("aktion", "optionen"), ("optionen", "darstellung", "design", "farbe", "schrift"),
     "Datei → Konto → Optionen"),                       # 1.39: nicht mehr als eigener Eintrag unter Datei
    ("Optionen: Farben", "palette", ("aktion", "optionen:farben"), ("farbschema", "akzentfarbe"), "Datei → Konto → Optionen"),
    ("Optionen: Diagramme", "insert_chart", ("aktion", "optionen:diagramme"), ("diagrammtyp", "säulen", "linie"),
     "Datei → Konto → Optionen"),
    ("Optionen: Schrift & Zoom", "format_size", ("aktion", "optionen:anzeige"), ("schriftart", "schriftgröße"),
     "Datei → Konto → Optionen"),
]

ZIMMER_RE = re.compile(r"\b(\d(?:\.\d)?)\s*-\s*([A-Za-z]?\d{2,3})\b")
ZIMMER_WORTE = {"mangel": "Mangel melden", "defekt": "Mangel melden", "kaputt": "Mangel melden", "sperr": "Sperre",
                "renov": "Sperre / fertig renoviert", "reinig": "Reinigung", "verlauf": "Verlauf", "schild": "Zimmerschild",
                "frei": "Belegung", "wer": "Bewohner", "bewohner": "Bewohner", "karte": "Zimmerkarte"}
FRAGE_WORTE = ("wie viele", "wieviele", "wie viel", "wann", "welche", "wer ", "gibt es", "wo ", "warum", "wie hoch")


def norm(text: str) -> str:
    """Kleinbuchstaben, ohne Akzente; Umlaute bleiben gleichwertig zu ae/oe/ue/ss."""
    t = text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).replace("­", "")


def katalog(ansichten: dict, leitung: bool = True) -> list[Befehl]:
    from . import menueband as mb

    erg: list[Befehl] = []
    gesehen: set = set()

    def dazu(titel: str, icon: str, ziel: tuple, bereich: str, worte: tuple = ()):
        schluessel = (ziel[0], ziel[1], ziel[2] if len(ziel) > 2 else None,
                      repr(sorted(ziel[3].items())) if len(ziel) > 3 and isinstance(ziel[3], dict) else "")
        if schluessel in gesehen or not ziel:
            return
        gesehen.add(schluessel)
        erg.append(Befehl(titel.replace("­", ""), icon, ziel, bereich, worte))

    for r in mb.reiter(ansichten, leitung):
        for g in r.gruppen:
            for p in g.punkte:
                for q in [p] + p.menue + p.auswahl:                    # 2.0: auch die Auswahl hinter einem Knopf
                    if not q.ziel:
                        continue
                    if q.ziel[0] == "seite":
                        _s, seite, ans, zustand = q.ziel
                        if seite == "heute":
                            ans = None
                        titel = q.text if q is p or not p.menue else f"{p.text} · {q.text}"
                        worte = WORTE.get((seite, ans), ()) + (WORTE.get((seite, None), ()) if ans else ())
                        dazu(titel, q.icon, q.ziel, f"{r.titel} → {g.titel}", worte)
                    elif q.ziel[0] == "aktion" and not q.ziel[1].startswith(("layout:", "farbe:", "dg_legende:")):
                        titel = q.text if q is p or not p.menue else f"{p.text}: {q.text}"
                        dazu(titel, q.icon if q.icon not in ("haken", "radio_button_unchecked") else "tune", q.ziel,
                             f"{r.titel} → {g.titel}", WORTE.get(q.ziel[1], ()))
    for liste, bereich in ((mb.DATEI, "Datei"), (mb.TITELLEISTE, "Titelleiste"), (mb.STATUSLEISTE, "Statusleiste")):
        for p in liste:
            if p.ziel:
                worte = WORTE.get(p.ziel[1], ()) if p.ziel[0] == "aktion" else WORTE.get((p.ziel[1], p.ziel[2]), ())
                titel = {"zoom:100": "Zoom 100 %", "zoom:+": "Vergrößern (Zoom)", "zoom:-": "Verkleinern (Zoom)"}.get(
                    p.ziel[1], p.text)
                dazu(titel, p.icon or "crop_free", p.ziel, bereich, worte)
    from . import seitenmenue as sm                          # 5.0: was es nur in der Seitenleiste gibt

    for p in sm.HAUPT:
        for t in p.tabs:
            for x in t.ansichten:
                dazu(t.text if len(t.ansichten) == 1 else x.text, "p:einstellungen", x.ziel, p.text, (t.text,))
    for titel, icon, ziel, worte, bereich in EXTRA:
        dazu(titel, icon, ziel, bereich, worte)
    return erg


def _punkte(b: Befehl, woerter: list[str], ganz: str) -> int:
    titel = norm(b.titel)
    alles = " ".join([titel, norm(b.bereich)] + [norm(w) for w in b.worte])
    if not all(w in alles for w in woerter):
        return 0
    p = 10
    if titel.startswith(ganz):
        p += 60
    elif ganz in titel:
        p += 40
    if any(norm(w) == ganz or norm(w).startswith(ganz) for w in b.worte):
        p += 30
    p += sum(8 for w in woerter if re.search(rf"\b{re.escape(w)}", titel))
    return p


def suchen(text: str, befehle: list[Befehl], anzahl: int = 6) -> list[Befehl]:
    ganz = norm(text.strip())
    woerter = [w for w in ganz.split() if w]
    if not woerter:
        return []
    bewertet = sorted(((s, i, b) for i, b in enumerate(befehle) if (s := _punkte(b, woerter, ganz))),
                      key=lambda x: (-x[0], x[1]))
    return [b for _s, _i, b in bewertet[:anzahl]]


def vorschlaege(befehle: list[Befehl]) -> list[Befehl]:
    """Leere Eingabe: die häufigsten Befehle (wie die Vorschläge in Office)."""
    wunsch = [("seite", "anreisen", "zuteilen"), ("seite", "heute", None), ("seite", "zimmer", "uebersicht"),
              ("panel", "termine", "liste"), ("aktion", "drucken"), ("aktion", "hilfe"), ("aktion", "optionen")]
    erg = []
    for w in wunsch:
        for b in befehle:
            if b.ziel[:len(w)] == w or (w[0] == "seite" and w[1] == "heute" and b.ziel[:2] == ("seite", "heute")
                                        and b.ziel[3].get("heute_ansicht") == "postfach"):
                erg.append(b)
                break
    return erg


def zimmer_befehl(text: str, zimmer_ids=None) -> tuple[str, str] | None:
    """„2-408 Mangel“ → ("2-408", "Mangel melden"); nur mit einem Stichwort (sonst greift die normale Zimmersuche).
    1.61: mit ``zimmer_ids`` auch für andere Standorte („A 103 Mangel“, „a103 sperren“) – über
    ``standort_kern.zimmer_aus_text``; Rückgabe dann die Kurzform des Zimmers."""
    m = ZIMMER_RE.search(text)
    if m:
        rest, code = norm(ZIMMER_RE.sub(" ", text)), f"{m.group(1)}-{m.group(2).upper()}"
    elif zimmer_ids:
        from .standort_kern import kurz, zimmer_aus_text

        woerter = text.split()
        code = rest = None
        for n in (3, 2, 1):                            # „A 202 R“, „A 103“, „a103“
            for i in range(len(woerter) - n + 1):
                zid = zimmer_aus_text(zimmer_ids, " ".join(woerter[i:i + n]))
                if zid:
                    code, rest = kurz(zid), norm(" ".join(woerter[:i] + woerter[i + n:]))
                    break
            if code:
                break
        if not code:
            return None
    else:
        return None
    for stamm, was in ZIMMER_WORTE.items():
        if stamm in rest:
            return code, was
    return None


def ist_frage(text: str) -> bool:
    t = norm(text.strip())
    return len(t) >= 8 and (t.endswith("?") or any(t.startswith(norm(w)) or f" {norm(w)}" in f" {t}" for w in FRAGE_WORTE))
