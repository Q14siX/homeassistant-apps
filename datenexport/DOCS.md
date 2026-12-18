# Datenexport

Lokale App für Home Assistant OS mit Supervisor auf aarch64 oder amd64. Die gleichnamige Custom Integration ist unabhängig und wird nicht benötigt. Bei parallelem Betrieb können zwei Seitenleisteneinträge erscheinen.

## Installation über das Repository

[Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps). Im App-Store nach Aktualisierungen suchen, Datenexport installieren und starten. Für die Seitenleiste „In der Seitenleiste anzeigen“ aktivieren. Lokale Installation und Repository-App sind getrennte Instanzen mit eigenen Profilen.

## Alternative lokale Installation

1. ZIP entpacken. Den kompletten Ordner datenexport über Samba nach local_apps kopieren. Im Terminal der App Terminal & SSH entspricht das /local_apps/datenexport/config.yaml für die Konfigurationsdatei. Bei älteren Installationen heißt die vorhandene lokale Freigabe eventuell addons.
2. Unter Einstellungen → Apps → App installieren im Menü ⋮ nach Updates suchen. Unter „Lokale Apps“ Datenexport auswählen und installieren. Der erste Build benötigt Internet für das Python-Basisimage und die Zeitzonendaten.
3. App starten und „In der Seitenleiste anzeigen“ aktivieren. Über „Benutzeroberfläche öffnen“ aufrufen.

### Dateiinhalt oder Entitätsverlauf

Wähle im Profil eine Entität der Integration **Datei**, etwa `notify.file`. **Entitätsverlauf** exportiert die Recorder-Zustände. **Dateiinhalt** liest die Zählerstände direkt aus der zugeordneten CSV-Datei. Bei einem vorhandenen Profil öffnest du **Quelle ändern**. Bestehende Profile behalten zunächst den Entitätsverlauf.

Wähle Zeitraum und Format. Mit **Vorschau laden** siehst du die letzten 50 passenden Zeilen. Der Download enthält alle Treffer. Die Zeitfilter verwenden den Erfassungszeitpunkt in der Home-Assistant-Zeitzone, einschließlich der angegebenen Endsekunde. Bei der Zeitumstellung sind doppelte Ortszeiten ohne UTC-Versatz nicht eindeutig. Testläufe kannst du ausschließen. Fehlende Werte bleiben leer. Die App überspringt Protokollzeilen und meldet die Anzahl ungültiger Zeilen. Für eine Datei verwendest du ein eigenes Profil. Die Auswahl von Dateiinhalt ersetzt weitere Entitäten in diesem Profil.

Unterstützt werden UTF-8-CSV-Dateien unter `/config` mit Semikolon und fünf oder sechs Spalten (Erfassung, Sensor-ID, Wert, Einheit, optional letzte Sensormeldung, Status). Versteckte Pfade und symbolische Links sind ausgeschlossen. Die Quelldatei bleibt unverändert.

**Zugriff:** Die App erhält Lesezugriff auf das ganze Home-Assistant-Konfigurationsverzeichnis. Sie ordnet die Entität über das Register dem Eintrag der Datei-Integration in `.storage/core.config_entries` zu. Diese interne Datei kann Zugangsdaten anderer Integrationen enthalten. Sie wird lokal eingelesen und weder an den Browser übertragen noch ins Profil kopiert. Die Zuordnung wird vor jedem Export geprüft. Bei geänderten internen Formaten kann eine Anpassung nötig sein. Bei einer neu angelegten Entität das Profil prüfen und erneut speichern.

## Profile

Dateinamen folgen für beide Quellen dem Muster `Profilname_YYYYMMDD.hhmmss.Endung`, zum Beispiel `Tibber_20261218.120506.xlsx`. Maßgeblich ist der Exportstart in der Zeitzone von Home Assistant.

„Neues Profil“ wählen, Namen vergeben und einen Zeitraum festlegen. Beispielsweise „Tibber Strom“ mit „Vormonat“ und CSV. Zählerstand und Verbrauch über die Suche einzeln auswählen. „Nur Auswahl“ zeigt die markierten Entitäten. „Profil speichern“ drücken. Ein Klick auf „Herunterladen“ erzeugt die Datei jeweils neu.

Vormonat umfasst den kompletten vorherigen Kalendermonat. Gestern umfasst den vorherigen Kalendertag, auch bei Zeitumstellung. Heute und laufender Monat enden in der aktuellen Sekunde. Die letzten 24 Stunden und 7 Tage sind gleitende Zeiträume. Feste Zeiten gelten in der angezeigten Home-Assistant-Zeitzone inklusive der letzten Sekunde. Bei doppelt vorkommenden Uhrzeiten im Herbst gilt das erste Vorkommen.

Excel · XLSX ist bei neuen Profilen voreingestellt. Bestehende Profile behalten ihr Format. Klicke zum Wechsel auf die Profilzeile, wähle „Excel · XLSX“ und speichere das Profil. Excel erhält echte Datumszellen. CSV und XLSX zeigen Ortszeit und UTC sekundengenau an, zum Beispiel 08.12.2026 04:12:09. Danach folgen ID, Name, Wert, Einheit und UTC-Versatz. JSON erhält Sekundenbruchteile. CSV verwendet UTF-8 mit BOM, Semikolon und Dezimalkomma. Potenzielle Tabellenformeln in Textfeldern erhalten ein Apostroph. JSON enthält auch die von Home Assistant gelieferten Attribute. Die Datei enthält sensible Informationen. Bei Downloadproblemen in einer mobilen App Home Assistant direkt im Browser öffnen.

## Datenumfang und Grenzen

Die App liest den Verlauf über die Core-API (last_updated, ersatzweise last_changed). Es werden keine Werte geschätzt, keine Anfangswerte ergänzt und keine Langzeitstatistiken abgerufen. Auch Attributänderungen können Einträge ergeben. Unveränderte oder nicht aufgezeichnete Entitäten können fehlen. Ein erfolgreicher Download garantiert keinen lückenlosen Zeitraum. Vor Monatsauswertungen die Recorder-Aufbewahrungsdauer prüfen. Die App verlängert sie nicht. Für einen vollständigen Vormonat bis zum Ende des Folgemonats sind beispielsweise 65 Tage mit etwas Reserve sinnvoll. Längere Aufbewahrung benötigt mehr Datenbankspeicher.

Ein Export zur Zeit. Bei Zeitüberschreitung einen kürzeren Zeitraum verwenden. Die App speichert Profile in /data/profiles.json. Während des Exports wird eine temporäre Datei im Datenbereich erstellt und anschließend entfernt. Für große Downloads sind ausreichend freier Speicher auf dem Server und Arbeitsspeicher im Browser nötig. Profile sind für alle App-Administratoren gemeinsam und überstehen Neustarts und reguläre Updates. Vor Deinstallation eine Sicherung anlegen.

Zugriff nur über Home Assistant Ingress. Die App verwendet den Supervisor-Zugang mit administrativen Core-Rechten für Leseabfragen zu Konfiguration, Entitäten und Verlauf. Nur vertrauenswürdigen Administratoren Zugriff gewähren. Kein externer Port und kein persönlicher API-Schlüssel erforderlich.

## Variable Zeiträume

- „Letzte X Tage“ speichert eine positive ganze Tageszahl, etwa 14, 30 oder 90. Die letzten 30 Tage entsprechen 720 Stunden bis zur aktuellen Sekunde, auch bei einer Zeitumstellung.
- „Alle verfügbaren Daten“ fragt für die ausgewählten Entitäten den gesamten verfügbaren Verlauf bis jetzt ab. Es gibt keine feste Grenze von 30 oder 90 Tagen. Der Recorder bestimmt, wie weit die Daten zurückreichen.
- Unter „Bearbeiten“ lässt sich der Zeitraum jederzeit ändern. Bei der Aktualisierung einer bereits installierten App den Ordner ersetzen, im App-Store nach Updates suchen und aktualisieren. Die App dabei nicht deinstallieren.

## Tabellen und Filter

Ein Klick auf eine Spaltenüberschrift sortiert die Tabelle. Nochmaliges Anklicken kehrt die Reihenfolge um. In der Profiltabelle öffnet ein Klick auf die Zeile den Editor. Der Pfeil rechts startet den Export. Die drei Punkte öffnen das Aktionsmenü.

Beim Erstellen oder Bearbeiten eines Profils filtert die Suche sofort nach Name, Entitäts-ID und Integration. Über „Integration“ kannst du die Treffer zusätzlich einschränken. Klicke auf eine Entitätszeile, um die Auswahl umzuschalten. „Nur Auswahl“ zeigt alle markierten Einträge und setzt Suchtext und Integrationsfilter zurück. Die Zuordnung der Entitäten erfolgt über das Entitätsregister per WebSocket. Bei fehlendem Zugriff bleiben Suche nach Name und ID sowie Export verfügbar.
