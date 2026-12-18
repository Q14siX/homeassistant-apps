# Änderungen

## 20261218.122616

### Deutsch

Dateinamen folgen für beide Quellen dem Muster `Profilname_YYYYMMDD.hhmmss.Endung`, zum Beispiel `Tibber_20261218.120506.xlsx`. Maßgeblich ist der Exportstart in der Zeitzone von Home Assistant.

### English

Both sources use `ProfileName_YYYYMMDD.hhmmss.extension`, for example `Tibber_20261218.120506.xlsx`. The timestamp records the start of the export in the Home Assistant time zone.

## 20261218.121749

### Deutsch

- In der Profilübersicht entfällt die zusätzliche Quellenzeile. Beim Bearbeiten bleibt die Quelle sichtbar und änderbar.

### English

- Removed the extra source line from the profile list. You can still view and change the source in the editor.

## 20261218.105649

### Deutsch

- Bei Datei-Entitäten zwischen **Dateiinhalt** und **Entitätsverlauf** wählen. Bestehende Profile behalten den Verlauf. Die Quelle lässt sich im Profil ändern.
- Die App ermittelt die CSV-Datei automatisch. Vorschau für bis zu 50 Ablesungen, optionaler Ausschluss von Testläufen und Export aller Treffer als XLSX, CSV oder JSON mit dem gewählten Zeitraum.
- Beide Zeitstempel bleiben erhalten. Home-Assistant-Protokollzeilen werden beim Export übersprungen.
- **Neue Berechtigung:** Lesezugriff auf das Home-Assistant-Konfigurationsverzeichnis zur Dateizuordnung und zum Lesen der CSV. Einzelheiten in der [README](./README.md).

### English

- Choose file contents or entity history for File entities. Existing profiles keep history mode until changed.
- Automatic CSV resolution, preview of up to 50 readings, optional test filtering and export of all matches for the selected period as XLSX, CSV or JSON.
- Both timestamps are preserved. Home Assistant log lines are skipped during export.
- **New permission:** Read-only access to the Home Assistant configuration directory to resolve and read the CSV. See the [README](./README.md).

## 20261218.095904

### Deutsch

- Excel (XLSX) als Standard für neue Profile. Datum und Uhrzeit stehen in echten Excel-Datumszellen.
- CSV verwendet nun TT.MM.JJJJ hh:mm:ss für Ortszeit und UTC. Der UTC-Versatz steht in einer eigenen Spalte am Ende. Bestehende Profile behalten ihr Format.

### English

- New profiles default to Excel (XLSX) with native date and time cells.
- CSV now uses DD.MM.YYYY hh:mm:ss for local and UTC timestamps, with a separate UTC offset column at the end. Existing profiles keep their format.

## 20261218.094244

### Deutsch

- Sortierbare Profiltabelle mit Sofortsuche, Bearbeitung per Zeilenklick, Download und Aktionsmenü.
- Entitätstabelle mit Live-Suche, Integrationsfilter aus dem Entitätsregister und vollständig sichtbaren Checkboxen. Bestehende Profile bleiben erhalten.

### English

- Sortable profiles with instant search, row editing, one-click downloads and an actions menu.
- Sortable entities with live search, integration filtering from the entity registry and improved checkbox spacing. Existing profiles are preserved.

## 20261218.092645

Erste Repository-Version mit App-Icon, Logo, gespeicherten Profilen und CSV- oder JSON-Download. Unterstützt feste Zeiträume, die letzten X Tage und den gesamten verfügbaren Verlauf.
