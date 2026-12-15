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
