# Tests der neuen Oberfläche – nach Themen

Dateinamen: `test_<thema>_v<version>_<inhalt>.py` – das Thema gruppiert, die Version zeigt, mit welcher Lieferung
der Test kam (bis 1.28 hießen die Dateien nur `test_v<version>.py`). Alle Tests nutzen nur erfundene Daten.

```bash
cd modern_ui
PYTHONPATH=.. python3 -m pytest -q tests                      # alle
PYTHONPATH=.. python3 -m pytest -q tests/test_netz_*.py         # ein Thema
```

## assistenz – Assistenz, Mails, Outlook, Tagesbriefing, Heute

- `test_assistenz_v015_heute_tempo.py` – 0.15: Heute als Newsfeed mit Briefing, schnellere Prognose (gleiche Werte, Zwischenspeicher) – erfundene Daten.
- `test_assistenz_v024_briefing.py` – 0.24: Tagesbriefing per Outlook-Termin oder E-Mail – ohne Personennamen. Erfundene Daten.
- `test_assistenz_v091_seitenleiste_mail.py` – 0.91 – Seitenleiste im Windows-Look (Menüband wählbar), Heute als eine Seite, „Diese Mail übernehmen“,
- `test_assistenz_v102_postfach.py` – 1.02 – Postfach auf „Aufgaben“ mit Öffnen in Outlook, Standorte im Menüband in einer Reihe. Nur erfundene Daten.
- `test_assistenz_v104_mail_erkennung.py` – 1.04 – Mail-Erkennung nachgeschärft, Outlook-Erkennung robuster, Maßnahmen-Auswahl im Menüband.
- `test_assistenz_v109_gaestehaus.py` – 1.09 – mehrere Gästehaus-Vormerkungen in einer Mail. Nur erfundene Namen, Orte und Anschriften.
- `test_assistenz_v136_nachrichten.py` – 1.36 – Nachrichten im Programm, Mail an FM, „Was ist zu tun?“
- `test_assistenz_v141_kurzmeldung.py` – 1.41 – Kurzmeldungen der Pforte (Schlüssel, Anreise heute), KI-Einschätzung, Kennzahlen → Belegung
- `test_assistenz_v143_chat.py` – 1.43 – Chat im Programm: Kanäle, gelesen je Person, Hinweis bei Neuem
- `test_maengel_v144_pa_mail.py` – 1.44 – QR-Mail aus der Mail-Benachrichtigung (Auswahl-Liste, UTC-Zeit)
- `test_maengel_v144_onedrive_ordner.py` – 1.44/1.45 – QR-Meldungen aus einem OneDrive-Ordner (Textdatei je Antwort, ohne Kennzeile, Platzhalter)
- `test_maengel_v146_fm_archiv.py` – 1.46 – QR-Meldungen an FM weiterleiten (Vorlage, Vermerk) und archivieren
- `test_start_v147_alte_version.py` – 1.47 – Start erkennt und beendet eine ältere Version im Hintergrund
- `test_postfach_v147_zimmer_fm_absender.py` – 1.47 – Postfach nur mit Zimmerbezug; FM-Mail aus dem gemeinsamen Postfach
- `test_mieter_v148_vertrag_gilt.py` – 1.48 – Mietvertrag gilt vor dem Gebäudeplan; Verlängern-Optionen, automatische Verlängerung
- `test_gaeste_v149_doppelzimmer.py` – 1.49 – Gäste & Mieter: Gast im Doppelzimmer, allein oder mit Begleitperson
- `test_gaeste_v150_bearbeiten_symbol.py` – 1.50 – Gast bearbeiten/entfernen, Programmsymbol aus dem Logo, Ersteller sichtbar
- `test_hausordnung_v151.py` – 1.51/1.52 – Hausordnung per QR bestätigen (je Aufenthalt) bzw. als Aushang mit QR-Code
- `test_zimmer_v153_emr_sperre.py` – 1.53 – EMR-Reservierung ist keine Sperre, echte Sperren bleiben (rot)
- `test_postfach_v154_filter_antworten.py` – 1.54 – Filter mit Zimmer-/Namenskontext, Absender-Regeln, Antworten/Weiterleiten
- `test_fm_v155_mangel_auftrag.py` – 1.55 – FM-Auftrag zu einem Mangel (alle Angaben, keine Bewohnernamen), Sammelmail, abgesicherter Klick
- `test_belegungsplan_v156_frei.py` – 1.56 – Heatmap „Frei“ (Stufen, frei ab, Mindestdauer, Sortieren/Filtern), Datum wählen, Legende
- `test_postfach_v157_erkennen_antwort.py` – 1.57 – Bereitstellung als Anmeldung, Zeitraum mit Wörtern, Antwort mit Zimmer, Mailfenster
- `test_prognose_v158_laiendiagramm.py` – 1.58 – feste Diagrammfarben, 95 % optional, ≤ 5 Beschriftungen, Achse, Fenster, Nahtstelle, alle Bewohner
- `test_massnahmen_v158_schnellzugang.py` – 1.58 – Maßnahme in Strg+K, Schnellzugang, Suche und Linie in der Teilnehmer-Prognose
- `test_szenarien_v159.py` – 1.59 – zusätzliche Belegung je Monat, Szenario-Vergleich, wirtschaftliche Lage, Versandprotokoll
- `test_fm_ticket_v160.py` – 1.60 – Ticketnummern je Jahr, Betreff/Text, Suche, Status, Anlegen/Zurücknehmen
- `test_ki_erkennung_v161.py` – 1.61 – KI-Mail-Erkennung: aus als Standard, nur lokal, Prüfen/Zusammenführen, Prompt, Beispiele
- `test_audit_v161.py` – 1.61 – Zimmerbefehl je Standort, Häuser aus Gebäudeplan, Gäste-Filter, Druck überall, Admin-Prüfung
- `test_navigation_v161_schritte.py` – 1.62 – Prognose höchstens zwei Kontextkarten, „Mehr“ nach Häufigkeit, Reinigung an einer Stelle
- `test_export_ziel_v163.py` – 1.63 – Exporte: belegt → freier Name, gesperrt → persönlicher Ordner, klare Meldung
- `test_termin_zimmer_v163.py` – 1.63 – Zimmer zu An-/Abreise-Terminen (Tooltip, Kurztext, EMR, ohne Zimmer)
- `test_haus_v163.py` – 1.63 – Abwesenheiten, Schlüssel, Aktuell im Haus, Notfallliste mit Abwesenden, Kündigung
- `test_grafik_v164.py` – 1.64 – farbige Symbole/Piktogramme, neue Motive, Bereichsfarben/Signal, ruhige Sperre, Chat neben Panel, keine Farb-Altlasten
- `test_abreise_v165.py` – 1.65 – Abreisen laut Anreiseliste ergänzt (EMR), keine Doppelten, ohne Zimmer (1.66: Kachelgruppe; 1.67: Abreise laut Anreiseliste vor Plan)
- `test_grafik_v166.py` – 1.66 – eigene Symbole aller Reiter (groß/klein, eindeutige Verlaufs-IDs), Gruppenfarben im CSS
- `test_gleiche_person_v167.py` – 1.67/1.70 (75 % je Namensteil) – Gebäudeplan ↔ Anreiseliste (Namen, Zeitraum, Ja/Nein, Wirkung im Planstand), Ausweichordner Mietunterlagen, Mietverträge ohne Admin-Prüfung
- `test_vorlagen_mieter_v168.py` – 1.68 – Vertragsvorlagen: Suchreihenfolge, nur Vertragstext Pflicht, Muster ohne offene Platzhalter, Ersetzen mit Kopie, falsche Dateien abgelehnt
- `test_mietvertrag_v169.py` – 1.69/1.71 (Jahr des Mietbeginns) – Nummer automatisch (auch gegen Eingabe) unter Sperre, Name/Anschrift-Platzhalter, nur ausgewählte Vordrucke, Standardauswahl
- `test_akte_leistung_v172.py` – 1.72 – Mieter-Akte (Ablegen, Namen, Papierkorb, gesperrte Dateitypen, Kopie ohne Doppelte), Ladezeiten-Bericht, Pivot-Zwischenspeicher, „Gleiche Person?“ einmal je Stand
- `test_reinigung_suche_v173.py` – 1.73 – überholte Reinigungszeilen weg, Abhaken mit geladenem Stand, Suche ohne doppelte Person
- `test_halten_checkliste_v174.py` – 1.74 – Lücke gehalten (Name/Reihenfolge, zu lang, Anschluss, aus, Doppelzimmer), keine Abreise am Lückenende, Checkliste (Punkte, Haken, eigene, Cockpit nach 14 Tagen)
- `test_qr_telefon_v174.py` – 1.74 – Pforten-Nummer: speichern/prüfen, auf Etiketten, Zimmer- und Flur-Aushang
- `test_v175_rechte_kontingent_feiertage.py` – 1.75 – Rechte (Vorlagen, Zuordnung der Aktionen, Seiten), Kontingent (blockiert freie Betten, füllt sich selbst, Speichern), Kurs-Abwesenheit, Feiertage (Ostern, Länder, Schließzeit), Ampel, Startansicht, Berechnung im Menüband, Symbole
- `test_berechnung_laien_v176.py` – 1.76 – jeder Rechenschritt mit Überschrift und Erklärung in Alltagssprache (ohne Fachbegriffe), Ergebnis mit „8 von 10 Fällen“, Formeln gesetzt (Hochzahlen, Rechenzeichen, Minus)
- `test_briefing_eckdaten_v177.py` – 1.77 – Eckdaten der Anreisen (je Maßnahme, offen, vorbereiten), Reinigungsliste, Blatt und Anhang (PDF bzw. HTML ohne Edge), Briefing mit Anhang und abschaltbar
- `test_zimmer_aushang_v180.py` – 1.80 – Zimmer-Aushang: Standard nur Internatsordnung (2 QR, größer), Auswahl speichern, ohne Ordnung 1 QR, Flur-Aushang mit beiden
- `test_qr_dringlichkeit_checkliste_v181.py` – 1.81 – Formular-Kategorie und Dringlichkeit (Excel, Mail), dringend-Regel, Checkliste „nicht nötig“/optional/gespeichert, Teilnehmer-Akte (Ablage, Kennung, Papierkorb, Recht)
- `test_serie_hauswahl_v182.py` – 1.82 – Wiederkehrende Anreisen (Termine, Namen/Plätze, Anlegen ohne Doppelte, Entfernen, Rückgängig, Recht, Menü), Hauswahl der Zimmerübersicht
- `test_formeln_latex_v182.py` – 1.82 – LaTeX → MathML (wohlgeformt, nie ein Absturz), jeder Rechenschritt mit Formel/Zahlen/Legende (Belegung und Teilnehmer), Maßnahmen-Ansichten im Band
- `test_rios_abgleich_v183.py` – 1.83 – RIOS-Abgleich: eingezogen/still überschrieben, ähnlicher Name, Umzug, „Planung stimmt“, RIOS gilt, Namensvetter, Vermerk und Kopierliste, Cockpit-Karte, Klären mit Rückgängig, Recht
- `test_aufenthalt_zusammen_v184.py` – 1.84 – Anschließende Buchungen werden ein Aufenthalt (auch überlappend, andere Namensreihenfolge); Lücke, andere Person, Umzug, andere Art bleiben getrennt; keine Abreise an der Nahtstelle; Zimmerkarte; RIOS unverändert
- `test_abwesend_auswahl_v185.py` – 1.85 – Namensauswahl für Abwesenheit (eine Zeile je Person), Abwesenheit ohne neue Belegung, „Person hinzufügen“ warnt bei gleichem/ähnlichem Namen, „trotzdem“ möglich
- `test_qr_nummer_rueckmeldung_v186.py` – 1.86 – Laufende Nummer (fest, nachnummeriert), Kontakt aus Mail und Excel, Stand und offene Rückmeldung, Rückmelde-Text ohne Namen, Aushang/Zettel ohne Freitext, Vermerk
- `test_zimmerkosten_v187.py` – 1.87 – Häuser aus Stammdaten, kalkulatorische Rechnung von Hand nachgerechnet, Zinsen/Gemeinkosten/feste Auslastung/Unterdeckung, bilanziell (voll abgeschrieben, unbekannt), Speichern und Prüfung; 1.88 Möbel über 8 Jahre und Amortisation
- `test_auswahl_v200.py` – 2.0 – Knöpfe mit Auswahl (Abgleich, Details): Inhalt, Hervorhebung, Seite → Registerkarte, Suche
- `test_hilfsmittel_liste_v201.py` – 2.1 – Hilfsmittel: einheitliche Namen, Inventarliste einlesen und merken, Zusammenführen, CSV
- `test_massnahmen_einfach_v202.py` – 2.2 – Maßnahmen-Seiten: Ansicht im Titel, ein Suchfeld, „Mehr“, Jahreswerte benannt, Sichten nach Inhalt
- `test_verbleib_text_v203.py` – 2.3 – Verbleib/Übergänge in Alltagssprache, Suchfeld ohne „· Haupt“-Chip
- `test_rueckblick_text_v204.py` – 2.4 – Treffsicherheit im Rückblick als verständliche Tabelle
- `test_anreise_checkliste_v205.py` – 2.5 – Anreise-Checkliste: Punkte je Art/Standort, Zimmerabnahme, Defekt automatisch, Erinnerung
- `test_checkliste_gaeste_v206.py` – 2.6 – Gäste-Abnahme immer dringend, übrige Punkte als normale Meldung
- `test_massnahmenprognose_v207.py` – 2.7 – Maßnahmenprognose mit Abbruchquoten, Teilnehmer-Prognose ausgeblendet
- `test_checkliste_zuteilen_v208.py` – 2.8 – Checkliste in „Zuteilen“, „Diese Anreise“, Plakette, Zimmervorschläge je Stand einmal
- `test_prognose_lesbar_v209.py` – 2.9 – Prognose lesbarer, Diagramm-Menü nur wo es wirkt, Ladezeiten, Checkliste-Zähler
- `test_qr_ampel_v300.py` – 3.0 – QR-Ampel, beantwortet, erneut gemeldet, Formularspalte; Prognose verdichten/Fenster
- `test_tickets_v301.py` – 3.1 – Ticket-Stufen und Fristen, Zuweisen mit Verlauf, Übernehmen macht zuständig, Notiz, alte Daten
- `test_abnahme_prognose_v302.py` – 3.2 – Abnahme-Freigabe mit Vorbehalt, Vorjahr nur auf Wunsch, Standortlinien, Backtest
- `test_ladezeiten_v303.py` – 3.3 – Planstand gemerkt/neu bei Dateiänderung, Zuteil-Zeilen gemerkt, 80-%-Überschrift, Pivot-Stand
- `test_hilfsmittel_handy_v304.py` – 3.4 – Inventarliste mit Arbeitsplätzen, Teilnehmerliste, Formular-Link/Code/Etiketten, Handy-Buchungen Ende zu Ende
- `test_cubes_pivot_v305.py` – 3.5 – Cubes-Pivot (kompakte Form) lesen, Beginn aus der Kennung, jüngste Maßnahme
- `test_cubes_ende_v306.py` – 3.6 – Datumsspalten lesen, Beginn/Ende aus der 1, Rückgabedatum nachtragen
- `test_pivot_ordner_v307.py` – 3.7 – Pivot-Ordner: einmal je Datei, beide Zwecke, anderer Ordner
- `test_inventar_ordner_v308.py` – 3.8 – Bereinigungsregeln, Abgleich ohne Dubletten, Änderungen der Liste vs. Handy-Buchung, Dateiart im Ordner
- `test_angereist_v309.py` – 3.9 – angereist = belegt, gemeinsamer Zwischenspeicher, Meldungen im Hintergrund
- `test_namen_abgleich_v400.py` – 4.0 – Namen zerlegen, Kandidaten, zuordnen, alle eindeutigen, Mitarbeitende
- `test_hm_uebersicht_v401.py` – 4.1 – Übersicht schreiben (nur bei Änderung), Namen kürzen
- `test_hm_google_v402.py` – 4.2 – Skript/Schlüssel, Senden nur bei Änderung, Weiterleitung wie bei Google
- `test_hm_erfassen_v403.py` – 4.3 – Erfassen per Handy, Google-Antwortblatt, Skript schützt Antworten
- `test_hm_etikett_standort_v404.py` – 4.4 – Etikett ohne Platzhalter, Nachdruck, Nummernkreis je Standort
- `test_notfall_ablage_v405.py` – 4.5 – Notfallliste nach Zeitplan in Ordner speichern (Termine, Nachholen, Aufräumen)
- `test_hm_massnahmeende_v406.py` – 4.6 – Maßnahmeende/Abbruch → Hilfsmittel-Rückgabe und Meldungen; Notfallliste als PDF
- `test_gp_pruefung_routinen_v407.py` – 4.7 – Gebäudeplan prüfen, Einlesen Bad Pyrmont, wiederkehrende Erinnerungen
- `test_gr_fristen_v408.py` – 4.8 – Fristen mit Wochenende/Feiertag/Notfall, Abnahme, automatische Reklamation
- `test_gr_malus_v409.py` – 4.9 – Malus-Katalog, Statuswechsel Vorschlag/Freigabe/Verwerfen/Aufheben, Vier-Augen, Abrechnung, Übernahme, Auswertung/Excel
- `test_gr_rollen_v410.py` – 4.10 – Rollen-Matrix (erlaubt/verboten), Standorte, Sichten, System/Formular, Übernahme alter Rechte, Menüband
- `test_gr_rueckmeldung_v411.py` – 4.11 – Forms-Antworten (Codes, genau einmal, Statuswechsel, zu prüfen), Mails (einmal, Wiederholung), Empfänger
- `test_chat_privat_v412.py` – 4.12 – Chat: Standort-Sichtbarkeit, privat nur für die beiden, Löschen, Reaktionen/Antworten; Rolle Vorgesetzte/r
- `test_ki_feed_v413.py` – 4.13 – lokale KI: nur localhost, Schema- und Fachprüfung, eingeschleuste Anweisungen, Aus/Not-Aus/Pause, KI-Feed (Regeln, Doppelungen, Rechen-PCs, Rechte, gelesen), Admin-Einstellungen
- `test_archiv_v414.py` – 4.14 – Archiv: Auto-Regel (Tag-Grenze, gültig bis, ungelesen, 0 = aus), von Hand, Wiederherstellen, Antwort setzt zurück, Neuigkeiten ohne Änderung der Hauptprogramm-Datei, KI-Meldungen, Aufbewahrung, Filter, Einstellungen nur Admin
- `test_gruppen_kontakt_v415.py` – 4.15 – Gästegruppen: Verteilung (Gästeetage, Überlauf 5. Etage, weiter weg, zu wenig Platz, voll/einzeln, Tier-Zimmer zuletzt), Blockierung, Regel-Ausnahme, Namen einfügen/CSV/Excel, Fehler mit Zeilennummer; Mieter: E-Mail/Telefon prüfen, tel:-Links
- `test_internat_reinigung_v416.py` – 4.16 – Wasserhygiene (Beispiel 4 Spülungen im März, Monatsgrenze, Einzug beendet, halb belegtes DZ, Sperrung, Flurbad, Ist/Prognose), Grundreinigung (Zählweise, Kategorien, Kontingent kein Auszug, Satz fehlt), Einstellungen nur Admin, Ablage je Standort und Abrechnung
- `test_ki_postfach_v417.py` – 4.17 – KI-Postfach (Regel ohne KI, KI ergänzt, erfundener Name verworfen, KI erkennt Unklares, keine Doppelten/alten Mails, Posteingang, Outlook zu, Bereiche aus, Rechte, kein Mailtext im Feed), Hilfsmittel (Abbruch-Mail, erfundene Ausgabe, Regel-Hinweise und Erledigt), Datum kein Satzende, Telefonnummern
- `test_gr_ki_v418.py` – 4.18 – Reinigung-KI: Kategorie-Regel, Klassifizieren (KI, Sanitär nie herab, unsicher, ohne KI, zweckfremd), Ticket mit Kategorie, Rückmeldung prüfen (Widerspruch → Zu prüfen, behoben, ohne Freitext, Bereich aus, angenommen), Zusammenfassung ohne Namen + Zwischenspeicher, Rechte
- `test_kalkulation_v426.py` – 4.26 – erfundene Kalkulationsmappe: Sonderleistungen (eigener Standort zuerst), Gästezimmer-Zuschläge, Ø Unterhaltsreinigung ohne „keine Reinigung“/Flur, falsche Datei, Übernahme in die Sätze (Mieter bleibt), Wasserhygiene Stunde × Minuten, 4 Nachkommastellen, kaufmännisch runden
- `test_fehlende_saetze_v4261.py` – 4.26.1 – fehlende Kostensätze je Satz benannt (Unterhalt, Grundreinigung je Zimmerart, Wasserhygiene), nach dem Eintragen nur noch Mieter, alter Abschluss ohne Zimmerart lesbar
- `test_vorgabe_v4262.py` – 4.26.2 – Vorgabe-Datei füllt nur leere Sätze, einmalig je id, bleibt nach dem Speichern erledigt, fehlende/kaputte Datei tut nichts
- `test_mieter_grundreinigung_v4263.py` – 4.26.3 – Mieter-Apartment: Grundreinigung nach Auszug und von Hand, nicht beim Vorbereiten
- `test_abschluss_preisstand_v427.py` – 4.27 – Abschluss je Standort (auch alte gemeinsame Dateien), Nachträge genau einmal, Preisstände „gültig ab“, Vorgabe und kaputte Datei
- `test_raumbuch_stand_v428.py` – 4.28 – Turnus-Kosten je Monat aus dem damals gültigen Raumbuch, Änderungen von Hand ab laufendem Monat, späte Abzüge genau einmal
- `test_gutschrift_v4281.py` – 4.28.1 – entfallener Abzug nach dem Abschluss: Gutschrift genau einmal, nur wenn abgerechnet
- `test_zweitsicherung_v429.py` – 4.29 – ganze Daten in die ZIP und zurück, Prüfung, Fehler, Aufheben, Warnungen, nur ein PC
- `test_rechnungspruefung_v430.py` – 4.30 – Rechnung aus Text, E-Rechnung (CII/UBL/ZUGFeRD) und Excel, Vergleich mit Gründen, doppelte Nummer, gemerkte Zuordnung
- `test_reinigungsnachweis_v500.py` – 5.0 – Auftragsnummern, Anzahl und Summen, Export Excel/CSV/PDF
- `test_tarife_v500.py` – 5.0 – Preisliste mit „gültig ab“, eigener Preis, nicht berechnen, Tierzimmer, USt
- `test_leitung_v500.py` – 5.0 – alle sechs Kennzahlen, Trends, „keine Daten“, strikte Rollentrennung
- `test_seitenmenue_v500.py` – 5.0 – höchstens sechs Punkte, je Rolle, nichts geht verloren
- `test_postfach_v500.py` – 5.0 – Bezug zu Person/Zimmer/Ticket, Regeln, Ausfall von Outlook, `.msg`/`.eml`
- `test_unterhalt_v425.py` – 4.25 – Wochen mit mind. 1 bewohntem Tag, Grundreinigung ersetzt, Monat des Montags, Aufstellung mit Satz/Prognose/entfallen/ohne Satz, Zimmer-Raumgruppen erkannt und einstellbar, Liegenschaft ohne Zimmer in der Rückmeldung, Sätze; 4.25.1: Mieter zählen nicht
- `test_reinigungskosten_v424.py` – 4.24 – abgehakt in der Reinigungsliste zählt, „entfallen“ geht vor, Wasserhygiene laut Plan mit Gästezimmer-Preis (und abgeschaltet), interne Kosten ohne Gebäudereinigung, Start der Reinigungsliste („seit“), von Hand/Vorbereiten in den Zeilen, neue Sätze, Standort-Auswahl
- `test_assistent_v423.py` – 4.23 – Titel, Grenzen (Nachrichten, Gespräche – Angeheftete bleiben), Gruppen Angepinnt/Heute/Gestern/Woche/Älter, Suche, Speichern nur auf dem PC und je Konto, Anheften/Umbenennen/Löschen, Schnellzugriff mit Standort, Hauptzahl, Markdown maskiert
- `test_rios_vergleich_v4221.py` – 4.22.1 – Zimmerbelegung wie RIOS aus dem Gebäudeplan (Doppelzimmer mit 1 Person zählt, gesperrt/abgereist nicht), je Standort und gesamt, ohne Gebäudeplan
- `test_reinigungskosten_v422.py` – 4.22 – Planleistungen (feste Kennung, ohne Namen, Historie), Schema-Prüfung, Rückmeldung (nur freigegebener Malus, Datei mit anderem Malus abgelehnt), Bestätigen/Zurücknehmen mit Recht, exakte Monatssumme aller sechs Blöcke, Regeln abschaltbar, unbestätigt = offen, Malus-Status auch bei direkter Übergabe, ganzer Weg Internat → Reinigung → Internat, ohne/alte/kaputte Synchronisation (Kopie auf dem PC), Abschluss mit Nachtrag und Aufheben, Kostensätze mit Übernahme und Rechten, Excel, Gästegruppe in Anreisen und Anreiseliste
- `test_gr_mail_antwort_v421.py` – 4.21 – Ticket aus dem Betreff, Zitat abschneiden (deutsch/englisch, >-Zeilen, Trennlinie), Stichwort erste Zeile, Mailtext „einfach antworten“, Einlesen mit Status/Verlauf/„Zu prüfen“ (fremder Absender, nicht am Ticket, unbekanntes Ticket, Termin), eigene/alte/fremde Mails, genau einmal, keine Abnahme per Mail, Outlook zu, Ordner nur Vorgesetzte, KI-Prüfung auch für Mail
- `test_tierzimmer_v420.py` – 4.20 – DOCX vorbefüllen (nur gemappte Felder, Felder bleiben, Sonderzeichen, TN-ID, {{MITARBEITER}}, übrige Teile byte-gleich), Auslöser nur bei Tierzimmern + Zimmerwechsel/Auszug, ohne Vorlage, Takt nur kommende Anreisen, Mail-Platzhalter A/B, Versand mit Status/Erinnerung, `.eml` mit Anhang ohne Outlook, fehlende E-Mail, Upload → erledigt, Cockpit-Hinweis erscheint/verschwindet, Frist, Einstellungen
- `test_gr_ki_v419.py` – 4.19 – Malus-Entwurf (KI, erfundener Code/Bezug/Zahl → Regel, KEIN, nur Vorgesetzte, Bereich aus), Häufungen zählen, Musteranalyse (Belege mit echten Zahlen, erfundene Zahlen/Belege verworfen, zu wenig Daten, Rechte)
- `test_menue_v199.py` – 1.99 – Werkzeuge unter dem Menüband (einmalige Umstellung), Facility-Checks unter Schäden, Technik unter Datei nur mit Verwaltungszugang
- `test_feinschliff_v198.py` – 1.98 – natürliche Sortierung, Kostenermittlung je Gebäude, Menüs (Kostenermittlung, Einstellungen unter Datei, QR-Meldungen in der Übersicht), Facility „Nächste 3 Monate“
- `test_absage_hilfsmittel_inventar_v197.py` – 1.97 – Absage mehrerer Personen vor dem Anreisetag (Zimmer frei), bleibt beim Speichern anderer Personen erhalten, Zurückholen, neue Anreise erscheint wieder; Hilfsmittel aus dem Inventar (Kategorie oder Name)
- `test_programme_eigenstaendig_v196.py` – 1.96 – Knöpfe in der Seite statt Zusatz-Registerkarte, eigener Rahmen je Programm, Hilfsmittel-Symbole ohne Personen
- `test_gebaeudereinigung_v195.py` – 1.95 – Rechenregeln wie in der Web-App (Kosten je Reinigung, Basis, Malus), Import einer erfundenen Kalkulationsmappe (Präfixe, Summenzeile, Gesamtblatt ausgelassen, Turnus/Status bleiben), Tickets, Reklamationen mit Abzug, Verwarnung/Malus (idempotent), Archiv, Abrechnung, Einstellungen
- `test_programme_extern_v194.py` – 1.94 – Pfad zur Gebäudereinigung je PC/für alle, Prüfung der Endung, Start im Ordner der Datei
- `test_programme_hilfsmittel_v192.py` – 1.92/1.93 – Reinigung bleibt Registerkarte, Programme/Module im Menüband, Geräte mit Inventarnummer, Ausgabe (automatisch/bestimmt), Rückgabe mit Aufbereitung, Zustände, Prüfung, Reservierung, Beleg, CSV, Umwandlung des alten Bestands
- `test_verwaltung_laden_v191.py` – 1.91 – Verwaltung nur für Administration/Datenpflege, Vorlage Mitarbeiter ohne Daten/Einstellungen, Laden nacheinander
- `test_rollen_bereiche_v190.py` – 1.90 – Bereiche über Rechte (kein Umschalter), Vorlagen, Reiter „Belegung“ und „Steuerung“, Feiertage/Mieter operativ, Planung entfällt
- `test_bereiche_hilfsmittel_kosten_v189.py` – 1.89 – Oberreiter Operativ/Strategisch (Reiter je Bereich, Recht), Kostenblöcke Internat/Gesamt (von Hand nachgerechnet, Schalter), Speichern je Sicht und altes Format, Hilfsmittel (Bedarf, Ausgabe, Bestand, überfällig, Rücknahme)

## austausch – Austauschdatei altes ⇄ neues Programm

- `test_austausch_v120_1_exportordner.py` – 1.20.1 – Austauschdatei landet im Export-Ordner (im Programmfenster sind Browser-Downloads gesperrt).
- `test_austausch_v121_1_zimmerplanung.py` – 1.21.1 – Austausch: Zimmerplanung kommt an. Eintrag hier unverändert seit dem letzten Austausch → die Datei gilt

## befehle – Befehlssuche (Strg+K)

- `test_befehle_v071_suche.py` – 0.71: Befehlssuche in Strg+K – wie „Was möchten Sie tun?“ in Office.

## darstellung – Themes, Farben, Menüband, Symbole, Diagrammstil, Leitstand

- `test_darstellung_v008_themes.py` – 0.8: Designs – „original“ bleibt unberührt, alles Neue ist an body.pro / body.th-… gebunden.
- `test_darstellung_v065_menueband.py` – 0.65: Menüband wie in Office, sachliche Überschriften, Leitstand ohne Fachjargon. Ohne echte Daten.
- `test_darstellung_v066_optionen.py` – 0.66: Darstellungs-Optionen wie in Office – Farben, eigene Akzentfarbe, Zoom, Schrift, Diagrammtyp. Erfundene Werte.
- `test_darstellung_v067_menueband_aufgeraeumt.py` – 0.67: Menüband aufgeräumt – jeder Befehl an einer Stelle, Split-Buttons, Kontext-Registerkarte „Diagramm“.
- `test_darstellung_v068_glocke_hilfe.py` – 0.68: Glocke und Hilfe in der Titelleiste, Drucken und Hilfe unter Datei, F1-Hilfe je Seite.
- `test_darstellung_v069_registerkarten.py` – 0.69: Menüband nach zwei Reviews – Arbeitsbereiche als Registerkarten, sichtbare Ansichten, Statusleiste mit
- `test_darstellung_v072_farbdesigns.py` – 0.72: komplette Farbdesigns – Ton-Paletten aus einer Farbe, Helligkeit hell/gedämpft/dunkel, Färbung Akzent/ganz.
- `test_darstellung_v074_arbeitsflaeche.py` – 0.74 – Arbeitsfläche: eine Kontextzeile, feste Skalen, Dichte 28/36/44, Detailpanel angedockt, Menüband einklappbar.
- `test_darstellung_v075_diagramme_gross.py` – 0.75 – Diagramme groß und ziehbar, Diagramm ⇄ Tabelle, Klick → Detailpanel, ƒx Berechnung (Kennzahlen-Katalog),
- `test_darstellung_v089_diagramm_modus.py` – 0.89 – Darstellung der Diagramme wählbar (Karte | Klassisch | Einfach), Leitungsaussage „Einfach“.
- `test_darstellung_v096_baender_anteile.py` – 0.96 – deutliche Bänder, Schrift ohne Kontur, Bildschirmfoto, Diagrammentwurf im Menüband, Anteils-Diagramme.
- `test_darstellung_v099_gruppenfarben.py` – 0.99 – ein Gruppen-Farbschema überall, zweifarbige Menüband-Symbole (Microsoft 365), Werkzeuge der Seite im
- `test_darstellung_v100_waechter.py` – 1.00 – Wächter gegen „lokaler Import verdeckt Modulnamen“: In 0.97–0.99 brach das Belegungs-Diagramm ab, weil
- `test_darstellung_v101_symbole_knoepfe.py` – 1.01 – Knöpfe ohne eigenes Symbol bekommen im Menüband ein passendes Fluent-Symbol; „RIOS-Daten“ statt
- `test_darstellung_v112_gantt_diagrammtyp.py` – 1.12 – Gantt lesbar, Diagrammtyp gilt für alle Diagramme (auch Säulen), Zurück nach einem Sprung.
- `test_darstellung_v113_symbole.py` – 1.13 – Symbole aus einem Guss: jedes verwendete Fluent-Symbol liegt vollständig vor (groß/klein, Kontur/Fläche),
- `test_darstellung_v123_optionen.py` – 1.23 – Optionen im Menüband nur dort, wo sie wirken; Anteile getrennt wählbar; Datenbeschriftung auch bei
- `test_darstellung_v129_ein_modell.py` – 1.29 – Ein Einstellungsmodell für die Darstellung (vorher themes.py + darstellung_kern.py getrennt).
- `test_darstellung_v134_eine_oberflaeche.py` – 1.34 – nur noch das Menüband; Symbole klar oder farbig
- `test_darstellung_v138_start.py` – 1.38 – Start aufgeräumt, Mail an FM direkt senden
- `test_darstellung_v139_navigation.py` – 1.39 – Navigation 2.0: sieben Bereiche, Cockpit, Piktogramme, Kontextkarten, alte Namen in der Suche
- `test_darstellung_v140_kontext_symbole.py` – 1.40 – Kontextkarten mit eigenen Piktogrammen, Bedeutungsfarben, ruhigeres Cockpit, sicherer Python-Start

## export – Exporte (Excel, Änderungen, FM-Liste)

- `test_export_v037_aenderungen_fm.py` – 0.37: Änderungen je Zeitraum (Excel), Schloss/Schlüssel → FM-Auftrag statt Umplanen. Erfundene Daten.
- `test_export_v073_dateien.py` – 0.73: Datei → Exportieren – Tabellen der Ansicht als Excel/Zwischenablage, fertige Exporte. Erfundene Werte.

## maengel – Mängel und Meldungen per QR-Code

- `test_maengel_v128_qr_code.py` – 1.28 – QR-Codes: jeder erzeugte Code wird mit einem UNABHÄNGIGEN Decoder zurückgelesen (eigene GF-Rechnung,
- `test_maengel_v131_pruefanzeige.py` – 1.31 – Prüfanzeige „Verbindung prüfen“: warum kommt eine QR-Meldung nicht an?
- `test_maengel_v132_power_automate.py` – 1.32 – QR-Meldungen per Power-Automate-Mail aus einem Outlook-Ordner
- `test_maengel_v130_pruefcode.py` – 1.30 – Prüfcode auf dem QR-Etikett: zeigt, ob ein Gast die vorausgefüllte Zimmernummer geändert hat.
- `test_maengel_v128_qr_meldungen.py` – 1.28 – Meldungen per QR-Code (Forms, anonym): einlesen, Zimmer erkennen, übernehmen, verwerfen. Erfundene Daten.

## mieter – Mieter und Mietverträge

- `test_mieter_v025_vertragsnummern.py` – 0.25: Vertragsnummern der Mieter mit bisherigen Verträgen abgleichen – erfundene Daten.
- `test_mieter_v060_bearbeiten.py` – 0.60: Erstellten Mietvertrag bearbeiten (z. B. falsches Zimmer). Erfundene Namen und Beträge.
- `test_mieter_v087_schrift_karte.py` – 0.87 – Mietverträge mit einheitlicher Schrift; „Auf einen Blick“ (reine Satzvorlagen); Diagramm-Karte und

## netz – Netzwerkordner, Schreibsperre, Start, Installationspaket

- `test_netz_v054_netzwerkordner.py` – 0.54: Netzwerkordner – Speichern mit Wiederholung, Schreibsperre, persönliche Einstellungen je PC, Tagessicherung,
- `test_netz_v083_installation.py` – 0.83 – Komplettes Installationspaket: Pakete ohne Internet, eigene Instanz (INSTANZ.txt), kein Briefing von selbst.
- `test_netz_v084_portables_python.py` – 0.84 – Installationspaket mit portablem Python: der PC braucht kein installiertes Python.
- `test_netz_v085_edge_fehlersuche.py` – 0.85 – Installationspaket: Edge-Fenster statt eigenem Fenster (Netzlaufwerk), Fehlersuche.bat mit sichtbarer Konsole.
- `test_netz_v090_haertung.py` – 0.90 – Review-Härtung: Prüfen und Speichern unter derselben Sperre, Sperre mit Besitzer und Server-Uhr,
- `test_netz_v126_fencing.py` – 1.26 – Schreibsperre: lebende Sperre nie löschen, Fencing beim Speichern. Simulierte Sperrdateien.
- `test_netz_v126_sperre.py` – 1.26 – Lesen, Prüfen und Speichern unter EINER Schreibsperre (Mehrplatz). Erfundene Daten.
- `test_netz_v129_1_fensterprozess.py` – 1.29.1 – Fensterprozess (pywebview) hält sich nicht für einen Doppelstart.
- `test_netz_v127_start.py` – 1.27 – Start absichern: Lebenszeichen, Doppelstart, Python-Version, Fehleranzeige.
- `test_netz_v133_benutzer.py` – 1.33 – Benutzerkonten: Anmelden, Rollen, Standorte, Schutz vor Aussperren
- `test_netz_v135_umzug.py` – 1.35 – Umzug in den einen Netzwerkordner: ersetzen mit Sicherung, Konten bleiben, Ordner finden
- `test_netz_v136_leistung.py` – 1.36 – schneller: Zimmer-Vergleich, nach Planung einmal je Stand, Seitenwechsel ohne Neuladen
- `test_netz_v137_je_person.py` – 1.37 – persönliche Einstellungen je Person (angemeldet) statt je PC

## prognose – Belegungsprognose, Analytik, Rechenweg

- `test_prognose_v011_analytik.py` – 0.11: Executive-Analytics – KPIs, Erkenntnisse, Szenario, Vorjahr, Summary, Diagramm-Optionen (erfundene Zahlen).
- `test_prognose_v039_kennzahlen.py` – 0.39: Ehrliche Prognose-Kennzahlen, flurweise Renovierungsplanung (Haus 2/6). Erfundene Daten.
- `test_prognose_v086_challenge.py` – 0.86 – Prognose nach der Challenge: Verbleibskurve nur mit beobachteten Tagen und nur vorzeitigen Abgängen,
- `test_prognose_v095_laien.py` – 0.95 – Diagramme für Laien (Karte): drei Fragen, Probe statt Backtest-Linie, lesbare Prognose (Achse ab 0, Voll,
- `test_prognose_v122_vorjahr_tag.py` – 1.22 – Vorjahresvergleich je Tag: Prognose beginnt am Stichtag (beim Ist-Wert), Tooltip mit Tageswerten,
- `test_prognose_v123_rechenweg.py` – 1.23 – Rechenweg der Prognose: dieselben Zahlen wie das Hauptprogramm, mit Statistik. Erfundener Pivot.
- `test_prognose_v126_monatsende.py` – 1.26 – Prognose am Monatsletzten: kein doppelter Monat, keine Verschiebung um zwei Monate (Laufzeit-Korrektur,

## pruefbericht – Kleinigkeiten aus dem Prüfbericht 1.22

- `test_pruefbericht_v126_klein.py` – 1.26 – Kleinigkeiten aus dem Prüfbericht. Erfundene Daten.

## reinigung – Reinigungsliste und Facility-Checks

- `test_reinigung_v080_offen.py` – 0.80 – halb belegte Doppelzimmer eindeutig (nicht mehr gestrichelt wie „geplant“), Reinigungsliste „Offen – auch
- `test_reinigung_v081_druck.py` – 0.81 – Reinigungsliste drucken in der Reihenfolge, die auf dem Bildschirm eingestellt ist (z. B. nach Zimmer).
- `test_reinigung_v082_facility.py` – 0.82 – Facility-Checks: Zeitraum wählbar (auch ältere offene und eigener Zeitraum), Filter, Druck in der

## seiten – Seiten allgemein (Zeitstrahl, Archiv, Flur-Raster, UX)

- `test_seiten_v003_bereiche.py` – Neue Oberfläche ab 0.3: Anreisen-Zusätze, Zimmerkarte, Termine, Inventar, Einstellungen, Daten – nur erfundene Namen.
- `test_seiten_v026_flur_raster.py` – 0.26: Flur-Raster (Abreisewellen je Flur und Woche) – erfundene Daten.
- `test_seiten_v034_ux.py` – 0.34: Ergebnisse der UX-Prüfung – Änderungsbericht nach dem Einlesen, Kontrast, Sortieren per Tastatur. Erfundene Daten.
- `test_seiten_v049_archiv.py` – 0.49: Archiv früherer Anreisen über jeden Zeitraum – mit Zimmer aus Planung, Gebäudeplan oder Historie, Drucken und
- `test_seiten_v093_belegung.py` – 0.93 – Belegung: Mieter aus Mietverträgen, Zeitraum-Knöpfe vom heutigen Tag aus („Heute“), eigene Einfach-Ansicht;
- `test_seiten_zeitstrahl_reinigung.py` – Neue Oberfläche: Zeitstrahl, Reinigung, Mieter, Auswertung, Verwalten – nur erfundene Namen.

## standorte – Standorte (Datenordner, Gebäudepläne, PDF-Listen)

- `test_standorte_v035_datenordner.py` – 0.35: Standorte – getrennte Datenordner, Gebäudeplan-Formate Bad Pyrmont/Weser-Ems, neutrale Regeln. Erfundene Daten.
- `test_standorte_v036_pdf_listen.py` – 0.36: Anreiselisten als PDF („Teilnehmer Beginn“) für Bad Pyrmont/Weser-Ems, Showcase-Dock. Erfundene Daten.

## steuerung – Steuerung: Renovierung, Budget, Cockpit

- `test_steuerung_v041_kosten.py` – 0.41: Steuerung – Kostenmodell, Ausweichprüfung, Zimmerziel, Szenarien, Angebot einlesen, Prognosegüte,
- `test_steuerung_v042_budget.py` – 0.42: Planen nach Budget (Bau und Möbel getrennt), Monate mit möglichst wenig Engpässen. Erfundene Daten.
- `test_steuerung_v043_varianten.py` – 0.43: Einzelzimmer (komplett / nur Möbel), Varianten mit Empfehlung, Kostenherleitung, Szenarien über 5 Jahre,
- `test_steuerung_v044_klassen.py` – 0.44: Klassen A/B/C (Bau/Möbel getrennt), Baubudget fest + Möbelantrag, beste Kombination, Herkunft und Spanne,
- `test_steuerung_v046_fragen.py` – 0.46: Steuerung nach Fragen gegliedert, Tabellenvorlage, Festpreis solange ein Angebot gilt, nie nur zum Ausschöpfen,
- `test_steuerung_v047_vorhaben.py` – 0.47: Vorhaben → Maßnahmen → Kostenpositionen, Haupttreiber mit Nachweis, drei Statusachsen, Renovierung als
- `test_steuerung_v048_toepfe.py` – 0.48: Budget je Topf und Haushaltsjahr – verbraucht beim Auftrag (einstellbar), Ablauf über zwei Jahre, Budget je
- `test_steuerung_v114_rechenkern.py` – 1.14 – Rechenkern Steuerung: Kostenspanne mit gemeinsamem Preisfaktor, Rangfolge A vor B vor C, Szenario auch auf
- `test_steuerung_v116_cockpit.py` – 1.16 – Cockpit (neu): Karten an/ab, Monat schieben, Bewertung (Budget, Möbel, Reserve, Umzüge), Übernehmen.
- `test_steuerung_v117_stand.py` – 1.17 – Stand in einer Zeile: aus Entscheidung, Umsetzung und Finanzen abgeleitet (nichts wird anders gespeichert).
- `test_steuerung_v118_vorschau.py` – 1.18 – Cockpit: Vorschau beim Überfahren (Kacheln und Diagramm), ohne die Seite neu aufzubauen.
- `test_steuerung_v119_wenn_dann.py` – 1.19 – Wenn-dann im Cockpit: angenommener Wert in einem Monat, Abweichung klingt mit gemessener Beharrung ab.

## teilnehmer – Teilnehmer-/Maßnahmen-Prognose (Pivot, Neuanmeldungen, Simulation)

- `test_teilnehmer_v050_pivot.py` – 0.50: Maßnahmen-Prognose – Pivot einlesen (nur Zählwerte), Lücke überbrücken, Gruppen, erwartete Kurse, Rückwärts-
- `test_teilnehmer_v053_vergleich.py` – 0.53: Zimmer hinzufügen und entfernen; Maßnahmen-Vergleich je Maßnahme. Erfundene Daten.
- `test_teilnehmer_v055_verbleib.py` – 0.55: Maßnahmen-Prognose ehrlicher – Verbleibskurve, Nachbuchung (Buchungsloch), Kurzkurs-Sockel, Rückwärtstest
- `test_teilnehmer_v056_halbjahr.py` – 0.56: Neuanmeldungen je Halbjahr (alle Teilnehmenden), Verfahren per Rückwärtstest, Kleinst-/eingestellte Maßnahmen
- `test_teilnehmer_v057_spanne.py` – 0.57: 80-%- und 95-%-Spanne der Neuanmeldungen (aus dem Rückwärtstest). Nur erfundene Zahlen.
- `test_teilnehmer_v058_welle.py` – 0.58: Rückwärtstest je Welle mit damaliger Spanne (Treffer im 80-/95-%-Band), UWT ausgeblendet. Erfundene Zahlen.
- `test_teilnehmer_v063_spannen.py` – 0.63: realistische Spannen (Wurzel-Einheiten), Obergrenze je Maßnahme, Holt-Winters und Anteil am Gesamttrend.
- `test_teilnehmer_v076_bestand.py` – 0.76 – Bestandsmodell Schritt 1: Aufenthalte je Person (nur Nummern), Kursnamen lesen, Zuordnungstabelle,
- `test_teilnehmer_v077_solldauer.py` – 0.77 – Solldauer aus der Zimmerbelegung je Kursfamilie, Gruppe „Ignoriert“, Obergrenze nur VW.
- `test_teilnehmer_v079_simulation.py` – 0.79 – Bestandsprognose: Kaplan-Meier, Übergänge, Simulation (wiederholbar), Kappe VW, Szenarien, Wenn-dann,
- `test_teilnehmer_v094_kbm.py` – 0.94 – Teilnehmer-Prognose: keine Kursfamilie verschwindet (KBM), Treffsicherheit je Maßnahme, Lücke statt 0,
- `test_teilnehmer_v105_monat_austausch.py` – 1.05 – Neuanmeldungen je Monat; Austauschdatei zwischen altem und neuem Programm. Nur erfundene Daten.
- `test_teilnehmer_v106_zugaenge.py` – 1.06 – Zu- und Abgänge in der Teilnehmer-Prognose, veraltete Maßnahmen entfernen, Kurznamen. Erfundene Daten.
- `test_teilnehmer_v108_auswahl.py` – 1.08 – Maßnahmen-Auswahl wird übernommen (asynchrones setzen), eigene Skala als Standard.
- `test_teilnehmer_v120_startwelle.py` – 1.20 – Teilnehmer-Prognose: Zugänge in Hauptmaßnahmen kommen zum Starttermin (Januar/Juli), nicht verteilt übers Jahr;
- `test_teilnehmer_v124_rvl_rvt.py` – 1.24 – RVL und RVT getrennt; künftige Zahlen zeigen „angemeldet + erwartet = gesamt“. Erfundene Kurse.
- `test_teilnehmer_v125_rechenweg.py` – 1.25 – Rechenweg der Teilnehmer-Prognose: alle Zutaten der Simulation mit den gemessenen Werten. Erfundene Fälle.

## zimmer – Zimmer: Karte, Zustände, Filter, Druck, Suche, Historie

- `test_zimmer_v007_karten_personen.py` – 0.7: Kartenansicht, Filter, Person direkt ins Zimmer, „neu“-Erkennung, Erinnerung, Wochenblatt – erfundene Namen.
- `test_zimmer_v018_druck.py` – 0.18: Zimmer drucken / als Excel je Filter – mit „frei ab“, „frei bis“ und freien Tagen (erfundene Namen).
- `test_zimmer_v029_historie.py` – 0.29: Zimmerhistorie, kontrastreichere Zimmerfarben, flexible Mietverträge – erfundene Daten.
- `test_zimmer_v070_zustaende.py` – 0.70: Zimmerzustände – vier Zustände (frei, geplant, belegt, nicht nutzbar), die sich ausschließen und zusammen
- `test_zimmer_v097_suche_kontrast.py` – 0.97 – Suche zeigt nach Umzug das Zimmer heute, Diagrammschrift mit hohem Kontrast, deutlich verschiedene
- `test_zimmer_v111_filter.py` – 1.11 – Zimmerfilter in der Übersicht (Einzel-/Doppelzimmer, Tier …), Einzelzimmer als neuer Filter.
- `test_zimmer_v123_suche_umzug.py` – 1.23 – Suche nach Zimmerwechsel: nur das neue Zimmer (altes als Hinweis). Erfundene Namen.
- `test_zimmer_v142_kontrast_protokoll.py` – 1.42 – Zimmerkacheln mit hohem Kontrast und Legende, Protokoll „Heute geändert“ im Cockpit

## zuteilung – Zuteilung bei Anreisen: Regeln, Zimmerwahl, strittige Planung, Doppelzimmer

- `test_zuteilung_kern.py` – Neue Oberfläche: Zeilen, Filter, 1-Klick-Lösungen und Rückgängig – nur erfundene Namen.
- `test_zuteilung_v020_import_ziehen.py` – 0.20: Ordner-Import beim Start, Klassenstärken, Ziehen im Zeitstrahl, Kalender-Klick – erfundene Daten.
- `test_zuteilung_v027_gruppen.py` – 0.27: Gruppen beim Anlegen und in den Personenangaben (ohne Feld „Maßnahme“) – erfundene Namen.
- `test_zuteilung_v031_zimmer_pruefen.py` – 0.31: Bestimmtes Zimmer prüfen – warum es nicht wählbar ist, und von Hand zuweisen, wenn es geht. Erfundene Namen.
- `test_zuteilung_v032_strittig.py` – 0.32: Eigene Planung widerspricht dem Gebäudeplan – nie wieder still „frei“. Erfundene Namen.
- `test_zuteilung_v033_auszug.py` – 0.33: Abbruch / vorzeitiger Auszug in der Zimmerkarte – das Zimmer wird wirklich frei. Erfundene Namen.
- `test_zuteilung_v040_haus6_bad.py` – 0.40: Haus 6 – Bad über den Flur (x01, x02, x08, x09), schaltbare Aufteilung je Etage. Erfundene Daten.
- `test_zuteilung_v059_mieter_regel.py` – 0.59: Mieter sind von der Männer-Regel (Haus 6, Bad über den Flur) ausgenommen. Erfundene Daten.
- `test_zuteilung_v061_sperre.py` – 0.61: Sperre früher beenden, Zimmer trotzdem nehmen, Jahr der Vertragsnummer, Nummer nachträglich ändern.
- `test_zuteilung_v064_zimmer_2_517.py` – 0.64: Zimmer 2-517 fest im Programm; Heute entschlackt. Erfundene Daten.
- `test_zuteilung_v121_dz_einzeln.py` – 1.21 – Doppelzimmer einzeln vergeben (je Anreise per Knopfdruck), wenn die DZ-Liste nicht stimmt. Erfundene Daten.
- `test_zuteilung_v129_geschlecht.py` – 1.29 – Geschlecht einer Belegung an EINER Stelle lesen (Feld „grund“ des Hauptprogramms). Erfundene Namen.
- `test_zuteilung_v136_allergie_wohnt.py` – 1.36 – Allergiker: Zimmer laut Gebäudeplan zählt, „Passt so“ für alle
- `test_rollen_standorte_v520.py` – 5.2 – fremder Standort überall gesperrt, echte Antworten der Schnellauskunft je Standort, nichts vor der Anmeldung, Kontoänderung sofort, Rechte je Rolle, mehrere Konten anlegen
