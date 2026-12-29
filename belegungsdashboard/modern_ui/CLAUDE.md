# INNternat – neue Oberfläche (`modern_ui`)

Gilt für alles unter `belegungsdashboard/modern_ui`. Die `CLAUDE.md` im Repository-Hauptverzeichnis gehört zu einem
anderen Projekt.

## Regeln

- Nur in `belegungsdashboard/modern_ui` ändern – das bisherige Programm (`belegungsdashboard/belegung`, alte Tests)
  bleibt unangetastet: `git diff 91ef89e -- . ':!belegungsdashboard/modern_ui'` muss leer bleiben.
- Keine echten Daten ins Repository: nur erfundene Namen in Code und Tests, keine Gebäudepläne, Listen, Firmennamen.
- Kernlogik in `modern/*_kern.py` und anderen reinen Modulen (ohne NiceGUI), Oberfläche in `*_ui.py`/`seite_*.py`.
- Versionen: neue Funktionen 4.8, 4.9 …; kleine Korrekturen 4.8.1, 4.8.2 … (`modern/__init__.py`, README, FEATURES,
  `tests/README.md`).

## Befehle

```bash
cd belegungsdashboard/modern_ui
PYTHONPATH=.. python3 -m pytest -q -p no:cacheprovider tests        # Tests der neuen Oberfläche
/root/.local/bin/ruff check --no-cache .                             # Linter (ruff.toml)
cd .. && QT_QPA_PLATFORM=offscreen python3 -m pytest -q -p no:cacheprovider tests   # alte Tests (unverändert)
python3 belegungsdashboard/modern_ui/netz/paket_bauen.py <Ziel>/INNternat.zip       # Update-Paket (vom Repo aus)
```

## Gebäudereinigung (`modern/gebaeudereinigung_kern.py`, `gr_fristen.py`, `gebaeudereinigung_ui.py`)

Daten unternehmensweit im gemeinsamen Datenordner: `importe/gr_raumbuch.json`, `importe/gr_vorgaenge.json`,
`importe/gr_einstellungen.json`.

### Fristen (SLA, ab 4.8)

Stufe = Dringlichkeit des Tickets. Fristen laufen nur in der Zeit ihres Kalenders und pausieren außerhalb.

| Dringlichkeit | Stufe | Reaktion | Erledigung | Nachbesserung | Kalender |
|---|---|---|---|---|---|
| kritisch | Hygiene-Notfall | 1 h | 4 h | 2 h | Notfall: Mo–So 07–20 Uhr, auch Feiertage |
| hoch | Dringend | 2 h | 8 h | 4 h | Service: Mo–Fr 06–18 Uhr, ohne Feiertage |
| mittel | Normal | 1 WT | 2 WT | 1 WT | Service |
| niedrig | Planbar | 2 WT | 5 WT (oder Wunschtermin) | 2 WT | Service |

`h` = Stunden im Kalender, `WT` = Werktage (= Tageslänge des Kalenders, Service 12 h). Feiertage nach Bundesland
(Standard NI, `feiertage_kern`). Alles änderbar unter Gebäudereinigung → Einstellungen → „Fristen (SLA)“
(Recht „Gebäudereinigung: Raumbuch, Turnus und Einstellungen“). Sanitärräume (Raumgruppe/Bezeichnung) schlagen beim
Anlegen „Hygiene-Notfall“ vor.

### Automatik (`eskalieren`, alle 5 Minuten im Takt `qr_ui.takt` und beim Öffnen; idempotent)

- Tickets ohne Frist (vor 4.8 angelegt) bekommen sie ab dem ersten Lauf – nicht rückwirkend (`frist_ab_einfuehrung`).
- Ticket offen/in Bearbeitung und `frist_bis` überschritten → Reklamation `quelle="frist"`, Ticket „Reklamation“.
- Erledigtes Ticket → Abnahme: „in Ordnung“ oder „Nachbesserung“ (Grund Pflicht) → Reklamation `quelle="abnahme"`.
- Nachbesserungsfrist nach Stufe; rechtzeitig erledigt/abgenommen → Reklamation „erfüllt“; abgelaufen →
  „abgelaufen“ + Malus-Vorschlag.
- Von Hand angelegte Reklamationen: Frist 24/48 h abgelaufen → „abgelaufen“ + Malus-Vorschlag (Einstellung
  `verwarnstufe`: vorher „verwarnt“ mit Nachfrist).
- Frist verlegen (`ticket_frist_setzen`, Grund Pflicht) braucht das Recht „Gebäudereinigung: Kosten“.

### Malus (ab 4.9, `modern/gr_malus.py`)

- **Jeder Malus wird von Vorgesetzten geprüft:** Status `zu_pruefen` → `freigegeben` (Betrag änderbar, dann
  Begründung Pflicht) oder `verworfen` (Begründung Pflicht). `aufheben` nur im laufenden Abrechnungsmonat.
- Entsteht automatisch (einmal je abgelaufener Reklamation, Katalog-Code nach `standard_code`) oder von Hand
  („Malus vorschlagen“: Katalog + Begründung Pflicht, auch zu einer Reklamation).
- Katalog (`malus_katalog` in `gr_einstellungen.json`): Code, Text, Kategorie, `fix` (€) oder `prozent`
  (der Raumkosten, Basis `kosten_basis`). Standard: FRIST 10 %, HYG 50 €, SAN 25 €, QUAL 10 %, UNT 10 %, MAT 10 € –
  Richtwerte, der Vertrag geht vor.
- `malus_vier_augen`: Wer vorschlägt, gibt nicht selbst frei.
- Abrechnung: freigegebener Malus zählt im **Monat der Freigabe** (`abrechnungsmonat`). Alte Reklamationen mit
  Status „malus“ werden beim ersten `eskalieren` als freigegebener Malus übernommen (`quelle="migriert"`, Monat wie
  bisher) – frühere Monate bleiben gleich.
- Rechte: Vorschlagen = Nutzer, Prüfen/Aufheben/Auswertung = Vorgesetzte/r, Katalog = Admin (siehe Rollen).
- Auswertung (Ansicht „Auswertung“, Excel): Malus je Monat/Standort/Kategorie/Raumgruppe, verworfen, zu prüfen,
  Fristquote, Ø Reaktion/Erledigung in Kalenderstunden.

### Rollen (ab 4.10, `modern/gr_zugriff.py`)

| Rolle (Recht) | darf |
|---|---|
| Nutzer (`gr_nutzer`) | Tickets/Reklamationen anlegen, sehen, kommentieren, Status, Abnahme; Malus vorschlagen – ohne Beträge/Kosten, nur eigene Malus-Vorschläge |
| Vorgesetzte/r (`gr_vorgesetzt`) | + Beträge, Auftragswerte, Fristen verlegen, Reklamationen abschließen, Malus prüfen/freigeben/verwerfen/aufheben, Kosten, Abrechnung, Auswertung, Raumbuch/Einstellungen lesen |
| Admin (`gr_admin`) | + Raumbuch einlesen/pflegen, Turnus, Fristen, Malus-Katalog, Einstellungen |

- Jede Rolle schließt die vorige ein (`rechte_kern.EINSCHLIESSEN`). Benutzer und Rollen verwaltet der
  INNternat-Administrator (Konto-Rolle „Administrator“, hat immer alles). Ohne eingerichtete Konten: alles erlaubt.
- Vorlagen: „Mitarbeiter/in“ = Nutzer, „Leitung / GF“ = Vorgesetzte/r, „Haustechnik“ = Nutzer, dazu
  „Gebäudereinigung – Nutzer/Vorgesetzte/r/Admin“.
- Bisherige Rechte werden beim Lesen übernommen (`rechte_kern.ALIAS`): `gr_bearbeiten` → Nutzer,
  `gr_kosten` → Vorgesetzte/r, `gr_raumbuch` → Admin.
- **Prüfung in den Datenfunktionen:** `@gz.braucht(rolle)` an jeder schreibenden Funktion (und an `abrechnung`,
  `gr_malus.excel_speichern`), `gz.standort(...)` für Vorgänge eines Standorts (Konto-Standorte). Lesen über
  `gz.sicht`, `gz.raumbuch_sicht`, `gz.einstellungen_sicht` (Standorte, Beträge). Die Oberfläche blendet nur aus.
- Feste Kennungen: `with gz.als(gz.SYSTEM)` (Automatik), `gz.FORMULAR` (Rückmeldung per Forms, nur
  `FORMULAR_DARF`: `ticket_status`, `notiz`).
- Grenze: schützt das Programm, nicht die Dateien im Netzwerkordner (Ordnerfreigabe der IT).

### Rückmeldung per Microsoft Forms und Mail (ab 4.11, `modern/gr_rueckmeldung.py`)

- Einstellungen (Admin, `rueckmeldung` in `gr_einstellungen.json`): vorausgefüllter Forms-Link mit `NR` (Ticket) und
  `CODE`, Empfänger (Name, Mail, Art Firma/intern, Standorte), `auto_mail` (Outlook), Absender-Postfach, Geheimwert.
  Antwortdatei (Excel aus Forms, OneDrive) je PC (`netz_kern.persoenlich("gr_antwortdatei")`, Vorgesetzte/r).
- Forms-Fragen: Ticket-Nr., Code, Ihr Name, Was möchten Sie melden? (Angenommen, Erledigt, Rückfrage, Antwort,
  Terminvorschlag, Nicht möglich), Termin, Nachricht. Formular: „Jeder kann antworten“.
- Code = HMAC(Geheimwert, `gr:<Ticket>:<Empfänger>`) – je Ticket und Empfänger; daran erkennt INNternat den Absender.
- `einlesen` (5-Minuten-Takt): jede Antwort genau einmal (`rueckmeldungen`), unter `gz.FORMULAR`: angenommen →
  in Bearbeitung, erledigt → erledigt (Abnahme offen), sonst Nachricht im Verlauf (`kanal="formular"`). Falscher
  Code, unbekanntes Ticket, Terminvorschlag, „nicht möglich“ → `rm_pruefen` (Vorgesetzte: „Geprüft“).
- Mails: neues Ticket, interne Nachricht, Statuswechsel, Reklamation setzen `mail_offen`; `mails_senden` (Takt,
  nur mit `auto_mail`) merkt erst unter der Sperre vor (kein PC sendet doppelt), sendet über `fm_mail_kern.senden`
  und trägt das Ergebnis in `mails` ein; Fehler → erneut im nächsten Takt. Ohne `auto_mail`: Text kopieren und
  „Als gesendet markieren“.
- Grenzen: Forms zeigt keinen Verlauf (der steht in der Mail), keine Fotos bei „Jeder kann antworten“.

### Antworten per Mail (ab 4.21, `modern/gr_mail_antwort.py`)

- Schalter `rueckmeldung.mail_antwort` (Admin): `mailtext(per_mail=True)` sagt „direkt antworten, Betreff nicht
  ändern“. Ordner je PC `netz_kern.persoenlich("gr_mail_ordner")` (`ordner_setzen`, nur `vorgesetzt`).
- `einlesen` (5-Minuten-Takt in `qr_ui`, nach `grm.einlesen`): `outlook_kern.lesen(ordner, 40)`, nur Betreff mit
  `[INNternat T-…]`, ≤ 14 Tage, Kennung `mail:<EntryID>` in `rueckmeldungen` (genau einmal, unter der Sperre).
  Absender = `rueckmeldung.absender` → überspringen (eigene Benachrichtigung).
- `verbuchen`: Ticket aus dem Betreff; `absender` – Adresse muss einem Empfänger gehören, der das Ticket hat; sonst
  `rm_pruefen`. `antwort_text` schneidet das Zitat ab, `aktion_und_text` liest das Stichwort der ersten Zeile, dann
  `grm.eintragen(..., kanal="mail")` – dieselbe Logik und Kennung `gz.FORMULAR` wie das Formular.
- `gr_ki` prüft `kanal` „formular“ und „mail“; `ki_postfach` überspringt Ticket-Antworten.

## Rollen der Konten (ab 4.12, `benutzer_kern.ROLLEN`)

- **Administrator** (`admin`): alles, alle Standorte, Benutzerverwaltung, heikle Aufgaben (`admin_pruefen`).
- **Strategisch** (`vorgesetzt`, bis 5.1 „Vorgesetzte/r“): dazu Kennzahlen; Preise nur ansehen; alle Rechte (`rechte_kern.von_konto`: alle außer `gr_admin`), aber nur an den
  Standorten des Kontos (`Konto.erlaubt()`); keine Benutzerverwaltung, keine heiklen Aufgaben. Gebäudereinigung:
  Rolle Vorgesetzte/r.
- **Anwender/in** (`mitarbeiter`): Tagesgeschäft samt `daten`, ohne `auswertung`/`planung`/`strategisch`. Abweichungen: `Konto.rechte` („Ausnahmen“).
- **Unternehmensleitung** (`leitung`, ab 5.0): keine Rechte, genau eine Seite (`leitung`). `rechte_kern.nur_leitung()` sperrt alles
  andere – auch Suche, Chat, Meldungen, Tastenkürzel, Einlesen. `leitung_kern.bericht` prüft das Recht selbst. Wer etwas Neues
  mit Namen oder Tagesgeschäft anzeigt (Toast, Timer, Glocke), prüft vorher `nur_leitung()`.

## Standorttrennung (ab 5.2, `modern/standort_schutz.py`) – oberste Regel

- Wer nicht für einen Standort freigegeben ist, darf ihn weder sehen noch ändern. Jede neue Funktion mit Daten mehrerer Standorte
  nimmt ihre Standorte aus `standort_schutz` (`nur`, `namen`, `auswertung_standorte`) und prüft Eingaben mit `pruefen(kurz)`.
  Nie `ak.STANDORTE`, `STANDORTE` oder `_lokal.ordner` direkt für eine Auswahl oder einen Lesezugriff nehmen.
- `standort_kern.haupt()` liest die gemeinsamen Quellen (Pivot, Kapazitäten, Statistik) mit Daten ALLER Standorte: Ergebnis vor dem
  Anzeigen filtern. Schreiben nur mit `@nur_gemeinsam` (Strategisch/Admin mit allen Standorten). Seiten über alle Standorte: `NUR_ALLE`.
- Schnellauskunft: `frage_eingrenzen` vor der Berechnung, `antwort_pruefen` danach; für Konten mit weniger Standorten keine KI.
- Vor der Anmeldung (`benutzer_kern.gesperrt()`) ist jedes Recht falsch. Neue Timer, Tasten und Meldungen prüfen `_gesperrt()`.
- `aktuell() is None` heißt nur ohne eingerichtete Konten „alles erlaubt“. Ein abgebrochener Dialog liefert `None`: nie an
  `angemeldet`/`setzen` geben, nach jedem `await dlg` auf `None` prüfen und dann nichts erlauben.
- `benutzer_kern.auffrischen()` übernimmt Änderungen am eigenen Konto im laufenden Programm.
- Tests: `tests/test_rollen_standorte_v520.py` – neue Seiten und Fragen dort ergänzen.

## Chat (ab 4.12, `modern/chat_kern.py`, `chat_ui.py`)

- Kanäle: „Alle Standorte“, je Standort des Kontos ein Kanal (ohne Konten: der aktive Standort), private Chats
  `p:<kennung>|<kennung>` – nur die beiden sehen sie (auch der Administrator nicht). Privat schreiben: aktive
  Konten mit gemeinsamem Standort; Administratoren erreichen alle und sind für alle erreichbar.
- Prüfung im Kern: `darf_lesen` (lesen, senden, reagieren), `darf_verwalten` (fremde Beiträge löschen, Chat
  leeren): privat beide; Standort-Kanal Administrator und Vorgesetzte dieses Standorts; „Alle“ nur Administrator.
  Eigene Beiträge darf jede/r löschen. Gelöscht ist endgültig.
- Beiträge: `von_id` (Kennung), `antwort` (Zitat), `reaktionen` {Emoji: [Kennungen]} (`REAKTIONEN`).
- Grenze: Die Chatdatei liegt im gemeinsamen Datenordner – vor direktem Dateizugriff schützt die Ordnerfreigabe.

## KI-Meldungen (ab 4.13, `modern/ki_kern.py`, `ki_aktionen.py`, `ki_feed.py`, `ki_feed_ui.py`)

Zweckgebundene KI fürs Hauptprogramm. **Nur lokal** (Ollama), **kein freier Chat**, **meldet nur – ändert nie**.

- Anbieter: nur `ki_kern.OllamaAnbieter` (`/api/chat`, `format` = JSON-Schema, Temperatur 0, ohne Proxy).
  `nur_lokal()` lässt nur `localhost`/`127.0.0.1`/`::1` zu – keine externen Dienste, keine API-Schlüssel. Die alte
  Einstellung „KI für freie Fragen“ (Assistenz) wird hier nicht benutzt.
- Aktionen (`ki_aktionen`): `BRIEFING`, `BELEGUNG` – je fester Auftrag (`RAHMEN` + Aufgabe), festes Schema
  (`additionalProperties: false`, Pflichtfeld `passt`), Fachprüfung: Belege/Schlüssel nur aus der Eingabe, **jede
  Zahl im KI-Text muss in der Eingabe stehen**. Neue Aktion = neue `Aktion` + Bereich in `ki_kern.BEREICHE` + Tests.
- `ki_kern.ausfuehren` wirft nie: Bereich aus / Not-Aus / Pause / kein Anbieter / Fehler / Schema- oder Fachfehler /
  `passt=false` → `Ergebnis(ok=False, grund)`; dann gilt der Regel-Text. Nutzertext nur als Datenfeld
  (`sauber()`: ohne Mail, Telefon, Steuerzeichen, gekürzt).
- Feed (`ki_feed`, je Standort `importe/modern_ki_meldungen.json`): 15-Minuten-Takt (`oberflaeche._melde_takt`
  → `takt`). Jeder PC trägt Regel-Meldungen ein (Schlüssel je Tag, ohne Doppelungen, verworfen bleibt verworfen,
  weggefallene Aufgabe → erledigt; Briefing ab 5 Uhr einmal am Tag, danach fest); geschrieben wird nur bei
  Änderungen. Nur der **Rechen-PC** fragt die KI: reservieren unter der Sperre (`RESERVIERT_MIN`), Anfrage
  außerhalb, Rückschreiben nur bei eigener Reservierung. Sichtbar nach `recht` der Meldung (`rechte_kern.darf`);
  gelesen je Person (`chat_kern.ich_id`, sonst PC).
- Oberfläche: „Heute“ → Zeile „KI-Meldungen“ (`seite_heute.KI_FEED`), Live-Aktualisierung über
  `oberflaeche._ki_pruefen` (Änderungszeit der Datei, 30-s-Prüfung), Punkt am Aufgaben-Knopf.
- Einstellungen: Standort `modern_ki` {an, bereiche} (Admin, Standard **aus**); je PC `ki_rechnet`, `ki_url`,
  `ki_modell` (Admin). Einstellungen → Allgemein → „KI-Meldungen (lokal)“, „Verbindung testen“ (`ki_kern.testen`).

| Umgebungsvariable | Wirkung |
|---|---|
| `INNTERNAT_KI_AUS=1` | Not-Aus: keine Anfrage, kein Feed |
| `INNTERNAT_KI_URL` | Adresse des lokalen Ollama (Standard `http://localhost:11434`, nur localhost) |
| `INNTERNAT_KI_MODELL` | Modell (Standard `qwen2.5:7b-instruct`) |
| `INNTERNAT_KI_TIMEOUT` | Sekunden je Anfrage (Standard 60, 5–600) |

Fallback: Ist die KI aus, nicht eingerichtet oder nicht erreichbar, bleibt alles bedienbar; Meldungen stehen mit
dem Regel-Text da („nur Regel“). Nach einem Fehler pausiert die KI auf diesem PC `PAUSE_MIN` (10) Minuten.

Ab 4.17 (`modern/ki_postfach.py`, Aktionen `POSTFACH`, `HILFSMITTEL` in `ki_aktionen`):
- **Postfach** nur auf dem Rechen-PC (`postfach_lauf` im Takt): Outlook-Ordner (`outlook_kern.ordner`) lesen,
  höchstens 5 neue Mails je Lauf (≤ 3 Tage alt; reserviert in `importe/modern_ki_postfach_gesehen.json`), schon im
  Posteingang → übersprungen. Regel `mails.erkennen` + KI, zusammengeführt mit `ki_erkennung.zusammenfuehren`;
  Fachprüfung: Name/TN-Nr. müssen in der Mail stehen, Daten JJJJ-MM-TT. Meldung nur für anmeldung/gast/storno/abbruch,
  Recht `anreisen`, Ziel `mail:<EntryID>` (→ `outlook_kern.mail_panel`). Kein Mailtext im Feed.
- **Hilfsmittel:** Regel-Hinweise (`hilfsmittel_ende.hinweise`, jeder PC, `ki="ohne"`, Schlüssel `hilfsmittel:`,
  erledigt sobald weg) und Mail-Bezug (`hilfsmittel_mail:`; KI nennt betroffene Ausgaben – nur IDs aus der Eingabe –
  und das Datum). Die Rückgabe setzt nie die KI.
- `ki_feed.eintragen(..., erledigt_bereiche={Schlüssel-Anfang: Tag | None})`.

## Archiv für Meldungen (ab 4.14, `modern/meldungen_archiv.py`, `meldungen_archiv_ui.py`)

- Quellen: Nachrichten (`nachrichten_kern`), Neuigkeiten (Hauptprogramm `belegung/neuigkeiten.py` – Datei bleibt
  unverändert), KI-Meldungen (`ki_feed`). Einheitliche Sicht `Eintrag` (archiviert, seit, Grund).
- Von Hand: Nachricht `erledigt` bzw. KI `status` erledigt/verworfen; Neuigkeiten in der Zusatzdatei
  `importe/modern_meldungen_archiv.json` (`{"<quelle>:<id>": {am, von} | {zurueck: true, …}}`, je Standort).
- Automatisch (`auto_seit`, rein, beim Lesen): „gültig bis“ vor heute oder letzte Aktivität ≥ `auto_tage` Tage her;
  Nachrichten, die außer dem Absender niemand gelesen hat, nie. `zurueck` (Wiederherstellen) hält eine Meldung trotz
  Auto-Regel aktiv. Gemeinsam für den Standort, nicht je Person.
- Einstellungen `modern_archiv` {`auto_tage` (Standard 14, 0 = aus), `aufheben_tage` (Standard 90)} – nur Admin.
  Aufräumen: Nachrichten beim Schreiben, Neuigkeiten und Zusatzdatei im 15-Minuten-Takt (`aufraeumen`),
  KI-Meldungen bleiben so lange wie das Archiv.
- Gefiltert wird in `nachrichten_kern.offene`, `kern.neuigkeiten` (Glocke), `ki_feed.sichtbar`.

## Gästegruppen (ab 4.15, `modern/gruppen_kern.py`, `gruppen_ui.py`)

- Je Standort `importe/modern_gaeste_gruppen.json`: Gruppe {name, von, bis, personen, belegung einzeln|voll,
  zimmer [{zid, plaetze, stufe, ort}], plaetze [{platz, zimmer, schluessel, name}], kontingent}.
- Blockieren über ein Kontingent je Gruppe (`kontingent_kern`, Titel „Gästegruppe …“); benannte Betten gibt das
  Kontingent von selbst frei.
- `verteilen` (rein): Gästezimmer (Stufe 0), dasselbe Haus nach Etagen-Abstand zur Gästeetage (bei Gleichstand
  unterhalb zuerst; Goslar: 5. OG), dann andere Häuser; innerhalb nach Haus/Etage/Nummer, Tier-Zimmer zuletzt. Die
  Gästeetage kommt aus allen Zimmern (`gaesteetage_lage`), auch wenn sie voll ist. Nie: EMR-Zimmer, Tier-UG,
  Mieter-Haus, Bad über den Flur, unbewohnbar, nicht ganz frei.
- Namen: `namen_parsen` (Einfügen), `datei_lesen` (CSV ; , Tab, UTF-8/Windows-1252, .xlsx), `namen_uebernehmen`
  (alles geprüft, Fehler mit Zeilennummer, sonst nichts übernommen) → Gast in der Anreiseliste + Zuweisung.
- Regel-Ausnahme `_passt`: Gäste einer Gruppe dürfen in die Zimmer ihrer Gruppe (Gruppen-, DZ- und Belegt-Gründe
  durch das eigene Kontingent entfallen); für alle anderen gilt die Regel.

## Mieter-Kontakt (ab 4.15, `modern/mieter_kontakt.py`)

- E-Mail: Feld am Vertrag (Hauptprogramm); Telefon: `importe/modern_mieter_kontakt.json` {nr: {telefon}}.
- Prüfung beim Anlegen/Ändern (`email_pruefen`, `telefon_pruefen`: 6–20 Ziffern, + nur vorne);
  `tel_link` normalisiert (0… → +49…, 00… → +…). Liste: `seiten.kontakt_links`.

## Wasserhygiene und Grundreinigung (ab 4.16, `modern/internat_reinigung.py`, `internat_reinigung_ui.py`)

- Rein: `leer_phasen` (leer = kein Bett belegt/geplant; gesperrt zählt als leer), `spueltermine` (Beginn + Schwelle,
  dann alle Intervall Tage, solange leer; Rückblick 400 Tage), `wasserhygiene_zimmer` (je Monat, Ist ≤ heute,
  sonst Prognose), `grundreinigung_zeilen` (aus `zimmerplan.reinigungen`, nur Auszüge, Kontingent zählt nicht;
  Kategorie Gästezimmer/Mieter-Haus/Doppel/Einzel).
- `berechnen(stand, jahr, monat)` je Standort; `ablegen` (15-Minuten-Takt, Vormonat/laufend/nächster) →
  `importe/gr_internat_<Standort>.json` im gemeinsamen Ordner; `abgelegt`/`summen` für Kostenermittlung und
  `gebaeudereinigung_kern.abrechnung` (Spalten `wasserhygiene`, `grundreinigung`, in Netto; `internat_hinweis`).
- Einstellungen in `gr_einstellungen.json` (nur Admin über `einstellungen_speichern`):

| Schlüssel | Standard | Bedeutung |
|---|---|---|
| `wasserhygiene.schwelle_tage` | 7 | ab so vielen leeren Tagen wird gespült (1–365) |
| `wasserhygiene.intervall_tage` | 7 | danach alle … Tage (1–90) |
| `wasserhygiene.preis` | leer | € je Spülung (leer = nur Anzahl) |
| `wasserhygiene.flurbad_ausnehmen` | an | Zimmer mit Bad über den Flur nicht zählen |
| `grundreinigung.saetze.{einzel,doppel,gaeste,mieter}` | leer | € je Grundreinigung (leer = „Satz fehlt“) |
| `grundreinigung.zaehlweise` | `zimmer_tag` | oder `person` |
| `internat_abrechnung` | an | beides als Zeilen der Monatsabrechnung |

## Reinigung mit lokaler KI (ab 4.18, `modern/gr_ki.py`)

- Bereiche in `ki_kern.BEREICHE`: `reinigung_klassifizieren`, `reinigung_rueckmeldung` (Prüfung + Zusammenfassung).
- `klassifizieren` (Knopf im Ticket-Dialog, dieser PC braucht Ollama): Regel `kategorie_regel` + `stufe_vorschlag`
  zuerst; KI-Ergebnis nur bei Sicherheit ≥ 0,5; Regel „kritisch“ (Sanitär) bleibt. Ticket-Feld `kategorie`
  (`KATEGORIEN`, leer erlaubt).
- `rueckmeldungen_pruefen` (Rechen-PC, `ki_feed.takt`): Formular-Antworten „angenommen/erledigt“ mit Freitext der
  letzten 7 Tage, höchstens 5 je Lauf, reserviert unter der Sperre (`nachricht["ki"]`). Rückfrage/Widerspruch zu
  „erledigt“ → `rm_pruefen` (`quelle="ki"`); der Ticket-Status wird nie geändert.
- `zusammenfassen` (Knopf im Ticket): Verlauf mit Rollen statt Namen (`verlauf_daten`), Zwischenspeicher je Stand.
- Ab 4.19: `malus_entwurf(rid)` (nur `vorgesetzt`, Bereich `reinigung_malus`): Daten ohne Namen und Beträge
  (`malus_daten`), Code muss im aktiven Katalog stehen (oder „KEIN“), Bezüge nur Reklamation/Ticket aus der Eingabe,
  jede Zahl der Begründung muss in der Eingabe stehen; füllt nur den Dialog. `haeufungen` (rein, Zählungen) +
  `analyse` (Bereich `reinigung_analyse`, nur `vorgesetzt`): Belege = Kennzahl-Schlüssel, Zahlen nur aus Kennzahlen.

## Tierzimmer-Unterlagen (ab 4.20, `modern/tierzimmer_kern.py`, `tierzimmer_ui.py`, `tn_kontakt.py`)

- **Vorlage:** `<gemeinsamer Datenordner>/Vorlagen/Tierzimmer/Unterbringung_mit_Tier.docx` (`netz_kern.basis()`,
  gilt für alle Standorte). Hochladen nur über Einstellungen → Allgemein (`vorlage_setzen`, prüft DOCX mit
  FORMTEXT-Feldern). Das echte Dokument (mit Namen der Standortleitungen) kommt **nie** ins Repo; Tests bauen eine
  synthetische Mini-Vorlage.
- **Befüllen** (`befuellen`, rein, ohne lxml): je `<w:tr>` die Beschriftung der Zelle ohne Feld (`norm`: klein, ohne
  `:`/`*`) → erstes FORMTEXT-Feld der Zeile; ersetzt wird nur das Feldergebnis zwischen `separate` und `end`, das
  Feld bleibt. `TN-ID:` (Kopf-/Fußzeile, Dokument) bekommt die TN-Nummer, `{{MITARBEITER}}` = angemeldetes Konto
  (`benutzer_kern.anzeige()`). Alle anderen Archivteile byte-gleich.
- **Mapping** (Einstellung `modern_tierzimmer.mapping`, {normierte Beschriftung: Quelle aus `QUELLEN`}), Standard
  `STANDARD_MAPPING`: „name, vorname“→name, „maßnahme“→massnahme, „unterbringungszeitraum“→zeitraum,
  „unterbringung in“→zimmer. Alles andere (Tier, Gewicht, Chip, Notfallperson, Nachweise, Unterschriften) bleibt leer.
- **Mail-Vorlagen** `VORLAGE_A` (Erstversand) / `VORLAGE_B` (Erinnerung), Platzhalter `{{Vorname}}`, `{{Nachname}}`,
  `{{Zimmernummer}}` (`mail_text`); in den Einstellungen änderbar (`mail_a`/`mail_b` = [Betreff, Text]).
- **Auslöser:** Hook auf `zimmerplan.zuweisungen_speichern` (`installieren()` in `kern.py`) → `zuweisung_pruefen`:
  Tierzimmer → erzeugen bzw. bei Zimmerwechsel/fehlender Vorlage neu vorbefüllen (solange offen); kein Tierzimmer →
  „entfällt“. Takt `abgleichen` in `oberflaeche._melde_takt`: nur Anreisen ab heute (oder schon bekannte), Auszüge →
  „entfällt“.
- **Daten** je Standort `importe/modern_tierzimmer.json` {schluessel: {name, zimmer, von, bis, status, datei,
  datei_unterschrieben, erstversand, erinnerungen[iso], verlauf[{status, zeit, wer, notiz}], fehlt}}; Dateien in der
  Teilnehmer-Akte (`_ablegen`: vorbefüllt überschreibt, Upload bekommt „ (2)“). E-Mail der Teilnehmenden
  `importe/modern_tn_kontakt.json` (`tn_kontakt.email_setzen`, geprüft mit `mieter_kontakt.email_pruefen`).
- **Status:** `vorbefuellt` → `ausgehaendigt` (Erstversand per Outlook ohne Entwurf, oder „Als ausgehändigt
  markieren“) → `unterschrieben` (Upload); `zuruecksetzen`. Rechte: `anreisen` (Einstellungen/Vorlage:
  `einstellungen`).
- **Versand** `senden(schluessel, art, sender=None)`: `outlook_senden` (klassisches Outlook, Anhang, Absender-Postfach,
  optional nur Entwurf). Grund mit „Outlook“ → `.eml` (`eml`, `X-Unsent: 1`, DOCX-Anhang) als Download, Erstversand
  dann ohne Statuswechsel; andere Gründe → Fehler. Ohne Adresse: ValueError, Knöpfe gesperrt.
- **Cockpit:** `kern.tierzimmer_karte` (`offen()`: offene Datensätze, Frist `hinweis_tage` ab Erzeugung, Anreise in
  ≤ 3 Tagen = `bald`/dringend); Detail `tierzimmer_ui.cockpit` in `seite_heute.detail_fuellen`. Box in der Akte über
  `mieter_akte_ui.akte_panel(oben=…)`.

## Reinigungskosten und Schnittstelle Internat ↔ Gebäudereinigung (ab 4.22)

- **Schnittstelle** `modern/reinigung_austausch.py`: Ordner `<gemeinsamer Datenordner>/austausch_reinigung/`, jede
  Seite schreibt nur ihre Dateien, atomar (`_atomar`), mit Kopie unter `<lokaler Ordner>/austausch_reinigung/`.
  `lesen(name, pruefer)` → `Gelesen(daten, erzeugt, quelle "aktuell"|"kopie"|"", fehler)`, nie eine Ausnahme;
  `alter_text`, `veraltet` (> `VERALTET_STUNDEN` = 24).
  - `plan_<ST>.json` (Internat → GR, `PLAN_SCHEMA` „innternat.reinigung.plan/1“): `posten` [{id, art
    grundreinigung|wasserhygiene, standort, zimmer, zimmer_kurz, datum, menge, kategorie, leer_seit, prognose}],
    Kennung `posten_id` = `GR|GS|<Zimmer>|<Datum>` bzw. `WH|…` – ohne Namen, ohne Preise.
    `internat_reinigung.plan_ablegen` im 15-Minuten-Takt (`ablegen`); Monate außerhalb des Fensters bleiben bis
    13 Monate zurück (`monate_zurueck`).
  - `rueckmeldung.json` (GR → Internat, `RUECK_SCHEMA` „innternat.reinigung.rueckmeldung/1“):
    `gr_austausch.rueckmeldung_bauen` – erledigt [{posten_id, status erledigt|entfallen, am, rolle}],
    turnus {Monat: {ST: {betrag, raeume, gebaeude[]}}}, sonder (erledigte Tickets: erledigt, abnahme, preis,
    kategorie), abzuege (wie `gr.abrechnung`), malus (über `gr_malus.fuer_abrechnung`, nur freigegeben).
    `pruefen_rueck` lehnt jede Datei mit nicht freigegebenem Malus ab. Geschrieben im 5-Minuten-Takt (`qr_ui`) und
    nach `planleistung_setzen`.
  - `abschluss/<JJJJ-MM>_<ST>.json`: eingefrorene Aufstellung je Standort (4.27, siehe dort; bis 4.26 je Monat eine
    Datei `<JJJJ-MM>.json`, wird weiter gelesen).
- **Bestätigen** (GR): `vorgaenge.planleistungen` {Kennung: {status, am, wer, rolle}}, `gr_austausch.planleistung_setzen`
  (Nutzer), Oberfläche `gr_austausch_ui.panel` (Tickets → „Planleistungen Internat“).
- **Rechnung** `modern/reinigungskosten_kern.py` (rein: `rechnen`): Gesamt = Turnus + Grundreinigung + Wasserhygiene
  + Sonder − Abzüge − Malus. Planleistung: bestätigt erledigt → zählt (ohne Satz „satz_fehlt“), entfallen → 0,
  vergangen unbestätigt → „offen“, künftig → „prognose“ (`nur_bestaetigt` aus: vergangene zählen). Sonder: im Monat
  von `erledigt`, Preis am Ticket sonst Pauschalsatz je Kategorie/Standard, ohne Abnahme „ok“ → „abnahme“
  (`sonder_nach_abnahme`). Malus nur `status == "freigegeben"` und `abrechnungsmonat == Monat`. Decimal, je Zeile
  auf Cent. Nachträge: siehe „Abschluss je Standort“ (4.27).
  `aufstellung(monat, standorte)` liest Abschluss oder die Austauschdateien; `excel`.
- **Kostensätze** `importe/modern_reinigungskosten.json` im gemeinsamen Ordner (`saetze`, `saetze_setzen` nur Admin):
  {wasserhygiene {schwelle_tage, intervall_tage, preis, flurbad_ausnehmen}, grundreinigung {saetze je Kategorie,
  zaehlweise}, sonder {standard, je_kategorie}, nur_bestaetigt, sonder_nach_abnahme}. Ohne Datei: Werte aus
  `gr_einstellungen.json` (4.16). `internat_reinigung.einstellungen()` ohne Argument liest dieselben Sätze.
- **Oberfläche**: `reinigungskosten_ui` als Ansicht `("reinigung", "kosten")` (Menü Reinigung → Kosten); die GR-Abrechnung
  zeigt dieselbe Aufstellung (`gebaeudereinigung_ui.daten` legt `a.daten["auf"]` an).

## Gästegruppen in der Anreise (ab 4.22)

- `kern.anreisen` → `gruppen_anreisen`: je Gruppe (`gruppen_kern.anreisetage`) am Anreisetag; Plätze ohne Namen
  zählen als Personen und als zugeteilt (Kontingent hält die Zimmer). Gäste mit Namen stehen als Personen drin.
- `anreisen_kern._mit_gruppen`: Anreiseliste, Schlüsselliste, Zimmerschilder und Excel bekommen
  `gruppen_kern.platzhalter_zuteilungen` („<Gruppe> – Platz n (Name folgt)“ mit Zimmer). `gruppen_ui.anreise_hinweis`
  über der Liste der Anreise.

## Auswertung → Belegung vs. RIOS (ab 4.22.1)

- „Im Schnitt belegt“ = `datenstand.verlauf` (Belegungs-Pivot „Reha“ + Einträge netto/brutto), Durchschnitt über den
  Zeitraum, Personen – **nicht** der Gebäudeplan. RIOS „Zimmerbelegung“ = Zimmer mit ≥ 1 Person am Tag.
- Vergleichszahl `gebaeudeplan_pruefung.rios_zahl(schluessel, tag)` (liest den Gebäudeplan im Ordner jedes Standorts,
  `standort_kern._lokal.ordner` kurz umgesetzt), Karte `seite_auswertung._gebaeudeplan_kpi`.

## KI-Assistent – Schnellauskunft (ab 4.23, `modern/assistent_ui.py`, `assistent_verlauf.py`)

- `seite_assistenz._fragen` → `assistent_ui.zeichnen`; Antworten weiter über `seite_assistenz._antwort` (erst
  `belegung.assistent.Assistent` aus den Daten, sonst das eingestellte KI-Backend) – Folgefragen (`vorschlaege`) werden
  gespeichert und als Chips gezeigt. Schnellzugriff (`schnellzugriff`) nur mit Fragen, die der Assistent versteht.
- Verläufe: `<lokaler Ordner>/assistent_verlauf.json` {„konto:<kennung>“ | „pc“: [Gespräch]} – nie im gemeinsamen
  Ordner; `MAX_GESPRAECHE` 50 (Angeheftete zuletzt verdrängt), `MAX_NACHRICHTEN` 40.
- CSS-Präfix `m-ka-` (`assistent_ui.CSS`, in `oberflaeche` geladen). Der Team-Chat nutzt `section.m-chat` – nie
  wieder eine bloße Klasse `.m-chat` fest positionieren.

## Reinigungskosten – Regeln ab 4.24

- Grundreinigung-Planleistungen tragen `grund` (Auszug | Vorbereiten | Grund von Hand) und `internat_erledigt`
  (`internat_reinigung._internat_erledigt`: Schlüssel `Zimmer|Tag` aus `belegung.reinigungsliste.erledigt()`; vor
  „seit“ gilt erledigt, außer „!Schlüssel“). Zählt bei GR-„erledigt“ oder `internat_erledigt`; GR-„entfallen“ geht vor.
  `berechnen` nimmt die von Hand eingetragenen Reinigungen mit (`zp.reinigungen` ohne `manuell=[]`).
- Wasserhygiene: `wh_laut_plan` (Standard an) – vergangene Termine zählen; Posten tragen `kategorie` „gaeste“,
  Satz `wasserhygiene.preis_gaeste` (leer = `preis`).
- Seite: `a.rk_standort` (Kurzname oder „alle“), Auswahlfeld statt Umschalter.

## Unterhaltsreinigung (ab 4.25)

- Zimmer: `internat_reinigung.unterhalt_wochen` (rein) – je Kalenderwoche, deren Montag im Monat liegt, wenn eine
  Belegung (belegt/geplant, auch Kontingent) die Woche berührt; keine Woche mit Grundreinigungs-Tag. `Monat.uh`,
  Planleistung `art="unterhalt"`, Kennung `UH|ST|Zimmer|Montag`; zählt laut Plan (vergangen), GR-„entfallen“ → 0.
  Satz `unterhalt.satz` (ein Satz). GR-Panel „Planleistungen“ zeigt sie nicht. Ab 4.25.1 ohne Mieter: Zimmer der
  Kategorie „mieter“ und Belegungen mit `zp.belegung_gruppe == "Mieter"` (`_ohne_mieter`) zählen nicht.
- Liegenschaft: `gr_austausch.rueckmeldung_bauen(zimmer_rg=…)` lässt Räume der Zimmer-Raumgruppen aus dem Turnus;
  `reinigungskosten_kern.zimmer_raumgruppen` (eingestellt `zimmer_raumgruppen` oder Bezeichnung zimmer/wohn/apartment).
- Block-Reihenfolge `BLOECKE`: turnus (Liegenschaft), unterhalt (Zimmer), grundreinigung, wasserhygiene, sonder,
  abzuege, malus.

## Rechnungsprüfung (ab 4.30, `rechnung_lesen.py`, `rechnungspruefung_kern.py`, `rechnungspruefung_ui.py`)

- `rechnung_lesen.lesen(pfad)` → `Rechnung`: XML (CII/UBL, auch aus der PDF) genau; PDF/Excel über `zeilen_lesen`
  (Betrag am Zeilenende, Menge × Einzelpreis = Summe, Summenzeilen `_SUMME`). Mit echter Rechnung noch nicht erprobt.
- `vergleichen(auf, positionen)` (rein) gegen `reinigungskosten_kern.aufstellung`, Vorzeichen: Abzüge/Malus negativ;
  Pseudo-Block `uh_alle` fasst turnus + unterhalt zusammen.
- Ablage `importe/gr_rechnungen.json` {rechnungen, zuordnung}, Originale `Reinigungsrechnungen/`. Entwurf in
  `a.rk_rechnung`. Echte Rechnungen nie ins Repo.

## Zweite Sicherung (ab 4.29, `modern/zweitsicherung_kern.py`, `zweitsicherung_ui.py`)

- Eigener Takt `oberflaeche._zweitsicherung_takt` (10 Minuten) → `pruefen()` → `sichern()`; Vermerk `laeuft` unter der
  Sperre, damit nur ein PC packt. Einstellung und Stand in `importe/modern_zweitsicherung.json`.
- Ablauf: lokal packen (JSON unter der Schreibsperre), als `.teil` kopieren, `pruefen_zip`, umbenennen, aufräumen.
- `problem()` (rein) entscheidet über die Cockpit-Karte `kern.zweitsicherung_karte` (nur Administratoren).
- In der ZIP liegt alles unter `Daten/`; `Sicherungen` und Programmteile (`netz_kern.ist_programmteil`) bleiben draußen.

## Raumbuch-Stände (ab 4.28)

- `importe/gr_raumbuch_staende.json` {staende: [{ab, raeume, raumgruppen, svs, gemerkt}]}: der Stand galt für die Monate
  VOR `ab`; ab dem letzten `ab` gilt `gr_raumbuch.json`. `gr.turnus_stand(monat, staende, rb, einst)` wählt aus –
  benutzt in `gr_austausch.rueckmeldung_bauen(staende=…)` und `gr.abrechnung`.
- Jede kostenwirksame Änderung (Import, Turnus, Status, `svs`) ruft vor dem Schreiben `gr._stand_merken`; `ab` leer =
  laufender Monat, `gr.BERICHTIGEN` = nichts aufheben. Neue Schreibwege auf RAUMBUCH müssen das auch tun.
- `netz_kern._abschluesse_sichern`: Tagessicherung kopiert `austausch_reinigung/abschluss` mit; `wiederherstellen` holt sie zurück.
- `_nachtraege` nimmt Abzüge mit (`_abzug_zeile`).
- 4.28.1: Rückmeldung `abzuege_entfallen` [{id, standort, am, grund}] (ausdrücklich, nie aus dem Fehlen geschlossen);
  `_gutschriften` bucht je abgerechnetem Abzug einmal `<id>|Gutschrift` mit negativem Betrag in den nächsten offenen Monat.

## Abschluss je Standort und Preisstände (ab 4.27)

- `rk.abschluesse()` → {Monat: {ST: Aufstellung}}; `abschliessen(monat, standorte)` schreibt je Standort eine Datei,
  Standorte ohne Planleistungen des Monats bleiben offen; `abschluss_aufheben(monat, st)` (Admin) teilt eine alte
  gemeinsame Datei auf und verweigert, wenn ein späterer Abschluss Nachträge aus dem Monat enthält.
- `aufstellung` mischt eingefrorene und frische Standorte; `Aufstellung.geschlossen` {ST: {am, von}},
  `abgeschlossen` nur, wenn alle gezeigten zu sind.
- `_nachtraege`: Ziel ist je Standort der nächste nicht abgeschlossene Monat; `schon` prüft alle Abschlüsse des
  Standorts – jede Kennung wird genau einmal abgerechnet. Preis = Leistungsmonat (`sz_fuer`).
- Sätze-Datei: oben der Stand „anfang“, dazu `preisstaende` [{ab: JJJJ-MM, preise}] (`preise_von`). `saetze(monat)`
  liefert die im Monat gültigen (leer = heute) mit `ab`; `saetze_setzen(werte, ab)`; Regeln sind nie zeitabhängig.
  Schreiben nur über `_saetze_schreiben` (behält `vorgabe_id` und Stände).

## Mieter-Grundreinigung (ab 4.26.3)

- `ir.grundreinigung_zeilen`: Kategorie „mieter“ nur mit Auszug oder von Hand – Vorbereiten fällt weg (Vorgabe des
  Nutzers: Mieter reinigen selbst, Grundreinigung nur nach dem Auszug). Mieter-Satz bleibt bewusst leer.

## Kostensätze-Vorgabe im Paket (ab 4.26.2)

- `rk.vorgabe_uebernehmen()` liest `modern_ui/vorgaben/reinigungskosten.json` ({id, grundreinigung.saetze,
  wasserhygiene{stundensatz, minuten}, unterhalt.satz}) – im Melde-Takt (`oberflaeche._melde_takt`).
- Nur leere Sätze, je `id` einmal (`vorgabe_id` in der Sätze-Datei; `saetze_setzen` behält sie).
- Die Datei enthält echte Preise: **nie committen** (`modern_ui/.gitignore`). Sie wird nur beim Paketbau per
  `paket_bauen.bauen(..., zusatz={"Programm/modern_ui/vorgaben/reinigungskosten.json": …})` beigelegt; die Werte
  entstehen lokal aus der Kalkulationsmappe (`kalkulation_import.lesen`).

## Fehlende Kostensätze (ab 4.26.1)

- `rk.fehlende_saetze(auf)` → `[(Satz-Text, Anzahl)]` aus den Zeilen ohne Betrag (gleiche Regel wie `auf.fehlt`,
  `_ohne_satz`); `Zeile.kategorie` (Zimmerart bzw. Sonder-Kategorie) – alte Abschlüsse ohne das Feld bleiben lesbar.
- UI: `reinigungskosten_ui._fehlende_saetze` ersetzt den allgemeinen Hinweis „Für einige Leistungen fehlt …“ durch
  eine Liste mit Knopf zu `saetze_panel` (dort oben der Import aus der Kalkulationsmappe, nur Admin).
- Die echten Vertragspreise gehören nie ins Repo – sie werden beim Nutzer per Import gespeichert
  (`importe/modern_reinigungskosten.json` im gemeinsamen Ordner).

## Kalkulationsmappe → Kostensätze (ab 4.26, `modern/kalkulation_import.py`)

- `lesen(pfad, standort)`: Blätter „Sonderleistungen Los …“ (Spalte B Leistung, D Preis; Blatt mit dem
  Standortnamen in den ersten 6 Zeilen zuerst): `grund` (Auszug/vor Einzug), `betten`, `service`, `wh_stunde`
  (Wasserhygiene €/h). Unterhalt: Blätter „<Standortname> … R“, Raumgruppe beginnt mit „B1“, ohne Status:
  Ø (Fläche ÷ LKZ × SVS) je Zimmer, Spalten über `gebaeudereinigung_kern.COL`.
- `saetze_werte`: einzel/doppel = grund, gaeste = grund + betten + service, mieter unverändert; Wasserhygiene
  `stundensatz` + `minuten` → `preis` (`internat_reinigung.wh_norm`); `unterhalt.satz` = Ø.
- `internat_reinigung.betrag_text`: bis 4 Nachkommastellen, mindestens 2; `reinigungskosten_kern.r2` ROUND_HALF_UP.
- Echte Mappe nie ins Repo; Tests bauen eine erfundene Mappe.

## Oberfläche und Menü (ab 5.0, `seitenmenue.py`, `seitenmenue_ui.py`, `gestaltung.py`)

- Seitenleiste: höchstens sechs Punkte, höchstens eine Tab-Ebene. Jede Ansicht hat genau einen Ort in `seitenmenue.HAUPT` bzw.
  `PROGRAMME`; Unteransichten einer Seite stehen in `GEHOERT_ZU`. Nicht erlaubt = ausgeblendet (`menue()`), nie ausgegraut.
- Je Ansicht EINE gefüllte Hauptaktion (rechts), Seltenes unter „Mehr“. Neue Seiten aus den Bausteinen in `gestaltung.py`
  (`seite, werkzeuge, karte, abschnitt, tafel, chips, menueknopf, hinweis`), Abstände `--a1…--a6`, Rand 24 px, Farben aus dem Theme.
- `design["navigation"]`: `neu` (Standard) oder `band`. Das Menüband (`menueband*.py`) ist ab 5.1 eine dauerhafte Auswahl: Jede neue Ansicht muss in BEIDEN Menüs stehen. Seine
  `ausfuehren()`-Aktionen nutzt auch das neue Menü.

## Preisliste und Erlöse (ab 5.0, `tarife_kern.py`, `tarife_ui.py`)

- `RevenueRate` (category, label, amount, unit, validFrom), `Ausnahme` (customRate, isBillable, Tarif, Beistellbett). Datei
  `importe/modern_tarife.json` je Standort. Der Preis gilt je Nacht nach „gültig ab“; ein neuer Preis ändert alte Nächte nicht.
- Echte Preise nie ins Repository: nur im Paket über `vorgaben/tarife.json` (git-ignoriert), einmalig übernommen je `id`.
- Kein Preis → Nacht zählt nicht und wird gemeldet. Kein USt-Satz → brutto und gemeldet.

## Kennzahlen (ab 5.0, `leitung_kern.py`, `seite_leitung.py`)

- Quote = belegte ÷ nutzbare Zimmernächte (gesperrte nicht, Abreisetag nicht). Fehlende Aufzeichnung = `None` → „keine Daten“, nie 0.
- Trend der Erlöse nur für abgeschlossene Zeiträume mit vollständigen Preisen.

## Reinigungskosten-Export (ab 5.0, `reinigung_auftraege.py`, `reinigungskosten_bericht.py`)

- Auftragsbuch `austausch_reinigung/auftraege_<ST>.json`: feste Nummern, Entfallenes wird storniert statt gelöscht.
- `export(b, "xlsx"|"csv"|"pdf")`, Name `Reinigungskosten_YYYY-MM.xlsx`. CSV schützt vor Formeln in Zellen.

## Wichtige E-Mails (ab 5.0, `postfach_kern.py`, `postfach_ui.py`, `msg_lesen.py`)

- Quellen in dieser Reihenfolge: klassisches Outlook (COM, nur lesen) → Reserve-Ordner (`.msg`/`.eml`) → letzter Stand (nur auf
  diesem PC, ohne Mailtext). `laden()` wirft nie.
- Einrichtung: Einstellungen → Allgemein, Outlook-Ordner (`modern_outlook_vorschau`) und Regeln (`postfach_regeln`: Tickets,
  Zimmer, Personen, Stichwörter, Ordner; Absender immer/nie in `postfach_absender`). „nie“ hat Vorrang.
