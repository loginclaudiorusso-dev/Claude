# QR-Meldungen über Power Automate – Anleitung (Stand 1.86)

**Warum:** Die Forms-Excel-Datei auf dem PC wird nur aktualisiert, wenn OneDrive sie synchronisiert, und das passiert
oft nicht. Darum schickt Power Automate jetzt **je Antwort eine Mail mit festem Aufbau**. Eine Outlook-Regel legt
diese Mails in einen eigenen Ordner. INNternat liest **nur diesen Ordner** alle 5 Minuten. Es verschiebt, löscht oder
markiert dabei nichts. Ihr Posteingang bleibt dadurch sauber.

Dauer: etwa 15 Minuten. Sie brauchen das Formular mit den Fragen „Zimmer“, „Code (bitte nicht ändern)“,
„Was ist betroffen?“, „Wie dringend?“ und „Beschreibung“.

**1.81 – die zwei Auswahlfragen im Formular** (in Forms: „+ Neu hinzufügen“ → „Auswahl“, eine Antwort):

- **„Was ist betroffen?“** – Antworten: Wasser / Sanitär (Dusche, WC, Waschbecken) · Heizung · Strom / Licht /
  Steckdose · Fenster / Rollo · Tür / Schloss / Schlüssel · Möbel / Bett / Matratze · Schimmel / Feuchtigkeit ·
  Ungeziefer · Rauchmelder piept / fehlt · Sauberkeit / Geruch · Sonstiges
- **„Wie dringend?“** – Antworten: Sofort – es geht nicht mehr (z. B. Wasser läuft, kein Strom, Tür geht nicht zu) ·
  Bald – in den nächsten Tagen · Kann warten

**1.86 – freiwillig: Rückmeldung per E-Mail** (in Forms: „+ Neu hinzufügen“ → „Text“, **nicht** „Erforderlich“):

- **„Rückmeldung an (E-Mail, freiwillig)“** – Untertitel: „Wenn Sie wissen möchten, wann es erledigt ist. Wir nutzen
  die Adresse nur für diese Rückmeldung.“ Ohne Angabe bleibt die Meldung anonym.

Jede Meldung bekommt in INNternat eine **laufende Nummer** (Nr. 1, 2, 3 …). Mit Adresse schickt INNternat auf Knopfdruck
eine fertige Outlook-Mail „Ihre Meldung Nr. 42: in Bearbeitung / erledigt“ (ohne Namen). Ohne Adresse: Aushang „Stand
der Meldungen“ (Pforte/Flur) oder Rückmeldezettel ins Zimmer – beides unter QR-Meldungen → „Rückmeldung“.

„Sofort“ erscheint im Cockpit als dringend; „Rauchmelder“ ist immer dringend. Die Kategorie gibt die Mangelart vor –
ein genauerer Hinweis in der Beschreibung (z. B. „Toilette verstopft“ → Abfluss) gewinnt.

**Voraussetzung:** auf dem PC, der einliest, das **klassische Outlook** (nicht „Neues Outlook“ – dort fehlt die
Schnittstelle). In INNternat öffnen Sie alles Nötige unter **Verwaltung → Automatisierung** (gleiches Fenster wie
**Zimmer & Haus → QR-Meldungen → „Einrichten & Etiketten“**).

## Teil 0 – Formular-Link in INNternat (falls noch nicht geschehen)

**So funktioniert der Code:** Niemand tippt ihn ein. INNternat gibt jedem Zimmer einen festen 5-stelligen Code
(z. B. `K7MPX`) und setzt ihn beim Drucken – zusammen mit der Zimmernummer – in den Link des QR-Etiketts. Beim
Scannen trägt Forms beide Werte selbst ein; der Gast füllt nur „Was ist betroffen?“, „Wie dringend?“ und die
Beschreibung aus. Ändert jemand die Zimmernummer, erkennt INNternat am Code das richtige Zimmer.

**Häufiger Stolperstein:** In der **Bearbeitungsansicht** von Forms (dort, wo Sie Fragen anlegen) kann man keine
Antworten eintragen – das Feld „Ihre Antwort eingeben“ ist dort grau. Die Platzhalter trägt man in einer eigenen
Ansicht ein:

1. In Forms das Formular öffnen und **oben rechts** auf **„…“** klicken (nicht die drei Punkte an einer einzelnen
   Frage) → **„Vorausgefüllte URL abrufen“**. (Steht der Punkt dort nicht, unter **„Antworten sammeln“** nach
   „Vorausgefüllter Link“ sehen.) Das Formular öffnet sich jetzt so, wie ein Gast es sieht – hier kann man schreiben.
   Bei „Zimmer“ `ZIMMER` und bei „Code (bitte nicht ändern)“ `CODE` eintragen (Großbuchstaben) →
   **„Vorausgefüllten Link abrufen“** → **Kopieren**.
2. In INNternat **Verwaltung → Automatisierung** öffnen, unter **„1 · Formular-Link“** einfügen und speichern. Danach
   lassen sich dort die Etiketten mit QR-Code je Zimmer drucken.
   Die Meldung muss lauten: „jedes Etikett trägt Zimmernummer und Prüfcode“.
3. Empfehlungen für die Frage „Code“: **„Erforderlich“ ausschalten** (alte Etiketten ohne Code könnten sonst nicht
   absenden) und die Frage **„Code (bitte nicht ändern)“** nennen. Beide Fragen müssen **Textfragen** sein – nur die
   lassen sich vorausfüllen. Die Namen „ZIMMER“ und „CODE“ als Fragetitel erkennt INNternat auch.
4. Etiketten neu drucken, alte abnehmen. **Test:** ein neues Etikett scannen – im Feld „Code“ steht ein Wert wie
   `K7MPX`, nicht das Wort „CODE“.

---

## Teil 1 – Flow anlegen (einmalig)

1. Öffnen Sie **make.powerautomate.com** und melden Sie sich mit Ihrem Dienstkonto an.
2. Klicken Sie links auf **„+ Erstellen“** und dann auf **„Automatisierter Cloud-Flow“**.
3. Füllen Sie die Felder aus:
   - **Flowname:** `INNternat QR-Meldung`
   - **Trigger:** suchen Sie „Forms“ und wählen Sie **„Wenn eine neue Antwort übermittelt wird“** (Microsoft Forms).
   - Klicken Sie auf **„Erstellen“**.
4. Wählen Sie im Trigger bei **„Formular-ID“** Ihr Mängel-Formular aus der Liste.

### Schritt 2 – Antwort holen
5. Klicken Sie auf **„+ Neuer Schritt“** und suchen Sie „Forms“. Wählen Sie **„Antwortdetails abrufen“**.
6. Füllen Sie die Felder aus:
   - **Formular-ID:** dasselbe Formular wie im Trigger.
   - **Antwort-ID:** Klicken Sie ins Feld, dann im Blitz-Menü (dynamische Inhalte) auf **„Antwort-ID“**.
   - Falls Power Automate dabei selbst ein „Auf alle anwenden“ um den Schritt legt: Das ist in Ordnung, alles Weitere
     kommt dann innerhalb dieses Rahmens.

### Schritt 3 – Mail schicken
7. Klicken Sie auf **„+ Neuer Schritt“** und suchen Sie „Outlook“. Wählen Sie **„E-Mail senden (V2)“**
   (Office 365 Outlook).
8. **An:** die Adresse des Postfachs, in dem INNternat lesen soll. Meist ist das Ihre eigene Adresse oder die des
   Internatsdienstes.
9. **Betreff:** Tippen Sie `INNternat-QR | `. Fügen Sie dann aus dem Blitz-Menü die Antwort auf **„Zimmer“** ein,
   tippen Sie ` | ` und fügen Sie die Antwort auf **„Code (bitte nicht ändern)“** ein.
   Ergebnis: `INNternat-QR | [Zimmer] | [Code (bitte nicht ändern)]`
10. **Text:** Schreiben Sie genau diese Zeilen, jede in eine eigene Zeile. Die Teile in eckigen Klammern sind
    dynamische Inhalte aus dem Blitz-Menü:

```
INNTERNAT-QR
ID: [Antwort-ID]
Zeit: [Übermittlungszeit]
Zimmer: [Zimmer]
Code: [Code (bitte nicht ändern)]
Art: [Was ist betroffen?]
Dringlichkeit: [Wie dringend?]
Kontakt: [Rückmeldung an (E-Mail, freiwillig)]
Beschreibung: [Beschreibung]
ENDE
```

    - Die Wörter vor dem Doppelpunkt müssen genau so heißen. Groß- und Kleinschreibung ist egal.
    - Heißen Ihre Fragen etwas anders, nehmen Sie trotzdem die passenden Antworten. Nur die linken Wörter bleiben
      fest.
    - Hat das Formular keine Frage „Was ist betroffen?“ (früher „Art des Problems“), lassen Sie die Zeile `Art:` leer.
    - 1.86: Die Zeile `Kontakt:` ist neu. Ohne die Frage „Rückmeldung an …“ lassen Sie sie leer stehen.
    - 1.81: Die Zeile `Dringlichkeit:` ist neu. Ohne die Frage „Wie dringend?“ lassen Sie sie leer stehen – dann
      entscheidet wie bisher die Mangelart, ob eine Meldung dringend ist.
11. Klicken Sie oben rechts auf **„Speichern“**.

### Schritt 3 ohne Office-365-Outlook-Verbindung (Variante B)
Wenn Power Automate für „E-Mail senden (V2)“ eine **Office 365 Outlook-Verbindung** verlangt, die es bei Ihnen nicht
gibt, nehmen Sie stattdessen den Baustein **„Mail“** von Microsoft. Er braucht **keine Anmeldung und kein Postfach** –
die Mail kommt vom Absender *Microsoft Power Automate* (flow-noreply@microsoft.com).

7b. Klicken Sie auf **„+ Neuer Schritt“** und suchen Sie **„E-Mail-Benachrichtigung“** (englisch: „Send an email
    notification“). Wählen Sie **„E-Mail-Benachrichtigung senden (V3)“** mit dem Symbol **„Mail“** (blauer Umschlag) –
    **nicht** „Office 365 Outlook“.
8b. **An**, **Betreff** und **Text** füllen Sie genau wie oben in 8–10 (Betreff `INNternat-QR | …`, Text mit den
    Zeilen `INNTERNAT-QR` … `ENDE`). Jede Zeile mit Enter beenden.
9b. Speichern, testen wie in Teil 2. In der Outlook-Regel (Teil 3) bleibt die Bedingung **Betreff enthält
    „INNternat-QR“** – der Absender spielt keine Rolle.

Gut zu wissen: Diese Benachrichtigungen schickt Microsoft – höchstens etwa 100 am Tag, für QR-Meldungen genug. Landet
die erste im Junk-Ordner: Rechtsklick → **Junk-E-Mail → Absender nie sperren**. Ist auch dieser Baustein gesperrt
(Hinweis „durch Richtlinie zur Verhinderung von Datenverlust blockiert“ oder Fehler **401 „The Mail connector is
currently restricted for new tenants“**), nehmen Sie Variante C.

### Schritt 3 ganz ohne Mail: Datei in OneDrive (Variante C, ab 1.44)
Für Firmenkonten, in denen **weder Office 365 Outlook noch der Mail-Baustein** freigegeben ist. Power Automate legt je
Antwort eine kleine Textdatei in einen OneDrive-Ordner. OneDrive holt sie auf den PC, INNternat liest den Ordner.
**Outlook wird dafür nicht gebraucht, Teil 3 entfällt.**

C1. Einmalig: Öffnen Sie im Explorer Ihren **OneDrive-Ordner** (links „OneDrive – <Firma>“) und legen Sie einen
    neuen Ordner **`INNternat-QR`** an. Rechtsklick auf den Ordner → **„Immer auf diesem Gerät beibehalten“**.
C2. Im Flow: Löschen Sie den Mail-Schritt (die drei Punkte „…“ am Schritt → **„Löschen“**).
C3. **„+ Neuer Schritt“**, suchen Sie **„OneDrive for Business“** und wählen Sie **„Datei erstellen“**. Melden Sie
    sich bei der Nachfrage mit Ihrem Dienstkonto an.
C4. Füllen Sie die Felder aus:
    - **Ordnerpfad:** auf das Ordnersymbol klicken und **`/INNternat-QR`** wählen.
    - **Dateiname:** tippen Sie `qr-`, fügen Sie aus dem Blitz-Menü **„Antwort-ID“** ein und tippen Sie `.txt`.
      Ergebnis: `qr-[Antwort-ID].txt`
    - **Dateiinhalt:** dieselben Zeilen wie oben in Schritt 10 (`ID:` … `ENDE`; die erste Zeile `INNTERNAT-QR`
      darf hier fehlen). Beenden Sie jede
      Zeile mit Enter. Die Teile in eckigen Klammern kommen aus dem Blitz-Menü.
C5. **„Speichern“** und testen wie in Teil 2. Nach ein bis zwei Minuten liegt im Ordner `INNternat-QR` eine Datei
    `qr-….txt`. Mit dem Editor geöffnet sieht man die Zeilen.
C6. In INNternat öffnen Sie **Verwaltung → Automatisierung → „2 · Eingang auf diesem PC“**. Tragen Sie bei
    **„Weg A – QR-Ordner in OneDrive“** den Ordner ein:
    - Ordner im Explorer öffnen, oben in die Adresszeile klicken, kopieren und einfügen
      (z. B. `C:\Users\<Name>\OneDrive - <Firma>\INNternat-QR`).
    - **„QR-Ordner speichern“**, dann **„Jetzt einlesen“**.
    - Die Prüfanzeige zeigt **„QR-Ordner“** grün und **„QR-Dateien“** mit der Zahl der Dateien.

INNternat liest die Dateien nur. Es verschiebt und löscht nichts. Eingelesene Dateien dürfen Sie gefahrlos löschen,
denn INNternat merkt sich die Antwort-ID. Wechseln Sie später doch auf Mail, erscheint keine Meldung doppelt.

## Teil 2 – Testen
12. Scannen Sie ein Probe-Etikett mit dem Handy und schicken Sie eine Testantwort ab.
13. Öffnen Sie in Power Automate **„Meine Flows“ → „INNternat QR-Meldung“ → „Ausführungsverlauf“**. Nach ein bis
    zwei Minuten sollte dort „Erfolgreich“ stehen. Bei „Fehler“: Anklicken zeigt den roten Schritt. Meist ist eine
    Formular-ID oder ein leeres Pflichtfeld schuld.
14. Die Mail sollte jetzt in Outlook ankommen.

## Teil 3 – Outlook-Regel gegen das Durcheinander (einmalig, klassisches Outlook)
15. Klicken Sie in Outlook mit der rechten Maustaste auf **Posteingang**, wählen Sie **„Neuer Ordner“** und nennen
    Sie ihn `QR-Meldungen`.
16. Öffnen Sie **Datei → Regeln und Benachrichtigungen verwalten → Neue Regel → „Regel ohne Vorlage erstellen:
    Regel auf von mir empfangene Nachrichten anwenden“**.
17. Bedingung: **„mit bestimmten Wörtern im Betreff“**, Wort `INNternat-QR`.
18. Aktion: **„diese in den Ordner Zielordner verschieben“** und dann **QR-Meldungen** wählen.
19. Klicken Sie auf **„Fertig stellen“**. Die Testmail aus Teil 2 können Sie mit „Regel jetzt ausführen“ gleich
    verschieben.

## Teil 4 – In INNternat eintragen (auf einem PC mit Outlook)
20. Öffnen Sie **Verwaltung → Automatisierung** (oder **Zimmer & Haus → QR-Meldungen → „Einrichten & Etiketten“**).
21. Tragen Sie unter **„2 · Eingang auf diesem PC“** bei **„Outlook-Ordner für QR-Mails“** den Ordner ein:
    - für das eigene Postfach: `Posteingang/QR-Meldungen`;
    - für ein Gruppenpostfach: `<Name des Postfachs>/Posteingang/QR-Meldungen`, so wie es links in Outlook steht.
22. Klicken Sie auf **„Ordner speichern“** und dann auf **„Jetzt einlesen“**. Die Testmeldung erscheint in der
    Liste, mit dem Zimmer vom Etikett.
23. Oben zeigt die Prüfanzeige **„Outlook-Ordner“** grün und **„QR-Mails“** mit der Zahl der Mails.
24. Eine Meldung wird erst zum Mangel, wenn Sie sie unter **Zimmer & Haus → QR-Meldungen** prüfen und
    **„Übernehmen“** klicken. Danach steht sie unter **Defekte Zimmer** (und im Cockpit unter „Heute geändert“).

## Teil 5 – Meldungen bearbeiten (alle PCs)
- **Zimmer & Haus → QR-Meldungen**: Die Meldungen liegen in den gemeinsamen Daten. Alle Kolleginnen und Kollegen
  sehen sie, auch wenn der Ordner nur auf einem PC eingetragen ist.
- Meldung anklicken → **„Übernehmen & an FM“**: Der Mangel wird angelegt, und die Mail an FM öffnet sich fertig
  ausgefüllt. Klicken Sie **„Senden“** (über Ihr Outlook) oder **„In Outlook öffnen“**. Die FM-Adresse wird beim ersten
  Mal gemerkt.
- **„Erledigte archivieren“** räumt übernommene und verworfene Meldungen in den Filter **„Archiv“**. Von dort holen
  Sie eine Meldung mit **„Zurückholen“** wieder.
- Tipp: Damit auch eingelesen wird, wenn Ihr PC aus ist, können Sie den OneDrive-Ordner für eine Kollegin oder einen
  Kollegen freigeben („Freigeben“ → „Verknüpfung zu Meine Dateien hinzufügen“). Tragen Sie ihn dort ebenfalls ein.
  Doppelte Meldungen entstehen dabei nicht.

## Teil 6 – Hausordnung und Internatsordnung als Aushang im Flur (ab 1.52)
Kein Formular, kein Abhaken, kein Power Automate nötig – ein A4-Aushang mit QR-Code zum Dokument.

A1. Hausordnung und Internatsordnung als PDF in SharePoint oder OneDrive ablegen. Freigeben → **„Jeder mit dem Link
    kann anzeigen“** → Link kopieren.
A2. In INNternat **Zimmer & Haus → QR-Meldungen → „Einrichten & Etiketten“ → „4 · Hausordnung und
    Internatsordnung (Aushang im Flur)“** die beiden Links einfügen.
A3. **„Aushang drucken“**: A4-Blatt mit Logo, Überschrift und je Dokument einem großen QR-Code. Mit dem Handy
    testen, dann in den Fluren aushängen.
A4. Ändert sich ein Dokument: in SharePoint/OneDrive **„Neue Version hochladen“** (nicht als neue Datei) – der Link
    und damit der Aushang bleiben gültig.
Tipp: Die Links zusätzlich in die Beschreibung des Mängel-Formulars setzen – dann sind die Ordnungen auch über das
Etikett am Zimmer erreichbar.

### Teil 6b – Optional: Bestätigung je Zimmer (eigenes Formular, ab 1.51)
Nur nötig, wenn das Lesen doch bestätigt werden soll. Die Liste „Hausordnung offen“ erscheint in INNternat nur, wenn
ein Hausordnung-Formular eingetragen ist.
Jedes Zimmer bekommt ein zweites Etikett „Hausordnung“. Wer dort wohnt, liest die Ordnung am Handy und bestätigt mit
einem Haken. INNternat ordnet die Bestätigung der Person zu, die gerade im Zimmer wohnt. **Zieht sie aus, ist das
Zimmer für die nächste Person automatisch wieder „offen“.** Mieter sind ausgenommen, sie haben ihren Mietvertrag.

H1. Legen Sie Hausordnung und Internatsordnung als PDF in SharePoint oder OneDrive ab. Freigeben → **„Jeder mit dem
    Link kann anzeigen“** → Link kopieren.
H2. Neues Formular in Forms, z. B. „Hausordnung Internat“:
    - In der **Beschreibung** die beiden Links einfügen („Hausordnung: …“, „Internatsordnung: …“).
    - Frage **„Zimmer“** (Text) und Frage **„Code (bitte nicht ändern)“** (Text) – wie beim Mängel-Formular.
    - Frage **„Name“** (Text, Pflicht).
    - Frage **„Gelesen“** (Auswahl, Pflicht) mit genau einer Antwort: „Ich habe die Hausordnung und die
      Internatsordnung gelesen“.
    - Kurzer Datenschutzhinweis in der Beschreibung (der Name wird gespeichert).
H3. **„…“ → „Vorausgefüllte URL abrufen“**: bei „Zimmer“ `ZIMMER`, bei „Code“ `CODE` eintragen → Link kopieren.
H4. In INNternat **Zimmer & Haus → QR-Meldungen → „Einrichten & Etiketten“ → „4 · Hausordnung“**: Link einfügen,
    **„Link speichern“**, dann **„Etiketten drucken“** (zuerst „Probe: 1 Etikett“ wählen und mit dem Handy testen).
H5. Power Automate: Einen **zweiten Flow** wie in Teil 1 anlegen (Trigger und „Antwortdetails abrufen“ mit dem
    Hausordnung-Formular), dann **„OneDrive for Business – Datei erstellen“** wie in Variante C:
    - **Ordnerpfad:** derselbe Ordner `/INNternat-QR`.
    - **Dateiname:** `ho-` + „Antwort-ID“ + `.txt`
    - **Dateiinhalt** (jede Zeile mit Enter beenden, eckige Klammern = Blitz-Menü):

```
INNTERNAT-HO
ID: [Antwort-ID]
Zeit: [Übermittlungszeit]
Zimmer: [Zimmer]
Code: [Code (bitte nicht ändern)]
Name: [Name]
Gelesen: [Gelesen]
ENDE
```

    Die erste Zeile `INNTERNAT-HO` ist hier **Pflicht** – daran erkennt INNternat, dass es keine Mängelmeldung ist.
H6. In INNternat unter **Zimmer & Haus → QR-Meldungen → „Hausordnung offen“** sehen Sie alle, die heute im Haus sind
    oder in den nächsten 7 Tagen einziehen, mit „bestätigt am …“ oder „offen“. **„Von Hand bestätigen“** für Papier,
    **„Zurücknehmen“** für einen Irrtum.

## Wenn etwas nicht klappt
| Was Sie sehen | Was zu tun ist |
|---|---|
| Ausführungsverlauf „Fehler“ bei „Antwortdetails abrufen“ | Formular-ID im Schritt prüfen (dasselbe Formular wie im Trigger). |
| Mail kommt nicht an | „An“-Adresse prüfen; Junk-E-Mail-Ordner ansehen. |
| Mail kommt an, INNternat zeigt nichts | Ordnerpfad genau wie links in Outlook schreiben; Outlook muss offen sein; „Jetzt einlesen“. |
| Zimmer falsch oder leer | Etikett neu drucken (Teil 0); im Formular darf „Zimmer“ nicht verändert werden – der Code zeigt es an. |
| Mail-Schritt rot mit 401 „Mail connector is currently restricted“ | Microsoft sperrt den Mail-Baustein für neue Firmenkonten. Nehmen Sie Variante C (OneDrive-Datei). |
| Variante C: Datei nur in OneDrive im Browser, nicht auf dem PC | Prüfen Sie, ob OneDrive auf dem PC angemeldet ist (Wolke in der Taskleiste). Stellen Sie den Ordner auf „Immer auf diesem Gerät beibehalten“. |
| Variante C: Datei liegt im Ordner, INNternat zeigt nichts | Verwaltung → Automatisierung: Steht „Unlesbare Dateien“ in der Prüfanzeige, den Dateiinhalt im Flow prüfen (jede Angabe in eine eigene Zeile, links „ID:“, „Zimmer:“ …). Danach „Jetzt einlesen“. |
| In Forms lässt sich bei „Code“ nichts eintragen | Sie sind in der Bearbeitungsansicht. Oben rechts „…“ → „Vorausgefüllte URL abrufen“ (Teil 0). |
| Gast kann nicht absenden, „Code“ ist Pflicht | Bei der Frage „Code“ „Erforderlich“ ausschalten (alte Etiketten ohne Code). |
| Im Feld „Code“ steht das Wort „CODE“ | Der Link wurde direkt aus Forms geteilt statt aus INNternat gedruckt – Etiketten in INNternat drucken. |
| Beim Scannen bleibt „Code“ im Formular leer | Der gespeicherte Formular-Link enthält keinen Platzhalter CODE. Vorausgefüllten Link neu holen (Teil 0), bei der Code-Frage `CODE` eintragen, in INNternat speichern, Etiketten neu drucken. Alte Etiketten haben keinen Code. |
| Variante C: „QR-Ordner nicht gefunden“ | Kopieren Sie den Pfad aus der Explorer-Adresszeile, ohne Anführungszeichen. Er gilt je PC. |
| Hausordnung bestätigt, INNternat zeigt „offen“ | Erste Zeile `INNTERNAT-HO` im Dateiinhalt? Zimmer/Code vorausgefüllt? Wohnt die Person laut INNternat in diesem Zimmer (sonst „Von Hand bestätigen“)? |
| Meldung doppelt | Nur einen Eingang nutzen (Outlook **oder** Excel), Excel-Pfad leeren. |

**Wichtig:**
- Outlook muss auf diesem PC geöffnet sein. Ist es zu, wartet INNternat und versucht es in 5 Minuten wieder. Outlook
  wird nie selbst gestartet.
- Es reicht **ein** PC mit eingetragenem Ordner. Die anderen PCs sehen die Meldungen über die gemeinsamen Daten.
- Bitte **nur einen Eingang** nutzen: OneDrive-Ordner, Outlook oder die Excel-Datei. Sonst kann dieselbe Antwort zweimal
  erscheinen. Den Excel-Pfad leeren und speichern genügt.
- Die QR-Mails können Sie gefahrlos löschen, sobald sie eingelesen sind. INNternat merkt sich die Antwort-ID.
