# Datenexport

<p align="center">
  <img src="https://raw.githubusercontent.com/Q14siX/homeassistant-apps/main/datenexport/logo.png" alt="Datenexport" width="300" />
</p>

[Deutsch](#deutsch) · [Berechtigungen](#berechtigungen) · [English](#english) · [Permissions](#permissions) · [Änderungen / Changelog](./CHANGELOG.md)

## Deutsch

Mit **Datenexport** lädst du den Verlauf ausgewählter Home-Assistant-Entitäten als **Excel (XLSX), CSV oder JSON** herunter. Speichere Entitäten, Zeitraum und Format einmal als Profil. Danach genügt ein Klick auf **Herunterladen**.

Für eine monatliche Stromauswertung kannst du beispielsweise den Zählerstand und den Verbrauch in einem Profil zusammenfassen. Wählst du **Vormonat**, enthält ein Download im Januar die verfügbaren Einträge vom 1. bis 31. Dezember. Im Februar erfasst dasselbe Profil den Januar.

### Berechtigungen

**Du musst für die App keine Berechtigungen manuell einrichten.** Der Supervisor stellt beim Start automatisch den API-Zugang und das schreibgeschützte Verzeichnis bereit. Für den Dateiexport wählst du eine bereits eingerichtete Datei-Entität. Die App braucht dafür keinen zusätzlichen Eintrag in `allowlist_external_dirs`. Die Einstellungen der Datei-Integration für das Schreiben der CSV bleiben unverändert.

**Umfang der Zugriffe** · Datenexport erhält über die Core-API Administratorrechte und kann das gesamte Home-Assistant-Konfigurationsverzeichnis lesen. Diese Rechte gelten auch dann, wenn du nur ein einzelnes Profil oder ausschließlich den Entitätsverlauf nutzt.

| Zugriff | Wofür die App ihn verwendet |
| --- | --- |
| Core-API mit Administratorrechten (`homeassistant_api: true`) | Die App fragt über den Supervisor Zeitzone, Entitäten, Register und Verlauf ab. Der aktuelle Code nutzt Leseabfragen. Die API-Berechtigung selbst erlaubt auch Änderungen. |
| Konfigurationsverzeichnis (`homeassistant_config`, `read_only: true`) | Die App sieht den gesamten Ordner `/config` unter `/homeassistant`. Sie liest die Dateizuordnung und die ausgewählte CSV. Über diesen Verzeichniszugriff kann sie keine Dateien ändern. |
| Weboberfläche (`ingress: true`, `panel_admin: true`) | Home Assistant öffnet die App über Ingress. Der Seitenleisteneintrag erscheint nur für Administratoren. Die App veröffentlicht keinen eigenen Netzwerkport. |
| Eigener App-Speicher (`/data`) | Die App speichert gemeinsame Profile in `profiles.json` und erstellt vorübergehend Exportdateien. |

**Vertrauliche Daten:** Für die automatische Dateizuordnung liest die App die interne Datei `.storage/core.config_entries` lokal ein. Sie kann Zugangsdaten anderer Integrationen enthalten. Die App überträgt diese Datei weder an den Browser noch in das Exportprofil. Gewähre nur vertrauenswürdigen Personen Zugriff auf die App.

Die [App-Konfiguration](./config.yaml) legt die Berechtigungen fest. Du musst keinen persönlichen API-Schlüssel hinterlegen.

### Dateiinhalt oder Entitätsverlauf

Wähle im Profil eine Entität der Integration **Datei**, etwa `notify.file`. **Entitätsverlauf** exportiert die Recorder-Zustände. **Dateiinhalt** liest die Zählerstände direkt aus der zugeordneten CSV-Datei. Bei einem vorhandenen Profil öffnest du **Quelle ändern**. Bestehende Profile behalten zunächst den Entitätsverlauf.

Wähle Zeitraum und Format. Mit **Vorschau laden** siehst du die letzten 50 passenden Zeilen. Der Download enthält alle Treffer. Die Zeitfilter verwenden den Erfassungszeitpunkt in der Home-Assistant-Zeitzone, einschließlich der angegebenen Endsekunde. Bei der Zeitumstellung sind doppelte Ortszeiten ohne UTC-Versatz nicht eindeutig. Testläufe kannst du ausschließen. Fehlende Werte bleiben leer. Die App überspringt Protokollzeilen und meldet die Anzahl ungültiger Zeilen. Für eine Datei verwendest du ein eigenes Profil. Die Auswahl von Dateiinhalt ersetzt weitere Entitäten in diesem Profil.

Unterstützt werden UTF-8-CSV-Dateien unter `/config` mit Semikolon und fünf oder sechs Spalten (Erfassung, Sensor-ID, Wert, Einheit, optional letzte Sensormeldung, Status). Versteckte Pfade und symbolische Links sind ausgeschlossen. Die Quelldatei bleibt unverändert.

Prüfe das Profil nach dem erneuten Anlegen einer Datei-Entität und speichere es erneut. Änderungen am internen Konfigurationsformat von Home Assistant können eine Anpassung der App erfordern.

### Installation

Du benötigst Home Assistant mit Supervisor und App-Store auf **aarch64** oder **amd64**. Für den Export müssen die gewünschten Entitäten im Verlauf aufgezeichnet werden. Die gleichnamige Custom Integration ist für die App nicht erforderlich.

1. [Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps). Ist es bereits eingerichtet, gehe direkt zum nächsten Schritt.
2. Öffne **Einstellungen → Apps → App installieren**. Wähle im Menü **⋮** die Option **Nach Aktualisierungen suchen**.
3. Suche **Datenexport**, installiere die App und starte sie.
4. Öffne die **Benutzeroberfläche**. Aktiviere bei Bedarf **In der Seitenleiste anzeigen**.

Zum manuellen Hinzufügen findest du im App-Store unter **⋮ → Repositories** das Eingabefeld für `https://github.com/Q14siX/homeassistant-apps`. Für eine lokale Installation gibt es eine [separate Anleitung](./DOCS.md#alternative-lokale-installation). Die lokale und die Repository-Installation speichern ihre Profile getrennt.

### Profile und Entitäten durchsuchen

Klicke auf einen Spaltenkopf, um die Tabelle zu sortieren. Ein zweiter Klick kehrt die Reihenfolge um. Auf schmalen Bildschirmen kannst du die Profilsortierung über die Auswahlliste ändern. Ein Klick auf eine Profilzeile öffnet **Bearbeiten**. Der Download-Pfeil startet direkt den Export. Über **⋮** kannst du das Profil bearbeiten, herunterladen, seine Entitäten anzeigen, es duplizieren oder nach Bestätigung löschen.

### Ein Profil anlegen und erneut verwenden

1. Wähle **+ Neues Profil** und vergib einen eindeutigen Namen, etwa **Strom · Vormonat**.
2. Wähle den Zeitraum und das Dateiformat.
3. Wähle bei Bedarf eine **Integration**, etwa Tibber. Die Suche filtert beim Tippen nach Name, Entitäts-ID und Integration. Klicke auf eine Zeile oder die Checkbox, um die Entität auszuwählen. Die Auswahl bleibt bei weiteren Suchanfragen erhalten.
4. Prüfe mit **Nur Auswahl** die markierten Entitäten und klicke auf **Profil speichern**.
5. Klicke beim Profil auf **Herunterladen**. Für einen späteren Export mit aktuellen Daten klicke erneut auf diesen Button.

Dateinamen folgen für beide Quellen dem Muster `Profilname_YYYYMMDD.hhmmss.Endung`, zum Beispiel `Tibber_20261218.120506.xlsx`. Maßgeblich ist der Exportstart in der Zeitzone von Home Assistant.

**Datei erneut laden** lädt dieselbe bereits erzeugte Datei noch einmal herunter. Über **Bearbeiten** kannst du ein Profil ändern oder nach Bestätigung löschen.

### Welcher Zeitraum passt?

| Auswahl | Enthaltene Zeit |
| --- | --- |
| Heute | Ab Mitternacht bis jetzt |
| Gestern | Der vollständige vorherige Kalendertag |
| Letzte 24 Stunden | Die zurückliegenden 24 Stunden |
| Letzte 7 Tage | Die zurückliegenden 168 Stunden |
| Letzte X Tage | Die letzten X × 24 Stunden, zum Beispiel 720 Stunden bei 30 Tagen |
| Laufender Monat | Ab dem Monatsersten um Mitternacht bis jetzt |
| Vormonat | Der vollständige vorherige Kalendermonat |
| Fester Zeitraum | Gewählter Beginn und gewähltes Ende einschließlich der letzten Sekunde |
| Alle verfügbaren Daten | Alle noch abrufbaren Verlaufseinträge der ausgewählten Entitäten bis jetzt |

Die App verwendet die angezeigte **Zeitzone von Home Assistant**. Bei einer Zeitumstellung kann „Gestern“ 23 oder 25 Stunden umfassen. Für eine doppelt vorkommende Uhrzeit im Herbst verwendet die App bei fester Eingabe das erste Vorkommen.

### Spalten beim Export des Dateiinhalts

Die App ermittelt den Dateipfad automatisch. Für **Alle verfügbaren Daten** zählen die in der CSV enthaltenen Ablesungen bis jetzt, auch nach Ablauf der Recorder-Aufbewahrung. Die Reihenfolge entspricht der Quelldatei. Der Download enthält Erfassungszeitpunkt, Sensor-ID, Zählerstand, Einheit, letzte Sensormeldung und Status. In Excel sind beide Zeitangaben Datumszellen. Fehlt die letzte Sensormeldung in älteren Dateien, bleibt das Feld leer. Die App entfernt die Protokollzeilen nur im Export.

### Dateien und Zeitstempel beim Entitätsverlauf

- **Excel · XLSX** ist bei neuen Profilen voreingestellt. Ortszeit und UTC sind echte Datumszellen, etwa `08.12.2026 04:12:09`. Du kannst sie sortieren, filtern und für Berechnungen verwenden. Bestehende Profile behalten ihr Format. Für einen Wechsel öffne die Profilzeile, wähle unter **Dateiformat** den Eintrag **Excel · XLSX** und speichere.
- **CSV** verwendet ebenfalls `TT.MM.JJJJ hh:mm:ss`. Beide Tabellenformate enthalten Ortszeit, Zeitstempel UTC, Entitäts-ID, Name, Wert, Einheit und UTC-Versatz. Bei der Zeitumstellung unterscheidet die UTC-Spalte doppelte Ortszeiten. Für CSV gilt das deutsche Datumsformat. Wähle beim Import UTF-8, Semikolon als Trennzeichen und Dezimalkomma. Ein führendes Apostroph schützt Textfelder, die eine Tabellenkalkulation als Formel auslegen könnte.
- **JSON** enthält die von Home Assistant gelieferten Verlaufsobjekte einschließlich ihrer verfügbaren Attribute. Das Format eignet sich für Skripte und eigene Auswertungen.

CSV und XLSX lassen Sekundenbruchteile weg. JSON behält die ursprüngliche Genauigkeit bei. Die App sortiert die Einträge chronologisch nach `last_updated`, ersatzweise nach `last_changed`. Auch eine Änderung von Attributen kann einen Eintrag mit demselben Messwert erzeugen.

### Vollständigkeit des Entitätsverlaufs prüfen

**Alle verfügbaren Daten** reicht so weit zurück, wie der Recorder die Verlaufseinträge aufbewahrt. Langzeitstatistiken sind ausgenommen. Die App schätzt keine Werte und ergänzt keinen Startwert. Ein unveränderter Zähler kann deshalb im gewählten Zeitraum fehlen.

Prüfe vor einer Monatsauswertung in **Verlauf**, ob die benötigten Einträge noch vorhanden sind. Ein erfolgreicher Download allein belegt keine lückenlose Aufzeichnung. Beim Stromzähler sind die exportierten Zählerstände einzelne Ablesungen. Die App berechnet daraus keinen Monatsverbrauch.

### Speicherung

Die Profile liegen gemeinsam unter `/data/profiles.json` im Datenbereich der App. Sie bleiben bei Neustarts und regulären Updates erhalten. Sichere die App vor einer Deinstallation. Die Exportdatei wird vorübergehend auf dem Server erstellt und nach der Übertragung entfernt. Bewahre heruntergeladene Dateien geschützt auf, besonders wenn sie Standort- oder Anwesenheitsdaten enthalten.

### Häufige Probleme

| Beobachtung | Was du prüfen kannst |
| --- | --- |
| Integrationsfilter fehlt oder ist deaktiviert | Die Zuordnung stammt aus dem Home-Assistant-Entitätsregister. Ohne Registerzugriff bleiben Name und ID durchsuchbar. Einzelne fehlende Zuordnungen findest du unter **Ohne Zuordnung**. |
| Keine Einträge oder einzelne Entitäten fehlen | Prüfe Zeitraum, Entitäts-ID und Recorder-Aufbewahrung. Vergleiche denselben Zeitraum in **Verlauf**. |
| Der Download startet auf dem Smartphone nicht | Öffne Home Assistant direkt im Browser und starte den Export dort. |
| Der Export dauert zu lange | Teile den Zeitraum auf oder wähle weniger Entitäten. Prüfe freien Speicher auf dem Server und im Browser. Es läuft jeweils ein Export. |
| Das Profil wurde zwischenzeitlich geändert | Lade die Seite neu und prüfe die gemeinsam gespeicherten Einstellungen. |

---

## English

**Datenexport** downloads the history of selected Home Assistant entities as **Excel (XLSX), CSV or JSON**. Save the entities, time range and format in a profile once. Click **Herunterladen** (Download) whenever you need a fresh file.

For example, create a profile for your electricity meter and consumption sensor. With **Vormonat** (Previous month), a download in January includes available records from December 1 through December 31. In February, the same profile covers January.

### Permissions

**No manual permission setup is required for the app.** Supervisor automatically provides API access and the read-only directory mount at startup. For file exports, select an existing File entity. The app requires no additional `allowlist_external_dirs` entry. Keep the File integration’s existing settings for writing the CSV.

**Scope of access** · Datenexport has administrator access to the Core API and read access to the entire Home Assistant configuration directory. These permissions apply even if you only use one profile or export entity history.

| Access | What the app uses it for |
| --- | --- |
| Core API with administrator privileges (`homeassistant_api: true`) | The app queries the time zone, entities, registry and history through Supervisor. The current code uses read operations. The permission also allows changes. |
| Configuration directory (`homeassistant_config`, `read_only: true`) | The app sees all of `/config` at `/homeassistant`. It reads the file mapping and selected CSV. It cannot change files through this mount. |
| Web interface (`ingress: true`, `panel_admin: true`) | Home Assistant opens the app through Ingress. Only administrators see the sidebar entry. The app publishes no separate network port. |
| App storage (`/data`) | The app writes shared profiles to `profiles.json` and creates temporary export files. |

**Sensitive information:** To resolve the selected file, the app reads `.storage/core.config_entries` locally. This internal file can contain credentials for other integrations. The app does not send the file to the browser or copy it into export profiles. Only grant access to people you trust.

The [app configuration](./config.yaml) declares the permissions. No personal API key is required.

### File contents or entity history

Select a File entity and choose **Dateiinhalt** for the meter CSV or **Entitätsverlauf** for Recorder states. Existing profiles keep their history mode until changed via **Quelle ändern**. Use one profile per file. Select the time range and format, optionally exclude test rows and preview the last 50 matches. Downloads include all matching readings by capture time. Local times during the autumn clock change can be ambiguous.

Internal format changes may require updates. Only semicolon-delimited UTF-8 meter logs with five or six fields under `/config` are supported. Hidden paths and symlinks are excluded.

### Installation and requirements

You need Home Assistant with Supervisor and the app store on **aarch64** or **amd64**. Home Assistant must record history for the selected entities. The app works independently of the custom integration with the same name.

1. [Add this repository to Home Assistant](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps). Skip this step if you already use it.
2. Open **Settings → Apps → Install app**. Choose **Check for updates** from the **⋮** menu.
3. Find **Datenexport**, install it and start it.
4. Select **Open web UI**. Enable **Show in sidebar** if you want quick access.

To add the repository manually, open **⋮ → Repositories** in the app store and enter `https://github.com/Q14siX/homeassistant-apps`. For a local installation, copy the complete `datenexport` folder into `/local_apps/` and check for updates in the app store. Local and repository installations maintain separate profiles.

### Browse profiles and entities

Click a column heading to sort, then click again to reverse the order. On narrow screens, use the profile sort selector. Click a profile row to edit it or the download arrow to start an export. The **⋮** menu lets you edit, download, view entities, duplicate or delete a profile. Deletion requires confirmation.

### Create and reuse a profile

The app interface is in German. The steps below use the labels you will see on screen.

1. Click **+ Neues Profil** (New profile) and enter a unique name, such as **Electricity · Previous month**.
2. Choose **Zeitraum** (Time range) and **Dateiformat** (File format).
3. Optionally choose an **Integration** such as Tibber. The list filters by name, entity ID and integration as you type. Click a row or checkbox to select an entity. Your selections persist across searches.
4. Click **Nur Auswahl** (Selected only) to review the list, then **Profil speichern** (Save profile).
5. Click **Herunterladen** (Download) on the profile. Click it again later to generate a fresh export.

Both sources use `ProfileName_YYYYMMDD.hhmmss.extension`, for example `Tibber_20261218.120506.xlsx`. The timestamp records the start of the export in the Home Assistant time zone.

**Datei erneut laden** downloads the same file again. Use **Bearbeiten** (Edit) to change a profile or **Löschen** (Delete) to remove it after confirmation.

### Choose a time range

| German label | Time covered |
| --- | --- |
| Heute | Today from midnight until now |
| Gestern | The entire previous calendar day |
| Letzte 24 Stunden | The preceding 24 hours |
| Letzte 7 Tage | The preceding 168 hours |
| Letzte X Tage | The previous X × 24 hours, for example 720 hours for 30 days |
| Laufender Monat | From midnight on the first day of this month until now |
| Vormonat | The entire previous calendar month |
| Fester Zeitraum | A fixed interval including the start and the entire final second |
| Alle verfügbaren Daten | All available history for the selected entities up to now |

The app uses the displayed **Home Assistant time zone**. Yesterday can span 23 or 25 hours when daylight saving time changes. If a local time occurs twice in autumn, a fixed interval uses its first occurrence.

### File content columns

The app resolves the path automatically. **Alle verfügbaren Daten** includes readings up to now that are still present in the CSV, independently of Recorder retention. Exports follow file order and include capture time, sensor ID, meter reading, unit, last sensor report and status. Both timestamps are native Excel date cells. Missing report times remain blank. Home Assistant log lines are excluded from the download without editing the source.

### Entity history files and timestamps

- **Excel · XLSX** is the default for new profiles. Local and UTC timestamps are native Excel date cells displayed as `08.12.2026 04:12:09`. You can sort, filter and calculate with them. Existing profiles keep their format. To switch, click the profile row, select **Excel · XLSX** under **Dateiformat** and save.
- **CSV** uses the German date format `DD.MM.YYYY hh:mm:ss`. Both spreadsheet formats include local time, UTC timestamp, entity ID, name, value, unit and UTC offset. Use the UTC column to distinguish repeated local times when daylight saving time ends. Import using UTF-8, a semicolon delimiter and a decimal comma. Text that a spreadsheet might interpret as a formula gets a leading apostrophe.
- **JSON** includes the history objects returned by Home Assistant and their available attributes. Use it for scripts or custom analysis.

CSV and XLSX omit fractional seconds. JSON retains the original precision. The app sorts records chronologically by `last_updated`, falling back to `last_changed`. An attribute change can produce another record with the same measurement.

### Check entity history coverage

**Alle verfügbaren Daten** goes back as far as Recorder retains the history. Long-term statistics are excluded. The app does not estimate values or insert an initial reading. A meter with no changes during the selected period may therefore be absent.

Before using a monthly export, check **History** for the relevant dates. A successful download can still contain gaps. Electricity meter readings are individual observations. The app does not calculate monthly consumption from them.

### Storage

Profiles are shared and stored in `/data/profiles.json` inside the app. They survive restarts and regular updates. Back up the app before uninstalling it. The server creates a temporary export file and removes it after transfer. Keep downloaded files private, especially if they include location or occupancy data.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| Integration filter disabled or incomplete | The app reads the entity registry. If unavailable, search by name or ID. Select **Ohne Zuordnung** to find unmapped entities when the registry is available. |
| No records or missing entities | Check the time range, entity IDs and Recorder retention. Compare the same interval in **History**. |
| The download does not start on mobile | Open Home Assistant directly in a browser and try again. |
| The export takes too long | Split the interval or select fewer entities. Check server storage and browser memory. Only one export runs at a time. |
| Someone changed the profile | Reload the page and review the shared settings. |

[Deutsch](#deutsch) · [English](#english)
