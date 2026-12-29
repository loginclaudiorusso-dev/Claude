# Neue Oberfläche (modern_ui) – Version 5.2

Eine neue, ruhige Oberfläche für das ganze Programm. Sie liegt im eigenen Ordner `modern_ui` und **ändert keine
Datei des bisherigen Programms**. Daten und Regeln kommen aus dem Hauptprogramm im Ordner darüber (`belegung`):
dieselben Dateien, dieselben Zuteil-Regeln, dasselbe Rückgängig. Beide Programme zeigen denselben Stand.

## Starten

**Neu ab 0.54 – gemeinsamer Netzwerkordner:** Das Paket `INNternat.zip` in den Netzwerkordner entpacken und
`INNternat starten.bat` doppelklicken (Einzelheiten unten und in `LIESMICH.txt` im Paket).

Bisherige Einzelplatz-Installation: Das Update-Zip wie immer nach `INNternat` entpacken, dann `INNternat\modern_ui\Start.bat`. Beim ersten Start
(und wenn neue Pakete dazukommen) richtet sie ihre eigene Python-Umgebung ein (`modern_ui\.venv`, einige Minuten).

* Eigenes Fenster (pywebview); klappt das nicht, ein Edge-Fenster ohne Adressleiste. Läuft nur auf dem eigenen
  Rechner (127.0.0.1).
* Bitte nicht gleichzeitig mit dem bisherigen Programm dieselben Dinge ändern. Die neue Oberfläche lädt von selbst
  neu, wenn das Hauptprogramm etwas gespeichert hat (alle 30 Sekunden geprüft).

## Gliederung – eine Ebene, Unteransichten als Umschalter oben

| Seite | Ansichten und Funktionen |
|---|---|
| **Heute** | alles, was zu tun ist (Karten mit 1-Klick-Lösung), **frei nach Planung** (5 Wochen, gesamt/EMR/Doppel mit Ampel), **neue Personen (7 Tage)**, Anreisen der nächsten 7 Tage, Abreisen, Reinigung, Neuigkeiten |
| **Anreisen** | *Zuteilen* (oben „nach Planung mind. … frei“, Zimmer in der Zeile, grüner Vorschlag, Filter inkl. **neu (7 Tage)**, NEU-Marke, Personenangaben per Klick auf den Namen: Geschlecht, Tier, **Gruppe**, Abreise, Bemerkung, **Abreise-Erinnerung** über Termine/Kalenderdatei/Outlook) · *Personen* (alle kommenden Anreisen auf einer Liste, Filter neu/ohne/mit Zimmer, Suche) · *Abreisen* (heute/morgen/Woche, drucken) · *RIOS-Daten* (was noch einzutragen ist, kopieren, abhaken) · Menü *Mehr*: Anreise-/Schlüsselliste, Zimmerschilder, Person hinzufügen, Planung zurücknehmen, Belegung optimieren, UWT automatisch zuteilen/zurücknehmen, **Zimmerliste als Excel**, **auch vergangene Anreisen** · RIOS-Daten: **Abgehakte ausblenden** |
| **Zimmer** | *Übersicht* (alle Zimmer als Kacheln je Haus und Etage, Tag wählbar, **mehrere Kacheln kombinierbar**, **Mangelart-Filter**, Mängel-Marke, unbewohnbar rot) · ***Karten*** (je Etage eine Spalte, je Zimmer Zustand, Merkmale, Mängel, Bewohner mit Zeitraum, frei bis …) · *Zeitstrahl* (Haus, 2/4/8 Wochen, Klick öffnet die Zimmerkarte, geplante Personen per Ziehen verschieben) · *Liste* (Suche, Status mit Zahlen, Mängel, Renoviert, Vinyl, Teppich, Tier …, **Filter-Menü**: Boden, Mangel-Stufe/-Art, Renovierung seit, Gästezimmer, Personengruppe, außer Betrieb · **Stichtag** · drucken mit/ohne Namen (auch in der Übersicht je Kachel), **Excel mit „frei bis“**, **Kopieren für Excel**, **Belegung am Tag als Excel** · Zimmer markieren → **Eigenschaften setzen** (Renovierung, Boden) · **Renovierungsliste einfügen**) · *Zimmerkarte*: **Person hinzufügen** (aus den Anreisen ohne Zimmer oder neu anlegen und gleich einplanen), Bewohner, Zimmer ändern, fest/geplant, Umzug planen/zurücknehmen, Mängel melden/beheben/unbewohnbar, Hinweis, Notizen mit Wiedervorlage, zur Reinigung · *Defekte Zimmer* (nach Dringlichkeit, „behoben“ je Mangel, nächste Anreise, FM-Bericht, FM-Excel, Erledigte aus der FM-Liste übernehmen, für Mail kopieren) |
| **Reinigung** | *Reinigungsliste* (heute/Woche, abhaken, eilige auf einmal, Zimmer hinzufügen, drucken) · **Wochenblatt** zum Aushängen (Woche wählbar, mit/ohne Namen) · *Facility-Checks* |
| **Termine** | *Liste* (fällig, demnächst, erledigt) · *Monat* (Klick auf einen Tag = neuer Termin, Klick auf einen Eintrag = öffnen) · eigene Termine anlegen/ändern/löschen |
| **Assistenz** | *Aufträge* in normalen Sätzen (verstehen → prüfen → ausführen, Rückgängig je Auftrag) · *Mails* (einfügen oder aus Outlook, erkennen, Person zuordnen, umsetzen, Posteingang) · *Fragen & Zahlen* (aus den Daten, optional KI) |
| **Mieter** | Verträge, Mail zum Vertragsende (Outlook-Entwurf), *Neuer Mieter* (alle Unterlagen als PDF), *Verlängern* (Nebenabrede Word + PDF), Unterlagen neu erstellen |
| **Auswertung** | *Lage* (heute, Verlauf mit Prognose, **anstehende Anreisen 21 Tage**) · *Belegung* (Zeitraum, Personentage, Ø/Höchst/**Tiefst**, **Ø Auslastung**, **Tagesverlauf nach Belegungsart**, **Personentage je Monat**, **Häuser**, **Wochentags- und Saisonmuster**) · *Prognose* (Monate, 80/95 %-Spannen, **Backtest im Diagramm**, Was-wäre-wenn, Modell, Blind-Prognosen) · *Zimmer & Engpässe* (frei jetzt und nach Planung, EMR/Doppel mit Ampel, Lage) · Standort und Netto/Brutto |
| **Daten & Import** | Anreiselisten, UWT, Gebäudeplan (prüfen und übernehmen), ZKL mit Abgleich, Zimmer-Pivot, Belegungs-Pivot (auch vom Server), Kapazitäten, Mieten/Anreisen für die Statistik, manuelle Einträge |
| **Inventar** | *Gegenstände* (Bestand, verteilt, im Lager, verteilen/entfernen, **wo steht das?** je Haus) · *Zimmer* (Haus, Suche, **nur ohne Ausstattung**, Ausstattung ändern, kopieren) · ***Übersicht je Haus*** · Inventarliste drucken (alle oder je Haus), **Excel** |
| **Einstellungen** | *Allgemein* (Zimmerplanung, Erinnerungen, Engpass-Grenzen, KI mit **Verbindung testen**) · *Zimmer-Stammdaten* · *Sicherung & Verlauf* |
| **Steuerung** (Leitung, ganz unten) | *Cockpit* · *Vorhaben* · *Zeitplan & Kapazität* · *Finanzen* · *Grundlagen* · Entscheidungsvorlage (PDF) – siehe „neu in 0.46“ |

**Kennzahlen sind Knöpfe** (neu in 0.5): Ein Klick filtert (z. B. Zimmer-Übersicht „frei“, Reinigung „erledigt“,
defekte Zimmer „dringend“, Anreise „ohne Zimmer“, Mieter „Mail offen“) oder springt an die passende Stelle (auf
Heute: „frei“ → Zimmer-Übersicht, „ohne Zimmer“ → Zuteilen, „nach Planung“ → Engpässe, „Mängel“ → defekte Zimmer).
Nochmal klicken hebt den Filter auf. Knöpfe und Umschalter sind plastischer gestaltet.

Überall: **Strg+K** sucht Personen, Zimmer und Seiten · **Strg+Z** bzw. „Rückgängig“ nimmt die letzte Änderung
zurück · Aufgaben und Formulare gleiten als **Panel von rechts** herein, der Hintergrund wird abgedunkelt –
Klick daneben oder Esc schließt · **A** öffnet die Aufgaben.

**Neu in 0.6 – moderner und verständlicher für neue Nutzer:**
* Aufgaben-Karten mit Symbol je Aufgabentyp (Anreise, Reinigung, Mängel, Termin, Mail …), mehr Luft;
  **dringend** = roter linker Rand mit leichtem Leuchten, *als Nächstes* = orange, *zur Info* = violett.
* Hauptknöpfe mit violett-indigo Verlauf, alle Knöpfe reagieren auf Maus (leicht größer, heller, Klick-Feedback).
* Glas-Optik (halbtransparente, weichgezeichnete Flächen) für Navigation, Kopf, Blöcke und Panel; rundere Ecken.
* Kennzahlen in Monospace-Ziffern mit Symbol; **Zustände überall gleich**: frei grün ✓, belegt blau, geplant violett,
  gesperrt grau, Mängel orange „!“, unbewohnbar rot (Legende, Zimmerliste, defekte Zimmer, Zimmerkarte).
* „Willkommen“-Kasten auf *Heute* mit fünf ersten Schritten – verschwindet dauerhaft mit „Verstanden“.

## Rollen und Standorte (neu in 5.2)

| | Anwender/in | Strategisch | Unternehmensleitung | Administrator |
|---|---|---|---|---|
| Anreisen, Zimmer, Mieter, Gäste, Reinigung, Tickets, Hilfsmittel, Chat | ja | ja | – | ja |
| Listen einlesen | eigener Standort | ja | – | ja |
| Malus | vorschlagen, ohne Beträge | freigeben | – | ja |
| Reinigungskosten, Rechnungsprüfung, Export | – | ja | – | ja |
| Prognosen, Renovierung, Kosten je Zimmer | – | ja, mit allen Standorten | – | ja |
| Kennzahlen | – | ja | ja (nur diese) | ja |
| Preise & Tarife | – | ansehen | – | ändern |
| Benutzer, Stammdaten | – | – | – | ja |

- **Nur der eigene Standort:** Freigegeben wird je Person. An einen anderen Standort kommt sie nicht – weder über das
  Standort-Menü noch über Suche, Auswertung, Reinigungskosten, Schnellauskunft oder das Einlesen. Seiten, die alle
  Standorte zusammen zeigen (Prognosen, Maßnahmen, Steuerung), brauchen die Freigabe für alle drei.
- **Vor der Anmeldung** ist nichts sichtbar und nichts bedienbar, auch keine Windows-Meldung.
- **Fehler behoben (seit 1.33):** Wurde die Seite mit dem Anmeldefenster neu geladen, war das Programm nach einigen Sekunden
  ohne Anmeldung offen. Auch das Festlegen des eigenen Passworts lässt sich durch Neuladen nicht mehr umgehen.
- **Änderungen am Konto gelten sofort** (nach einigen Sekunden), auch wenn die Person gerade angemeldet ist. Ein
  gesperrtes Konto wird abgemeldet.
- **Mehrere anlegen:** Einstellungen → Benutzer → „Mehrere anlegen …“. Eine Person je Zeile:
  `Name; Standort; Rolle; Windows-Name`, auch aus Excel kopiert. Die Startpasswörter stehen nur einmal auf dem Bildschirm.
- Einzelne Rechte anders als in der Rolle: im Benutzer unter „Ausnahmen“. „Das sieht diese Person“ zeigt das Ergebnis.
- Grenzen: Die Rollen schützen das Programm, nicht die Dateien im Netzwerkordner – das regelt die IT über die
  Ordnerrechte. Der Chat-Kanal „Alle Standorte“ ist für alle da.

## Menü wählbar: links oder oben wie in Word (neu in 5.1)

Einstellungen → Allgemein → Darstellung (oder Konto-Menü oben rechts, oder Optionen → Oberfläche): **Menü links** oder
**Menüleiste oben (wie Word)**. Gilt je Person und bleibt gemerkt. Zurück: Datei → „Menü links anzeigen“. Beide Formen
erreichen dieselben Seiten, auch *Preise & Tarife* (Verwaltung) und *Kennzahlen* (Programme).

## Neues Menü, Kennzahlen, Preisliste, wichtige E-Mails (neu in 5.0)

**Menü links statt Menüband** – sechs Punkte, darunter höchstens eine Reihe Tabs. Was jemand nicht darf, ist ausgeblendet.

| Punkt | Tabs |
|---|---|
| Dashboard | – |
| Belegung & Gäste | Anreisen · Zimmer & Etagen · Mieter & Teilnehmer · Gästegruppen |
| Reinigung & Tickets | Tickets & Reklamationen · Reinigungspläne · Malus-Freigabe |
| Reinigungskosten | – |
| Assistent | – |
| Einstellungen | Allgemein · Preise & Tarife · Daten & Zimmer · Benutzer |

„Ansicht“ rechts neben dem Titel wechselt die Darstellung, „Mehr“ enthält Seltenes. „Programme“ oben rechts: Hilfsmittel und
Planung (Prognosen, Renovierung, Kosten je Zimmer). Die Menüleiste oben wie in Word bleibt wählbar (5.1).

**Reinigungskosten:** jede beauftragte Reinigung hat eine feste Nummer (z. B. `GR-GS-2027-00001`). Karten zählen genau, darunter
eine Liste mit Zimmer, Datum, Auslöser, Status, Menge, Einzelpreis, Betrag. Export als Excel, CSV oder PDF.

**Preise & Tarife** (Einstellungen): Preisliste mit „gültig ab“, je Tarif USt, Standard-Plus-Zimmer, eigener Preis oder „nicht
berechnen“ je Belegung. Der Abreisetag zählt nicht. Der Monatspreis gilt für ganze Monate und ist sonst die Obergrenze. Der
Doppelzimmerpreis gilt für das Zimmer. Mieter zahlen die Miete aus dem Vertrag.

**Unternehmensleitung** (Benutzer → Rolle): sieht nur die Seite „Kennzahlen“ – Belegungsquote, belegte Zimmer, Erlöse,
Reinigungskosten, Ergebnis, Malus-Abzüge und den Verlauf über sechs Monate, je Monat, Quartal oder Jahr. Keine Namen, keine
Suche, keine Meldungen. Administratoren finden die Ansicht unter „Programme“.

**Wichtige E-Mails** auf dem Dashboard: Mails zu Personen, Zimmern oder Tickets, ein Klick öffnet das Zimmer, die Person oder
das Ticket. Einrichten unter Einstellungen → Allgemein: Outlook-Ordner (klassisches Outlook), Regeln, Stichwörter und als Reserve
ein Ordner mit gespeicherten `.msg`/`.eml`-Dateien. Ist nichts erreichbar, steht dort der letzte Stand mit Uhrzeit.

## Rechnungsprüfung Reinigung (neu in 4.30)

- Reinigung → Reinigungskosten → „Rechnung prüfen …“: Rechnung der Reinigungsfirma als PDF, E-Rechnung (XRechnung,
  ZUGFeRD) oder Excel hochladen. INNternat liest Nummer, Leistungsmonat und Positionen und schlägt vor, wozu jede gehört.
- Alles lässt sich korrigieren, Positionen ergänzen oder entfernen. Die Zuordnung wird für die nächste Rechnung gemerkt.
- Vergleich je Bereich mit der eigenen Aufstellung: stimmt / zu viel / weniger berechnet, mit Grund (Menge, Preis, noch
  offen, Satz fehlt). Rundung bis 1 € bzw. einen halben Cent je Leistung zählt nicht. Alle Beträge netto.
- Hinweise: Positionen ergeben nicht das Netto; Rechnungsnummer schon erfasst. Mehrere Rechnungen eines Monats zählen
  zusammen.
- Ergebnis „in Ordnung“, „reklamiert“ oder „in Prüfung“; „Rückfrage an die Firma …“ schreibt den Text (wird nie von
  selbst gesendet). Originale liegen im Datenordner unter `Reinigungsrechnungen`.

## Zweite Sicherung an einem anderen Ort (neu in 4.29)

- Datei → Informationen & Sicherung → „Zweite Sicherung einrichten …“ (Administrator): einmal am Tag kommt der
  **ganze Datenordner** (alle Standorte, Akten, Verträge, Listen, Vorlagen) als ZIP in einen Ordner an einem anderen Ort.
- Ein PC macht es im Hintergrund; erreicht er den Ordner nicht, versucht es der nächste. Jede Kopie wird zurückgelesen
  und geprüft, bevor sie zählt.
- Aufgehoben werden die letzten 14 Tage (einstellbar) und je Monat der erste Stand (6 Monate). Sind plötzlich viel
  weniger Dateien da, wird nichts gelöscht und gewarnt.
- Bleibt die Sicherung länger als 3 Tage aus, steht im Cockpit „Zweite Sicherung prüfen“ (Administratoren).
- Hinweis, wenn der Ordner auf demselben Laufwerk liegt; Ordner innerhalb von INNternat sind gesperrt.
- Zurückspielen von Hand – die Anleitung liegt als `WIEDERHERSTELLEN.txt` in jeder ZIP. Die ZIP ist nicht verschlüsselt
  und enthält personenbezogene Daten.

## Gutschrift für entfallene Abzüge (neu in 4.28.1)

- Entfällt ein Abzug erst nach dem Monatsabschluss (nachgeholt oder storniert), schreibt das Programm den Betrag im
  nächsten offenen Monat des Standorts gut – genau einmal und nur, wenn er in einem Abschluss abgezogen war.
- Unter „Abzüge“ als „Gutschrift: Abzug aus MM/JJJJ entfällt …“ mit negativem Betrag.

## Raumbuch „gültig ab“ und späte Abzüge (neu in 4.28)

- **Raumbuch einlesen** (Gebäudereinigung) fragt, ab welchem Monat die neuen Turnus-Kosten gelten – auch künftig, z. B.
  der neue Vertrag schon im Dezember ab Januar. Davor rechnet das Programm mit dem bisherigen Stand. „Berichtigung“
  gilt auch für zurückliegende offene Monate. Raumliste, Tickets und neue Abzüge nutzen sofort das neue Raumbuch.
- Turnus, Raumstatus und Stundensatz von Hand geändert: gilt ab dem laufenden Monat (beginnt ein neuer Stand erst
  später, mit diesem).
- Kostenermittlung → „Frühere Stände“ mit Betrag je Monat; Löschen (Admin) = die Monate davor rechnen mit dem Stand
  danach.
- Beim Einlesen Hinweis auf aktive Räume, die nicht in der neuen Mappe stehen (sie werden weiter berechnet).
- **Tägliche Sicherung** enthält jetzt auch die Monatsabschlüsse (`austausch_reinigung/abschluss`);
  „Wiederherstellen“ holt sie mit zurück.
- **Abzüge nach dem Abschluss** kommen als Nachtrag in den nächsten offenen Monat – genau einmal.

## Reinigungskosten: Abschluss je Standort, Preise „gültig ab“ (neu in 4.27)

- **Monat abschließen je Standort:** Goslar, Bad Pyrmont und Weser-Ems werden einzeln abgeschlossen. „Alle Standorte“
  zeigt Abgeschlossenes eingefroren und rechnet nur die offenen; „Monat abschließen“ schließt dort alle offenen ab.
  Abschluss aufheben: Standort wählen (Admin). Alte gemeinsame Abschlüsse gelten weiter.
- Ein Standort ohne Planleistungen des Internats wird nicht mit 0 € abgeschlossen, sondern bleibt offen.
- **Nachträge genau einmal:** Später Bestätigtes kommt in den nächsten noch offenen Monat des Standorts und wird mit
  ihm abgeschlossen (bisher nur Anzeige im laufenden Monat). Es gilt der Preis des Leistungsmonats.
- **Preise „gültig ab“:** Unter Kostensätze wählen, ob der angezeigte Preisstand berichtigt wird oder neue Preise ab
  einem Monat gelten – auch beim Übernehmen aus der Kalkulationsmappe. Liste der Preisstände mit Ansehen/Löschen.
  Regeln (Tage, Zählweise, Schalter) gelten immer für alle offenen Monate.

## Mieter-Apartments: Grundreinigung nur nach dem Auszug (neu in 4.26.3)

- Mieter-Apartments bekommen eine Grundreinigung nur nach dem Auszug. „Vorbereiten“ zählt bei Mietern nicht mehr; von
  Hand eingetragene Reinigungen (z. B. nach einem Schaden) zählen weiter. Andere Zimmer unverändert.

## Reinigungskosten: Sätze aus dem Paket (neu in 4.26.2)

- Liegt im Programmordner `modern_ui/vorgaben/reinigungskosten.json`, übernimmt das Programm diese Kostensätze beim
  Start einmalig in den gemeinsamen Ordner – **nur Sätze, die noch leer sind**; Eingetragenes wird nie überschrieben.
- Die Datei kommt nur mit dem ausgelieferten Paket (echte Vertragspreise) und steht nie im Repository
  (`vorgaben/` ist ausgeschlossen). Jede Vorgabe hat eine `id` und wird genau einmal übernommen – später geleerte
  Sätze füllt sie nicht wieder.

## Reinigungskosten: fehlende Kostensätze benannt (neu in 4.26.1)

- Fehlt ein Kostensatz, nennt die Seite Reinigungskosten jetzt genau, welcher – z. B. „Unterhaltsreinigung Zimmer –
  € je Zimmer und Woche (679 Positionen)“, „Grundreinigung Einzelzimmer“, „Grundreinigung Mieter-Apartment“,
  „Wasserhygiene – € je Spülung“, „Sonderreinigung – Pauschalsatz Sanitär“.
- Darunter der Knopf „Kostensätze eintragen oder aus Kalkulationsmappe übernehmen …“ (Admin der Gebäudereinigung);
  ohne Admin-Rolle „Kostensätze ansehen“ mit dem Hinweis, wer eintragen darf.
- Positionen merken sich dafür ihre Zimmerart; ältere abgeschlossene Monate bleiben lesbar („Zimmerart unbekannt“).

## Reinigungskosten: Sätze aus der Kalkulationsmappe (neu in 4.26)

- Reinigungskosten → Kostensätze → **„Aus Kalkulationsmappe übernehmen …“** (Admin): die Kalkulationsmappe des
  Reinigungsvertrags hochladen, Vorschau prüfen, „Übernehmen“. Übernommen wird:
  - **Grundreinigung** = Preis „Internats- und Gästezimmer bei Auszug / vor Einzug“ (Einzel- und Doppelzimmer);
    **Gästezimmer** = dieser Preis + „Betten beziehen“ + „Service-Zimmer“. Mieter-Apartments bleiben unverändert.
  - **Wasserhygiene** = Stundensatz aus „Wasserhygiene (1× wöchentlich auf nicht belegten Internatszimmern)“ ×
    Minuten je Zimmer und Spülung (Standard 5 Minuten, in der Vorschau änderbar).
  - **Unterhaltsreinigung Zimmer** = ein Satz für alle Zimmer: Durchschnitt je Teilnehmerzimmer des gewählten
    Standorts (Standard Goslar) aus Fläche ÷ Leistung × Stundensatz; Zimmer mit „keine Reinigung“ zählen nicht.
- Gezählt wird weiter nur, was in INNternat steht: belegte Zimmer → Unterhaltsreinigung je Woche, leere Zimmer →
  Wasserhygiene. Die Zimmer der Mappe liefern nur den Preis.
- Sätze mit bis zu 4 Nachkommastellen (z. B. 17,375 €); Beträge kaufmännisch auf den Cent gerundet.
- Wasserhygiene in den Kostensätzen auch von Hand: „€ je Stunde“ und „Minuten je Zimmer und Spülung“.
- Die Mappe bleibt bei euch – Preise stehen nicht im Programm, nur in den Kostensätzen im gemeinsamen Datenordner.

## Reinigungskosten: Mieter ohne Unterhaltsreinigung (neu in 4.25.1)

- Mieter reinigen selbst: Mieter-Apartments zählen bei der wöchentlichen Unterhaltsreinigung nicht, und eine Woche,
  in der in einem Zimmer nur Mieter wohnen, auch nicht.

## Reinigungskosten: Unterhaltsreinigung Zimmer und Liegenschaft getrennt (neu in 4.25)

- **Unterhaltsreinigung Zimmer:** 1× pro Woche je Zimmer, wenn es in der Kalenderwoche an mindestens einem Tag
  bewohnt ist (Doppelzimmer einmal); die Woche gehört zum Monat ihres Montags. In einer Woche mit Grundreinigung
  zählt sie nicht – die Grundreinigung ersetzt sie. Ein Satz je Zimmer und Woche (Kostensätze). Vergangene Wochen
  werden abgerechnet, kommende stehen als Prognose da.
- **Unterhaltsreinigung Liegenschaft:** Raumbuch der Gebäudereinigung **ohne die Zimmer** (Flure, Sanitär,
  Seminarräume …). Welche Raumgruppen Zimmer sind, erkennt INNternat an der Bezeichnung (z. B. „Teilnehmerzimmer“)
  und lässt sich unter Kostensätze ändern.
- Leere Zimmer: keine Unterhaltsreinigung, sondern Wasserhygiene im Rhythmus aus dem Vertrag (Schwelle, Intervall,
  Preis unter Kostensätze). Jede beauftragte Reinigung aus der Reinigungsliste ist eine Grundreinigung.

## Reinigungskosten: Reinigungsliste zählt, Wasserhygiene laut Plan, Standort-Auswahl (neu in 4.24)

- **Standort als Auswahl** (Goslar, Bad Pyrmont, Weser-Ems oder Alle Standorte) statt des Umschalters; Standard ist
  der aktive Standort.
- **Grundreinigung laut Reinigungsliste:** Eine Reinigung zählt, sobald sie unter Reinigung → Reinigungsliste als
  gereinigt abgehakt ist (oder die Gebäudereinigung sie bestätigt). Mitgezählt werden jetzt auch von Hand
  eingetragene Reinigungen (z. B. Zwischenreinigung) und „Vorbereiten“ vor einer Anreise – je Zimmerart mit ihrem
  Satz (Einzel-, Doppel-, Gästezimmer, Mieter-Apartment). „Entfallen“ in der Gebäudereinigung geht vor.
- **Wasserhygiene laut Plan:** Vergangene Spültermine zählen ohne Bestätigung (abschaltbar); neuer eigener Preis je
  Spülung für **Gästezimmer** (leer = wie alle).
- Warum vorher nur der Turnus zu sehen war: Planleistungen zählten nur nach Bestätigung durch die Gebäudereinigung,
  und ohne eingetragene Sätze stand „Satz fehlt“.

## KI-Assistent: Schnellauskunft als ganze Seite (neu in 4.23)

- **Seitenleiste links:** „Neues Gespräch“, Suche in den Verläufen, **Angepinnt**, **Verlauf** (Heute, Gestern,
  Diese Woche, Älter; über „⋯“ anheften, umbenennen, löschen) und **Schnellzugriff** nach Thema – Belegung, Prognose,
  Anreisen, Mieter & Vergleich. Nur Fragen, die aus den Daten beantwortet werden; der oben gewählte Standort
  (Alle, Goslar, Bad Pyrmont, Weser-Ems) wird eingesetzt.
- **Hauptbereich:** Titel des Gesprächs, Standort-Wahl, woher die Antworten kommen. Frage rechts, Antwort als Karte
  mit der Hauptzahl groß, Text, Tabelle (scrollt in der Karte, Kopf bleibt stehen), Herkunft („aus den Daten
  berechnet“ / „lokale KI“), Uhrzeit, Kopieren und **Folgefragen** zum Anklicken. Leere Seite: Begrüßung mit 6
  Startkarten. Eingabe unten: Enter senden, Shift+Enter neue Zeile.
- Unter 900 px Breite klappt die Seitenleiste ein (Knopf „☰“ oben links).
- Verläufe liegen **nur auf diesem PC**, getrennt je angemeldetem Konto (höchstens 50 Gespräche à 40 Nachrichten).
- Behoben: Die Schnellauskunft erschien seit 4.12 als kleines Fenster unten rechts (gleicher Stil-Name wie der
  Team-Chat).

## Auswertung → Belegung: Vergleichszahl wie RIOS (neu in 4.22.1)

- „Im Schnitt belegt“ zählt **Personen laut Belegungsliste (Pivot)** als **Durchschnitt über den gewählten Zeitraum**
  – nicht den Gebäudeplan. RIOS zeigt dagegen **Zimmer mit mindestens einer Person an einem Tag**. Deshalb weichen
  die Zahlen ab (andere Quelle, anderer Zeitraum, Personen statt Zimmer).
- Neu daneben: **„Heute laut Gebäudeplan (wie RIOS)“** – belegte Zimmer von allen Zimmern, Zimmerauslastung in %,
  Personen und Datum des Gebäudeplans, je Standort oder für alle. Diese Zahl ist direkt mit RIOS vergleichbar.

## Reinigungskosten: Internat und Gebäudereinigung zusammen (neu in 4.22)

- **Neu: Reinigung → Reinigungskosten** (Vorgesetzte/r): je Monat eine Gesamtaufstellung –
  reguläre Reinigung (Turnus aus dem Raumbuch) + Grundreinigung nach Auszügen + Wasserhygiene bei Leerstand +
  Sonderreinigung (Tickets) − Abzüge für nicht erbrachte Leistungen − **nur freigegebener Malus**. Je Block
  „abgerechnet“, „offen“ (noch nicht bestätigt bzw. abgenommen), „Prognose“ und „ohne Satz“; aufklappbar jede
  Position mit Datum, Standort, Zimmer/Raum, Kennung (Planleistung, T-…, R-…, M-…), Menge, Satz, Betrag und Status.
  Dieser Standort oder alle Standorte, Excel-Export.
- **Regeln:** Grundreinigung und Wasserhygiene zählen erst, wenn die Gebäudereinigung sie als erledigt bestätigt hat;
  Sonderreinigung erst nach Abnahme „in Ordnung“ (beides abschaltbar). Malus-Vorschläge, verworfene und aufgehobene
  Fälle mindern die Kosten nie. Fehlt ein Satz, steht „Satz fehlt“ – nie stillschweigend 0 €.
- **Kostensätze an einer Stelle** (Reinigungskosten → Kostensätze, Admin): Grundreinigung je Zimmerkategorie und
  Zählweise, Wasserhygiene (Schwelle, Intervall, € je Spülung), Sonderreinigung als Standard- und Pauschalsatz je
  Kategorie für Tickets ohne eigenen Preis. Die bisherigen Werte aus der Gebäudereinigung sind übernommen.
- **Monat abschließen** (Vorgesetzte/r): friert die Aufstellung ein. Was danach für diesen Monat noch bestätigt oder
  abgenommen wird, erscheint im laufenden Monat als **Nachtrag**. Aufheben nur durch Admins.
- **Gebäudereinigung → Tickets → „Planleistungen Internat“:** die Grundreinigungen und Spülungen aus der Belegung
  als *erledigt* oder *entfallen* bestätigen (einzeln, mehrere oder „alle fälligen“). Die **Abrechnung** der
  Gebäudereinigung zeigt dieselbe Aufstellung.
- **Schnittstelle:** fester Austauschordner `austausch_reinigung/` im gemeinsamen Datenordner – das Internat legt
  seine Planleistungen ab (alle 15 Minuten), die Gebäudereinigung ihre Rückmeldung (alle 5 Minuten und sofort nach
  einer Bestätigung). Ohne Rückmeldung zeigt die Seite die internen Kosten und sagt es; oben steht immer der Stand
  beider Seiten (gelb, wenn älter als 24 Stunden oder nur die Kopie auf diesem PC erreichbar ist).
- **Gästegruppen in der Anreise:** Eine Gästegruppe steht an ihrem Anreisetag in den Anreisen – auch ohne Namen.
  Über der Liste steht die Gruppe (Plätze mit/ohne Namen, „Namen eintragen“); auf der **Anreiseliste**, der
  Schlüsselliste und den Zimmerschildern stehen die Plätze ohne Namen als „Gruppe – Platz n (Name folgt)“ mit Zimmer.

## Gebäudereinigung: Antworten direkt per Mail (neu in 4.21)

- Die Reinigungsfirma (und interne Empfänger) können **einfach auf die Benachrichtigung antworten**. INNternat liest
  die Antworten alle 5 Minuten aus einem Outlook-Ordner und trägt sie am Ticket ein – „↩ … (per Mail)“ im Verlauf.
- **Zuordnung:** Ticket-Nummer aus dem Betreff (`[INNternat T-0012]`), Absender muss ein Empfänger dieses Tickets
  sein. Fremde Absender, unbekannte Tickets und Empfänger, die das Ticket gar nicht bekommen, landen unter
  **„Zu prüfen“** – am Ticket ändert sich dann nichts.
- **Erste Zeile „Angenommen“ oder „Erledigt“** setzt den Status wie beim Formular (gleiche Grenzen: keine Abnahme, kein
  Storno, kein Malus). „Termin …“ und „Nicht möglich …“ kommen zusätzlich unter „Zu prüfen“; alles andere ist eine
  Nachricht im Verlauf. Das Zitat der alten Mail wird abgeschnitten; jede Mail zählt genau einmal; eigene
  Benachrichtigungen im Gruppenpostfach werden übersprungen. Die KI-Prüfung der Rückmeldungen (4.18) gilt auch hier.
- **Einrichten** (Gebäudereinigung → Datei → Einstellungen): „Antworten direkt per Mail erlauben“ (Admin) – die Mail
  sagt dann „einfach antworten“ statt „nicht antworten“; auf **einem** PC mit Outlook den **Outlook-Ordner für
  Mail-Antworten** eintragen (z. B. „Posteingang“ oder „Gruppenpostfach/Posteingang“). Mails werden nur gelesen.
- Die KI-Meldungen aus dem Postfach (4.17) lassen diese Antworten aus – sie stehen ja am Ticket.

## Tierzimmer-Unterlagen: vorbefüllen, senden, erinnern, Rücklauf (neu in 4.20)

- **Auslöser:** Wer einem Tierzimmer (Stammdaten „Tier-Zimmer“, Haus 3.1 EG/UG) zugewiesen wird – neu oder per
  Zimmerwechsel –, bekommt das Dokument „Unterbringung mit Tier“ automatisch vorbefüllt in die Teilnehmer-Akte.
  Zusätzlich prüft der 15-Minuten-Takt kommende Anreisen in Tierzimmern (auch aus dem Gebäudeplan); wer schon im Haus
  wohnt, wird nicht nachträglich erfasst. Wer aus den Tierzimmern auszieht, bekommt „entfällt“.
- **Vorbefüllt** werden nur Name, Maßnahme, Unterbringungszeitraum, Zimmer, TN-ID (Kopfzeile) und „Freigabe erteilt
  durch“ (= angemeldetes Konto). Tierdaten, Nachweise und Unterschriften bleiben leer; die Felder bleiben in Word
  ausfüllbar, Layout und Logo unverändert.
- **Status:** vorbefüllt → ausgehändigt → unterschrieben hochgeladen, jeweils mit Zeitpunkt und wer; Erinnerungen mit
  Zeitpunkt und Anzahl. Alles in der Akte der Person unter „Tierzimmer-Unterlagen“: herunterladen/drucken,
  „Per E-Mail senden“ (Vorlage A), „Erinnerung senden“ (Vorlage B), „Als ausgehändigt markieren“,
  „Unterschriebenes hochladen …“, „Zurücksetzen“.
- **E-Mail:** direkt über das klassische Outlook mit Anhang (Status wird automatisch gesetzt) oder auf Wunsch nur als
  Entwurf. Ohne Outlook kommt ein E-Mail-Entwurf (`.eml`) mit Anhang zum Öffnen im Mailprogramm. Ohne E-Mail-Adresse
  sind die Knöpfe gesperrt; die Adresse lässt sich direkt in der Box eintragen.
- **Cockpit:** Karte „Tierzimmer: N unterschriebene Unterlagen fehlen“ – dringend, wenn die Anreise in 3 Tagen oder
  früher ist; je Person Status, „Zuletzt erinnert am … (n×)“, Senden/Erinnern und Akte. Verschwindet nach dem Upload.
- **Einstellungen → Allgemein → Tierzimmer-Unterlagen:** Vorlage hochladen (liegt im gemeinsamen Datenordner unter
  `Vorlagen/Tierzimmer/`), Feld-Zuordnung, beide E-Mail-Texte, Entwurf ja/nein, Absender-Postfach, Hinweis nach … Tagen.

## Gebäudereinigung mit lokaler KI: Malus-Entwurf und Musteranalyse (neu in 4.19)

- **Malus vorschlagen** zu einer Reklamation (Vorgesetzte/Admin): **„KI-Entwurf“** füllt Katalog-Code und eine
  sachliche Begründung aus Reklamation, Ticket und Verlauf vor. Gespeichert wird erst mit „Vorschlagen“, freigegeben
  wie immer im Vier-Augen-Prinzip; Beträge rechnet weiter der Katalog. Ohne KI: Code laut Regel und eine Vorlage.
- **Auswertung → Häufungen:** INNternat zählt Tickets, Reklamationen und Fristüberschreitungen je Raumgruppe, Raum,
  Kategorie, Wochentag und Standort. **„Auffälligkeiten erklären (KI)“** ordnet sie ein – mit den echten Zahlen als
  Beleg; Zahlen, die nicht gezählt wurden, verwirft INNternat.

## Gebäudereinigung mit lokaler KI: einordnen, Rückmeldungen prüfen, zusammenfassen (neu in 4.18)

- **Neues Ticket:** Feld **Kategorie** (Sanitär, Gemeinschaftsfläche, Zimmer, Sonderreinigung, Sonstiges) – die Regel
  füllt es aus dem Raum vor. **„✨ Vorschlag“** lässt die lokale KI Kategorie und Stufe aus der Beschreibung
  vorschlagen; gespeichert wird erst mit „Ticket anlegen“. Sanitär bleibt Hygiene-Notfall – die KI stuft nie herab.
- **Rückmeldungen prüfen:** Der Rechen-PC liest den Freitext neuer Formular-Antworten. Steht „erledigt“ im Formular,
  im Text aber „Schlüssel fehlte“ o. Ä., kommt die Antwort zusätzlich in **„Zu prüfen“**. Der Status bleibt, wie das
  Formular ihn gesetzt hat; im Verlauf steht das KI-Ergebnis unter der Antwort.
- **„✨ Verlauf zusammenfassen“** im Ticket: 2–3 Sätze und offene Punkte (die Absendernamen gehen nicht an die KI).
- Einschalten unter Einstellungen → „KI-Meldungen (lokal)“: „Reinigung: Ticket einordnen“ und „Reinigung: Rückmeldungen
  prüfen und Verlauf zusammenfassen“.

## KI-Meldungen: Mails & Postfach und Hilfsmittel (neu in 4.17)

- **Mails & Postfach:** Der Rechen-PC liest alle 15 Minuten die neuesten Mails des Outlook-Ordners (Einstellungen →
  Outlook-Vorschau; nur lesen). Anmeldungen, Gäste, Stornos und Abbrüche erscheinen in den KI-Meldungen – die Regeln
  erkennen Art, Person und Zeitraum, die lokale KI prüft und ergänzt (auch Mails, die die Regeln nicht verstehen).
  **„Mail öffnen & übernehmen“** zeigt die Mail mit „Erkennen & übernehmen“; umgesetzt wird nie automatisch.
  Der Mailtext wird nicht im Feed gespeichert. Sichtbar mit dem Recht „Anreisen und Abreisen bearbeiten“.
- **Hilfsmittel:** Hinweise zum Maßnahmeende (beendet / endet bald / endet früher) stehen im Feed und verschwinden,
  sobald das Hilfsmittel zurück ist. Betrifft eine Mail (Abbruch, Storno, Rückgabe …) eine Person mit offenen
  Hilfsmitteln, nennt die KI die betroffenen Ausgaben und das Datum laut Mail – **„Hilfsmittel öffnen“**; die
  Rückgabe trägt nie die KI ein.
- Einschalten je Bereich unter Einstellungen → „KI-Meldungen (lokal)“.

## Reinigungskosten: Wasserhygiene und Grundreinigung nach Auszügen (neu in 4.16)

- Gebäudereinigung → **Kostenermittlung** zeigt je Monat und Standort:
  - **Wasserhygiene:** wie oft leer stehende Zimmer gespült werden müssen – ab einer Schwelle (Standard 7 Tage
    leer), danach im Intervall (Standard alle 7 Tage); erledigt und geplant getrennt, je Zimmer aufgeschlüsselt.
    Doppelzimmer zählen erst, wenn beide Betten frei sind; Sperrungen zählen als leer.
  - **Grundreinigung nach Auszügen:** aus den Auszügen laut Belegung, je Zimmer und Auszugstag (oder je Person),
    mit Satz je Zimmerkategorie (Einzel-, Doppel-, Gästezimmer, Mieter-Apartment) und Aufschlüsselung je Auszug.
- Beides fließt (abschaltbar) als eigene Spalten in die **Monatsabrechnung**.
- Einstellungen der Gebäudereinigung (Admin) → „Internat: Wasserhygiene und Grundreinigung“: Schwelle, Intervall,
  Preis je Spülung, Bad über den Flur, Sätze je Kategorie, Zählweise. Fehlt ein Satz, steht das als Hinweis da.
- Jeder Standort rechnet seine Werte im 15-Minuten-Takt (oder per „Jetzt neu rechnen“) und legt sie in den
  gemeinsamen Ordner – die Reinigungskosten zeigen so alle Standorte.

## Gästegruppen und Kontaktdaten der Mieter (neu in 4.15)

- **Gästegruppen** (Anreisen → Gäste & Mieter → „Gästegruppen“): Gruppe mit Name, Zeitraum und Personenzahl anlegen –
  auch ohne Namen. INNternat schlägt die Zimmer vor: **zuerst die Gästeetage**, reicht sie nicht, **so nah wie
  möglich** (zuerst die Etage darunter, in Goslar die 5. Etage, dann weiter weg, dann andere Häuser). Zimmer lassen
  sich abwählen; die Gruppe blockiert sie sofort.
- **Namen nachtragen:** Namen aus Excel kopieren und einfügen (eine Person je Zeile), eine **CSV-/Excel-Liste**
  hochladen (Vorlage zum Herunterladen) oder je Platz eintippen. Jeder Gast steht dann im Zimmer seines Platzes;
  Fehler werden mit Zeilennummer gemeldet.
- **Mieter:** neues Feld **Telefon**; E-Mail und Telefon werden beim Speichern geprüft und stehen in der Mieterliste
  als Links – Klick öffnet das Mailprogramm bzw. die Telefon-App.

## Archiv für Meldungen im Cockpit (neu in 4.14)

- Nachrichten, Neuigkeiten (Glocke) und KI-Meldungen lassen sich **archivieren** – einzeln per Knopf
  „Archivieren“ (bei Nachrichten und KI-Meldungen ersetzt er „Erledigt“).
- **Automatisch** im Archiv: nach einstellbar vielen Tagen ohne neue Antwort (Standard 14) oder nach dem
  **„gültig bis“** einer Nachricht (neues Feld bei „Neue Nachricht“). Ungelesene Nachrichten bleiben stehen.
- **Archiv** links im Cockpit (und in der Glocke): Filter nach Art, Zeitraum und Text, mit Grund („von Hand“,
  „automatisch nach 14 Tagen“, „gültig bis …“) und **„Wiederherstellen“** – zurückgeholte Meldungen bleiben aktiv.
- Einstellungen → Allgemein → „Meldungen archivieren“ (Administrator): Tage bis zur Archivierung (0 = aus) und
  Aufbewahrung im Archiv (Standard 90 Tage, danach gelöscht).

## KI-Meldungen: lokale KI, nur Vorschläge (neu in 4.13)

- **Neu auf „Heute“: „KI-Meldungen“** – wie ein Newsfeed. Neue Meldungen erscheinen von selbst (Hinweis oben,
  Punkt am Aufgaben-Knopf). Je Meldung: **Öffnen** (springt zur Aufgabe), **Erledigt**, **Verwerfen**.
- **Tagesbriefing:** einmal am Morgen 2–3 Sätze zum Tag; die Zahlen rechnet INNternat, die KI formuliert nur.
- **Belegung & Gebäudeplan:** Auffälligkeiten (Konflikte, Gebäudeplan, RIOS, Reinigung vor Einzug, Allergiker …)
  mit kurzer Erklärung, Wichtigkeit und nächstem Schritt.
- **Nur lokal:** Die KI läuft mit Ollama auf einem PC im Haus („Rechen-PC“) – keine Verbindung nach außen, kein
  freier Chat. Die KI **meldet nur**, geändert wird nie etwas automatisch. Ohne KI stehen die Meldungen mit dem
  Text der Regeln da – alles bleibt bedienbar.
- Einschalten (Administrator): Verwaltung → Einstellungen → Allgemein → „KI-Meldungen (lokal)“. Standard: aus.

## Chat: privat, je Standort, löschen, reagieren – Rolle Vorgesetzte/r (neu in 4.12)

- **Private Chats** („+ Privat“ im Chat): nur die beiden Personen sehen sie, auch der Administrator nicht. Privat
  schreiben kann man Personen mit gemeinsamem Standort; Administratoren erreichen alle.
- **Standort-Kanäle** nur für den eigenen Standort: Wer nur in Bad Pyrmont angelegt ist, sieht den Goslar-Chat nicht.
- **Löschen:** eigene Beiträge immer; ganzer privater Chat von jeder der beiden Personen; Standort-Chat leeren
  Administrator und Vorgesetzte des Standorts, „Alle Standorte“ nur der Administrator (über „⋮“ im Chat).
- **Antworten** mit Zitat und **Reaktionen** (👍 ❤️ 😂 ✅ 👀).
- **Rollen der Konten:** Administrator, **Vorgesetzte/r** (alle Rechte, aber nur an den eigenen Standorten, keine
  Benutzerverwaltung), Anwender/in (Rechte per Häkchen wie bisher).

## Gebäudereinigung: Rückmeldung per Microsoft Forms, Mail mit Verlauf (neu in 4.11)

- **Empfänger** je Ticket (Reinigungsfirma, interne Leute ohne INNternat – Standard: die Firma des Standorts)
  bekommen eine **Mail über Outlook** mit Ticket, Frist, Verlauf und **persönlichem Antwort-Link** – beim Anlegen,
  bei neuen Nachrichten, Statuswechsel und Reklamation; jede Mail nur einmal, bei Outlook-Fehler erneut.
- Der Link öffnet ein **Microsoft-Forms-Formular** („Jeder kann antworten“) mit eingetragener Ticket-Nr. und Code;
  am Code erkennt INNternat ohne Anmeldung, wer antwortet. Antworten (angenommen, erledigt, Rückfrage, Antwort,
  Terminvorschlag, nicht möglich) erscheinen alle 5 Minuten im **Verlauf** am Ticket; „angenommen“/„erledigt“
  setzen den Status. Falscher Code, unbekanntes Ticket, Terminvorschlag, „nicht möglich“ → „Rückmeldungen zu prüfen“.
- Einrichtung unter Einstellungen → „Rückmeldung per Microsoft Forms“ (Anleitung, Link, Empfänger, Antwortdatei).

## Gebäudereinigung: Rollen Nutzer, Vorgesetzte/r, Admin (neu in 4.10)

- **Drei Rollen** (Verwaltung → Benutzer & Rechte, Gruppe „Gebäudereinigung“), jede schließt die vorige ein:
  Nutzer (Tickets und Reklamationen, Malus vorschlagen – ohne Beträge), Vorgesetzte/r (Beträge, prüfen, Malus
  freigeben, Kosten, Abrechnung, Auswertung), Admin (Raumbuch, Fristen, Malus-Katalog, Einstellungen). Benutzer und
  Rollen verwaltet der INNternat-Administrator.
- **Geprüft in den Datenfunktionen**, nicht nur in der Oberfläche; jede Person sieht und bearbeitet nur die Vorgänge
  ihrer Standorte; Nutzer sehen keine Preise, Abzüge, Malus-Beträge und Kosten.
- Menüband und Programme-Menü zeigen nur, was die Rolle darf. Bisherige Rechte werden übernommen
  (Bearbeiten → Nutzer, Kosten → Vorgesetzte/r, Raumbuch → Admin); die Vorlage „Mitarbeiter/in“ ist jetzt Nutzer,
  „Leitung / GF“ Vorgesetzte/r.

## Gebäudereinigung: Malus-Katalog, Prüfung und Freigabe, Auswertung (neu in 4.9)

- **Jeder Malus wird von Vorgesetzten geprüft.** Abgelaufene Reklamationen (automatisch oder von Hand) erzeugen
  einen Malus-Vorschlag „zu prüfen“; Vorgesetzte geben frei (Betrag anpassbar, dann mit Begründung) oder verwerfen
  (mit Begründung). Malus von Hand vorschlagen: Katalog-Eintrag + Begründung.
- **Malus-Katalog** in den Einstellungen: Code, Text, Kategorie, fester Betrag oder % der Raumkosten (Richtwerte:
  Frist 10 %, Hygiene-Notfall 50 €, Sanitär 25 €, Qualität 10 %, Unterhaltsreinigung 10 %, Material 10 €).
  Vier-Augen-Prinzip und Verwarnstufe für Reklamationen von Hand einschaltbar.
- **Abrechnung:** nur freigegebener Malus, im Monat der Freigabe; alte Malus-Fälle werden übernommen, frühere
  Monate bleiben gleich. Aufheben nur im laufenden Monat.
- **Auswertung** (neu im Menüband, mit Excel): Malus je Monat/Standort/Kategorie/Raumgruppe, verworfen, zu prüfen,
  Quote überschrittener Fristen, Ø Reaktions- und Erledigungszeit. Startseite: „Malus zu prüfen“.

## Gebäudereinigung: Fristen, Abnahme, automatische Reklamation (neu in 4.8)

- **Fristen je Stufe** (bisherige Dringlichkeit): Hygiene-Notfall 1 h Reaktion / 4 h Erledigung (Notfallzeit Mo–So
  07–20 Uhr), Dringend 2 h / 8 h, Normal 1 / 2 Werktage, Planbar 2 / 5 Werktage oder Wunschtermin (Servicezeit
  Mo–Fr 06–18 Uhr ohne Feiertage). Außerhalb der Zeiten pausiert die Frist. Alles unter Einstellungen → „Fristen
  (SLA)“ änderbar, Bundesland für Feiertage wählbar. Sanitärräume schlagen „Hygiene-Notfall“ vor.
- **Automatisch** (alle 5 Minuten und beim Öffnen): Frist überschritten → Reklamation, Ticket „Reklamation“;
  Nachbesserungsfrist abgelaufen → „abgelaufen“ zur Prüfung durch Vorgesetzte (kein Malus ohne Freigabe – folgt
  in 4.9). Ältere Tickets bekommen ihre Frist ab dem Update, nicht rückwirkend.
- **Abnahme** erledigter Tickets: „in Ordnung“ oder „Nachbesserung“ (Grund Pflicht) → Reklamation mit
  Nachbesserungsfrist; nach erneutem „erledigt“ wieder abnehmen. Reaktion („angenommen“) wird festgehalten.
- **Frist verlegen** mit Grund (z. B. Termin mit der Firma), Start-Kennzahlen „Frist in 24 h“, „nicht angenommen“,
  „Abnahme offen“, „abgelaufen“.

## Gebäudeplan prüfen, robusteres Einlesen, wiederkehrende Erinnerungen (neu in 4.7)

Versionsnummern ab jetzt: kleine Korrekturen 4.7.1, 4.7.2 …, neue Funktionen 4.8.

- **Gebäudeplan prüfen** (Zimmerübersicht → „…“ → „Gebäudeplan prüfen“, Suche: „Auslastung“): Personen, Betten und
  Zimmer laut übernommenem Gebäudeplan am Stichtag, Vergleich mit der Zahl aus RIOS. „belegt“ in der Zimmerübersicht
  zählt Zimmer, in denen alle Betten belegt sind – teilweise belegte Doppelzimmer stehen unter „frei · mit 1 Bett“.
  Dazu aus den Rohdaten: nicht erkannte Zimmernummern, nicht lesbare Zeiträume und alle Status-Wörter mit Anzahl
  (nur „Belegt“ zählt als Person).
- **Robusteres Einlesen:** Zeiträume mit Gedankenstrich, „bis“, zweistelligen Jahren, Uhrzeit oder Status in derselben
  Zeile werden vereinheitlicht (alle Standorte). Bad Pyrmont: auch Zimmer wie „BP-A 103a“, „BP-A 103 R“, „BP-AB 1.03“
  und Häuser „Gebäude A“.
- **Wiederkehrende Erinnerungen** (Kalender → „Wiederkehrende Erinnerungen“): täglich, werktags, wöchentlich oder
  monatlich zu einer Uhrzeit – im Aufgaben-Center mit „Erledigt“ (für alle), in der Glocke und einmal als
  Windows-Meldung; rot, wenn ein Termin verpasst wurde. Vorlagen: FM-Liste (montags 9:00), Abreisen morgen
  vorbereiten (werktags 14:00, nur wenn jemand abreist), Hilfsmittel-Rückgaben prüfen (donnerstags 10:00). Ohne KI.

## Hilfsmittel bei Maßnahmeende zurückholen, Notfallliste als PDF (neu in 4.6)

- **Maßnahmeende aus den Cubes:** Solange eine Person in der Datumszeile eine 1 hat, läuft ihre Maßnahme. Offene
  Hilfsmittel-Ausgaben bekommen das Maßnahmeende als Rückgabe (über TN-Nummer oder eindeutigen Namen; direkt
  anschließende Folgemaßnahmen zählen mit). Ändert sich das Ende in den Cubes (Abbruch, Verlängerung), wird ein so
  eingetragenes Datum mitgezogen; ein von Hand gesetztes Datum bleibt – endet die Maßnahme früher, kommt der Hinweis
  „endet schon am …“ mit „Rückgabe auf … setzen“.
- **Meldungen:** In der Hilfsmittel-Übersicht unter „Zu tun“: „Maßnahme endet am …“ (14 Tage vorher) und „Maßnahme
  beendet – zurückholen“. Dazu je Ausgabe einmal eine Neuigkeit (Glocke) und Windows-Meldung, 7 Tage vorher und nach
  dem Ende. In der Handy-Übersicht (Excel/Google) die neue Spalte „Hinweis“.
- **Abbruch per Mail:** Wird im Posteingang eine Abbruch-Mail umgesetzt, gibt es den Schritt „Hilfsmittel
  zurückholen – Rückgabe auf … setzen“ (letzter Tag laut Mail; gilt vor den Cubes).
- **Notfallliste als PDF:** Das automatische Speichern (4.5) legt jetzt PDF-Dateien ab – unsichtbar mit Microsoft Edge
  gedruckt, sieht aus wie „Drucken → Als PDF speichern“ (je Haus eine Seite). Ohne Edge/Chrome wie bisher HTML.

## Notfallliste automatisch speichern (neu in 4.5)

- **Zimmer & Haus → Zimmerübersicht → „…“ → „Notfallliste automatisch speichern“** (auch über die Suche:
  „Brandmeldeliste“). Ordner eintragen (je Zeile einer, z. B. Laufwerk „Brandschutz“ und ein OneDrive-Ordner),
  Rhythmus (wöchentlich an einem Wochentag oder täglich), Uhrzeit, wie viele ältere Stände bleiben.
- Gespeichert wird dieselbe Liste wie beim Knopf „Notfallliste“ (mit Abwesenheiten) als
  `Notfallliste_<Standort>_<Datum>.html` – im Browser öffnen, drucken oder als PDF speichern.
- Der 5-Minuten-Takt prüft den Termin; war der PC zur Uhrzeit aus, wird beim nächsten Start nachgeholt. Ist kein
  Ordner erreichbar, wird es beim nächsten Takt erneut versucht. „Jetzt speichern“ schreibt sofort.
- Einstellung je PC und Standort. Datenschutz: ältere Stände (nur Dateien genau nach dem Namensmuster) werden gelöscht,
  Standard: die letzten 4 bleiben (0 = alle behalten).

## Etiketten ohne Platzhalter, Nachdruck, Nummern je Standort (neu in 4.4)

- Auf neuen Etiketten steht nicht mehr „Noch nicht erfasst“ (das Etikett bleibt dran, der Zustand nicht) – dafür „Bitte nicht entfernen“.
- **Nachdrucken**: einzelne Etiketten per Nummer („HM-0012, HM-0015“ oder „12, 15“) – gleiche Nummer, gleicher QR-Code; für übermalte, zerkratzte oder abgerissene Etiketten.
- **Nummernkreis je Standort**: Goslar weiter `HM-0001` …, Bad Pyrmont `HM-BP-0001` …, Weser-Ems `HM-WE-0001` … – jede Nummer ist über alle Standorte eindeutig. Hilfsmittel, Formular-Link, Antworten, Google-Tabelle und Pivot-Ordner sind ohnehin je Standort getrennt (Datenordner `Standorte/BP` bzw. `Standorte/WE`).

## Hilfsmittel neu erfassen per QR-Code, Google Formulare (neu in 4.3)

- **Neue Etiketten**: „Neue Nummern anlegen und Etiketten drucken“ legt Geräte als „Noch nicht erfasst“ an (Anzahl, Ort z. B. Lager) und druckt ihre Etiketten. Beim ersten Scannen „Erfassen“ wählen: **Was ist das?** (Auswahlliste: Stuhl Wellpoint, Interstuhl, XXL, Value, Arthrodesenstuhl, Tisch elektrisch/manuell höhenverstellbar, Stehpult, Stehhilfe, Fußstütze, Sitzball, Sonstiges), Raum („11/309“, „Lager“) und alte Inventar-Nr. INNternat trägt Art, Variante, Haus/Raum und alte Nummer ein; ist die alte Nummer schon vergeben, steht die Buchung unter „Zu prüfen“.
- **Google Formulare**: Antworten eines mit der Google-Tabelle verknüpften Formulars holt INNternat über das Apps-Script ab (`doGet` mit Schlüssel) – ohne Installation. Das Skript schreibt die Übersicht jetzt ins Blatt „Übersicht“ und verändert andere Blätter (z. B. „Formularantworten 1“) nie. **Skript aus 4.2 ersetzen und neu bereitstellen.**

## Hilfsmittel-Übersicht in einer Google-Tabelle – ohne Installation (neu in 4.2)

- Für PCs ohne Adminrechte (kein Google-Drive-Programm): In einer Google-Tabelle läuft ein kleines Apps-Script als Web-App; INNternat schickt ihm die Übersicht (nur bei Änderungen, alle paar Minuten) per HTTPS. Das Skript schreibt nur mit dem richtigen Schlüssel (von INNternat erzeugt, steht schon im kopierten Skript). Anleitung, „Skript kopieren“ (bzw. aufklappen), Web-App-URL und „Jetzt senden“ unter Hilfsmittel → Handy & Etiketten → Abschnitt 5.
- INNternat kennt nur die Web-App-URL und den Schlüssel – kein Google-Konto, kein Passwort. Namen wie bisher standardmäßig gekürzt.

## Hilfsmittel: am Handy sehen, wer welches Gerät hat (neu in 4.1)

- INNternat schreibt alle paar Minuten – nur bei Änderungen – die Datei `Hilfsmittel_Uebersicht.xlsx` in einen OneDrive-/SharePoint-Ordner (auf einem PC eingetragen): Nummer, Hilfsmittel, Variante, Haus, Raum, Zustand, bei wem, seit, zurück bis. Den Link auf die Datei schreibt man in die Beschreibung des Formulars („Wer hat welches Gerät?“) – nach dem Scannen steht er oben im Formular. Modul `hilfsmittel_uebersicht`.
- Datenschutz: standardmäßig nur „Nachname, V.“, keine TN-Nummer; volle Namen per Schalter. Der Ordner gehört nur für Mitarbeitende freigegeben.
- Einrichten unter Hilfsmittel → Handy & Etiketten → „5 · Am Handy sehen, wer welches Gerät hat“.

## Hilfsmittel: Namen mit der Teilnehmerliste abgleichen (neu in 4.0)

- **Namen abgleichen** (Hilfsmittel → Ausgaben bzw. Start → Zu tun): Offene Ausgaben mit Kurzformen aus der Inventarliste oder vom Handy („Fr. Muster“, „A. Fiktiv“, „Hr. Beispielman“) werden mit der Teilnehmerliste aus dem Pivot verglichen – alle Teilnehmenden, nicht nur das Internat. Nachname gleich (ein Tippfehler erlaubt), Vorname bzw. Anfangsbuchstabe passend, laufende/jüngste Maßnahme zuerst. Je Ausgabe: Vorschläge mit TN-Nr., Maßnahme und Laufzeit, „Mitarbeitende/r“ oder „Zurück erhalten“; „Alle eindeutigen übernehmen“ in einem Schritt. Übernommen werden voller Name, TN-Nummer und das Maßnahmeende als Rückgabe (`namen_abgleich`).
- Handy-Ausgaben mit eindeutig gefundener Person merken sich die TN-Nummer gleich mit.

## Angereist = belegt, schneller nach Zuweisungen (neu in 3.9)

- **Zimmerübersicht**: „Geplant“ hieß bisher nur „noch nicht im Gebäudeplan“ – auch lange nach der Anreise. Jetzt zählt ein Zimmer als **belegt**, sobald der Anreisetag aller geplanten Personen erreicht ist; der Tooltip nennt, wer im Gebäudeplan noch fehlt („Anreisen → Abgleich“). Gilt auch für die Liste und die Zählung. „Aktuell im Haus“: „nur geplant“ heißt jetzt „nicht im Gebäudeplan“.
- **Ladezeiten**: Teilnehmerliste, Zimmerliste, Eckdaten, Briefing, Regeln und Zuteilen nutzen den gemeinsamen Zwischenspeicher der Zuteil-Zeilen (vorher je Anreisetag neu gerechnet). Nach einer Änderung rechnet INNternat die Cockpit-Meldungen außerhalb des Cockpits erst nach dem Zeichnen im Hintergrund. Demo: Neuladen nach „Alle Vorschläge übernehmen“ 2,3 s → unter 0,5 s, Teilnehmerliste 1,0 s → unter 0,5 s.

## Inventarliste aus dem Ordner „Pivot“ – bereinigt und abgeglichen (neu in 3.8)

- Im Ordner `Pivot` (bzw. dem eingestellten Ordner) erkennt INNternat jede Excel-Datei an ihrer Art: **Inventarliste** (Spalten „Inventar-Nr.“ und „Möbel“/„Hilfsmittel“/„Gegenstand“) → Hilfsmittel; **Cubes-Pivot** („Zeilenbeschriftungen“) → Maßnahmen-Prognose und Teilnehmerliste; sonst „nicht erkannt“. Jede Datei wird gelesen, sobald sie neu ist oder sich ändert.
- **Bereinigung eingebaut** (`inventar_abgleich`): Kurznamen („el. Tisch“, „Wellpoint ohne“, „Pezzi rot 75“, „75 grün“) → einheitliche Art und Variante; „2 Stehpulte“ → 2 Stück; „… / Fußstütze grau“ → aufgeteilt; Nummern „ohne“, „%“, „a+b“; doppelte Nummern nur einmal; „HS 7“ → 7; Zustand + / - / ~ (und „def.“ in der Anmerkung); Benutzer vs. Raumzubehör. Rückfragen stehen in der Geräte-Notiz („Zu klären“).
- **Abgleich ohne Dubletten**: Wiedererkennung an der Inventarnummer, sonst an Art, Haus, Raum, Variante und laufender Nummer. Benutzer und Zustand aus der Liste werden nur übernommen, wenn sie sich in der Liste geändert haben – Buchungen per Handy oder am PC bleiben. Was nicht mehr in der Liste steht, wird gemeldet, nicht gelöscht.
- „Inventarliste einlesen“ (Geräte) gleicht genauso ab, ohne Namens-Dialog. Unter „Geräte“ steht, welche Dateien im Ordner liegen und wann sie eingelesen wurden.

## Cubes-Pivot automatisch aus dem Ordner „Pivot“ (neu in 3.7)

- Liegt im Ordner `Pivot` im Datenordner (anderer Ordner einstellbar) eine neue oder geänderte Excel-Datei, liest INNternat sie innerhalb von 5 Minuten ein – auf genau einem PC (unter der Schreibsperre vorgemerkt) – für die **Maßnahmen-Prognose** und die **Teilnehmerliste** (Hilfsmittel) aus derselben Datei. Modul `pivot_ordner`.
- Anzeige und „Jetzt aus dem Ordner einlesen“ unter *Daten & Import → Maßnahmen-Prognose* und *Hilfsmittel → Handy & Etiketten*.
- Wer den Maßnahmen-Pivot weiter hochlädt, bekommt die Teilnehmerliste gleich mit.
- Geprüft: Die neuen TN-Nummern-Zeilen im Pivot ändern an der Maßnahmen-Prognose nichts.

## Maßnahmeende aus der Datumszeile der Cubes (neu in 3.6)

- Hat der Cubes-Pivot eine Datumszeile (je Tag oder Monat eine Spalte, 1 = in der Maßnahme), sind Beginn und Ende der erste und letzte Tag mit einer 1 – je Maßnahme aus der Zeile der TN-Nummer. Reicht die 1 bis zur letzten Datumsspalte, läuft die Maßnahme noch (Ende offen).
- Spaltenköpfe: Datum, Excel-Datum, „Dez 2026“, „Dezember 2026“, „12/2026“; „Gesamtergebnis“ zählt nicht.
- Beim nächsten Einlesen bekommen offene Hilfsmittel-Ausgaben ohne Rückgabedatum das inzwischen bekannte Maßnahmeende (nur bei eindeutigem Namen).

## Teilnehmerliste direkt aus dem Cubes-Pivot (neu in 3.5)

- „Teilnehmerliste einlesen“ erkennt den Pivot aus den Cubes in kompakter Form (Spalte „Zeilenbeschriftungen“, darunter Name → Maßnahme → TN-Nr.). Die Ebene ergibt sich aus der Folge: Auf eine Maßnahme folgt immer eine Nummer.
- Der Beginn kommt aus der Kennung am Ende der Maßnahme („GS EMR ASS 261109“ = 09.11.2026, „GS CNC 2001“ = 01.2020). Ohne Ende-Datum bleibt eine Maßnahme 2½ Jahre ab Beginn gespeichert, ältere werden nicht übernommen.
- Bei mehreren Maßnahmen einer Person gilt die laufende bzw. jüngste.

## Hilfsmittel per Handy, Inventarliste mit Arbeitsplätzen, Teilnehmerliste (neu in 3.4)

- **Per Handy buchen** (Hilfsmittel → „Handy & Etiketten“): QR-Etikett am Gerät → Microsoft Forms (vorausgefüllt mit Inventarnummer und Prüfcode, „Nur Personen in meiner Organisation“) → Antwort-Excel über OneDrive → INNternat liest alle paar Minuten ein (zusammen mit den QR-Meldungen) und bucht: Ausgabe, Rückgabe, Defekt, Raumwechsel. Kein Power Automate nötig. Nicht Eindeutiges (Name unbekannt, Code passt nicht, Gerät unbekannt) steht unter „Start → Zu tun“ mit „Geklärt“. Modul `hilfsmittel_handy`.
- **Etiketten**: A4-Bogen 70 × 37 mm (3 × 8) mit QR-Code, Nummer, Art und Standort – Probe, alle, je Haus oder je Art.
- **Inventarliste einlesen** erkennt jetzt Haus, Raum, Zustand und Benutzer: Geräte bei einer Person werden als ausgegeben eingetragen (Gruppe „Kurs (Arbeitsplatz)“; „Raumausstattung“, „freier Platz“ zählen nicht als Person), „Mängel“ → defekt.
- **Teilnehmerliste** (z. B. Export aus den Cubes, `teilnehmer_kern`): Name, TN-Nr., Maßnahme, Beginn, Ende – sonst nichts. Bei einer Ausgabe per Handy wird die Person per TN-Nr. oder Name (Reihenfolge egal, ein Tippfehler ok) gefunden, Rückgabe bis Maßnahmeende; Internatsgäste aus der Anreiseliste zählen mit. Personen, deren Maßnahme über 6 Monate vorbei ist, werden nicht gespeichert.

## Schneller nach Änderungen, Prognose mit 80-%-Grenze und Pivot-Stand (neu in 3.3)

- **Planstand wird wiederverwendet**: Nach einer Änderung, die den Zimmerplan nicht betrifft (Haken im Datenabgleich, QR-Meldung, Mangel, Reinigung …), wird der Planstand nicht mehr neu gelesen und gebaut. INNternat merkt sich beim Laden, welche Dateien der Plan liest, und prüft nur deren Änderungszeit und Größe (`planstand_merken`). Demo: volles Neuladen 1,5 s → 0,1 s.
- **Zuteil-Zeilen wirklich gemerkt**: Der Zwischenspeicher aus 2.8 griff nie (Planstand ist nicht hashbar). Jetzt am Planstand gemerkt, neu gerechnet bei geänderten Mängeln, Einstellungen, „gleiche Person“ oder Allergie-Bestätigungen.
- **„Nach Planung“ einmal statt zweimal**: Die Simulation läuft einmal für 12 Wochen; die Cockpit-Meldung (5 Wochen) nimmt die ersten Wochen davon (identisches Ergebnis).
- **Datenabgleich**: Der Haken lässt die Zeile sofort verschwinden; gespeichert wird danach.
- **Belegungsprognose**: Überschrift wieder mit der 80-%-Grenze („… – mit 80 % Wahrscheinlichkeit höchstens …“), Kennzahl „mit 80 % Wahrscheinlichkeit zwischen …“. Unter dem Diagramm steht der **Pivot-Stand** (Klick → Daten einlesen); ist er älter als 2 Tage, zusätzlich orange in der Kopfzeile.

## Zimmerabnahme zur Selbstkontrolle, Prognose-Knöpfe wirken (neu in 3.2)

- **Zimmerabnahme**: Die Teilpunkte sind eine Hilfe zur Kontrolle. „Zimmer freigeben“ geht immer – sind nicht alle Punkte abgehakt, kommt erst eine Warnung mit den offenen Punkten („Trotzdem freigeben“ / „Weiter prüfen“). Festgehalten werden Zeit, Person und welche Punkte offen waren (nachvollziehbar bei Beschwerden); „Freigabe zurücknehmen“ ist möglich. Texte: „Kühlschrank … (falls vorhanden)“, „Licht und Heizung funktionieren“.
- **Belegungsprognose (Leitungsansicht)**: Die Vorjahreslinie erscheint nur noch, wenn „Vorjahr“ gewählt ist (nochmal klicken = aus). „Standorte einzeln“ zeichnet je Standort eine Linie ins Diagramm (stellt dafür auf „Gesamt“). „Mit UWT und Mietern“ und „95-%-Band“ wirken jetzt auch hier; „Reserve“ und „Berechnung“ öffnen die Details darunter.
- **„Backtest“** statt „Rückblick“ bzw. „Prognose-Genauigkeit (frühere Vorhersagen)“ – mit Erklärung im Tooltip.

## QR-Meldungen als Ticket-Arbeitsliste (neu in 3.1)

- **Priorität nach Kalendertagen seit Eingang** (einstellbar unter *Einrichten & Etiketten → 5 · Fristen*): 0–2 Tage *Normal*, ab 3 *Bald fällig*, ab 5 *Dringend*, ab 7 *Überfällig*. Notfälle („Sofort“, Heizung, Rauchmelder) schneller: dringend ab Tag 1, überfällig ab Tag 3. Erneute Meldungen zählen ab der ersten.
- **Bearbeiter**: jedes Ticket kann einem Konto oder „FM / Hausmeister“ zugewiesen werden – über *Übernehmen* in der Zeile, das ▾-Menü oder im Detailfenster. Wer übernimmt, ist zuständig. Initialen-Kreis in der Liste.
- **Status** wird abgeleitet: Neu · Zugewiesen · In Bearbeitung · Beantwortet · Erledigt · Verworfen.
- **Verlauf** (wird nur ergänzt, nie geändert) und **interne Notiz** je Ticket.
- **Liste**: Priorität · Eingang · Zimmer · Meldung · Mangelart · Bearbeiter · Offen seit (mit Zeitbalken) · Status, sortiert nach Priorität, dann Alter.
- **Filter**: Offen, Meine, Ohne Bearbeiter, Dringend, Überfällig, Abgeschlossen, Archiv; dazu Bearbeiter, Mangelart, Status und Suche.
- Systemstatus auf eine Zeile eingeklappt; Cockpit-Karte nennt überfällig/dringend/bald fällig/ohne Bearbeiter.
- Alte Meldungen bleiben gültig (neue Felder sind leer).

## QR-Meldungen mit Ampel, Prognose mit Rückblick und Takt (neu in 3.0)

- **QR-Meldungen (Tickets) mit Ampel**, solange sie nicht beantwortet sind: grün (neu), **orange ab 3 Tagen**, **rot nach
  einer Arbeitswoche** (5 Arbeitstage Mo–Fr). Spalte „Offen seit“, Filter „unbeantwortet · N rot“, rote zuerst.
- **„Als beantwortet abhaken“** im Ticket stoppt die Ampel („Doch nicht beantwortet“ nimmt es zurück). Ebenso: verworfen,
  Mangel erledigt, archiviert.
- **Erneut gemeldet:** Kommt zur selben Sache (gleiches Zimmer, gleiche Art, letzte 60 Tage) eine neue Meldung, steht
  „erneut gemeldet · zuerst Nr. X“ daran (auch wenn die frühere schon als beantwortet abgehakt war) – die Ampel zählt ab
  der ERSTEN Meldung, ist also sofort orange bzw. rot.
- **Formular (optional):** eine Frage „Haben Sie das schon einmal gemeldet?“ (Ja/Nein) – INNternat erkennt die Spalte
  („schon einmal“, „schon gemeldet“, „bereits gemeldet“, „erneut“); bei Power-Automate-Mails die Zeile „Erneut: Ja“.
  Ohne passende frühere Meldung steht dann „laut Formular schon einmal gemeldet“ als Hinweis.
- **Cockpit:** „QR-Meldungen: 2 über eine Woche unbeantwortet, 1 seit 3 Tagen offen, 5 neu“ – dringend, sobald eine rot ist.
- **Belegungsprognose (Leitungsansicht):** über dem Diagramm **„zurück: 12 Monate | 24 | 36 | alles“** und **„Monat |
  Quartal | Jahr“** (Mittelwerte; der laufende Abschnitt ohne Band). Der Ausblick folgt dem Zeitraum (12 oder 24 Monate).
  Die Zusammenfassung („Gesamt · Netto · … ändern“) steht in der Zeile der Unterseiten – eine Leiste weniger.
  „Gegenüber Vorjahr“ vergleicht den letzten abgeschlossenen Monat (der laufende enthält schon Geplantes).

## Ladezeiten, Prognose lesbarer, Checkliste sichtbar (neu in 2.9)

- **Ladezeiten** (aus der Ladezeiten-Liste eines echten PCs):
  - Seitenwechsel laden nicht mehr nach 60 Sekunden alles neu (4–5 s mit echten Daten), sondern erst nach 15 Minuten
    – Änderungen, auch von anderen PCs, erkennt der Datei-Stempel weiterhin sofort.
  - Das Vorladen der Auswertung im Hintergrund (bis 10 s) wartet, bis 20 Sekunden lang niemand geklickt hat.
  - Cockpit: Klick auf eine Meldung baut nur noch die rechte Seite neu auf (vorher die ganze Liste); „Als Nächstes“ und
    „Zur Info“ zeigen zuerst 15 Meldungen („… weitere anzeigen“), „Dringend“ immer alle.
- **Belegungsprognose (Leitungsansicht „Einfach“):**
  - Vorjahr als durchgezogene graue Linie über den ganzen Zeitraum, am Ende beschriftet „Vorjahr“ (vorher gepunktet,
    nur in der Zukunft – wirkte wie eine Hilfslinie); Tooltip mit Veränderung („Vorjahr: 219 · −0,9 (−0,4 %)“).
  - Neue Kennzahl **„Gegenüber Vorjahr“** (laufender Monat gegen denselben Monat im Vorjahr).
  - Heute-Linie gestrichelt mit **„Heute · TT.MM.JJJJ“**; „so war es / so wird es“ entfällt (überlagerte Beschriftungen).
  - Ergebnis am Ende der Prognosekurve („Nov 27: ~201 (177–225)“) statt Kasten daneben; „eng ab … (85 %)“ und
    „voll: … Plätze“ stehen an den Linien, „Eng-Zone“ nicht mehr in der Legende (jetzt 4 Einträge).
  - **„Säulen wirkt nicht“:** In der Leitungsansicht ist das Diagramm fest gestaltet – das Menü „Diagramm“ ist dort
    ausgeblendet, solange „Details anzeigen“ zu ist (dann wirkt es auf die Diagramm-Karte).
  - Doppelte „Berechnung“ in der Leiste entfällt (steht in der Registerkarte „Prognose“).
- **Checkliste nicht übersehen:** Umschalter zeigt „Checkliste · 4 offen“; bei Anreisen heute/morgen steht über der
  Zuteil-Tabelle ein Balken „Checkliste für heute: … mit offenen Punkten“ (rot, wenn ein Gästezimmer nicht abgenommen
  ist) mit „Checkliste öffnen“.

## Checkliste in „Zuteilen“, weniger Doppelrechnung (neu in 2.8)

- **Anreisen › Zuteilen** hat oben den Umschalter **„Zimmer zuteilen | Checkliste“** – dieselbe Anreise, zwei
  Arbeitsschritte. Der eigene Knopf „Checkliste“ im Menüband entfällt; „Zuteilen“ bleibt in beiden Fällen markiert.
- Die Checkliste öffnet mit **„Diese Anreise“** (der in „Zuteilen“ gewählte Tag); daneben weiter „Heute | Bis morgen |
  7 Tage“. Die Cockpit-Meldung öffnet „Bis morgen“, das Personen-Panel „7 Tage“.
- In der Zuteil-Tabelle steht hinter dem Namen eine Plakette **„3/6“** (grün = vollständig, gelb = offen, rot = Gast
  noch nicht abgenommen). Klick: die Punkte der Person – bei Gästen direkt die Zimmerabnahme.
- **Leistung:** Cockpit-Meldungen und Wochenübersicht rechnen die Zimmervorschläge eines Anreisetags nur noch einmal
  je Ladevorgang (vorher doppelt). Gemessen mit Demodaten: kein Rückschritt gegenüber 1.91, Laden etwas schneller.

## Maßnahmenprognose, Teilnehmer-Prognose ausgeblendet (neu in 2.7)

- **Steuerung › Maßnahmenprognose** (vorher „Neuanmeldungen“): Neuanmeldungen je Startwelle oder Monat mit Prognose und
  Spanne – dazu neu unten **„Wie viele brechen vorzeitig ab?“**: je Maßnahmeart geplante Dauer, Anteil der vorzeitigen
  Abgänge (mehr als 30 Tage vor dem Ende) und die Grundlage. Ohne Zuordnung der Kursfamilien fehlt die Dauer – dann
  „Arten zuordnen …“ direkt dort. Die Quoten kommen aus den Verbleibskurven (ohne die Simulation – schnell).
- **Teilnehmer-Prognose ausgeblendet:** Knopf „Teilnehmer-Prognose“ und „Details“ (Berechnung, Prüfbericht) sowie die
  Wechsel-Knöpfe „Teilnehmer je Maßnahme“ in der Belegungsprognose sind ausgeblendet; gespeicherte Ansichten fallen auf
  die Maßnahmenprognose zurück. Der Code bleibt vollständig – `menueband.TEILNEHMER_PROGNOSE = True` blendet alles
  wieder ein.
- Suche (Strg+K): „Maßnahmenprognose GS KBM“.

## Gästezimmer-Abnahme immer dringend (neu in 2.6)

- **Gäste:** Ist die Zimmerabnahme nicht vollständig, kommt eine eigene Meldung **„Gästezimmer abnehmen: 1 heute,
  2 morgen“** – immer **dringend** (rot, ganz oben im Cockpit und im Aufgaben-Center), schon am Vortag. Im Text: Name,
  Zimmer und Stand („4 von 10 geprüft“).
- **Übrige Pflichtpunkte** (Zimmer eingetragen, gereinigt, Schlüssel an der Pforte, Stammblätter …) kommen als eine
  normale Meldung (nicht rot) – am Vortag und am Anreisetag; Stammblätter stehen darin vorn.
- Zimmerabnahme: Name und Uhrzeit stehen sofort unter jedem Haken; die Meldung „Rückgängig“ nennt den Gast.

## Checkliste für Anreisen (neu in 2.5)

- **Anreisen › Checkliste:** je Anreise eine Zeile, je Pflichtpunkt eine Spalte zum Abhaken (Heute | Bis morgen |
  7 Tage, „Nur mit Offenem“). Ein Haken speichert Name und Uhrzeit; „Mehr“ zeigt auch die freiwilligen Punkte und
  „nicht nötig“. Rückgängig wie überall.
- **Punkte je Art der Anreise** (aus der Gruppe der Anreiseplanung):
  - alle: Zimmer zugeteilt und im Belegungssystem eingetragen ●, Zimmer ohne offenen Defekt ● (prüft INNternat selbst
    aus „Defekte Zimmer“), Zimmer gereinigt, Bettwäsche und Handtücher bereit ●; freiwillig: Besonderheiten geklärt
    (Allergie, Barrierefreiheit, Hilfsmittel), Begrüßungsunterlagen im Zimmer.
  - nur Goslar: Schlüssel an der Pforte hinterlegt ●.
  - UWT: **Stammblätter ausgedruckt** ●; freiwillig: Kostenübernahme bzw. Rechnungsadresse.
  - Gäste: **Zimmerabnahme durch den Internatsdienst** ● mit zehn Teilpunkten (Bett, Bad/WC, Dusche, Boden, Mülleimer,
    Kühlschrank, Fenster/Spiegel, gelüftet, keine Fundsachen, Licht/Fernbedienung/Heizung) – erledigt erst, wenn jeder
    Teilpunkt einzeln abgehakt ist; freiwillig: Anreisezeit/Schlüsselübergabe, Rechnungsdaten.
  - Reha (auch RVT/RVL), EMR/Assessment, Mieter: die Punkte für alle.
- **Erinnerung** (● = Pflicht) im Cockpit und Aufgaben-Center: am Vortag der Anreise, am Anreisetag rot – bis erledigt.
  Stammblätter und Zimmerabnahme stehen dabei immer vorn („Stammblätter für 2 UWT-Anreisen morgen noch nicht
  ausgedruckt“).
- Im Personen-Panel: „Checkliste 3/6“ mit den offenen Punkten und „Checkliste öffnen“.
- Gespeichert je Standort in `importe/modern_anreise_checkliste.json`.

## Treffsicherheit verständlich (neu in 2.4)

- **Teilnehmer-Prognose › Verlauf mit Spanne:** „Treffsicherheit im Rückblick“ heißt jetzt „Wie gut lag die Prognose
  früher?“ – mit einem Satz, was geprüft wurde, und einer Tabelle „Vorhersage | Im Schnitt daneben (Teilnehmende) |
  Im Band „sehr wahrscheinlich“ | Besser als die Faustregel?“ (z. B. „1 Monat voraus · ± 4,6 (4 %) · 10 von 17 Mal ·
  ja – Faustregel „bleibt wie heute“: ± 7,0“) statt einer langen Zeile mit Stichtagen, 80-%-Spanne und „Modell besser“.
  Darunter kurz erklärt: was das Band bedeutet und was die Faustregel ist.

## Verbleib verständlich, Suchfeld ohne Kürzel (neu in 2.3)

- **Teilnehmer-Prognose › Verlauf mit Spanne:** „Verbleib und Übergänge“ heißt jetzt „Wer bleibt bis zum Ende – und wer
  wechselt weiter?“ – als Tabelle „Maßnahme | Vor dem Ende weg | Grundlage“ in Alltagssprache („7 % gehen vorzeitig“,
  „aus 214 früheren Teilnahmen dieser Maßnahme“, „zu wenige eigene Fälle – geschätzt aus … der Gruppe Sonstige“) statt
  „Kurve: Art · 214 Fälle“. Der Vergleich mit Version 0.85 entfällt. Übergänge als ganzer Satz („30 % von 40
  Teilnehmenden wechselten danach in eine weitere Maßnahme, im Schnitt nach 2,5 Monaten – meist KBM (75 %)“).
- **Neuanmeldungen:** Das Suchfeld zeigt nur den Namen („GS KBM“) – kein Chip „GS KBM · Haupt“ mehr, der unter den
  Feldrand rutschte; der Hinweis steht im Feld, bis etwas gewählt ist. Das Kürzel „Haupt“ heißt überall „Hauptmaßnahme“.

## Maßnahmen-Seiten entschachtelt (neu in 2.2)

- **Keine zweite Ansichtswahl mehr in der Seite:** „Neuanmeldungen“, „Teilnehmer-Prognose“ und „Details“ (Berechnung,
  Prüfbericht) stehen nur noch im Menüband (Steuerung); die gewählte Ansicht steht im Seitentitel
  („Steuerung · Neuanmeldungen“).
- **Neuanmeldungen:** eine Werkzeugzeile – ein Suchfeld „Maßnahme ansehen“ (vorher zwei), je Startwelle | je Monat,
  Ein Diagramm | Je Maßnahme, Zeitraum; „Nur Hauptmaßnahmen“, „Geplante Plätze“ und „Maßnahmen aufräumen“ unter „Mehr“.
  Eine einzelne Maßnahme gewählt → sofort je Monat, 2 Jahre (wie der Schnellzugang aus 1.58).
- **Diagramm zuerst**, darunter die Jahreswerte unter „Aufs Jahr gesehen“ („Erwartet im ganzen Jahr …“, bei „je Monat“
  mit Ø je Monat); Trend als „letzte 12 Monate ggü. den 12 davor“. Die Anteile tragen „je Startwelle (Halbjahr)“ im Titel.
  Vorher standen Jahreswerte ohne Hinweis unter der Überschrift „je Monat“.
- **Teilnehmer-Prognose:** eine Zeile in Lesereihenfolge (Maßnahme → Sicht → Zahl); die Sichten heißen nach ihrem Inhalt
  „Planwerte (Tabelle)“ und „Verlauf mit Spanne“ statt „Planung | Leitung“.
- Symbole: Die frühere Kontext-Registerkarte „Maßnahmen“ (kleinere Symbole, Menüband sprang) gibt es seit 1.99 nicht mehr;
  alle Registerkarten der Steuerung haben gleich große Symbole.

## Inventarliste einlesen, einheitliche Namen (neu in 2.1)

- **Hilfsmittel › Geräte › „Inventarliste einlesen“** (Excel `.xlsx`/`.xlsm` oder `.csv`): Die Kopfzeile wird in den ersten
  15 Zeilen gesucht, Spalten werden an ihren Überschriften erkannt (Art/Gegenstand, Bezeichnung/Modell, Anzahl/Stück,
  Inventar-Nr., Lagerort/Ort, Prüfung/Wartung, Bemerkung). Summenzeilen werden übersprungen.
- Vor dem Einlesen zeigt eine Vorschau jede Schreibweise mit Stückzahl und dem **einheitlichen Namen**; Vorschläge kommen
  aus früheren Zuordnungen, bekannten Hilfsmittel-Namen und ähnlichen Schreibweisen (Dusch-Hocker, Duschhocker,
  Hocker Dusche → Duschhocker). Offene Namen stehen oben und müssen gewählt oder neu eingetippt werden.
- Die Zuordnung wird **gemerkt** und gilt auch beim Anlegen von Hand, beim Ausgeben und bei Anfragen.
- Vorhandene Inventarnummern werden aktualisiert statt doppelt angelegt; ohne Nummer entstehen `Anzahl` Geräte mit HM-Nummer.
- **„Namen vereinheitlichen“** schlägt wahrscheinlich doppelte Namen vor und führt sie zusammen (Geräte, Ausgaben,
  Reservierungen); auch von Hand umbenennbar. Ein Schritt, ein Rückgängig.

## Abgleich und Details gebündelt (neu in 2.0)

- **Anreisen › Abgleich:** ein Knopf statt zwei; er öffnet eine Auswahl mit Erklärung und offenen Fällen:
  Datenabgleich (was in RIOS einzutragen ist), **Zimmer: RIOS ↔ INNternat** (jetzt auch direkt erreichbar, vorher nur
  über das Cockpit) und Gleiche Person?.
- **Steuerung › Details:** Berechnung und Prüfbericht der Teilnehmer-Prognose unter einem Knopf (Auswahl).
- Kein Ausklapp-Pfeil: ein Klick öffnet die Auswahl; Suche (Strg+K) und Hervorhebung im Menüband kennen die Einträge.

## Menüs aufgeräumt: Werkzeuge sichtbar, Facility-Checks, Technik unter Datei (neu in 1.99)

- **Werkzeuge der Seite direkt unter dem Menüband** (Anreisetag, Filter, Datum, Zahlen, „Alle Vorschläge übernehmen“
  …) statt in einer farbigen Zusatz-Registerkarte, die leicht übersehen wurde. Gilt einmal für alle Konten; wer die
  alte Anordnung möchte: *Datei › Optionen › Werkzeuge „Im Menüband“*.
- **Facility-Checks** (Prüfgänge der Haustechnik) stehen jetzt unter *Zimmer & Haus › Schäden* (vorher Reinigung).
- **Automatisierung, Versandprotokoll, Ladezeiten** stehen unter **Datei** (vorher Verwaltung) – nur für Konten mit
  Verwaltungszugang.

## Feinschliff Gebäudereinigung, QR-Meldungen in der Übersicht, Facility-Checks (neu in 1.98)

- **Gebäudereinigung:** Gebäude und Räume in natürlicher Reihenfolge (Gebäude 2 vor Gebäude 10, E9 vor E10).
  „Neues Ticket“ und „Neue Reklamation“: erst Gebäude, dann Raum; der Standort ist vorbelegt (wer nur einen Standort hat,
  kann ihn nicht ändern). Neue Ansicht **Kostenermittlung** (je Gebäude oder Raumgruppe: Räume, Fläche, Stunden und
  Kosten je Monat, mit der Formel). **Einstellungen** stehen jetzt unter „Datei“ (wie die Optionen in Office).
- **Übersicht:** „Nachrichten“ entfällt (zeigte nur das Cockpit); dort stehen jetzt die **QR-Meldungen** (vorher unter
  Zimmer & Haus).
- **Facility-Checks:** Zeitraum, Zahlen und Drucken stehen direkt über der Liste (vorher in einer Zusatz-Registerkarte);
  neuer Zeitraum **„Nächste 3 Monate“**.

## Anreise absagen, Hilfsmittel aus dem Inventar (neu in 1.97)

- **Anreise absagen** (Anreisen → Zuteilen, Knopf über der Liste, auch unter „Mehr“): alle Personen eines Anreisetags,
  nach Gruppe/Maßnahme mit Häkchen (alle/keine), Grund freiwillig – auch **vor** dem Anreisetag. Einzelne Person:
  Person anklicken → „Abgesagt“. Die Personen verschwinden aus der Planung, Zimmerzuteilungen werden frei, Hinweis
  „Bitte auch im Belegungssystem stornieren“. Die Absage bleibt auch nach einem **neuen Einlesen der Anreiseliste**
  (gleiche Person mit neuem Anreisetag erscheint wieder). **„Abgesagte (n)“** zeigt alle Absagen; „Doch anreisen“
  holt eine Person zurück (ohne Zimmer). Rückgängig wie gewohnt; auch in der Austauschdatei.
- **Hilfsmittel in Internatszimmern:** Was in INNternat unter *Zimmer & Haus › Inventar* auf Zimmer verteilt ist und
  ein Hilfsmittel ist (neue Kategorie „Hilfsmittel“ oder ein Name wie Duschhocker, Rollator, Toilettensitzerhöhung …),
  erscheint im Programm Hilfsmittel – unter „Geräte“ mit Zimmern und unter „Start“ als Spalte „in Zimmern“. Nur
  lesen: gepflegt wird weiter im INNternat-Inventar (eine Stelle, keine doppelte Eingabe).

## Programme wie Word und Excel (neu in 1.96)

- Hilfsmittel und Gebäudereinigung wirken jetzt wie **eigene Programme**: eigener Name und eigenes Symbol in der
  Titelleiste, eigene Farbe (Hilfsmittel violett, Gebäudereinigung blau), eigener Fenstertitel. INNternat-Suche, Chat,
  Glocke und INNternat-Menüpunkte unter „Datei“ sind dort ausgeblendet; die Gebäudereinigung zeigt keinen
  Standortwechsel (sie gilt für alle Standorte). Wechsel jederzeit über **Programme**.
- Die Knöpfe einer Ansicht stehen jetzt **direkt in der Seite** (vorher in einer kleinen Zusatz-Registerkarte), z. B.
  **„Raumbuch einlesen (Kalkulationsmappe)“** unter Gebäudereinigung → Raumbuch (und auf „Start“, solange noch kein
  Raumbuch eingelesen ist).
- Hilfsmittel-Symbole ohne Personen/Rollstuhl: Koffer (Programm) und Kiste („Start“).

## Gebäudereinigung als eigenes Programm in INNternat (neu in 1.95)

Die Web-App „Reinigungsmanagement“ (Node.js/PostgreSQL, lief nur auf einem PC) ist in INNternat nachgebaut – ohne
Datenbank-Server, auf jedem PC über **Programme → Gebäudereinigung**, für alle Standorte des Kontos. Rechenregeln wie
im Original:

- **Raumbuch** aus der Kalkulationsmappe (Excel; Blätter „<Gebäude> R“ ab Zeile 5, „Raumgruppen_Bezeichnungen“ ab
  Zeile 3; „Raumliste Gesamt R“ wird ausgelassen). Gebäude → Standort über den Namensanfang (Einstellungen). Filter
  nach Gebäude, Raumgruppe, Status, Suche; je Raum Kosten je Reinigung und je Monat, Status (vorübergehend inaktiv bis
  …), **Turnus** (x-mal wöchentlich mit Wochentagen oder frei) – auch für eine ganze Raumgruppe. Ein gepflegter Turnus
  und der Status bleiben beim erneuten Einlesen erhalten.
- **Tickets** (Sonderaufträge) mit Dringlichkeit, Status, Auftragswert und Protokoll; abgeschlossene nach 30 Tagen im
  Archiv.
- **Reklamationen**: Mangel · Unterhaltsreinigung nicht erbracht (Abzug = Kosten je Reinigung × Anzahl) · Ticket nicht
  erbracht (Abzug = Ticketpreis). Frist 24/48 h → **Verwarnung** mit Nachfrist → **Malus** (Fläche ÷ LKZ ×
  Stundensatz, Basis je Reinigung/Monat/Jahr, Prozent aus den Einstellungen) – die Berechnung wird festgehalten.
  Fristen werden beim Öffnen geprüft (kein Hintergrunddienst nötig).
- **Abrechnung** je Monat und Standort: Turnus-Pauschale + erledigte Tickets mit Preis − Abzüge − Malus, mit
  Einzelpositionen.
- **Einstellungen**: Stundenverrechnungssatz, Malus-Prozente und -Basis, Standard-Frist, Nachfrist, Reinigungsfirma,
  Gebäude-Zuordnung.
- **Rechte** (Benutzer & Rechte, Gruppe „Gebäudereinigung“): Tickets/Reklamationen bearbeiten · Raumbuch, Turnus und
  Einstellungen · Kosten, Abrechnung, Malus.
- Gespeichert unternehmensweit im gemeinsamen Datenordner (`importe/gr_*.json`). Noch nicht übernommen: Anhänge,
  E-Mail/SMS-Benachrichtigungen, Reinigungsplan je Flur aus der Belegung.

## Gebäudereinigung (gesamt) über „Programme“ starten (neu in 1.94)

- Unter **Programme** steht jetzt auch **Gebäudereinigung** – das eigenständige Reinigungsprogramm für das ganze
  Unternehmen. INNternat startet es nur (die Internats-Reinigung bleibt die Registerkarte „Reinigung“).
- Der **Pfad** zur Programmdatei (.exe, .bat, .cmd oder Verknüpfung) steht nicht im Programm, sondern wird beim ersten
  Klick abgefragt bzw. unter *Programme → Programmpfade einstellen …* eingetragen: **für diesen PC** (z. B. ein Ordner
  in den eigenen Dokumenten) oder – mit Verwaltungsrecht – **für alle PCs** (Netzwerkpfad). Der Pfad des PCs hat
  Vorrang. Gestartet wird im Ordner der Datei (so findet z. B. `starten.bat` ihre Dateien).

## Internats-Reinigung wieder Registerkarte (neu in 1.93)

- Die **Reinigung des Internats** (Reinigungsliste, Reinigungsvorschau, Facility-Checks) steht wieder als
  Registerkarte im INNternat (Bereich Operativ) – wie bis 1.91. Unter „Programme“ stehen nur noch INNternat und
  Hilfsmittel. Das unternehmensweite Reinigungsprogramm ist ein eigenes Programm und nicht Teil von INNternat.

## Programme: Reinigung und Hilfsmittel eigenständig, Hilfsmittelverwaltung (neu in 1.92)

- **„Programme“ oben rechts** (neben „Chat“): INNternat, Reinigung, Hilfsmittel. Reinigung und Hilfsmittel betreffen
  mehr als das Internat und haben deshalb keine Registerkarte mehr im INNternat – das Programm öffnet sich mit eigenem
  Menüband („INNternat › Hilfsmittel“ in der Titelleiste), zurück über „Programme“ → INNternat. Wer den Bereich
  Operativ hat, sieht den Knopf. Sprünge aus dem Cockpit (z. B. „Zimmer vor dem Einzug nicht gereinigt“) öffnen das
  passende Programm.
- **Hilfsmittelverwaltung** (Registerkarte des Programms: Start, Geräte, Ausgaben, Bedarf & Reservierungen; Ausgeben,
  Neues Gerät, Reservieren):
  - Jedes Gerät einzeln mit **Inventarnummer** (HM-0001 …), Art, Bezeichnung, Lagerort, nächster Prüfung und Zustand
    (verfügbar, ausgegeben, in Aufbereitung, defekt, ausgesondert). Mehrere gleiche Geräte in einem Schritt anlegen.
  - **Ausgeben** an Internat, Pendler, Mitarbeitende oder Gäste – automatisch das freie Gerät mit der niedrigsten
    Nummer oder ein bestimmtes; **Ausgabebeleg** zum Unterschreiben drucken.
  - **Rückgabe** mit Zustand: zur Aufbereitung (Standard: reinigen/desinfizieren), sofort verfügbar oder defekt;
    Rückgabedatum ändern. Nach dem „zurück bis“ = überfällig.
  - **Start** zeigt, was zu tun ist (überfällig, Bedarf laut Anreiseliste in 7 Tagen, Reservierungen, Aufbereitung,
    Prüfungen) und was je Art verfügbar ist; **Reservierungen** für Personen auch außerhalb des Internats.
  - Geräteliste filtern (Art, Zustand, Prüfung fällig, Suche), Verlauf je Gerät, Geräteliste als CSV (für Excel).
  - Die Stückzahlen aus 1.89–1.91 werden beim ersten Öffnen in einzelne Geräte umgewandelt.

## Verwaltung für Mitarbeiter ausgeblendet, schnelleres Laden (neu in 1.91)

- **Verwaltung** sehen nur noch Administratoren und Konten mit „Daten einlesen“ oder „Einstellungen ändern“. Die
  Vorlage *Mitarbeiter/in* enthält diese beiden Rechte nicht mehr (Konten ohne eigene Häkchen folgen der Vorlage).
- **Laden:** Beim Start und bei schnellen Klicks liefen bisher zwei bis drei volle Ladevorgänge gleichzeitig und
  bremsten sich gegenseitig aus (je 8–13 s statt 2–3 s). Jetzt laufen sie nacheinander; die regelmäßige Prüfung auf
  neue Daten lädt nicht, solange schon geladen wird oder der Start noch läuft. Das Vorladen der Prognose beginnt erst
  20 s nach dem Start.

## Bereiche über Rollen & Rechte, Reiter „Belegung“ und „Steuerung“ (neu in 1.90)

- **Kein Umschalter mehr.** Welche Registerkarten jemand sieht, steht in *Verwaltung › Benutzer & Rechte*: zwei
  neue Häkchen ganz oben, **Bereich Operativ – Tagesgeschäft** und **Bereich Strategisch – Steuerung**. Vorlage
  *Mitarbeiter* = operativ, *Leitung/GF* = beides. Konten aus 1.89 werden übernommen: operativ immer, strategisch,
  wenn das Recht „Auswertung“ gesetzt war.
- **Operativ:** Übersicht, Anreisen (mit Gäste & Mieter), Zimmer & Haus (Termine: Kalender **und Feiertage**),
  Reinigung, Hilfsmittel.
- **Neuer Reiter „Belegung“ (für beide):** Belegungsplan, Gruppe blockieren, Belegung, Zimmer-Engpässe. Belegung und
  Engpässe sind auch ohne das Recht „Auswertung“ erreichbar.
- **„Auswertung“ heißt jetzt „Steuerung“ (strategisch):** Prognose, Teilnehmende je Maßnahme, Controlling (Kosten je
  Zimmer, Renovierung & Budget). Der Reiter „Planung“ entfällt.
- KI-Assistent und Verwaltung sehen beide Bereiche (wie bisher über die Einzelrechte).

## Operativ | Strategisch, Reiter Reinigung und Hilfsmittel, Kalkulation Internat/Gesamt (neu in 1.89)

- **Zwei Oberreiter** neben „Datei“: *Operativ* (Tagesgeschäft, für alle): Übersicht · Anreisen · Zimmer & Haus ·
  Reinigung · Hilfsmittel; *Strategisch* (langfristig, Recht „Auswertung“ oder „Planung“): Planung · Auswertung.
  KI-Assistent und Verwaltung in beiden. Die Wahl wird je Person gemerkt; ein Sprung (Suche, Cockpit-Karte) auf eine
  Seite des anderen Bereichs schaltet mit. Ohne Recht nur Operativ (kein Umschalter).
- **Umgeräumt:** Belegungsplan, „Gruppe blockieren“ und Kalender → *Zimmer & Haus* (Tagesgeschäft); Reinigung,
  Reinigungsvorschau, Facility-Checks → eigener Reiter *Reinigung*; *Planung* (strategisch): Feiertage, Renovierung & Budget.
- **Reiter Hilfsmittel** (`hilfsmittel_kern`): *Bedarf* – wer im Haus ist oder in 14 Tagen anreist und laut
  Anreiseliste ein Hilfsmittel braucht (Duschhocker, Rollator, Rollstuhl …), mit Zimmer und „ausgeben“; *Ausgegeben* –
  zurücknehmen, überfällig nach der Abreise, von Hand ausgeben (Name aus dem Plan); *Bestand* – Anzahl je Art, verfügbar.
- **Kalkulation Internat | Gesamt:** Kostenblöcke mit Schalter – Internat (Internatsdienst, Pforte, Haustechnik in
  Stellen × € je Stelle; Reinigung, Sachkosten im Jahr; Wäsche je Nacht) und zusätzlich in *Gesamt* (Verpflegung je
  Nacht, Sozialdienst, Verwaltung/Leitung, IT, Fahrdienst, sonstige Gemeinkosten). Erlöse je Sicht getrennt; Dateien
  bis 1.88 werden übernommen.

## Kosten je Zimmer: rechnet sofort, Möbel, Amortisation (neu in 1.88)

- **Sofort rechnen:** Erlöse, Gebäudewerte und Annahmen werden beim Tippen verrechnet (vorher erst nach „Speichern“ –
  eingetragene Erlöse blieben ohne Ergebnis). Beim Schließen wird automatisch gespeichert; „Speichern“ gibt es weiter.
- **Möbel/Ausstattung:** je Einzel-/Doppelzimmer (Richtwert 3.000 / 5.000 €) mit eigener Nutzungsdauer (8 Jahre);
  eigene Zeile „Abschreibung Möbel/Ausstattung“, Spalte je Haus; kalkulatorische Zinsen auf Gebäude + Möbel.
- **Amortisationsdauer (statisch):** (Gebäude + Möbel) ÷ (Erlöse − laufende Kosten ohne Abschreibung und Zinsen) –
  sobald jede belegende Gruppe einen Erlös hat; sonst Hinweis, nie zurückverdient bei Unterdeckung.
- **Teilnehmer-Berechnung:** Ergebnis-Schritt erklärt 𝔼 als Erwartungswert (Mittel über die R Verläufe), mit Formel.

## Kosten je Zimmer und Übernachtung (neu in 1.87)

- **Auswertung → Wirtschaftlichkeit → „Kosten je Zimmer“** (großes Fenster, Speichern braucht das Recht „Planung“).
- **Gebäude** je Haus aus den Stammdaten (Einzel-/Doppelzimmer, Betten), Fläche geschätzt (m² BGF je Zimmer inkl.
  Anteil Flure/Technik/Gemeinschaft). **Kalkulatorisch:** Wiederbeschaffungswert = BGF × Baukosten heute × (1 +
  Baunebenkosten), Abschreibung = Wiederbeschaffungswert ÷ Nutzungsdauer, kalkulatorische Zinsen auf das halbe Kapital.
  **Bilanziell:** AHK ÷ Nutzungsdauer (2 %) aus der Anlagenbuchhaltung je Haus (AHK, Baujahr) – voll abgeschriebene
  Häuser 0 €; ohne Eintrag bleibt die bilanzielle Sicht leer.
- **Laufende Kosten:** Instandhaltung (% vom Wiederbeschaffungswert), Betriebskosten je m², Personal, Gemeinkosten-
  Zuschlag, variable Kosten je belegter Nacht.
- **Auslastung** aus der Belegung der letzten 12 Monate (Pivot, netto) oder fest. Ergebnis: Kosten je Zimmer und Jahr,
  je belegter Nacht; je Gruppe Erlös je Nacht (z. B. UWT), Ergebnis je Nacht und Jahr, Deckungsbeitrag, Break-even-
  Auslastung. Formeln in LaTeX mit Legende. Richtwerte (BKI Wohnheime/Internate, Baupreisindex) sind als Schätzung
  gekennzeichnet und änderbar; gespeichert je Standort (`importe/modern_zimmerkosten.json`).
- Formeln: Sternchen (u*, m*) wird jetzt als Stern gesetzt, nicht als Malpunkt.

## QR-Meldungen mit laufender Nummer und Rückmeldung an die Meldenden (neu in 1.86)

- **Laufende Nummer:** Jede Meldung bekommt beim Einlesen eine feste Nummer (Nr. 1, 2, 3 … je Standort); ältere werden
  in Eingangsreihenfolge nachnummeriert. Steht in Liste, Detail, Mangel-Notiz und FM-Mail.
- **Stand:** eingegangen · in Bearbeitung (Mangel offen) · erledigt (Mangel behoben) · geprüft – kein Auftrag.
- **Rückmeldung**, drei Wege ohne eigenen Server:
  1. *E-Mail, freiwillig*: neue Forms-Frage „Rückmeldung an (E-Mail, freiwillig)“ (Power Automate: Zeile `Kontakt:`).
     Im Detail „Rückmeldung senden“ → fertige Outlook-Mail mit Nummer, Zimmer, Stand (ohne Namen); danach vermerkt,
     die Liste zeigt „✉ Rückmeldung offen“, sobald sich der Stand ändert.
  2. *Aushang „Stand der Meldungen“* (A4, Pforte/Flur): Nr., Eingang, Zimmer, Kategorie, Stand – ohne Freitext.
  3. *Rückmeldezettel* (A6) für erledigte Meldungen – die Haustechnik legt ihn ins Zimmer.
- **Seitenfenster:** lange Inhalte scrollen, statt Textzeilen zusammenzudrücken (betraf alle Panels).

## Abwesenheit: Name aus dem Plan wählen, keine Doppelbelegung durch Neuanlegen (neu in 1.85)

- **Abwesenheit und Schlüssel:** Das Namensfeld sucht beim Tippen unter allen, die heute oder in den nächsten 60 Tagen
  im Haus wohnen (`haus_kern.bewohner_auswahl`, je Person und Zimmer einmal, mit Zeitraum); die Auswahl setzt das
  Zimmer mit. Ein freier Name bleibt möglich – eine Abwesenheit legt nie eine Person oder Belegung an.
- **Zimmerkarte:** Knopf „Abwesend …“ an jeder Person (Name und Zimmer vorausgefüllt).
- **Person hinzufügen:** Steht jemand mit gleichem oder ähnlichem Namen im Zeitraum schon im Plan
  (`anreisen_kern.schon_im_plan`), erscheint ein Hinweis mit Zimmer und Zeitraum und dem Sprung zur Zimmerkarte; erst ein
  zweites „Hinzufügen“ legt bewusst eine andere Person an. Prüfen und Speichern unter der Schreibsperre.

## Anschließende RIOS-Buchungen = ein Aufenthalt (neu in 1.84)

- RIOS teilt einen Aufenthalt manchmal in mehrere Buchungen (vor/nach Praktikum, Verlängerung, Maßnahmewechsel). Die
  Person ist nicht mehrfach angelegt und zählt je Tag einmal – aber an jeder Nahtstelle sah das Programm eine Abreise
  und eine neue Anreise (Abreiseliste, Reinigung, Schlüssel, „kommt“ in der Zimmerkarte).
- `aufenthalt_zusammen`: gleiche Person, gleiches Zimmer, gleiche Art, nächste Buchung beginnt spätestens am Folgetag
  → ein Aufenthalt vom ersten Beginn bis zum letzten Ende. Die Zimmerkarte zeigt „ein Aufenthalt aus 3 Buchungen (…)“.
  Größere Lücken (Praktikum außer Haus) bleiben getrennt und werden wie bisher gehalten (`zimmer_halten`).
- Nur beim Laden – RIOS-Daten und Planung bleiben unverändert (beim nächsten Import wieder genauso zusammengelegt).

## RIOS-Abgleich: Person in RIOS in anderem Zimmer als in INNternat (neu in 1.83)

- **Ursache der unbemerkten Unterschiede:** Das Hauptprogramm entscheidet bei einem Widerspruch still. Wer in INNternat
  als eingezogen markiert ist, behält sein Zimmer, sobald der Zeitstempel (mit Uhrzeit) „neuer“ ist als das Datum des
  Gebäudeplans – am selben Tag also immer; die RIOS-Buchung wird ausgeblendet. Ebenso nach „Planung stimmt“ und bei
  leicht anderer Schreibweise des Namens (Person steht dann doppelt). Das Hauptprogramm bleibt unverändert.
- **`rios_abgleich_kern`:** vergleicht jede Person, die laut RIOS heute oder später im Haus ist, mit dem Zimmer, das
  INNternat zeigt – Namen mit Toleranz (Umlaute, zweiter Vorname, Tippfehler), Namensvettern ausgeschlossen. Gründe:
  eingezogen markiert, „Planung stimmt“, Umzug in INNternat, ähnlicher Name, RIOS gilt still.
- **Anzeige:** Cockpit-Karte „n Personen in RIOS in anderem Zimmer als in INNternat“ (dringend); beim Prüfen eines
  neuen Gebäudeplans oben ein roter Kasten; nach dem Übernehmen öffnet sich der Abgleich sofort.
- **Klären je Person:** „RIOS stimmt“ (Planung auf das RIOS-Zimmer, Rückgängig möglich), „INNternat stimmt“ (Vermerk
  „in RIOS ändern“, Liste zum Kopieren; verschwindet, sobald RIOS das Zimmer zeigt), „Andere Person“ bei ähnlichem Namen.
- **Vorbeugen:** Zimmerwechsel bei eingezogenen Personen und Umzüge erinnern beim Speichern „bitte auch in RIOS ändern“.

## Formeln in LaTeX, Berechnung der Teilnehmer-Prognose, wiederkehrende Anreisen, Hauswahl (neu in 1.82)

- **Berechnung mathematisch:** Jeder Rechenschritt (Belegungs- und Teilnehmer-Prognose) zeigt die Formel in LaTeX
  gesetzt – angezeigt als MathML durch einen eigenen kleinen Übersetzer (`formel_kern`, rein Python, offline, keine
  Bibliothek). Darunter dieselbe Formel mit den Zahlen des Monats und eine **Legende der Zeichen** (α, β, γ, φ, σ, Ŝ(t),
  λ, 𝔼 …). Nichts mehr „Für Fachleute“ zum Aufklappen; der **Backtest** steht offen darunter.
- **Teilnehmer-Prognose → Berechnung:** neue Ansicht wie bei der Belegungsprognose – Monat wählen, Maßnahme im
  Menüband, sieben Schritte (Bestand mit Kaplan-Meier-Verbleibskurve, Anmeldungen, Übergänge, Zugänge Poisson ×
  Jahresfaktor, Simulation, Ergebnis), Backtest mit MAE/WAPE/Treffern.
- **Weniger verschachtelt:** Auswertung zeigt „Neuanmeldungen“, „Teilnehmer-Prognose“, „Berechnung“, „Prüfbericht“
  direkt (vorher: Maßnahmen → Registerkarte → Ansicht).
- **Teilnehmer-Prognose reagiert sofort:** „Lädt …“ beim Wechsel, Ergebnis der Simulation wird zwischengespeichert
  (rechnet nur neu, wenn sich Pivot, Szenarien, Anmeldedauern oder der Tag ändern).
- **Wiederkehrende Anreise (Serie):** Anreisen → „Wiederkehrende Anreise“ – Bezeichnung, Maßnahme, erste Anreise,
  Abstand (jede Woche, 2/3/4 Wochen, monatlich), Ende per Anzahl oder Datum, Aufenthalt in Tagen, Personen als Anzahl
  („Kurs, Platz 1 …“) oder mit Namen. Vorschau, keine Doppelten, künftige Termine einer Serie wieder entfernbar
  (Rückgängig möglich).
- **Zimmerübersicht:** Haus (mit „Alle Häuser“) und Stichtag (‹ ›, Heute, Kalender, in 1/2/4 Wochen) wie im Belegungsplan –
  auch in der Zimmerliste/Karten.
- **Anleitung QR:** erklärt, wie der Prüfcode ins Etikett kommt, und dass man die Platzhalter nicht in der
  Bearbeitungsansicht, sondern über „Vorausgefüllte URL abrufen“ einträgt; Code-Frage nicht „Erforderlich“.

## Mängel-Formular mit Kategorie und Dringlichkeit, Checkliste speichern, Teilnehmer-Akte (neu in 1.81)

- **Mängel-Formular (QR):** zwei neue Fragen – „Was ist betroffen?“ (11 Kategorien, z. B. Heizung, Wasser/Sanitär,
  Strom/Licht, Fenster/Tür, Rauchmelder) und „Wie dringend?“ (sofort / bald / kann warten). Das Programm liest beide
  aus Excel, Power-Automate-Mail und OneDrive-Textdatei (`Art:` und `Dringlichkeit:`). „sofort“ und Rauchmelder gelten
  immer als dringend, „bald“/„kann warten“ nie; ohne Angabe wie bisher nach Mangelart. Die Liste zeigt die Dringlichkeit
  als farbige Pille, dringende Meldungen stehen oben. Anleitung: `ANLEITUNG_QR_POWER_AUTOMATE.md`.
- **Vertragsunterlagen-Checkliste:** jedes Häkchen wird sofort gespeichert („… – gespeichert“), „Speichern und
  schließen“ jederzeit, „nicht nötig“ je Punkt. Übergabeprotokoll Einzug/Auszug sind optional und zählen nicht als
  offen (kein Cockpit-Hinweis).
- **Teilnehmer-Akte:** Knopf „Akte“ an jeder Person in der Zimmerkarte und im Personen-Panel der Anreisen. Dateien
  liegen im Datenordner unter `Teilnehmer-Akten\TN<TN-ID>_<Nachname>` (ohne TN-ID feste Kurzkennung), gleiche Namen
  bekommen „ (2)“, Entfernen verschiebt in den Papierkorb der Akte. Gleiches Panel wie die Mieter-Akte; eigenes Recht
  „Teilnehmer-Akte“ (in den Vorlagen Mitarbeiter/in, Leitung, Empfang). Bitte keine Gesundheitsdaten ablegen.

## Zimmer-Aushang mit Internatsordnung, Flur-Aushang mit beiden Ordnungen (neu in 1.80)

- **Zimmer-Aushang** (QR-Codes → 4): je Zimmer ein halbes A4-Blatt mit zwei QR-Codes – „Etwas kaputt?“ (Mängel melden,
  mit Zimmer und Prüfcode) und die **Internatsordnung** –, dazu Zimmernummer, Träger-Logo und Pforten-Nummer. Mit zwei
  Codes stehen sie größer und mit mehr Luft (60 mm statt 48 mm).
- Was zusätzlich aufs Zimmerblatt kommt, ist wählbar („Auf dem Zimmer-Aushang zusätzlich zu „Etwas kaputt?““):
  Standard nur Internatsordnung; Hausordnung zuschaltbar (dann drei Codes); ohne Auswahl nur „Etwas kaputt?“ (70 mm).
- **Flur-Aushang** („Aushang Flur“): A4 mit Hausordnung und Internatsordnung nebeneinander – wie bisher.

## Zimmerübersicht zeigt immer klar, welcher Tag (neu in 1.79)

- **Gemeldet:** Ein Zimmer mit Bewohner (laut Gebäudeplan, Zeitraum läuft) erschien in der Übersicht grün/frei. Ursache:
  Die Übersicht zeigt einen wählbaren Tag. „Lage am …“ in Zuteilen öffnet sie für den Anreisetag; dieser Tag blieb danach
  stehen – auch beim späteren Öffnen über das Menüband – und ebenso, wenn INNternat über Mitternacht offen blieb. Das
  Zimmerfenster zeigt dagegen immer „ab heute“. Bei einer späteren Anreise ist das Zimmer an jenem Tag tatsächlich frei.
- **Jetzt:** Öffnen der Zimmer von einer anderen Seite aus zeigt wieder heute; über Mitternacht wandert der Tag mit.
  Zeigt Übersicht, Liste oder Karten einen anderen Tag, steht oben ein deutlicher Hinweis („Zimmer am Do 03.12.2026 –
  nicht heute (in 3 Tagen) …“) mit „Heute zeigen“; das Zimmerfenster weist ebenfalls darauf hin.

## Prüflauf: Fehler und Tempo (neu in 1.78)

- **Start brach ab, wenn die Seite gerade neu lud** (z. B. direkt nach dem Standortwechsel): Seit 1.75 wurde die eigene
  Startansicht mit einer Wartepause gelesen – lud die Seite in diesem Moment neu, kam eine Fehlerseite. Jetzt ohne Pause.
- **Rechte:** Der Hauptknopf einer Cockpit-Karte galt immer als „Zimmer zuteilen“ – z. B. „Reinigung erledigt“ ging
  für Haustechnik nicht. Jetzt gilt das Recht der Karte (Reinigung → Reinigung, Termin → für alle). Termine und
  Wiedervorlagen abhaken darf jeder (vorher an „Inventar“ gebunden).
- **Tempo** mit einer großen erfundenen Demo gemessen (318 Zimmer, 2 185 Belegungen, 180 Anreisen – deutlich mehr als im
  Echtbetrieb): alle 41 Knöpfe des Menübands öffnen in höchstens rund 2,5 s, die meisten in rund 1 s. Größter Posten
  beim Neuladen ist die Vorschau „nach Planung“ im Cockpit (rund 1 s bei dieser Datenmenge) – sie wird bewusst nicht
  zwischengespeichert, weil sie von vielen Regeln abhängt und ein veralteter Wert schlimmer wäre.
- Kein Fehler im Protokoll bei Kontingent, Kurs-Abwesenheit, Briefing mit Eckdaten und Berechnung mit echten Belegungen.

## Erinnerung per Outlook mit Eckdaten der Anreisen (neu in 1.77)

- **Tagesbriefing mit „Eckdaten“** (Einstellungen → Allgemein → Tagesbriefing per Outlook, Schalter „Eckdaten mit
  Namen + PDF“, Standard an): Die Mail bzw. der Outlook-Termin enthält zusätzlich die Anreisen von heute und morgen –
  je Tag Anzahl, Zahl je Maßnahme und je Person Name, Maßnahme, Zimmer, „bezugsfertig“ oder was noch fehlt (kein
  Zimmer, Reinigung offen, Konflikt) und was vorzubereiten ist (Hilfsmittel, Begleitung, Mängel) –, dazu die offenen
  Reinigungen (dringendste zuerst, „danach“ = wer einzieht).
- **Als PDF im Anhang** zum Ausdrucken („Anreisen und Reinigung“, A4, Spalte „erledigt“ zum Abhaken). Ohne Edge auf dem
  PC hängt die gleiche Seite als HTML an. Anhänge liegen im lokalen Ordner dieses PCs (`briefing`), ältere als 7 Tage
  werden gelöscht. „Anhang ansehen“ zeigt das Blatt vorab. Betreff zusätzlich: „· 4 Anreisen heute“.
- Die Mail geht wie bisher nur an das eigene Postfach. Wer keine Namen in der Mail möchte, schaltet „Eckdaten“ aus
  (dann wie bis 1.76: nur Anzahlen, kein Anhang).

## Berechnung verständlich für alle (neu in 1.76)

- **Prognose → Berechnung** ist jetzt für Laien geschrieben: oben „Kurz gesagt“ – ein Satz mit dem Ergebnis des
  gewählten Monats („Erwartet werden rund 56 belegte Plätze. Sehr wahrscheinlich (8 von 10 Fällen) …“).
- Darunter die Schritte nummeriert, jeweils mit einer Überschrift in Alltagssprache („Woher kommen die Zahlen?“,
  „Welcher Rechenweg passt am besten?“, „Typischer Verlauf im Jahr“, „Was schon gebucht ist“, „Wie sicher ist das?“)
  und einer Erklärung mit den echten Zahlen des Monats – ohne Fachbegriffe.
- Formel und Rechnung stehen bei jedem Schritt unter „Für Fachleute“ zum Aufklappen – neu gesetzt als Gleichungen
  (Mathematik-Schrift, Rechenzeichen mit Abstand, Hochzahlen, eine Gleichung je Zeile, Ergebnis hervorgehoben) statt
  im grauen Code-Kasten.
- „Begriffe kurz erklärt“: Vorhersage, 8 von 10 / 19 von 20 Fällen, Rückwärtstest, Saison, Trend, gebuchter Bestand.
- Modellvergleich und Rückblick stehen aufklappbar am Ende.

## Berechnung, Rechte je Benutzer, Gruppe blockieren, Feiertage (neu in 1.75)

- **Prognose → „Berechnung“:** eigene Ansicht neben „Trend & Prognose / Reserve / Vorjahr“ (Menüband, ohne Menüband
  als Knopf oben). Monat wählen – darunter jeder Rechenschritt mit Formel, eingesetzten Zahlen und Ergebnis
  (Datenbasis, Rückwärtstest aller Modelle, Saison bzw. Holt-Winters-Parameter, gebuchter Bestand, Unsicherheitsband,
  bei „Gesamt“ die Korrelation der Standorte), dazu Modellwahl und Backtest. „Zum Diagramm“ führt zurück.
- **Rechte je Benutzer** (Verwaltung → Benutzer & Rechte → Benutzer anklicken): Häkchen je Recht – Zimmer zuteilen,
  An-/Abreisen, Gruppen blockieren, Aktuell im Haus, Mietverträge, Mieter-Akte, Reinigung, Mängel/FM/QR,
  Inventar, Nachrichten, Auswertung & Prognose sehen, Planung (Maßnahmen, Renovierung), Daten einlesen,
  Einstellungen. Vorlagen belegen vor: Mitarbeiter/in (alles außer Verwaltung – wie bisher), Leitung, Empfang/Pforte,
  Haustechnik, Nur lesen; danach jedes Häkchen einzeln änderbar. Geprüft wird beim Speichern (Hinweis „Dafür fehlt
  Ihnen das Recht …“); ohne „Auswertung sehen“ sind Auswertung und Prognose ausgeblendet. Bestehende Konten behalten
  ihre Rechte; Administratoren dürfen alles; ohne Benutzerkonten bleibt alles erlaubt.
- **Gruppe blockieren** (Planung → „Gruppe blockieren“): Zimmer für einen Kurs reservieren, auch ohne Namen –
  Bezeichnung, Zeitraum, Zimmer (oder „Anzahl freie Zimmer automatisch wählen“, je Haus). Die Betten zählen überall
  als belegt und werden nicht anderweitig vorgeschlagen; stehen später Namen im Zimmer (Gebäudeplan aus RIOS oder
  Zuteilung), gibt das Kontingent diese Betten von selbst frei. Einzelne Zimmer freigeben oder auflösen. Nicht auf der
  Notfallliste, keine Abreise am Ende. Gespeichert je Standort (`importe/modern_kontingente.json`).
- **Abwesenheit für einen ganzen Kurs** (Übersicht → „Kurs abwesend“ oder Abwesenheiten → „Für ganzen Kurs …“): Kurs
  wählen, Zeitraum, Grund (neu: Ferien / unterrichtsfrei) – alle angehakt, einzelne abwählbar, ein „Rückgängig“.
  „Kursliste drucken“: Name, Zimmer, Spalte zum Unterschreiben. Das Abreisedatum wird bewusst nicht geändert (kommt aus
  RIOS).
- **Feiertage & Schließzeiten** (Planung → „Feiertage“, im Kalender „Feiertage & Schließzeiten“): Feiertage werden
  berechnet (Standard Niedersachsen, Bundesland je Standort wählbar); eigene Schließzeiten (z. B. Weihnachtsschließung).
  Der Kalender zeigt sie (Liste und Monat); das Cockpit meldet zwei Wochen vorher An- und Abreisen an diesen Tagen.
- **Ampel-Grenzen einstellbar** (Einstellungen → Allgemein): „wird knapp“ ab … % (Standard 70), „kaum Reserve“ ab … %
  (Standard 85) – wirkt in Prognose, Auswertung und Engpässen.
- **Eigene Startansicht** (Konto): Cockpit, Zuteilen, Zimmerübersicht, Reinigung, Mieter, Kalender oder
  Belegungsprognose – je Person (mit Konto) bzw. je PC.
- Neue Symbole im Stil der vorhandenen (farbig und als Kontur): Berechnung, Gruppe blockieren, Feiertage, Kurs abwesend.
- Kaution: bewusst noch nicht umgesetzt.

## Checkliste je Mietvertrag, Zimmer bei Praktikum gehalten, Pforten-Nummer auf QR (neu in 1.74)

- **Checkliste je Mietvertrag** (Mieter → Optionen → „Checkliste“ oder Klick auf „Checkliste 2/9“ in der Liste):
  zum Einzug – Mietvertrag unterschrieben zurück, SEPA-Mandat unterschrieben, Wohnungsgeberbestätigung ausgehändigt,
  Hausordnung ausgehändigt, Übergabeprotokoll Einzug, Schlüssel übergeben (+ Mietsicherheit eingegangen, wenn
  vereinbart); zum Auszug, sobald gekündigt oder das Ende in 30 Tagen ist – Übergabeprotokoll Auszug, Schlüssel zurück
  (+ Mietsicherheit abgerechnet). Eigene Punkte je Vertrag. Je Haken: wann und von wem. Cockpit-Karte, wenn zwei
  Wochen nach Einzug noch etwas offen ist. Gespeichert je Standort (`importe/modern_mieter_checkliste.json`).
- **Zimmer bei Unterbrechung gehalten:** Hat dieselbe Person im selben Zimmer zwei Aufenthalte mit einer Lücke (z. B.
  Praktikum), war das Zimmer in der Lücke „frei“ und wäre neu vergeben worden. Jetzt ist ein Bett in der Lücke belegt
  (Grund „gehalten“) – im Doppelzimmer nur ihres. Auf der Notfallliste/„Aktuell im Haus“ steht die Person als abwesend,
  das Ende der Lücke ist keine Abreise. Wurde das Zimmer in der Lücke schon an jemand anderen vergeben, zeigt das
  Programm das jetzt als Konflikt. Einstellung „Zimmer bei Unterbrechung halten – bis … Monate“ (Standard 9, 0 = aus).
- **„Maßnahme ansehen“ entfernt:** öffnete dieselbe Seite wie „Maßnahmen“; das Suchfeld steht oben auf der Seite.
- **Pforten-Nummer auf QR-Etiketten und Aushängen:** QR-Codes → 3 · „Telefon Pforte (immer erreichbar)“ einmal je
  Standort eintragen. Sie steht dann auf jedem Etikett („Dringend? Pforte – immer erreichbar: …“), auf dem
  Zimmer-Aushang und auf dem Flur-Aushang. Leer = keine Zeile. Gespeichert mit dem Formular-Link des Standorts.
- Einstellungen: ein gespeicherter Wert 0 wurde beim Anzeigen durch den Standard ersetzt – behoben.

## Reinigung ohne Doppelte, schnelles Abhaken, Suche ohne doppelte Personen (neu in 1.73)

- **Reinigungsliste:** Zimmer standen doppelt da – eine alte „Vorbereiten“-Zeile mit „nicht abgehakt (Anreise
  vorbei)“ neben der nächsten Auszugsreinigung. Ist die Anreise schon vorbei (die Person wohnt im Zimmer), ist diese
  Zeile überholt und erscheint nicht mehr.
- **Abhaken schnell:** Ein Haken lud bisher den Zimmerplan neu, speicherte und lud dann das ganze Programm neu
  (Cockpit, Zähler, Historie – über das Netz). Jetzt: Reinigung im schon geladenen Stand finden, nur den Haken
  speichern, nur die Liste neu aufbauen (Demo: rund 0,3 s). „Rückgängig“ wie bisher; die übrigen Seiten holen den
  neuen Stand beim nächsten vollen Laden.
- **Suche:** Eine Person erschien zweimal – einmal mit Zimmer, einmal „noch kein Zimmer · abgereist“ (zweiter,
  älterer Listeneintrag). Ein Eintrag ohne Zimmer entfällt jetzt, wenn dieselbe Person einen Aufenthalt mit Zimmer hat
  und der Eintrag vorbei ist oder sich damit überschneidet. Ein späterer, eigener Aufenthalt ohne Zimmer bleibt.
- **Mietverträge – abhaken, was dazu soll:** „Unterlagen neu erstellen“ fragt jetzt wie „Neuer Mieter“, welche
  Vordrucke dazukommen (Mietvertrag immer); im Formular steht die Auswahl als eigener Abschnitt.

## Schneller laden, Ladezeiten messen, Mieter-Akte (neu in 1.72)

- **„Gleiche Person?“ war die Bremse:** Die Prüfung (1.67) verglich bei jedem Aufbau alle Gebäudeplan-Einträge mit
  allen Anreisen – im Cockpit und zusätzlich für jede Anreise im Zuteilen. Jetzt je Datenstand nur einmal, erst der
  Zeitraum (billig), dann der Name; Namensteile werden nur einmal zerlegt. Gemessen (Demo, ~400 Gebäudeplan-Einträge):
  Cockpit + Zähler 1,6 s → 0,1 s; volles Laden 0,8 s → 0,25 s. Mit großen echten Daten war der Unterschied ein
  Vielfaches.
- **Pivot nur einmal einlesen:** Das Einlesen der Pivot-Datei samt Prognose (beim ersten Öffnen von Auswertung,
  Prognose, Diagrammen) lief nach jedem Programmstart erneut über das Netz. Das Ergebnis liegt jetzt lokal
  (`%LOCALAPPDATA%\INNternat\zwischenspeicher`) und gilt, bis sich Pivot, Listen, Kapazitäten oder die Version ändern.
  Außerdem wird es gleich nach dem Start im Hintergrund vorgeladen – der erste Klick wartet nicht.
- **Ladezeiten (Verwaltung → Programm):** misst auf jedem PC, welche Seite wie lange braucht (Daten laden,
  Seitendaten, Aufbau, Pivot). Die langsamsten Schritte stehen dort; „Kopieren“ gibt einen Text mit nur Seitennamen
  und Sekunden zum Weitergeben. Zusätzlich in `%LOCALAPPDATA%\INNternat\ladezeiten.log`.
- **Mieter-Akte:** je Mietvertrag ein Ordner `Mieter-Akten\MV<Nr>_<Nachname>` im Datenordner (über die Nummer
  gefunden, auch nach Namensänderung). Mieter → Optionen → „Mieter-Akte (Unterlagen)“: Dateien ablegen (mehrere auf
  einmal, bis 50 MB, keine Programmdateien), öffnen, Ordner öffnen, entfernen (in den Papierkorb der Akte, nichts wird
  endgültig gelöscht). Erstellte Mietunterlagen, „Unterlagen neu erstellen“ und Nebenabreden legt das Programm selbst
  ab. Bewusst nur Mietunterlagen; wer welche Akte sehen darf, regeln die Ordnerrechte im Netzwerk.
- Ablegen und Entfernen stehen im Änderungsverlauf.

## Vertragsnummer folgt dem Jahr des Mietbeginns (neu in 1.71)

- **Fehler behoben:** Beim Ändern des Mietbeginns wurden Vertragsnummer und Zimmerauswahl nicht neu berechnet (die
  Aufrufe wurden gar nicht ausgeführt). Ein Vertrag, der 2027 beginnt, zeigte deshalb weiter „26-…“. Jetzt springt die
  Nummer mit dem Mietbeginn auf das richtige Jahr (z. B. „27-001“), und auch die Zimmerliste passt sich an. Fest
  vergeben wird die Nummer wie seit 1.69 beim Erstellen – nach dem Jahr des Mietbeginns.
- Derselbe Fehler steckte im Zusatzknopf mancher Meldungen (z. B. „Chat öffnen“) – behoben.

## Gleiche Person? nur bei wirklich ähnlichen Namen (neu in 1.70)

- Bisher reichte die Hälfte der Namensteile – ein gleicher Vorname genügte für eine Rückfrage (zig Fälle).
- Jetzt muss **jeder** Teil des kürzeren Namens (Nachname **und** Vorname) zu mindestens **75 %** mit einem Teil des
  anderen übereinstimmen (Buchstabenvergleich; Umlaute, Groß-/Kleinschreibung und ein zusätzlicher zweiter Vorname
  egal). Gefragt wird also bei „Schmidt/Schmitt“, „Meyer/Meier“, „Erika/Erica“ – nicht mehr bei „Meyer, Anna“ ↔
  „Meyer, Paul“ oder nur gleichem Vornamen. Ein einzelner Namensteil reicht nie. Der Zeitraum muss weiterhin passen
  (höchstens 14 Tage auseinander).

## Mietverträge: Nummer automatisch, Anschrift, Vordrucke auswählen (neu in 1.69)

- **Vertragsnummer automatisch:** Das Feld zeigt die nächste Nummer nur an (schreibgeschützt); fest vergeben wird sie
  beim Erstellen – unter der Schreibsperre, sodass zwei PCs nie dieselbe Nummer bekommen. Berücksichtigt werden wie
  bisher die Verträge im Programm, die Dateien im Ablageordner und im Ordner mit bisherigen Verträgen sowie die zuletzt
  von Hand festgelegte Nummer. Für Ausnahmen gibt es „Nummer von Hand vergeben“ (die Prüfung auf Doppelte bleibt).
- **Anschrift vor Einzug:** neues Feld im Formular; steht im Vertrag über die Platzhalter `{name_anschrift}`
  („Vorname Nachname, Anschrift“) bzw. `{anschrift}`. Je Vertrag gemerkt (`importe/modern_mieter_anschrift.json`) –
  „Unterlagen neu erstellen“ nimmt sie wieder.
- **Vordrucke auswählbar:** Häkchen für Wohnungsgeberbestätigung, SEPA-Lastschriftmandat und
  Mietschuldenfreiheitsbescheinigung (nur die vorhandenen). Standard: Wohnungsgeber + SEPA; die letzte Auswahl wird
  gemerkt.

## Vorlagen für Mietverträge einrichten (neu in 1.68)

- **Problem:** Der Ordner `Vorlagen\Mieter` mit dem Vertragstext war nie im Programm enthalten (echte Vertragstexte
  gehören nicht ins Update-Paket) und lag auch nicht im Datenordner. „Neuer Mieter“ brach deshalb mit „Vorlage fehlt“
  ab – für alle Rollen, erst beim Speichern und auch dann, wenn nur ein PDF-Vordruck fehlte.
- **Mieter → Vorlagen:** zeigt jede Vorlage mit Status (vorhanden / fehlt) und den Zielordner; **Hochladen** bzw.
  **Ersetzen** je Datei (eine vorhandene Fassung bleibt als Kopie `….bis-<Zeit>` daneben). Gespeichert wird im
  gemeinsamen Datenordner (`Daten\Vorlagen\Mieter`) – bleibt bei Updates und gilt für alle Standorte; ein Standort mit
  eigenen Vorlagen nimmt seine eigenen. Bei eingerichteten Benutzerkonten darf das ein Administrator.
- **Muster-Vertragstext anlegen:** ein neutraler, deutlich als MUSTER markierter Text mit allen Platzhaltern und der
  Schreibweise (Kommentarzeilen am Anfang) – zum Ersetzen durch den eigenen, geprüften Wortlaut. Solange er genutzt
  wird, sagen Mieter-Seite und Meldung das.
- **Pflicht ist nur der Vertragstext:** Wohnungsgeberbestätigung, SEPA-Mandat, Mietschuldenfreiheit und Logo werden
  angehängt, wenn sie da sind; fehlen sie, nennt die Meldung sie, der Vertrag entsteht trotzdem.
- **Gleich sichtbar:** Fehlt der Vertragstext, steht ein Hinweis mit „Vorlagen einrichten“ oben auf der Mieter-Seite und
  im Formular „Neuer Mieter“ – nicht erst beim Speichern.

## Gleiche Person? – Gebäudeplan (RIOS) und Anreiseliste abgleichen (neu in 1.67)

- **Problem:** Der Gebäudeplan aus RIOS hat keine Teilnehmernummer. Das Programm verbindet einen Eintrag nur, wenn alle
  Namensteile der Anreiseliste dort stehen und die Zeiträume höchstens 3 Tage abweichen. Bei EMR (Zimmer ab Vortag,
  länger gebucht) oder anderer Schreibweise (zweiter Vorname, „ae“ statt „ä“) stand die Person deshalb zweimal da:
  im Gebäudeplan ohne Anreise-Daten und in der Anreiseliste „ohne Zimmer“. Sie fehlte bei den Abreisen, und wer sie von
  Hand zuteilte, belegte ein Zimmer doppelt.
- **Nachfragen statt raten:** Ähnliche Fälle (Umlaute/Groß-/Kleinschreibung egal, ab 1.70 jeder Namensteil zu mindestens 75 %
  gleich, Zeitraum bis 14 Tage auseinander) erscheinen als Cockpit-Karte „Anreise vermutlich schon im Gebäudeplan –
  gleiche Person?“ und unter **Anreisen → Abgleich → Gleiche Person?** – Gebäudeplan-Eintrag und Anreise nebeneinander,
  je Fall **Ja, dieselbe Person** oder **Nein, andere Person**. Eindeutige Fälle verbindet das Programm wie bisher selbst.
- **Ja:** Die Person gehört zum Gebäudeplan-Eintrag (Zimmer laut Gebäudeplan gilt); eine eigene Planung in einem anderen
  Zimmer entfällt. Die Entscheidung bleibt auch nach dem nächsten Einlesen des Gebäudeplans (je Standort in
  `importe/modern_gleiche_person.json`), „Nein“ wird nicht wieder gefragt, beides mit Rückgängig; bestätigte
  Verbindungen lassen sich im Panel wieder lösen.
- **Zuteilen:** Steht eine Person vermutlich schon im Gebäudeplan, zeigt Zuteilen das an und speichert erst nach der
  Klärung – so entsteht keine Doppelbelegung mehr.
- **Abreisen:** Nennt die Anreiseliste ein anderes Abreisedatum als der Plan (EMR, früheres Ende), steht die Person am
  Tag laut Anreiseliste in der Abreiseliste – mit Zimmer.
- **Mietverträge für Mitarbeiter:** Neue Verträge, Verlängern und Kündigen sind ausdrücklich nicht auf Administratoren
  beschränkt. Darf ein PC nicht in den eingestellten Ordner für Mietunterlagen schreiben, nimmt das Programm
  „Mietunterlagen“ im Datenordner bzw. den persönlichen Ordner und sagt das – vorher scheiterte daran schon das
  Formular „Neuer Mieter“.

## Alle Reiter im farbigen Stil und Gruppenfarben in der Zimmerübersicht (neu in 1.66)

- **Farbige Symbole für alle Reiter:** Übersicht, Anreisen, Planung, Auswertung, KI-Assistent und Verwaltung haben jetzt
  eigene farbige Symbole im selben Stil wie Zimmer & Haus (34 neue `inn_*`-Motive mit Verläufen, groß und klein) – auch
  die Reiter-Symbole selbst und Cockpit-Aktionen (Personenliste, Schlüssel, Mail). Gilt bei „Symbole: farbig“.
- **Gruppenfarben der Zimmerkacheln:** belegte Zimmer zeigen, wer drin wohnt – Teilnehmende blau, UWT gelb/orange,
  Mieter pink, Gäste türkis (jeweils als Verlauf). Grün bleibt „frei“, deshalb sind Teilnehmende blau. Teilweise belegte
  Zimmer färben den belegten Teil in der Gruppenfarbe, geplante Einzüge tragen einen Strich unten in der Gruppenfarbe.
  Mehrere Gruppen in einem Zimmer: Mieter vor UWT vor Gast vor Teilnehmenden. Die Legende nennt alle vier.

## Eigene farbige Symbole und vollständige Abreisen (neu in 1.65)

* **Farbige Symbole im eigenen Stil** (`symbole/farbig/inn_*.svg`): Zimmerübersicht, Zimmerliste, Reinigung
  (Sprühflasche und Handtuch), Reinigungsvorschau (Kalender mit Häkchen und Uhr), Facility-Checks, Defekte Zimmer
  (Bett mit Warnung), QR-Meldungen (QR-Code und Handy), Inventar (Regal), Einstellungen (Regler und Zahnrad),
  Automatisierung (Ablauf mit Start-Knopf) und Gäste (Bett). Alle sind vollflächig mit Blau-Verläufen und Petrol,
  Orange, Grün und Rot als Akzent. Einstellungen und Automatisierung haben damit kein gleiches Zahnrad mehr, und
  Reinigung und Reinigungsvorschau passen zusammen.
* **Abreisen vollständig** (`abreise_kern.py`): Abreiseliste, Druck, Heute und Tagesbriefing nehmen zusätzlich alle
  auf, deren Abreise laut Anreiseliste im Zeitraum liegt, auch wenn der Zimmerplan sie noch länger führt (EMR,
  vorgezogene Abreise). Solche Zeilen tragen den Hinweis „laut Anreiseliste – im Plan noch bis …“.

## Grafische Konsistenz und Piktogramme (neu in 1.64)

Nur Darstellung. Fachlogik, Datenformate und Menüstruktur bleiben unverändert.

* **„Farbig (realistischer)“ wirkt wieder**: `symbole.html()` prüft die gewählte Variante jetzt zuerst. Vorher wurde
  jedes Symbol auf ein eigenes Piktogramm umgebogen. Eigene Piktogramme (`p:…`) haben eine Zuordnung zu den farbigen
  Fluent-Motiven (`PIKTO_FARBIG`). Ohne passendes Motiv (Reinigung, QR, Gäste …) bleibt das Symbol zweifarbig. Auch die
  Vorschau im Optionen-Dialog unterscheidet sich jetzt sichtbar.
* **Piktogramme geschärft**:
  * Anreisen: Pfeil in die Tür (→). Abreisen: Pfeil heraus (←).
  * KI, Aufträge, Mails auswerten: Funkeln ✨ statt Dreieck.
  * Reinigungsvorschau: Kalenderblatt mit Besen.
  * Automatisierung: QR-Code mit Zahnrad.
  * Zimmer-Stammdaten: Karteikarte mit Haus und Stift (nicht mehr dieselbe Tür wie „Defekte Zimmer“).
  * Mieter: Vertragsblatt mit Haus und Schlüssel.
  * Hilfe: Kreis mit „?“.
* **Bereichsfarben** im zweifarbigen Modus: Jede Registerkarte hat eine dezente Farbe (Anreisen grün, Zimmer blau,
  Planung violett, Auswertung amber, KI petrol, Verwaltung grau), auch in ihrem Werkzeug-Band. Die Option
  „Nur Signalfarben“ (Optionen → Anzeige) schaltet das ab. Signalfarben haben immer Vorrang.
* **Freigestellte Abzeichen im Dunkeln**: `--pk-k` wird erst am `body` aufgelöst. Vorher blieb es hellgrau.
* **Zimmerkacheln**: Eine geplante Sperre (Renovierung) ist ruhig schiefergrau gestreift, mit dünnem Rahmen und ohne
  Fettschrift. Rot bleibt Unbewohnbar (Mangel) und Konflikten vorbehalten. Die Legende ist angepasst.
* **Chat neben dem Panel**: Ist rechts ein Formular oder eine Zimmerkarte offen, rückt das Chat-Fenster daneben
  (ab 1100 px Breite) und verdeckt „Speichern“ und „Abbrechen“ nicht mehr.
* **Farb-Altlasten und Ecken**:
  * Schalter und Häkchen folgen der Akzentfarbe (`color=primary`, `--q-primary`) statt `indigo-4`.
  * Die Auswahl im Seiten-Band nutzt `--ob-an` / `--ob-akzent` statt fester Himmelblau-Töne.
  * Eine Linie für die Ecken: Knöpfe und Felder 6 px, Karten, Blöcke, Menüs und Chat 10 px.

## Im Haus, Schlüssel, Kündigung, ruhiges Menüband und Excel ohne Fehlalarm (neu in 1.63)

* **Menüband springt nicht mehr**: Ein Klick auf eine Seite lässt das Band auf der Registerkarte, auf der geklickt
  wurde. Die Werkzeug-Registerkarte der Seite erscheint farbig und öffnet sich erst per Klick (wie in Office). Links im
  Werkzeug-Band steht kein Seitentitel mehr, darum beginnt jedes Band an derselben Stelle.
* **Excel: kein „Datei ist noch geöffnet“ mehr ohne Grund** (`export_ziel.py`): Ursache war, dass alle Exporte mit
  festem Namen im gemeinsamen Export-Ordner landen. Hatte eine Kollegin dieselbe Liste offen, oder fehlte das
  Schreibrecht, kam diese Meldung. Jetzt gilt: Ist die Datei belegt, wird sie als „… (2).xlsx“ gespeichert. Ist der
  Ordner gesperrt, landet sie unter „Dokumente\INNternat Export“. Die Meldung sagt jeweils, was passiert ist.
* **Zimmer zu An-/Abreise-Terminen** (`termin_zimmer.py`): Im Cockpit und unter Termine zeigen „Abreise: 2 Personen …“
  und Ähnliches beim Überfahren Name und Zimmer. Ein Klick auf „Zimmer ▾“ öffnet die Liste, ein Klick auf ein Zimmer
  die Zimmerkarte.
* **Aktuell im Haus** (Übersicht → Im Haus): Wer heute laut Plan im Haus ist, je Haus, mit Suche und den Filtern
  „Im Haus“, „Abwesend“ und „Nur geplant“. Je Person gibt es „Abwesend eintragen“ und „Schlüssel“, dazu die
  Notfallliste.
* **Abwesenheiten** (`haus_kern.py`): Heimfahrt, Urlaub, Krankenhaus … mit Zeitraum. Abwesende stehen auf der
  Notfallliste getrennt und zählen nicht als Person im Haus.
* **Schlüssel ausgeben und zurücknehmen**: Anzahl, Bezeichnung, ausgegeben am, zurück bis. „Überfällig“, wenn die
  Abreise vorbei und der Schlüssel nicht zurück ist.
* **Kündigung** (`kuendigung_kern.py`, Mieter → Optionen): Eingang, zum, wer, Grund. Das Vertragsende wird vorgezogen,
  und eine Kündigungsbestätigung wird gedruckt. Rückgängig oder „Kündigung zurücknehmen“ stellt alles wieder her.
* **Vertrag aus dem Gebäudeplan**: Bei „Weitere Mieter laut Gebäudeplan“ legt „Vertrag anlegen“ einen Mietvertrag mit
  Name, Zimmer und Zeitraum aus dem Gebäudeplan an.
* **Notfallliste**: Mieter mit laufendem Vertrag gelten als im Haus, nicht mehr als „nur geplant – Anreise prüfen“.

## Navigation: drei kleine Schritte aus dem Menü-Audit (neu in 1.62)

* **Belegungsprognose mit höchstens zwei Kontext-Registerkarten**: Die Diagramm-Einstellungen (Typ, Legende,
  Elemente, weitere Optionen) stehen dort als eine Schaltfläche „Diagramm ▾“ in der Registerkarte „Prognose“.
  „Vergleich“ und „Sicherheit“ sind zu „Einblenden ▾“ zusammengefasst. Alle anderen Diagrammseiten behalten die
  Registerkarte „Diagramm“.
* **„Mehr“ in Zuteilen nach Häufigkeit**: oben „Täglich“ (Person hinzufügen, Listen drucken, Nichtanreisen), dann
  „Suchen & Export“, unten „Selten – Umplanen“ (Belegung optimieren, UWT automatisch, Planung zurücknehmen).
  Alle 12 Einträge bleiben.
* **Reinigung an einer Stelle**: Reinigung, Reinigungsvorschau und Facility-Checks stehen gemeinsam unter
  „Zimmer & Haus → Reinigung“. Die Reinigungsvorschau ist dafür aus „Planung“ herausgenommen.
* Menüs können jetzt Zwischenüberschriften haben (`Punkt(..., "kopf", ...)`).

## KI-Mail-Erkennung (lokal, standardmäßig aus) und Befunde aus dem Menü-Audit (neu in 1.61)

* **KI-Mail-Erkennung** (`ki_erkennung.py`): Ist sie eingeschaltet, liest ein **lokales** Modell (z. B. Qwen über
  Ollama) die Mail und füllt ein festes Formular aus: Art, Person, Zeitraum, Maßnahme, Einzelzimmer. Das Programm prüft
  jede Angabe. Unplausible Daten werden verworfen, die Maßnahme wird mit der Anreiseliste abgeglichen, und Widersprüche
  zu den Regeln stehen als Hinweis da. Übernommen wird nie automatisch. Ist das Modell nicht erreichbar oder braucht es
  länger als 60 s, gilt die Regel-Erkennung. Bestätigte Mails werden als Beispiele gespeichert
  (`importe/modern_ki_beispiele.json` im Standortordner); die drei ähnlichsten gehen beim nächsten Mal mit.
  Einschalten unter Einstellungen → KI, nur mit „lokales Modell“ und nur als Administrator. Mit Claude (Cloud) bleibt
  die Erkennung aus.
* **Standort-neutral**: Die Haus-Auswahl unter Zimmer und im Inventar kommt aus dem Gebäudeplan, statt fest die
  Goslarer Häuser zu zeigen. „A 103 Mangel“ und „a103 sperren“ funktionieren in der Suche auch für andere Standorte.
  Häuser mit Buchstaben werden stabil sortiert.
* **Gäste**: Die Kacheln filtern (heute da / kommen / ohne Zimmer). Dazu gibt es eine Suche und „Drucken“.
* **Datei → Drucken**: Die Notfallliste ist auf jeder Seite erreichbar. Ergänzt wurden Inventarliste, Gästeliste und
  die Zimmerliste in den Ansichten Liste und Karten.
* **Rollen**: Sicherung zurückspielen, Stammdaten, Belegungsregeln, Zimmer anlegen und die KI-Mail-Erkennung sind nur
  für Administratoren erlaubt, sobald Benutzerkonten eingerichtet sind.

## FM-Ticketnummern (neu in 1.60)

* Jede **Mail an FM zu Mängeln** (Umschlag in „Defekte Zimmer“, FM in der Zimmerkarte, Sammelmail) bekommt beim
  Senden bzw. „In Outlook öffnen“ eine Nummer wie **FM-2026-0042** – fortlaufend je Jahr und Standort, auch mit
  mehreren PCs nie doppelt. Sie steht im Betreff („[FM-2026-0042] FM-Auftrag: …“) und im Text („Ticket: … – bitte
  bei Rückfragen angeben“). Schlägt der Versand fehl, wird die Nummer zurückgenommen.
* **Schnell finden:** Suche oben (Strg+K) „FM-42“, „Ticket 42“ oder „FM-2026-0042“ → das Ticket. In „Defekte Zimmer“
  steht die Nummer am Mangel (Klick öffnet das Ticket); ⋯ → „FM-Tickets …“ listet alle (Suche, nur offene).
* **Ticket:** Status „offen“, bis alle seine Mängel behoben sind (oder von Hand erledigt), die Mängel mit Zimmerkarte,
  „Erinnerung an FM“ (Nachfassen mit derselben Nummer). Gespeichert in `importe/modern_fm_tickets.json`.

## Szenarien lesbar, Mieter und Events planen, wirtschaftliche Lage je Maßnahme, Versandprotokoll (neu in 1.59)

* **Szenarien & Simulation:** Das Dashboard-Diagramm ist auch in der schmalen Spalte neben dem Szenario lesbar –
  Legende als eigene Zeile über dem Diagramm (bricht um), kurze Monatsnamen („Feb 26“), weniger Beschriftungen,
  Ausblick und Kennzahlen umbrechen. Das **Szenario erscheint als eigene violette, gestrichelte Kurve** und rechnet
  sofort mit (vorher wurde die Leitungsansicht erst beim nächsten Neuaufbau aktualisiert).
* **Schließen ohne Umweg:** Das Management-Szenario hat oben rechts ein **X**; ein zweiter Klick auf „Szenarien &
  Simulation“ (bzw. „Details & Protokoll“) im Menüband führt zurück zum Dashboard.
* **Rückblick (Backtest) wieder sichtbar:** im Menüband der Belegungsprognose als Knopf „Rückblick“ und unter dem
  Dashboard-Diagramm („Rückblick: so lag die Vorhersage“ / „Rückblick ausblenden“).
* **Zusätzliche Belegung planen** (im Management-Szenario): Mieter, Event/Tagung, Gruppe/Kurs mit Plätzen, ab-Datum und
  Dauer in Monaten – z. B. „20 Mieter ab Dezember für 12 Monate“. Wirkt anteilig nach Tagen je Monat auf die Prognose,
  im Diagramm und im Vergleich „Ausgang ↔ Szenario“. Mehrere Planungen addieren sich, ✕ entfernt eine. Gespeichert wird
  nichts (Simulation).
* **Wirtschaftliche Lage je Maßnahme** (Neuanmeldungen): „wie bisher · schwache Lage −10 % · Krise −20 % · gute Lage
  +10 %“ oder eigene % (±50). Wirkt nur auf die erwartete Nachbuchung – schon begonnen und schon gebucht bleiben, Ist
  bleibt Ist; Kennzahlen („Erwartet 2027“) und Diagramm rechnen mit.
* **Versandprotokoll** (Verwaltung → „Versandprotokoll“): jede Mail, die INNternat verschickt oder in Outlook
  vorbereitet – Mail an FM, Sammelmail, Antworten/Weiterleitungen aus dem Postfach, Mails an Mieter – mit Zeit, wer,
  an wen, Betreff, Textanfang, Weg und Ergebnis (auch Fehlversuche). Suche, Filter nach Art, „nur Fehler“. Für alle PCs
  des Standorts gleich (`importe/modern_versandprotokoll.json`, höchstens 5.000 Einträge).

## Belegungsprognose für Laien, alle Bewohner gezählt, Maßnahme schnell finden (neu in 1.58)

* **Fehler behoben – Prognose zählte nur Teilnehmende:** Die Belegungsprognose zählt jetzt standardmäßig alle
  Bewohner (Teilnehmende, UWT, Mieter) – wie die Belegung. Vorher fehlten UWT und Mieter (z. B. 208 statt 253), weil
  sie nur in der Ansicht „Nach Status“ eingerechnet wurden. „Nur Teilnehmende zählen“ bleibt als Schalter unter dem
  Dashboard. **„Heute belegt“** zeigt jetzt den heutigen Stand (Stichtag), nicht mehr den Schnitt des Vormonats.
* **Dashboard-Diagramm neu (Leitungsansicht „Einfach“):** feste Farben, unabhängig vom Farbschema (`DIAGRAMM_FARBEN`
  hell/dunkel, deckend): Ist durchgezogen, Prognose gestrichelt (Petrol/Cyan), „sehr wahrscheinlich: in 8 von 10
  Fällen“ als Fläche, Vorjahr gepunktet, Eng-Zone als bernsteinfarbene Fläche mit Kanten „voll: N Plätze“ und
  „eng ab N“. Standard: 12 Monate zurück, 12 voraus; Heute-Linie mit „so war es ◂ | ▸ so wird es voraussichtlich“; der
  laufende Monat als hohler Punkt „noch nicht abgeschlossen“ – dort treffen sich Ist und Prognose. Höchstens fünf
  Beschriftungen in ganzen Zahlen (laufender Monat, höchster, tiefster und letzter Prognosemonat, „Vorjahr“) – dieselben
  Zahlen wie in der Überschrift; Monatswerte mit einer Nachkommastelle nur im Tooltip. y-Achse ab 0 in runden Schritten
  bis über „voll“. „fast sicher (19 von 20)“ auf Knopfdruck. Rechts: „In einem Jahr: erwartet N · sehr wahrscheinlich
  N–N“. Datenbeschriftungen der Diagramm-Optionen greifen hier bewusst nicht.
* **Teilnehmer-Prognose:** „Diagrammtyp: Linie“ wirkt jetzt auch bei Zugängen/Abgängen (vorher blieben es Säulen);
  das Maßnahmen-Menü hat ein **Suchfeld** („KBM“ tippen, Enter wählt den ersten Treffer).
* **Maßnahme schnell ansehen:** Menüband „Auswertung → Maßnahme ansehen“, ein Suchfeld über dem Diagramm der
  Neuanmeldungen und die Suche oben (Strg+K: „KBM“ → „Neuanmeldungen GS KBM“) öffnen direkt diese eine Maßnahme
  je Monat, 2 Jahre, angemeldet + erwartet.

## Postfach: Mail erkennen, Buchung übernehmen, Antwort mit Zimmer (neu in 1.57)

* Im Mailfenster des Postfachs steht unter der Mail **„Erkennen & übernehmen“** – dieselbe Erkennung wie im
  KI-Assistenten, sie läuft beim Öffnen von selbst: Art (Anmeldung, Gast, Storno …), Person, Zeitraum und der Vorschlag
  mit Häkchen (Person anlegen, Zimmer reservieren, Notiz). **„Umsetzen“** übernimmt die Buchung (Rückgängig möglich).
* Danach steht die **Antwort schon bereit**: „für Herrn … ist vom So 06.12. bis Fr 11.12.2026 Zimmer 3.3-114
  (Haus 3.3 · 1. OG) bereitgestellt“, bei Bedarf „Die Essensmarken liegen zur Anreise bereit“, Gruß mit Ihrem Namen –
  prüfen, ggf. ändern, „Senden“ (aus dem gemeinsamen Postfach, wenn eingetragen).
* Erkennung verbessert: „Bitte um Bereitstellung von Zimmer“, „Zimmerbuchung“ zählen als Unterbringung; Zeiträume
  mit Wörtern dazwischen („von Sonntagabend, 6.12., bis Freitagnachmittag, 11.12.26“); Erprobung/Hospitation und
  Essensmarken stehen in der Zusammenfassung.

## Belegungsplan: Datum wählen, „Frei“ in den nächsten Monaten, klarere Heatmap-Legende (neu in 1.56)

* **Datum direkt wählen:** Neben „Heute“ steht das Startdatum als Knopf – ein Klick öffnet einen Kalender (deutsch,
  Woche ab Montag). Der Plan springt auf den gewählten Tag (Flure und Frei: auf dessen Woche).
* **„Frei“** (Zeilen: Zimmer · Flure · **Frei**): Heatmap je Zimmer und Woche für 3, 6 oder 12 Monate – grün = ganz
  frei, hellgrün = teilweise frei (je heller, desto weniger), grau = belegt, schraffiert = gesperrt. Rechts je Zimmer
  „ganz frei ab 05.12., 22 Wochen“ (bzw. „1 Bett frei ab …“ im Doppelzimmer). Gezählt wird ab heute und erst ab einer
  Woche am Stück – kurze Lücken von 2–3 Tagen sind kein freies Zimmer. Auswahl: Haus, „mind. 4/8/12 Wochen am
  Stück“ (z. B. für eine lange Maßnahme), „nur Zimmer mit freier Zeit“, Sortierung nach Zimmer / früh frei / lange
  frei. Klick auf ein Feld öffnet den Belegungsplan des Hauses ab dieser Woche. Geplante Belegungen und
  EMR-Reservierungen zählen als belegt, Mängel „nicht bewohnbar“ als gesperrt.
* **Legende der Flure** jetzt als Kasten über der Heatmap: was eine Abreisewelle ist, was jede Farbe bedeutet
  (1 Welle gut · 2 Wellen · 3+ zersplittert · – keine lang belegten) und was in einem Feld steht (große Zahl =
  Wellen, 5/8 = lang belegte von allen Zimmern, „2 kurz · 1 M“ = kurze Aufenthalte und Mieter).

## Mail an FM zum Mangel: vollständiger Auftrag, Sammelmail, nie mehr „passiert nichts“ (neu in 1.55)

* **Sammelmail an FM** (Hauptknopf in „Defekte Zimmer“): mehrere Mängel in EINER Mail. Mit den Kästchen vor den
  Mängeln markieren – ohne Markierung gehen alle gerade angezeigten (Filter „dringend“, Mangelart … wirken). Oben eine
  nummerierte Kurzliste nach Dringlichkeit und Frist, darunter je Mangel alle Angaben. Betreff z. B.
  „FM-Sammelauftrag: 5 Mängel in 3 Zimmern (2 dringend), erste Frist 01.12.“. Nach dem Senden ist die Markierung
  weg. Die einfache Liste zum Kopieren steht unter ⋯ „Liste für Mail kopieren“.

* **Umschlag in „Defekte Zimmer“ und „FM“ in der Zimmerkarte** öffnen „Mail an FM“ mit einem fertigen Auftrag:
  Zimmer und Lage, Mangel, Dringlichkeit (bei „nicht bewohnbar“ mit Hinweis „Zimmer ist gesperrt“), gemeldet am
  (und wie lange offen), Beschreibung bzw. QR-Text, Zimmer heute (frei / belegt bis …, „bitte vorher kurz anmelden“)
  und die nächste Anreise als Frist. Der Betreff nennt Zimmer, Mangel, Dringlichkeit und Frist, z. B.
  „FM-Auftrag: Zimmer 2-108 – Heizung defekt (dringend), bis 01.12.“. Namen von Bewohnern gehen nicht an FM.
* **Kein stiller Fehler mehr:** Klappt das Öffnen nicht, erscheint ein Hinweis mit dem Grund. Beim Senden steht
  „Wird an Outlook übergeben …“; antwortet Outlook 25 Sekunden lang nicht (z. B. Sicherheitsabfrage hinter dem
  Fenster), sagt das Programm das.
* **„Text kopieren“** legt Betreff und Text in die Zwischenablage – zum Einfügen in Outlook, wenn die direkte
  Übergabe nicht geht (z. B. „neues Outlook“).

## Postfach: besserer Filter, Mails im Programm beantworten (neu in 1.54)

- **„Nur Zimmer-Mails“ kennt jetzt den Standort:** alle Zimmernummern (auch „6-1005“, „3.2 105“, „Zimmer 1005“) und
  die Nachnamen aller, die gerade da sind oder in den nächsten 60 Tagen kommen/gehen („Bewohner: Muster“); mehr
  Stichwörter (Abmeldung, Matratze, WLAN, Kaution …); bis zu 250 neueste Mails, Text bis 6000 Zeichen.
- **Absender-Regeln** (für den Standort): „Absender immer zeigen“ / „nie zeigen“ / „Regel entfernen“ im Mail-Fenster.
- **Mail im Programm:** Klick öffnet sie rechts (Von, An, Text). **Antworten**, **Allen antworten**, **Weiterleiten**
  (auch „An FM“) mit eigenem Text über der zitierten Mail – **Senden** direkt über Outlook (aus dem gemeinsamen
  Postfach, wenn unter „Mail an FM“ eingetragen) oder **In Outlook öffnen**. „Original in Outlook“ bleibt.

## Zimmer-Aushang, EMR-Zimmer nicht gesperrt, Sperren rot (neu in 1.53)

- **Zimmer-Aushang** (Einrichten & Etiketten → 4): je Zimmer ein halbes A4-Blatt mit Träger-Logo
  (`INNtegrativ_Logo.png` im Datenordner, nicht im Programm), Zimmernummer, QR „Etwas kaputt?“ (Mängel-Formular mit
  Prüfcode) und je einem QR zu Hausordnung und Internatsordnung; zwei Zimmer je A4-Seite.
- **EMR-Zimmer:** Eine Sperre im Gebäudeplan mit „EMR“ im Text ist eine EMR-Reservierung, keine Sperre – die Kachel
  zeigt den Zustand nach den Bewohnern (z. B. blau = belegt), dazu eine helle Schraffur; beim Überfahren stehen die
  Namen (auch aus dem Gebäudeplan-Text). Gilt in Raster, Karten und Liste (`zimmer_kern.status_anzeige`).
- **Echte Sperren** (Renovierung u. a.): helle Schraffur mit **roter Schrift und rotem Rand**; unbewohnbar (Mangel)
  rot schraffiert. Legende angepasst.

## Hausordnung als Aushang im Flur (neu in 1.52)

- Statt Abhaken: **Einrichten & Etiketten → „4 · Hausordnung und Internatsordnung (Aushang im Flur)“** – Links zu den
  Dokumenten (SharePoint/OneDrive) speichern, **„Aushang drucken“** erstellt ein A4-Blatt mit Logo und je Dokument
  einem großen QR-Code (`hausordnung_kern.aushang_html`). Kein Formular, kein Power Automate.
- Die Bestätigung je Zimmer (1.51) bleibt verfügbar; die Liste „Hausordnung offen“ erscheint nur, wenn ein
  Hausordnung-Formular eingetragen ist.

## Logo in der Titelleiste (neu in 1.51.1)

- Liegt das Logo im Datenordner, steht es jetzt auch oben links vor „INNternat“; das Fenster- und Taskleistensymbol
  kommt direkt aus der Seite (das alte NiceGUI-Symbol wird entfernt, Edge merkt sich sonst das alte). Fenstertitel
  „INNternat – Standort“.

## Hausordnung mit eigenem QR-Code (neu in 1.51)

- Zweites Etikett je Zimmer „Hausordnung“ mit eigenem Forms-Formular (Links zu Hausordnung und Internatsordnung,
  Name, Pflicht-Haken „gelesen“). Power Automate legt die Antwort mit der Kennung `INNTERNAT-HO` in denselben
  OneDrive-Ordner; INNternat liest sie mit ein (`hausordnung_kern.py`), die Mängel-Einlese überspringt diese Dateien.
- Zuordnung zur Person, die an dem Tag im Zimmer wohnt (bei zwei Personen nach Name, Prüfcode gewinnt). Die
  Bestätigung **gilt je Aufenthalt** – nach dem Auszug ist das Zimmer für die nächste Person automatisch wieder offen.
  Mieter sind ausgenommen (Mietvertrag).
- Zimmer & Haus → QR-Meldungen → **„Hausordnung offen“**: alle im Haus bzw. in den nächsten 7 Tagen erwartet, mit
  „bestätigt am …“ oder „offen“; „Von Hand bestätigen“ (Papier) und „Zurücknehmen“, mit Rückgängig.
- Einrichten & Etiketten → „4 · Hausordnung“: Link speichern, Etiketten drucken. Anleitung Teil 6.

## Gast bearbeiten, Programmsymbol, Ersteller (neu in 1.50)

- **Gast bearbeiten** (Gäste & Mieter → Gäste → „Bearbeiten“): Name, Geschlecht, An-/Abreise, Bemerkung,
  Doppelzimmer und Zimmer ändern; die Begleitperson zieht mit (gleicher Zeitraum, gleiches Zimmer). Ohne Haken
  „Doppelzimmer“ wird ein Paar getrennt. **„Gast entfernen“** gibt das Zimmer frei. Alles mit Rückgängig.
- **Programmsymbol aus dem eigenen Logo:** Liegt `INNternat_Icon.png` (quadratisch) bzw. `INNternat_Logo.png` im
  Datenordner, wird es Symbol des Fensters und der Taskleiste; die Desktop-Verknüpfung bekommt es beim nächsten Start
  (`icon_kern.py`, .ico ohne Zusatzpakete). Das Logo selbst ist nicht im Programm/Repository.
- **Ersteller sichtbar:** Statusleiste „Version … · erstellt von …“, unter Informationen & Sicherung ein Block
  „Über INNternat“ mit Logo, Version und „Konzept und Entwicklung“ (`impressum.py`).

## Gäste & Mieter, Gäste im Doppelzimmer (neu in 1.49)

- **Bereich „Gäste & Mieter“** (Anreisen → Gäste & Mieter): zwei Ansichten, „Gäste“ und „Mieter“ (bisherige Mieterseite).
- **Gäste:** Liste der Gäste (heute im Haus, kommen noch, ohne Zimmer) mit Zeitraum, Zimmer, Doppelzimmer und
  Bemerkung; „Zimmer zuteilen“ springt zur Anreise. **„Neuer Gast“**: Name, Geschlecht, An-/Abreise, Bemerkung,
  **Doppelzimmer** (allein oder mit **Begleitperson**) und auf Wunsch gleich das Zimmer – die Auswahl zeigt nur freie
  Zimmer, Doppelzimmer zuerst, mit Begleitperson nur Doppelzimmer mit zwei freien Betten. Auch über die Suche:
  „Neuer Gast“.
- **Regel (nur neue Oberfläche, `gaeste_kern.py`):** Gäste mit Doppelzimmer dürfen in jedes Doppelzimmer (auch Haus
  3.2/3.3); zwei Gäste teilen sich eins nur als angelegtes Paar, nie mit Fremden. Alle übrigen Regeln (frei, gesperrt,
  unbewohnbar …) gelten weiter. Das bisherige Programm kennt keine Gäste-Paare.

## Mietvertrag gilt, Verlängern mit Optionen (neu in 1.48)

- **Fehler behoben:** Stand ein Mieter im eingelesenen Gebäudeplan in einem anderen Zimmer, galt bisher das Zimmer
  aus dem Gebäudeplan – der Mieter wurde im Programm umgesetzt. Jetzt gilt immer das Zimmer aus dem Mietvertrag, für
  die ganze Laufzeit (`mietbindung.py`, nur in der neuen Oberfläche). Fehlt eine Zuweisung, wird sie aus dem Vertrag
  ergänzt. Ein Umzug bleibt über die Umzugsliste möglich, ein anderes Zimmer über „Vertrag bearbeiten“.
- **Hinweis im Cockpit**, wenn der Gebäudeplan einen Mieter in einem anderen Zimmer führt als der Vertrag – dort
  korrigieren.
- **Mieter → „Optionen“** je Vertrag: Mietvertrag verlängern …, um 3/6/12 Monate verlängern, automatisch verlängern
  (je 3/6/12 Monate) bzw. aus, Vertrag bearbeiten, Unterlagen neu, Mail zum Vertragsende. Im Verlängern-Fenster
  Schnellwahl +3/+6/+12 Monate.
- **Automatisch verlängern:** 30 Tage vor Vertragsende Hinweis im Cockpit und in der Mieterliste der Knopf
  „Verlängern bis …“ – ein Klick erstellt die Nebenabrede (Word/PDF) und verlängert den Zimmerplan.
- **Live:** Auch Mängel, QR-Meldungen und die automatische Verlängerung anderer PCs erscheinen ohne Neustart (alle 30 s).

## Update sicher, FM aus dem Internatsdienst-Postfach, nur Zimmer-Mails (neu in 1.47)

- **Alte Version im Hintergrund:** Nach dem Schließen läuft INNternat noch kurz weiter. Wurde in dieser Zeit (oder nach
  einem Update) neu gestartet, verband sich das Fenster mit der alten Version – bis zum Neustart des PCs. Jetzt erkennt
  der Start eine andere Version im Hintergrund, beendet sie und startet die neue.
- **Datensicherung bei Updates** (gab es schon): beim ersten Start einer neuen Version sichert ein PC die Arbeitsdaten
  jedes Standorts nach `Daten/Sicherungen` (dazu einmal täglich; die neuesten 30 bleiben). Wiederherstellen unter
  Einstellungen → Datensicherung. Ein Update ersetzt nur `Programm`, der Ordner `Daten` ist nicht im Paket.
- **FM-Mail aus dem gemeinsamen Postfach:** Im Fenster „Mail an FM“ das Feld „Senden aus Postfach“ (Adresse, z. B. des
  Internatsdienstes) – Outlook sendet „im Auftrag von“ bzw. „als“ dieses Postfach (Recht nötig), die Kopie kommt möglichst
  in dessen „Gesendete Elemente“. Für den Standort gemerkt.
- **Cockpit → Postfach: „Nur Zimmer-Mails“** (Standard, je Person umschaltbar): nur Mails mit Zimmerbezug nach festen
  Stichwörtern (Zimmernummer, Schlüssel, Defekt, An-/Abreise, Gäste, Belegung, Mieter, Reinigung), unter den neuesten 120;
  die Begründung steht unter dem Absender. Nur lesen – nichts wird verschoben oder markiert.

## QR-Meldungen an FM und Archiv (neu in 1.46)

- **„Übernehmen & an FM“** im Fenster einer neuen QR-Meldung: legt den Mangel an und öffnet gleich die Mail an FM
  (Zimmer, Mangelart, Eingang und Text der Meldung vorausgefüllt) – „Senden“ über das eigene Outlook oder „In Outlook
  öffnen“. Danach steht an der Meldung „an FM weitergeleitet am …“ (in der Liste „FM ✓“).
- Bei übernommenen Meldungen: **„An FM weiterleiten“** bzw. „Noch einmal an FM“.
- **Archiv:** „Erledigte archivieren“ legt übernommene und verworfene Meldungen ab (Rückgängig möglich); einzelne
  Meldungen „Archivieren“/„Zurückholen“; neuer Filter „Archiv“. Neue Meldungen werden nie archiviert.
- Die Meldungen liegen in den gemeinsamen Daten – alle Kolleginnen und Kollegen sehen sie.

## QR-Ordner robuster (neu in 1.45)

- Dateien im QR-Ordner brauchen die Kennzeile `INNTERNAT-QR` nicht mehr; auch alles in einer Zeile wird erkannt.
- Prüfanzeige „Unlesbare Dateien“ nennt Textdateien ohne erkennbare Meldung; „Jetzt einlesen“ sagt es ebenso.
- Formular-Link: vorausgefüllte Werte „Zimmer“/„code“ gelten wie `ZIMMER`/`CODE` (Groß-/Kleinschreibung egal).

## QR-Meldungen ohne Mail-Verbindung (neu in 1.44)

- **OneDrive-Ordner als Eingang:** Ist in Power Automate weder „Office 365 Outlook“ noch der Mail-Baustein
  freigegeben (Fehler 401 „Mail connector is currently restricted for new tenants“), legt der Flow mit „OneDrive for
  Business – Datei erstellen“ je Antwort eine Datei `qr-<Antwort-ID>.txt` mit dem bekannten Aufbau (`INNTERNAT-QR`,
  `ID:` … `ENDE`) in einen OneDrive-Ordner. INNternat liest den synchronisierten Ordner alle 5 Minuten (nur lesen).
- Einstellung je PC unter **Verwaltung → Automatisierung → „2 · Eingang“ → Weg A – QR-Ordner in OneDrive**,
  Prüfanzeige mit „QR-Ordner“ und „QR-Dateien“. Dieselbe Antwort-ID wie per Mail – beim Wechsel nichts doppelt.
- Gelesen werden UTF-8 (auch mit BOM), UTF-16 und Windows-1252.
- Mail aus „E-Mail-Benachrichtigung senden (V3)“: Auswahl `["Heizung"]` → „Heizung“, Forms-Zeit (UTC) in Ortszeit.
- Anleitung `ANLEITUNG_QR_POWER_AUTOMATE.md` mit Variante C.

## Chat im Programm (neu in 1.43)

- **Chat-Fenster unten rechts:** oben rechts in der Titelleiste „Chat“ (mit Zahl ungelesener Beiträge) öffnet es; es
  bleibt offen, während man weiterarbeitet. Zwei Kanäle: **Alle Standorte** und der **eigene Standort**. Eigene
  Beiträge rechts, die der anderen links mit Namen; Tagestrenner („Heute“, „So 22.11.“). Enter sendet,
  Umschalt+Enter macht eine neue Zeile.
- **Live:** Offen schaut das Fenster alle 3 Sekunden nach Neuem (nur wenn sich die Datei geändert hat). Geschlossen
  zählt es alle 20 Sekunden die neuen Beiträge; bei Neuem kommen ein Hinweis im Programm („Chat öffnen“) und eine
  Windows-Meldung (wenn Meldungen eingeschaltet sind).
- **Gelesen** merkt sich jede Person selbst (am Konto). Gespeichert wird im gemeinsamen Datenordner
  (`importe/modern_chat.json`, 60 Tage, höchstens 800 Beiträge). Der Chat ist das Gespräch zwischendurch; die
  „Nachrichten“ bleiben Notizen mit Antworten und „erledigt“.
- Anleitung Power Automate auf die neuen Menünamen gebracht (Verwaltung → Automatisierung), mit Fehlerhilfe.

## Zimmerkacheln mit hohem Kontrast und Legende, „Heute geändert“ im Cockpit (neu in 1.42)

- **Kontrast:** frei = hellgrün mit grünem Rahmen, belegt = kräftig blau mit weißer Schrift, Doppelzimmer mit einem
  freien Bett = halb blau, halb grün, geplant = violett gestrichelt, nicht nutzbar = dunkelgrau gestreift, wegen eines
  Mangels unbewohnbar = rot gestreift. Hell und dunkel geprüft (Schrift mindestens 4,5 : 1).
- **Legende** über den Häusern („So lesen“): jede Farbe als kleine Probekachel mit Erklärung, dazu die Zeichen
  ! (Mangel, ! leicht bis !!! dringend), Besen (nicht bezugsfertig) und ? (Gebäudeplan widerspricht der Planung).
- **Heute geändert** (Cockpit, links): wer heute was geändert hat – „Alex: 5 Änderungen · Kim: 1 Änderung“. Ein Klick
  zeigt die Einträge je Person mit Uhrzeit; „Ansehen“ öffnet die Stelle (z. B. Teilnehmerliste, Defekte Zimmer),
  „×“ nimmt eine falsche Meldung aus der Liste (die Änderung selbst bleibt). Protokoll je Standort in
  `importe/modern_protokoll.json` (30 Tage).

## Kurzmeldungen der Pforte verstehen, Kennzahlen in Belegung (neu in 1.41)

- **„Schlüssel für Herrn X, der reist heute an“:** Die Mail-Erkennung versteht jetzt solche Kurzmeldungen. Sie erkennt
  den Anreisetag (heute, morgen, übermorgen, ein Wochentag oder ein Datum – nur im Satz mit der Anreise), dass ein
  Zimmer und ein Schlüssel gebraucht werden, und Rollen wie Hospitant, Praktikant, Besucher, Dozent. Steht die Person
  in der Anreiseliste, wird ihr Zimmer genannt; sonst wird sie als Gast (Gästezimmer) angelegt und ein freies Zimmer
  vorgeschlagen. Dazu der Schritt „Schlüssel bereitlegen für X – Zimmer …, Anreise Mo 23.11.“. Fehlt die Abreise, gilt
  eine Nacht (mit Hinweis zum Prüfen). Oben steht, welcher Tag heute ist.
- **KI-Einschätzung (optional):** Ist unter Verwaltung → Einstellungen eine KI eingeschaltet (lokal, z. B. Qwen über
  Ollama, oder Claude), liest sie die Mail mit und schreibt in bis zu drei Sätzen, was zu tun ist und welche freien
  Zimmer passen. Ohne KI gelten nur die Regeln oben.
- **Kennzahlen → Belegung:** Die Ansicht „Kennzahlen“ entfällt (sie wiederholte Belegung, Prognose und Cockpit).
  Auswertung hat jetzt Belegung, Belegungsprognose, Maßnahmen, Zimmer-Engpässe. Die Suche nach „Kennzahlen“ führt
  zur Belegung; alte Verweise auch.

## Eigene Symbole auch in den Kontextkarten, ruhigeres Cockpit, sicherer Start (neu in 1.40)

- **Kontext- und Werkzeug-Registerkarten mit eigenen Piktogrammen:** 70 weitere Symbole (Zeiträume, Personen,
  Zustände, Diagramme, Aktionen wie Filter, Kopieren, Exportieren). Gleiche Bedeutung = gleiches Bild (Drucken, QR,
  Standort, Einstellungen). Zustandszahlen behalten ihre Bedeutungsfarbe (frei grün, Achtung bernstein, gesperrt
  rot); alles andere nutzt den einen Akzent. Neue Fluent-Namen lassen sich in `piktogramme.ERSATZ` zuordnen.
- **Cockpit ruhiger:** „Überblick heute“ zeigt nur noch die nächsten 7 Tage und die freien Zimmer (Abreisen und
  Reinigung stehen oben als Zahl). Das Outlook-Postfach steht links als Eintrag „Postfach“ und öffnet sich auf Klick
  statt immer unter der Lesespalte. „Nachrichten“ erscheint links nur, wenn es welche gibt. Kopfzeile „Heute“
  bündig mit der Liste.
- **Start mit portablem Python sicherer:** Die Startdatei ignoriert fremde Python-Einstellungen des PCs
  (`PYTHONHOME`, `PYTHONPATH` – Ursache für „Could not find platform independent libraries“ und „No module named
  nicegui“), setzt `PYTHONHOME` auf das eigene Python, prüft die lokale Kopie vor dem Start (`import nicegui`),
  kopiert sie bei Bedarf neu und weicht sonst auf das Python im Netzwerkordner aus. Doppelt entpackt
  (`Python\Python`) wird erkannt.

## Navigation 2.0 – sieben Bereiche, Cockpit, eigene Symbole (neu in 1.39)

Umsetzung des Konzepts C („Hybrid“): Das Menüband bleibt, ist aber nach Arbeitsbereichen geordnet. Jede Funktion hat
genau einen Ort und einen Namen; keine Funktion fällt weg.

| Registerkarte | Gruppen und Knöpfe |
|---|---|
| **Übersicht** | Cockpit · Kommunikation (Nachrichten, Neue Nachricht, Mail an FM) |
| **Anreisen** | Zuteilen, Teilnehmerliste, Abreisen · Abgleich (Datenabgleich) · Weitere Bewohner (Mieter) |
| **Zimmer & Haus** | Zimmerübersicht, Zimmerliste · Pflege (Reinigung, Facility-Checks) · Schäden (Defekte Zimmer, QR-Meldungen) · Ausstattung (Inventar) |
| **Planung** | Belegungsplan · Kalender · Haus (Reinigungsvorschau, Renovierung & Budget) |
| **Auswertung** | Kennzahlen, Belegung, Belegungsprognose, Maßnahmen, Zimmer-Engpässe |
| **KI-Assistent** | Aufträge, Schnellauskunft, Outlook-Mails auswerten |
| **Verwaltung** | Daten (Daten einlesen, Zimmer-Stammdaten) · Zugang (Benutzer & Rechte) · Programm (Einstellungen, Automatisierung, Änderungsverlauf) |
| **Datei** | Drucken, Exportieren, Informationen & Sicherung, Konto (dort auch „Optionen“) |

- **Cockpit statt Posteingang und Tagesübersicht:** eine Startseite. Oben die Zahlen von heute (Anreisen, Abreisen,
  Reinigung, nicht nutzbare Zimmer – je ein Knopf), darunter links Überblick, Nachrichten und Aufgaben, rechts die
  Lesespalte. „Überblick heute“ zeigt die nächsten 7 Tage und die freien Zimmer der nächsten Wochen als Karten.
- **Kontext-Registerkarten nur bei Bedarf** (blau, rechts): Die Werkzeug-Karte einer Seite enthält auch ihre
  Ansichtswahl und heißt nach dem Gegenstand – *Zimmer* (Raster | Karten), *Kalender* (Liste | Monat), *Inventar*
  (Gegenstände, je Zimmer, je Haus), *Renovierung* (Überblick, Vorhaben, Zeitplan & Kapazität, Finanzen, Annahmen).
  Dazu *Prognose* (Standort, Betten belegbar | alle, Zeitraum, Trend/Reserve/Vorjahr, Vergleich, Sicherheit mit
  95-%-Band und Prognose-Genauigkeit), *Diagramm* (Diagrammtyp, Anteile, Legende, Elemente – von 16 auf 4 Knöpfe).
- **Neue Namen:** Personen → Teilnehmerliste, RIOS-Daten → Datenabgleich, Zeitstrahl → Belegungsplan, Termine →
  Kalender, Fragen & Zahlen → Schnellauskunft, Überblick → Kennzahlen, Engpässe → Zimmer-Engpässe, Steuerung →
  Renovierung & Budget (Cockpit → Überblick, Grundlagen → Annahmen), Änderungen → Änderungsverlauf, Netto/Brutto →
  belegbare/alle Betten, Backtest → Prognose-Genauigkeit, Glocke „Neuigkeiten“ → Benachrichtigungen.
- **Alte Namen führen weiter:** Strg+K findet „Posteingang“, „Tagesübersicht“, „Steuerung“, „RIOS-Daten“,
  „Importieren“, „Optionen“ usw. und springt an den neuen Ort.
- **Eigene Piktogramme** (`modern/piktogramme.py`): 50 Symbole auf einem 32er-Raster, eine Konturstärke, ein Akzent
  (Türkis), Rot nur für Schäden und Engpässe; Farben aus CSS-Variablen, damit Normal, Hover, Aktiv und Dunkel ohne
  zweites Set funktionieren. Die Registerkarten tragen ihr Symbol. Die Kontext-Registerkarten nutzen vorerst weiter
  die Fluent-Symbole.
- **Weg:** Datei → Importieren (jetzt Verwaltung → Daten einlesen), Datei → Optionen (jetzt Konto → Optionen),
  Darstellung Karte/Klassisch/Einfach im Band (bleibt in Konto → Optionen → Diagramme), die Tagesübersicht als eigene
  Seite.

## Start ohne Python-Installation im Netzwerkordner (neu in 1.38.1)

- PCs ohne Python: einmal `INNternat_Python.zip` in den Netzwerkordner entpacken (Ordner `Python` neben der
  Startdatei, Python 3.13 mit allen Paketen). Die Startdatei kopiert es beim ersten Start einmalig auf den PC
  (`%LOCALAPPDATA%\INNternat\Python`, per robocopy, Kennung `stand.txt`) und startet von dort – schnell und ohne
  Installation. Klappt das Kopieren nicht, startet sie direkt aus dem Netzwerkordner. Updates ersetzen nur `Programm`.

## Mail direkt über Outlook senden, Start aufgeräumt (neu in 1.38)

- **Mail an FM direkt senden:** „Senden“ verschickt die Mail über das eigene, laufende Outlook (eigenes Konto, Kopie in
  „Gesendete Elemente“) – ohne Outlook-Fenster. „In Outlook öffnen“ zeigt sie vorher noch in Outlook an. Outlook wird
  nie selbst gestartet; läuft es nicht, kommt ein Hinweis.
- **Start aufgeräumt:** Heute (Posteingang, Tagesübersicht) · Kommunikation (Nachricht ▾ Mail an FM, „Mails
  auswerten“ statt „Mails“ – keine Verwechslung mit dem Postfach) · Termine (▾ Kalender) · Assistenz (Aufträge,
  Fragen & Zahlen). Auf dem Posteingang erscheint keine zusätzliche Registerkarte „Heute“ mehr.

## Einstellungen je Person, Meldung bei neuen Nachrichten, Mail an FM am Mangel (neu in 1.37)

- **Je Person statt je PC:** Darstellung (Helligkeit, Farben, Zoom, Symbole …), „Später“, zuletzt gewählter Standort
  und der Willkommen-Hinweis gehören jetzt zum angemeldeten Konto (Datenordner `importe/personen/<Anmeldename>.json`)
  und reisen mit an jeden PC. Beim ersten Mal gilt der bisherige Wert des PCs. Ohne Anmeldung bleibt alles je PC.
  Am PC bleiben Dinge, die zum Gerät gehören (Forms-Antwortdatei, Outlook-Ordner, gezeigte Windows-Meldungen).
- **Neue Nachricht → Hinweis:** Schreibt jemand eine Nachricht oder antwortet, erscheint beim nächsten Abgleich
  (höchstens 30 s) ein Hinweis im Programm und eine Windows-Meldung (wenn Meldungen eingeschaltet sind) – je Nachricht
  einmal.
- **Mail an FM direkt am Mangel:** in Defekte Zimmer je Mangel ein Mail-Knopf (Zimmer, Mangelart, Notiz vorausgefüllt),
  unter „⋯“ „Alle offenen Mängel per Outlook an FM …“, und auf der Zimmerkarte „FM“ je Mangel. Immer als Outlook-Entwurf
  zum Prüfen und Senden.
- Nach dem Anmelden lädt die Seite einmal neu, damit Standort und Darstellung der Person gleich gelten.

## Startseite wie Outlook, Nachrichten, Mail an FM, schneller, Allergiker-Fehler (neu in 1.36)

- **Startseite wie Outlook (Posteingang):** links die Liste – oben „Überblick heute“ (Anreisen, Auslastung, freie Zimmer
  nach Planung, Abreisen, Reinigung), darunter die Nachrichten, dann die Aufgaben; rechts die Lesespalte. Jede Aufgabe
  hat dort **„Was ist zu tun?“** – ein kurzer Satz, damit jede Kollegin und jeder Kollege weiß, was gemeint ist – und
  darunter die Fälle mit ihren Knöpfen. Das Postfach „Internatsdienst“ (Outlook) bleibt unter der Lesespalte.
  Die bisherige Tagesübersicht ist weiter über Start → „Tagesübersicht“ erreichbar.
- **Nachrichten im Programm:** kurze Nachrichten an alle am Standort, ohne Outlook (Start → „Nachricht“ oder „Neu“ in
  der Liste). Verlauf mit Antworten, fett = ungelesen, „Erledigt“ nimmt sie aus der Liste (90 Tage Archiv). Absender ist
  das angemeldete Konto. Andere PCs sehen neue Nachrichten beim nächsten Abgleich (höchstens 30 s).
- **Mail an FM:** Start → Pfeil an „Nachricht“ → „Mail an FM …“ sowie in den Aufgaben zu Mängeln, FM, gesperrten
  Zimmern, Facility-Checks und QR-Meldungen. Öffnet einen **Entwurf in Outlook** (prüfen, dann senden); läuft Outlook
  nicht, das Standard-Mailprogramm. Die FM-Adresse wird je Standort gemerkt.
- **Allergiker-Fehler behoben:** Wer laut Gebäudeplan/Zimmerbelegung schon auf der Allergiker-Etage wohnt, wird nicht
  mehr als „noch ohne Zimmer“ gemeldet (die Zuteilung entfällt, sobald der Gebäudeplan die Buchung kennt – geprüft wurde
  bisher nur die Zuteilung). Neu: **„Passt so“** je Fall – blendet die Meldung für alle PCs aus, mit Rückgängig.
- **Schneller:** gemessen steckten ~90 % der Rechenzeit der Startseite in „freie Zimmer nach Planung“ (probeweises
  Zuteilen aller offenen Anreisen), das je Laden doppelt lief und Zimmer millionenfach Feld für Feld verglich. Jetzt:
  Vergleich über die Kennung, Ausnahmen-Liste über eine Menge, Ergebnis je Datenstand gemerkt (Hauptprogramm
  unverändert, Anpassung nur im Speicher) – Aufgaben und Startseite rechnen etwa 3–5× schneller. Dazu lädt ein reiner
  **Seitenwechsel** Zimmerplan und Aufgaben nur neu, wenn sich Dateien geändert haben (sonst höchstens alle 60 s).

## Ein Ordner für alle: Umzug der Daten, alte Oberflächen-Reste entfernt (neu in 1.35)

- **Daten übernehmen auch in einen schon benutzten Ordner:** Liegen im neuen Netzwerkordner bereits Daten (etwa vom
  ersten Start), lässt sich „Vorhandene Daten ersetzen“ anhaken. Vorher wird alles gesichert („vor Übernahme“, je
  Standort), die Benutzerkonten des neuen Ordners bleiben, Arbeitsdateien ohne Gegenstück in der Quelle werden entfernt.
- **Der richtige Ordner wird gefunden:** auch wenn der Ordner mit „Start.bat“ (modern_ui) oder eine frühere
  Netzwerk-/Testinstallation (mit Unterordner „Daten“) angegeben wird. Benutzerkonten zählen nicht als Daten.
- **LIESMICH:** Abschnitt „Umzug: EIN Ordner für alle“ – übernehmen, alte Verknüpfungen und Autostart entfernen,
  Updates nur noch mit „INNternat.zip“ in diesen Ordner.
- **Aufgeräumt (nur noch Menüband):** entfernt sind Seitenleiste, Showcase-Dock, AI-Canvas samt Eingabe und Logik
  (`canvas_kern`), die schwebende Werkzeugleiste, die Layout-/Themewahl in den Einstellungen, die Paletten der
  übrigen Themes und alle Stilregeln dafür (rund 1 200 Zeilen weniger, mit dem Leitstand aus 1.34 rund 2 300). Geprüft mit Bildschirmfotos aller
  Hauptseiten vorher/nachher: pixelgleich (bis auf die Uhrzeit). Neue PCs starten hell.

## Eine Oberfläche: das Menüband – mit zwei Symbol-Varianten (neu in 1.34)

- **Nur noch das Menüband (wie Office)** im Theme INNternat. Original-Zustand, Grid, AI-Canvas, Showcase, die
  Seitenleiste und die Leitstand-Workbench sind nicht mehr wählbar; gespeicherte Einstellungen werden beim Start
  übernommen (wer dunkel arbeitete, bleibt dunkel). Neue PCs starten im Menüband, hell. Der Leitstand ist entfernt
  (Strg+Umschalt+L entfällt).
- **Weiter wählbar:** Hell · Gedämpft · Dunkel, Farben und Vorlagen, Schrift, Zoom, Dichte, Knopfstil, Menüband groß,
  Werkzeuge im Menüband, Diagramm-Einstellungen.
- **Zwei Symbol-Varianten** (Datei → Optionen → Anzeige & Schrift → „Symbole im Menüband“): *Klar (zweifarbig)* – wie
  bisher – oder *Farbig (realistischer)*: vollfarbige Microsoft-Fluent-Symbole mit Verlauf (MIT, im Programm enthalten,
  `modern/symbole/farbig`). 112 von 133 Symbolen gibt es farbig (gleiches Motiv oder das nächstliegende); die übrigen
  (z. B. Drucken, Speichern, Pfeile) bleiben zweifarbig.
- Für die Wartung: Änderungen an der Oberfläche gelten jetzt nur noch für einen Aufbau. Die nicht mehr benutzten
  Teile (CSS und Zweige der alten Layouts) werden schrittweise entfernt.

## Eine Installation für alle – Anmeldung mit Benutzerkonten (neu in 1.33)

- **Eine gemeinsame Installation** im Netzwerkordner (Aufbau wie seit 0.54: `INNternat starten.bat`, `Programm\`,
  `Daten\`); jede Person meldet sich an. Die Konten liegen im gemeinsamen Datenordner
  (`importe/modern_benutzer.json`, mit der Tagessicherung gesichert), Passwörter nur als Hash (PBKDF2-SHA256, eigenes
  Salz).
- **Anmelden:** automatisch über das **Windows-Konto**, wenn der Administrator es dem Konto zugeordnet hat (kein
  eigenes Passwort, empfohlen) – sonst mit **Anmeldename und Passwort**. Startpasswörter vergibt der Administrator,
  sie müssen beim ersten Anmelden geändert werden. Nach 5 Fehlversuchen 30 Sekunden Pause je Anmeldename.
- **Rollen:** Administrator (alle Standorte, Benutzer verwalten) und Mitarbeiter/in (nur die freigegebenen
  Standorte – Standortfrage, Standortmenü und Wechsel zeigen nur diese; bei einem Standort entfällt die Frage).
- **Benutzer verwalten:** Einstellungen → Benutzer (Liste, Neuer Benutzer, Klick → ändern, sperren, Startpasswort,
  löschen). Schutz: der letzte aktive Administrator bleibt, niemand sperrt oder löscht sich selbst.
- **Konto:** unten rechts der eigene Name (Klick: Passwort ändern, Abmelden, Benutzer verwalten), ebenso Datei → Konto
  und Strg+K „abmelden“. Im Verlauf („gespeichert von …“) steht der Name des Kontos.
- **Ohne Konten** läuft alles wie bisher; der erste Administrator wird unter Einstellungen → Benutzer angelegt.
  **Notfall:** leere Datei `ADMIN_ZURUECKSETZEN.txt` in den Datenordner → neuen Administrator anlegen.
- Grenzen, ehrlich: Die Anmeldung schützt das Programm, nicht die Dateien – wer den Datenordner öffnen kann, kann sie
  lesen. Den Ordner deshalb nur für die INNternat-Nutzer freigeben.

## QR-Meldungen über Power Automate und Outlook (neu in 1.32)

- **Warum:** Die Forms-Excel-Datei auf dem PC bekommt neue Antworten nur, wenn OneDrive sie synchronisiert – das klappt
  oft nicht. Darum schickt **Power Automate je Antwort eine Mail mit festem Aufbau** (Kennung `INNTERNAT-QR`, Zeilen
  `ID:`, `Zeit:`, `Zimmer:`, `Code:`, `Art:`, `Beschreibung:`, `ENDE`). Klick-Anleitung:
  `ANLEITUNG_QR_POWER_AUTOMATE.md`.
- **Eigener Outlook-Ordner:** eine Outlook-Regel verschiebt die Mails nach „QR-Meldungen“, der Posteingang bleibt
  übersichtlich. INNternat liest **nur diesen Ordner** (klassisches Outlook, muss geöffnet sein, wird nie gestartet) –
  es verschiebt, löscht und markiert nichts. Je Antwort-ID genau einmal; Prüfcode und Zimmererkennung wie bisher.
- **Einrichten:** QR-Meldungen → „Einrichten & Etiketten“ → „2 · Eingang auf diesem PC“ → Outlook-Ordner, z. B.
  `Posteingang/QR-Meldungen`. Die Excel-Datei bleibt als Alternative; bitte nur einen Eingang nutzen.
- **Prüfanzeige:** zusätzlich „Outlook-Ordner“ (lesbar?) und „QR-Mails“ (wie viele, neueste, wie viele noch nicht
  eingelesen); ohne Antwortdatei ist das kein Fehler mehr, wenn ein Outlook-Ordner eingetragen ist.
- Das ist ein festes Format, keine unscharfe Mail-Erkennung: andere Mails im Ordner werden übergangen.

## QR-Meldungen als eigener Unterpunkt, mit Prüfanzeige (neu in 1.31)

- **Eigener Unterpunkt „QR-Meldungen“** im Bereich Zimmer & Haus: im Menüband als Pfeil am Knopf „Defekte Zimmer“
  (Split wie in Office – so bleibt es bei höchstens acht Punkten je Registerkarte), in der Seitenleiste als eigener
  Eintrag, über Strg+K „QR“. Die Aufgabe auf „Heute“ springt direkt dorthin; „Defekte Zimmer“ zeigt nur noch einen
  Hinweis mit Sprung.
- **Liste:** neu / übernommen / verworfen als Filter im Menüband, je Meldung Eingang, Zimmer, Text, Prüfcode-Hinweis,
  vorgeschlagene Mangelart. **Klick auf eine Meldung → Fenster rechts:** Zimmerinfo (Lage, Betten, wer heute da ist,
  offene Mängel), Zimmer und Mangelart wählbar, Übernehmen, Verwerfen, Zimmerkarte öffnen.
- **„Verbindung prüfen“** (oben, bei Problemen aufgeklappt) – warum kommt eine Meldung nicht an?
  Formular-Link (mit ZIMMER und CODE?) · Antwortdatei auf DIESEM PC eingetragen und vorhanden? · liegt sie in OneDrive
  oder ist es eine heruntergeladene Kopie in „Downloads“ (bekommt keine neuen Antworten)? · wann zuletzt geändert ·
  wie viele Antworten stehen in der Datei, neueste von wann, wie viele noch nicht eingelesen · letztes Einlesen mit
  Ergebnis oder Fehler. „Jetzt einlesen“ steht direkt im Menüband.

## Prüfcode auf den QR-Etiketten (neu in 1.30)

Forms kann vorausgefüllte Felder nicht sperren – ein Gast könnte die Zimmernummer überschreiben. Deshalb trägt jedes
Etikett zusätzlich einen **Prüfcode** (5 Zeichen, ohne 0/O/1/I).

- **Einrichten:** im Formular eine vierte Frage **„Code (bitte nicht ändern)“** (Text). Beim vorausgefüllten Link bei
  „Zimmer“ `ZIMMER` und bei „Code“ `CODE` eintragen und den Link in INNternat speichern. Beim Druck ersetzt INNternat
  beide Platzhalter je Zimmer.
- **Der Code** ist ein HMAC aus der Zimmer-ID und einem Geheimwert, der beim ersten Druck zufällig angelegt wird und im
  Datenordner liegt (alle PCs gleich). Ohne ihn lässt sich kein gültiger Code für ein anderes Zimmer bilden. Etiketten
  deshalb aus der echten Installation drucken (die Test-Installation hat einen eigenen Geheimwert).
- **Beim Einlesen:** Code passt → alles gut. **Zimmernummer geändert** → INNternat nimmt das Zimmer vom Etikett,
  markiert die Meldung („Zimmer im Formular geändert („2-305“) – Etikett war 2-221“) und lässt das Zimmer wählbar.
  **Code unbekannt** oder **fehlt** (obwohl der Link einen hat) → Hinweis „bitte prüfen“. Ohne `CODE` im Link verhält
  sich alles wie in 1.28.

## Start im eigenen Fenster repariert (neu in 1.29.1)

- **Fehler aus 1.27:** Das eigene Programmfenster (pywebview) läuft unter Windows in einem eigenen Kindprozess, der
  `app.py` noch einmal lädt. Die Doppelstart-Prüfung sah dort das Lebenszeichen „startet“ des eigenen Programms und
  beendete das Fenster („INNternat läuft auf diesem PC schon – zweiter Start beendet“). Folge: kein Fenster, nach 90
  Sekunden die Meldung „INNternat hat sich nach 90 Sekunden noch nicht gemeldet“. Im Browser-Modus trat das nicht auf.
- **Korrektur:** Lebenszeichen, Doppelstart-Prüfung und Fehlereintrag gelten nur noch im Hauptprozess
  (`HAUPTPROZESS` in `app.py`). Ein Test startet `app.py` wie der Fensterprozess in einem Kindprozess und prüft, dass
  er durchläuft und das Lebenszeichen nicht anfasst.
- Nebenbei: Outlook-Vorschau und QR-Einlesen brechen beim Beenden des Programms nicht mehr mit einem Fehler im
  Protokoll ab (NiceGUI liefert dann kein Ergebnis).

## Wartbarkeit: ein Darstellungsmodell, kleinere Dateien, Tests nach Themen (neu in 1.29)

Reiner Umbau nach Punkt 6 des Prüfberichts – **keine Funktion ändert sich**. Jeder Schritt ist ein eigener Commit
(6.1–6.5) und wurde mit ruff, allen Tests, dem Rundgang und gezielten Klicktests geprüft.

- **ruff check (F, B) sauber** (`modern_ui/ruff.toml`): ungenutzte Importe und Variablen entfernt; die 23 Hinweise
  „Schleifenvariable in innerer Funktion“ einzeln geprüft – alle werden im selben Durchlauf aufgerufen, mit Begründung
  markiert; „zip ohne strict=“ bewusst ausgenommen (strict würde Verhalten ändern).
- **Ein Einstellungsmodell für die Darstellung** (`darstellung_modell.py`): Kataloge (Layouts, Themes, Farbschemata,
  Schriften, Diagramme …), EIN `STANDARD` und EINE Prüfung. `themes.py` enthält nur noch Paletten und CSS,
  `darstellung_kern.py` nur die Farbrechnung. Nachweis: 4003 zufällige Einstellungen ergeben vorher und nachher exakt
  dieselben Prüfungen, Klassen, Stile, Diagrammfarben und dasselbe CSS. Einzige Änderung: eine beschädigte
  Versionsangabe (`dg_typ_v`) in den Einstellungen führt nicht mehr zum Absturz. Startzustand dokumentiert (`START`):
  Original-Layout, dunkel.
- **Große Dateien fachlich aufgeteilt** (Quelltext 1:1 verschoben, alle Namen über das alte Modul weiter erreichbar):
  | vorher | jetzt |
  |---|---|
  | `seite_prognose` 2352 | 1206 + `prognose_diagramm` 1173 (ECharts-Optionen, Kartenstil, Einfach-Ansicht) |
  | `oberflaeche` 2060 | 1196 + Mixins `ansicht_navigation` 453, `ansicht_anreisen` 218, `ansicht_postfach` 248 |
  | `renovierung_kern` 1694 | 1010 + `renovierung_kosten` 414 + `renovierung_planung` 403 |
  | `seite_steuerung` 1631 | 937 + `steuerung_renovierung_ui` 716 |
  | `massnahmen_kern` 1569 | 814 + `massnahmen_import` 254 + `massnahmen_neuanmeldungen` 562 |

  Obere Teile (bauen auf dem Kern auf) werden im alten Modul erst beim Zugriff geladen (`__getattr__`), damit kein
  Kreis-Import entsteht. Diagrammoptionen-Test und Vorjahr-Tooltips ergeben dieselben Ausgaben wie 1.28.
- **Tests nach Themen**: `test_<thema>_v<version>_<inhalt>.py` (17 Themen, Inhaltsverzeichnis `tests/README.md`),
  per `git mv` umbenannt – die Historie jeder Datei bleibt.
- **Geschlecht im Feld „grund“**: Das Feld gehört dem Hauptprogramm (`belegung/zimmerplan.py`), das nicht geändert
  wird. Die neue Oberfläche liest das Geschlecht jetzt nur noch an EINER benannten Stelle
  (`belegung_felder.geschlecht`: eigenes Feld zuerst, dann „grund“ nur bei m/w, sonst geraten).

## Mängel per QR-Code melden – Microsoft Forms, anonym (neu in 1.28)

**Ablauf:** QR-Etikett am Zimmer → Handy öffnet das Forms-Formular mit schon eingetragener Zimmernummer → die Antwort
landet in der Excel-Datei von Forms (OneDrive) → INNternat liest sie alle 5 Minuten → „Defekte Zimmer“ zeigt sie oben
unter **„Neu per QR-Code“**, „Heute“ hat eine Aufgabe dazu, und jeder PC bekommt einmal eine Windows-Meldung. Ein Mangel
entsteht erst mit **„Übernehmen“** (den QR-Code kann jeder scannen) – mit Rückgängig.

**Einrichten (einmal, Zimmer & Haus → Defekte Zimmer → QR-Codes):**
1. In Forms ein Formular anlegen: „Jeder kann antworten“ (anonym), Fragen *Zimmer* (Text), *Art* (Auswahl, optional)
   und *Beschreibung* (Text, lang). Oben „Vorausgefüllte Antworten aktivieren“, dann „… → Vorausgefüllte URL
   abrufen“, bei *Zimmer* `ZIMMER` eintragen, Link kopieren und in INNternat einfügen (gilt für alle PCs). Je Etikett
   ersetzt INNternat `ZIMMER` durch die Zimmernummer. Ohne Platzhalter öffnen alle Etiketten dasselbe Formular.
2. „Antworten → In Excel öffnen“: Die Datei liegt in OneDrive. Ihren Pfad (Umschalt + Rechtsklick → „Als Pfad
   kopieren“) auf EINEM PC eintragen – je PC gespeichert, weil der OneDrive-Pfad je Benutzer anders ist. Die
   Meldungen liegen danach im Datenordner, alle PCs sehen sie.
3. Etiketten drucken: erst „Probe: 1 Etikett“ mit dem Handy testen, dann je Haus oder alle (A4, 12 je Seite).

**Einlesen:** Spalten werden deutsch/englisch erkannt (ID, Startzeit, Fertigstellungszeit, Zimmer…, Art…,
Beschreibung…; heißen die Fragen anders, gelten die übrigen Spalten als Art/Beschreibung). Jede Antwort zählt genau
einmal (Forms-ID + Startzeit). Die Datei wird vor dem Lesen kopiert (OneDrive/Excel halten sie offen) und nur gelesen,
wenn sie sich geändert hat. Zimmer: „2-408“, „Zimmer 2408“, „2/408“ … – nicht erkannt → in der Zeile wählen. Die
Mangelart wird aus dem Text vorgeschlagen (Heizung, Wasser, Licht, Fenster, Schimmel …) und ist änderbar; dringende
Arten färben die Aufgabe auf „Heute“ rot. Der Mangel bekommt die Notiz „QR-Meldung 19.11. 08:01: …“.

**QR-Codes ohne Zusatzpaket:** `modern/qr_kern.py` erzeugt die Codes selbst (ISO 18004, Byte-Modus, Fehlerkorrektur
M, Versionen 1–20, Maskenwahl nach Strafwert) als SVG – gestochen scharf im Druck. Die Tests lesen jeden Code mit einem
unabhängigen Decoder zurück (Format-BCH, Zickzack, Reed-Solomon-Syndrome) und prüfen veröffentlichte Referenzwerte.
Das QR-Symbol im Menüband ist selbst gezeichnet (kein Fluent-Symbol vorhanden).

## Sicherer Start: Doppelstart, Python-Version, Startfehler sichtbar (neu in 1.27)

- **Lebenszeichen:** Das laufende Programm schreibt alle 10 Sekunden `laeuft.json` in den lokalen Ordner
  (`%LOCALAPPDATA%\INNternat`): Prozess, Zustand (startet/bereit/fehler), Zeit, Port, Version. Beim Beenden wird die
  Datei gelöscht; nach einem Absturz gilt sie sofort (Prozess weg) bzw. spätestens nach 35 Sekunden als verwaist.
- **Kein Doppelstart auf demselben PC:** „INNternat starten.bat“ fragt vor dem Start `start_pruefen.py vorher`. Läuft
  INNternat schon, öffnet sich im Browser-Modus das vorhandene Fenster noch einmal; im eigenen Fenster erscheint der
  Hinweis „schon geöffnet – bitte in der Taskleiste anklicken“. Beim Start mit Windows (`--minimiert`) still.
  `app.py` prüft dasselbe noch einmal, bevor es NiceGUI lädt (zwei schnelle Doppelklicks). Mehrere PCs dürfen
  weiterhin gleichzeitig arbeiten – dafür gibt es die Schreibsperre im Datenordner.
- **Python-Version:** unter 3.11 Abbruch mit klarer Meldung (Python 3.13 installieren, Umgebung löschen); neuer als
  3.13 nur ein Hinweis.
- **Startfehler sichtbar:** Bisher startete pythonw unsichtbar – scheiterte der Start, passierte einfach nichts.
  Jetzt wartet `start_pruefen.py nachher` bis zu 90 Sekunden auf „bereit“. Bricht das Programm ab (z. B. fehlendes
  Paket), erscheint ein Meldungsfenster mit dem Fehler, dem Pfad des Protokolls und dessen letzten Zeilen.
- Die Startprüfung braucht nur die Standardbibliothek (`modern/start_kern.py`) und läuft in Sekundenbruchteilen.
  Gilt auch für `modern_ui\Start.bat`.

## Prüfbericht 1.22: Prognose am Monatsende, Mehrplatz-Sperre, Kleinigkeiten (neu in 1.26)

- **Prognose am Monatsende:** Fiel der Stichtag auf den letzten Tag eines Monats (z. B. 31.10.), begann die
  Belegungsprognose einen Monat zu früh – der laufende Monat stand doppelt, alle folgenden Monate waren um einen
  verschoben. Die neue Oberfläche korrigiert das zur Laufzeit (`prognose_fix_kern`, eine Zeile in `berechne` und
  `_gesamt`): der erste Prognosemonat ist der Monat des Tages NACH dem Stichtag. Das Hauptprogramm bleibt
  unverändert; wird es später selbst korrigiert, greift der Ersatz nicht mehr (ein Test prüft beides). Der Rechenweg
  zählt den Horizont H ebenso.
- **Mehrplatz – lesen, prüfen und speichern in EINER Sperre:** „Optimieren übernehmen“ prüft die Vorschläge auf dem
  frischen Stand noch einmal und übernimmt nur die, die noch gelten (Hinweis „… übersprungen“). Mail- und
  Buchungsübernahme der Assistenz sowie 11 weitere Aktionen (Eintragen, Rücknahmen, ZKL, Strittig klären, Reinigung,
  Facility, Schlüssel) laden den Stand jetzt innerhalb der Sperre. Ein Test durchsucht den Quelltext und schlägt an,
  sobald eine Funktion lädt und speichert, ohne die Sperre zu halten.
- **Sperre gehärtet:** Wird eine scheinbar verwaiste Sperre übernommen und stellt sich als lebend heraus, wird sie nie
  mehr gelöscht, auch wenn das Zurücklegen scheitert. **Fencing:** Vor und nach jedem Schritt prüft das Programm, ob
  die Sperrdatei noch ihm gehört; hat ein anderer PC sie inzwischen übernommen, wird der Schritt zurückgerollt –
  „Ein anderer PC hat inzwischen gespeichert – bitte neu laden und den Schritt wiederholen.“
- **Kleinigkeiten:** Wochenblatt-Dateiname mit ISO-Jahr (KW 1 Ende Dezember), Heute-Karte „Freie Zimmer nach Planung
  – nächste 5 Wochen“ mit Verweis „alle 12 Wochen“, Druckansichten in `%TEMP%\INNternat_Druck` und nach 24 Stunden
  gelöscht, `modern_ui.log` rotiert (5 × 2 MB), Suche zeigt freie Zimmer mit Zimmersymbol.

## Rechenweg der Teilnehmer-Prognose (neu in 1.25)

*Maßnahmen → Teilnehmer-Prognose → ƒx Berechnung* (Planung und Leitung) zeigt jetzt den genauen Rechenweg für den
Planwert-Monat (in 6 Monaten), für die gewählte Art oder alle Maßnahmen – mit den Werten, die das Modell gemessen hat:
1. Datenbasis (Aufenthalte, heute in der Maßnahme, Stichtag),
2. wer heute da ist und wie lange er bleibt: Kaplan-Meier-Verbleibskurve je Art (Formel, Fälle, vorzeitige Abgänge,
   Verbleib nach 30/90/180 Tagen, vorzeitige Abgangsquote) und planmäßige Enden laut Pivot,
3. fest angemeldet (künftige Eintritte im Pivot, mit Datum),
4. Übergänge aus Assessment und Vorbereitung (Quote, Fallzahl, Wartezeit, offene Fälle, Szenario, Startwellen),
5. weitere Zugänge aus der Erfahrung (Rate je Kalendermonat, Poisson, gemeinsamer Jahresfaktor mit σ, Kappe),
6. Simulation (1000 Läufe: Mittel als Summe der vier Herkünfte, Median, 80-/95-%-Spanne – und warum Mittel und Median
   abweichen),
7. Ergebnis (Planwert, davon bekannt, erwartet dazu).

## RVL und RVT getrennt, „angemeldet + erwartet“ (neu in 1.24)

- **RVL und RVT sind eigene Gruppen** in der Maßnahmen-Prognose (vorher eine gemeinsame Gruppe „RVL / RVT“).
  Gespeicherte Zuordnungen „RVL / RVT“ werden automatisch übernommen (RVT → RVT, sonst RVL). In der
  Teilnehmer-Prognose waren beide schon getrennte Arten.
- **Künftige Zahlen zeigen, was davon angemeldet ist:**
  - *Neuanmeldungen:* Beim Darüberfahren „8 + 12 = 20“ (angemeldet + erwartet); im hellen Balken der Erwartung steht
    kräftig der Teil „davon angemeldet“. Angemeldet = schon gebucht bzw. im laufenden Kurs begonnen (Maßnahmen-Pivot);
    erwartet = Nachbuchung nach den Vorjahren. Ebenso in der Tabelle für den Wirtschaftsplan.
  - *Teilnehmer-Prognose → nur Zugänge:* „X fest angemeldet + Y erwartet = Z“ je Monat und der Balken „davon fest
    angemeldet“. Fest angemeldet = künftige Tage im Maßnahmen-Pivot; erwartet = Übergänge aus Assessment/Vorbereitung
    und Erfahrung der letzten 3 Jahre.

## Suche nach Zimmerwechsel, Rechenweg der Prognose, Diagramm-Optionen geprüft (neu in 1.23)

**Suche (Strg+K) nach einem Zimmerwechsel:** Gezeigt wird nur noch das aktuelle Zimmer. Das alte steht als Hinweis
„vorher in … bis …“ daneben. Vorher erschien die Person zweimal, wenn der Wechsel nur im Gebäudeplan stand (zwei
Belegungsteile ohne Umzugs-Eintrag), und zusätzlich als „früher in …“ aus der Historie. Ehemalige Bewohner, die nicht
mehr im Haus sind, bleiben wie bisher findbar.

**ƒx Berechnung = genauer Rechenweg** (Belegungsprognose, für jeden Prognosemonat; auch beim Klick auf einen Monat):
1. Datenbasis (Monatsmittel, letzte 12 Monate mit Werten),
2. Modellwahl im Rückwärtstest (alle Modelle mit mittlerem absolutem Fehler),
3. Zerlegung des gewählten Modells mit den echten Zahlen – Saisonprofil (Niveau, Saisonindex) bzw. Holt-Winters
   (α, β, γ, φ, Niveau, Trend, Saison, Σφ),
4. gebuchter Bestand als Untergrenze bzw. laufender Monat (Ist-Tage + Rest),
5. Band: Fehlerverteilung (N, k80/k95 als Quantile, Mittelwert, Standardabweichung, Vergleich mit Normalverteilung,
   Probe der Abdeckung),
6. bei „Gesamt“: Kovarianz und Korrelation der Standortfehler je Paar und der Vergleich mit unabhängigen Standorten,
7. Ergebnis mit Kontrolle gegen die Werte im Diagramm.
Gerechnet wird mit denselben Funktionen wie im Hauptprogramm (nur lesend) – die Zahlen stimmen mit dem Diagramm überein.

**Diagramm-Optionen – nur, was wirkt:** Jede Option im *Diagrammentwurf* wurde auf jeder Seite im Browser geschaltet und
mit dem Diagramm vorher/nachher verglichen. Daraus:
- „Diagrammentwurf“ fehlt auf Seiten ohne Diagramme (Engpässe, Vorhaben, Grundlagen).
- „Anteile“ nur bei Belegung und Maßnahmen; Ring/Kreis und 100 %-Säulen/-Fläche sind jetzt **getrennt** wählbar
  (vorher stellte „Ring“ den Verlauf stillschweigend auf Säulen zurück).
- „Darstellung“ (Karte/Klassisch/Einfach) nur bei Belegung, Prognose, Maßnahmen; „Diagrammtyp“ nicht im Cockpit
  (das hat seine eigene Gruppe).
- „95 %-Band“ und „Backtest“ nur in der Prognose; das 95-%-Band ist an und lässt sich in jeder Darstellung abschalten.
- „Datenbeschriftungen“ wirken jetzt auch bei Säulen und Diagrammen ohne eigene Beschriftung (nicht bei Maßnahmen –
  dort stehen die Werte immer an den Säulen).
- „Datenpunkte“/„Linien glätten“ auf reinen Säulen-Seiten nur, wenn der Diagrammtyp Linie oder Fläche ist.

## Vorjahresvergleich je Tag, Prognose ab dem Stichtag (neu in 1.22)

*Belegungsprognose → Vorjahr*:
- **Prognose ab dem Stichtag:** Die Ist-Linie läuft bis zum letzten Tag mit Daten (z. B. 13.11. mit dem echten Wert
  des Tages); dort beginnt die Prognose – mit Spanne 0, denn der Wert ist bekannt – und läuft zu den Monatswerten der
  Prognose. Vorher begann sie am Monatsanfang, obwohl der halbe Monat schon feststand.
- **Tageswerte beim Überfahren:** Die Achse hat jetzt jeden Tag. Der Tooltip zeigt für den Tag: belegt (Ist) bzw.
  Prognose mit 80-%- und 95-%-Spanne, das Vorjahr **am gleichen Wochentag** (52 Wochen früher, wie die Kachel
  „Aktuelle Belegung“), das Vorvorjahr, die Differenz und das Monatsmittel.
- **95-%-Band** auch im Vorjahresvergleich (wie im Trend: in der Karte immer, in „Klassisch“ nach Einstellung).
- Die Linien bleiben ruhige Monatsmittel (zur Monatsmitte), damit der Vergleich lesbar bleibt; Klick auf einen Tag
  zeigt die Werte und ƒx seines Monats.

## Austausch: Zimmerplanung kommt an (neu in 1.21.1)

Beim Einlesen einer Austauschdatei blieb geänderte Zimmerplanung oft beim alten Stand: Jede Abweichung galt als
**Konflikt**, und ohne Häkchen bleibt bei einem Konflikt der eigene Stand. Beim „Ganzen Stand exportieren“ war das bei
jeder abweichenden Zuweisung der Fall – auch wenn die andere Seite gar nichts geändert hatte.
- **Weniger Konflikte:** Das Einlesen sieht jetzt auch im eigenen Gedächtnis nach (Stand nach dem letzten Austausch).
  Wurde ein Eintrag hier seitdem nicht geändert, gilt die Datei. Konflikt nur noch, wenn beide Seiten geändert haben
  oder es noch keinen gemeinsamen Austausch gab.
- **Alle Konflikte auf einmal:** In der Vorschau „Alle … Konflikte aus der Datei übernehmen“ bzw. „Alle: meinen Stand
  behalten“ (auch im Fenster für das alte Programm). Die Meldung danach nennt, wie viele Konflikte beim eigenen Stand
  blieben.
- **UWT reisen mit:** UWT-Blöcke, Klassenübersicht mit DZ-Liste und der Schalter „Doppelzimmer einzeln“ werden jetzt mit
  übertragen – vorher sah die andere Seite gespeicherte UWT-Zimmer nicht, wenn ihr die UWT-Liste fehlte.
- Beide Seiten brauchen 1.21.1: Ältere Versionen lehnen eine Datei mit den neuen Bereichen ab („bitte Programm
  aktualisieren“), ohne etwas zu ändern.

## Doppelzimmer einzeln vergeben (neu in 1.21)

Stimmt die DZ-Liste einer UWT-Klasse nicht (wer mit wem im Doppelzimmer wohnt), gibt es in *Anreisen → Zuteilen* im
Menüband (Gruppe „Zuteilen“) den Schalter **Doppelzimmer einzeln** – er erscheint nur bei Anreisen mit UWT und gilt
nur für diesen Anreisetag:
- **An:** Jede UWT-Person dieser Anreise wohnt allein (wie „allein“ in der DZ-Liste): Einzelzimmer bevorzugt, sonst
  ein Doppelzimmer für sich allein. Schon gespeicherte Paare werden aufgelöst – die erste Person (nach Namen) behält
  das Zimmer, die zweite steht danach „ohne Zimmer“ mit Vorschlag. **Alle übernehmen** gibt ihr ein eigenes Zimmer.
- **Aus:** wieder laut DZ-Liste; gespeicherte Zimmer bleiben. Zurück zu den alten Paaren mit **Rückgängig**.
- Gespeichert im Datenordner (`importe/modern_dz_einzeln.json`), alle PCs im Netzwerkordner sehen dasselbe.
- Das alte Programm kennt den Schalter nicht – dort gilt weiter die DZ-Liste.

## Austauschdatei im Export-Ordner (neu in 1.20.1)

*Datei → Importieren → Meine Änderungen exportieren* speichert die Austauschdatei jetzt im Export-Ordner (Standard:
`Daten\Exporte` neben dem Ordner `Programm`; wurde im alten Programm ein anderer Export-Ordner gewählt, dieser).
Danach öffnet sich der Explorer mit der Datei markiert, und die Meldung nennt den vollständigen Pfad. Vorher wurde die
Datei als Browser-Download angeboten – im Programmfenster sind Downloads aber gesperrt, die Datei kam dort nicht an.

## Cockpit ersetzt das alte Cockpit · Diagramm verständlich · Zugänge zum Starttermin (neu in 1.20)

**Cockpit:** Das neue Cockpit ist jetzt *das* Cockpit (Steuerung → Cockpit). Das alte Übersichts-Cockpit ist entfernt;
alte Lesezeichen („Cockpit (neu)“, „Übersicht“) führen automatisch hierher.

**Diagramm verständlich, im Menüband einstellbar** (Gruppe „Diagramm“ im Reiter Cockpit):
- **Freie Betten** (Standard): je Monat eine Säule mit den freien Betten nach Abzug von defekten Zimmern und angehakten
  Baustellen. Dunkel = frei auch im ungünstigen Fall (8 von 10), hell = zusätzlich frei, wenn es wie erwartet kommt,
  rot unter der Null = so viele Betten fehlen. Je höher die Säule, desto besser passt eine Renovierung in den Monat.
- **Bedarf & Decke**: die bisherige Detailsicht (Bedarf von unten, verfügbare Betten von oben), mit verständlichen
  Reihennamen („schon gebucht“, „noch erwartet“, „ungünstiger Fall (8 von 10)“).
- **Unsicherheit zeigen** an/aus, **Achse ab 0** (nur Bedarf & Decke).
- Unter dem Diagramm steht ein „So lesen“-Satz zur gewählten Ansicht. Die Maus auf einem Monat zeigt einen Klartext statt
  einer Liste aller Reihen: erwartet belegt, davon gebucht, ungünstiger Fall, verfügbar (mit Abzügen), frei.
- Vorschau beim Überfahren und Wenn-dann funktionieren in beiden Ansichten.

**Teilnehmer-Prognose: Zugänge in Hauptmaßnahmen wieder zum Starttermin.** Warum es falsch aussah:
1. Seit 1.12 wirkt der Diagrammtyp aus „Diagrammentwurf“ auf alle Diagramme. Mit „Linie“ + „glätten“ wurden die Zugänge
   je Monat zu einer weichen Kurve – Zählwerte je Monat bleiben jetzt immer Säulen.
2. Die Simulation hat Zugänge aus der Pipeline (Assessment, Vorbereitung) mit zufälliger Wartezeit über die Monate
   verteilt. Jetzt erkennt das Programm aus den eigenen Daten, welche Maßnahmen-Arten feste Starttermine haben
   (mindestens 85 % der Eintritte der letzten 3 Jahre in höchstens 3 Monaten, mindestens 8 Fälle), und schiebt
   Zugänge dieser Arten auf den nächsten Starttermin. Arten mit freiem Start (z. B. IBTZ) bleiben verteilt.

## Wenn-dann im Cockpit (neu in 1.19)

- Unter „Decke gegen Bedarf“: Monat wählen – oder im Diagramm auf den Monat klicken –, Belegung eintragen, Enter (oder
  „Rechnen“). Kacheln, Karten und Diagramm rechnen dann mit dieser Annahme: Der Punkt erscheint violett („wenn 115“),
  der bisherige Planwert als gepunktete Linie „ohne Wenn-dann“, darunter ein Satz („Wenn im März 115 statt 60 belegt
  sind → erwartet Juni … · knappster Monat …“). „Aus“ schaltet es ab. Gespeichert wird nichts.
- Rechnung: Die Abweichung klingt Monat für Monat ab, so schnell wie es die eigene Belegungsgeschichte zeigt
  (Beharrung ρ = wie stark eine Abweichung vom Monatsmittel im Folgemonat noch da ist; 0,3–0,95, ohne genug Geschichte
  0,8). erwartet' = erwartet + Abweichung · ρᵏ; die Spanne ist im angenommenen Monat 0 und wird danach wieder breiter
  (· √(1 − ρ²ᵏ)). Unter das fest Gebuchte geht es nicht. Keine neue Simulation – dieselbe Prognose, bedingt verschoben.
- Ist Wenn-dann an, steht am Satz für die Vorlage ausdrücklich „gerechnet mit der Annahme …“.

## Stand in einer Zeile und Vorschau im Cockpit (neu in 1.17 und 1.18)

- **1.17 – Stand:** Statt drei Spalten (Entscheidung, Umsetzung, Finanzen) zeigt „Vorhaben“ eine Leiste
  Vorschlag → Freigegeben → Beauftragt → In Umsetzung → Abgerechnet. Sie wird aus den drei Angaben **abgeleitet** – es
  wird nichts anders gespeichert, die Angaben pflegt man wie bisher im Vorhaben. Maßgeblich ist die weiteste erreichte
  Stufe; fehlt dabei eine frühere (z. B. beauftragt, aber nicht freigegeben), steht „⚠ Freigabe fehlt“ darunter
  (ebenso „⚠ Rechnung fehlt“). Die drei Einzelwerte stehen als Tooltip an der Leiste. Im Cockpit zeigen vorgemerkte
  Karten den Stand von „Renovierung <Jahr>“, die Details die ganze Leiste.
- **1.18 – Vorschau:** Fährt man im Cockpit mit der Maus über eine Karte, zeigen die Kacheln gestrichelt, was sich
  ändern würde – „Wenn dazu …“ bzw. „Wenn weg …“: Baubudget (mit Rest oder „über Budget“ in Rot), Möbel-Antrag,
  knappster Monat (nur bei echter Änderung) und Umzüge. Das Diagramm zeigt die Baustelle gestrichelt (orange = käme dazu,
  grün = würde frei) und die verfügbaren Betten als gestrichelte Linie; fehlende Betten werden rot. Die Seite wird dafür
  nicht neu aufgebaut (Antwort in ca. 0,1 s); beim Verlassen der Karte ist alles wieder wie vorher.

## Cockpit (neu) – Stufe 1 (neu in 1.16)

Zusätzliche Ansicht unter Auswertung → Steuerung ▾ → **Cockpit (neu)**; alle bisherigen Seiten bleiben (die Nummer
1.15 ist für die Challenge-Punkte reserviert).
- **Oben vier Kennzahlen:** Baubudget (verplant, Spanne, Rest, offener A-Bedarf), Möbel-Antrag, knappster Monat (freie
  Betten nach oberer Spanne), Umzüge.
- **Links Karten** für jede Renovierung des Planjahres – vorgemerkt, Vorschlag der gewählten Variante und weitere Etagen
  mit Bedarf. Haken = im Plan. Bei ganzen Etagen schiebt ◄ ► den Monat (nur mögliche Monate; Ausweichprüfung je Monat
  einmal vorgerechnet). Die Karte zeigt Kosten mit Spanne und Herkunft, die Reserve im Monat und die Umzüge; „Details“
  klappt Bedarf, Kosten-Herleitung und die 12 Monate (grün ohne Umzüge, gelb mit, durchgestrichen nicht möglich) auf.
  Kampagnen (Einzelzimmer, nur Möbel) nutzen Leerstand und behalten ihren Termin.
- **Rechts „Decke gegen Bedarf“:** von unten fest gebucht, erwartet und obere Spanne, von oben defekte Zimmer und
  Baustellen; rot, wo es nicht reicht. Darunter der Satz für die Vorlage.
- Jeder Klick wirkt sofort (nur Addieren). Gespeichert wird erst mit **Übernehmen (vormerken)** – ein Schritt,
  Rückgängig möglich. Gibt es Vormerkungen, sind nur diese angehakt.
- Noch nicht in Stufe 1: Vorschau beim Überfahren, Nachfrage-Schalter, Maßnahmen-Hebel, Wenn-dann im Diagramm,
  andere Vorhaben als Karten (sie zählen im Baubudget schon mit).

## Rechenkern Steuerung: fünf Korrekturen (neu in 1.14)

- **Kostenspanne:** Unsicherheiten werden nicht mehr einfach addiert. Die Hälfte wirkt gemeinsam (gleicher
  Rahmenvertrag, gleiche Preissteigerung), der Rest gleicht sich teilweise aus:
  Spanne² = (Σ 0,5·uᵢ)² + Σ 0,75·uᵢ². Eine einzelne Position behält ihre Spanne; Summen werden ehrlich schmaler.
- **Rangfolge A vor B vor C:** Vorher wurden die Gewichte 100/10/1 addiert – elf B-Zimmer schlugen ein A-Zimmer.
  Jetzt wird der Reihe nach verglichen (erst Bau-A, dann B, dann C, danach Möbel). Einzelzimmer werden erst nach Klasse,
  dann nach Bedarf je € gewählt. Passt A-Bedarf nicht ins Baubudget, steht es als Hinweis an der Variante
  („… rutscht ins nächste Jahr“); C ist nur dabei, wenn für A und B kein passender Rest mehr da war. Etage/Zimmer
  komplett zählen auch für den Möbel-Bedarf.
- **Szenario wirkt auch auf die Pipeline:** „wirtschaftlich schwach/gut“ ändert jetzt auch die Übergangsquote aus
  Assessment und Vorbereitung (gleiche Kostenträger), nicht nur die übrigen Zugänge. Der heutige Bestand bleibt gleich.
- **Defekte Betten in der Engpassprüfung:** Bei der Wahl des Bau-Monats zählen nicht bewohnbare Zimmer jetzt als
  fehlende Kapazität (vorher nur die Baustellen). Die Option „Reserve-Etagen nicht renovieren“ bleibt, wie sie war
  (bewusste Wahl, standardmäßig aus).
- **Abgleich der beiden Prognosen** (Steuerung → Grundlagen): je Monat Bettenprognose gegen Teilnehmer-Prognose ×
  Internatsanteil. Markiert, wenn der Unterschied größer ist als die halbe 80-%-Spanne, mindestens 10 % bzw. 2 Plätze;
  dann auch als Warnung im Cockpit.

## Symbole aus einem Guss – keine Dopplungen mehr (neu in 1.13)

- Alle Menüband-Knöpfe (166 verschiedene, über alle Registerkarten und Seiten) wurden erfasst und geprüft. Kein Symbol
  steht mehr im selben Menüband für zwei verschiedene Dinge (vorher 7 Fälle), und Fehlgriffe anderswo sind behoben:
  Termine (eigener Kalender statt „geplant“), offen (Uhr), ohne Zimmer (Person mit Fragezeichen), mit Zimmer (Haus mit
  Haken), Personen (Personenliste), Notfallliste (Person mit Warnung statt „Handlungsbedarf“), Budget (Geld),
  Annahmen & Angebote (Rechner), Grenzen ändern (Lineal), Werte eingeben (Zahlenfeld), Excel (Tabelle mit Pfeil wie
  Export), Entscheidungsvorlage (PDF), Aufräumen (Archiv statt Besen), Arten zuordnen (mehrere Etiketten statt Legende),
  Prüfbericht (Dokument mit Haken statt Facility-Check), Neuanmeldungen (Person mit Pfeil statt „Person hinzufügen“),
  Vorschau 6 Wochen, Mangelart (Schlüssel mit Zahnrad statt „mit Mangel“), Letzte Woche/Letzter Monat/Nächste 3 Monate
  unterscheidbar.
- Alles bleibt Microsoft Fluent 2 (MIT), zweifarbig: Kontur Slate, Fläche in der Bedeutungsfarbe. Neue Symbole stammen
  aus dem offiziellen Paket, keine erfundenen Namen (ein Test prüft jede Zuordnung und jeden Knopf im Code).

## Zeitplan lesbar, Diagrammtyp für alle Diagramme, Zurück nach einem Sprung (neu in 1.12)

- **Zeitplan (Gantt) in Steuerung → Vorhaben / Zeitplan:** höhere Zeilen, zeitlich sortiert. Jeder Balken trägt Zeitraum
  und Zimmerzahl („10.06.–24.06. · 3 Zi.“) – im Balken, wenn er breit genug ist, sonst daneben. Titel, Zimmerzahl, Art und
  Kosten stehen ungekürzt links („Bau 20 T€ · Möbel 8 T€ = 28 T€“, kein „Bau 0 T€“ mehr). Legende mit kleinen Mustern.
- **Diagrammentwurf → Diagrammtyp gilt jetzt für jedes Diagramm.** Neu „Automatisch“ (Standard): jedes Diagramm in
  seiner eigenen Form. „Linie“ und „Fläche“ stellen auch Säulen-Diagramme um (z. B. Teilnehmer je Maßnahme, Ist und
  erwartet – erwartet gestrichelt), „Säulen“ alle Verläufe. Anteile (100 %) und Unsicherheitsbänder bleiben, wie sie sind.
  Auch Elemente (Datenpunkte, Beschriftungen, Gitter, Legende) wirken überall. Wer bisher „Linie“ eingestellt hatte (das
  war der Standard), hat jetzt „Automatisch“.
- **Zurück nach einem Sprung:** Von Belegungsprognose → „Teilnehmer je Maßnahme“ steht vorne im Menüband die Gruppe
  „Zurück“ mit „Belegungsprognose“. Der Wechsel-Knopf heißt auf beiden Seiten gleich („Belegungsprognose“ /
  „Teilnehmer je Maßnahme“, Gruppe „Wechsel“).

## Zimmerfilter in der Übersicht (neu in 1.11)

- Zimmer & Haus → Übersicht hat im Menüband wieder den Knopf **Filter** (mit Anzahl gesetzter Filter):
  Einzelzimmer (neu), Doppelzimmer, Tier, Bad über Flur, Mängel, Renoviert, Boden, Gruppe usw. – dieselben Filter
  wie in der Zimmerliste.
- Passende Zimmer bleiben farbig, alle anderen werden ausgegraut. Über den Häusern steht „Gefiltert: … – N Zimmer
  passen, davon X frei am TT.MM.JJJJ" mit „Filter aus". „Zurücksetzen" löscht auch die Zimmerfilter.
- **Gewählter Tag gilt auch beim Buchen:** Blättert man in der Übersicht in die Zukunft (z. B. 10.12.) und legt über
  die Zimmerkarte eine Person an, ist der 10.12. als Anreise vorbelegt (Abreise 4 Wochen später). Ebenso „Auszug am"
  und der Tag bei Reinigung. Liegt der gewählte Tag in der Vergangenheit, bleibt es bei heute.

## Vormerkungs-Mails aus Outlook: Tabellen mit Leerzeilen (neu in 1.10)

- **Behoben:** Kommt die Tabelle aus Outlook als einzelne Absätze (Name, Zimmer, Zeitraum je in eigener Zeile, mit
  Leerzeilen dazwischen), wurde nur eine Person erkannt. Jetzt werden zu jedem Zeitraum die Zellen davor gesucht –
  unabhängig von Leerzeilen – und jede Buchung erkannt.
- Text aus Outlook wird vorher vereinheitlicht: geschützte Leerzeichen, besondere Bindestriche (z. B. „04. ‑ 06.12.“),
  Windows-Zeilenenden.

## Mails mit mehreren Gästehaus-Vormerkungen (neu in 1.09)

- **Listen-Mails** wie vom Kundenmanagement („Hr. Vorname NACHNAME, Zusatz · 2 DZ · 04. - 06.12.2026“, je Zeile eine
  Buchung) werden jetzt erkannt – auch wenn Outlook die Tabelle Zelle für Zelle untereinander liefert. Je Buchung:
  Name (Nachname in Großbuchstaben wird erkannt, Anrede Hr./Fr.), Zusatz (Firma, Bereich, Anschrift), Zimmer (EZ/DZ,
  Anzahl), Zeitraum (auch „04. - 06.12.2026“ und „…12.26“).
- **Fest oder vorgemerkt** aus dem Begleittext („… sind fix“, „… melden sich noch“); „letzterer … kurzfristig“ wird
  als Hinweis an die zuletzt genannte Buchung gehängt. Bei „Zimmer für 5 - 6 Gäste, EZ o. DZ“ wird die größte Zahl
  vorgemerkt und auf die offene Zimmerzahl hingewiesen.
- **Vorschlag je Buchung:** Gäste anlegen (je Zimmer), Zimmer reservieren – gemeinsam vorgeschlagen, damit sich die
  Buchungen keine Zimmer wegnehmen –, bei Vormerkungen eine Wiedervorlage „Bestätigung abwarten“. „Alle angehakten
  umsetzen“ führt alles in EINEM Schritt aus (Rückgängig nimmt alles zurück), im Posteingang steht je Buchung ein
  Eintrag.
- Einzelne Mails (z. B. zusätzliche Unterbringung) laufen wie bisher; Fließtext wird nie als Liste gelesen.

## Maßnahmen-Auswahl wirkt wieder, eigene Skala als Standard (neu in 1.08)

- **Behoben:** Die Auswahl im Menü „Auswahl“ (z. B. nur KBM) wurde nicht übernommen – es blieben alle Maßnahmen
  sichtbar. Ursache: Die Übernahme wurde angestoßen, aber nie ausgeführt (asynchroner Aufruf ohne Abwarten). Ein neuer
  Test prüft alle Module auf diesen Fehler.
- **Eigene Skala ist Standard** und steht oben, gleiche Skala darunter.
- Ist nur eine Maßnahme gewählt, zeigt eine Kachel „Entwicklung“ statt zweimal derselben Maßnahme.

## Menüband „Maßnahmen“ einheitlich wie Office 365 (neu in 1.07)

- **Gruppe „Ansicht“ immer links und gleich:** Neuanmeldungen, Teilnehmer-Prognose, Prüfbericht als große zweifarbige
  Knöpfe (die gewählte hellblau). Der Text „Auswertung · Maßnahmen“ springt nicht mehr hinein.
- **Filter als flache Office-Felder** statt Optionspunkte (22 px, gewählt hellblau mit blauer, fetter Schrift), je
  Ansicht unter EINER Unterschrift: *Filter & Fokus* (Maßnahme, Planung/Leitung, Teilnehmende/Zu-/Abgänge) bzw.
  *Darstellung & Zeitraum* (Auswahl, Startwelle/Monat, Diagramm, Skala, Jahre) – mit dezenten Trennstrichen.
- **Pflege und Wechsel direkt dahinter:** *Pflege & Zuordnung* bzw. *Kontingente & Pflege* (Geplante Plätze – Sitz,
  grün; Szenarien; Arten zuordnen – Etikett, amber; Aufräumen – Besen, orange) und *Wechsel* (Internats-Belegung –
  Gebäude mit blauem Pfeil).
- Symbole können jetzt ein kleines zweites Zeichen tragen (Trend-Pfeil, Filter, Wechsel-Pfeil). Große Knöpfe haben
  überall 68 px Inhaltshöhe; flache Auswahlfelder gelten in allen Seiten-Bändern.

## Teilnehmer-Prognose: nur Zugänge / nur Abgänge, Kurznamen, veraltete Maßnahmen aufräumen (neu in 1.06)

- **Umschalter Teilnehmende ⇄ nur Zugänge ⇄ nur Abgänge** (Planung und Leitung): je Monat – links das Ist, rechts der
  erwartete Wert (Leitung mit „sehr wahrscheinlich“-Band), dazu die Summen für die nächsten 3, 6 und 12 Monate (bei
  Zugängen „davon schon fest angemeldet“) und je Maßnahmeart. Zugänge und Abgänge kommen aus denselben 1000
  durchgerechneten Verläufen wie der Bestand: Bestand heute + Zugänge − Abgänge = Bestand später (je Verlauf geprüft).
- **Kurznamen:** „Hauptmaßnahme KBM“ heißt in der Anzeige nur noch „KBM“ (die Zuordnung bleibt unverändert).
- **Maßnahmen aufräumen** (Menüband, auch bei den Neuanmeldungen): veraltete Maßnahmen abhaken – sie bleiben im Pivot
  gespeichert, zählen aber in keiner Prognose mehr; jederzeit wiederherstellbar. Sortiert nach letztem Kursstart, mit
  „alle seit über 2 Jahren ohne Start markieren“.
- **Menüband aufgeräumt:** Maßnahme als großer Knopf mit Menü, „Szenarien“ und „Maßnahmen aufräumen“ mit Symbolen in
  der Gruppe *Bearbeiten*; **„Belegung des Internats“ ganz rechts** in der Gruppe *Andere Sicht*, deutlich abgesetzt –
  der Knopf wechselt die Seite.

## Austauschdatei zwischen altem und neuem Programm, Neuanmeldungen je Monat (neu in 1.05)

**Austausch mit dem anderen Programm** – wer mit dem alten, wer mit dem neuen Programm arbeitet, gibt seine Änderungen
als Datei weiter. Übertragen werden **Anreisen und Abreisen, Zimmerplanung, Umzüge und Zimmertausch, Mietverträge**
(dazu Geschlecht/Tier-Angaben, „UWT automatisch zugeteilt“ und Nichtanreisen). Örtliche Outlook-Erinnerungen bleiben,
wo sie sind.

* **Neues Programm:** *Datei → Importieren* (Daten & Import), Block „Austausch mit dem anderen Programm“:
  *Meine Änderungen exportieren* (Datei `INNternat-Austausch_neu_<Datum>.json` landet seit 1.20.1 im Export-Ordner – Standard `Daten\Exporte` –, der Explorer öffnet sich mit der Datei markiert),
  *Austauschdatei einlesen* (Vorschau, dann *Übernehmen*; mit Rückgängig), *Ganzen Stand exportieren* (falls eine
  Datei verloren ging).
* **Altes Programm:** im Programmordner `modern_ui\austausch\Austausch altes Programm.bat` doppelklicken (nutzt die
  Python-Umgebung des alten Programms; das alte Programm selbst bleibt unverändert). Vor dem Einlesen bitte das alte
  Programm schließen; die betroffenen Dateien werden vorher nach `Sicherungen\austausch_<Zeit>\` kopiert.
* **Prüfwerte:** jeder Eintrag und die ganze Datei tragen einen SHA-256-Prüfwert; eine beschädigte oder veränderte
  Datei wird abgelehnt, ohne etwas zu übernehmen.
* **Nur Änderungen, ohne Doppelarbeit:** jede Seite merkt sich den Stand des letzten Austauschs; exportiert wird, was
  seitdem neu, geändert oder entfernt ist (beim ersten Mal der ganze Stand).
* **Konflikte:** wurde derselbe Eintrag auf beiden Seiten verschieden geändert, wird nichts still überschrieben – in der
  Vorschau steht „hier“ und „Datei“, Sie entscheiden je Eintrag (Standard: eigenen Stand behalten; er geht beim nächsten
  Export zurück, so kommen beide Seiten zum selben Ergebnis).

**Neuanmeldungen je Monat:** Umschalter *je Startwelle ⇄ je Monat* (Auswertung → Maßnahmen). Vergangene Monate zeigen
das Ist; künftige Monate: schon gebuchte Kurse im Startmonat plus der Rest der Wellen-Erwartung, verteilt nach dem
Startmuster früherer Jahre – die Monate einer Welle ergeben zusammen genau die Wellen-Erwartung. „Auf einen Blick“
rechnet dann in Monaten (Vorjahresmonat, letzte 12 Monate).

## Mail-Erkennung nachgeschärft, Outlook-Mail sicher finden, Maßnahmen-Auswahl als Menü (neu in 1.04)

- **Mails wie „Zusätzliche Unterbringung UWTler Nachname, Vorname (TN-Nr.)“** werden jetzt vollständig erkannt:
  Art *Anmeldung* (statt *Hinweis*), Name aus dem Betreff, Gruppe UWT, Zeitraum mit Gedankenstrich
  („vom 08.02. – 26.02.2027“), „Anreise am Sonntag“ (Zimmer ab dem Sonntag davor, mit Hinweis zum Prüfen) und
  „… bestätigen?“ als Bitte um Bestätigung. Die Erkennung des Hauptprogramms bleibt unverändert; die neue Oberfläche
  ergänzt sie (`modern/mail_kern.py`).
- **„Diese Mail übernehmen“ findet die Mail zuverlässiger:** geöffnetes Mail-Fenster (auch wenn ein anderes Fenster
  vorn ist), sonst die markierte Mail – auch in der **Unterhaltungsansicht** und in freigegebenen Postfächern; Mails
  ohne Empfangszeit (z. B. Entwürfe) brechen nichts mehr ab.
- **Maßnahmen im Menüband:** statt vieler Auswahl-Chips ein großer Knopf **„Auswahl“** mit Zähler. Dahinter ein Menü
  mit Suche, „Alle“, „Nur Hauptmaßnahmen“ und Häkchen je Maßnahme (mit Art). Übernommen wird beim Schließen.
  „Geplante Plätze“ hat ein eigenes Symbol.

## Diagramme: kräftigere Linien, klare Farben, große Legende (neu in 1.03)

- **Linien dicker:** Ist 3,6 px, Prognose 3,2 px, Vergleichslinien 2,8 px (vorher 1–3 px).
- **Vorjahr und Vorvorjahr in eigenen Farben statt Grau:** aktuelles Jahr Petrol, Vorjahr Violett, Vorvorjahr Orange
  (gepunktet) – hell und dunkel mit genug Kontrast zum Hintergrund und deutlich voneinander verschieden; die
  Beschriftungen am Linienende in derselben Farbe.
- **Legende größer** in allen Diagrammen (auch UWTler, Mieter, Standorte …): Schrift 14 px, Farbzeichen 30 × 14 px,
  mehr Abstand; die Legende unter den klassischen Diagrammen ebenfalls größer und in den Linienfarben.
- **Typ „Fläche“:** nur die eigentlichen Werte werden Fläche, Vorjahr/Vorvorjahr bleiben Linien – nichts verschwimmt.

## Postfach unter den Aufgaben, Mails in Outlook öffnen, Standorte in einer Reihe (neu in 1.02)

- **Postfach auf „Aufgaben“:** Unter der gewählten Aufgabe stehen die neuesten 12 Mails des eingestellten
  Outlook-Ordners (z. B. „Internatsdienst“) – Zeit, Betreff, Absender, ungelesen.
- **Mails in Outlook öffnen:** Ein Klick auf eine Mail öffnet sie in Outlook im eigenen Fenster; „In Outlook“ zeigt
  den ganzen Ordner. Voraussetzung wie bisher: das klassische Outlook läuft (es wird nie gestartet). Ob die Mail danach
  als gelesen gilt, regelt Outlook wie bei jedem Öffnen dort. Sonst wird nichts gesendet, verschoben oder gelöscht.
- **Auswahlen im Menüband aufgeräumt:** vier Optionen (z. B. die Standorte) stehen in EINER Reihe, ab fünf in
  Spalten zu je drei – ohne Trennlinien dazwischen. Seiten-Bänder brechen nie mehr um, Hinweistexte umbrechen statt
  abgeschnitten zu werden.

## Alle Seiten im Office-Menüband, große Knöpfe, mehr Luft, „RIOS-Daten“ (neu in 1.01)

- **Alle übrigen Seiten** zeigen ihre Werkzeuge jetzt im Menüband-Reiter der Seite – als Office-Gruppen mit großen
  Fluent-Knöpfen (Knöpfe, Umschalter und Zähler-Kacheln der Seiten werden dort automatisch zu Band-Knöpfen).
- **Alle Menüpunkte groß** (Symbol 32 px, Text darunter) – auch Aufträge, Mails, Fragen & Zahlen, Vorschau 6 Wochen,
  Facility-Checks. Knöpfe bis 140 px breit, zweizeilige Beschriftung ohne Abschneiden.
- **Mehr Abstand:** Band und Seiten-Band gleich hoch (110 px), Gruppentitel mit Luft zum Rand, Abstand zwischen Text
  und Knöpfen. Ein automatischer Rundgang prüft alle Seiten hell und dunkel auf abgeschnittene Texte, Texte zu nah am
  Rand und Überlauf.
- Knöpfe ohne eigenes Symbol bekommen ein passendes (z. B. Heute / Dieser Monat / Dieses Jahr → Kalender).
- **„Firmenprogramm“ heißt jetzt „RIOS-Daten“** (Anreisen).

## Microsoft-Fluent-Symbole, Seiten-Werkzeuge als Office-Gruppen, Zeitstrahl-Filter (neu in 1.0)

- **Behoben – Belegung zeigte keine Diagramme mehr** (seit 0.97): Ein lokaler Import verdeckte in derselben Funktion den
  Modulnamen, Python brach ab. Ein neuer Test prüft jetzt ALLE Module auf dieses Muster.
- **Symbole aus Microsoft Fluent 2** („Fluent UI System Icons“, MIT-Lizenz, offline als SVG in `modern/symbole`):
  zweifarbig wie in Microsoft 365 – feine Kontur in Schiefergrau, darunter dieselbe Form zart in einer Bedeutungsfarbe;
  kompakte Knöpfe einfarbig. Eine Bibliothek, eine Strichstärke, kein Symbol doppelt je Registerkarte. Gewählt:
  Einfach = Glühbirne, Karte = Diagramm-Karte, Reserve = Batterie, Export = Tabelle mit Pfeil.
- **Seiten-Werkzeuge als Office-Gruppen** mit großen Knöpfen: Belegungsprognose (Ansicht · Teilnehmer · Ausgabe),
  Zimmer-Liste/Karten (Auswahl · Zustand am Tag · Suchen · Bearbeiten), Zuteilen (Anreise · Personen anzeigen ·
  Lage am Tag · Zuteilen), Zeitstrahl (Haus · Zeitraum · Zeilen · Filter · Zahlen).
- **Nichts springt, nichts wird abgeschnitten:** Menüband und Seiten-Registerkarte sind gleich hoch (96 px) und gleich
  gefärbt; die Titelzeile entfällt, wenn die Seite eine eigene Registerkarte hat – der Inhalt bleibt an derselben
  Stelle. Auch beim Wechsel innerhalb eines Bereichs (Liste → Zeitstrahl) öffnet sich die passende Registerkarte.
- **Zeitstrahl: Legende als Filter** – belegt / geplant / gesperrt / Konflikt anklicken zeigt nur Zimmer, die das im
  Zeitraum haben (mehrere kombinierbar, Zahl am Knopf, „Alle zeigen“ hebt auf). Auch ohne Menüband in der Legende.

## Alles über das Menüband, zweifarbige Symbole, ein Gruppen-Farbschema (neu in 0.99)

- **Alles über die obere Leiste (wie Office):** Jede Seite hat eine eigene Kontext-Registerkarte mit ihrem Namen
  (z. B. „Zuteilen“, „Liste“, „Belegungsprognose“). Wählt man im Menüband eine Ansicht, öffnet sich diese
  Registerkarte und zeigt alle Filter und Knöpfe der Seite – darunter bleibt nur der Inhalt. Über die übrigen
  Registerkarten wechselt man die Seite. Einstellbar unter Datei → Optionen → Menüband → „Werkzeuge der Seite“
  (Im Menüband | Unter dem Menüband). Mit der Seitenleiste statt Menüband bleibt alles wie bisher.
- **Zweifarbige Symbole wie Microsoft 365:** feines Basissymbol in Schiefergrau oder einer Bedeutungsfarbe und ein
  kleines farbiges Akzentsymbol unten rechts – z. B. Zuteilen = Zimmertür + grüner Haken, Abreisen = Koffer + Pfeil,
  Firmenprogramm = Bürogebäude + Aktentasche, Mieter = Vertrag + goldener Schlüssel, Karten = Karte + roter Pin,
  Reinigung = Besen + Glitzer, Defekte Zimmer = Warnzeichen + Schraubenschlüssel. Keine doppelten Symbole mehr
  (dreimal Kalender, Flugzeug, Tastatur). Im Dunkeln heller. Aufgaben mit rotem Zähler.
- **Zimmer & Haus:** Übersicht, Zeitstrahl, Liste und Karten als vier gleich große Schaltflächen.
- **Reiter-Punkt** (wo die offene Seite liegt) steht jetzt rechts neben dem Wort („Start •“).
- **Ein Farbschema für die Gruppen – überall:** Umschüler/UWTler Schieferblau, Mieter Teal, Teilnehmende & Sonstige
  Schiefergrau – in Klassisch, Karte, Einfach, Anteilen, Goslar-Aufteilung und Legenden; im Dunkeln heller.

## Belegung „inkl. UWTler und Mieter“ aufgeräumt (neu in 0.98)

- Sockel (UWTler, Mieter) ohne Punkte und ohne Zahlen – keine 0-, 29,6- oder 52,6-Werte mehr an jedem Monat.
- Kapazität und Kontingente („Kontingent UWT 30“, „Kontingent UWT + Mieter 53“) sind gestrichelte Bezugslinien mit
  Beschriftung rechts außerhalb des Diagramms statt eigener Reihen; rechts ist Platz, nichts wird abgeschnitten.
- Oben EINE Kurve mit der Gesamtzahl als ganzer Zahl (184 statt 183,8).
- Ruhiges Farbschema: UWTler Schieferblau (#1e3a5f), Mieter Teal (#0d9488), Teilnehmende & Sonstige Grau (#94a3b8),
  weiche Kurven; im dunklen Modus derselbe Farbton heller. Die Legende unter dem Diagramm nutzt dieselben Farben.
- Die Legende über dem Diagramm und das Abzeichen „Ansicht: Inklusive UWTler und Mieter“ entfallen (die Ansicht steht in
  der Filterzeile). Beim Darüberfahren zeigt der Tooltip je Monat UWTler, Mieter, Teilnehmende, Gesamt und Auslastung.

## Suche nach Umzug, Diagrammschrift mit hohem Kontrast, klare Linienfarben (neu in 0.97)

- **Suche zeigt das Zimmer von heute:** Nach einem Umzug nannte die Suche (Strg+K) noch das alte Zimmer – sie las die
  ursprüngliche Zuteilung. Jetzt steht dort das aktuelle Zimmer mit Hinweis („umgezogen am 03.05. aus A101“ bzw. bei
  einem geplanten Umzug „zieht am … nach …“), und alter und neuer Teil der Belegung erscheinen als EIN Treffer.
  Gleiches gilt für die Personenliste der Anreisen, das Anreise-Archiv und die Suche im AI-Canvas.
- **Schrift im Diagramm immer lesbar:** 0.96 hatte nur die Textkante entfernt – die Zahlen an den Punkten bekamen aber
  weiter die blasse Standardfarbe. Jetzt gilt für JEDES Diagramm: Beschriftungen ohne eigene Farbe nehmen die
  Textfarbe (im Dunkeln weiß), jede Schrift hat mindestens 4,5 : 1 Kontrast zum Hintergrund, jede Linie mindestens
  3 : 1 – blasse Farben werden im selben Farbton heller (dunkel) bzw. dunkler (hell). Zahlen mit deutschem Komma.
- **Linien klar unterscheidbar:** eine neue Kategorienpalette mit deutlich verschiedenen Farbtönen (Blau, Orange,
  Violett, Grün, Pink, Gelb, Türkis …) für Maßnahmen, Gruppen und Anteile – nicht mehr Grün neben Türkis. Backtest in
  Bernstein, Vorjahr in Violett – beide klar abgesetzt von der türkisen Prognose.
- **Backtest in jeder Darstellung:** eingeschaltet (Diagrammentwurf → Elemente → Backtest) erscheint er jetzt auch in
  „Einfach“ („so lag die Vorhersage 1 Monat vorher“) und in „Karte“.

## Diagrammentwurf wie in Excel, Bildschirmfoto, Anteile, deutliche Bänder (neu in 0.96)

- **Bänder deutlich sichtbar – in jeder Darstellung:** 80 % als satte Fläche mit durchgezogener Kante, 95 % hell mit
  gestrichelter Kante; auf dunklem Grund kräftiger. Gilt für Klassisch, Karte und Einfach (Einfach zeigt jetzt auch das
  95-%-Band „in 19 von 20 Fällen“), Teilnehmer-Prognose und Maßnahmen. Vorher überschrieb der einheitliche Stil die
  Deckung wieder mit sehr blassen Werten – darum sah 0.95 wie vorher aus.
- **Schrift ohne Kontur:** Im gedämpften und dunklen Modus hatten Diagramm-Beschriftungen eine (weiße) Textkante. Jetzt
  wird jede Beschriftung jedes Diagramms beim Anlegen und Aktualisieren ohne Kante gezeichnet – einfach in Textfarbe.
- **Registerkarte „Diagrammentwurf“** (wie die Kontext-Registerkarte in Excel; erscheint in Auswertung und Steuerung):
  *Daten* (Standort, Netto/Brutto, Zeitraum), *Diagramm* (Trend & Prognose, Reserve, Vorjahr, inkl. UWTler und Mieter,
  Standorte einzeln), *Darstellung* (Karte, Klassisch, Einfach), *Typ* (Linie, Fläche, Säulen, Anteile ▾), *Elemente*
  (u. a. 95-%-Band und Backtest, Legende). Die Schalter neben dem Diagramm entfallen; dort steht nur noch eine ruhige
  Zeile, was eingestellt ist („Gesamt · Netto · 12 Monate · Trend & Prognose – ändern“). Mit Seitenleiste statt
  Menüband bleiben die Schalter wie bisher am Diagramm.
- **Bildschirmfoto:** Kamera unten rechts in der Statusleiste oder **Strg+Umschalt+F** – das INNternat-Fenster landet in
  der Zwischenablage (mit Strg+V z. B. in den Chat einfügen) und als PNG unter `Bilder\INNternat`. Daneben
  „Ausschnitt“: öffnet das Windows-Ausschneidewerkzeug. Nur Windows-Bordmittel, keine neue Bibliothek; gespeichert wird
  nur lokal beim Benutzer.
- **Anteils-Diagramme wie in Excel:** Ring, Kreis, 100-%-Säulen, 100-%-Fläche (Diagrammentwurf → Typ → Anteile).
  *Maßnahmen:* welche Maßnahmen den größten Anteil an den Neuanmeldungen haben (Ring/Kreis) und wann (100 % je
  Startwelle, Prognose gestrichelt umrandet). *Belegung:* Anteile der Gruppen in Personentagen, insgesamt und je
  Tag bzw. Monat. Dazu ein Satz („Den größten Anteil hat … mit 54 %; am stärksten gewachsen ist …“). Kleine Anteile
  werden zu „Übrige“ zusammengefasst.
- **Behoben:** Maßnahmen in der Darstellung „Einfach“ brach mit einem Fehler ab (fehlender Import aus 0.95).

## Diagramme für Laien – Belegungsprognose und Belegung in „Karte“ (neu in 0.95)

Gilt für die Darstellung **„Karte“** (oben rechts „Darstellung: Karte | Klassisch | Einfach“). „Klassisch“ bleibt wie
bisher – bis auf die festen Gruppenfarben (Reha und Mieter waren dort beide grün).

- **Belegungsprognose:** drei Kacheln als Frage und Antwort über dem Diagramm – „Wird es voller oder leerer?“, „Wird es
  eng?“, „Wie verlässlich ist das?“. Im Diagramm: y-Achse ab 0 bis „Voll: N Plätze“ (kräftige Linie), gelbe Zone „ab N
  wird es eng“ (85 %), Ist dunkel durchgezogen, Prognose gestrichelt in Akzentfarbe, zwei klar unterscheidbare Bänder
  „sehr wahrscheinlich (8 von 10)“ und „fast sicher (19 von 20)“, Vorjahr als dünne graue Linie, Pfeil „rund N Plätze
  Luft bis zur Warnschwelle“, höchstens vier Beschriftungen (heute, höchster und tiefster erwarteter Monat), am rechten
  Rand die Zahlen des letzten Monats; Monat 13–24 (nur bei 24M) grau gepunktet als „Fortschreibung, nicht geprüft“.
  Der laufende, unvollständige Monat wird nie mehr als Höchststand markiert. Lesehilfe unter dem Diagramm.
- **Backtest als „Probe“:** eigene Karte unter der Prognose statt Linie im Hauptdiagramm – Überschrift „In N von M
  Monaten lagen wir richtig“, ein Punkt je Monat (echter Wert minus Vorhersage) um die Nulllinie „Treffer“; im Band
  grüne Kreise, außerhalb orange Rauten mit Beschriftung („Juli: 18 weniger“).
- **Belegung je Tag:** gestapelte Säulen mit 2 px Abstand, feste Farben (Reha Petrol, Umschüler Violett, Mieter Braun),
  über jeder Säule die Summe, Einzelwerte im Tooltip und einmal rechts der letzten Säule, Wochenenden grau hinterlegt,
  x-Achse mit Wochentag („Mo 02.11.“), ab dem Datenstand heller und „Prognose“. Darüber drei Kennzahlen statt sechs:
  im Schnitt belegt (mit Füllbalken), vollster Tag, leerster Tag. Bei mehr als zwei Monaten bleiben es Flächen.
- **Für alle Karten-Diagramme:** scharfe SVG-Darstellung, Schrift 13 px, Achsenbeschriftung kontrastreicher, Tooltip
  am oberen Rand statt mitten im Diagramm.

## Teilnehmer-Prognose: erst Daten richtig, dann für Laien lesbar (neu in 0.94)

**Daten (Teil A)**
- **Keine Maßnahme verschwindet mehr.** KBM steht in der Zuordnung (Hauptmaßnahme, 730 Tage) – auch in einer schon
  gespeicherten Tabelle. Kurse ohne Zuordnung fielen bisher still heraus; jetzt erscheinen sie als eigene Art unter
  „Sonstige“ (damit „Alle Maßnahmen“ stimmt), und ein Hinweis nennt sie mit Sprung zum Prüfbericht.
- **Treffsicherheit je Maßnahme** (bisher stand die Zahl für alle Maßnahmen unter der gewählten): aus denselben
  Rückblick-Simulationen, ohne zusätzliche Läufe. Keine Zahl bei weniger als 6 Vergleichen oder wenn der Fehler größer
  ist als der halbe Bestand – dann „zu wenige Fälle für eine verlässliche Aussage“. Sonst mit Bezug: „im Schnitt 4
  daneben, bei durchschnittlich 37 Teilnehmenden“.
- **Lücke statt 0, kein Sprung bei „Heute“.** Vor dem Datenbeginn ist die Ist-Linie leer („keine Daten vor …“). Der
  letzte Ist-Punkt ist der Stichtag selbst – genau der Startwert der Prognose.
- **Plausibilität:** weicht der Ø Planwert der nächsten 12 Monate um mehr als 50 % vom Ø Ist der letzten 12 Monate ab,
  erscheint ein Hinweis (nichts wird still korrigiert).
- **Datenprüfung je Maßnahme** (aufklappbar unter dem Diagramm): Aufenthalte, davon vor dem Stichtag, frühester
  Eintritt, typische Dauer, beendete Aufenthalte ohne einen 15. (zählen im Ist nicht), ohne Tageswerte.

**Leitungsansicht (Teil B und C)**
- Die Aussage ist die Überschrift („Hauptmaßnahme CNC: heute 33 Teilnehmende, in 6 Monaten voraussichtlich 26 bis
  35“), darunter drei Kacheln als Frage und Antwort: Werden es mehr oder weniger? · Wie sicher ist das? · Wie gut lag
  die Prognose bisher? Weitere Kennzahlen je Gruppe – bei Assessments Eintritte der letzten 90 Tage und Übergangsquote,
  sonst Abgänge und Zugänge aus Vorstufen.
- Diagramm: „Heute“ trennt „so war es“ von „so wird es voraussichtlich“; y-Achse ab 0, nur ganze Zahlen; keine
  Glättung; zwei Bänder „sehr wahrscheinlich (8 von 10)“ und „fast sicher (19 von 20)“; rechts die Zahlen des letzten
  Monats; Lesehilfe darunter; SVG (scharf). Szenarien nur auf Wunsch („Szenarien zeigen“) – ändern sie nichts, steht
  das als Satz da. **Kleine Maßnahmen (unter 10):** Säulen mit senkrechtem Strich für die Spanne.
- **12 Monate** sind Standard für die Prognose-Diagramme (24 auf Wunsch).
- **Feste Gruppenfarben** in „Karte“ und „Einfach“: Reha Petrol, Umschüler Violett, Mieter Braun.

## Belegung: Mieter, „Heute“, eigene Einfach-Ansicht (neu in 0.93)

- **Mieter in „Belegung“.** Bisher kamen die Gruppen hier nur aus den von Hand gepflegten Kategorien des Datenstands –
  Mieter standen dort meist nicht. Jetzt zählen wie in der Prognose die Mietverträge (Seite „Mieter“) und Mieter laut
  Zimmerplan mit: je Tag das Maximum aus Listen-Einträgen und Verträgen, nichts doppelt. Gilt für Diagramm,
  Kennzahlen und „Personentage nach Kategorie“ (Mieter nur in Goslar bzw. „Gesamt“).
- **Zeitraum-Knöpfe vom heutigen Tag aus.** „Letzter Monat“ rechnete vom Datenstand (Pivot) – im November kam deshalb
  der September. Jetzt: Heute · Dieser Monat · Letzter Monat · Dieses Jahr · Nächste 3 Monate; der gewählte Knopf
  ist hervorgehoben.
- **„Einfach“ in „Belegung“ ist jetzt eigenständig** (war identisch mit „Karte“): die Aussage als Überschrift („Vom
  01.10. bis 31.10.2026 waren im Schnitt 200 von 250 Plätzen belegt (80 %).“), die Belegung als eine Fläche ab 0
  gegen „voll“ und darunter „Wer belegt die Plätze?“ – je Gruppe Ø Plätze und Anteil.
- **Maßnahmen in „Einfach“:** Die Diagramme je Maßnahme sind nicht weg – „Einfach“ zeigt bewusst eine sortierte
  Balkenliste. Neu: Knopf „Diagramme je Maßnahme zeigen“ direkt darunter.

## Menüband wie in Office bleibt Standard (neu in 0.92)

- **Das Menüband wie in Office ist wieder Standard – und bleibt es.** In 0.91 war die Seitenleiste voreingestellt,
  dadurch war das Menüband auf allen PCs verschwunden. Die Einstellung heißt jetzt „nav“; eine in 0.91 gespeicherte
  Seitenleiste gilt nicht mehr, jeder PC startet wieder mit dem Menüband.
- Die Seitenleiste bleibt eine **Option**, nur wenn sie ausdrücklich gewählt wird: Datei → „Seitenleiste statt
  Menüband“ oder Datei → Optionen → Navigation; zurück über „Menüband zeigen“ unten in der Leiste.
- Die neue Arbeitsfläche aus 0.91 bleibt in beiden: Heute als eine Seite, Aufgaben-Detail, „Diese Mail übernehmen“,
  Leitungsansicht der Prognose.

## Seitenleiste, Heute als eine Seite, „Diese Mail übernehmen“, Leitungsansicht (neu in 0.91)

Nach dem Entwurf „INNternat – Heute neu gedacht“.

- **Seitenleiste im Windows-Look.** Titel- und Statusleiste bleiben wie im Menüband. Statt der Registerkarten stehen
  links alle häufigen Ziele immer sichtbar: Heute, Termine, Assistenz · Anreisen (Zuteilen, Personen, Abreisen,
  Firmenprogramm, Mieter) · Zimmer und Haus (Übersicht, Zeitstrahl, Liste, Reinigung, Mängel und Prüfungen) ·
  Auswertung (Belegung und Prognose, Maßnahmen, Engpässe, Steuerung) · Verwalten. Zähler direkt am Eintrag, an
  „Heute“ nur die dringenden Aufgaben. Seltenere Ansichten bleiben als Umschalter oben auf der Seite.
  **Das Menüband bleibt wählbar:** unten in der Leiste „Menüband zeigen“, zurück über Datei → „Seitenleiste statt
  Menüband“ oder Datei → Optionen → Navigation (je PC gemerkt). In der Titelleiste steht, was Rückgängig
  zurücknimmt („Rückgängig: Umzug 3-212 → 3-214“), und „Neuigkeiten · 3“ als Wort statt einer Glocke mit Zahl.
- **Heute als eine Seite.** Links die Aufgaben: „2 Aufgaben sind dringend · 20 weitere können warten“, nur die
  dringendste mit gefülltem Knopf, alle anderen umrandet, „Als Nächstes“, „Alle 22 Aufgaben zeigen“. Rechts „Die
  nächsten 7 Tage“ als Tabelle (Anreisen · Abreisen, „ohne Zimmer“ markiert) und „Freie Zimmer nach Planung“ als
  Säulen mit dem Tiefstand groß. Oben kleine graue Chips (Anreisen, Abreisen, Reinigungen, Zimmer nicht nutzbar) –
  farbig nur, wenn etwas zu tun ist. Klick auf eine Aufgabe → Liste links („Dringend · 2“, „Als Nächstes · 20“),
  Detail rechts, „Zurück zur Übersicht“, unten „Danach geht es weiter mit …“.
- **Ein Klick statt drei:** Gibt es genau einen Konflikt mit freiem Ausweichzimmer, heißt der Knopf direkt
  „6-301 zuweisen“; das Detail zeigt Geplant (durchgestrichen) → Vorschlag.
- **Assistenz → Mails: „Diese Mail übernehmen“.** Oben steht die Mail, an der gerade gearbeitet wird – zuerst die im
  eigenen Fenster geöffnete, sonst die in Outlook markierte (alle 5 Sekunden aktualisiert). Ein Klick füllt
  Betreff, Absender und Text und startet das Erkennen. Nur ein laufendes klassisches Outlook, nur lesen; das „neue
  Outlook“ hat diese Schnittstelle nicht – dort Text einfügen.
- **Belegung und Prognose, Darstellung „Einfach“** nach Entwurf: die Aussage als Überschrift („Es bleibt
  voraussichtlich reichlich Platz: rund 540 von 928 Plätzen belegt“), ein erklärender Satz, das Diagramm ab 0 mit
  „voll“, Warnzone ab 85 %, „Prognose ab …“, wenigen Beschriftungen (nächster Monat, Tiefpunkt – „Sommertief wie
  jedes Jahr“ –, letzter Monat), darunter vier Zahlen: heute belegt, nächster Monat erwartet, knappster Monat,
  „So gut lag die Prognose bisher“. Bei reiner Teilnehmer-Sicht ein Hinweis mit „Alle Bewohner zeigen“.

## Mehrplatz sicherer, Nichtanreise bleibt, ehrlichere Leitungsaussage (neu in 0.90)

Aus einem externen Review – geprüft am Code, nur das Zutreffende umgesetzt.

- **Prüfen und Speichern unter derselben Sperre.** Zuweisen, Vorschläge übernehmen, Zimmer ändern, Ziehen im
  Zeitstrahl, Umzug, Auszug, Nichtanreise, „Steht fest“ und „Person ins Zimmer“ lesen den Stand jetzt erst, wenn die
  Schreibsperre gehalten wird. Vorher konnte ein PC bis zu 15 s auf die Sperre warten und dann auf altem Stand
  schreiben (Doppelbelegung möglich).
- **Schreibsperre gehärtet.** Die Sperre trägt eine Besitzer-Kennung; freigegeben und aufgefrischt wird nur die
  eigene. Das Alter einer Sperre zählt nach der Uhr des Dateiservers, nicht des PCs (eine vorgehende PC-Uhr hielt
  sonst jede Sperre für verwaist). Eine verwaiste Sperre wird atomar übernommen (Umbenennen – das gelingt genau einem
  PC); eine versehentlich gegriffene lebende Sperre wird zurückgelegt.
- **Nichtanreise übersteht einen neuen Import.** Nichtanreisen liegen als eigene Schicht in
  `modern_nichtanreise.json` und gewinnen beim Laden gegen die Anreiseliste. Anreisen → Mehr → „Nichtanreisen
  ansehen / zurücknehmen“ („Doch angereist“).
- **Notfallliste getrennt:** je Haus „Im Haus laut Belegung“ und – hart abgesetzt – „Nur geplant – Anreise NICHT
  bestätigt“. Spaltenkopf und Planstand-Hinweis auf jeder Seite.
- **Leitungsaussage („Einfach“) vorsichtiger:** „voraussichtlich bis zu … belegt“; die Zahl „Freie Plätze,
  ungünstiger Fall“ nutzt die 95-%-Grenze („in 19 von 20 Fällen mindestens so viele“) statt der 80-%-Grenze.
- **Prognoseband:** Liegt das bereits Gebuchte über der Erwartung oder der oberen Grenze, werden Erwartung und
  Grenzen angehoben. Vorher wurde das Band auf null gedrückt – unter dem Gebuchten.

## Diagramme wählbar, Notfallliste, Nichtanreise, Übergabeprotokoll (neu in 0.89)

- **Darstellung der Diagramme wählbar – „Karte“ | „Klassisch“ | „Einfach“.** Umschalter „Darstellung“ direkt über
  dem Diagramm (Belegungsprognose, Belegung, Maßnahmen) und unter Datei → Optionen → Diagramme; je PC gemerkt.
  - *Klassisch* ist die Ansicht bis 0.86 (ein Diagramm, Legende unten, Reiter „Belegung / Nach Status / Standorte
    parallel“, Chip „Ansicht“). Klick auf einen Monat und ƒx Berechnung bleiben.
  - *Karte* ist die Diagramm-Karte aus 0.87/0.88 (Kopf mit Knöpfen, „Auf einen Blick“, Vollbild).
  - *Einfach* ist für die Geschäftsführung: Die Aussage ist die Überschrift („In Goslar wird es ab April eng – bis
    zu 228 von 250 Plätzen möglich.“), darunter drei Zahlen (heute belegt · Höchstwert erwartet · freie Plätze
    mindestens), Füllstandsbalken je Monat mit Strich bei „voll“ und die Unsicherheit als Satz („In 8 von 10 Fällen
    …“). „Details anzeigen“ öffnet die Diagramm-Karte darunter. Bei den Maßnahmen: eine sortierte Balkenliste mit
    Vorjahresstrich.
  - Der Präsentationsmodus bleibt unverändert.
- **Notfallliste** (Zimmer & Haus → Übersicht → „Notfallliste“, auch über die Suche: „Notfall“, „Evakuierung“):
  Wer ist laut Plan jetzt im Haus? Je Haus eine Seite, nach Etage und Zimmer, mit Name, Gruppe, Abreise, Hinweis
  zum Zimmer und einer Abhak-Spalte für den Sammelplatz. Kopf mit Stand (Datum und Uhrzeit) und Zahl der Personen.
  „Nur geplant“ ist eigens markiert („Anreise prüfen“), Mieter und namenlose Belegungen zählen mit. Das Blatt sagt
  ausdrücklich, was fehlt (Gäste, Besucher, Personal). Es wird nur gedruckt, nichts gespeichert.
- **Nichtanreise** in der Zimmerkarte: „Nicht angereist“ (ab dem Anreisetag) – die Person braucht kein Zimmer
  mehr, die Zuweisung entfällt, der Grund steht in der Bemerkung; ein Schritt, Rückgängig möglich. Liefert eine
  neue Anreiseliste die Person wieder mit Internat, braucht sie wieder ein Zimmer.
- **Übergabeprotokoll** in der Zimmerkarte je Bewohner (Einzug oder Auszug): Zimmer, Person, Aufenthalt, Inventar
  des Zimmers zum Abhaken (Soll/Ist), Zustand, bekannte Mängel, Schlüssel, Bemerkungen, zwei Unterschriften.
- **Offene Reinigung verschwindet nicht mehr nach 14 Tagen:** Besen und „Offen – auch ältere“ reichen jetzt 60 Tage
  zurück. Ist nach dem Reinigungstag jemand eingezogen, gilt die Reinigung als erledigt (kein falscher Besen).

## Belegung inkl. UWTler und Mieter – übersichtlich (neu in 0.88)

- **Ein Schalter „inkl. UWTler und Mieter“** ersetzt „Belegung / Nach Status“ und den Hinweis-Chip (bei „Gesamt“
  daneben „Standorte einzeln“). Das Wort „Status“ entfällt. Der Titel sagt, was man sieht: „Belegung Goslar · nur
  Teilnehmende“ bzw. „· inkl. UWTler und Mieter“; der Untertitel erklärt Netto/Brutto in Worten.
- **Eingeschaltet: zwei Flächen mit gemeinsamer Zeitachse.** Oben die Gesamtlinie aller Bewohner gegen die Kapazität
  (mit 80-%-Spanne) – die graue Linie bleibt bei den Teilnehmenden, die farbige Fläche dazwischen ist der Anteil von
  UWTlern und Mietern: so sieht man, dass die Gesamtlinie steigt und wer sie anhebt. Unten UWTler (blau) und Mieter
  (violett) als gestapelte Balken gegen ihre Kontingente (gestrichelt in derselben Farbe, rechts beschriftet); Monate
  über dem Kontingent in Warnfarbe. Keine Punkte, keine Legende – Namen am Linienende.
- **Ende der bekannten Verträge:** UWTler und Mieter sind in der Zukunft nur gebuchte Verträge. Wo weniger als die
  Hälfte der heutigen Plätze noch gebucht ist, ist der Bereich schraffiert („noch keine Verträge“); die Reihen enden
  mit dem letzten Vertrag statt auf 0 zu fallen; „Auf einen Blick“ sagt, dass der Abfall kein echter Rückgang ist.
- **„Auf einen Blick“** dazu: Gesamt gegen Kapazität, je Kontingent (Auslastung, Monate darüber), Vertragsende.
- **Zeitraum:** 12 Monate zurück und 12 voraus, mehr über den Schieber unter dem Diagramm (Trend und diese Ansicht).
  Linie „Datenstand TT.MM.JJJJ“ statt „Stichtag“.
- Behoben: Im laufenden Monat konnte die untere 80-%-Grenze (angehoben auf den gebuchten Bestand) über der oberen
  liegen – das Band war verdreht (Dreieck am Prognosebeginn).

## Diagramm-Karte, „Auf einen Blick“, einheitlicher Diagrammstil, Mietverträge (neu in 0.87)

**Mietverträge – einheitliche Schrift:** Das Vertrags-HTML des Hauptprogramms hat kein `<!doctype>`; Edge rechnete
es im Kompatibilitätsmodus, in dem Tabellen die Schriftgröße nicht erben – nummerierte Absätze, Bankdaten und
Unterschriftenblock standen in 12 pt statt 10,5 pt. Vor dem PDF setzt die neue Oberfläche jetzt doctype und eine
Regel „Tabellen erben die Schrift“ davor (`mieter_kern.einheitlich`) – für Vertrag und Nebenabrede. Wortlaut und
das Hauptprogramm bleiben unverändert. Die angehängten Vordrucke (Wohnungsgeberbestätigung, SEPA) behalten ihre
eigene Schrift.

**Diagramm-Karte (`diagramm_karte.Karte`)** – EIN Baustein für Vorjahresvergleich (Belegungsprognose, mit Trend und
Reserve), Tagesverlauf (Auswertung › Belegung) und Maßnahmen-Kacheln:
- Kopf links Titel und Untertitel mit Filter und Datenstand; rechts immer sichtbar *Diagramm | Tabelle*,
  *ƒx Berechnung*, *Kopieren*, *Vollbild* (Esc schließt) – mit Tooltips. Die Leiste unter dem Diagramm und der
  Hinweistext entfallen; unten rechts ein Ziehgriff (Doppelklick: Standardhöhe).
- Rechts **„Auf einen Blick“** (≈ 300 px, einklappbar, bei schmaler Karte unter dem Diagramm): 3–5 Sätze aus festen
  Vorlagen (`blick_kern`, rein, getestet). Unterschiede kleiner als die übliche Abweichung der Prognose heißen „etwa
  wie im Vorjahr“. Klick auf einen Satz hebt den Punkt im Diagramm hervor (markPoint + Tooltip); Klick auf einen Monat
  zeigt dessen Werte und ƒx im Panel. Letzte Zeile: Datenstand und ab wann die Prognose beginnt.

**Einheitlicher Diagrammstil (`diagramm_stil.einheitlich`):** keine geglätteten Linien; Monatswerte gerade Linien,
Tageswerte Stufen, Zählwerte Balken (Prognose heller, gestrichelter Rand). Aktuell Ist = Akzentfarbe 3 px; Prognose =
Akzentfarbe gestrichelt mit 80-%-Band; Vorjahr grau 1,5 px; Vorvorjahr dunkler grau 1 px gepunktet; Kapazität rot
1,5 px mit „Kapazität 330“ am rechten Rand. Beschriftet werden nur Ist und Prognose (ganzzahlig, 12 px fett, dunkler
Hintergrund, Überlappungen ausgeblendet); alle Werte mit einer Nachkommastelle und der Differenz zum Vorjahr im
Tooltip. Reihennamen am Linienende, EINE Legende oben (anklickbar), die zweite unten entfällt. Senkrechte Linie
„Datenstand“ und hinterlegter Prognosebereich. Achsen 12 px, Titel 15 px. Der Vorjahresvergleich zeigt jetzt die
80-%-Spanne der Prognose. 95-%-Band und Präsentationsmodus bleiben wie bisher.

## Prognosen nach der Challenge (neu in 0.86)

**Teilnehmer-Prognose (Maßnahmen, Bestandsmodell)** – die Rechnung ist an mehreren Stellen ehrlicher:
- **Verbleibskurve korrigiert:** Laufende gehen nur mit den bis heute erlebten Tagen ein (bis 0.85 zählten die
  geplanten künftigen Tage mit), künftige Anmeldungen stehen nicht mehr in der Kurve. Die Kurve schätzt nur noch
  **vorzeitige** Abgänge; reguläre Enden gelten als zensiert. Folge: Die vorzeitige Abgangsquote steigt (Test mit
  erfundenen Daten und wahren 20 %: neu 19,9 %, bisher 15,9 %). In der Leitungssicht steht der alte Wert daneben.
- **Geplantes Ende wird genutzt:** Ende = früheres aus geplantem Ende (Pivot) und gezogenem vorzeitigem Abgang;
  ohne bekanntes Ende die Solldauer. Wer am letzten Pivot-Tag noch Werte hat, ist nur abgeschnitten – dort gilt die
  Solldauer, nicht das Pivot-Ende.
- **Keine Doppelzählung:** Schon angemeldete Eintritte (ohne Vorstufe) werden von den „weiteren Zugängen“ des
  Monats abgezogen.
- **Gemeinsamer Jahresfaktor:** je Verlauf ein Faktor für alle Maßnahmearten (Annahme ±12 %) – die Gesamtspanne ist
  dadurch ehrlicher breit.
- **Frühindikator** meldet „schwach/stark“ nur noch, wenn der Unterschied über dem Zufall liegt (> 2·√(a+b)).
- **Rückblick** jeden Monat (bis 18 Stichtage) mit „x von n Stichtagen in der Spanne“ und Vergleich „Bestand bleibt
  wie heute“.
- **Wenn-dann** als bedingte Simulation: aus 3000 Läufen die 150, die im gewählten Monat am nächsten lagen – mit
  „kam in etwa x von 100 Verläufen vor“; liegt der Wert außerhalb dessen, was das Modell für möglich hält, steht das da.
- **„Sicher“ heißt jetzt „bekannt“** (schon da oder angemeldet). Hinweis: für Zimmer lieber mit dem oberen Wert planen.
- **Archiv:** Jeder eingelesene Maßnahmen-Pivot wird als pseudonymer Stand mit Datum abgelegt
  (`importe/massnahmen_archiv`, höchstens 60) – Grundlage für einen späteren ehrlichen Backtest mit Buchungskurve.
- Behoben: Eine Verbleibskurve ohne einen einzigen Abgang ließ die Abgangsquote abstürzen.

**Belegungsprognose (Internat):** 80 %-Band nur noch für die geprüften 12 Monate, danach nur der Verlauf;
95 %-Band standardmäßig aus (weiter unter Optionen); Zeitraum 12 oder 24 Monate (36 entfällt).

**Oberfläche:** „Prognose“ heißt jetzt **Belegungsprognose**, „Bestandsprognose“ heißt **Teilnehmer-Prognose**;
beide verweisen aufeinander. Doppelzimmer mit einem freien Bett: **zwei Bett-Segmente** mit Trennstrich. **Klick auf
den Besen** öffnet die Reinigungsliste „Offen – auch ältere“ nur für dieses Zimmer (bei dringendem Mangel: Defekte
Zimmer).

## Installationspaket: Edge-Fenster und Fehlersuche (neu in 0.85)

- Mit dem mitgelieferten Python öffnet sich die Oberfläche gleich im **Edge-Fenster** (Umgebungsvariable
  `INNTERNAT_BROWSER`, setzt die Startdatei). Das eigene Fenster (pywebview über .NET) darf von einem
  Netzlaufwerk aus oft nicht starten – dann lief INNternat unsichtbar im Hintergrund.
- **`Fehlersuche.bat`** im Installationspaket: startet INNternat sichtbar in der Konsole (`--konsole`), Fehler und
  Protokollmeldungen bleiben stehen, am Ende `pause`. Hinweis in INSTALLATION.txt.

## Installationspaket mit eigenem Python – ohne Python-Installation (neu in 0.84)

- Das Installationspaket bringt jetzt ein **portables Python 3.13** (offizielles Windows-Python der Python Software
  Foundation, NuGet-Paket „python“) mit allen Paketen schon eingerichtet mit: Ordner `Python/` neben „Programm“.
  Der PC braucht **kein installiertes Python**, keine Admin-Rechte und kein Internet – entpacken, doppelklicken.
- **„INNternat starten.bat“**: Liegt `Python\pythonw.exe` daneben, startet sie direkt damit (ohne venv, ohne pip);
  sonst wie bisher. Bauen: `netz/installation_bauen.py <ziel.zip> <python-ordner> [instanz]` – erkennt am
  `pythonw.exe`, dass es ein portables Python ist (ein Ordner mit Wheels geht weiter als `Pakete/`).

## Komplettes Installationspaket zum Testen (neu in 0.83)

- **`netz/installation_bauen.py <ziel.zip> <wheel-ordner> [instanz]`** baut ein Zip mit einem Ordner
  `INNternat_Test/`: Startdatei, LIESMICH, **INSTALLATION.txt** (Anleitung für Kollegen), **INSTANZ.txt**,
  `Programm/` und **`Pakete/`** – alle Python-Pakete für Windows (Python 3.13, 64 Bit), damit die Installation
  ohne Internet klappt. Echte Daten sind nie enthalten; „Daten“ entsteht beim ersten Start (übernehmen oder leer).
- **„INNternat starten.bat“** kennt jetzt beides: liegt `Pakete/` daneben, installiert sie offline daraus (sonst wie
  bisher aus dem Internet); liegt `INSTANZ.txt` daneben, läuft die Installation getrennt – eigene lokale Umgebung
  `%LOCALAPPDATA%\INNternat-<Instanz>`, eigene Desktop-Verknüpfung „INNternat <Instanz>“, eigener Autostart.
  Ohne diese Dateien bleibt alles wie bisher.
- In einer Instanz wird das **Tagesbriefing nicht von selbst verschickt** – sonst käme es aus der Datenkopie doppelt.

## Facility-Checks: Zeitraum wählen und sortiert drucken (neu in 0.82)

- **Zeitraum** oben wählbar: *Offen – auch ältere* (Auszüge der letzten 90 Tage bis 6 Wochen voraus), *Diese
  Woche*, *Nächste Woche*, *Nächste 6 Wochen* (wie bisher, Standard) und *Eigener Zeitraum* mit zwei Datumsfeldern
  von/bis.
- **Filter** offen · erledigt · alle (Standard: offen) – wie in der Reinigungsliste.
- **Drucken** (neu): Liste der Facility-Checks im gewählten Zeitraum und Filter, in der Reihenfolge vom Bildschirm –
  nach Zimmer sortiert bleibt nach Zimmer sortiert; Untertitel „sortiert nach …“, Kästchen zum Abhaken, Notizspalte.

## Reinigungsliste druckt in der eingestellten Reihenfolge (neu in 0.81)

- **Drucken › Reinigungsliste** übernimmt die Sortierung vom Bildschirm: Wer per Klick auf die Spaltenüberschrift
  nach **Zimmer** (oder Lage, Auszug, Priorität …) sortiert hat, bekommt genau diese Reihenfolge aufs Papier; der
  Untertitel nennt sie („sortiert nach Zimmer“). Ohne eigene Sortierung bleibt es bei „nach Frist“.
- Zeilen, die auf dem Bildschirm weggefiltert sind, stehen im Ausdruck weiter dabei – am Ende, in der üblichen
  Reihenfolge. Das Druckbild ist sonst unverändert (gleiche Spalten wie im bisherigen Programm).

## Halb belegte Zimmer und ältere Reinigungen (neu in 0.80)

- **Doppelzimmer mit einem freien Bett** sind in der Zimmerübersicht nicht mehr gestrichelt (das sah aus wie
  „geplant“), sondern **halb gefüllt**: oben links in der Farbe „belegt“, unten rechts „frei“, Rand durchgezogen.
  Der Tooltip sagt „ein Bett belegt bzw. zugeteilt, ein Bett frei“. Gestrichelt bleibt allein „geplant“.
- **Reinigungsliste › „Offen – auch ältere“:** zeigt alle nicht abgehakten Reinigungen der letzten 14 Tage und der
  nächsten Woche – genau die Spanne, aus der der **Besen** an der Kachel kommt (gemeinsame Konstante
  `OFFEN_ZURUECK`). Jeder Besen ist dort zu finden; abhaken lässt den Besen verschwinden. Der Tooltip am Besen nennt
  den Weg.
- **Neue Spalte „Heute“** in der Reinigungsliste: frei · 1 Bett frei · belegt · zugeteilt · gesperrt – als Badge.
  (Der Ausdruck nutzt weiter das Druckbild des bisherigen Programms und hat diese Spalte nicht.)

## Bestandsprognose der Maßnahmen: Planung, Leitung, Wenn-dann (neu in 0.79)

Auswertung → Maßnahmen → **Bestandsprognose**. Teilnehmende je Maßnahmeart für 24 Monate:
Restbestand der Laufenden (Verbleibskurve) + fest Angemeldete + Zugänge aus Assessment/Vorbereitung + weitere Zugänge.

- **Planung (für die Kollegen):** eine klare Ansage – „Plane mit 122 Teilnehmenden, davon 79 schon sicher“ – und eine
  Tabelle je Maßnahmeart (heute, in 3, 6, 12 Monaten) ohne Spannen. Bei VW Hinweis, wenn die 24 Plätze nicht reichen.
- **Leitung (für die Geschäftsführung):** Verlauf mit 80 %-Spanne und drei Szenarien (normal, wirtschaftlich schwach,
  wirtschaftlich gut – je mit Auslöser, änderbar unter „Szenarien …“), **Frühindikator** (Assessment-Eintritte der
  letzten 90 Tage gegen Vorjahr → welches Szenario gerade passt), Kennzahlen (Bestand, erwartete Abgänge, Pipeline,
  Übergangsquote, Treffsicherheit), Herkunft der Teilnehmenden je Monat, vorzeitige Abgangsquoten, Rückblick-Test.
- **Wenn-dann:** Klick auf einen künftigen Monat → Zahl eingeben → „Damit es dann X sind, müssten die neuen Zugänge
  etwa Y % weniger/mehr sein als üblich – und so geht es weiter.“ Ist die Zahl nur über Zugänge nicht erreichbar, steht
  dort, wie viele schon sicher sind.
- **Rechnung** (bestand_prognose.py, nur numpy): Kaplan-Meier je Maßnahmeart (ab 30 Fällen, sonst Gruppe/alle),
  Übergänge mit Quote, Verzögerung und Zielarten, 1000 wiederholbare Simulationen, Kappe VW 24, Szenarien nur auf die
  weiteren Zugänge, Rückblick-Test über rollierende Stichtage gegen „wie vor 12 Monaten“. Rund 2–3 Sekunden beim Öffnen,
  danach aus dem Zwischenspeicher. Alle Kennzahlen mit ƒx-Erklärung im Kennzahlen-Katalog.

## Prognose wieder auf einen Blick · VW 24 Plätze (neu in 0.78)

- **Prognose-Dashboard:** Graph und Kennzahl-Karten passen wieder ohne Scrollen auf den Bildschirm (Graph trotzdem
  rund doppelt so hoch wie vor 0.75; an der Leiste darunter weiter höher ziehbar). Die Erklärtexte der Karten stehen
  als Tooltip. Die in 0.75 eingeführte rote Engpass-Fläche ist entfernt – sie lag als dritte Fläche über „Prognose →“
  und „ab Monat 13“ und wiederholte nur das Abzeichen „Engpass ab …“.
- **Bestandsmodell:** VW hat maximal 24 Plätze (einzige Maßnahme, die ihre Kursgröße erreicht).

## Bestandsmodell: Solldauer aus der Zimmerbelegung (neu in 0.77)

- **Solldauer gemessen statt geraten:** Assessment (ASS, ASPQ, EMR-ASS …) und RVT/RVL bekommen ihre Solldauer je
  Kursfamilie aus den Daten der Zimmerbelegung – Anmeldungen in den Anreiselisten mit eingetragener Abreise (ab 3
  Anmeldungen der Median), sonst die belegten Zeiträume im Gebäudeplan, sonst die Tabelle. So werden 4- und 6-wöchige
  Assessments von selbst unterschieden. Gemessen wird bei jedem Öffnen, nichts davon wird gespeichert.
- Neuer Block **„Solldauer aus der Zimmerbelegung“** im Prüfbericht; in „Dauern je Maßnahmeart“ zeigt die Soll-Spalte
  Wert und Quelle.
- **JobTrain, Bauhelfer** u. ä.: neue Gruppe **„Ignoriert“** – zählen nirgends.
- **Kursgröße:** nur VW erreicht sie – Feld „max. Plätze“ in der Zuordnungstabelle, als offen markiert nur bei VW.
- Die offenen Fragen sind beantwortet und stehen als „Geklärte Fragen“ im Bericht.

## Bestandsmodell der Maßnahmen – Schritt 1: Prüfbericht (neu in 0.76)

Vorbereitung einer genaueren Prognose der Teilnehmerzahl je Maßnahmeart (Bestand bis Soll-Ende minus vorzeitige
Abgänge + Pipeline + übrige Zugänge). Schritt 1 prüft nur die Daten – **noch keine Prognose**.

- **Aufenthalte je Person und Kurs** beim Einlesen des Maßnahmen-Pivots (Eintritt, Austritt, Anwesenheitstage, davon
  Sa/So, größte Lücke). **Keine Namen:** jede Person bekommt nur eine fortlaufende Nummer, die bei jedem Einlesen neu
  vergeben wird. Personenzeilen mit Teilsummen und alte Kurse mit Langnamen werden erkannt. Die bisherige
  Neuanmeldungs-Prognose bleibt unverändert.
- **Kursnamen lesen:** Standort und Kursstart aus JJMMTT bzw. JJMM („GS EMR ASS 261109“, „GS CNC 2001“).
- **Zuordnungstabelle Maßnahmearten** (Muster → Maßnahmeart, Gruppe, Solldauer, Standort, „zu klären“) mit den
  Startwerten aus dem Konzept; bearbeitbar unter Einstellungen · Allgemein und im Prüfbericht.
- **Prüfbericht** unter Auswertung → Maßnahmen → „Bestandsmodell · Prüfbericht“: Umfang (Personen, Kurse, Aufenthalte,
  tagesgenau ab, Halbjahresspalten), **künftige Tage** im Pivot, **Wochenend-Prüfung** (Anteil Sa/So, Anwesenheit ÷
  Kalendertage), **Dauern je Maßnahmeart** (Median, 10–90 %, laufend, Unterbrechungen), **Kurse ohne Maßnahmeart**,
  offene Zuordnungen, auffällige Fälle, offene Fragen. Für den Bericht den Pivot einmal neu einlesen.

## Diagramme groß, ziehbar und erklärt · Design-Vorlagen (neu in 0.75)

- **Prognose-Graph groß:** füllt im Office-Layout fast die ganze Höhe; die Kennzahlen darunter erreicht man per Scrollen.
- **Größe ziehen:** Unter jedem Diagramm liegt eine Leiste – daran zieht man es höher oder flacher (je Ansicht gemerkt,
  Doppelklick = Standard). Das Detailpanel rechts lässt sich an seiner linken Kante breiter oder schmaler ziehen.
- **Diagramm ⇄ Tabelle** und **Kopieren** an jedem Diagramm: dieselben Zahlen als Tabelle (Vorleseprogramm, Nachlesen)
  bzw. für Excel.
- **Klick ins Diagramm** (Monat/Woche): rechts im Detailpanel alle Werte dieser Stelle und die Berechnung dazu.
- **ƒx Berechnung:** blendet unter dem Diagramm ein, wie gerechnet wird – in Worten, als Formel mit echten Werten und
  mit der Grundlage. Quelle ist der neue **Kennzahlen-Katalog** (modern/kennzahlen_katalog.py), der die Rechnung
  so beschreibt, wie sie im Programm läuft (Modellwahl per Backtest, Bänder aus Blindtest-Fehlern, Verträge, Kapazität).
  Werte als anklickbare Knöpfe führen zur Liste dahinter (z. B. nicht nutzbare Zimmer, Anreisen).
- **Engpass-Zone in der Prognose:** rot hinterlegt, wo die obere 80 %-Grenze die Kapazität erreicht.
- **Engpässe als Heatmap** Woche × Art (frei nach Planung, EMR, Doppel UWT, frei jetzt): orange = knapp, rot = kritisch,
  jeweils mit Symbol; Klick öffnet die Einzelheiten der Woche.
- **Design-Vorlagen** (Datei → Optionen → Farben & Design): Petrol, Nordic Slate, Sand (warm), Dunkel · Präsentation,
  Hoher Kontrast – ein Klick setzt Farbe, Helligkeit, Färbung und Titelleiste. Statusfarben bleiben immer gleich.
- **Knöpfe** Klar · Weich · Kontur · Kräftig und **Symbole** Linie · Gefüllt · Rund (Anzeige & Schrift) – gelten jeweils
  für alle Knöpfe bzw. Symbole; alle Symbolstile sind im Programm enthalten (offline).
- **Hoher Kontrast:** schwarz auf weiß, kräftige Ränder, deutlicher Fokusrahmen.

## Arbeitsfläche aus einem Guss (neu in 0.74)

Umgesetzt nach den Entwürfen 1–6 (Konzept „Arbeitsfläche v2“ plus Challenge). Gilt im Layout „Office“.

- **Eine Kontextzeile:** Seitenkopf und Leiste sind eine Zeile – immer in derselben Reihenfolge: Titel → Kontext (Haus,
  Datum ‹ ›, Anreise) → Filter-Chips → Suche → Filter → ⋯ → **Hauptaktion rechts außen**. Auf 27 von 29 Ansichten
  einzeilig; der Inhalt beginnt bei 215 px statt 263–320 px.
- **Mehr Zeilen:** Tabellenzeilen 36 px (Standard), 28 px (Kompakt), 44 px (Komfort, neu unter Datei → Optionen).
  Zimmer · Liste zeigt bei 1440 × 900 jetzt 13 statt 9 Zeilen, kompakt 17. Tabellenköpfe bleiben beim Scrollen stehen.
- **Menüband einklappen mit Strg+F1** (wie in Office) – beim Zeigen auf die Registerkarten klappt es schwebend auf.
- **Detailpanel rechts angedockt:** Zimmerkarte und Personen öffnen rechts (420/480 px), die Liste bleibt sichtbar und
  bedienbar – ein Klick auf das nächste Zimmer wechselt die Karte, Esc schließt.
- **Zimmer · Liste/Karten:** Haus als Auswahl, Stichtag ‹ Datum ›, Zustände als Chips, Schnellfilter (Mängel, Vinyl …)
  unter „Filter“, Drucken/Excel unter ⋯, Bearbeiten als Symbolknopf; die Zahlen stehen unten in der Statusleiste.
- **Übersicht, Defekte Zimmer, Änderungen:** Datum als Kontext, Drucken/Excel unter ⋯; Defekte: Hauptaktion „Für Mail
  kopieren“. **Zuteilen:** „Alle Vorschläge übernehmen (n)“ rechts in der Kontextzeile.
- **Heute:** fünf Sprung-Kacheln mit Pfeil, links „Offene Aufgaben“ (60 %), rechts freie Zimmer nach Planung (kompakt),
  die nächsten 7 Tage und Outlook – ohne Scrollen sichtbar.
- **Feste Skalen:** Schrift 12–24 px in sechs Stufen, keine Großbuchstaben-Titel, keine Monospace, gleich breite Ziffern;
  Bedienelemente 32 px; Null-Chips bleiben grau stehen (feste Positionen).
- **Eine Symbolfamilie:** alle Symbole als Umriss-Symbole (im Programm enthalten, auch offline); Symbol-Wörterbuch und
  Statusfarben in modern/arbeitsflaeche.py. „Ohne Zimmer“ ist jetzt ein Warn-Badge (orange) statt rosa.
- **Statusleiste wie in Excel:** zeigt die Zahlen der Ansicht (z. B. „336 Zimmer · 0 belegt …“).

## Datei → Exportieren (neu in 0.73)

Wie in Office in der Backstage-Ansicht, für jede Seite:

- **Als PDF speichern:** die aktuelle Ansicht ohne Menüband (Druckdialog → „Als PDF speichern“).
- **Tabellen dieser Ansicht als Excel:** Die gerade angezeigten Tabellen werden **so, wie sie gefiltert sind**,
  ausgelesen – je Tabelle ein Blatt, mit fetter Kopfzeile, Filter, fixierter Kopfzeile und passenden Spaltenbreiten;
  Zahlen werden als Zahlen übernommen. Gilt für jede Seite mit Liste (Anreisen, Personen, Zimmer-Liste, Mieter,
  Termine, Inventar, Änderungen, Stammdaten, Steuerungstabellen …). Gespeichert im Export-Ordner, wird danach geöffnet.
- **In die Zwischenablage:** dieselben Tabellen tabulatorgetrennt – in Excel mit Strg+V einfügen.
- **Fertige Exporte der Seite:** die gestalteten Excel-Listen, die es schon gab (Anreise, Zimmer mit „frei bis“,
  Belegung am Tag, Mängelliste für den FM, Änderungen, Inventarliste).
- Sicherheit: Aktionsknöpfe werden nicht exportiert – ein noch **nicht übernommener** Zimmervorschlag erscheint in der
  Excel-Datei also nicht als Zimmer. Symbole und Häkchen-Spalten fallen weg.
- Auch über die Befehlssuche: „excel“, „export“, „pdf“, „zwischenablage“.

## Komplette Farbdesigns: Färbung „Ganzes Design“ und Helligkeit „Gedämpft“ (neu in 0.72)

Unter *Datei → Optionen → Farben & Design* (je PC, wirkt sofort):

- **Färbung:** **Nur Akzent** (wie bisher: Titelleiste, Symbole, Knöpfe) oder **Ganzes Design** – dann nehmen
  Seitenhintergrund, Karten, Menüband, Registerleiste, Ränder, Text und Statusfarben Abstufungen des Farbtons an.
- **Helligkeit:** **Hell · Gedämpft · Dunkel**. „Gedämpft“ ist etwas dunkler wie „Dunkelgrau“ in Office, aber im
  Farbton – kein hartes Schwarz. Umschalten auch unten rechts in der Statusleiste (Hell → Gedämpft → Dunkel).
- **Farbton:** jedes der 12 Farbschemata oder eine eigene Farbe (48 Felder oder frei gemischt) – ein Generator rechnet
  daraus je Stufe rund 20 abgestimmte Töne.
- **Lesbarkeit geprüft:** Haupttext hell ≥ 12 : 1, gedämpft/dunkel ≥ 7 : 1 (WCAG AAA), Nebentext ≥ 6,5 : 1, leiser
  Text ≥ 4,5 : 1, Akzent ≥ 4,5 : 1 – automatisch für jede Farbe (in den Tests für 15 Farben × 3 Stufen × 2 Stärken).
- Rot, Orange und Grün behalten ihre Bedeutung; in gedämpft/dunkel sind sie heller, damit man sie gut sieht.
- Wer bisher „dunkel“ eingestellt hatte, bleibt auf „Dunkel“; der bisherige Hell/Dunkel-Schalter der anderen Layouts
  funktioniert weiter. „Zurücksetzen → Farben & Design“ setzt auch Färbung und Helligkeit zurück.

## Befehlssuche in Strg+K – „Was möchten Sie tun?“ (neu in 0.71)

Das Suchfeld oben (oder **Strg+K**) findet jetzt nicht nur Personen und Zimmer, sondern auch **Befehle**:

- **Alles aus dem Menüband**, aus *Datei*, Titel- und Statusleiste – mit Fundort („Zimmer & Haus → Betrieb“). Die Liste
  baut sich aus dem Band selbst; was dort steht, findet die Suche immer.
- **Deutsche Suchwörter:** „abtippen“ → Firmenprogramm, „kaputt“/„Mängel“ → Defekte Zimmer, „pdf“ → Drucken,
  „backup“ → Informationen & Sicherung, „dunkel“ → Hell/Dunkel, „mietvertrag“ → Neuer Mieter. Umlaute egal.
- **Aktionen aus den Seiten:** Neuer Termin, Neuer Mieter / Mietvertrag, Wochenblatt drucken, Aufgaben-Center,
  Optionen (Farben, Diagramme, Schrift & Zoom).
- **Zimmer + Stichwort:** „2-408 Mangel“, „3.1-E05 sperren“ → öffnet die Zimmerkarte (dort Mangel, Sperre, Verlauf).
- **Fragen:** „Wie viele Zimmer sind im Dezember frei?“ → geht direkt an *Fragen & Zahlen* und wird beantwortet.
- **Aufträge:** Mehrere Wörter, z. B. „2-408 Heizung defekt“ → „Als Auftrag an die Assistenz“.
- Leeres Feld: **Vorschläge** (Zuteilen, Tagesübersicht, Zimmer-Übersicht, Neuer Termin, Drucken, Hilfe, Optionen).
- Bedienung: ↑ ↓ wählen, Enter ausführen, Esc schließen. Gilt in allen Darstellungen, nicht nur im Menüband.

## Zimmerzustände: vier Zustände, zwei Markierungen (neu in 0.70)

Bisher gab es sieben Kacheln, die sich überschnitten (frei · nicht bezugsfertig · belegt · geplant · gesperrt · mit
Mängeln · unbewohnbar) – ein unbewohnbares freies Zimmer zählte z. B. als „frei“ **und** als „unbewohnbar“. Jetzt:

| Zustand (genau einer je Zimmer, zusammen = alle Zimmer) | Regel |
|---|---|
| **frei** | mindestens ein Bett frei und bewohnbar (Doppelzimmer mit einem freien Bett gestrichelt) |
| **geplant** | nur geplant, noch nicht eingezogen |
| **belegt** | alle Betten belegt – auch mit schwerem Mangel (dann warnt die Markierung) |
| **nicht nutzbar** | gesperrt laut Gebäudeplan **oder** frei, aber wegen eines Mangels unbewohnbar (gestreift; roter Rahmen = Mangel) |

| Markierung (kann auf jedem Zustand liegen) | Bedeutung |
|---|---|
| **nicht bezugsfertig** (Besen) | Reinigung bis zum Tag offen oder dringender Mangel – **zuteilen geht trotzdem** |
| **mit Mangel** (!) | offener Mangel jeder Stufe, auch an belegten Zimmern |

- Bewusst: Ein freies Zimmer mit offener Reinigung ist **frei** (nicht „nicht nutzbar“) – die Reinigung kommt vor der
  Anreise; sonst würden am Anreisetag zu wenige Zimmer als frei gezählt.
- Gilt überall gleich: Zimmer-Übersicht (Chips = Legende und Filter: links Zustände, rechts Markierungen), Zimmer-Liste
  (Filter „Nicht nutzbar“), Zimmerkarten, Anreisen (Zimmer am Anreisetag), Heute („Zimmer nicht nutzbar“ – rot nur,
  wenn Zimmer wegen eines Mangels unbewohnbar sind; gesperrte sind geplant und kein Alarm; Klick öffnet die gefilterte
  Übersicht) und der Leitstand.
- Gerechnet wird nur in der neuen Oberfläche; Gebäudeplan, Druck/Excel-Listen und das Hauptprogramm bleiben unverändert.
  Gemerkte Filter und Sprünge mit „gesperrt“ oder „unbewohnbar“ werden zu „nicht nutzbar“.

## Menüband und Arbeitsfläche nach zwei Reviews (neu in 0.69)

**Menüband – jeder Arbeitsbereich ist eine Registerkarte, seine Ansichten stehen sichtbar im Band** (kein Zielen auf ▾):

| Registerkarte | Inhalt |
|---|---|
| **Datei** | Drucken … (Strg+P) · Importieren · Informationen & Sicherung · Optionen |
| **Start** | Tagesübersicht · Aufgaben · Termine · Kalender · Aufträge · Mails · Fragen & Zahlen |
| **Anreisen** | Zuteilen · Personen · Abreisen · RIOS-Daten · Mieter |
| **Zimmer & Haus** | Übersicht · Zeitstrahl · Liste · Karten · Reinigung · Defekte Zimmer · Vorschau 6 Wochen · Facility-Checks |
| **Auswertung** | Überblick · Belegung · Prognose · Maßnahmen · Engpässe · Steuerung ▾ (Leitung, abschaltbar) |
| **Verwalten** | Inventar ▾ · Zimmer-Stammdaten · Änderungen |
| **Diagramm** *(Kontext, nur Auswertung/Steuerung)* | Linie · Fläche · Säulen · Elemente ▾ · Legende ▾ · Gruppenpfeil ↘ = Diagrammoptionen |

- **Titelleiste:** Rückgängig, Aktualisieren · INNternat · **Standort ▾** (nur noch hier) · Suche · Glocke · Hilfe.
- **Statusleiste wie Word/Excel:** Bereit · Datenstand · Version · **Kompakt · Vollbild · Hell/Dunkel · − 100 % +**.
  Die Registerkarte „Ansicht“ entfällt dafür.
- **Datei → Optionen** fasst Einstellungen und Optionen zusammen: Farben & Design, Anzeige & Schrift, Diagramme,
  **Oberfläche** (Aufbau, Leitstand, „Leitung anzeigen“ je PC), **Programm** (Allgemeine Einstellungen,
  Zimmer-Stammdaten, Sicherung), Zurücksetzen.
- Ein **Punkt am Reiter** zeigt, wo die offene Seite liegt, wenn gerade eine andere Registerkarte offen ist.
- Umbenannt: Auswertung „Lage“ → **Überblick**, „Zimmer & Engpässe“ → **Engpässe**.

**Arbeitsfläche – Inhalt zuerst:**
- **Kennzahlen als eine Zeile flacher Chips** statt großer Kacheln; Null-Werte erscheinen nicht als Chip (auf Heute
  bleiben die fünf Tageszahlen, Null grau). Ein Klick filtert bzw. springt wie bisher.
- **Heute:** keine zweite große Überschrift mehr – der Titel lautet „Heute · Donnerstag, 05.11.2026“; „Erste Schritte“
  ist eine schmale, schließbare Leiste (öffnet die Hilfe). Die erste Aufgabe beginnt bei etwa 375 statt 750 px.
- **Anreisen · Zuteilen:** Der grüne Vorschlag steht als **1-Klick-Knopf direkt in der Zimmerspalte** („✓ 3.1-101“),
  daneben „andere …“. **„Alle Vorschläge übernehmen“** steht links direkt über der Tabelle. Tabelle ab etwa 310 statt
  400 px.
- **Zimmer · Übersicht:** **eine** Tagesauswahl (‹ Datum ›, „Heute“ nur wenn ein anderer Tag gewählt ist) statt zwei.

**Bewusst nicht übernommen:** Seitenfilter ins Menüband (sie bleiben in einer Zeile direkt über dem Inhalt – nah an der
Arbeit, und kein Umbau aller Seiten); weitere Kontext-Registerkarten. **Später:** Zimmerzustände auf frei / geplant /
belegt / nicht nutzbar + Mängel-Markierung (ändert die Fachlogik), Befehlssuche in Strg+K, Datei → Exportieren,
Rechte je Benutzer. *(Zimmerzustände: umgesetzt in 0.70.)*

## Glocke und Hilfe in der Titelleiste, Drucken unter Datei (neu in 0.68)

- **Glocke** oben rechts in der Titelleiste (wie in Office): rote Zahl = ungelesene Neuigkeiten, Klick öffnet die Liste.
  Die Schaltfläche „Neuigkeiten“ im Band entfällt dafür.
- **Hilfe** (**F1**, „?“ in der Titelleiste oder *Datei → Hilfe*): öffnet sich immer zur gerade offenen Seite und
  Ansicht („Diese Seite“), dazu *Erste Schritte*, *Tastenkürzel* und *Info* (Version, Standort).
- **Drucken** (*Datei → Drucken …*, wie die Backstage-Ansicht): **aktuelle Ansicht drucken** – nur der Arbeitsbereich,
  ohne Menüband und Leisten, über die ganze Länge (auch mit **Strg+P**) – oder eine **fertige Druckausgabe der Seite**:
  Anreiseliste, Schlüsselliste, Zimmerschilder (Anreisen), Abreiseliste, Reinigungsliste, Wochenblatt, Zimmerliste
  mit/ohne Namen, FM-Mängelbericht. Im Druckdialog lässt sich auch „Als PDF speichern“ wählen.
- Auswertung ohne Pivot-Datei: Der Hinweis hat jetzt einen Knopf „Daten & Import öffnen“.
- Der Prüfauftrag `Prompt_Menueband_Challenge.md` (nicht im Repo) umfasst jetzt auch die **Arbeitsfläche** unter dem
  Menüband (Kopf, Kennzahlen, Inhalt) mit eigenen Thesen zum Prüfen.

## Menüband aufgeräumt: jeder Befehl an einer Stelle, Split-Buttons, Kontext-Registerkarte (neu in 0.67)

Regeln wie in Office: jeder Befehl genau einmal; *Start* = Tagesgeschäft; höchstens ca. 8 Schaltflächen je
Registerkarte; Seltenes in *Datei* oder in Ausklappmenüs; was nur zu einer Seite passt, als Kontext-Registerkarte.

| Registerkarte | Inhalt |
|---|---|
| **Datei** | Drucken … · Einstellungen · Sicherung & Verlauf · Standort wechseln · Hilfe · Optionen (seit 0.68) |
| **Start** | Tagesübersicht · Aufgaben (Zahl, rot bei Dringendem) · Anreisen ▾ · Zimmer ▾ · Reinigung ▾ · Mieter |
| **Termine & Post** | Termine ▾ · Aufträge · Mails · Fragen & Zahlen (Neuigkeiten seit 0.68 als Glocke oben) |
| **Auswertung** | Lage · Belegung · Prognose · Maßnahmen · Zimmer & Engpässe · Steuerung ▾ |
| **Verwalten** | Daten & Import · Inventar ▾ · Zimmer-Stammdaten · Änderungen |
| **Ansicht** | Farben ▾ · Hell/Dunkel · Zoom ▾ · 100 % · Kompakt · Vollbild · Layout ▾ (inkl. Leitstand) |
| **Diagramm** *(nur auf Auswertung/Steuerung)* | Linie · Fläche · Säulen · Elemente ▾ (Häkchen) · Legende ▾ · Diagrammoptionen |

- **Split-Buttons** (▾): oben klicken öffnet die Standardansicht (z. B. Zimmer → Übersicht), der Pfeil die übrigen.
- **Kein Doppeltes mehr im Seitenkopf:** Die Ansichts-Umschalter, der Aufgaben-Knopf und der Datenstand entfallen im
  Menüband-Layout (Band bzw. Statusleiste zeigen sie). Dafür nennt der Titel die Ansicht, z. B. „Auswertung · Maßnahmen“.
  Filter der Seiten (Haus, Zeitraum …) bleiben im Seitenkopf.
- Schriftart und großes Menüband stehen nur noch unter *Datei → Optionen* (selten gebraucht).
- Ein Prüfauftrag für eine zweite Meinung zur Anordnung liegt als `Prompt_Menueband_Challenge.md` bereit (nicht im Repo).

## Optionen wie in Office: Farben, eigene Akzentfarbe, Zoom, Schrift, Diagrammtyp (neu in 0.66)

Alles ist persönlich je PC und wirkt sofort. Erreichbar über **Datei → Optionen**, die Registerkarte **Ansicht** im
Menüband oder *Einstellungen → Optionen …*.

- **Farben & Design:** Hell/Dunkel; zwölf **Farbschemata** (Petrol als Standard aus dem Corporate Design, Türkis, Blau,
  Marineblau, Grün, Oliv, Violett, Beere, Rot, Orange, Braun, Graphit); **eigene Akzentfarbe** wie in Windows – 48
  Farbfelder oder frei gemischt (Hex). Zu helle Farben werden automatisch so weit abgedunkelt (im Dunkelmodus
  aufgehellt), dass Schrift lesbar bleibt (Kontrast mind. 4,5 : 1). **Titelleiste** farbig, hell oder dunkel. Die
  Akzentfarbe gilt für Titelleiste, Symbole, Knöpfe und die Prognoselinien in den Diagrammen.
- **Statusfarben bleiben fest:** Rot (kritisch), Orange (Warnung) und Grün (frei) ändern sich nie – sie tragen Bedeutung.
- **Anzeige & Schrift:** **Zoom** 50–200 % für den Inhalt (Menüband und Statusleiste bleiben gleich groß) – auch unten
  rechts in der Statusleiste (− 100 % +) und unter *Ansicht → Zoom*. **Schriftart** (Segoe UI, Aptos, Calibri, Arial,
  Verdana, Tahoma, PT Sans, Bahnschrift, Georgia – nur unter Windows vorhandene Schriften), **Dichte**, **großes
  Menüband** für Touch und große Monitore.
- **Diagramme:** **Typ** Linie, Fläche oder Säulen für alle Verläufe (Belegung, Prognose, Maßnahmen, Steuerung);
  Linien glätten, Datenpunkte, Datenbeschriftungen (bei kurzen Reihen), Gitternetzlinien, Legende oben/unten/aus,
  Animation. Unsicherheitsbänder, Kapazitäts- und Vergleichslinien (gepunktet, z. B. Rückwärtstest) bleiben, wie sie
  sind; Prognose-Säulen erscheinen heller als Ist-Säulen. Mit Vorschau im Dialog.
- **Zurücksetzen** je Bereich oder alles.
- Behoben: Der Szenario-Vergleich in der Prognose brach mit einem Fehler ab (fehlender Planungszeitraum).

## Menüband wie in Office, sachliche Überschriften, Leitstand aufgeräumt (neu in 0.65)

- **Neue Darstellung „Menüband (wie Office)“** – vertraut wie Word und Excel, damit der Einstieg leichtfällt. Einschalten:
  unten rechts *Weitere Darstellungen → Layout → Menüband (wie Office)* oder unter *Einstellungen*. Zurück geht es im
  Menüband unter *Ansicht → Layout*.
  - **Titelleiste** mit Rückgängig und Aktualisieren (Schnellzugriff), Programmname, Suchfeld (Strg+K) und Standort.
  - **Registerkarten** *Datei · Start · Belegung · Planung · Auswertung · Verwalten · Ansicht*. Jede Karte hat Gruppen
    mit großen, leicht erkennbaren Symbolen; kleinere Befehle stehen gestapelt daneben. Schaltflächen mit ▾ öffnen ein
    **Ausklappmenü** (z. B. *Zimmer ▾* mit Übersicht, Zeitstrahl, Liste, Defekte Zimmer …). Die offene Seite ist im
    Band hervorgehoben; an *Aufgaben* steht die Zahl (rot bei Dringendem).
  - **Datei** (farbig, links): Daten einlesen, Sicherung & Verlauf, Einstellungen, Standort wechseln, Leitstand, Info.
  - **Statusleiste** unten: Bereit · Standort · offene/dringende Aufgaben · Datenstand · Version.
  - Hell (Standard) und dunkel; die Seiten selbst sind dieselben wie in den anderen Darstellungen.
- **Sachliche Überschriften:** „Der Tag im Griff.“ heißt jetzt **Tagesübersicht**, darunter z. B. „2 dringende
  Aufgaben, 3 weitere offen.“ Die Kachel „Jetzt klären“ heißt **Dringend**, „Als Nächstes“ **Offene Aufgaben**, die
  Einführung **Erste Schritte** (Aufgaben, Kennzahlen, Zimmer zuteilen, Rückgängig, Suche).
- **Leitstand ohne Fachjargon:** Bereiche *Disposition · Verwaltung · Auswertung · Bau & Budget* (statt „Akten &
  Post“, „Radar & Prognose“); „Inspektor“ heißt **Details**, „Sofort klären“ **Offene Aufgaben**, Tastenkürzel ohne
  „Bühne/Omnibar“; Symbole statt Emojis (Etagenplan, Zeitstrahl, Abtipp-Modus, Klassische Ansicht, Rückgängig).
- **Leitstand – mehr Platz:** In den Bereichen 2–4 klappt die Details-Spalte weg, solange dort nichts steht; sie
  erscheint, sobald ein Formular oder eine Auswahl angezeigt wird.

## Heute entschlackt, Zimmer 2-517 (neu in 0.64)

- **Eine Ansicht statt drei:** *Heute* zeigt nur noch die Tageszentrale. Der Umschalter Tageszentrale/Postfach/Übersicht
  ist weg, die frühere Übersicht (und der Newsfeed) entfallen. Das Postfach gibt es weiter – als Vertiefung über
  „Fälle ansehen“, „Alle im Postfach“ oder oben „Alle Aufgaben (n)“; dort führt „← Tageszentrale“ zurück.
  Pfeiltasten, L (lösen) und S (später) funktionieren im Postfach wie bisher.
- **Ein Knopf oben rechts:** Glocke und Aufgaben-Knopf sind zusammengelegt. Der Knopf „Aufgaben“ zeigt eine **rote Zahl
  nur, wenn etwas dringend ist**; ungelesene Neuigkeiten erscheinen als kleiner Punkt. Im Aufgaben-Center (Taste A)
  öffnet „Neuigkeiten (n neu)“ die bisherige Liste.
- **Weniger Zahlen in der Leiste:** Am Menüpunkt *Heute* steht nur noch die Zahl der dringenden Aufgaben (rot) – keine
  graue Gesamtzahl mehr.
- **Zimmer 2-517** (Haus 2, 5. Etage, 1 Bett) ist am Standort Goslar fest im Programm, auch wenn es im Gebäudeplan
  fehlt. Ein eigener Eintrag unter *Einstellungen → Zimmer-Stammdaten* geht vor.
- Die Leitstand-Workbench ist davon nicht betroffen.

## Neuanmeldungen: realistische Spannen, Obergrenze, Holt-Winters (neu in 0.63)

* **Spannen in Personen statt Prozent:** Bisher wurden die Fehler aller Hauptmaßnahmen in Prozent zusammengefasst –
  die hohen Prozentfehler kleiner Maßnahmen (3 statt 4 = −25 %) machten die Spanne großer unrealistisch breit (z. B.
  2–37). Jetzt zählen Abweichungen in „Wurzel-Einheiten“ ((Ist − Schätzung)/√Schätzung): Bei Zählwerten wächst die
  Streuung etwa mit der Wurzel, 3 ± 2 ist üblich, 18 ± 12 nicht. Beispiel aus den Tests: erwartet 17 → 80 %: 13–22,
  95 %: 12–23. Der Rückwärtstest zeigt weiter, wie oft das Ist im Band lag.
* **Obergrenze je Maßnahme („max. je Welle“):** in der Wirtschaftsplan-Tabelle einstellbar (z. B. VW 26 Plätze). Ohne
  Angabe gilt automatisch die höchste Startwelle der letzten 5 Jahre + 15 %. Erwartung und Spannen gehen nie darüber
  (außer schon Gebuchtes liegt darüber).
* **Zwei weitere Verfahren im Rückwärtstest:** *Holt-Winters (beide Startwellen gemeinsam)* – Niveau und Trend aus
  Winter- und Sommerwelle zusammen, je Welle ein eigener Saisonanteil (doppelt so viele Werte wie „je Welle“); *Anteil
  am Gesamttrend* – Trend über alle Hauptmaßnahmen (stabiler), verteilt nach dem Anteil der Maßnahme. Gewählt wird
  weiter automatisch das Verfahren mit dem kleinsten Fehler an den eigenen Daten.

## Leitstand-Workbench – zweite Oberfläche zum Umschalten (neu in 0.62)

Ein komplett anders aufgebauter Bildschirm (eigener DOM-Baum, `modern/leitstand_ui.py`), umschaltbar je PC über den
Knopf in der Kopfzeile bzw. „⇄ Ansicht wechseln“ oder **Strg+Umschalt+L**. Gleiche Daten und Handlungen: `Leitstand`
ist eine Unterklasse von `Ansicht` – Speichern über `aendern`/`kern._schritt` (Schreibsperre), Verlauf, Rückgängig.

* **Kommandobrücke (40 px):** vier Bühnen [1] Disposition · [2] Akten & Post · [3] Radar & Prognose · [4] Bau & Budget
  (Tasten 1–4), Live-Omnibar (filtert beim Tippen; `/` oder Strg+K; Enter: Zimmer bzw. Person öffnen, ein Auftrag mit
  mehreren Wörtern geht an die Assistenz), Stand, **Rückgängig im Klartext** („↶ Rückgängig: Erika → 2-204“),
  📌 Abtipp-Modus, ⇄ Ansicht wechseln.
* **Bühne Disposition, drei Spalten:** links der Arbeitsstrom (3 Zahlen: dringend · ohne Zimmer · Reinigung; Sofort
  klären, Anreisen mit Badges m/w und „?“ bei Schätzung, Tier, EMR, Allergie, NEU; Zur Info – mit ↑ ↓); in der Mitte die
  **Gebäude-Matrix** je Haus und Etage (Zellen mit Status, Bewohner, Mangel „!“, Abreise ↗) mit Ebenen Belegung ·
  Abreisen 7 Tage · Mängel und den Umschaltern Etagen · Zeitstrahl · Reinigung. Ist links eine Person gewählt, leuchten
  die passenden Zimmer, der Vorschlag hat einen grünen Rahmen, unpassende sind abgeblendet – **Klick weist zu** (nur
  freie, passende; Gästezimmer weiter nur von Hand), **Enter** nimmt den grünen Vorschlag. Rechts der **Inspektor**: Person
  (Vorschläge mit Begründung, Hinweis bei geschätztem Geschlecht, Warnung „Allergiker + Mangel“), Zimmer (die volle
  Zimmerkarte), Aufgabe – und **alle Formulare** der bisherigen Oberfläche, fest angedockt statt Schiebe-Panel, mit gelbem
  Rahmen „Ungespeichert“.
* **Bühnen 2–4:** links die Arbeitslisten (Firmenprogramm, Mieter, Termine, Assistenz, Personen, Abreisen, Inventar,
  Daten & Import, Einstellungen bzw. Lage, Prognose, Maßnahmen, Engpässe bzw. die Bereiche der Steuerung), in der Mitte
  das bestehende Werkzeug, rechts der Inspektor. Die Reiter der Seiten stehen nur links (nicht doppelt).
* **Tastenleiste (26 px)** mit den gültigen Kürzeln, „?“ zeigt alle.
* **Corporate Design:** PT Sans, Petrol #134F4F/#007F7F/#009A9B, Orange #EF7D00, Grau #5E6E6E, Grund #F4F6F5. PT Sans
  wird aus `Daten\Vorlagen` genommen, wenn die Schriftdateien dort liegen (z. B. `PTSans-Regular.ttf`,
  `PTSans-Bold.ttf`), sonst die installierte Schrift bzw. Segoe UI.
* **Noch nicht im Leitstand:** Zimmertausch in einem Schritt, Beurlaubung, Drag-Vorschau im Zeitstrahl,
  Abgleich-Diff, die flache „Planen“-Maske (Bühne 4 zeigt bis dahin die bisherige Steuerung) – das sind neue Funktionen,
  nicht nur Oberfläche.

## Sperre früher beenden, Zimmer trotzdem nehmen, Vertragsjahr (neu in 0.61)

* **Früher frei (fertig renoviert):** Ist ein Zimmer laut Gebäudeplan noch gesperrt, wird aber früher fertig, steht in
  der Zimmerkarte unter *Sperre* „Fertig renoviert – frei ab …“ – mit Haken „Ich habe geprüft …“. Die Sperre endet dann
  am Vortag; Planung, Suche, Auslastung und Mietverträge sehen das Zimmer ab dem Tag als frei. „Zurücknehmen“ stellt
  den Stand laut Gebäudeplan wieder her. Ablage `modern_sperre_ende.json` (mit gesichert), Verlauf, Rückgängig. Der
  Gebäudeplan und das bisherige Programm bleiben unverändert.
* **Zimmer trotzdem nehmen:** Passt ein Zimmer laut Plan nicht (gesperrt, belegt …), lehnen „Neuer Mieter“ und
  „Vertrag bearbeiten“ es mit Grund ab. Mit dem Haken „Zimmer trotzdem nehmen … ich habe es geprüft“ wird es trotzdem
  übernommen; im Verlauf steht „Zimmer trotz Hinweis gewählt“ mit dem Grund.
* **Jahr der Vertragsnummer:** Die Nummer beginnt immer mit dem Jahr des Vertrags – dem Jahr, in dem er erstellt wird,
  oder dem Jahr des Mietbeginns, wenn das später ist (im Dezember 2026 für Januar 2027 → „27-…“). Der Vorschlag folgt
  dem Mietbeginn; eine Nummer mit falschem Jahr wird abgelehnt.
* **Vertragsnummer nachträglich ändern:** In „Vertrag bearbeiten“ ist die Nummer jetzt änderbar; passt sie nicht zum
  Vertragsjahr, gibt es einen Hinweis mit Vorschlag zum Übernehmen. Zimmerplan und Kennzeichen „flexibel“ ziehen mit,
  die Unterlagen werden mit der neuen Nummer erstellt (alte Dateien bleiben liegen).

## Mietvertrag bearbeiten (neu in 0.60)

* *Mieter* → Stift-Symbol in der Zeile: **Vertrag bearbeiten**. Änderbar sind Anrede, Name, Zimmer, Mietbeginn und
  -ende, Miete, Fläche, Schlüssel, Kaution, E-Mail und „flexibel“; die Vertragsnummer bleibt.
* Das Zimmer-Auswahlfeld zeigt die passenden Zimmer im Zeitraum (das eigene blockiert sich nicht); ein belegtes oder
  unpassendes Zimmer wird beim Speichern abgelehnt – mit Grund.
* Der Zimmerplan zieht mit, im Verlauf steht je Änderung „vorher → nachher“, Rückgängig wie immer. Auf Wunsch werden
  die Unterlagen (PDF) gleich neu erstellt. Wird das Ende geändert, ist die Mail zum Vertragsende wieder offen.

## Mieter ohne Männer-Regel (neu in 0.59)

* Zimmer mit Bad über den Flur (Haus 6) sind weiter nur für Männer – **außer für Mieter**: Mieterinnen dürfen dort
  wohnen, auch wenn das Geschlecht unbekannt ist. Alle übrigen Regeln (Mieter nur Haus 6, belegt/gesperrt …) gelten.
* Die Rückfrage „Geschlecht unbekannt/geschätzt – bitte prüfen“ entfällt bei Mietern im Einzelzimmer.
* Umgesetzt in `modern/regeln_kern.py` (Abschnitt „0.59“): Die Prüfung `passt`, die Erklärung „warum kein Zimmer“ und
  der Vorschlag des Hauptprogramms werden zur Laufzeit ergänzt – `belegung/zimmerplan.py` bleibt unverändert. Das
  bisherige PySide-Programm kennt die Ausnahme deshalb nicht.

## Werte im Diagramm, Rückwärtstest je Welle, Live-Suche, Tasten (neu in 0.58)

* **Maßnahmen-Diagramm ablesbar:** Beim Darüberfahren je Welle Ist bzw. erwartet, schon gebucht, 80-%- und 95-%-Band
  in Personen; an den Prognosepunkten stehen die Werte (bei bis zu 3 Linien).
* **Rückwärtstest im Diagramm** (gepunktet): was das Verfahren für jede vergangene Welle damals geschätzt hätte, mit der
  damals bekannten Spanne (nur aus Fehlern früherer Wellen) – und ob das Ist im 80-/95-%-Band lag. Darunter und in der
  Verfahrenstabelle: „im 80-%-Band x von y“ – ideal etwa 80 % bzw. 95 %.
* **Spannen korrigiert:** Die Fehler werden jetzt relativ zur Schätzung gemessen (vorher zum Ist – die Bänder lagen
  dadurch leicht schief und waren zu eng); bei wenigen Testwerten werden sie geweitet (80 %: 1 + 2,5/n, 95 %: 1 + 8/n).
* **UWT** ist in den Maßnahmen ausgeblendet (eigene Planung); bei Bedarf unter „Ausgeblendete Maßnahmen“ zurückholen.
* **Live-Suche** in Zimmer-Liste, Anreisen → Personen und Inventar: sucht beim Tippen (kurz innehalten genügt), der
  Cursor bleibt im Feld. Enter geht weiter.
* **Ein-Tasten-Kürzel** (nie in Eingabefeldern): *Postfach* L = Aufgabe lösen, S = später, ↑ ↓ wählen. *Abtipp-Modus*
  1–6 = Feld kopieren, E = eingetragen, N oder → = überspringen, ← = zurück. Die Tasten stehen jeweils darunter.

## Neuanmeldungen mit 80-%- und 95-%-Spanne (neu in 0.57)

* Jede erwartete Startwelle hat zwei Spannen: mit 80 % bzw. 95 % Wahrscheinlichkeit liegen die Neuanmeldungen darin.
  Berechnet aus den Fehlern des Rückwärtstests (10.–90. bzw. 2,5.–97,5. Perzentil); bei weniger als 40 Testwerten
  wird die 95-%-Spanne aus der 80-%-Spanne hochgerechnet (× 1,96 / 1,28) – die äußersten Fehler wären sonst Zufall.
  Schon Begonnene und Gebuchte sind die Untergrenze.
* **Diagramm „Je Maßnahme“:** innen 80 %, außen 95 % als Band um die gestrichelte Linie (bei „Ein Diagramm“ nur, wenn
  eine Maßnahme gewählt ist – sonst unlesbar).
* **Tabelle für den Wirtschaftsplan:** Umschalter „Spanne 80 % | 95 %“, beide Spannen im Tooltip; die Summenzeile zeigt
  ebenfalls eine Spanne – schmaler als die Summe der Einzelspannen, weil sich Abweichungen teils ausgleichen.
* **Kennzahl „Erwartet <Jahr>“:** mit 80-%- und 95-%-Spanne.

## Maßnahmen: Neuanmeldungen je Startwelle für den Wirtschaftsplan (neu in 0.56)

*Auswertung → Maßnahmen* zeigt nicht mehr den Bestand (eine zweijährige Maßnahme trägt zwei Jahrgänge übereinander),
sondern wie viele **neu** beginnen – alle Teilnehmenden, Pendler und Internat.

* **Startwellen statt Kalender-Halbjahr:** Winterstart = November bis April (zählt zum Jahr des Januars), Sommerstart =
  Mai bis Oktober. So liegen Januar- und Juni-Starts getrennt (ein Halbjahr Jan–Jun hätte beide zusammengeworfen).
* **Neuanmeldung** = wer in den ersten 6 Wochen eines Kurses dabei ist (Nachrücker zählen mit).
* **Verfahren per Rückwärtstest:** Vier einfache Verfahren – wie Vorjahr, Mittel der letzten 3 Jahre, gewichtetes
  Mittel, gedämpfter Trend – werden an den eigenen Daten geprüft (jede vergangene Startwelle mit mindestens zwei
  Vorjahren, nur mit dem Wissen von damals, über die Hauptmaßnahmen). Das mit dem kleinsten mittleren Fehler wird
  verwendet; von Hand umstellbar. Angezeigt: mittlerer Fehler und Neigung (eher zu hoch/zu niedrig).
* **Künftige Wellen:** schon gebuchte Starts zählen fest, dazu die erwartete Nachbuchung (Buchungskurve wie 0.55);
  ohne Buchungen das gewählte Verfahren. Spanne aus den Fehlern des Rückwärtstests (10.–90. Perzentil). Eigene geplante
  Plätze ersetzen die Schätzung der Welle.
* **Für den Wirtschaftsplan:** Tabelle je Maßnahme mit Ø je Jahr, letzten 12 Monaten, Trend und den kommenden Wellen
  (erwartet mit Spanne), Summenzeile; Kennzahl „Erwartet <nächstes Jahr>“.
* **Ausgeblendet:** Maßnahmen ohne Start seit 24 Monaten (eingestellt) und Kleinstmaßnahmen (unter 5 Neuanmeldungen
  in 24 Monaten). Je Zeile von Hand ausblenden, unter „Ausgeblendete Maßnahmen“ wieder „immer zeigen“.

## Maßnahmen-Prognose ehrlicher, Abtipp-Modus (neu in 0.55)

* **Verbleib:** Gebuchte Kurse stehen im Pivot bis zum geplanten Ende voll drin. Jetzt werden sie mit der
  Verbleibskurve früherer Kurse derselben Art fortgeschrieben (Abbrüche, Wechsel zu „Pendler“). Bedingt: Wer schon
  lange dabei ist, bleibt eher. Neue Kurse aus den Vorjahren bringen ihren echten Verlauf mit – dort wird die Kurve
  nicht noch einmal angewendet (sonst doppelt gezählt). Gezeigt wird der Pivot-Wert höchstens bis Bestand × Verbleib.
* **Buchungsloch geschlossen:** Ist ein Kurs schon teilweise gebucht, entfiel bisher die Schätzung. Jetzt kommt die
  erwartete Nachbuchung dazu (Poisson-Gamma: gebucht + (1 − p) · (κ·Vorjahre + gebucht) / (κ + p), κ = 1,5). Weit vor
  Start zählen die Vorjahre, kurz vor Start der Buchungsstand; nie mehr als der größte Kurs der Vorjahre. Die
  Buchungskurve p(d) wird aus den Anreiselisten gemessen (wann stand jemand zuerst drin?), ab 30 Anreisen – vorher gilt
  die angezeigte Annahme „21 Tage vor Start ist die Hälfte gebucht“.
* **Kurzkurse** (Arten mit Kursen unter 45 Tagen): Saisonsockel je Kalendermonat aus den Vorjahren statt Einzelkurse
  im ±45-Tage-Raster (dort fielen bisher zwei von drei Kursen durch).
* **Rückwärtstest ohne Blick in die Zukunft:** laufende Kurse mit dem Bestand am Stichtag und der damals bekannten
  Verbleibskurve, alle späteren Kurse geschätzt, als wäre keiner gebucht (eher strenger). Daneben zum Vergleich ohne
  Verbleib – so sieht man an den eigenen Daten, ob die Kurve hilft. Unter dem Test steht, wie gerechnet wird.
* **Abtipp-Modus** (Anreisen → Firmenprogramm): ein Eintrag groß, je Feld ein Kopierknopf (TN-ID, Name, Zimmer,
  von, bis, Maßnahme), „Eingetragen – nächster“, Überspringen. Im eigenen Fenster per Knopf ein schmaler Streifen am
  rechten Rand, der im Vordergrund bleibt – daneben das Belegungssystem.
* **Schreibsperre mit Herzschlag:** Der PC, der speichert, erneuert die Sperre alle 10 s; eine Sperre ohne Herzschlag
  (PC abgestürzt) gilt nach 45 s als verwaist – lange Schritte (großer Import) verlieren ihre Sperre trotzdem nie.
* **Schrift:** Fließtext in Segoe UI (statt Candara), Überschriften und Kennzahlen weiter Bahnschrift; Ziffern in
  Tabellen gleich breit.

## Gemeinsamer Netzwerkordner für 7–8 PCs (neu in 0.54)

Ein Paket, das man nur entpackt – und alle PCs arbeiten auf denselben Daten.

* **Aufbau:** `INNternat starten.bat` · `LIESMICH.txt` · `Programm\` (wird bei einem Update ersetzt) · `Daten\`
  (gemeinsame Daten aller PCs, entsteht beim ersten Start und bleibt bei Updates unangetastet). Gebaut wird das Paket
  mit `python3 modern_ui/netz/paket_bauen.py INNternat.zip` – nur Dateien aus dem Repository, nie lokale Daten.
* **Jeder PC startet selbst.** Die Startdatei legt die Python-Umgebung lokal an (`%LOCALAPPDATA%\INNternat\venv`, einmal
  je PC), ebenso Protokoll, Zwischenspeicher (`.pyc`) und NiceGUI-Ablage – nichts davon im Netzwerkordner. Beim ersten
  Start kommt eine Verknüpfung „INNternat“ auf den Desktop. „Mit Windows starten“ läuft über die Startdatei.
* **Daten übernehmen:** Ist `Daten` noch leer, fragt INNternat nach dem bisherigen Ordner. *Prüfen* zeigt, was kopiert
  wird (Planung, Listen, Gebäudeplan, Vorlagen, Logo, Sicherungen, alle Standorte – keine Programmdateien), *Übernehmen*
  kopiert. Der bisherige Ordner bleibt unverändert und ist damit zugleich die Sicherung. Der gespeicherte Pfad zur
  Pivot-Datei wird auf die Kopie umgestellt. Übernommen wird nur in einen leeren Datenordner. Auch unter
  *Einstellungen → Sicherung & Verlauf*.
* **Schreibsperre:** Jede Änderung läuft unter einer kurzen Sperre im Datenordner (`.innternat_sperre`). Zwei PCs
  speichern nie gleichzeitig; wer gerade dran ist, wird kurz abgewartet (bis 15 s), sonst kommt „Gerade speichert …“.
  Eine Sperre eines abgestürzten PCs gilt nach 45 s als verwaist (seit 0.55 mit Herzschlag).
* **Speichern mit Wiederholung:** Liest ein anderer PC eine Datei gerade, verweigert Windows das Ersetzen – es wird
  einige Sekunden wiederholt. Bleibt eine Datei beim Lesen gesperrt, gibt es eine Meldung statt still mit leeren
  Daten weiterzurechnen (und sie danach zu überschreiben).
* **Wer hat geändert:** Die anderen PCs laden innerhalb von 30 s neu und zeigen kurz „Aktualisiert: … – gespeichert
  von Name an PC um 14:32“. Rückgängig nimmt weiterhin nur die eigene letzte Änderung zurück – und nur, solange danach
  niemand anderes an derselben Planung gespeichert hat.
* **Persönlich je PC:** Darstellung, „Später“, Begrüßung und der zuletzt gewählte Standort liegen lokal
  (`einstellungen_lokal.json`); beim ersten Start wird die bisherige gemeinsame Einstellung übernommen.
* **Tägliche Sicherung:** Beim ersten Start des Tages (und bei einer neuen Version) sichert genau ein PC die Daten
  jedes Standorts (30 Stände). Bisher übernahm das nur das alte Programm – ohne es gab es keine automatische Sicherung.
* **Update:** alle PCs schließen, `Programm` löschen, neues Zip entpacken. Ein PC, der noch läuft, meldet „Neue
  Version ist eingespielt – bitte neu starten“. Pivot-Dateien legt INNternat jetzt im Datenordner ab, nicht mehr im
  Programmordner.
* **Kleinigkeit aus dem Prüfbericht:** Zahlen auf *Heute* ohne führende Null („0“ statt „00“, „1“ statt „01“).
* **Bisheriges Programm (PySide):** läuft im Netzwerkordner nicht mehr. Es kennt weder Standorte noch Schreibsperre und
  würde neben den anderen PCs Daten überschreiben. Sein Code liegt als Bibliothek unter `Programm\belegung`; Startdatei
  und Oberfläche des alten Programms sind nicht im Paket.

## Maßnahmen im Vergleich, Zimmer hinzufügen (neu in 0.53)

**Auswertung → Maßnahmen** zeigt jetzt die Maßnahmen gegeneinander, nicht die Internatsbelegung (die steht in der
allgemeinen Prognose):
* Je Maßnahmenart eine eigene Kurve der **Teilnehmenden** (alle, nicht nur Internat): Ist durchgezogen, Prognose
  gestrichelt. Keine Summe, keine Betten, keine Kapazität.
* **Auswahl** (leer = alle mit Teilnehmenden im letzten Jahr, „Nur Hauptmaßnahmen“) und Schalter **Ein Diagramm |
  Je Maßnahme**. Bis 5 Maßnahmen startet das gemeinsame Diagramm, ab 6 das Raster mit einem kleinen Diagramm je
  Maßnahme (gleiche oder eigene Skala).
* Kennzahlen: am stärksten gewachsen bzw. geschrumpft, höchster bzw. niedrigster Verbleib. Darunter die
  Vergleichstabelle (ohne Internat), die Gruppe je Art ist dort änderbar.

**Zimmer hinzufügen und entfernen**:
* **Einstellungen → Zimmer-Stammdaten → „Zimmer hinzufügen …“** (auch Zimmer → Liste → Bearbeiten): Haus,
  Zimmernummer, Etage (wird aus der Nummer vorgeschlagen), Betten. Die Kennung entspricht der des Gebäudeplans, damit
  Buchungen später passen. Merkmale danach wie gewohnt in den Stammdaten.
* **Entfernen** im Stammdaten-Fenster: selbst angelegte Zimmer werden gelöscht (nur ohne laufende oder künftige
  Planung). Zimmer aus dem Gebäudeplan werden auf „gehört nicht zum Internat“ gesetzt; zurück über denselben Schalter.
* Rückgängig wie immer. Hinweis: Das bisherige Programm kennt die zusätzlichen Zimmer nicht.

## Maßnahmen auswählen und vergleichen (neu in 0.52)

* **Auswahlfeld „Maßnahmen“** oben in Auswertung → Maßnahmen: eine oder mehrere Arten wählen (mit Suche; leer =
  alle). „Alle Hauptmaßnahmen“ wählt sie mit einem Klick. Prognose, Kennzahlen und Tabellen gelten dann nur für die
  Auswahl.
* Ab zwei Arten: Umschalter **Summe | Vergleich**. Im Vergleich hat jede Maßnahme eine eigene Linie (Ist
  durchgezogen, Prognose gestrichelt).
* **Maßnahmen im Vergleich** (Tabelle, ohne Auswahl für alle Hauptmaßnahmen, Vorbereitung und IBTZ):
  Teilnehmertage der letzten 12 Monate, **Trend zum Vorjahr** (grün ab +10 %, rot ab −10 %), Kursstarts je Jahr,
  **Kursgröße jetzt und in den drei Jahren davor**, Verbleib bis Kursende (rot unter 60 %), Internatsanteil, heute
  und in 12 bzw. 24 Monaten.
* Für die Frage, ob sich eine Maßnahme lohnt, zeigt das die Nachfrage-Seite. Für eine Wirtschaftlichkeit fehlen
  Erlöse und Kosten je Maßnahme.

## Maßnahmen-Prognose übersichtlicher (neu in 0.51)

* **Standard ist die Belegung im Internat (Betten).** Eine Linie: **durchgezogen = Ist**, ab heute **gestrichelt =
  Prognose**; der Prognosezeitraum ist hell hinterlegt. Dazu das **Band** der Spanne, **„sicher gebucht“**
  (gepunktet – was laut Pivot schon feststeht) und die **Kapazität** (rot, aus dem Standort-Pivot).
* Zeitraum **12, 24 oder 36 Monate**.
* Kennzahlen: heute im Internat und die Prognose in 6, 12 Monaten und am Ende des Zeitraums – je mit Spanne, sicher
  gebucht und Anteil an der Kapazität (orange ab 90 %, rot ab 100 % der oberen Spanne).
* Die Aufteilung nach Maßnahmengruppen steht darunter zum Aufklappen.
* Erwartete neue Kurse aus **bis zu drei Vorjahren** (Mittel, Spanne = kleinstes/größtes Jahr). Kam ein Kurs nur in
  einem Teil der Jahre vor, zählt er anteilig.
* **Einlesen mit Bestätigung**: Beim Hochladen erscheint ein Fenster „wird eingelesen“, danach die Zusammenfassung
  (Kurse, Zeitraum, überbrückte Tage bzw. Kurse und Pendler-Anteil) mit Knopf zur Maßnahmen-Prognose.

## Maßnahmen-Prognose (neu in 0.50)

**Einlesen** – Daten & Import → „Maßnahmen-Prognose“:
* **Maßnahmen-Pivot** (Personen mit ihren Maßnahmen je Tag, z. B. `pivot_TNHM.xlsx`). Übernommen werden nur die
  Maßnahme-Zeilen als Teilnehmerzahl je Kurs und Tag – **keine Namen**; die hochgeladene Datei wird danach gelöscht.
  Fehlende Tage (z. B. ein Monat, der im Pivot zugeklappt war) werden je Kurs mit dem letzten Wert überbrückt und
  angezeigt. Ein großer Pivot braucht ein paar Minuten.
* **Anreiselisten „Teilnehmer Beginn“ als Word oder PDF**: Je Kurs nur Teilnehmende, Pendler und Kostenzusagen.
  **P = Pendler, ohne P = Internat, K = Kostenzusage.** Daraus kommt der Internatsanteil je Maßnahmenart.

**Ansehen** – Auswertung → **Maßnahmen** (eigener Reiter, die bisherige Prognose bleibt unverändert):
* Umschalter **Teilnehmende | Internat (Betten)** und 12/24 Monate (ab 0.51: 36 Monate, Standard Internat).
* Fläche je Gruppe: **Hauptmaßnahmen** (Teilnahme ≥ 300 Tage), **RVL/RVT**, **IBTZ**, **übrige** (Assessment, EMR,
  Info …); „ohne Zimmer“ (z. B. virtueller Infotag) fällt heraus. Die Summe passt immer zur Gesamtzahl.
* **Prognose = gebuchter Bestand + erwartete neue Kurse.** Jede Art startet im festen Rhythmus; für jeden Kurs der
  letzten zwei Jahre wird derselbe Kurs ein Jahr später angenommen (Mittel beider Jahre, Spanne = kleineres/größeres
  Jahr). Schon gebuchte Kurse zählen nicht doppelt.
* **Geplante Plätze …**: z. B. „GS VW, 2027-06, 22 Plätze“ ersetzt die Schätzung für diesen Start – der größte Hebel
  für das zweite Halbjahr.
* Tabelle je Hauptmaßnahme: heute, in 6 und 12 Monaten, nächster Start (gebucht/erwartet/geplant), übliche
  Kursgröße, Verbleib bis Kursende, Internatsanteil; die **Gruppe** ist je Art änderbar.
* **Rückwärtstest**: Wie weit hätte die Prognose je Jahr (Stichtag 1. Januar) daneben gelegen – getrennt nach
  erstem und zweitem Halbjahr.
* **Abgleich mit dem Standort-Pivot**: je Monat Teilnehmende laut Maßnahmen-Pivot gegen die Belegung laut
  Standort-Pivot – nahe 100 % heißt, beide zählen dasselbe.

**Korrektur**: Der PDF-Import für Bad Pyrmont und Weser-Ems las bisher „K = Internat“. Richtig ist **P = Pendler**,
ohne P Internat; K ist die Kostenzusage. Listen, die schon eingelesen sind, bitte einmal neu einlesen.

## Archiv früherer Anreisen (neu in 0.49)

* **Anreisen → Mehr → „Archiv: frühere Anreisen suchen …“**: Zeitraum wählen (beliebig weit zurück, Standard die
  letzten 90 Tage), optional nach Name, Maßnahme, Gruppe oder Zimmer filtern.
* Je Person: Anreise (laut Liste), Gruppe, Maßnahme, Zeitraum und **Zimmer** – laut eigener Planung, sonst laut
  Gebäudeplan (gleicher Name, Zeitraum überlappt), sonst laut Zimmerhistorie. Die Spalte „laut“ sagt, woher.
* **Drucken** (nach Anreisetagen gegliedert) und **Excel** (alle Treffer).
* Grundlage: Es gibt nur Anreisen, deren Liste in INNternat eingelesen wurde; gelöscht wird nichts automatisch.
* Die normale Auswahl bleibt schlank: ab 3 Tagen zurück, über „Auch vergangene Anreisen zeigen“ 12 Monate.

## Budget je Topf und Haushaltsjahr (neu in 0.48)

Steuerung → **Finanzen** rechnet jetzt wie der Haushalt:

* **Haushaltsjahr = Kalenderjahr.** Je Topf (Bau, Möbel/Einrichtung, sonstiges) und Jahr: **Budget · verbraucht ·
  geplant offen · Vorschlag · frei**, dazu gebunden (Aufträge), abgerechnet (Rechnungen) und bezahlt.
* **Verbraucht beim Auftrag** (Standard, je Topf umstellbar auf „bei Rechnung“ oder „bei Zahlung“): Ein Auftrag im
  Dezember verbraucht das Budget des Auftragsjahres – die Schlussrechnung im Januar belastet das neue Jahr nicht, sie
  erscheint dort nur unter abgerechnet/bezahlt. Gezeigt werden Planjahr und Folgejahr.
* **Frei** = Budget − verbraucht − geplant offen − Renovierungsvorschlag. Der Renovierungsvorschlag verteilt nur, was
  danach frei ist. Abgelehnte Vorhaben zählen nicht. Klick auf einen Topf zeigt alle Positionen.
* **Budget je Jahr & Regeln …**: Budget je Topf und Jahr (leer = Bau aus der Vorgabe), die Regel je Topf und wer
  freigibt (Standard „Leitung“, eine Stufe). Beim Freigeben eines Vorhabens werden Wer und Datum eingetragen, wenn sie
  fehlen. In der Entscheidungsvorlage heißt es „Beschluss (Leitung)“.
* **Angebote** gelten ohne Angabe bis zum 31.12. des Angebotsjahres – bis dahin keine Preissteigerung.

## Vorhaben – Maßnahmen – Kostenpositionen (neu in 0.47)

Steuerung → **Vorhaben** ist jetzt das Portfolio aller Vorhaben, nicht nur der Renovierung.

* **Neues Vorhaben …**: Titel, Kategorie (Renovierung, Möbel, Technik, Brandschutz, Außenanlage, IT, Sonstiges), Haus,
  Priorität.
* **Haupttreiber – genau einer**: Pflicht, Risiko, Wirtschaftlichkeit, Kapazität, Qualität. **Pflicht** speichert nur
  mit Nachweis (Rechtsgrundlage, Vorgabe oder Prüfprotokoll), die anderen mit einer kurzen Begründung. Pflicht-Vorhaben
  stehen oben in der Liste.
* **Drei Statusachsen**:
  * **Entscheidung** von Hand: Idee · in Prüfung · beantragt · freigegeben · abgelehnt, mit Datum und Wer.
  * **Umsetzung** ergibt sich selbst: offen · terminiert (Maßnahme mit Termin) · beauftragt (Auftrag erfasst) · in Arbeit
    · abgeschlossen.
  * **Finanzen** ergeben sich selbst: geschätzt · gebunden (Auftrag) · teilweise bezahlt · abgerechnet.
  * Widersprüche (z. B. „Idee, aber schon beauftragt“, abgelaufenes Angebot) stehen am Vorhaben und im Cockpit.
* **Maßnahmen** mit von/bis und **Kostenpositionen** mit Betrag, Herkunft, Haushaltsjahr, Topf (Bau/Möbel/sonstiges),
  „gültig bis“, Bemerkung, **Auftrag** (Betrag, Datum) und **Rechnungen** (Betrag, Datum, bezahlt am).
* **Renovierung als Vorhaben**: Die Vormerkungen aus „Renovierung planen“ erscheinen automatisch als
  „Renovierung <Jahr>“ – Maßnahmen und Beträge kommen weiter aus der Planung (nichts doppelt). Ergänzt werden Treiber,
  Entscheidung, Aufträge und Rechnungen.
* **Andere Vorhaben verbrauchen ihren Topf**: Eine Bau-Position 2027 eines anderen Vorhabens zählt im Cockpit
  („Bau verplant/frei“), unter Finanzen (Spalte „Weitere Vorhaben“) und im Renovierungsvorschlag (verteilt nur den
  Rest). Abgelehnte Vorhaben zählen nicht.
* Unter **Zeitplan & Kapazität** stehen die Termine der weiteren Vorhaben.
* Gespeichert in `importe/modern_vorhaben.json` (mit gesichert), Rückgängig wie immer.

## Steuerung nach Fragen gegliedert, Leiste wie in Office, Showcase-Dock (neu in 0.46)

* **Steuerung in fünf Bereichen** – nach Fragen statt nach Werkzeugen:
  * **Cockpit** (nur lesen): höchstens 5 Kennzahlen, 3 Warnungen, 3 Handlungsempfehlungen. Jede Kachel führt per Klick
    zur passenden Ansicht.
  * **Vorhaben**: oben die Liste des Vorgemerkten, darunter das Werkzeug „Renovierung planen“ in drei sichtbar
    getrennten Zonen: **1 Eingabe** (Vorgabe, eigene Etage) · **2 Ergebnis** (Empfehlung, Varianten, Zeitplan, Etagen)
    · **3 Entscheidung** (was offen ist, „Alle Vorschläge übernehmen“).
  * **Zeitplan & Kapazität**: Gantt, Belegung mit Prognose und Kapazität minus Baustellen, Prognosegüte, Kernbestand.
  * **Finanzen**: Budget je Topf (Bau, Möbel) mit vorgemerkt / Vorschlag / frei, darunter die Strategie über 5 Jahre.
    Planungshorizont überall sichtbar (auch im PDF): Jahr 1 belastbar, Jahr 2 wahrscheinlich, Jahre 3–5 Orientierung.
  * **Grundlagen**: Annahmen mit Herkunft, Angebote mit Datum und Gültigkeit, Kennzahlen und Datenlücken.
* **Festpreis**: Beim Angebot „gültig bis“ eintragen (wird im PDF erkannt). So lange rechnet INNternat keine
  Preissteigerung darauf, erst ab dem Jahr nach Ablauf.
* **Nie nur zum Ausschöpfen**: Bei gleichem Bedarf gewinnt die günstigere Lösung, Etagen ohne erfassten Bedarf zählen
  nicht. Restbudget bleibt sichtbar frei – „verfällt am 31.12.“.
* **Eine Tabellenvorlage**: Kopfzeile und Zeilen teilen ein Spaltenraster – die Kopfzeile steht immer über den Werten.
* **Seitenleiste wie in Office** (Layout Enterprise Grid): „Leiste einklappen“ → nur Symbole; beim Darüberfahren klappt
  sie nach kurzer Verzögerung über dem Inhalt auf (nichts verschiebt sich). „Leiste anheften“ hält sie offen (Strg+B).
* **Showcase-Dock** mit allen Bereichen: angeheftete Bereiche direkt im Dock, der Rest je Gruppe (Betrieb, Überblick,
  Verwalten, Leitung) als Menü; rechts Suche, hell/dunkel, Anheften und **Dock anpassen** (welche Bereiche im Dock
  stehen). Nicht angeheftet blendet sich das Dock aus und fährt beim Darüberfahren herein (Strg+B).
* **Gästezimmer nicht in der Auslastung**: Sie stehen weiter in den Häusern und Listen, zählen aber nicht in die
  prozentuale Auslastung der Zimmerliste (Hinweis „ohne … Gästezimmer“).

## Ganze Etage selbst planen (neu in 0.45)

Steuerung → Renovierung → **„Ganze Etage selbst planen“**: Etage wählen (mit Zimmerzahl und Bau laut Angebot) →
**„Monat wählen und vormerken …“** zeigt Kosten (Bau laut Angebot, Bau im Planjahr, Möbel), den besten Monat zum
direkten Vormerken und alle Monate zum Auswählen. Gilt auch für Etagen, für die (noch) kein Bedarf erfasst ist und die
INNternat deshalb nicht von sich aus vorschlägt. Klick auf eine Zeile in „Bedarf und Kosten je Etage“ öffnet dasselbe.

Was vorgemerkt ist, **verbraucht Baubudget bzw. Zimmerziel**: Der Vorschlag darunter verteilt nur noch den Rest, und
der Möbelantrag, die Kennzahl „Bau verplant“ und die Entscheidungsvorlage zählen die Vormerkung mit. Passt eine Etage
nicht mehr ins freie Baubudget, sagt INNternat das vorher – vormerken geht trotzdem („überschritten um …“).

## Steuerung überarbeitet: Klassen, Baubudget fest, Möbelantrag, Kernbestand (neu in 0.44)

**0.44.1 – Angebot einlesen erkennt die Summe:** In PDFs stehen zwischen „Nettosumme“ bzw. „Warenwert o. MwSt.“ und dem
Betrag oft Dutzende Leerzeichen – das wurde nicht erkannt (Summe 0 €). Jetzt werden Nettosumme, Haus, Positionen und
Einheitspreise gelesen; fehlt die Summe trotzdem, sagt das Prüf-Panel es deutlich. Ein Möbel-Angebot lässt sich
**„für alle Häuser“** übernehmen. Der geschätzte Einzelzimmer-Preis in den Annahmen rechnet mit der typischen
Zimmerzahl der Etage des Hauses.

**Beträge, die man wiedererkennt.** Die Bau-Spalte zeigt den Preis **so, wie er im Angebot steht** (inkl. nicht
abziehbarer Steuer) – daneben getrennt „Bau im Planjahr“ (mit Preissteigerung) und Möbel. Jede Zahl trägt ihre
Herkunft: *Angebot*, *Eingabe*, *Schätzung* oder *Platzhalter*. Hat ein Haus noch kein eingelesenes Angebot, steht oben
ein deutlicher Hinweis („Haus 2: kein Bau-Angebot – Platzhalter 100.000 € netto je Etage“) mit Knopf zum Einlesen.
Puffer gibt es je Budget (Bau/Möbel) und sie stehen standardmäßig auf **0 %** – sonst gilt der Angebotspreis.
Beträge auf 1.000 € gerundet, mit Spanne (Angebot ±10 %, Eingabe ±15 %, Schätzung ±25 %, Platzhalter ±40 %).

**Bedarf in Klassen statt Punkten**, getrennt für Bau und Möbel: **A** = jetzt (Renovierung nötig, Schimmel, Note 5,
≥ 20 Jahre; Möbel/Matratze defekt), **B** = in 1–3 Jahren (Note 4, ≥ 15 Jahre, Boden/Wand), **C** = später.
In den letzten 5 Jahren renoviert = kein Bau (Möbel gehen). Erst alle A, dann B, dann C.

**Baubudget fest, Möbel als Antrag.** Das Baubudget ist die Grenze, die verfällt – INNternat verplant es möglichst voll
in gedeckten Bedarf; ein Rest steht als Hinweis da. Den Möbelbedarf rechnet INNternat aus (für die Bau-Maßnahmen +
„nur Möbel“ für Zimmer mit dringendem Möbelbedarf) – das ist der Antrag; eine realistische Obergrenze ist optional.
Baubudget ist jetzt die Standard-Vorgabe; Zimmerziel bleibt wählbar. Dazu „Reihenfolge: Haus 2/6 zuerst“.

**Beste Kombination.** Jede Etagenkombination im Baubudget wird mit Einzelzimmern nach Bedarf je € aufgefüllt; die
beste Gesamtlösung gewinnt („Rechnerisch beste Variante unter den Annahmen“). Etagen ohne Bedarf oder ohne machbaren
Monat fallen vorher heraus. Ein Satz zeigt, ob die Empfehlung bei Kosten ±15 % stabil bleibt.

**Einzelzimmer mit Einheitspreisen.** Beim Einlesen eines Bau-Angebots liest INNternat die Positionen und errechnet
€/m² Boden, €/m² Wand+Decke und € je Tür. Mit den Zimmerflächen (unter Annahmen je Haus) wird ein Einzelzimmer daraus
gerechnet; ohne Flächen bleibt es eine gekennzeichnete Schätzung.

**Termine.** Hinter den bekannten Buchungen heißt ein Monat „nicht prüfbar“ (grau) statt grün. Zeichen im Plan:
⚑ = Ausweichzimmer fehlt, ▲ = Warnschwelle. Einzelzimmer werden in höchstens zwei **Kampagnen** je Haus gebündelt,
frühestens nach Bestellung + Möbel-Lieferzeit (Standard 4 Wochen). Bauzeit einer Etage: 1 Monat (Haus 2 und 6).

**Kernbestand und Reserve.** Kern = Spitzenbedarf (obere Prognose) + Ausfallreserve + Typen-Reserve + Puffer; der Rest
ist Reserve. INNternat schlägt **ganze** Reserve-Etagen vor (teuerste je Zimmer, keine EMR-/Gäste-/Kurzmaßnahmen-
Etagen) und zeigt, wie viele Betten bei +10 % Nachfrage fehlen würden. Mit dem Häkchen „Reserve-Etagen nicht
renovieren“ fallen sie aus der Planung – die Entscheidung trifft die Geschäftsführung.

**Strategie 5 Jahre** mit Alterung: Nichtstun · Empfohlen · Kürzung −20 % · Beschleunigt +50 % · Kernbestand – je mit
offenen A-Zimmern heute → am Ende, Zimmer, Bau, Möbel, Zyklus.

**Entscheidungsvorlage:** Seite 1 = Kurzfassung (Beschlussvorschlag, Beträge je Kostenstelle mit Spanne, Maßnahmen,
Warum, Wenn nicht, Wenn −20 %, Risiken, nächste Schritte mit Datum und Frist, Beschlussfeld für Bau und Möbel),
danach Anhang A–H mit allen Erläuterungen. Ansichten heißen jetzt Übersicht · Renovierung · Strategie 5 Jahre ·
Belegung · Kennzahlen; Varianten, Bedarf je Etage und Annahmen sind eingeklappt.

## Einzelzimmer, Wege im Vergleich, Entscheidungsvorlage (neu in 0.43)

**Renovierung – nicht nur ganze Etagen.** Drei Arten von Maßnahmen:
* **ganze Etage** (wie die Angebote gelten),
* **Einzelzimmer komplett** – Maler/Boden anteilig aus dem Etagenangebot + Aufschlag (Standard 25 %, kleiner Auftrag),
  oder ein eigener Preis je Haus („Bau je Einzelzimmer“ unter Annahmen),
* **nur Möbel tauschen** – nur Möbel + Aufbau, braucht nur das Möbelbudget und wenige Tage Leerstand.

**Wege im Vergleich** (für Zimmerziel und Budget): *Nur ganze Etagen* · *Etagen + Einzelzimmer* (der Rest geht in die
bedürftigsten Zimmer) · *Nur Einzelzimmer* · *Nur Möbel*. Je Weg: Zimmer, gedeckter Bedarf, Bau, Möbel, Rest der
Budgets, Sperr-Zimmermonate. **★ Empfehlung** = meister gedeckter Bedarf, dann mehr Zimmer, dann günstiger; „nur
Möbel“ zählt halb, weil Wände und Böden bleiben. Klick wählt einen anderen Weg. Einzelzimmer kommen in den ersten
Leerstand im Jahr, der lang genug ist (Einzelzimmer 14, Möbel 3 Tage – änderbar).

**Kosten nachvollziehbar.** Im Jahresplan steht je Maßnahme Gesamt, Bau und Möbel; Klick zeigt die Herleitung Schritt
für Schritt: Angebot/Annahme Bau → Preissteigerung → Nebenkosten → Möbel → Aufbau → Puffer → Umsatzsteuer. Darum
liegt eine Etage über dem reinen Maler-/Bodenangebot. Solange kein Angebot eingelesen ist, rechnet INNternat mit der
Platzhalter-Annahme (Haus 2: 100.000 € netto je Etage).

**Szenarien über 5 Jahre:** wie eingestellt (jedes Jahr die empfohlene Variante), 1 bzw. 2 Etagen je Jahr, nur Möbel,
ein Jahr warten. Je Strategie: Zimmer, Anteil am Bestand, Kosten, je Zimmer, Zyklus, Sperr-Zimmermonate, Jahr-für-Jahr
und ein Satz „was heißt das“; dazu Kosten und Zimmer kumuliert als Diagramm.

**Kennzahlen – Werte eingeben …:** Tagessätze je Gruppe (→ Erlös 12 Monate, Ø je Belegtag, Leerstandskosten),
Abweisungen „kein Zimmer frei“ je Monat, **Zustandsnote je Etage** (1–5, fließt in den Bedarf: 4 → +2, 5 → +4 je
Zimmer). Zum Ausprobieren gehen erfundene Zahlen; Rückgängig wie immer.

**Entscheidungsvorlage (PDF)** statt Kurzbericht: Worum es geht, Empfehlung mit Beschlussfeld, Varianten, Zeitplan,
Herleitung der Kosten, Belegung und Kapazität, Szenarien, Kennzahlen, Annahmen, Begriffe – jeder Abschnitt mit „So zu
lesen“. Ist bewusst ein anderer Weg gewählt, steht das dabei.

Die Kopfleiste der Steuerung hat keinen Hinweistext mehr. **Auswertung → Zimmer & Engpässe:** Klick auf die EMR- oder
Doppelzimmer-Zahl bzw. auf „knapp – EMR“ zeigt die Woche im Detail: freie Zimmer je Tag, welche Zimmer ganz/teilweise
frei sind und wer wann drin ist (probeweise zugeteilte Anreisen markiert).

## Renovierung nach Budget – Bau und Möbel getrennt (neu in 0.42)

Steuerung → Renovierung → **Planen nach: Zimmerziel | Budget**. Bau und Möbel laufen über **zwei verschiedene
Kostenstellen**, deshalb gibt es zwei Budgets je Jahr:

* **Budget Bau** – Maler/Boden und Nebenkosten (Instandhaltung),
* **Budget Möbel** – Möbel und Aufbau.

Ein leeres Feld heißt „keine Grenze“. Beträge so, wie sie bei euch zählen (mit Puffer und nicht abziehbarer
Umsatzsteuer laut Vorsteuerquote). INNternat sucht dann selbst:

1. **Welche Etagen:** die Kombination ganzer Etagen mit dem meisten Bedarf, die in **beide** Budgets passt (bei
   gleichem Bedarf die mit den meisten Zimmern, dann die günstigere). Passt keine, nennt es die günstigste Etage.
2. **Wann:** je Etage den Monat mit den wenigsten Engpässen – zuerst: alle Betroffenen haben ein Ausweichzimmer;
   dann: die obere Prognose bleibt unter der Warnschwelle der Kapazität **minus dieser und schon geplanter
   Baustellen**; dann: möglichst wenige Umzüge und Mieter. Zwei Etagen kommen nie in denselben Monat.

Angezeigt werden verplant und Rest je Budget (auch in der Übersicht und unter „Zu entscheiden“). Ein Monat an der
Warnschwelle ist orange – wenn es trotzdem dieser wurde, gab es keinen besseren. Übernommen wird wie bisher erst nach
Bestätigung.

## Steuerung für die Leitung (neu in 0.41)

Für die strategische Planung – selten gebraucht, deshalb **ein einziger Eintrag ganz unten in der Seitenleiste**
(Gruppe „Leitung“). Die Seite rechnet erst, wenn sie geöffnet wird; Start und Tagesbetrieb merken davon nichts.
Sie gilt für Goslar (Prognose, Haus 2 und 6). Die Gruppe „Täglich“ heißt jetzt „Betrieb“.

* **Übersicht** (5 Minuten): vier Kennzahlen (höchste Belegung, Monate an der Warnschwelle, Renovierung geplant/Ziel,
  Kosten mit Bau/Möbel getrennt), ein Diagramm mit Ist, Prognose samt Spanne, **Vorjahr** und der **Kapazität minus
  Baustellen** (knickt ein, wenn eine Etage gesperrt ist), der Jahresplan, die Szenarien und „Zu entscheiden“.
  **Bericht drucken / PDF** gibt das als eine Querformat-Seite aus.
* **Renovierung** (bisher unter Zimmer):
  * **Zimmerziel statt Budget:** „9 Zimmer je Jahr“ ≙ „jedes Zimmer etwa alle N Jahre“. Weil die Angebote je Etage
    gelten, werden ganze Etagen nach Bedarf gewählt; geht das Ziel nicht auf, stehen zwei Vorschläge da (knapp
    darunter, knapp darüber) – mit Kosten. Vorausgewählt ist der, der näher am Ziel liegt.
  * **Kosten aus Angeboten:** je Haus Bau (Maler/Boden) je Etage, Möbel und Aufbau je Zimmer, Bauzeit; dazu
    Nebenkosten % (Elektro, Sanitär …), Puffer %, Preissteigerung je Jahr ab Preisstand und eine **Vorsteuerquote**
    (0 % = Umsatzsteuer ist Kosten, also brutto; mit der Buchhaltung klären). Ausgewiesen getrennt:
    Bau + Nebenkosten (Instandhaltung) und Möbel + Aufbau (Investition). **„Angebot einlesen (PDF)“** liest die
    Nettosumme, erkennt Bau oder Möbel, Haus und bei Möbeln die Zimmerzahl – zur Prüfung, gespeichert wird erst nach
    „Übernehmen“ und nur der Betrag (im Datenordner, nie im Programm). Fehlende Preise stehen als Lücke da.
  * **Jahresplan als Gantt:** Zeilen = Etagen, schraffiert = Belegungsstopp, Balken = Bauzeit; **Vorschläge
    gestrichelt**, vorgemerkte ausgefüllt. Klick → Kosten und „Bestätigen und vormerken“; „Alle Vorschläge
    übernehmen …“ zeigt die Liste und speichert nach Bestätigung (ein Rückgängig).
  * **Ausweichprüfung:** Für jede Person, die im Bauzeitraum im Flur wohnt oder anreist, wird ein passendes freies
    Zimmer in **allen** Häusern gesucht – wie beim Zuteilen (Gruppe, „nur Männer“, Gäste-, EMR-, Doppelzimmer).
    Fehlt eins, wird der Monat orange („eng“) und die Person steht in der Liste.
  * **Monatswahl ehrlich:** Sagen die Buchungen nichts (z. B. für das übernächste Jahr), hilft die Prognose – aber
    nur, wenn ihr Abstand größer ist als die halbe Spanne. Sonst heißen die Monate „gleichwertig“ (≈) und der früheste
    wird vorgeschlagen.
  * **Bedarf:** über 15 Jahre nicht renoviert (2 P.), „Renovierung nötig“ (4 P.), offene Mängel jetzt schwächer
    (0,5–1,5 P., sie messen auch das Reparaturtempo), in den letzten 5 Jahren renoviert (−3 P.); dazu Ø Jahre seit
    Renovierung. Gespeicherte Kostenannahmen von 0.39/0.40 (Flur-Pauschale) werden nicht übernommen – bitte die
    Angebote einlesen oder eintragen.
* **Szenarien:** 1 / 2 / 3 Etagen je Jahr – Zimmer, Kosten, Sperr-Zimmermonate, Jahre bis jede Etage dran war, Zyklus.
* **Prognose:** 12 Monate Ist, 24 Monate Prognose mit Vorjahr und Baustellen-Kapazität. **Güte ehrlich:** Die
  Rückblick-Monate werden geteilt – die älteren bestimmen die Spanne, die jüngsten 6 prüfen sie. Für die Leitung ein
  Satz: „lag im Schnitt um ±X Plätze daneben“. **Buchungsstände** werden ab jetzt einmal im Monat festgehalten
  (Grundlage für ein späteres Pickup-Modell). Die ausführliche Prognose bleibt unter Auswertung.
* **Kennzahlen** nur aus vorhandenen Daten: verfügbare Betten (ohne defekte und Baustellen), Auslastung darauf,
  Belegtage je Gruppe, Ausfalltage durch Defekte mit Ø Tagen bis bezugsfertig, Ø Jahre seit Renovierung, Zimmer
  innerhalb des Zyklus. Was neue Daten bräuchte (Erlöse, Abweisungen, Zustandsnote, Pickup), steht als Lücke da.
* **Engpässe** bleiben im Tagesbetrieb unter Auswertung → Zimmer & Engpässe.

## Haus 6 neu aufgeteilt, Flur = Etage (neu in 0.40)

* **0.40.1 – Ladezeiten behoben:**
  * Die Haus-6-Regel fragte bei jeder einzelnen Zimmerprüfung die Einstellungsdatei ab. Beim Zuteilen sind das
    hunderttausende Prüfungen, und jede wurde etwa 17-mal langsamer. Jetzt wird höchstens alle 2 Sekunden
    nachgesehen. Im Test mit 250 Personen braucht „Heute“ damit 2,7 statt 6,9 s, mit echten Daten ist der Gewinn
    größer.
  * Rechnet das Programm einmal länger, bleibt die Seite stehen, statt nach 3 Sekunden leer neu aufgebaut zu werden.
    Das war das „nur noch Hintergrund“.
  * „Bezugsfertig“ prüft die Tageszentrale nur noch für die nächsten 3 Tage.

* **Haus 6, Bad über den Flur:** Je Etage haben die Zimmer **x01, x02, x08 und x09** das Bad über den Flur und
  bleiben nur für Männer. Das Hauptprogramm führte zusätzlich x05 so; das ist in der neuen Oberfläche korrigiert.
  Eigene Angaben in den Zimmer-Stammdaten gehen weiter vor.
* **Haus 6: Aufteilung je Etage** (Einstellungen, schaltbar, mit Vorschau und Rückgängig):
  * **Hauptmaßnahmen** dürfen in die 5 Zimmer mit eigenem Bad. Das entlastet Haus 2.
  * Auf **renovierten Etagen** (alle Zimmer mit Renovierungsvermerk) bekommen **Mieter bevorzugt x01/x02** und
    **UWT bevorzugt x08/x09**. Die Zimmer mit eigenem Bad bleiben dort möglichst für Hauptmaßnahmen frei.
  * Nichts ist reserviert: Es gibt nur Vorrang bei der Zimmerwahl.
  * Vor dem Einschalten zeigt eine Vorschau, welche Vorschläge für Anreisen der nächsten 8 Wochen sich ändern
    würden.
  * **Achtung:** Das Hauptprogramm kennt diese Aufteilung nicht. Zuteilen dann nur in der neuen Oberfläche.
* **Renovierung:** Ein Flur ist die **ganze Etage**, in Haus 2 (Ost und West gehören baulich zusammen) und in Haus 6
  (9 Zimmer, ≈ 40.000 €). Mit 100.000 € passen 1 Etage in Haus 2 oder 2 Etagen in Haus 6.

## Ehrliche Prognose-Kennzahlen, Renovierungsplanung (neu in 0.39)

**Prognose (Auswertung → Prognose):**
* **Zeitraum durchgängig:** Kennzahlen, Szenario-Vergleich, Standortvergleich und die Executive-PDF folgen jetzt
  der Auswahl 12/24/36 Monate. Vorher blieben sie fest bei 12.
* **„Monate an der Warnschwelle“** statt „Kapazitätsrisiko“. Gezählt werden die Monate, deren obere 80 %-Grenze
  85 % der Kapazität erreicht. Das ist eine Schwellenprüfung, keine Wahrscheinlichkeit. Die Erklärung steht jetzt
  sichtbar unter jeder Kennzahl, nicht nur beim Darüberfahren.
* **Ab Monat 13 nur fortgeschrieben:** Der Backtest prüft bis 12 Monate. Danach ist die Prognose im Graph grau
  hinterlegt, in der Tabelle als „fortgeschrieben“ markiert und in der PDF mit ¹ gekennzeichnet.
* **Prognosegüte ohne grüne Ampel:** Das 80 %-Band wird aus denselben Rückblick-Fehlern bestimmt, die Trefferquote
  liegt deshalb fast zwangsläufig bei 80 %. Das steht jetzt dabei, statt als Gütesiegel grün zu leuchten.
* **Untere Bandgrenze nie unter dem gebuchten Bestand:** Was schon gebucht ist, steht fest.

**Zimmer → Renovierung** (unverbindliche Planung, nur Haus 2 und 6; nichts wird gesperrt oder umgezogen):
* **Welcher Flur als Nächstes?**
  * **Bedarf** in Punkten je Zimmer: Mängel nach Stufe (3/2/1), „Renovierung nötig“ (4 P.), länger als 90 Tage
    offen (+1 P.). Zimmer, die in den letzten 5 Jahren renoviert wurden, senken den Bedarf (−3 P.).
  * Jeder Grund steht dabei. Fehlende Renovierungsvermerke stehen als **Lücke** da, nicht geschätzt.
  * Dazu Sonderzimmer (EMR, Kurzmaßnahmen/Allergiker, Gäste, „nur Männer“), die Kosten laut Annahme und der
    beste Monat im gewählten Jahr.
* **Was passt ins Budget?** Je Haus die bedürftigsten Flure, solange die obere Kostenschätzung ins Jahresbudget
  passt.
* **Monate je Flur:**
  * Für jeden Monat steht da, wer im Bauzeitraum wohnt (Umzug nötig) oder anreist (umleiten), ab wann ein
    Belegungsstopp nötig ist, wie viele Zimmer im Haus frei sind und welche Mietverträge betroffen sind.
  * Grundlage sind nur bekannte Buchungen. Der beste Monat ist mit ★ markiert.
  * Ein Klick zeigt alle Einzelheiten. **„Vormerken“** speichert nur einen Plan-Eintrag (mit Rückgängig).
* **Jahresplan:** je Monat Flure, Zimmer und Betten, dazu die Jahressumme und die Kosten gegen das Budget. Export
  über **Excel**.
* **Annahmen** (änderbar):
  * Kosten Haus 2 = 100.000 € je Flur
  * Kosten Haus 6 = 10.000 € je Flur + 3.000–4.000 € je Zimmer
  * Budget 100.000 € je Jahr
  * Dauer 30 Tage
  * Belegungsstopp 56 Tage vorher
  * gesperrte Monate
  
  Gespeichert wird das in `importe/modern_renovierung.json`. Belegungsdaten werden dabei nicht verändert.

## Tageszentrale und Darstellung „INNternat“ (neu in 0.38)

* **Laptop (0.38.1):** Geprüft bei 1024, 1280 und 1536 px Fensterbreite, z. B. 1920×1080 mit 125–150 %
  Skalierung oder 1366×768.
  * Unter 1200 px Breite wird die Seitenleiste automatisch schmal: Symbole mit Tooltip, Zähler bleiben sichtbar.
  * Breite Tabellen scrollen waagerecht, statt Spalten abzuschneiden.
  * Die Tageszentrale rückt enger zusammen: Knöpfe unter dem Text, kleinere Kennzahlen, flacherer Kopf bei
    niedriger Fensterhöhe.
* **Neue Darstellung „INNternat“** (wird beim ersten Start einmalig eingeschaltet):
  * Layout mit dauerhaft sichtbarer, beschrifteter Seitenleiste. Einklappen mit Strg+B oder „Leiste einklappen“.
  * Türkis-Grau als Akzent. Überschriften und Kennzahlen in Bahnschrift, Text in Candara. Beides sind
    Windows-Schriften, sonst gelten die System-Schriften.
  * Hell und dunkel, umschaltbar direkt in der Seitenleiste („Helle/Dunkle Darstellung“). Die Wahl wird
    gespeichert.
  * Alle Texte und Statusfarben haben mindestens 4,5:1 Kontrast. Die Statusfarben (frei grün, belegt blau, Mangel
    orange, kritisch rot) sind bewusst nicht türkis und stehen immer mit Text oder Symbol.
  * Zurück zum bisherigen Aussehen: Werkzeugleiste unten rechts → „Original-Zustand“.
* **Logo:** Liegt `INNternat_Logo.png` im INNternat-Ordner (neben `modern_ui`), steht es unverändert oben in der
  Seitenleiste, auf dunklem Grund auf einer hellen Fläche. Ohne Datei steht dort der Schriftzug „INNternat“. Das Logo
  wird nicht ins Programm eingebaut.
* **Kontextleiste oben:** Sie zeigt nur die Unteransichten des gewählten Bereichs, z. B. bei Zimmer Übersicht ·
  Karten · Zeitstrahl · Liste · Defekte Zimmer · Änderungen. Dazu kommen Datenstand, Rückgängig, Neuigkeiten und
  Aufgaben. Die Hauptnavigation steht nur links.
* **Heute → Tageszentrale** (neue Standardansicht; Postfach und Übersicht bleiben als Umschalter):
  * Datum und eine Zeile, wie viel heute ansteht.
  * Kennzahlen: Jetzt klären, Anreisen heute (ohne Zimmer), Reinigung vor Einzug, Zimmer nicht nutzbar (mit
    Mängeln), frei nach Planung (Tiefstand). Jede Kennzahl ist ein Knopf zur passenden Stelle.
  * **Als Nächstes:** dringende und anstehende Aufgaben, nummeriert und nach Dringlichkeit sortiert, mit Bereich,
    direkter Aktion (bestehender Ablauf mit Prüfungen und Rückgängig), „Fälle ansehen“ (öffnet das Postfach an der
    Stelle) und „Später“.
  * **Die nächsten 7 Tage:** je Tag Anreisen (ohne Zimmer, x von y bezugsfertig) und Abreisen. Ein Klick öffnet die
    Anreise.
  * **Freie Zimmer nach Planung:** 5 Wochen als Balken, mit EMR und Doppelzimmern. Engpässe stehen zusätzlich als
    Text und Symbol da.
* **Outlook-Vorschau** (nur lesen): In den Einstellungen unter „Outlook-Vorschau auf ‚Heute‘“ den Ordner eintragen,
  z. B. `Internatsdienst` (Posteingang dieses Postfachs) oder `Internatsdienst/Posteingang/Anreisen`. Dann zeigt
  die Tageszentrale die neuesten 6 Mails mit Zeit, Betreff, Absender und „ungelesen“.
  * Es wird nichts gesendet, verschoben, gelöscht oder als gelesen markiert, und Outlook wird nicht gestartet.
  * Voraussetzung ist das klassische Outlook, das unter Windows läuft (derselbe Weg wie bei Erinnerungen und
    Briefing). Das neue Outlook hat diese Schnittstelle nicht.
  * Ohne Ordner zeigt der Block nur einen Hinweis und keine Inhalte.

## Postfach, Änderungen je Zeitraum, Schloss/Schlüssel als FM-Auftrag (neu in 0.37)

* **Postfach auf *Heute*** (wie Outlook, Standard in allen Layouts):
  * Links stehen die Aufgaben als Zeilen, gruppiert nach dringend, als Nächstes und zur Info. Rechts erscheinen
    alle Fälle der gewählten Aufgabe:
    * Planungen in unbewohnbaren Zimmern mit Ausweichvorschlag zum Anhaken.
    * Personen einer Anreise mit „Übernehmen“ je Person oder „Alle Vorschläge übernehmen“.
    * Zimmer, die vor dem Einzug noch gereinigt werden müssen, einzeln oder alle.
    * Allergiker, Widersprüche zum Gebäudeplan und FM-Aufträge.
  * Erledigtes verschwindet. Ist eine Aufgabe ganz erledigt, rückt die nächste nach. Mit den Pfeiltasten geht es
    hoch und runter.
  * Ganz oben steht „Überblick heute“ mit den Anreisen der nächsten 7 Tage, frei nach Planung, Abreisen und
    Reinigung.
  * Oben schaltet „Postfach | Übersicht“ auf die bisherige Ansicht zurück.
* **0.37.1:** Bei schmalem Fenster bricht die Leiste mit den Unteransichten jetzt um, statt unsichtbar abgeschnitten
  zu werden. Vorher fehlten dort z. B. „Änderungen“ oder „Defekte Zimmer“. In Showcase steht die Versionsnummer
  unten im Menü „Mehr“.
* **Zimmer → Änderungen:** Was im gewählten Zeitraum geändert wurde, als Tabelle:
  * Inhalt: Zuteilungen (geplant, umgeplant, entfernt, fest), Umzüge und Auszüge/Abbrüche, Mängel.
  * Zeiträume: Diese Woche, Letzte Woche, 7 Tage, 30 Tage oder frei von–bis.
  * Filter nach Art, sortierbar, Klick auf das Zimmer öffnet die Zimmerkarte.
  * **Excel** speichert die Liste mit Filter in den Spaltenköpfen.
  * Quelle ist das Änderungsprotokoll. Was nur im Gebäudeplan steht, ist dort nicht enthalten.
* **Tür/Schloss/Schlüssel defekt:**
  * Das Zimmer ist nicht nutzbar, das FM behebt es aber schnell. Deshalb wird **nicht umgeplant**, solange die
    Anreise noch 3 Tage oder mehr entfernt ist.
  * Stattdessen kommt die Aufgabe „Zimmer nicht nutzbar (Schloss/Schlüssel) – FM-Auftrag“ mit Frist, also dem
    nächsten Einzug. Dort lässt sich der Auftrag mit **FM-Auftrag kopieren** (ohne Namen, mit Frist) in eine Mail
    oder Teams einfügen. Nach der Reparatur markiert **Als behoben markieren** die Zimmer.
  * Wird es knapp (Anreise in weniger als 3 Tagen), ist die Aufgabe dringend, und der Fall kommt wieder zum
    Umplanen. Schimmel, Ungeziefer usw. werden wie bisher sofort umgeplant.

## Anreiselisten als PDF, Showcase aufgeräumt (neu in 0.36)

* **Anreiselisten Bad Pyrmont und Weser-Ems:** Dort kommen die Listen als PDF „Teilnehmer Beginn“ aus der
  Teilnehmerverwaltung. Sie werden unter *Daten & Import → Anreiselisten hochladen* eingelesen, mit
  Änderungsbericht vor dem Übernehmen wie bei den Excel-Listen.
  * **K** heißt: wohnt im Internat und braucht ein Zimmer. Personen ohne K werden mitgeführt, bekommen aber
    kein Zimmer.
  * **Anreise** ist das Eintrittsdatum der Person. Ein Sternchen markiert einen verspäteten Einstieg, das steht dann
    in der Bemerkung.
  * **Abreise** ist das Ende der Maßnahme.
  * **EMR** wird an der Maßnahme erkannt.
  * Geburtsdatum und Kostenträger werden **nicht** übernommen.
  * Die PDF hat keine TN-ID. Personen werden deshalb über Name und Anreisetag wiedererkannt.
* **Goslar bleibt bei den Excel-Listen:** Sie haben die TN-ID und die Bemerkungen (Allergiker, Hilfsmittel,
  Begleitung, Vortag), die die PDF nicht hat. Beide Formate zu mischen, würde Personen doppelt anlegen. Deshalb
  nimmt Goslar keine PDF-Listen an.
* **Showcase:**
  * Links im Dock steht jetzt der Standort, ein Klick darauf wechselt ihn.
  * Direkt sichtbar sind nur noch die fünf Hauptbereiche Heute, Anreisen, Zimmer, Reinigung und Auswertung.
    Termine, Assistenz, Mieter, Daten & Import, Inventar und Einstellungen liegen unter „Mehr“. Ein Punkt zeigt,
    wenn dort etwas offen ist.
  * Die Suche ist nur noch ein Symbol.
  * Die Kennzahlen sind kleiner und flacher.

## Drei Standorte: Goslar, Bad Pyrmont, Weser-Ems (neu in 0.35)

Beim Start fragt die Oberfläche: **Welcher Standort?** Vorausgewählt ist der zuletzt gewählte, Enter genügt.
Gewechselt wird jederzeit über das Logo oben links, wo unter „Belegung“ der aktuelle Standort steht.

* **Getrennte Verwaltung:** Heute, Anreisen, Zimmer, Reinigung, Termine, Mieter, Inventar sowie Daten & Import
  gelten nur für den gewählten Standort. Jeder Standort hat einen eigenen Datenordner. Goslar bleibt, wo es immer
  war. Bad Pyrmont liegt in `Standorte\BP`, Weser-Ems in `Standorte\WE`. Jeder Ordner hat eigene Eingangsordner
  (`Gebaeudeplan`, `Listen`, `UWT`), eigene Sicherungen, eigenen Verlauf und eigenes Rückgängig. Beim Wechsel wird
  das Rückgängig geleert, damit nie ein Schritt im falschen Standort zurückgenommen wird.
* **Auswertung und Prognose bleiben wie bisher:** Sie zeigen immer alle drei Standorte und lesen weiter aus dem
  Goslar-Ordner (Belegungs-Pivot, Kapazitäten, Statistik). Diese Quellen pflegt man im Standort Goslar. Die
  Darstellung (Layout und Farben) gilt für alle Standorte.
* **Gebäudeplan:** Den Export aus dem Belegungssystem wie gewohnt unter *Daten & Import → Gebäudeplan hochladen*
  einlesen, im jeweiligen Standort. Bad Pyrmont („BP-A 103“, Gebäude A–D, UG bis 6. OG) und Weser-Ems
  („WE-A 202 R“, Internat A–G, UG bis 3. OG) werden mit Häusern, Etagen, Betten, Belegungen und Sperrungen erkannt.
  Gebäudeskizzen sind dafür nicht nötig.
* **Zimmer eingeben:** Die Zimmerprüfung versteht „A 103“, „a103“ oder „A-202-R“, je nach Standort.
* **Regeln:** Die Zuteil-Regeln des Hauptprogramms sind auf Goslar zugeschnitten. In Bad Pyrmont und Weser-Ems
  gelten zunächst neutrale Regeln: Alle Zimmer stehen allen Gruppen offen. Doppelzimmer sind nur für UWT und
  Gäste, Gästezimmer nur für Gäste. Tier-Zimmer, „nur Männer“ und „außer Betrieb“ gelten so, wie sie in den
  Zimmer-Stammdaten markiert sind. Eigene Regeln je Standort (Allergiker-, Tier-, Gästezimmer …) kommen nach und
  nach dazu.
* **Daten & Import** zeigt in Bad Pyrmont und Weser-Ems zunächst nur Anreiselisten und Gebäudeplan. UWT,
  Schlüssellisten, ZKL und Zimmer-Pivot sind auf die Goslarer Listen zugeschnitten und kommen dazu, sobald es die
  Listen der Standorte gibt.
* **In Goslar ändert sich nichts.** Das Hauptprogramm bleibt unverändert und kennt weiterhin nur Goslar.

## Ergebnisse der UX-Prüfung (neu in 0.34)

Eine externe UX/UI-Prüfung hat sechs Punkte gefunden. Alle sind umgesetzt:

* **Nichts geht beim Schließen verloren:** Wer in einem Panel (z. B. *Neuer Mieter*) etwas eingegeben oder angehakt
  hat und es mit Esc, ✕ oder einem Klick daneben schließt, wird gefragt: *Eingaben verwerfen?* Die Antwort
  „Weiter bearbeiten“ (oder Esc) behält alles. Ohne Eingaben schließt das Panel wie bisher sofort. „Abbrechen“ im
  Formular verwirft weiterhin ohne Rückfrage.
* **Lesbarere Kleinschrift:** Spaltenköpfe, Hinweise und Datumsangaben sind heller (Kontrast mindestens 4,5:1 auf
  allen Flächen, WCAG). Das Layout ist unverändert.
* **Datenstand sichtbar:** In der Kopfzeile steht „Stand 14:32“, also wann die Daten zuletzt geladen wurden. Hat das
  Hauptprogramm gespeichert, wird neu geladen und die Anzeige leuchtet kurz auf. Ist gerade ein Formular offen, steht
  dort „· neue Daten“ (orange); neu geladen wird nach dem Schließen.
* **Bericht nach dem Einlesen beim Start:** Neue Dateien in den Ordnern „Listen“ und „UWT“ werden wie im
  Hauptprogramm beim Start übernommen. Die Meldung nennt jetzt, wie viele Personen neu sind, wie viele
  geändert oder entfallen sind und wie viele geplante Zimmer betroffen sind. Mit *Was hat sich geändert?* öffnet sich
  der Änderungsbericht. Dort gibt es „Rückgängig machen“ und den Sprung zu den Anreisen. Das gilt auch für *Daten &
  Import → Ordner jetzt einlesen*.
* **Sortieren per Tastatur:** Die Spaltenköpfe sind mit Tab erreichbar. Enter oder Leertaste sortiert, und
  Bildschirmleser hören Spalte und Richtung.
* **Weitere Darstellungen:** Standard bleibt „Original“. Layouts und Farben stehen nur noch unter *Weitere
  Darstellungen*, in der Werkzeugleiste unten rechts als ein Knopf und in den Einstellungen eingeklappt. Dass ein
  anderes Theme auch das Layout zu Classic Grid wechselt, steht direkt dabei. Hell/Dunkel und Dichte erscheinen
  nur in den weiteren Darstellungen.

## Auf einen anderen PC umziehen (neu in 0.33.1)

* Den ganzen Ordner `INNternat` kopieren (am besten an denselben Pfad), auf dem neuen PC Python 3.11+ installieren und
  `modern_ui\Start.bat` starten. Eine mitkopierte Python-Umgebung (`modern_ui\.venv`) passt nicht zum neuen PC –
  `Start.bat` erkennt das jetzt selbst, löscht sie und legt sie neu an (vorher: Meldung „did not find executable …“).
* **Python-Version (0.33.2):** Für ganz neue Versionen (z. B. 3.15) gibt es oft noch keine fertigen Pakete – die
  Installation bricht dann ab („Microsoft Visual C++ 14.0 … required“). `Start.bat` nimmt deshalb bevorzugt Python
  3.13, dann 3.12, 3.11, erst danach die neueste. Empfehlung: Python 3.13 installieren (python.org oder
  `py install 3.13`), `modern_ui\.venv` löschen, neu starten.

## Abbruch / vorzeitiger Auszug (neu in 0.33)

* In der **Zimmerkarte** bei jeder Person, die schon im Zimmer wohnt: **„Auszug / Abbruch …“** – letzten Tag im
  Zimmer und Grund (Abbruch, vorzeitiger Auszug, sonstiges) wählen, **Auszug buchen**.
* Gekürzt wird in einem Schritt überall: Abreise in der Anreiseliste (Grund kommt in die Bemerkung), die eigene
  Planung und – bis zum nächsten Gebäudeplan – die Buchung im gespeicherten Gebäudeplan. Vorher blieb das Zimmer
  belegt, solange der Gebäudeplan die alte Abreise zeigte. Danach ist das Zimmer frei und kommt auf die
  Reinigungsliste. Rückgängig ist möglich; im Belegungssystem bitte ebenfalls buchen.
* Mieter: Vertragsende auf der Seite *Mieter*. Kommt jemand gar nicht: *Anreisen → Person entfernen*.
* Zimmerhistorie: übernimmt jetzt auch ein früheres Ende (nach Abbruch) statt der ursprünglich geplanten Abreise.

## Planung widerspricht dem Gebäudeplan – nie mehr still „frei“; Schlüssellisten abgleichen (neu in 0.32)

* **Fehler behoben (schwerwiegend):** Stand eine Person im Gebäudeplan in einem anderen Zimmer als in der eigenen
  Planung, galt still der Gebäudeplan (Regel des Hauptprogramms) – das geplante Zimmer erschien **frei**, obwohl
  Zuteilen und Suche es weiter zeigten. War der Gebäudeplan veraltet, drohte eine Doppelbelegung.
* Jetzt: dringende Karte **„Planung widerspricht dem Gebäudeplan“**, Hinweis in der Zuteilung, ein Kasten in der
  Zimmerkarte, gestrichelter Rahmen mit „?“ in der Übersicht und „⚠ strittig – Gebäudeplan: …“ in der Suche.
  Bis zur Klärung wird das geplante Zimmer **niemand anderem** angeboten (Zuteilen, Vorschläge, Ziehen im Zeitstrahl,
  Zimmer prüfen, Person hinzufügen, Ausweichzimmer).
* Klären per Klick: **Gebäudeplan stimmt** (eigene Planung wird auf dessen Zimmer gesetzt) oder **Planung stimmt**
  (gilt dann auch gegen den Gebäudeplan; dessen Zimmer wird frei – im Belegungssystem umbuchen). Mit Rückgängig.
* **Schlüssellisten abgleichen** (*Daten & Import*): die An- und Abreiselisten vom Empfang (Anreise, Abreise, An, Ab,
  Zimmer, Name …) hochladen – wo der Schlüssel ausgegeben wurde, wohnt die Person. Je Zeile: stimmt / korrigieren /
  nur im Gebäudeplan (im Belegungssystem umbuchen) / nicht gefunden; Hinweis, wenn laut Programm noch jemand anderes
  im Zimmer ist. Korrekturen für laufende Aufenthalte sind vorausgewählt; übernommen wird nur das Angehakte (Planung
  „fest“ und mit Vorrang vor dem Gebäudeplan), ein Rückgängig für alles.

## Bestimmtes Zimmer prüfen (neu in 0.31)

* In den **Personenangaben** (Klick auf den Namen in Zuteilen): Feld **„Bestimmtes Zimmer prüfen“** – Zimmer
  eingeben (z. B. „3.2-111“, „3.2 111“) und „Prüfen“. Das Programm sagt, ob das Zimmer passt, nur als Ausnahme geht
  (z. B. „nur Kurzmaßnahmen“) oder warum nicht – mit allem, was im Zeitraum im Weg ist (wer, von wann bis wann,
  Gebäudeplan oder eigene Planung, Reinigungsabstand).
* Passt es oder geht es als Ausnahme: **Zuweisen** bzw. **Trotzdem zuweisen** direkt dort.
* Nie möglich (wie im Hauptprogramm): unbewohnbare Zimmer, belegte/gesperrte Zeiträume, fremde Mitbewohner und
  Doppelzimmer für andere als UWT und Gäste. Ist ein Zimmer im Gebäudeplan fälschlich als Doppelzimmer geführt,
  hilft *Einstellungen → Zimmer-Stammdaten*.

## Meldungen anklicken, Ausweichzimmer erst prüfen (neu in 0.30)

* **Klick auf den Text einer Karte** (Heute und Aufgaben) zeigt alle betroffenen Fälle statt nur der ersten zwei,
  drei Namen – z. B. alle Allergiker mit Anreise, Zimmer und „auf der Etage ✓“, oder alle Planungen in
  unbewohnbaren Zimmern. Bei anderen Karten führt der Klick an die passende Stelle.
* **„Prüfen und zuweisen“** (vorher „Ausweichzimmer zuweisen“): Liste aller Planungen mit Konflikt bzw. in
  unbewohnbaren Zimmern – Person, Anreise, Zimmer jetzt mit Grund, vorgeschlagenes Ausweichzimmer (beide Zimmer
  anklickbar). **Umgeplant wird nur, was angehakt ist** (oder „Alle mit Vorschlag auswählen“), ein Rückgängig für alles.
* Wer **schon eingezogen** ist, bekommt kein Ausweichzimmer vorgeschlagen – das wäre ein Umzug (Zimmerkarte →
  Umzug planen).
* **Fehler behoben:** Die Ausweichzimmer wurden je Person einzeln gesucht – mehrere Personen konnten dasselbe Zimmer
  bekommen (im Test landeten 5 Personen im selben Zimmer). Jetzt werden sie gemeinsam verteilt: kein Zimmer doppelt
  für denselben Zeitraum.

## Zimmerhistorie, deutlichere Zimmerfarben, flexible Mietverträge (neu in 0.29)

* **Zimmerhistorie:** Die neue Oberfläche merkt sich bei jedem Laden, wer wann in welchem Zimmer gewohnt hat (laut
  Gebäudeplan und eigener Planung) – auch wenn die Person später aus Gebäudeplan und Listen verschwindet. Die
  Zimmerkarte zeigt **„Früher in diesem Zimmer“**, die Suche (**Strg+K**) findet ehemalige Bewohner mit Zimmer und
  Zeitraum. Beim ersten Start wird aus den automatischen Sicherungen nachgetragen (so weit sie zurückreichen).
  Umgeplante oder vor der Anreise gestrichene Planungen bleiben nicht hängen. Aufbewahrt wird 5 Jahre nach dem
  Auszug, danach wird automatisch gelöscht. Gespeichert in `importe/modern_zimmerhistorie.json` (wird mitgesichert).
* **Zimmerfarben:** frei, belegt und geplant waren kaum zu unterscheiden (belegt und geplant fast dieselbe Farbe).
  Jetzt: **frei** kräftigeres Grün, **belegt** helleres Blau, **geplant** hohl mit gestricheltem Rand – auch bei
  Farbsehschwäche unterscheidbar, Schrift gut lesbar. Gilt für Übersicht, Zeitstrahl, Legenden und alle Layouts.
* **Flexible Mietverträge** (*Mieter → Neuer Mieter → „Flexibler Mietvertrag“*, sonst aus): Die abweichenden
  Textstellen stehen in `Vorlagen/Mieter/Mietvertrag.vorlage` als eigene Zeilen – `?flexibel <Text>` nur im flexiblen,
  `?!flexibel <Text>` nur im üblichen Vertrag (wie `?kaution`). Fehlen die Textstellen, wird kein flexibler Vertrag
  erstellt (klare Meldung). Welche Verträge flexibel sind, merkt sich das Programm für „Unterlagen neu erstellen“.
  Das Hauptprogramm erstellt weiterhin immer den üblichen Vertrag.

## Sortieren per Klick auf die Spaltenüberschrift (neu in 0.28)

* In allen Listen mit Kopfzeile (Zuteilen, Personen, Abreisen, Firmenprogramm, Zimmer-Liste, Defekte Zimmer – je
  Dringlichkeit für sich –, Reinigung, Inventar, Zimmer-Stammdaten …): Klick auf eine Überschrift sortiert aufsteigend (▲), nochmal absteigend (▼), ein drittes Mal
  wieder wie vorher.
* Daten werden als Datum sortiert (Zeitraum: erst Beginn, dann Ende), Zahlen als Zahl, Zimmer „natürlich“
  (2-9 vor 2-10); leere Felder stehen immer am Ende.
* Die Wahl bleibt erhalten, solange das Fenster offen ist – auch nach Änderungen und beim Zurückwechseln.
* Spalte „Gruppe“ etwas breiter, damit „Vorb.“, „Haupt“ und „Mieter“ ganz zu sehen sind.

## Gruppen: Hauptmaßnahme, vorbereitende Maßnahme, Assessment, UWT, Gast, Mieter (neu in 0.27)

* **Neue Person anlegen** (Zimmerkarte → Person hinzufügen): kein Feld „Maßnahme“ mehr. Gewählt wird nur die
  Gruppe – Hauptmaßnahme, vorbereitende Maßnahme, Assessment, UWT, Gast oder Mieter. Details wie die genaue Maßnahme
  (z. B. FIAE, iBTZ) oder eine Hospitation gehören in die Bemerkung.
* **Personenangaben** (Klick auf den Namen): dieselben Gruppen, dazu EMR. RVL wird weiter erkannt und gilt als
  vorbereitende Maßnahme (mit der Vorliebe für Haus 3.1); gespeichert wird nur, wenn die Gruppe wirklich umgestellt wird.
* Spalte **Gruppe** in Zuteilen und Personen: „Haupt“, „Vorb.“, „ASS“, „EMR“, „UWT“, „Gast“, „Mieter“.
* Die Zuteilungsregeln bleiben die des Hauptprogramms (Hauptmaßnahme = bisher „Reha-Maßnahme“, vorbereitende Maßnahme
  = RVL/RVT).

## Flur-Raster: Abreisewellen je Flur (neu in 0.26, zum Ausprobieren)

* *Zimmer → Zeitstrahl → Umschalter „Zimmer | Flure“* (zweite Zeile). In der Fluransicht steht je Flur (Haus,
  Etage, West/Ost) eine Zeile, je Woche eine Spalte (4/8/12 Wochen). Die Zahl im Feld sagt, zu wie vielen
  **Abreisewellen** die belegten Zimmer gehören – grün 1, gelb 2, rot 3 und mehr. Wenige Wellen heißt wenige
  Reinigungsanlässe und Übergaben auf dem Flur.
* **Abreisewelle:** Zimmer, die im selben Reinigungsfenster ganz frei werden – Wochenende zählt zum Montag, eine Welle
  umfasst höchstens zwei aufeinanderfolgende Werktage ab dem ersten Auszug (Fr + Mo = eine Welle, Di + Fr = zwei).
  Doppelzimmer zählen erst, wenn beide ausgezogen sind.
* **Gewertet** werden lange Aufenthalte. Kurze (EMR, ASS, UWT, Gäste, bis 8 Wochen) und Mieter stehen klein im Feld
  („5 kurz“, „1 M“) und machen einen Flur nicht schlechter.
* Klick auf ein Feld: die Wellen dieser Woche mit Zimmern, Namen und Zeiträumen, dazu kurze Aufenthalte und Mieter;
  „Zimmer im Zeitstrahl zeigen“ öffnet den Zeitstrahl nur für diesen Flur (Filter oben mit ✕ aufheben).
* Die Ansicht zeigt nur – sie verschiebt nichts und ändert keine Daten. Bringt sie nichts, kommt sie wieder raus.

## Vertragsnummern der Mieter mit bisherigen Verträgen abgleichen (neu in 0.25)

* Bisher zählte die Nummer nur die Verträge, die mit diesem Programm erstellt wurden – im neuen Jahr also ab
  „26-001“, obwohl es schon Verträge gab. Jetzt wird abgeglichen mit: der Mieterliste, den Dateien im Ablageordner
  der Unterlagen, einem **Ordner mit den bisherigen Verträgen** (auch Unterordner; Nummer im Dateinamen, z. B.
  „MV 26-047 …“, „Mietvertrag_26.047 …“) und einer von Hand festgelegten **zuletzt vergebenen Nummer**. Vorschlag ist
  die höchste Nummer des Jahres + 1; darunter steht, woher sie stammt.
* Einstellen unter *Mieter → Neuer Mieter → „Nummern mit bisherigen Verträgen abgleichen“*.
* Eine schon vergebene Nummer (auch aus einer Datei) lässt sich nicht noch einmal verwenden – die Meldung nennt die
  nächste freie.

## Tagesbriefing per Outlook, Allergiker mit Vorrang auf der Allergiker-Etage (neu in 0.24)

* **Tagesbriefing** (*Einstellungen → Allgemein → Erinnerungen*): einmal am Tag ab der eingestellten Uhrzeit die
  wichtigsten Punkte – wahlweise als **Outlook-Termin** (mit Erinnerung, als „frei“ eingetragen) oder als **E-Mail an
  mich**. Inhalt: Dringendes zuerst, „als Nächstes“, Anreisen heute/morgen mit „x von y bezugsfertig“, Abreisen,
  Reinigung, freie Zimmer, Allergiker, Anzahl fälliger Termine und offener Mails. **Ohne Personennamen** – Details
  stehen im Programm. *Vorschau* zeigt den Text, *Jetzt testen* schickt ihn sofort (zählt nicht als heutiges).
  Geprüft wird beim Start und alle 15 Minuten; klappt der Versand nicht (Outlook zu), wird es an dem Tag nicht
  ständig wiederholt – die Zeile darunter zeigt den letzten Stand. Nur unter Windows mit Outlook (klassisch).
* **Allergiker haben Vorrang auf der Allergiker-Etage (Haus 2, 1. OG):** Die Etage ist für sie da, Allergiker sind
  selten – deshalb werden sie dort bevorzugt eingeplant, auch bei langen Maßnahmen und auch in 101–110 (sonst nur
  EMR). Die Etagen-Regeln erzeugen für Allergiker keine Warnung mehr; „Optimieren“ zieht sie nicht von der Etage weg.

## Hinweise aus den Anreiselisten, Allergiker-Etage, Bereitschaft, Reinigungsvorschau (neu in 0.23)

* **Hinweise aus der Anreiseliste** (Spalte „Internatsdienst“): Beim Zuteilen stehen kleine Marken am Namen –
  *Allergiker*, *Hilfsmittel* (z. B. Duschhocker, Rollator), *Begleitung* (z. B. Ehemann im DZ), *evtl. Vortag*;
  sonstiger Text als *Hinweis*. Der volle Text steht beim Überfahren. Das bei EMR übliche „ev. Anr.“ erzeugt
  bewusst keine Marke (EMR werden ohnehin ab dem Vortag geplant).
* **Allergiker-Etage (Haus 2, 1. OG):** Für Allergiker schlägt die Zuteilung dort ein freies, nach den Regeln
  zulässiges Zimmer vor – nie eines mit gemeldetem Schimmel, Ungeziefer, Geruch oder verschmutztem Boden. Liegt die
  Planung woanders, wird gewarnt (mit Ausweichvorschlag, falls frei). Eigene Meldung: Karte unter *Heute*
  (dringend, wenn die Anreise in 7 Tagen ist und das Zimmer nicht passt) und einmal je Person eine Windows-Meldung.
  Seit 0.24 haben Allergiker dort Vorrang: Die Regeln „1. OG nur Kurzmaßnahmen“ und „101–110 nur EMR“ gelten für sie nicht.
* **Bezugsfertig je Anreise** (*Anreisen*, Kachel „x von y bezugsfertig“): Zimmer gespeichert, kein Konflikt,
  Reinigung vor genau dieser Anreise erledigt. Klick zeigt, was fehlt und was vorzubereiten ist (Hilfsmittel,
  angekündigte Begleitung, offene Mängel). Auch auf der Anreise-Karte unter *Heute*.
* **Reinigung:** „Mehrere abhaken“ – alle sichtbaren, je Haus oder je Flur (mit Rückgängig). Neue Ansicht
  **Vorschau 6 Wochen**: Zimmer je Tag und Haus, Spitzentage markiert (gezählt werden Zimmer, nicht Arbeitszeit).
* **Zimmer-Übersicht:** neue Kachel **nicht bezugsfertig** (frei, aber Reinigung der letzten 14 Tage offen oder
  dringender Mangel), Besen an der Kachel; auch kombinierbar, drucken und Excel.
* **Anreiselisten-Import mit Änderungsbericht:** vor dem Übernehmen steht, was sich gegenüber dem jetzigen Stand
  ändert – geänderte An-/Abreisen (alt → neu), Internat, neue Hinweise (z. B. Allergiker), wer nicht mehr auf der
  Liste steht, wer neu ist; geplante Zimmer, die davon betroffen sind, stehen oben und sind markiert.

## Zähler an den Menüpunkten, Glocke, Haptik (neu in 0.22)

* **Zähler an den Menüpunkten** (Seitenleiste und Dock), wie im Hauptprogramm: *Termine* (fällige Erinnerungen),
  *Mieter* (Verträge, die in den nächsten 6 Wochen enden), *Assistenz* (offene Mails), *Reinigung* (offen, obwohl
  jemand einzieht – rot), *Anreisen* (geplante Zimmer, die laut Gebäudeplan inzwischen belegt/gesperrt sind – rot).
  Beim Überfahren steht dran, was gezählt wird.
* **Glocke** oben neben „Aufgaben“: zählt ungelesene Neuigkeiten (dieselben wie im Hauptprogramm). Klick öffnet die
  Liste – ungelesene sind markiert; ein Klick auf eine Neuigkeit markiert sie als gelesen und springt dorthin,
  „Alle als gelesen markieren“ leert den Zähler.
* **Haptik – Eingaben mit Gewicht** (in den Layouts; der Original-Zustand bleibt wie er war): Knöpfe heben sich beim
  Überfahren leicht an und geben beim Drücken spürbar nach wie eine Taste; Kacheln, Umschalter und Menüpunkte drücken
  sich ein. Solange gespeichert wird, läuft oben ein schmaler Balken; danach rastet die Bestätigung mit einem Haken
  ein. Eingabefelder bekommen beim Hineinklicken einen deutlichen Ring, Schalter federn nach. Ist in Windows
  „Animationen reduzieren“ an, bleibt es bei Farbwechseln.

## Letzte Funktionen aus dem Hauptprogramm: Pivot-Struktur, Einfügen, Windows-Meldungen, Autostart (neu in 0.21)

Damit kann die neue Oberfläche alles, was das bisherige Programm konnte.

* **Pivot-Struktur** (*Daten & Import → Pivot → Pivot-Struktur …*): nur nötig, wenn eine Pivot-Datei anders aufgebaut
  ist als üblich – Tabellenblatt (automatisch oder fest), Ausrichtung, Ebenen, Kopfzeilen-Text, Zwischensummen-Endung,
  Datumsformat. Die Vorschau zeigt sofort, ob es passt (Tage, Zeitraum, Häuser je Standort); gespeichert wird nur, was
  passt. Rückgängig ist möglich. Es ist dieselbe Einstellung wie im Hauptprogramm.
* **Gebäudeplan aus der Zwischenablage** (*Daten & Import → Gebäudeplan → Aus Zwischenablage einfügen …*): im
  Belegungssystem die Gebäudeansicht markieren (Strg+A) und kopieren (Strg+C), ins Feld klicken, Strg+V – danach
  derselbe Abgleich wie beim Hochladen der Word-Datei.
* **Windows-Meldungen** (*Einstellungen → Allgemein → Erinnerungen*): fällige Termine, offene Reinigung vor einer Anreise
  und Facility-Checks erscheinen unten rechts als Windows-Meldung und unter Neuigkeiten – kurz nach dem Start und
  alle 15 Minuten, jede Meldung nur einmal, auch wenn das Hauptprogramm gleichzeitig läuft. Abschaltbar.
* **Mit Windows starten**: legt eine Verknüpfung im Autostart an; die neue Oberfläche startet dann minimiert und meldet
  Fälliges, ohne dass man sie öffnen muss. Ausschalten entfernt die Verknüpfung wieder.
* **Behoben:** Ein Klick in die Navigation direkt nach dem Start (während die Daten noch ankamen) ging manchmal
  verloren – die Navigation bleibt jetzt stehen und aktualisiert nur noch die Zahl an „Heute“.

## Kalender zum Anklicken, Ordner-Import, Klassenstärken, Ziehen im Zeitstrahl (neu in 0.20)

* **Termine → Monat:** Ein Klick auf einen Tag legt dort einen Termin an (beim Überfahren erscheint „+“; Titel
  eingeben, Enter speichert). Ein Klick auf einen Eintrag öffnet ihn – eigene Termine zum Bearbeiten, Anreisen,
  Abreisen und UWT zum Ansehen und Abhaken. „+N weitere“ zeigt alle Einträge des Tages.
* **Automatischer Import wie im Hauptprogramm:** Beim Start werden neue Dateien in den Ordnern „UWT“ (Blockpläne,
  Kalender, Klassenübersicht) und „Listen“ (Einheitslisten) eingelesen – schon gelesene Dateien (auch vom
  Hauptprogramm) werden übersprungen, Rückgängig ist möglich. Unter *Daten & Import* gibt es dazu „Ordner jetzt
  einlesen“. Liegt ein neuer Gebäudeplan im Ordner „Gebaeudeplan“, erscheint unter *Heute* eine Karte.
* **Klassenstärken (UWT):** Beim Import eines Blockplans (PDF ohne Personenliste) stehen die Klassen mit ihrer Anzahl
  im Internat zum Ändern da (0 = zählt nicht); die Vorschau rechnet sofort mit. Dauerhaft änderbar unter
  *Daten & Import → UWT → Klassenstärken …*.
* **Zeitstrahl:** Geplante Personen (noch nicht eingezogen) lassen sich mit der Maus in eine andere Zimmerzeile ziehen.
  Geprüft wird wie im Hauptprogramm (belegt, gesperrt, fremder Mitbewohner = geht nicht; Regelverstoß = Ausnahme mit
  Hinweis); vor dem Speichern „vorher → nachher“, beim DZ-Partner „Beide wechseln“ oder „Nur …“. Wer schon
  eingezogen ist, zieht wie bisher über „Umzug planen“ um.

## Übersicht: mehrere Kacheln, Filter nach Mangelart (neu in 0.19)

* **Mehrere Kacheln gleichzeitig:** Jeder Klick nimmt eine Kachel dazu oder wieder weg. Die Status-Kacheln (frei,
  belegt, geplant, gesperrt) gelten mit „oder“ – *frei + geplant* zeigt beide. *Mit Mängeln* und *unbewohnbar*
  schränken zusätzlich ein – *frei + mit Mängeln* zeigt die freien Zimmer, die Mängel haben. „Zurücksetzen“ hebt alles auf.
* **Mangelart** (Knopf neben den Kacheln, auch unter *Defekte Zimmer*): Stufe (rot/orange/gelb) und/oder Art
  (Heizung, Schimmel, Fenster …), mehrere wählbar. Die Auswahl ist dieselbe wie *Filter → Mangel* in Karten und Liste
  und gilt damit in allen Zimmer-Ansichten, bis sie aufgehoben wird.
* Drucken und Excel aus der Übersicht nehmen genau diese Auswahl (Überschrift z. B. „frei oder geplant · mit Mängeln ·
  Mangel: Heizung defekt“).

## Zimmer drucken und als Excel – mit „frei bis“ (neu in 0.18)

Unter **Zimmer** gibt es „Drucken & Export“ jetzt in der **Übersicht** und weiterhin in **Karten**/**Liste**. Gedruckt
bzw. exportiert wird immer genau die aktuelle Auswahl:

* **Übersicht** – alle Zimmer oder nur die angeklickte Kachel (frei, belegt, geplant, gesperrt, mit Mängeln,
  unbewohnbar), Status am gewählten Tag.
* **Karten / Liste** – die gesetzten Filter (Haus, Status, Schnellfilter, Suche, weitere Filter).

Je Zimmer: Status am Stichtag, Bewohner (oder „ohne Namen“), **belegt bis**, **frei ab**, **frei bis** und **freie Tage**.
„frei bis“ ist der letzte freie Tag vor der nächsten bekannten Belegung (Puffer nach Abreise berücksichtigt);
„offen“ heißt: keine Folgebelegung bekannt. Bei belegten Zimmern zeigt „frei ab“ den ersten freien Tag nach dem Auszug.
Die Excel-Datei (Ordner *Export*) ist sortier- und filterbar, freie Zimmer sind grün hinterlegt; der Druck öffnet
die Druckansicht im Browser (dort drucken oder als PDF speichern).

## Prognose in drei Bereichen – Dashboard ohne Scrollen (neu in 0.17)

Oben links wählt man den Bereich (die Leiste mit Präsentation und Export):

* **Dashboard** – nur das Wesentliche, passt ohne Scrollen auf einen Laptop-Bildschirm (geprüft 1440×900 und
  1366×768, auch in den Layouts Canvas und Showcase): Filterleiste, der Graph (er nimmt den verbleibenden Platz ein),
  fünf kompakte Kennzahlen und die drei wichtigsten Erkenntnisse als schmale Badges (ganzer Text beim Überfahren,
  „+N“ führt zu allen). Läuft eine Simulation, erscheint „Szenario aktiv“ als Sprung zum Szenario.
  „Aufbau abspielen“ und „Optionen“ stehen als Symbole rechts in der Filterleiste.
* **Szenarien & Simulation** – links der Graph mit der Schattenkurve, rechts das Management-Szenario (Pills, Stepper,
  Ausgang ↔ Szenario); bei Goslar darunter UWTler, Mieter und die Kontingent-Planung.
* **Details & Protokoll** – aufklappbare Abschnitte: *Monate im Detail* (offen), *Erkenntnisse – vollständig*,
  *Standortvergleich*, *So wurde gerechnet & Backtest*.

Die Präsentation (Taste P) bleibt wie bisher. Die Legende des Graphen bleibt einzeilig (blättert bei Platzmangel).

## Ansicht steuert den Personenkreis, eine Filterleiste (neu in 0.16)

* **„Belegung“ = reine Teilnehmer-Sicht, „Nach Status“ = inklusive UWTler und Mieter.** Die Ansicht am Graph
  bestimmt jetzt, wer gezählt wird – Kurve, Kennzahlen, Erkenntnisse, Reserve, Vorjahr, Tabelle, Standortvergleich und
  Exporte folgen ihr (bei Goslar und Gesamt; Bad Pyrmont und Weser-Ems haben keine UWTler und Mieter). Die bisherigen
  Schalter „UWTler / Mieter einbeziehen“ im Optionen-Menü entfallen. Die Goslar-Detail-Einheit zeigt UWTler, Mieter und
  Kontingente immer mit echten Zahlen.
* **Badge über dem Graph:** bei „Nach Status“ **leuchtet** „Ansicht: Inklusive UWTler und Mieter“ (Akzent-Rahmen,
  leichter Schein), bei „Belegung“ steht gedämpft „Ansicht: Reine Teilnehmer-Sicht“. Der Badge wechselt im selben
  Moment wie der Graph; die Kennzahlen ziehen ohne Flackern nach.
* **Eine Filterleiste direkt über dem Graph:** links die Standorte (Gesamt · Bad Pyrmont · Goslar · Weser-Ems),
  rechts gebündelt Netto/Brutto und der Zeitraum (12M · 24M · 36M). Oben bleiben nur Präsentation und Export.
  Standorte und Reiter stehen bündig links.

## Heute als Newsfeed, Briefing, Drawer, Tempo (neu in 0.15)

In allen neuen Layouts (Canvas, Showcase, Grid – jedes Theme); im Layout **Original** bleibt alles 1:1 wie bisher.

* **Heute als Newsfeed:** ein aufgeräumter, chronologischer Strom mit nur dem Wesentlichen – **Jetzt** (dringende
  Aufgaben mit 1-Klick-Lösung, Warnungen), **Heute** (Anreisen mit „ohne Zimmer“, Abreisen, eilige Reinigung) und
  **Morgen**. Alles andere steckt hinter „N weitere Aufgaben“ im Drawer. Oben drei Kennzahlen: Zimmer frei, Anreisen
  ohne Zimmer, dringende Aufgaben.
* **Briefing abspielen** (Wellen-Symbol oben im Kopf): liest in rund 30 Sekunden die drei wichtigsten Fakten vor –
  Anreisen (und wie viele ohne Zimmer), freie Zimmer, dringende Aufgaben – mit der Sprachausgabe von Windows/Edge.
  Es verlässt nichts den Rechner, es werden keine Namen vorgelesen. Die Mitschrift erscheint dabei unter dem Kopf,
  der aktuelle Satz ist hervorgehoben; ein zweiter Klick beendet.
* **Aufgaben-Drawer** rechts: Glas-Optik (stark weichgezeichnet, fast schwarz bzw. im hellen Modus fast weiß),
  flüssig scrollbar, Gruppenköpfe bleiben stehen, dringende Karten mit feiner roter Linie links, **„Später“ als
  Symbol** (Wecker) im Kartenkopf. Während der Drawer offen ist, tritt die Werkzeugleiste zurück.
* **Diagramme ohne Wartezeit:** Reiter (Trend · Reserve · Vorjahr) und Ansichten (Belegung · Nach Status · Standorte
  parallel) schalten **im Browser** um – alle Ansichten liegen fertig vor (gemessen 14–30 ms statt 0,3–2 s).
  Standort, Netto/Brutto und Zeitraum rechnen nur noch die Seite neu (nicht Zimmerplan und Aufgaben), die Prognose
  wird einmal je Datenstand gerechnet (680 → 46 ms, danach aus dem Zwischenspeicher) und die übrigen Standorte im
  Hintergrund vorbereitet; der Knopf schaltet sofort um (gemessen 0,2–0,3 s bis zum neuen Graph statt 1,2–1,9 s).
* **Aufgeräumte Kontrollen:** keine Checkboxen mehr über dem Graph. **Backtest**, **95 %-Band** und die Animation stehen im Menü **Optionen** (UWTler/Mieter seit 0.16 über die Ansicht); über dem Graph zeigt ein Status-Badge, was gerade
  einbezogen ist („Ansicht: Inklusive UWTler und Mieter“ bzw. „Reine Teilnehmer-Sicht“, dazu „Backtest an“).

## Geführter Aufbau, Standorte parallel (neu in 0.14)

* **Geführter Aufbau des Prognosegraphen** (beim Öffnen, beim Wechsel des Reiters bzw. der Ansicht und mit
  „Aufbau abspielen“ – nicht bei Filterwechseln; aus bei „Bewegung reduzieren“ im System oder unter *Optionen*):
  1. das **Ist** zeichnet sich von links auf,
  2. der **Stichtag-Marker** trennt Vergangenheit und Zukunft, der laufende Monat erscheint,
  3. die **Prognose** zieht sich weiter, danach **fächern sich die 80/95 %-Bänder** vom Prognosestrich aus auf,
  4. **Spotlight-Badges** markieren die wichtigsten Punkte der nächsten 12 Monate: Höchststand (mit Auslastung) und
     der erste Engpass – oder, wenn es keinen gibt, der Tiefpunkt.
  Alles mit Ease-out; die Achse bleibt dabei fest. Die Badges stehen auch ohne Animation im Graph.
* **Ansicht-Badge über dem Graph** folgt sofort den Schaltern: „Ansicht: Inklusive UWTler und Mieter“,
  „… Inklusive UWTler“, „… Inklusive Mieter“ oder „Ansicht: Reine Teilnehmer-Sicht“.
* **Standorte parallel** (nur bei *Gesamt*, Schalter „Ansicht“ am Graph): Auslastung in % von Bad Pyrmont, Goslar
  und Weser-Ems in einem Graph – Ist durchgezogen, Prognose gestrichelt, feste Standortfarben, Linien bei 70/85/100 %,
  Tooltip mit allen drei Standorten (Prozent und Plätze). Prozent macht unterschiedlich große Standorte vergleichbar.
* Feinschliff: Tooltips bleiben im Diagramm, Diagramme blenden beim Wechsel weich ein.

## UWTler und Mieter aus echten Daten (neu in 0.13)

* **Der Prognosegraph steht ganz oben.** Darunter folgen Kennzahlen, Erkenntnisse, Szenario und – bei Goslar – die
  Detail-Einheit „UWTler, Mieter und Kontingente“ (mit den Steppern), danach Standortvergleich, Tabelle, Methodik.
* **Schalter direkt über dem Graph:** `[✓] UWTler einbeziehen` und `[✓] Mieter einbeziehen`. Sie wirken auf alles:
  Kurve und Bänder, Kennzahlen (auch „Aktuelle Belegung“ und den Vorjahresvergleich), Reserve, Vorjahr, Tabelle,
  Standortvergleich, Exporte. Ist ein Schalter aus, wird die Gruppe herausgerechnet (Titel: „ohne UWTler“,
  Hinweis „reine Teilnehmer-Sicht“) – so lässt sich die reine Teilnehmer-Belegung mit der Gesamtbelegung vergleichen.
  Bei Bad Pyrmont und Weser-Ems sind die Schalter ausgegraut (dort gibt es keine UWTler und Mieter).
* **Woher die Zahlen kommen:**
  * UWTler: die gebuchten UWT-Blöcke (UWT-Listen) – sie waren schon in der Gesamtbelegung enthalten.
  * Mieter: die **Mietverträge** (Seite „Mieter“) und die Mieter laut **Zimmerplan**, je Person ein Platz von … bis.
    Stehen Mieter zusätzlich in den Belegungslisten, zählt je Tag die größere Zahl – nichts wird doppelt gezählt.
    Bisher fehlten Mieter in der Prognose, wenn es keine Mieten-Liste gab; mit eingeschaltetem Schalter sind sie jetzt
    enthalten. In der Zukunft zählen die Verträge bis zu ihrem Ende (Verlängerungen sind erst nach Eintrag sichtbar).
* **Keine künstlichen Limits mehr in der Tabelle:** Sie zeigt die echten gebuchten Plätze; das Kontingent steht nur
  als „Plan …“ im Spaltenkopf, Überschreitungen sind farbig markiert.

## Prognose für die Geschäftsführung (neu in 0.12)

* **Backtest direkt am Graph:** Schalter „Backtest an/aus“ neben den Reitern *Trend & Prognose · Kapazitätsreserve ·
  Vorjahresvergleich* (nicht mehr im Menü „Optionen“). Jetzt auch für **Gesamt** – als Summe der Standort-Backtests,
  so wie die Gesamtprognose die Summe der Standortprognosen ist.
* **Management-Szenario** statt Schieberegler: Schnell-Pills *Ausgangslage*, *+10 % Auslastung*, *−10 % Auslastung*,
  *Kapazitätskürzung Sanierung* (zieht die Betten der Zimmer ab, die ein offener Mangel derzeit **unbewohnbar** macht –
  Gebäudeplan Goslar; ohne solche Zimmer ist die Pill ausgegraut) und Plus/Minus-Stepper (Kapazität ±1/±10,
  Auslastung ±1/±5 %, bis ± 25 %). Im Graph bleibt die echte Prognose stehen; das Szenario läuft als **orange
  gepunktete Schattenkurve** mit (ggf. mit Schatten-Kapazitätslinie), im Tooltip als „Szenario – Simulation“.
* **Ansicht „Nach Status“** (Schalter neben dem Backtest, im Modus Trend): gestapelte Fläche **UWTler** (Deep Blue) ·
  **Mieter** (Slate) · Teilnehmende & Sonstige. UWT und Mieter stammen aus den Listen (Ist bzw. bereits gebucht), der
  Rest bis zur Gesamtbelegung ist Ist bzw. Prognose – die Unsicherheit liegt also allein bei den übrigen.
* **Goslar · UWTler und Mieter** (seit 0.13 als Detail unter dem Graph, sobald *Goslar* gewählt ist): Balken der
  Kapazität heute (UWT · Mieter · übrige · frei) mit Zahlen und Anteilen, Aussagen zu fest gebundenen Plätzen und
  Kapazitätsrisiko. Dazu **Kontingente** – eine geplante prozentuale Aufteilung der Kapazität (UWT %, Mieter %, Rest
  für Teilnehmende & Sonstige) mit Steppern. Je Monat wird geprüft, ob die gebuchten UWT-/Mieterplätze und die
  Prognose der übrigen in ihr Kontingent passen (orange ≥ 90 %, rot überschritten). Ohne eigene Eingabe gilt ein
  Vorschlag aus den Daten (höchster gebuchter Anteil der nächsten 12 Monate). Die Kontingentgrenzen erscheinen auch
  im Status-Graph. Kontingente sind eine Planungsannahme, gespeichert in `modern_ui.json` – Kapazität und Belegungsdaten
  bleiben unverändert. In der Präsentation erscheint eine Kurzfassung.

## Prognose als Executive-Ansicht (neu in 0.11, ersetzt die Prognose-Ansicht aus 0.10)

*Auswertung → Prognose* ist jetzt von oben nach unten nach Wichtigkeit aufgebaut:

1. **Fünf KPI-Karten** – jede mit Wert, Einheit, Bezugszeitraum, Vergleich und Ampel (Mauszeiger: Erklärung):
   *Aktuelle Belegung* (Stichtag, Vergleich: gleicher Wochentag vor 52 Wochen), *Prognose Belegung* (nächster voller
   Monat, 80 %-Band, Vergleich: Ist desselben Monats im Vorjahr), *Freie Reserve* (Kapazität − erwartet, dazu der
   ungünstige Fall und der knappste Monat), *Kapazitätsrisiko* (Monate, deren obere 80 %-Grenze „kritisch“ erreicht),
   *Prognosegüte* (Ø-Fehler im Backtest, Trefferquote des 80 %-Bands).
2. **Erkenntnisse** – automatisch aus den Daten, jede Zeile markiert als **Fakt** (gemessen), **Prognose** (Modell),
   **Einschätzung** (Ampel-Regel) oder **Hinweis**. Es wird nichts erfunden: fehlt ein Vorjahreswert, entfällt die Aussage.
3. **Prognosegraph** mit drei Modi für drei Fragen:
   * *Trend & Prognose* – „Wohin entwickelt sich die Belegung?“ Ist durchgezogen, laufender Monat als hohler Punkt
     (unvollständig), Prognose gestrichelt, 80/95 %-Band dezent, Kapazität rot gestrichelt, Übergang „Prognose →“.
     Die Achse bleibt fest, damit nichts springt.
   * *Kapazitätsreserve* – „Wie viel Luft bleibt?“ Balken = Kapazität − erwartet (grün / orange knapp / rot kritisch;
     Ist-Monate blass), Linie = ungünstiger Fall (Kapazität − obere 80 %). Negative Werte liegen sichtbar unter der
     Nulllinie „Kapazitätsgrenze“.
   * *Vorjahresvergleich* – „Wie steht es gegenüber dem Vorjahr?“ 12 Kalendermonate (6 zurück, 6 voraus) gegen dieselben
     Monate ein und zwei Jahre früher (Ist); Abweichung im Tooltip; fehlende Monate bleiben Lücken.
   Der Graph baut sich **nur beim ersten Öffnen** auf (nicht bei jedem Filterwechsel), *Aufbau abspielen* wiederholt das
   bewusst; unter *Optionen* abschaltbar. Ist im System „Bewegung reduzieren“ eingestellt, gibt es keine Animation.
4. **Szenario (Simulation)** – seit 0.12 als Management-Szenario (siehe oben): Pills und Stepper, Auslastung ± 25 %. Daneben **Ausgang gegen Szenario**
   (Kapazität, Höchststand, kleinste Reserve, Risikomonate). Ein aktives Szenario ist orange schraffiert und mit
   „SIMULATION – keine echten Daten“ markiert, ebenso Graphtitel, KPIs und Tabelle. Es wird nichts gespeichert,
   die echten Daten bleiben unberührt. Weitere Stellschrauben (z. B. Verweildauer) gibt es bewusst nicht – dafür fehlt
   ein belastbares Modell.
5. **Standortvergleich** – Auslastung heute und Spitze der nächsten 12 Monate je Standort in festen Standortfarben
   (wie im Hauptprogramm), Tabelle mit Reserve und Ø-Fehler; Klick auf einen Standort zeigt ihn im Graph.
6. **Monate im Detail** – *Kompakt* (Monat, Erwartet, 80 %-Band, Reserve, Einschätzung) oder *Alle Spalten*
   (+ 95 %-Band, Gebucht, Reserve ungünstig). Die Spaltenköpfe erklären sich beim Überfahren.
7. *So wurde gerechnet* und *Backtest* wie bisher.

**Begriffe:** *Gebucht* (im Hauptprogramm „gesichert“) ist der heute schon bekannte Bestand: Teilnehmende mit geplantem
Ende + Verträge; die Prognose fällt nie darunter. Im laufenden Monat gilt *Gebucht* nur für die restlichen Tage
(markiert mit *), *Erwartet* für den ganzen Monat. *Reserve* = Kapazität − erwartet; *Reserve ungünstig* =
Kapazität − obere 80 %-Grenze.

**Präsentation** (Knopf oben rechts oder Taste **P**): Navigation, Leisten und Werkzeugleiste verschwinden; vier große
KPIs, der Graph groß, Datenstand und Netto/Brutto im Kopf, Standort umschaltbar, Standortvergleich zuschaltbar,
Vollbild. Im Trend-Modus **schrittweiser Aufbau** mit ← / →: 1 Ist · 2 Prognose · 3 Unsicherheit · 4 Kapazität.
**Esc** beendet.

**Export** (oben rechts): *Diagramm als PNG* (hochauflösend, mit Titel, Zeitraum und Stand), *Executive Summary* als
Druckansicht / PDF (KPIs, Erkenntnisse, Monate, Standorte), *Prognosedaten* als Excel oder CSV – jeweils mit dem
gewählten Standort, Netto/Brutto, Zeitraum und Szenario.

**Zimmer-Übersicht:** Die Legende ist entfallen – die Kacheln oben tragen dieselben Symbole und Farben wie die Zimmer
und zählen: frei (Zimmer mit mindestens einem freien Bett; Doppelzimmer mit nur einem freien Bett sind grün umrandet
und werden in der Kachel genannt, wenn es welche gibt), belegt, geplant, gesperrt, mit Mängeln und neu **unbewohnbar**
– jede Kachel filtert per Klick.

## Darstellung: Layout × Theme (neu in 0.9)

**Werkzeugleiste unten rechts** (blendet sich nach kurzer Zeit auf einen Griff zurück; Griff anklicken = angeheftet):
Layout · Theme · Hell/Dunkel · Dichte · Suchen/Prompt · Vollbild · Notiz · **Original-Zustand** (roter Knopf, 1 Klick).
Dieselbe Wahl unter *Einstellungen → Allgemein → Darstellung*. Wirkt sofort ohne Neuladen und bleibt gespeichert
(`modern_ui.json` im Datenordner – auch die Notiz).

**Ebene 1 – Layout (Aufbau)**

| Layout | Aufbau |
|---|---|
| **Original-Zustand** | bisheriges Design und Layout, unverändert (Standard) |
| **Classic Enterprise Grid** | Seitenleiste, einklappbar auf Symbole mit Tooltips (Strg+B), volle Datendichte |
| **AI-Canvas & Prompt** | zentrale Eingabe oben (Strg+K oder /, Esc leert): versteht z. B. „freie Zimmer Haus 2“, „ohne Zimmer“, „neu“, „EMR nächste Woche“, „Mängel unbewohnbar“, „Abreisen diese Woche“, Namen, Zimmernummern – Antworten erscheinen live als Karten (Kennzahlen, Personen, Zimmer, Abreisen); Klick öffnet Zimmerkarte/Zuteilen, „Alle als Liste“ übernimmt die Filter |
| **Showcase** | schwebendes Dock oben (alle Seiten, „Verwalten ▾“), große Titel, Kennzahl-Kacheln, Karten mit Glas, viel Weißraum |

**Ebene 2 – Theme (nur Farben/Schrift), in jedem Layout:** Original · inn-tegrativ (#183861) · Linear Monochrome ·
Executive Obsidian (Bronze/Champagner) · Soft Nordic (Slate/Sand) – jeweils **hell und dunkel** (Original-Farben nur
dunkel). Dazu **Dichte** normal/kompakt. Dialoge mit Milchglas-Hintergrund, Menüs als Glas-Popover, Tabellen mit
festem Kopf, gedeckte Status-Badges.

Technik: Ohne Klassen am `<body>` gilt ausschließlich das bisherige CSS; alles Neue hängt an `body.pro` (+ `lay-…`,
`th-…`, `mod-…`, `dichte-…`). Ein Test prüft das für jede Regel; der Bildvergleich aller 29 Ansichten zeigt den
Original-Zustand pixelgleich zu 0.7 – bis auf die Werkzeugleiste, die Versionsnummer, die Zahlen in der Zimmer-Legende
und den Block „Darstellung“. Aus 0.8 übernommen: „Corporate“ → inn-tegrativ, „Bento“ → Obsidian, „Editorial“ → Nordic,
„Navigation oben“ → Showcase.

**Neu in 0.7:** Zimmer-*Karten* mit allen Details, Person direkt im Zimmer hinzufügen, Filter „neu (7 Tage)“ und
die restlichen Funktionen des bisherigen Programms (fett in der Tabelle oben).
*Neu* heißt: zum ersten Mal in den Listen. Das Hauptprogramm speichert dafür kein Datum – die neue Oberfläche merkt
es sich ab jetzt selbst (`modern_ui_neu.json` im Datenordner). Beim allerersten Start gelten Personen aus Listen als
neu, die in den letzten 7 Tagen importiert wurden.

### Gegenüber dem bisherigen Programm

* PDFs (Mietunterlagen, Nebenabrede) erstellt hier Microsoft Edge im Hintergrund; ohne Edge wird der Mietvertrag als
  HTML gespeichert und zum Drucken geöffnet. Ablage: zuletzt genutzter Export-Ordner bzw. `Mietunterlagen` im Datenordner.
* Drucken öffnet eine Druckansicht im Browser (drucken oder als PDF speichern).
* Statistik-Listen (Mieten/Anreisen) werden mit automatischer Spaltenzuordnung gelesen; passt sie nicht, bitte
  einmal im Hauptprogramm mit Spaltenwahl importieren – danach merkt sich das Programm die Zuordnung.
* „Neu vorschlagen (eigene Änderungen verwerfen)“ entfällt: Hier wird jede Zuteilung sofort gespeichert – zurück
  geht es mit „Rückgängig“ bzw. Strg+Z.
* Nicht übernommen (gehört zum Fenster des Hauptprogramms): Tabs/neues Fenster, Start mit Windows im Infobereich,
  Name des Dashboards.
* Darstellung (Designs, hell/dunkel) gibt es hier nicht – die neue Oberfläche ist bewusst ein ruhiges dunkles Design.

## Aufbau

| Datei | Inhalt |
|---|---|
| `app.py` | Start (Fenster bzw. Edge), Protokoll `modern_ui.log` |
| `modern/oberflaeche.py` | Rahmen (Seitenleiste, Kopf, Panel rechts, Hinweis mit Rückgängig, Tasten) und Zuteilen |
| `modern/register.py` | Gliederung: Seiten, Reihenfolge, Gruppen |
| `modern/seite_*.py`, `modern/seiten.py` | die Seiten |
| `modern/*_kern.py`, `modern/kern.py` | Daten und Änderungen über das Hauptprogramm, ohne Oberfläche – testbar |
| `modern/seite_prognose.py`, `modern/analytik_kern.py` | Prognose als Executive-Ansicht: Darstellung bzw. KPIs, Erkenntnisse, Vergleiche (ohne Oberfläche, testbar) |
| `modern/stil.py` | Farben und Stil, alle Farbwerte nur hier |
| `tests/` | Tests mit erfundenen Namen: `python -m pytest modern_ui/tests` |

## Rückgängig machen / entfernen

Den Ordner `modern_ui` löschen genügt – das bisherige Programm und seine Daten bleiben. Sicherungen: vor 0.1.0
`backup/v6.28.0`, vor 0.2.0 `backup/modern-0.1.0`, vor 0.3.0 `backup/modern-0.2.0`, vor 0.4.0 `backup/modern-0.3.0`, vor 0.5.0 `backup/modern-0.4.0`, vor 0.6.0 `backup/modern-0.5.0`, vor 0.7.0 `backup/modern-0.6.0`, vor 0.8.0 `backup/modern-0.7.0`, vor 0.9.0 `backup/modern-0.8.0`, vor 0.10.0 `backup/modern-0.9.0`, vor 0.11.0 `backup/modern-0.10.0`, vor 0.12.0 `backup/modern-0.11.0`, vor 0.13.0 `backup/modern-0.12.0`, vor 0.14.0 `backup/modern-0.13.0`, vor 0.15.0 `backup/modern-0.14.0`, vor 0.16.0 `backup/modern-0.15.0`, vor 0.17.0 `backup/modern-0.16.0`, vor 0.18.0 `backup/modern-0.17.0`, vor 0.19.0 `backup/modern-0.18.0`, vor 0.20.0 `backup/modern-0.19.0`, vor 0.21.0 `backup/modern-0.20.0`, vor 0.22.0 `backup/modern-0.21.0`, vor 0.23.0 `backup/modern-0.22.0`, vor 0.24.0 `backup/modern-0.23.0`, vor 0.25.0 `backup/modern-0.24.0`, vor 0.26.0 `backup/modern-0.25.0`, vor 0.27.0 `backup/modern-0.26.0`, vor 0.28.0 `backup/modern-0.27.0`, vor 0.29.0 `backup/modern-0.28.0`, vor 0.30.0 `backup/modern-0.29.0`, vor 0.31.0 `backup/modern-0.30.0`, vor 0.32.0 `backup/modern-0.31.0`, vor 0.33.0 `backup/modern-0.32.0`, vor 0.33.1 `backup/modern-0.33.0`, vor 0.33.2 `backup/modern-0.33.1`, vor 0.34.0 `backup/modern-0.33.2`, vor 0.35.0 `backup/modern-0.34.0`, vor 0.36.0 `backup/modern-0.35.0`, vor 0.37.0 `backup/modern-0.36.0`, vor 0.37.1 `backup/modern-0.37.0`, vor 0.38.0 `backup/modern-0.37.1`, vor 0.38.1 `backup/modern-0.38.0`, vor 0.39.0 `backup/modern-0.38.1`, vor 0.40.0 `backup/modern-0.39.0`, vor 0.40.1 `backup/modern-0.40.0`, vor 0.41.0 `backup/modern-0.40.1`, vor 0.42.0 `backup/modern-0.41.0`, vor 0.43.0 `backup/modern-0.42.0`, vor 0.44.0 `backup/modern-0.43.0`, vor 0.44.1 `backup/modern-0.44.0`, vor 0.45.0 `backup/modern-0.44.1`, vor 0.46.0 `backup/modern-0.45.0`, vor 0.47.0 `backup/modern-0.46.0`, vor 0.48.0 `backup/modern-0.47.0`, vor 0.49.0 `backup/modern-0.48.0`, vor 0.50.0 `backup/modern-0.49.0`, vor 0.51.0 `backup/modern-0.50.0`, vor 0.52.0 `backup/modern-0.51.0`, vor 0.53.0 `backup/modern-0.52.0`, vor 0.54.0 `backup/modern-0.53.0`, vor 0.55.0 `backup/modern-0.54.0`, vor 0.56.0 `backup/modern-0.55.0`, vor 0.57.0 `backup/modern-0.56.0`, vor 0.58.0 `backup/modern-0.57.0`, vor 0.59.0 `backup/modern-0.58.0`, vor 0.60.0 `backup/modern-0.59.0`, vor 0.61.0 `backup/modern-0.60.0`, vor 0.62.0 `backup/modern-0.61.0`, vor 0.63.0 `backup/modern-0.62.0`, vor 0.64.0 `backup/modern-0.63.0`, vor 0.65.0 `backup/modern-0.64.0`, vor 0.66.0 `backup/modern-0.65.0`, vor 0.67.0 `backup/modern-0.66.0`, vor 0.68.0 `backup/modern-0.67.0`, vor 0.69.0 `backup/modern-0.68.0`, vor 0.70.0 `backup/modern-0.69.0`, vor 0.71.0 `backup/modern-0.70.0`, vor 0.72.0 `backup/modern-0.71.0`, vor 0.73.0 `backup/modern-0.72.0`, vor 0.74.0 `backup/modern-0.73.0`, vor 0.75.0 `backup/modern-0.74.0`, vor 0.76.0 `backup/modern-0.75.0`, vor 0.77.0 `backup/modern-0.76.0`, vor 0.78.0 `backup/modern-0.77.0`, vor 0.79.0 `backup/modern-0.78.0`, vor 0.80.0 `backup/modern-0.79.0`, vor 0.81.0 `backup/modern-0.80.0`, vor 0.82.0 `backup/modern-0.81.0`, vor 0.83.0 `backup/modern-0.82.0`, vor 0.84.0 `backup/modern-0.83.0`, vor 0.85.0 `backup/modern-0.84.0`, vor 0.86.0 `backup/modern-0.85.0`, vor 0.87.0 `backup/modern-0.86.0`, vor 0.88.0 `backup/modern-0.87.0`, vor 0.89.0 `backup/modern-0.88.0`, vor 0.90.0 `backup/modern-0.89.0`, vor 0.91.0 `backup/modern-0.90.0`, vor 0.92.0 `backup/modern-0.91.0`, vor 0.93.0 `backup/modern-0.92.0`, vor 0.94.0 `backup/modern-0.93.0`, vor 0.95.0 `backup/modern-0.94.0`, vor 0.96.0 `backup/modern-0.95.0`, vor 0.97.0 `backup/modern-0.96.0`, vor 0.98.0 `backup/modern-0.97.0`, vor 0.99.0 `backup/modern-0.98.0`, vor 1.0.0 `backup/modern-0.99.0`, vor 1.01.0 `backup/modern-1.0.0`, vor 1.02.0 `backup/modern-1.01.0`, vor 1.03.0 `backup/modern-1.02.0`, vor 1.04.0 `backup/modern-1.03.0`, vor 1.05.0 `backup/modern-1.04.0`, vor 1.06.0 `backup/modern-1.05.0`, vor 1.07.0 `backup/modern-1.06.0`, vor 1.08.0 `backup/modern-1.07.0`, vor 1.09.0 `backup/modern-1.08.0`, vor 1.10.0 `backup/modern-1.09.0`, vor 1.11.0 `backup/modern-1.10.0`, vor 1.12.0 `backup/modern-1.11.0`, vor 1.13.0 `backup/modern-1.12.0`, vor 1.14.0 `backup/modern-1.13.0`, vor 1.16.0 `backup/modern-1.14.0`, vor 1.18.0 `backup/modern-1.16.0`, vor 1.19.0 `backup/modern-1.18.0`, vor 1.20.0 `backup/modern-1.19.0`, vor 1.20.1 `backup/modern-1.20.0`, vor 1.21.0 `backup/modern-1.20.1`, vor 1.21.1 `backup/modern-1.21.0`, vor 1.22.0 `backup/modern-1.21.1`, vor 1.23.0 `backup/modern-1.22.0`, vor 1.24.0 `backup/modern-1.23.0`, vor 1.25.0 `backup/modern-1.24.0`, vor 1.26.0 `backup/modern-1.25.0`, vor 1.27.0 `backup/modern-1.26.0`, vor 1.28.0 `backup/modern-1.27.0`, vor 1.29.0 `backup/modern-1.28.0`, vor 1.29.1 `backup/modern-1.29.0`, vor 1.30.0 `backup/modern-1.29.1`, vor 1.31.0 `backup/modern-1.30.0`, vor 1.32.0 `backup/modern-1.31.0`, vor 1.33.0 `backup/modern-1.32.0`, vor 1.34.0 `backup/modern-1.33.0`, vor 1.35.0 `backup/modern-1.34.0`, vor 1.36.0 `backup/modern-1.35.0`, vor 1.37.0 `backup/modern-1.36.0`, vor 1.38.0 `backup/modern-1.37.0`, vor 1.38.1 `backup/modern-1.38.0`, vor 1.39 `backup/modern-1.38.1`, vor 1.40 `backup/modern-1.39`, vor 1.41 `backup/modern-1.40`, vor 1.42 `backup/modern-1.41`, vor 1.43 `backup/modern-1.42`, vor 1.44 `backup/modern-1.43`, vor 1.45 `backup/modern-1.44`, vor 1.46 `backup/modern-1.45`, vor 1.47 `backup/modern-1.46`, vor 1.48 `backup/modern-1.47`, vor 1.49 `backup/modern-1.48`, vor 1.50 `backup/modern-1.49`, vor 1.51 `backup/modern-1.50`, vor 1.51.1 `backup/modern-1.51`, vor 1.52 `backup/modern-1.51.1`, vor 1.53 `backup/modern-1.52`, vor 1.54 `backup/modern-1.53`, vor 1.55 `backup/modern-1.54`, vor 1.56 `backup/modern-1.55`, vor 1.57 `backup/modern-1.56`, vor 1.58 `backup/modern-1.57`, vor 1.59 `backup/modern-1.58`, vor 1.60 `backup/modern-1.59`, vor 1.61 `backup/modern-1.60`, vor 1.62 `backup/modern-1.61`, vor 1.63 `backup/modern-1.62`, vor 1.64 `backup/modern-1.63`, vor 1.65 `backup/modern-1.64`, vor 1.66 `backup/modern-1.65`, vor 1.67 `backup/modern-1.66`, vor 1.68 `backup/modern-1.67`, vor 1.69 `backup/modern-1.68`, vor 1.70 `backup/modern-1.69`, vor 1.71 `backup/modern-1.70`, vor 1.72 `backup/modern-1.71`, vor 1.73 `backup/modern-1.72`, vor 1.74 `backup/modern-1.73`, vor 1.75 `backup/modern-1.74`, vor 1.76 `backup/modern-1.75`, vor 1.77 `backup/modern-1.76`, vor 1.78 `backup/modern-1.77`, vor 1.79 `backup/modern-1.78`, vor 1.80 `backup/modern-1.79`, vor 1.81 `backup/modern-1.80`, vor 1.82 `backup/modern-1.81`, vor 1.83 `backup/modern-1.82`, vor 1.84 `backup/modern-1.83`, vor 1.85 `backup/modern-1.84`, vor 1.86 `backup/modern-1.85`, vor 1.87 `backup/modern-1.86`, vor 1.88 `backup/modern-1.87`, vor 1.89 `backup/modern-1.88`, vor 1.90 `backup/modern-1.89`, vor 1.91 `backup/modern-1.90`, vor 1.92 `backup/modern-1.91`, vor 1.93 `backup/modern-1.92`, vor 1.94 `backup/modern-1.93`, vor 1.95 `backup/modern-1.94`, vor 1.96 `backup/modern-1.95`, vor 1.97 `backup/modern-1.96`, vor 1.98 `backup/modern-1.97`, vor 1.99 `backup/modern-1.98`, vor 2.0 `backup/modern-1.99`, vor 2.1 `backup/modern-2.0`, vor 2.2 `backup/modern-2.1`, vor 2.3 `backup/modern-2.2`, vor 2.4 `backup/modern-2.3`, vor 2.5 `backup/modern-2.4`, vor 2.6 `backup/modern-2.5`, vor 2.7 `backup/modern-2.6`, vor 2.8 `backup/modern-2.7`, vor 2.9 `backup/modern-2.8`, vor 3.0 `backup/modern-2.9`, vor 3.1 `backup/modern-3.0`, vor 3.2 `backup/modern-3.1`, vor 3.3 `backup/modern-3.2`, vor 3.4 `backup/modern-3.3`, vor 3.5 `backup/modern-3.4`, vor 3.6 `backup/modern-3.5`, vor 3.7 `backup/modern-3.6`, vor 3.8 `backup/modern-3.7`, vor 3.9 `backup/modern-3.8`, vor 4.0 `backup/modern-3.9`, vor 4.1 `backup/modern-4.0`, vor 4.2 `backup/modern-4.1`, vor 4.3 `backup/modern-4.2`, vor 4.4 `backup/modern-4.3`, vor 4.5 `backup/modern-4.4`, vor 4.6 `backup/modern-4.5`, vor 4.7 `backup/modern-4.6`, vor 4.8 `backup/modern-4.7`, vor 4.9 `backup/modern-4.8`, vor 4.10 `backup/modern-4.9`, vor 4.11 `backup/modern-4.10`, vor 4.12 `backup/modern-4.11`, vor 4.13 `backup/modern-4.12`, vor 4.14 `backup/modern-4.13`, vor 4.15 `backup/modern-4.14`, vor 4.16 `backup/modern-4.15`, vor 4.17 `backup/modern-4.16`, vor 4.18 `backup/modern-4.17`, vor 4.19 `backup/modern-4.18`, vor 4.20 `backup/modern-4.19`, vor 4.21 `backup/modern-4.20`, vor 4.22 `backup/modern-4.21`, vor 4.22.1 `backup/modern-4.22`, vor 4.23 `backup/modern-4.22.1`, vor 4.24 `backup/modern-4.23`, vor 4.25 `backup/modern-4.24`, vor 4.25.1 `backup/modern-4.25`, vor 4.26 `backup/modern-4.25.1`, vor 4.26.1 `backup/modern-4.26`, vor 4.26.2 `backup/modern-4.26.1`, vor 4.26.3 `backup/modern-4.26.2`, vor 4.27 `backup/modern-4.26.3`, vor 4.28 `backup/modern-4.27`, vor 4.28.1 `backup/modern-4.28`, vor 4.29 `backup/modern-4.28.1`, vor 4.30 `backup/modern-4.29`, vor 5.0 `backup/modern-4.30`, vor 5.1 `backup/modern-5.0`, vor 5.2 `backup/modern-5.1` (jeweils auch als Zip in `Sicherung`).
