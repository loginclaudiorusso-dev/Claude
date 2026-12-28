"""Hilfe (0.68): kurze Erklärung je Seite und Ansicht, erste Schritte, Tastenkürzel. Rein, ohne NiceGUI.
Geöffnet mit F1, dem „?“ in der Titelleiste oder Strg+K – immer passend zur gerade offenen Seite."""

from __future__ import annotations

# Seite → (Titel, Kurzbeschreibung, [Punkte]); optional je Ansicht eigene Punkte in ANSICHT
SEITEN = {
    "leitung": ("Kennzahlen", "Sechs Zahlen und ein Verlauf für die Unternehmensleitung.", [      # 5.0
        "Oben Monat, Quartal oder Jahr und den Standort wählen. Der Trend vergleicht mit dem Zeitraum davor.",
        "Belegungsquote: belegte von nutzbaren Zimmern je Nacht. Gesperrte Zimmer zählen nicht mit, der Abreisetag auch nicht.",
        "Erlöse: Preisliste und Mieten, netto. Ergebnis: Erlöse minus Reinigungskosten.",
        "„keine Daten“ heißt: Für diesen Zeitraum wurde noch nicht aufgezeichnet – es ist keine Null.",
    ]),
    "heute": ("Übersicht · Cockpit", "Die Startseite: was heute ansteht, Nachrichten und offene Aufgaben.", [
        "Die Zahlen oben (Anreisen, Abreisen, Reinigung, nicht nutzbare Zimmer) sind Knöpfe – ein Klick springt zur "
        "passenden Stelle.",
        "Links „Überblick heute“, die Nachrichten am Standort und die Aufgaben nach Dringlichkeit; rechts liest und "
        "erledigt man den gewählten Eintrag („Was ist zu tun?“).",
        "„Später“ blendet eine Aufgabe bis morgen aus. Neue Nachricht und Mail an FM stehen unter „Mehr“.",
    ]),
    "anreisen": ("Anreisen", "Personen der Anreiselisten ein Zimmer geben – nach denselben Regeln wie im Hauptprogramm.", [
        "Oben die Anreise wählen; je Person das Zimmer in der Zeile wählen. Grün ist der passende Vorschlag.",
        "„Alle Vorschläge übernehmen“ (in der Aufgabe im Cockpit) teilt alle grünen Vorschläge auf einmal zu. "
        "Gespeichert wird sofort.",
        "Im Menü ⋯ der Seite: Anreiseliste, Schlüsselliste und Zimmerschilder drucken.",
    ]),
    "zimmer": ("Zimmer & Haus", "Alle Zimmer mit Belegung, Sperren und Mängeln.", [
        "Jedes Zimmer hat genau einen Zustand: frei, geplant, belegt oder nicht nutzbar (gesperrt oder wegen eines "
        "Mangels unbewohnbar – gestreift). Zusammen ergeben sie alle Zimmer.",
        "Dazu zwei Markierungen, die auf jedem Zustand liegen können: „nicht bezugsfertig“ (Besen: Reinigung offen – "
        "zuteilen geht trotzdem) und „mit Mangel“ (!).",
        "Ein Zimmer anklicken öffnet die Zimmerkarte: Bewohner, Verlauf, Mängel, Sperre.",
        "Eine Sperre (z. B. Renovierung) lässt sich in der Zimmerkarte früher beenden („fertig renoviert ab …“).",
        "Filter oben (Tag, Haus, frei/belegt/gesperrt) wirken sofort.",
    ]),
    "reinigung": ("Reinigung", "Was vor dem nächsten Einzug gereinigt werden muss.", [
        "Erledigtes abhaken – die Liste ist auf allen PCs gleich.",
        "„Reinigungsvorschau“ zeigt die Last je Woche. Die Facility-Checks (Prüfgänge der Haustechnik) stehen unter "
        "Zimmer & Haus › Schäden.",
    ]),
    "hilfsmittel": ("Hilfsmittel", "Eigenes Programm (über „Programme“ oben rechts): Geräte, Ausgabe, Rückgabe.", [
        "„Start“ zeigt, was zu tun ist: überfällige Rückgaben, Bedarf laut Anreiseliste, Reservierungen, Aufbereitung "
        "nach der Rückgabe und fällige Prüfungen – mit dem passenden Knopf daneben.",
        "Jedes Gerät hat eine Inventarnummer (HM-…). „Ausgeben“ nimmt automatisch das freie Gerät mit der niedrigsten "
        "Nummer; der Ausgabebeleg lässt sich zum Unterschreiben drucken.",
        "Nach der Rückgabe geht ein Gerät in die Aufbereitung (reinigen/desinfizieren) – „Aufbereitet“ macht es wieder "
        "verfügbar.",
        "Zurück zum Internat: „Programme“ → INNternat.",
    ]),
    "gebaeudereinigung": ("Gebäudereinigung", "Eigenes Programm für alle Standorte (über „Programme“ oben rechts): "
                          "Raumbuch, Tickets, Reklamationen, Abrechnung.", [
        "Erst unter „Raumbuch“ die Kalkulationsmappe einlesen – Blätter „<Gebäude> R“ und „Raumgruppen_Bezeichnungen“. "
        "Gebäude werden über den Namensanfang einem Standort zugeordnet (Einstellungen).",
        "Reklamation: Frist 24/48 h. Ist sie abgelaufen, wird beim nächsten Öffnen verwarnt (Nachfrist), danach greift "
        "der Malus – mit festgehaltener Berechnung (Fläche ÷ LKZ × Stundensatz).",
        "„Unterhaltsreinigung nicht erbracht“ und „Ticket nicht erbracht“ ziehen den Betrag in der Abrechnung ab, solange "
        "die Reklamation weder erfüllt noch storniert ist.",
        "Zurück zum Internat: „Programme“ → INNternat.",
    ]),
    "termine": ("Kalender", "Termine und Wiedervorlagen – mit Erinnerung als Windows-Meldung.", [
        "Neue Termine über „Neuer Termin“; fällige erscheinen auch im Cockpit. Liste oder Monat: Umschalter über der Liste.",
    ]),
    "assistenz": ("KI-Assistent", "Aufträge, Outlook-Mails und Fragen an die Daten.", [
        "„Schnellauskunft“ beantwortet Fragen wie „Wie viele Plätze sind im November frei?“.",
    ]),
    "mieter": ("Mieter", "Mieter und Mietverträge.", [
        "Vertragsnummern laufen je Jahr (z. B. 27-001); die Nummer lässt sich beim Bearbeiten ändern.",
        "Für Mieter gilt die Trennung nach Geschlecht bei den Zimmern in Haus 6 nicht.",
    ]),
    "auswertung": ("Auswertung", "Kennzahlen, Belegung und Prognosen – für alle Standorte.", [
        "Die Prognose zeigt den erwarteten Verlauf mit 80-%- und 95-%-Spanne; der „Backtest“ (Prognosegenauigkeit) zeigt, wie gut sie "
        "früher getroffen hätte. Beides steht in der Zeile unter dem Titel.",
        "Diagrammtyp, Legende und Elemente stehen in der Zeile unter dem Titel.",
    ]),
    "steuerung": ("Renovierung & Budget", "Renovierung, Zeitplan, Kapazität und Finanzen – für die Leitung.", [
        "Vorhaben anlegen, im Zeitplan einplanen und die Wirkung auf freie Zimmer prüfen.",
    ]),
    "daten": ("Daten einlesen", "Listen einlesen und den Datenstand prüfen.", [
        "Anreiselisten, Gebäudeplan und Pivot hier einlesen; das Programm zeigt, was neu ist.",
    ]),
    "inventar": ("Inventar", "Gegenstände je Zimmer und Haus.", ["Im Menü ⋯ der Seite: Inventarliste drucken."]),
    "einstellungen": ("Verwaltung", "Einstellungen, Zimmer-Stammdaten, Benutzer & Rechte, Sicherung.", [
        "Die Darstellung (Farben, Zoom, Schrift) steht unter Datei → Konto → Optionen.",
    ]),
}
ANSICHT = {
    ("anreisen", "personen"): ["Alle Personen der Anreiselisten; „neu“ zeigt, wer in den letzten 7 Tagen dazukam."],
    ("anreisen", "abreisen"): ["Abreisen im gewählten Zeitraum – mit Druck der Abreiseliste."],
    ("anreisen", "eintragen"): ["Buchungen, die im Programm geplant, aber noch nicht im Belegungssystem stehen. "
                                "„Kopieren“ legt die Zeilen in die Zwischenablage; danach abhaken. Der Abtipp-Modus "
                                "zeigt Eintrag für Eintrag (Tasten 1–6 kopieren ein Feld, E erledigt, N nächster)."],
    ("zimmer", "zeitstrahl"): ["Belegung über mehrere Wochen; gesperrt ist grau, Konflikte sind rot umrandet."],
    ("zimmer", "maengel"): ["Zimmer mit offenen Mängeln – FM-Auftrag per Mail oder Mängelbericht drucken."],
    ("zimmer", "qr"): ["Meldungen, die Gäste per QR-Code am Zimmer abgeschickt haben – oben „Verbindung prüfen“, "
                       "Klick auf eine Meldung öffnet rechts Zimmerinfo, Übernehmen und Verwerfen."],
    ("zimmer", "aenderungen"): ["Was im Zeitraum geändert wurde – Zuteilungen, Umzüge, Auszüge, Mängel – auch als Excel."],
    ("auswertung", "massnahmen"): ["Maßnahmenprognose: Neuanmeldungen je Startwelle (Winter/Sommer) oder Monat und Maßnahme, mit Prognose, Spanne und Abbruchquoten."],
    ("auswertung", "prognose"): ["Taste P startet die Präsentation (← → Schritt für Schritt, Esc beendet)."],
}
ERSTE_SCHRITTE = [
    ("Menü", "Links stehen die Hauptpunkte, darunter hat jede Seite höchstens eine Reihe Tabs. Rechts neben dem Titel wählt "
             "„Ansicht“ zwischen Darstellungen, „Mehr“ enthält Seltenes. „Programme“ oben rechts öffnet Hilfsmittel und "
             "Planung (Prognosen, Renovierung, Kosten je Zimmer)."),
    ("Suchen und Befehle", "Das Suchfeld oben (Strg+K) findet Personen, Zimmer, Seiten und Befehle – z. B. „drucken“, "
                           "„neuer Termin“, „abtippen“, „2-408 Mangel“ oder eine Frage wie „Wie viele Zimmer sind im "
                           "Dezember frei?“."),
    ("Rückgängig", "Jede Änderung lässt sich mit Strg+Z oder dem Pfeil oben zurücknehmen."),
    ("Automatisch gespeichert", "Es gibt kein „Speichern“: jede Änderung ist sofort gespeichert – auch für die "
                                "anderen PCs."),
    ("Benachrichtigungen", "Die Glocke oben rechts zeigt neue Meldungen; die Zahl verschwindet, wenn sie gelesen sind."),
    ("Darstellung", "Hell, Gedämpft oder Dunkel, Schriftgröße und Zeilenabstand stehen oben rechts im Konto-Menü; Farbton und "
                    "Weiteres unter Einstellungen → Allgemein → Optionen. Dort (und im Konto-Menü) steht auch die Wahl zwischen dem "
                    "Menü links und der Menüleiste oben wie in Word."),
    ("Standort", "Der Standort steht in der Kopfzeile – Klick wechselt ihn."),
]
TASTEN = [
    ("Strg+K", "Suchen"), ("Strg+Z", "Letzte Änderung zurücknehmen"), ("Strg+P", "Aktuelle Ansicht drucken"),
    ("F1", "Hilfe zur aktuellen Seite"), ("A", "Aufgaben-Center ein/aus"), ("Esc", "Panel oder Dialog schließen"),
    ("↑ ↓", "Aufgabe im Cockpit wählen"), ("L · S", "Aufgabe lösen · auf später legen (Cockpit)"),
    ("1–6 · E · N", "Abtipp-Modus: Feld kopieren · erledigt · nächster"), ("P", "Präsentation der Prognose"),
]


def fuer(seite: str, ansicht: str | None) -> tuple[str, str, list[str]]:
    titel, text, punkte = SEITEN.get(seite, ("Hilfe", "", []))
    return titel, text, ANSICHT.get((seite, ansicht or ""), []) + punkte


# Druckausgaben je Seite/Ansicht: (Text, Schlüssel) – die Oberfläche ruft die vorhandenen Druckfunktionen auf
DRUCK = {
    ("anreisen", "zuteilen"): [("Anreiseliste", "anreise"), ("Schlüsselliste", "schluessel"),
                               ("Zimmerschilder", "schilder")],
    ("anreisen", "abreisen"): [("Abreiseliste", "abreise")],
    ("reinigung", "liste"): [("Reinigungsliste", "reinigung"), ("Wochenblatt zum Aushängen", "wochenblatt")],
    ("zimmer", "uebersicht"): [("Zimmerliste mit Bewohnern", "zimmer_liste"), ("Zimmerliste ohne Namen", "zimmer_ohne"),
                               ("FM-Mängelbericht", "fm")],
    ("zimmer", "maengel"): [("FM-Mängelbericht", "fm")],
    # 1.61: fehlende Ansichten ergänzt
    ("zimmer", "liste"): [("Zimmerliste mit Bewohnern", "zimmer_liste"), ("Zimmerliste ohne Namen", "zimmer_ohne")],
    ("zimmer", "karten"): [("Zimmerliste mit Bewohnern", "zimmer_liste"), ("Zimmerliste ohne Namen", "zimmer_ohne")],
    ("inventar", "gegenstaende"): [("Inventarliste", "inventar")],
    ("inventar", "zimmer"): [("Inventarliste", "inventar")],
    ("inventar", "haeuser"): [("Inventarliste", "inventar")],
    ("mieter", "gaeste"): [("Gästeliste", "gaeste")],
}
# 1.61: im Notfall muss die Liste von überall erreichbar sein – nicht nur aus der Zimmerübersicht
IMMER = [("Notfallliste – wer ist im Haus?", "notfall")]


def druckausgaben(seite: str, ansicht: str | None) -> list[tuple[str, str]]:
    return DRUCK.get((seite, ansicht or ""), []) + IMMER
