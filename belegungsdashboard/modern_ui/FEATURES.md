# INNternat – Feature-Liste (neue Oberfläche, Version 5.2)

Desktop-Programm zur Belegungs- und Zimmerplanung eines Internats mit mehreren Häusern (Reha-Teilnehmende,
Umschüler/UWT, Mieter). Neue Oberfläche in Python/NiceGUI (eigenes Fenster per pywebview), läuft lokal unter Windows;
Fachlogik und Daten teilt sie mit dem bisherigen PySide6-Programm. Alles läuft offline, die KI ist optional.

## Darstellung Menüband (wie Office)
- Vormerkungs-Mails: Outlook-Tabellen mit Leerzeilen zwischen den Zellen, Outlook-Sonderzeichen (1.10)
- Übersicht: Zimmerfilter im Menüband (Einzel-/Doppelzimmer, Tier, Bad über Flur, Boden, Gruppe …), Rest ausgegraut; gewählter Tag als Anreise beim Anlegen (1.11)
- Zeitplan-Gantt lesbar (Zeitraum/Zimmer an jedem Balken); Diagrammtyp „Automatisch/Linie/Fläche/Säulen“ für alle Diagramme; „Zurück“ nach Sprung Prognose → Maßnahmen (1.12)
- Symbole aus einem Guss: keine Dopplungen im selben Menüband, 18 neue Fluent-Symbole, Prüfung per Test (1.13)
- Steuerung rechnet genauer: Kostenspanne mit gemeinsamem Preisfaktor, A vor B vor C, Szenario auch auf Pipeline, defekte Betten im Engpass, Abgleich Betten/Teilnehmende (1.14)
- Cockpit (neu): Kennzahlen, Renovierungs-Karten an/ab mit Monat, Diagramm Decke gegen Bedarf, Übernehmen (1.16)
- Vorhaben: Stand als eine Leiste mit Lücken-Hinweis (1.17); Cockpit: Vorschau beim Überfahren in Kacheln und Diagramm (1.18)
- Cockpit: Wenn-dann im Diagramm – Monat anklicken, Wert eintragen, Abweichung klingt mit gemessener Beharrung ab (1.19)
- Cockpit ersetzt das alte Cockpit; Diagramm „Freie Betten“ oder „Bedarf & Decke“ mit Optionen im Menüband, Klartext je Monat; Teilnehmer-Prognose: Zugänge in Hauptmaßnahmen zum Starttermin (1.20)
- Austauschdatei wird im Export-Ordner gespeichert, Explorer zeigt sie an (1.20.1)
- Anreisen: Schalter „Doppelzimmer einzeln“ je Anreise – UWT wohnen allein, gespeicherte Paare werden aufgelöst (1.21)
- Austausch: unveränderte Einträge werden aus der Datei übernommen, alle Konflikte per Knopf, UWT-Blöcke/DZ-Liste reisen mit (1.21.1)
- Vorjahresvergleich je Tag: Prognose ab dem Stichtag, Tageswerte im Tooltip (Vorjahr gleicher Wochentag), 95-%-Band (1.22)
- Suche zeigt nach Zimmerwechsel nur das neue Zimmer; ƒx-Rechenweg der Prognose mit Statistik (Quantile, σ, Kovarianz); Diagramm-Optionen nur, wo sie wirken (1.23)
- RVL und RVT getrennte Gruppen; künftige Neuanmeldungen/Zugänge als „angemeldet + erwartet = gesamt“ (1.24)
- Teilnehmer-Prognose: ƒx-Rechenweg der Simulation (Verbleibskurve, Angemeldete, Übergänge, Erfahrung, Median/Spanne) (1.25)
- Prüfbericht: Prognose bei Stichtag am Monatsende korrigiert, Mehrplatz-Sperre mit Fencing, Optimieren prüft auf frischem Stand, Druckdateien und Protokoll aufgeräumt (1.26)
- Sicherer Start: kein Doppelstart auf demselben PC, Prüfung der Python-Version, Startfehler als Meldungsfenster mit Protokollauszug (1.27)
- Mängel per QR-Code: Etiketten je Zimmer drucken (Forms-Link mit Zimmernummer), Antworten aus Forms/OneDrive automatisch einlesen, prüfen und als Mangel übernehmen, Aufgabe auf Heute, Windows-Meldung (1.28)
- Wartbarkeit: ruff (F, B) sauber, ein Darstellungsmodell, große Dateien fachlich aufgeteilt, Tests nach Themen – ohne Funktionsänderung (1.29)
- Start im eigenen Fenster repariert: Doppelstart-Prüfung nur im Hauptprozess (1.29.1)
- QR-Meldungen mit Prüfcode: erkennt, wenn ein Gast die Zimmernummer im Formular ändert, und nimmt das Zimmer vom Etikett (1.30)
- QR-Meldungen als eigener Unterpunkt mit Fenster rechts je Meldung und Prüfanzeige „Verbindung prüfen“ (1.31)
- QR-Meldungen über Power Automate: je Antwort eine Mail mit festem Aufbau in einen eigenen Outlook-Ordner, INNternat liest ihn (1.32)
- Eine Installation für alle: Anmeldung mit Benutzerkonten (Windows-Konto oder Passwort), Rollen Administrator/Mitarbeiter, Standorte je Konto, Benutzerverwaltung (1.33)
- Eine Oberfläche: nur noch das Menüband, Symbole wahlweise klar (zweifarbig) oder farbig (realistischer); Leitstand und weitere Layouts entfernt (1.34)
- Ein Ordner für alle: Daten übernehmen auch mit „Vorhandene Daten ersetzen“ (gesichert, Konten bleiben); Reste der alten Oberflächen entfernt (1.35)
- Startseite wie Outlook (Überblick, Nachrichten, Aufgaben mit „Was ist zu tun?“), Nachrichten im Programm, Mail an FM als Outlook-Entwurf, Allergiker „Passt so“, deutlich schneller (1.36)
- Einstellungen je Person (reisen an jeden PC mit), Hinweis und Windows-Meldung bei neuen Nachrichten, Mail an FM direkt am Mangel (1.37)
- Mail an FM direkt über das eigene Outlook senden; Registerkarte Start aufgeräumt (1.38)
- Netzwerkordner mit portablem Python: PCs brauchen keine Python-Installation, Kopie je PC für schnellen Start (1.38.1)
- Navigation 2.0: sieben Bereiche (Übersicht, Anreisen, Zimmer & Haus, Planung, Auswertung, KI-Assistent, Verwaltung), Cockpit als eine Startseite, Kontext-Registerkarten nur bei Bedarf, eindeutige Namen mit Weiterleitung über die Suche, eigene Duotone-Piktogramme (1.39)
- Eigene Piktogramme auch in Kontext- und Werkzeugkarten (Bedeutungsfarben nur für Zustände), ruhigeres Cockpit, Start mit portablem Python unempfindlich gegen fremde Python-Einstellungen (1.40)
- Mail-Erkennung versteht Kurzmeldungen der Pforte (Schlüssel, Anreise heute/morgen, Gast/Hospitant → Zimmer vorschlagen, „Schlüssel bereitlegen“), optionale KI-Einschätzung; Kennzahlen in Belegung aufgegangen (1.41)
- Zimmerkacheln mit hohem Kontrast und Legende; „Heute geändert“ im Cockpit je Person mit Sprung zur Stelle und Ausblenden falscher Meldungen (1.42)
- Chat im Programm: Fenster unten rechts, Kanäle „Alle Standorte“ und je Standort, live, Zahl ungelesener Beiträge und Windows-Meldung (1.43)
- QR-Meldungen ohne Mail-Verbindung: Power Automate legt je Antwort eine Textdatei in OneDrive, INNternat liest den Ordner (1.44)
- QR-Ordner robust: ohne Kennzeile, einzeilig, Hinweis auf unlesbare Dateien; Platzhalter im Link unabhängig von Groß/klein (1.45)
- QR-Meldungen: „Übernehmen & an FM“ (Outlook, vorausgefüllt, Vermerk), Erledigte archivieren, Filter „Archiv“ (1.46)
- Start beendet eine ältere Version im Hintergrund; FM-Mail aus dem gemeinsamen Postfach; Cockpit-Postfach „Nur Zimmer-Mails“ (1.47)
- Mietvertrag gilt vor dem Gebäudeplan (Mieter-Zimmer fest), Hinweis bei Abweichung; Optionen „Mietvertrag verlängern“ und automatische Verlängerung (1.48)
- Bereich „Gäste & Mieter“: Gäste-Liste, „Neuer Gast“ mit Doppelzimmer (allein oder mit Begleitperson) und Zimmerwahl (1.49)
- Gast bearbeiten/entfernen (Begleitperson zieht mit), eigenes Logo als Programmsymbol, Ersteller in Statusleiste und „Über INNternat“ (1.50)
- Hausordnung per eigenem QR-Code bestätigen; gilt je Aufenthalt (nach Auszug wieder offen), Liste „Hausordnung offen“, von Hand bestätigen (1.51)
- Eigenes Logo in der Titelleiste und als Fenster-/Taskleistensymbol (1.51.1)
- Hausordnung und Internatsordnung als A4-Aushang mit QR-Code zum Dokument (1.52)
- Zimmer-Aushang (Mängel-QR + Ordnungen, Träger-Logo); EMR-Zimmer zeigen Bewohner statt „gesperrt“; echte Sperren rot (1.53)
- Postfach-Filter mit Zimmernummern und Bewohnernamen, Absender-Regeln; Mail im Programm lesen, beantworten, weiterleiten über Outlook (1.54)
- Mail an FM zum Mangel als vollständiger Auftrag (Zimmer, Lage, Dringlichkeit, gemeldet am, Zimmer heute, nächste Anreise als Frist), Sammelmail für mehrere markierte Mängel, Fehler sichtbar, „Text kopieren“ (1.55)
- Belegungsplan: Datum per Kalender wählen, Heatmap „Frei“ (welche Zimmer sind in 3/6/12 Monaten wie lange frei), ausführliche Legende der Flur-Heatmap (1.56)
- Postfach: Mail im Programm erkennen und Buchung übernehmen, Antwort mit Zimmer und Zeitraum vorbereitet (1.57)
- Belegungsprognose zählt alle Bewohner (UWT, Mieter); Dashboard-Diagramm für Laien mit festen Farben, 80-%-Band, Eng-Zone, ≤ 5 Beschriftungen; Maßnahme schnell ansehen (Menüband, Suchfeld, Strg+K); Linie und Suche in der Teilnehmer-Prognose (1.58)
- Szenarien: Diagramm schmal lesbar, Szenario-Kurve, X/zweiter Klick schließt, Rückblick-Knopf, zusätzliche Belegung (Mieter/Events) planen; wirtschaftliche Lage je Maßnahme; Versandprotokoll (1.59)
- FM-Ticketnummern (FM-JJJJ-NNNN) in Betreff und Text, suchbar mit Strg+K, Ticketliste und Status aus den Mängeln (1.60)
- Mails mit mehreren Gästehaus-Vormerkungen: je Zeile eine Buchung, fest/vorgemerkt, Zimmer gemeinsam vorgeschlagen (1.09)
- Maßnahmen-Auswahl wird übernommen, eigene Skala als Standard (1.08)
- Kontext-Reiter Maßnahmen einheitlich: Gruppe Ansicht links, Filter als flache Felder, Pflege & Wechsel direkt dahinter, Symbole mit zweitem Zeichen (1.07)
- Teilnehmer-Prognose nur Zugänge / nur Abgänge, Kurznamen (KBM), veraltete Maßnahmen aufräumen (wiederherstellbar), „Belegung des Internats“ ganz rechts (1.06)
- Austauschdatei altes ⇄ neues Programm (Anreisen, Abreisen, Zimmerplanung, Umzüge, Mietverträge) mit Prüfwerten, Konfliktwahl und Sicherung; Neuanmeldungen je Monat (1.05)
- Mail-Erkennung: Zeitraum mit „–“, Name aus Betreff, UWT, Anreise Sonntag; Outlook-Mail auch in Unterhaltungsansicht; Maßnahmen-Auswahl als Menü (1.04)
- Diagramme: dickere Linien, Vorjahr violett / Vorvorjahr orange statt grau, größere Legende überall (1.03)
- Postfach (Outlook-Ordner) unter den Aufgaben, Klick öffnet die Mail bzw. den Ordner in Outlook; Auswahlen im Band in einer Reihe bzw. in Spalten zu je drei (1.02)
- Alle Seiten mit Werkzeugen im eigenen Menüband-Reiter als Office-Gruppen, alle Menüpunkte groß, Abstände geprüft (1.01)
- Navigation: Menüband wie in Office ist Standard (0.92); als Option die Seitenleiste im Windows-Look (alle Ziele sichtbar, Zähler am Eintrag) – Titel- und Statusleiste bleiben (0.91)
- Kontext-Registerkarte „Diagrammentwurf“ wie in Excel (0.96): Daten (Standort, Netto/Brutto, Zeitraum), Diagramm, Darstellung, Typ inkl. Anteile, Elemente – die Schalter neben dem Diagramm stehen jetzt oben
- Bildschirmfoto (0.96): Statusleiste oder Strg+Umschalt+F → Zwischenablage + PNG unter Bilder\INNternat; „Ausschnitt“ öffnet das Windows-Ausschneidewerkzeug
- Werkzeuge der Seite im Menüband (0.99/1.0): Kontext-Registerkarte je Seite als Office-Gruppen mit großen Knöpfen (Prognose, Liste, Zuteilen, Zeitstrahl), gleiche Höhe wie das Menüband – nichts springt
- Symbole aus Microsoft Fluent 2 (1.0, MIT, offline): zweifarbig, eine Bibliothek, keine Doppelungen
- Zweifarbige Menüband-Symbole wie Microsoft 365 (0.99): Basissymbol + farbiger Akzent, keine Doppelungen, vier gleich große Zimmer-Ansichten
- Titelleiste mit Schnellzugriff (Rückgängig, Aktualisieren), Suchfeld und Standort
- Registerkarten je Arbeitsbereich (Start, Anreisen, Zimmer & Haus, Auswertung, Verwalten) mit sichtbaren Ansichten, jeder Befehl genau einmal; Kontext-Registerkarte „Diagramm“ mit Gruppenpfeil ↘; Punkt am Reiter der offenen Seite
- Statusleiste mit Kompakt, Vollbild, Hell/Dunkel und Zoom; Standort als Auswahl neben dem Programmnamen; Datei: Drucken, Importieren, Informationen & Sicherung, Optionen (inkl. Programm-Einstellungen, Oberfläche, „Leitung anzeigen“)
- Diagramme (0.75): groß, Höhe ziehbar (gemerkt), Diagramm ⇄ Tabelle, Kopieren, Klick → Werte und Berechnung im Detailpanel, ƒx Berechnung aus dem Kennzahlen-Katalog (Worte · Formel mit Werten · Grundlage), Engpass-Zone in der Prognose, Engpässe als Heatmap; Detailpanel-Breite ziehbar
- Design-Vorlagen (0.75): Petrol, Nordic Slate, Sand, Dunkel · Präsentation, Hoher Kontrast; Knopfstil Klar/Weich/Kontur/Kräftig, Symbolstil Linie/Gefüllt/Rund
- Arbeitsfläche aus einem Guss (0.74): EINE Kontextzeile (Titel → Kontext → Chips → Suche → Filter → ⋯ → Hauptaktion rechts), Tabellenzeilen 36/28/44 px (Komfort neu), Köpfe fest, Menüband einklappbar (Strg+F1), Detailpanel rechts angedockt (Liste bleibt bedienbar), Heute mit Sprung-Kacheln und 60/40-Aufteilung, eine Umriss-Symbolfamilie, feste Schriftskala, Null-Chips grau, Zahlen der Ansicht in der Statusleiste
- Arbeitsfläche: Kennzahlen als eine Chip-Zeile, Heute ohne doppelte Überschrift, Zimmervorschlag als 1-Klick-Knopf in der Zimmerspalte, eine Tagesauswahl in der Zimmer-Übersicht
- Seitenkopf ohne Doppeltes (Ansichts-Umschalter, Aufgaben, Datenstand); Titel nennt die Ansicht
- Befehlssuche (Strg+K): alle Befehle aus Menüband, Datei, Titel- und Statusleiste mit Synonymen, Aktionen wie Neuer Termin/Mieter, „2-408 Mangel“ → Zimmerkarte, Fragen direkt an Fragen & Zahlen, Aufträge an die Assistenz, Vorschläge bei leerem Feld
- Titelleiste mit Glocke (ungelesene Neuigkeiten) und Hilfe; Hilfe (F1) passend zur offenen Seite, Erste Schritte, Tastenkürzel
- Datei → Drucken: aktuelle Ansicht ohne Menüband (auch Strg+P) oder fertige Druckausgaben der Seite
- Statusleiste (Standort, offene/dringende Aufgaben, Datenstand, Version, Zoom − 100 % +); hell und dunkel
- Datei → Exportieren (0.73): Ansicht als PDF, angezeigte Tabellen als Excel (je Tabelle ein Blatt, gefiltert wie angezeigt) oder in die Zwischenablage, fertige Exporte der Seite
- Komplette Farbdesigns (0.72): Färbung „Nur Akzent“ oder „Ganzes Design“ (alle Flächen, Ränder, Texte im Farbton), Helligkeit Hell/Gedämpft/Dunkel (auch in der Statusleiste), Lesbarkeit automatisch geprüft
- Optionen wie in Office (Datei → Optionen): 12 Farbschemata, eigene Akzentfarbe (48 Felder oder Hex, automatisch lesbar), Titelleiste farbig/hell/dunkel, Zoom 50–200 %, Schriftart, Dichte, großes Menüband
- Diagrammtyp Linie/Fläche/Säulen für alle Verläufe, Glätten, Datenpunkte, Beschriftungen, Gitter, Legende, Animation – mit Vorschau

## Heute
- Heute als eine Seite (0.91): Aufgaben links (nur die dringendste gefüllt), nächste 7 Tage und freie Zimmer rechts, graue Chips; Aufgabe wählen → Detail mit „Zurück zur Übersicht“; ein Konfliktfall = ein Klick („6-301 zuweisen“)
- Tagesübersicht als einzige Ansicht (0.64, sachliche Überschriften 0.65): Kennzahlen, „Als Nächstes“ nummeriert mit direkter Aktion, nächste 7 Tage (bezugsfertig), freie Zimmer 5 Wochen mit EMR/DZ, Outlook-Vorschau (nur lesen)
- Postfach wie Outlook als Vertiefung („Fälle ansehen“, „Alle Aufgaben“, zurück zur Tageszentrale): links Aufgaben, rechts alle Fälle mit Einzel- und Sammelaktion; Erledigtes verschwindet, Pfeiltasten
- Schloss/Schlüssel defekt: FM-Auftrag mit Frist (nächster Einzug) statt Umplanen, solange die Anreise ≥ 3 Tage entfernt ist
- Aufgaben als Karten mit 1-Klick-Lösung („dringend“ / „als Nächstes“ / „zur Info“), „Später“ verschiebt auf morgen
- Karten anklickbar: alle betroffenen Fälle; Ausweichzimmer erst prüfen, nur Angehaktes umplanen
- Kennzahlen als Knöpfe (frei, belegt, ohne Zimmer, frei nach Planung, Mängel) mit Sprung zur passenden Stelle
- Frei nach Planung (5 Wochen, gesamt/EMR/Doppelzimmer mit Ampel), neue Personen (7 Tage), Anreisen und Abreisen
- Ein Kopf-Knopf für Aufgaben und Neuigkeiten: rote Zahl nur bei Dringendem, Punkt bei ungelesenen Neuigkeiten; Aufgaben-Center als Panel von rechts mit Neuigkeiten

## Anreisen
- Zimmer zuteilen mit grünem Vorschlag, Regeln (Geschlecht, Tier, Gruppe, EMR, Doppelzimmer) und Konfliktprüfung
- Personenangaben, Abreise-Erinnerung (Termin, Kalenderdatei, Outlook), Personen anlegen
- Bestimmtes Zimmer prüfen: warum nicht wählbar (wer/was im Weg ist) und von Hand zuweisen
- Mietvertrag nachträglich bearbeiten (Zimmer, Zeitraum, Name, Miete, Vertragsnummer …), Zimmerplan und Verlauf ziehen mit
- Vertragsnummer immer mit dem Jahr des Vertrags bzw. des Mietbeginns; Zimmer mit Bestätigung „trotzdem nehmen“
- Sperre laut Gebäudeplan früher beenden („fertig renoviert ab …“) mit Bestätigung, zurücknehmbar
- Mieter sind von der Männer-Regel (Haus 6, Bad über den Flur) ausgenommen
- Widerspruch Planung ↔ Gebäudeplan sichtbar, Zimmer bis zur Klärung geschützt, per Klick klären
- Gruppen: Hauptmaßnahme, vorbereitende Maßnahme, Assessment, EMR, UWT, Gast, Mieter (Details in der Bemerkung)
- Belegung optimieren (Tauschvorschläge), UWT automatisch zuteilen
- Abreiselisten, RIOS-Daten (was im Belegungssystem einzutragen ist), Anreise- und Schlüssellisten, Zimmerschilder, Excel
- Hinweise aus der Anreiseliste als Marken (Allergiker, Hilfsmittel, Begleitung); Allergiker-Etage (Haus 2, 1. OG) mit
  Vorrang für Allergiker (auch lange Maßnahmen), eigenem Vorschlag, Warnung und Meldung
- „x von y bezugsfertig“ je Anreisetag mit fehlenden Punkten und Vorbereitungsliste

- Archiv früherer Anreisen (Mehr → Archiv): beliebiger Zeitraum, Suche nach Name/Maßnahme/Gruppe/Zimmer, Zimmer laut Planung, Gebäudeplan oder Zimmerhistorie; Drucken und Excel

## Zimmer
- Zimmerzustände (0.70): frei, geplant, belegt, nicht nutzbar (schließen sich aus, zusammen = alle Zimmer) plus Markierungen „nicht bezugsfertig“ und „mit Mangel“ – einheitlich in Übersicht, Liste, Karten, Anreisen, Heute und Leitstand
- Zimmer hinzufügen, die im Gebäudeplan fehlen (Einstellungen → Zimmer-Stammdaten oder Zimmer → Bearbeiten); entfernen: selbst angelegte löschen, Zimmer aus dem Gebäudeplan auf „gehört nicht zum Internat“
- Änderungen je Zeitraum (Zuteilungen, Umzüge/Auszüge, Mängel) mit Excel-Export
- Übersicht als Kacheln je Haus/Etage, Stichtag wählbar, mehrere Kacheln kombinierbar, Filter nach Mangelart, Status „nicht bezugsfertig“
- Karten- und Listenansicht mit Filtern (Boden, Renovierung, Merkmale, Personengruppe, Mängel …)
- Zeitstrahl (2/4/8 Wochen); geplante Personen per Drag & Drop in ein anderes Zimmer, mit Regelprüfung
- Flur-Raster: je Flur und Woche die Zahl paralleler Abreisewellen (Ampel), Klick zeigt Wellen und Zimmer
- Zimmerkarte: Bewohner, Zimmer ändern, fest/geplant, Umzug planen, Mängel melden/beheben/unbewohnbar, Notizen mit Wiedervorlage
- Abbruch / vorzeitiger Auszug in der Zimmerkarte – Abreise überall gekürzt, Zimmer wird frei
- Nichtanreise in der Zimmerkarte: „Nicht angereist“ – Zimmer wird frei, Grund in der Bemerkung, Rückgängig möglich (0.89); bleibt auch nach neuem Import, unter Anreisen → Mehr zurücknehmbar (0.90)
- Übergabeprotokoll Einzug/Auszug je Bewohner: Inventar zum Abhaken, Zustand, bekannte Mängel, Schlüssel, Unterschriften (0.89)
- Notfallliste: wer ist laut Plan jetzt im Haus – je Haus eine Seite, nach Etage/Zimmer, Abhak-Spalte, Stand mit Uhrzeit (0.89); bestätigt und „nur geplant“ hart getrennt (0.90)
- Offene Reinigung zählt 60 Tage zurück; danach bezogene Zimmer gelten als gereinigt (0.89)
- Defekte Zimmer nach Dringlichkeit, FM-Bericht (Druck/Excel), Erledigte aus FM-Liste übernehmen
- Drucken und Excel je Auswahl mit „belegt bis / frei ab / frei bis / freie Tage“
- Zimmerhistorie: wer wann im Zimmer war; Suche findet auch ehemalige Bewohner
- Zimmerzustände kontrastreich (frei grün, belegt blau, geplant gestrichelt)

## Reinigung
- Reinigungsliste (heute/Woche) mit Abhaken – einzeln, je Flur oder je Haus –, Wochenblatt zum Aushängen,
  Facility-Checks nach langem Aufenthalt
- Vorschau der Reinigungslast für 6 Wochen je Tag und Haus mit Spitzentagen

## Termine
- Liste (fällig, demnächst, erledigt) und Monatskalender; Klick auf einen Tag legt einen Termin an
- Eigene Termine mit Erinnerung, automatische Termine aus Anreisen, Abreisen und UWT

## Assistenz
- „Diese Mail übernehmen“ (0.91): geöffnete bzw. markierte Outlook-Mail mit einem Klick übernehmen und erkennen
- Aufträge in normalen Sätzen (verstehen → prüfen → ausführen, mit Rückgängig)
- Mails einfügen oder aus Outlook holen, Person zuordnen, umsetzen
- Fragen zu den Zahlen; optional KI (Claude oder lokales Modell)

## Mieter
- Mietverträge, Hinweis auf bald endende Verträge, Mail-Entwurf
- Unterlagen als PDF/Word: Mietvertrag, Wohnungsgeberbestätigung, SEPA, Nebenabrede zur Verlängerung
- Flexible Mietverträge als Option (abweichende Textstellen in der Vorlage)
- Vertragsnummern fortlaufend, abgeglichen mit bisherigen Verträgen (Ordner bzw. zuletzt vergebene Nummer); doppelte gesperrt

## Auswertung
- Prognose: Kennzahlen und PDF über den gewählten Zeitraum, „Monate an der Warnschwelle“ (Schwellenprüfung), ab Monat 13 als fortgeschrieben markiert, Erklärungen sichtbar
- Lage, Belegung (Zeitraum, Personentage, Auslastung, Muster nach Wochentag und Saison)
- Belegung (0.93): Mieter aus Mietverträgen, Knöpfe Heute/Dieser Monat/Letzter Monat vom heutigen Tag aus, eigene Einfach-Ansicht
- Prognose als Executive-Dashboard: 12/24/36 Monate, 80/95-%-Bänder, Backtest
- Szenarien mit Schattenkurve (z. B. ±10 %, Kapazitätskürzung), Kontingente für UWT/Mieter
- Standorte parallel, Netto/Brutto, Präsentationsmodus, Export
- Diagramme für Laien in „Karte“ (0.95): drei Frage-Kacheln, Achse ab 0 mit „Voll“ und Warnzone, zwei Bänder, „Luft“-Pfeil, Backtest als eigene „Probe“, Tagesverlauf als gestapelte Säulen mit Wochenenden, SVG, 13 px
- Bänder deutlich (0.96): 80 % satt mit Kante, 95 % hell gestrichelt, im Dunkeln kräftiger – in Klassisch, Karte und Einfach; Diagrammschrift ohne Kontur
- Kontrast (0.97): Diagrammschrift ≥ 4,5 : 1 (im Dunkeln weiß), Linien ≥ 3 : 1, Kategorienpalette mit klar verschiedenen Farbtönen; Backtest auch in „Einfach“ und „Karte“
- Belegung „inkl. UWTler und Mieter“ (0.98): ruhiger Sockel ohne Zahlen, Kapazität/Kontingente als Bezugslinien, Gesamtzahl ganzzahlig oben, eine Legende
- Anteils-Diagramme wie in Excel (0.96): Ring, Kreis, 100-%-Säulen, 100-%-Fläche – Maßnahmen-Anteile je Startwelle, Gruppen-Anteile in der Belegung, mit Aussage-Satz
- Leitungsansicht „Einfach“ (0.91): Aussage als Überschrift, Diagramm ab 0 mit „voll“ und Warnzone, vier Zahlen inkl. Prognosegüte, Hinweis zur Teilnehmer-Sicht
- Darstellung der Diagramme wählbar: Karte (mit „Auf einen Blick“) · Klassisch (wie bis 0.86) · Einfach (Aussage als Überschrift, drei Zahlen, Füllstand gegen „voll“, Unsicherheit als Satz – für die Geschäftsführung) (0.89)
- Zimmer & Engpässe (frei jetzt und nach Planung, EMR/Doppel mit Ampel); Klick zeigt je Woche freie Zimmer je Tag, welche Zimmer frei/belegt und von wem

## Daten & Import
- Bad Pyrmont/Weser-Ems: Anreiselisten als PDF „Teilnehmer Beginn“ (K = Internat, Abreise = Maßnahmeende, ohne Geburtsdatum)
- Anreiselisten, Einheitslisten und UWT (PDF/Excel), automatisch aus Eingangsordnern beim Start – danach Bericht, was sich geändert hat (mit Rückgängig)
- Schlüssellisten (An-/Abreisen vom Empfang) abgleichen: Zimmer nach Schlüsselausgabe korrigieren
- Änderungsbericht vor dem Import (geänderte An-/Abreisen, entfallene, neue; betroffene Zimmerplanungen)
- Klassenstärken beim UWT-Import einstellbar
- Gebäudeplan (Word-Datei oder aus der Zwischenablage) mit Abgleich gegen die eigene Planung
- Zimmerkontrollliste (ZKL) mit Abgleich, Zimmer-Pivot
- Belegungs-Pivot (auch vom Server aktualisierbar) mit einstellbarer Pivot-Struktur und Live-Vorschau
- Kapazitäten, Statistik-Importe, manuelle Einträge

## Inventar
- Gegenstände, Ausstattung je Zimmer, Übersicht je Haus, Druck und Excel

## Einstellungen
- Haus 6: Aufteilung je Etage (schaltbar, mit Vorschau): Hauptmaßnahmen in Zimmern mit eigenem Bad, Vorrang Mieter x01/x02 und UWT x08/x09 auf renovierten Etagen; Bad über den Flur = x01, x02, x08, x09 (nur Männer)
- Planungsregeln, Erinnerungen, Engpass-Grenzen, KI-Zugang (Schlüssel im Windows-Tresor)
- Zimmer-Stammdaten, Sicherung und Verlauf
- Windows-Meldungen (fällige Termine, Reinigung, Facility-Checks), „Mit Windows starten“
- Tagesbriefing einmal am Tag als Outlook-Termin oder E-Mail an mich – ohne Personennamen

## Maßnahmen-Prognose (Auswertung → Maßnahmen)
- Teilnehmer-Prognose (0.94): keine Maßnahme fällt still heraus (KBM, „Sonstige“ mit Hinweis), Treffsicherheit je Maßnahme mit Bezug, Lücke statt 0, „Heute“ ohne Sprung, Plausibilitätshinweis, Datenprüfung; Leitungsansicht mit Aussage, drei Frage-Kacheln, zwei Bändern bzw. Säulen bei kleinen Maßnahmen
- Bestandsprognose (0.79): Planung („Plane mit X, davon Y sicher“) und Leitung (80 %-Spanne, drei Szenarien mit Auslöser, Frühindikator, Herkunft, Abgangsquoten, Rückblick-Test), Wenn-dann per Klick auf einen Monat; Kaplan-Meier, Übergänge, 1000 Simulationen, VW-Kappe 24
- Halb belegte Doppelzimmer als halb gefüllte Kachel (statt gestrichelt wie „geplant“); Reinigungsliste „Offen – auch ältere“ (14 Tage zurück, wie der Besen) mit Spalte „Heute“ (belegt/frei) (0.80)
- Reinigungsliste drucken in der am Bildschirm gewählten Sortierung (z. B. nach Zimmer), Untertitel „sortiert nach …“ (0.81)
- Facility-Checks: Zeitraum wählbar (auch ältere offene, eigener Zeitraum), Filter offen/erledigt/alle, Drucken in der Bildschirm-Sortierung (0.82)
- Komplettes Installationspaket (Test-Instanz, Python-Pakete ohne Internet, eigene Verknüpfung/Einstellungen, kein automatisches Briefing) (0.83)
- Installationspaket mit portablem Python 3.13 samt Paketen – läuft ohne installiertes Python, ohne Admin-Rechte, ohne Internet (0.84)
- Installationspaket: Oberfläche im Edge-Fenster (Netzlaufwerk), Fehlersuche.bat mit sichtbaren Fehlermeldungen (0.85)
- Prognosen nach Challenge: Verbleibskurve korrigiert, geplantes Ende, keine Doppelzählung, Jahresfaktor, Frühindikator mit Zufallsprüfung, Rückblick monatlich, Wenn-dann bedingt, Archiv der Pivot-Stände; Belegungsprognose mit Band nur 12 Monate; Namen Belegungs-/Teilnehmer-Prognose; Besen-Klick, Bett-Segmente (0.86)
- Diagramm-Karte mit Kopf-Knöpfen, Vollbild, Ziehgriff und „Auf einen Blick“ (Satzvorlagen, Klick Satz↔Punkt, Monat→Werte+ƒx); einheitlicher Diagrammstil; Mietverträge mit einheitlicher Schrift (0.87)
- Belegung inkl. UWTler und Mieter: ein Schalter, zwei Flächen (alle Bewohner gegen Kapazität · Gruppen gegen Kontingente), Vertragsende schraffiert, Zeitraum-Schieber (0.88)
- Bestandsmodell (0.77): Solldauer je Kursfamilie aus der Zimmerbelegung gemessen (Anmeldungen mit Abreise, Gebäudeplan), Gruppe „Ignoriert“ (JobTrain, Bauhelfer), Kursgröße nur VW
- Bestandsmodell Schritt 1 (0.76): Aufenthalte je Person und Kurs (nur Nummern, keine Namen), Kursstart aus dem Kursnamen, Zuordnungstabelle Maßnahmearten (Einstellungen), Prüfbericht: Umfang, künftige Tage, Wochenend-Prüfung, Dauern je Maßnahmeart, Kurse ohne Zuordnung, auffällige Fälle, offene Fragen
- Maßnahmen im Vergleich: Teilnehmende je Maßnahmenart (alle, nicht nur Internat), jede als eigene Kurve – Ist durchgezogen, Prognose gestrichelt (gebuchter Bestand + erwartete neue Kurse aus bis zu drei Vorjahren); keine Summe, keine Betten (die stehen in der allgemeinen Prognose)
- Auswahl einer oder mehrerer Maßnahmen (mit Suche, leer = alle, „Nur Hauptmaßnahmen“); Darstellung „Ein Diagramm“ oder „Je Maßnahme“ (Raster kleiner Diagramme, gleiche oder eigene Skala; ab 6 Maßnahmen Standard); 12/24/36 Monate
- Kennzahlen: am stärksten gewachsen/geschrumpft, höchster/niedrigster Verbleib
- Vergleichstabelle: Teilnehmertage 12 Monate, Trend zum Vorjahr, Starts je Jahr, Kursgröße jetzt/früher, Verbleib, heute/in 12/in 24 Monaten; Gruppe je Art änderbar
- Geplante Plätze je Art und Startmonat, erwartete neue Kurse, Rückwärtstest
- Import: Maßnahmen-Pivot (nur Zählwerte je Kurs und Tag, keine Namen; fehlende Tage werden überbrückt; Bestätigung mit Zusammenfassung) und Anreiselisten „Teilnehmer Beginn“ als Word oder PDF (P = Pendler, ohne P Internat, K = Kostenzusage)

## Steuerung (Leitung, ganz unten in der Seitenleiste)
- Bereiche nach Fragen: Cockpit · Vorhaben · Zeitplan & Kapazität · Finanzen · Grundlagen; rechnet erst beim Öffnen; gilt für Goslar
- Cockpit (nur lesen): 5 Kennzahlen (Bau verplant, Bau frei – verfällt am 31.12., Möbelantrag, offene A-Zimmer, Warnmonate), 3 Warnungen, 3 Handlungsempfehlungen; jede Kachel führt zur passenden Ansicht
- Vorhaben (Grundmodell Vorhaben → Maßnahmen → Kostenpositionen): Portfolio-Liste aller Arten (Renovierung, Möbel, Technik, Brandschutz, Außenanlage, IT, Sonstiges) mit Filter; genau ein Haupttreiber (Pflicht nur mit Nachweis); drei Statusachsen: Entscheidung von Hand (Datum, Wer), Umsetzung aus Terminen/Auftrag, Finanzen aus Auftrag/Rechnungen; Widersprüche als Hinweis
- Kostenposition: Betrag, Herkunft, Haushaltsjahr, Topf (Bau/Möbel/sonstiges), gültig bis, Auftrag, Rechnungen mit „bezahlt am“
- „Renovierung <Jahr>“ erscheint automatisch als Vorhaben aus den Vormerkungen (eine Quelle); Entscheidung, Aufträge und Rechnungen dazu werden ergänzt
- Andere Vorhaben verbrauchen ihren Topf: Baubudget, Cockpit und Finanzen rechnen sie mit, der Renovierungsvorschlag verteilt den Rest
- Werkzeug „Renovierung planen“ in drei Zonen Eingabe | Ergebnis | Entscheidung
- Zeitplan & Kapazität: Gantt der Renovierung, Termine weiterer Vorhaben, Belegung Ist/Prognose/Vorjahr/Kapazität minus Baustellen, Prognosegüte, Kernbestand
- Finanzen: Budget je Topf (Bau, Möbel/Einrichtung, sonstiges) und Haushaltsjahr (= Kalenderjahr), Planjahr und Folgejahr: Budget, verbraucht (Regel je Topf, Standard beim Auftrag), geplant offen, Vorschlag, frei, gebunden/abgerechnet/bezahlt; Klick zeigt die Positionen; Budget je Jahr & Regeln einstellbar; Freigabe in einer Stufe (Leitung); Strategie 5 Jahre mit Planungshorizont (belastbar / wahrscheinlich / Orientierung)
- Grundlagen: Annahmen mit Herkunft, Angebote mit Datum und Gültigkeit, Kennzahlen und Datenlücken
- Nie nur zum Ausschöpfen: bei gleichem Bedarf die günstigere Lösung, Etagen ohne Bedarf zählen nicht; Restbudget bleibt sichtbar frei
- Festpreis: solange ein Angebot gilt („gültig bis“, wird im PDF erkannt; ohne Angabe bis 31.12. des Angebotsjahres), keine Preissteigerung
- Renovierung: Baubudget als feste Grenze (Standard) oder Zimmerziel; Möbelbedarf als Antrag; Haus-Vorrang; Kernbestand-Häkchen
- Ganze Etage selbst planen: Etage wählen, Kosten und besten Monat sehen, vormerken – Vormerkungen verbrauchen Budget/Ziel, der Vorschlag verteilt den Rest
- Bedarf in Klassen A/B/C, getrennt für Bau und Möbel; frisch renoviert = kein Bau
- Maßnahmen: ganze Etage, Einzelzimmer komplett, nur Möbel; beste Kombination (Etagen + Einzelzimmer nach Bedarf je €), Robustheitssatz
- Kosten mit Herkunft (Angebot/Eingabe/Schätzung/Platzhalter), Bau „laut Angebot“ separat, Puffer je Budget (Standard 0 %), Spanne, T€-Rundung, Hinweis bei Platzhaltern
- Angebot-PDF einlesen (auch mit breiten Abständen im PDF-Text; Möbel für alle Häuser): Summe, Haus, Möbel-Zimmerzahl, Einheitspreise (Boden/Wand/Tür) aus den Positionen; Einzelzimmer = Einheitspreise × Fläche
- Zeitplan als Gantt: Belegungsstopp, Bauzeit, Vorschläge gestrichelt, ⚑ Ausweich fehlt, ▲ Warnschwelle, grau = nicht prüfbar; Einzelzimmer in Kampagnen nach Möbel-Lieferzeit; Übernehmen mit Bestätigung
- Kernbestand und Reserve mit Vorschlag ganzer Reserve-Etagen und Fehlbetten bei +10 % Nachfrage
- Strategie 5 Jahre mit Alterung: Nichtstun, Empfohlen, −20 %, +50 %, Kernbestand
- Entscheidungsvorlage (PDF): 1 Seite Kurzfassung mit Beschlussfeld (Bau/Möbel) + Anhang A–H mit Erläuterungen
- Kennzahlen: verfügbare Betten, Auslastung, Belegtage je Gruppe, Ausfalltage, offene A-Zimmer, Zyklus, Kernbestand, Reserve; Werte eingeben (Tagessätze, Abweisungen, Zustandsnoten)

## Übergreifend
- Laptop-tauglich: unter 1200 px schmale Seitenleiste automatisch, Tabellen scrollen waagerecht, kompaktere Tageszentrale
- Darstellung „INNternat“: Türkis-Grau, hell/dunkel umschaltbar in der Seitenleiste, Bahnschrift/Candara, Kontraste ≥ 4,5:1, Logo aus Datei
- Drei Standorte (Goslar, Bad Pyrmont, Weser-Ems): Auswahl beim Start, Wechsel über das Logo; Verwaltung je Standort getrennt (eigener Datenordner), Auswertung und Prognose über alle
- Rückgängig für jede Änderung (Strg+Z), Suche über alles (Strg+K), Panels statt Dialoge
- Panels mit Eingaben fragen vor dem Schließen („Eingaben verwerfen?“) – nichts geht durch Esc oder Fehlklick verloren
- „Stand 14:32“ in der Kopfzeile: wann die Daten zuletzt geladen wurden, leuchtet bei Änderungen aus dem Hauptprogramm
- Alle Listen per Klick auf die Spaltenüberschrift sortierbar (Datum, Zahl, Zimmer natürlich), auch per Tastatur (Tab, Enter)
- Kleinschrift mit Kontrast ≥ 4,5:1 (WCAG)
- Zähler an den Menüpunkten (Heute: nur Dringendes), ungelesene Neuigkeiten als Punkt am Aufgaben-Knopf
- (bis 1.33) Showcase-Dock: Standort, angeheftete Bereiche (anpassbar), je Gruppe ein Menü, Suche, hell/dunkel; anheften oder automatisch ausblenden (fährt beim Darüberfahren herein, Strg+B)
- Seitenleiste wie in Office: einklappen, beim Darüberfahren klappt sie über dem Inhalt auf, „Leiste anheften“ hält sie offen (Strg+B)
- Tabellenvorlage: Kopfzeile und Zeilen teilen ein Spaltenraster – nichts verrutscht
- Auslastung in der Zimmerliste ohne Gästezimmer (die Gästeetage läuft unabhängig vom Tagesgeschäft)
- (bis 1.33) Leitstand-Workbench: zweite Oberfläche (je PC, Strg+Umschalt+L) – 4 Bereiche (Disposition, Verwaltung, Auswertung, Bau & Budget), Live-Suche, Gebäude-Matrix mit Klick-Zuteilung, Details-Spalte (klappt leer weg), Tastenleiste, Corporate Design
- (bis 1.33, seit 1.34 nur Menüband) Standard „Original“; unter „Weitere Darstellungen“: 4 Layouts (Original, Enterprise Grid, AI-Canvas, Showcase-Dock) × 6 Themes (INNternat, Original, inn-tegrativ, Linear Monochrome, Executive Obsidian, Soft Nordic), hell/dunkel, Dichte
- Haptik: Knöpfe geben beim Drücken nach, Arbeitsbalken beim Speichern, einrastende Bestätigung
- Arbeitet parallel zum bisherigen Programm auf denselben Daten; lädt automatisch neu, wenn dort gespeichert wird

## Netzwerkordner (mehrere PCs)
- Prüfen und Speichern unter derselben Schreibsperre; Sperre mit Besitzer-Kennung, Alter nach Server-Uhr, atomare Übernahme verwaister Sperren (0.90)
- Ein Paket zum Entpacken: `INNternat starten.bat`, `Programm\`, `Daten\` – Updates ersetzen nur `Programm`
- Jeder PC startet selbst; Python-Umgebung, Protokoll und persönliche Einstellungen lokal je PC, Desktop-Verknüpfung
- Daten aus dem bisherigen Ordner übernehmen (prüfen, kopieren, alter Ordner bleibt unverändert)
- Schreibsperre über alle PCs, Speichern und Lesen mit Wiederholung bei gesperrten Dateien
- „Aktualisiert: … – gespeichert von …“ auf den anderen PCs; Hinweis bei neuer Version
- Tägliche automatische Sicherung aller Standorte durch genau einen PC
- Schreibsperre mit Herzschlag (verwaist nach 45 s, lange Schritte bleiben gültig)

## Maßnahmen: Neuanmeldungen (0.56)
- Neuanmeldungen je Startwelle (Winter Nov–Apr, Sommer Mai–Okt), alle Teilnehmenden, als Grundlage für den Wirtschaftsplan
- Verfahren automatisch per Rückwärtstest gewählt (wie Vorjahr, Mittel 3 Jahre, gewichtetes Mittel, gedämpfter Trend, Holt-Winters über beide Wellen, Anteil am Gesamttrend)
- Spannen in Personen passend zur Größe (Wurzel-Skala), Obergrenze „max. je Welle“ je Maßnahme (automatisch oder eigene Angabe)
- Gebuchte Starts + Nachbuchung, 80-%- und 95-%-Spanne aus dem Rückwärtstest (Band im Diagramm, Umschalter in der Tabelle), eigene geplante Plätze
- Eingestellte und Kleinstmaßnahmen sowie UWT ausgeblendet, von Hand ein- und ausblendbar
- Werte beim Darüberfahren (Ist, erwartet, 80-/95-%-Band), Rückwärtstest je Welle im Diagramm mit Trefferquote der Bänder
- Live-Suche (Zimmer, Personen, Inventar); Ein-Tasten-Kürzel im Postfach (L, S) und im Abtipp-Modus (1–6, E, N, ←/→)

## Maßnahmen-Prognose (Rechenweg 0.55)
- Gebuchte Kurse × Verbleibskurve früherer Kurse derselben Art (bedingt auf die bisherige Dauer)
- Teilweise gebuchte Kurse plus erwartete Nachbuchung (Poisson-Gamma, Buchungskurve aus den Anreiselisten gemessen)
- Kurzkurse als Saisonsockel je Monat; Rückwärtstest nur mit dem Wissen am Stichtag, mit Vergleich ohne Verbleib
- Abtipp-Modus fürs RIOS-Daten: Feld für Feld kopieren, schmaler Streifen im Vordergrund
- Suche nach Umzug (0.97): Strg+K, Personenliste, Archiv und Canvas zeigen das Zimmer von heute mit Umzugshinweis, ein Treffer je Person
- Ein Gruppen-Farbschema überall (0.99): UWTler Schieferblau, Mieter Teal, Teilnehmende Schiefergrau
- Zeitstrahl-Legende als Filter (1.0): belegt / geplant / gesperrt / Konflikt anklickbar, kombinierbar
- KI-Mail-Erkennung lokal, standardmäßig aus (1.61): geprüftes Formular, Hinweise bei Widerspruch, lernt aus bestätigten Mails; Häuser je Standort, Gäste-Filter, Notfallliste überall druckbar, Admin-Prüfung für heikle Änderungen
- Navigation aufgeräumt (1.62): Belegungsprognose mit höchstens zwei Kontextkarten, „Mehr“ in Zuteilen nach Häufigkeit, Reinigung an einer Stelle
- Im Haus (1.63): „Aktuell im Haus“, Abwesenheiten, Schlüsselausgabe, Kündigung mit Bestätigung, Vertrag aus Gebäudeplan-Mieter, Zimmer zu An-/Abreise-Terminen, Excel-Export ohne Fehlalarm, Menüband ohne Sprünge
- Grafik (1.64): farbige Symbole wirken überall, klarere Piktogramme, Bereichsfarben (oder nur Signalfarben), ruhige Sperre in Zimmerkacheln, Chat neben dem Panel, einheitliche Ecken und Akzentfarbe
- Eigene farbige Symbole für Zimmer & Haus, Einstellungen, Automatisierung, Gäste; Abreisen auch laut Anreiseliste (EMR) (1.65)
- Alle Reiter mit eigenen farbigen Symbolen; Zimmerkacheln nach Gruppe gefärbt (TN blau, UWT gelb, Mieter pink, Gäste türkis) (1.66)
- „Gleiche Person?“: Gebäudeplan (RIOS) ↔ Anreiseliste bestätigen, keine Doppelbelegung, Abreise laut Anreiseliste; Mietverträge auch für Mitarbeiter (1.67)
- Vorlagen für Mietverträge einrichten (Hochladen, Muster, nur Vertragstext Pflicht, gemeinsam für alle Standorte) (1.68)
- Mietverträge: Nummer automatisch unter Sperre, Anschrift vor Einzug, Vordrucke per Häkchen (1.69)
- „Gleiche Person?“ nur bei mind. 75 % Übereinstimmung je Namensteil (Nachname und Vorname) (1.70)
- Vertragsnummer springt mit dem Mietbeginn ins richtige Jahr; Zimmerliste aktualisiert sich (1.71)
- Schneller: „Gleiche Person?“ einmal je Stand, Pivot lokal zwischengespeichert + vorgeladen; Ladezeiten-Messung; Mieter-Akte je Vertrag (1.72)
- Reinigungsliste ohne überholte Doppelzeilen, Abhaken ohne volles Neuladen, Suche ohne doppelte Personen, Unterlagen neu erstellen mit Auswahl (1.73)
- Checkliste je Mietvertrag (Einzug/Auszug/eigene Punkte, Cockpit-Hinweis); Zimmer bei Unterbrechung (Praktikum) gehalten; „Maßnahme ansehen“ entfernt; Pforten-Nummer auf QR-Etiketten und Aushängen (1.74)
- Prognose → „Berechnung“ (Rechenweg je Monat als eigene Ansicht); Rechte je Benutzer per Häkchen mit Vorlagen; Gruppe blockieren (Kontingent ohne Namen); Abwesenheit für ganzen Kurs + Kursliste; Feiertage & Schließzeiten; Ampel-Grenzen einstellbar; eigene Startansicht (1.75)
- Berechnung verständlich für Laien: „Kurz gesagt“, jeder Schritt in Alltagssprache mit echten Zahlen, Begriffe erklärt; Formeln für Fachleute aufklappbar und als Gleichung gesetzt (1.76)
- Tagesbriefing per Outlook mit Eckdaten der Anreisen (Namen, Maßnahme, Zimmer, offen/vorbereiten) und Reinigungsliste – im Text und als PDF-Anhang; abschaltbar (1.77)
- Prüflauf: Start bricht bei Neuladen nicht mehr ab (Startansicht), Rechte bei Cockpit-Knöpfen und Terminen korrigiert; Tempo mit großer Demo gemessen (1.78)
- Zimmerübersicht: Hinweis, wenn sie nicht heute zeigt; aus anderen Seiten und über Mitternacht wieder „heute“ (1.79)
- Zimmer-Aushang: Standard „Etwas kaputt?“ + Internatsordnung (2 größere QR-Codes), Auswahl einstellbar; Flur-Aushang mit Haus- und Internatsordnung (1.80)
- Mängel-Formular mit Kategorie („Was ist betroffen?“) und Dringlichkeit („Wie dringend?“), Checkliste mit Sofort-Speichern und „nicht nötig“, Teilnehmer-Akte mit Dateianhängen je Person (1.81)
- Berechnung als Mathematik (LaTeX → MathML, offline) mit Legende und offenem Backtest; Berechnung auch für die Teilnehmer-Prognose; Maßnahmen-Ansichten direkt im Band; wiederkehrende Anreisen (Serie); Haus- und Stichtagwahl in der Zimmerübersicht (1.82)
- RIOS-Abgleich: jede Person in RIOS gegen das Zimmer in INNternat (Namen mit Toleranz), Cockpit-Karte, Hinweis beim Gebäudeplan-Import, klären mit „RIOS stimmt“ / „INNternat stimmt“ (Liste „in RIOS ändern“) (1.83)
- Lückenlos anschließende RIOS-Buchungen derselben Person im selben Zimmer als ein Aufenthalt – keine falschen Abreisen, Reinigungen, Anreisen an der Nahtstelle (1.84)
- Abwesenheit/Schlüssel: Name aus dem Plan wählen (Zimmer automatisch), „Abwesend …“ in der Zimmerkarte, „Person hinzufügen“ warnt vor Dubletten (1.85)
- QR-Meldungen mit laufender Nummer und Stand; Rückmeldung per E-Mail (freiwillig), Aushang „Stand der Meldungen“ und Rückmeldezettel (1.86)
- Kosten je Zimmer und Übernachtung: kalkulatorische und bilanzielle Abschreibung je Haus, laufende Kosten, Auslastung aus den Daten, Ergebnis und Break-even je Gruppe (1.87)
- Kosten je Zimmer: rechnet sofort beim Tippen, speichert beim Schließen; Möbel/Ausstattung über 8 Jahre; Amortisationsdauer (1.88)
- Oberreiter Operativ/Strategisch; eigene Reiter Reinigung und Hilfsmittel (Bedarf aus der Anreiseliste, Ausgabe/Rücknahme, Bestand); Kalkulation Internat/Gesamt mit zuschaltbaren Kostenblöcken (1.89)
- Bereiche über Rollen & Rechte statt Umschalter (Häkchen Operativ/Strategisch); neuer Reiter „Belegung“ für beide; „Auswertung“ heißt „Steuerung“ (Prognose, Controlling); Feiertage und Mieter im Tagesgeschäft; Reiter „Planung“ entfällt (1.90)
- Verwaltung nur für Administration/Datenpflege; Ladevorgänge nacheinander statt gleichzeitig, Prognose-Vorladen verzögert (1.91)
- „Programme“ oben rechts: Reinigung und Hilfsmittel als eigenständige Programme; Hilfsmittelverwaltung mit Inventarnummern, Ausgabe/Rückgabe, Aufbereitung, Prüfungen, Reservierungen, Ausgabebeleg, CSV (1.92)
- Reinigung des Internats wieder als Registerkarte im INNternat; „Programme“: INNternat und Hilfsmittel (1.93)
- Gebäudereinigung (gesamt) als externes Programm unter „Programme“ starten; Pfad je PC oder für alle PCs einstellbar (1.94)
- Gebäudereinigung als eigenes Programm (Programme): Raumbuch aus der Kalkulationsmappe mit Turnus, Tickets, Reklamationen mit Verwarnung/Malus, Monatsabrechnung, Einstellungen, eigene Rechte (1.95)
- Programme wie Word/Excel: eigener Titel, Farbe und Fenstertitel, ohne INNternat-Suche/Chat/Glocke; Knöpfe direkt in der Seite (Raumbuch einlesen); Hilfsmittel-Symbole ohne Personen (1.96)
- Anreise absagen (ganze Anreise oder einzeln, auch vor dem Anreisetag, übersteht neues Einlesen, „Doch anreisen“); Hilfsmittel aus dem INNternat-Inventar im Programm Hilfsmittel (1.97)
- Gebäudereinigung: natürliche Sortierung, Gebäude vor Raum, Kostenermittlung, Einstellungen unter Datei; QR-Meldungen in der Übersicht; Facility-Checks mit sichtbarem Zeitraum und „Nächste 3 Monate“ (1.98)
- Werkzeuge der Seite unter dem Menüband statt Zusatz-Registerkarte; Facility-Checks unter Zimmer & Haus › Schäden; Automatisierung, Versandprotokoll, Ladezeiten unter Datei (1.99)
- „Abgleich“ (Datenabgleich, Zimmer RIOS ↔ INNternat, Gleiche Person?) und „Details“ (Berechnung, Prüfbericht) als Knöpfe mit Auswahl (2.0)
- Hilfsmittel: Inventarliste (Excel/CSV) einlesen mit Spaltenerkennung und Vorschau, einheitliche Gerätenamen (Zuordnung wird gemerkt), „Namen vereinheitlichen“ führt Doppelte zusammen (2.1)
- Maßnahmen-Seiten entschachtelt: Ansicht nur im Menüband und im Titel, ein Suchfeld, eine Werkzeugzeile mit „Mehr“, Diagramm zuerst und Jahreswerte klar benannt, Sichten „Planwerte (Tabelle)“ und „Verlauf mit Spanne“ (2.2)
- Teilnehmer-Prognose: Verbleib und Übergänge in Alltagssprache („Wer bleibt bis zum Ende – und wer wechselt weiter?“); Maßnahmen-Suchfeld zeigt nur den Namen, „Haupt“ heißt „Hauptmaßnahme“ (2.3)
- Teilnehmer-Prognose: Treffsicherheit als „Wie gut lag die Prognose früher?“ – Tabelle in Alltagssprache mit Vergleich zur Faustregel (2.4)
- Checkliste für Anreisen: Punkte je Art (UWT Stammblätter, Gäste Zimmerabnahme mit zehn Teilpunkten, Goslar Schlüssel an der Pforte), Haken mit Name und Uhrzeit, Erinnerung am Vortag und am Anreisetag (2.5)
- Gästezimmer-Abnahme als eigene, immer dringende Meldung (schon am Vortag); übrige Checklisten-Punkte als normale Meldung (2.6)
- „Neuanmeldungen“ heißt „Maßnahmenprognose“, mit Abbruchquoten je Maßnahmeart; Teilnehmer-Prognose ausgeblendet (Code bleibt, per Schalter wieder einblendbar) (2.7)
- Checkliste als Umschalter in „Zuteilen“ („Diese Anreise“), Plakette je Person in der Zuteil-Tabelle, Zimmervorschläge je Ladevorgang nur einmal gerechnet (2.8)
- Schnellere Seitenwechsel (volles Laden erst nach 15 Min.), Vorladen erst in Ruhe, Cockpit-Klick ohne Listen-Neuaufbau; Belegungsprognose mit Vorjahr durchgezogen, Heute-Datum, Endbeschriftung, Kennzahl „Gegenüber Vorjahr“; Checkliste-Zähler und Hinweisbalken in „Zuteilen“ (2.9)
- QR-Meldungen mit Ampel (grün, orange ab 3 Tagen, rot nach einer Arbeitswoche), „beantwortet“-Haken, erneute Meldungen erkannt; Belegungsprognose mit Rückblick 12/24/36/alles und Monat/Quartal/Jahr, eine Kopfleiste weniger (3.0)
- QR-Meldungen als Ticket-Arbeitsliste: Priorität 3/5/7 Tage (Notfall 1/3, einstellbar), Bearbeiter mit Übernehmen/Zuweisen, abgeleiteter Status, Verlauf und Notiz, Filter Meine/Ohne Bearbeiter/Überfällig (3.1)
- Zimmerabnahme: Freigabe auch mit offenen Punkten (Warnung, offene Punkte festgehalten); Prognose: Vorjahr nur auf Wunsch, Standorte einzeln als Linien, Backtest (3.2)
- Schneller nach Änderungen (Planstand gemerkt, Zuteil-Zeilen gemerkt, „nach Planung“ einmal), Haken im Datenabgleich sofort; Prognose mit 80-%-Grenze in der Überschrift und Pivot-Stand (3.3)
- Hilfsmittel per Handy (QR-Etikett → Forms → INNternat: Ausgabe, Rückgabe, Defekt, Raumwechsel), Etiketten 70 × 37 mm, Inventarliste mit Haus/Raum/Benutzer/Zustand, Teilnehmerliste zum Abgleich (3.4)
- Teilnehmerliste direkt aus dem Cubes-Pivot (Name → Maßnahme → TN-Nr.), Beginn aus der Maßnahme-Kennung (3.5)
- Maßnahmeende aus der Datumszeile des Cubes-Pivots (letzte 1), Rückgabedatum offener Hilfsmittel-Ausgaben wird nachgetragen (3.6)
- Cubes-Pivot automatisch aus dem Ordner „Pivot“: Maßnahmen-Prognose und Teilnehmerliste aus einer Datei, ohne Hochladen (3.7)
- Inventarliste aus dem Ordner „Pivot“: automatisch bereinigt und abgeglichen (keine Dubletten, Handy-Buchungen bleiben), Dateiart wird erkannt (3.8)
- Angereiste geplante Personen zählen als belegt (Tooltip: fehlt im Gebäudeplan); schneller nach Zuweisungen und in der Teilnehmerliste (3.9)
- Hilfsmittel: Namen der Ausgaben mit der Teilnehmerliste aus dem Pivot abgleichen (Kurzformen, Tippfehler, TN-Nr., Maßnahmeende) (4.0)
- Hilfsmittel-Übersicht fürs Handy: Excel in OneDrive/SharePoint, Link im Formular, Namen gekürzt (4.1)
- Hilfsmittel-Übersicht alternativ in einer Google-Tabelle per Apps-Script (ohne Installation/Adminrechte) (4.2)
- Hilfsmittel neu erfassen: Etiketten für neue Nummern, „Erfassen“ mit Auswahl „Was ist das?“, Raum, alter Nr.; Google-Formular-Antworten über das Skript (4.3)
- Etiketten ohne „Noch nicht erfasst“, Nachdruck einzelner Nummern, Hilfsmittel-Nummernkreis je Standort (4.4)
- Notfallliste (Brandmeldeliste) wöchentlich oder täglich automatisch in einen oder mehrere Ordner speichern, mit Nachholen und Aufräumen (4.5)
- Hilfsmittel: Meldung und Rückgabedatum bei Maßnahmeende (Cubes) und Abbruch-Mail; Notfallliste als PDF (4.6)
- Gebäudeplan prüfen (Vergleich mit RIOS), robusteres Einlesen (Bad Pyrmont), wiederkehrende Erinnerungen (4.7)
- Gebäudereinigung: Fristen je Stufe (Service-/Notfallzeit, Feiertage), Abnahme, automatische Reklamation (4.8)
- Gebäudereinigung: Malus-Katalog, Malus-Vorschlag mit Freigabe durch Vorgesetzte, Abrechnung nach Freigabemonat, Auswertung/Excel (4.9)
- Gebäudereinigung: Rollen Nutzer/Vorgesetzte/Admin, geprüft in den Datenfunktionen, Standort- und Betragsfilter (4.10)
- Gebäudereinigung: Rückmeldung per Microsoft Forms (persönliche Links, Prüfcode), Mail mit Verlauf über Outlook, Antworten im Verlauf (4.11)
- Chat: private Chats, Standort-Kanäle nur für den eigenen Standort, Löschen, Antworten, Reaktionen; Rolle Vorgesetzte/r (4.12)
- KI-Meldungen auf „Heute“: lokale KI (Ollama, Rechen-PC), Tagesbriefing und Auffälligkeiten Belegung/Gebäudeplan; feste Aktionen mit JSON-Schema, nur Vorschläge, Regel-Text ohne KI (4.13)
- Archiv für Meldungen im Cockpit: automatisch nach Tagen oder „gültig bis“, von Hand per Knopf, Archiv-Ansicht mit Filtern und Wiederherstellen, Zeiträume in den Einstellungen (4.14)
- Gästegruppen: anlegen ohne Namen, Zimmer automatisch (Gästeetage zuerst, dann nächstgelegene Etage), Blockierung, Namen per Einfügen, CSV/Excel mit Vorlage oder je Platz; Mieter mit Telefon, geprüfter E-Mail und mailto/tel-Links (4.15)
- Reinigungskosten aus der Belegung: Wasserhygiene (Spülungen bei Leerstand je Monat, Schwelle/Intervall einstellbar) und Grundreinigung nach Auszügen (Satz je Zimmerkategorie), aufgeschlüsselt in der Kostenermittlung und als Zeilen der Monatsabrechnung (4.16)
- KI-Meldungen aus dem Outlook-Postfach (Anmeldung, Gast, Storno, Abbruch; Regel + lokale KI, „Mail öffnen & übernehmen“) und zu Hilfsmitteln (Maßnahmeende, betroffene Ausgaben laut Mail) – nur Meldungen, nie automatisch umgesetzt (4.17)
- Gebäudereinigung mit lokaler KI: Ticket-Kategorie und Stufe vorschlagen (Regel zuerst, Sanitär nie herabgestuft), Formular-Antworten prüfen (Widerspruch → Zu prüfen, Status bleibt), Verlauf zusammenfassen (4.18)
- Gebäudereinigung mit lokaler KI: Malus-Entwurf im Malus-Dialog (nur vorausfüllen, Vier-Augen bleibt) und Musteranalyse der Häufungen mit Belegen aus den echten Zahlen (4.19)
- Tierzimmer-Unterlagen: automatisch vorbefüllt bei Zuweisung in ein Tierzimmer, Status mit Zeitstempeln, Versand per Outlook oder `.eml` mit Anhang, Erinnerungen, Upload des unterschriebenen Dokuments, Hinweis im Cockpit (4.20)
- Gebäudereinigung: Antworten der Reinigungsfirma direkt per Mail – Ticket aus dem Betreff, Absender geprüft, Zitat abgeschnitten, „Angenommen“/„Erledigt“ setzt den Status, Unklares unter „Zu prüfen“ (4.21)
- Reinigungskosten unter Reinigung: Gesamtaufstellung je Monat aus Turnus, Grundreinigung, Wasserhygiene, Sonderreinigung, Abzügen und nur freigegebenem Malus, mit Positionen, Kostensätzen, Excel und Monatsabschluss; Schnittstelle Internat ↔ Gebäudereinigung über einen JSON-Austauschordner mit Planleistungen zum Bestätigen; Gästegruppen in Anreise und Anreiseliste (4.22)
- Auswertung → Belegung: Vergleichszahl „Heute laut Gebäudeplan (wie RIOS)“ – Zimmer mit mindestens einer Person (4.22.1)
- KI-Assistent als ganze Seite: Seitenleiste mit angepinnten Gesprächen, Verlauf, Suche und Schnellzugriff je Thema und Standort; Antwortkarten mit Hauptzahl, Tabelle, Herkunft und Folgefragen; Verläufe nur auf dem PC (4.23)
- Reinigungskosten: Standort-Auswahl, Grundreinigung zählt beim Abhaken in der Reinigungsliste (auch von Hand eingetragene und Vorbereiten), Wasserhygiene laut Plan mit eigenem Gästezimmer-Preis (4.24)
- Reinigungskosten: Unterhaltsreinigung der Zimmer je bewohnter Woche (ein Satz, Grundreinigungswoche ersetzt sie) getrennt von der Liegenschaft aus dem Raumbuch ohne Zimmer (4.25); Mieter ohne Unterhaltsreinigung (4.25.1)
- Kostensätze der Reinigung aus der Kalkulationsmappe übernehmen (Grundreinigung, Gästezimmer-Zuschläge, Wasserhygiene nach Stunde × Minuten, Ø-Satz Unterhaltsreinigung je Zimmer) (4.26)
- Reinigungskosten nennen fehlende Kostensätze einzeln (Satz und Anzahl Positionen) mit Knopf zu Kostensätzen/Kalkulationsmappe (4.26.1)
- Kostensätze-Vorgabe im Paket wird beim Start einmalig in leere Sätze übernommen (4.26.2)
- Mieter-Apartments: Grundreinigung nur nach dem Auszug, nicht beim Vorbereiten (4.26.3)
- Reinigungskosten: Monatsabschluss je Standort, Nachträge genau einmal im nächsten offenen Monat, Preise mit „gültig ab“ (4.27)
- Raumbuch mit „gültig ab“ (frühere Stände für zurückliegende Monate), Abzüge nach dem Abschluss als Nachtrag (4.28)
- Gutschrift im nächsten offenen Monat, wenn ein abgerechneter Abzug später entfällt (4.28.1)
- Zweite Sicherung: täglich der ganze Datenordner als geprüfte ZIP an einem anderen Ort, Warnung im Cockpit (4.29)
- Rechnungsprüfung Reinigung: PDF, E-Rechnung oder Excel einlesen, zuordnen, mit der eigenen Berechnung vergleichen, Rückfrage entwerfen (4.30)
- Seitenleiste mit sechs Punkten und Tabs, je Rolle gefiltert; Menüband noch umschaltbar (5.0)
- Reinigungskosten: Auftragsnummern, genaue Anzahl, Einzelposten, Export Excel/CSV/PDF (5.0)
- Preisliste mit „gültig ab“, Standard Plus, eigene Preise; Erlöse automatisch (5.0)
- Rolle Unternehmensleitung mit sechs Kennzahlen und 6-Monats-Verlauf (5.0)
- Wichtige E-Mails auf dem Dashboard mit Bezug zu Person, Zimmer, Ticket; Reserve-Ordner und letzter Stand (5.0)
- Menü wählbar: links oder Menüleiste oben wie in Word, je Person (5.1)
- Vier Rollen (Anwender/in, Strategisch, Unternehmensleitung, Administrator), strikte Standorttrennung, Sperre vor der Anmeldung, mehrere Konten auf einmal anlegen (5.2)
