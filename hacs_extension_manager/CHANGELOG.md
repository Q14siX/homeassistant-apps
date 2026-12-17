# HACS Manager · Änderungsprotokoll / Changelog

[Deutsch](#deutsch) · [English](#english)

## Deutsch

### 20261217.104000 – Mehrere ZIPs, Sprachwahl und Detailansicht

- Die Oberfläche unterstützt Deutsch und Englisch. Sie erkennt die Browsersprache und speichert eine manuelle Auswahl im Browser.
- Ein Klick auf die Uploadfläche öffnet die Dateiauswahl. Mehrere ZIPs lassen sich gemeinsam auswählen oder ablegen. Der Manager installiert sie nacheinander, meldet jedes Ergebnis und sichert jede ersetzte Version. Ein Fehler stoppt die übrigen Installationen nicht.
- Ein Klick auf die Zeile öffnet die Details. Gültige GitHub-Verweise öffnen das Repository in einem neuen Tab.
- Externe Core-Neustarts werden automatisch geprüft. Nach einem bestätigten Neustart entfallen die zugehörigen lokalen Hinweise. Bei unklarem Status bleiben sie sichtbar.
- Für dieses App-Update ist kein Core-Neustart nötig. Die Einrichtung der Bridge bleibt erhalten.
- Die HACS Manager Bridge verwendet jetzt das blaue Manager-Icon. Beim Start ergänzt die App die fehlende Datei bei einer unveränderten Bridge aus der Vorversion. Eigene Icons bleiben erhalten.

### 20261217.102021 – Neue Oberfläche und Neustartprüfung

- Die neue Tabelle unterstützt Live-Suche, Quellen- und Kategoriefilter, sechs Sortierspalten und ein Menü pro Zeile. Auf kleinen Bildschirmen sind alle Sortierfelder über die kompakte Auswahl verfügbar.
- Tag- und Nachtansicht folgen dem System.
- ZIPs werden automatisch erkannt und vorhandene Versionen nach einer Sicherung ersetzt. Der Upload benötigt keine Typauswahl oder Überschreibfreigabe.
- Wiederherstellungen prüfen das Ziel und die Prüfsumme. Fehler bei der Registrierung einer Dashboard-Karte führen zur Rücknahme des Austauschs.
- Der Manager liest den Marketplace aus und unterstützt ältere HACS-Installationen. Eine abgelehnte Deinstallation über die Schnittstelle führt zum Abbruch.
- Die optionale HACS Manager Bridge meldet, ob neue Integrationen zur Einrichtung bereitstehen. Für bereits geladenen Python-Code bleibt der Neustart erforderlich.
- Neustarthinweise werden gesammelt. Themes, Templates und Python-Skripte nutzen die jeweiligen Aktionen zum Neuladen.

### 20261208.171100 – Automatische Dashboard-Ressourcen

- Registriert lokal aus ZIP installierte Dashboard-Karten über Home Assistants Lovelace-WebSocket-API.
- Erkennt JavaScript/CSS im Hauptordner und dist/ mit hacs.json.
- Aktualisiert eigene Einträge bei Updates und verhindert doppelte Registrierungen.
- Lässt HACS-, Marketplace- und manuell verwaltete Ressourcen unangetastet.
- Stellt bei fehlerhafter Registrierung bisherige Dateien wieder her.
- Entfernt beim Deinstallieren nur eigene Ressourcen.
- Bietet einen Reparaturknopf für bereits installierte lokale Frontend-Karten.
- Unterstützt ältere Home-Assistant-Versionen ohne lovelace/info per API-Fallback, soweit deren Ressourcen-API verfügbar ist.
- Bei YAML-verwalteten Ressourcen wird ein sicherer Fehler angezeigt.

### 20260726.190947

- automatische Update-Prüfung über die Home-Assistant-Supervisor-API ergänzt
- App-Store wird vor planmäßigen und manuellen Prüfungen aktualisiert
- installierte und neueste verfügbare App-Version werden angezeigt
- auffälliger Update-Hinweis und Schaltfläche **Jetzt prüfen** ergänzt
- Prüfintervall über die App-Konfiguration einstellbar
- Quellenfilter **Alle Quellen**, **Nur HACS** und **Nur lokal** ergänzt
- Quellenfilter mit Suche und Kategoriefilter kombinierbar
- lokale Installationen farblich eindeutig gekennzeichnet
- Repository- und Dokumentationsverweise auf `Q14siX/homeassistant-apps` umgestellt

### 20260726.142202

- neues ICON im Kopfbereich der Ingress-Weboberfläche eingebunden
- bisherigen Platzhalterbuchstaben `H` entfernt
- App-ICON als Browser-Favicon ergänzt
- ICON und LOGO den statischen Webressourcen hinzugefügt
- neues ICON und neues LOGO integriert
- Grafiken für die Home-Assistant-App-Store-Darstellung zugeschnitten und mit Innenabstand aufbereitet
- JavaScript-Fehler `Cannot read properties of null (reading 'reset')` nach erfolgreicher ZIP-Installation behoben
- Uploadformular wird nach der Installation korrekt zurückgesetzt
- Neustartdialog wird nach der Installation zuverlässig geöffnet

### 20260726.133642

- GitHub-Repository-Struktur für die Installation über den Home-Assistant-App-Store ergänzt
- Repository-Metadaten und direkte Installationsverweise hinzugefügt
- Repository-URL in die App-Konfiguration aufgenommen
- README und Dokumentation für die GitHub-Installation überarbeitet
- Docker-Metadaten um Quellcode- und Dokumentationsverweise erweitert

### 20260726.125208

- Erste Version
- HACS-WebSocket-Erkennung und Dateisystem-Fallback
- Sicherung, Download, Löschen und Sichern-und-Löschen
- automatischer ZIP-Installer für mehrere Paketstrukturen
- Wiederherstellung eigener Sicherungsarchive mit Prüfsummenprüfung
- Unterstützung der aktuellen HACS-Kategorie für Jinja-Templates unter `custom_templates`
- Sicherheitskopien und transaktionaler Austausch vorhandener Erweiterungen
- Supervisor-Neustartdialog
- responsive Ingress-Weboberfläche
- CSRF-Schutz für alle schreibenden Ingress-Aktionen

## English

### 20261217.104000 – Multiple ZIPs, language selection and extension details

- The interface supports English and German. It detects the browser language and saves your selection in the browser.
- Click anywhere in the upload area to open the file picker. Select or drop several ZIP files at once. The manager processes them in order, reports each result and backs up each replaced version. If one installation fails, the others continue.
- Select a row to open the details. Valid GitHub links open the repository in a new tab.
- The manager automatically checks for external Core restarts. It clears the corresponding local reminders once it confirms the restart and keeps them visible when the result is uncertain.
- This app update requires no Core restart or changes to an existing HACS Manager Bridge setup.
- HACS Manager Bridge now uses the blue manager icon. At startup, the app adds the missing file to an unmodified bridge from the previous release. Existing icons are preserved.

### 20261217.102021 – New interface and restart checks

- Added live search, source and category filters, six sortable columns and row menus. The compact sort selector includes all columns on small screens.
- The light and dark themes follow your system settings.
- ZIP installation detects the extension type and backs up existing files before replacing them automatically.
- Restores verify the destination and checksum. Failed dashboard registration triggers a rollback.
- Added Marketplace support alongside legacy HACS. If the API rejects an uninstall, the manager stops.
- The optional HACS Manager Bridge checks whether new integrations are available for setup. Updating code already loaded by Core still requires a restart.
- Grouped restart reminders and added reload actions for themes, templates and Python scripts.

### 20261208.171100 – Automatic dashboard resources

- Added local ZIP card registration through the Lovelace WebSocket API, with JavaScript and CSS detection at the package root and in `dist/` using `hacs.json`.
- Updated and removed only resources managed by the app. Preserved HACS, Marketplace and manual entries, prevented duplicates and restored previous files after registration failures.
- Added a repair action for existing local cards, a fallback for older Core versions without `lovelace/info` and an error message for resources managed in YAML.

### 20260726.190947 – App updates and source filters

- Added scheduled and manual app update checks via Supervisor, including a store refresh, installed and available versions, an update notification and a configurable interval.
- Added source filters that work with search and category filters, highlighted local extensions and updated links to `Q14siX/homeassistant-apps`.

### 20260726.142202 – Icons and upload form

- Added the app icon, favicon and logo to the interface and prepared the graphics for the Home Assistant app store.
- Fixed the form reset error after a successful ZIP installation and restored the restart dialog.

### 20260726.133642 – Repository installation

- Added the repository structure, metadata and installation links for the Home Assistant app store. Updated installation instructions and Docker source and documentation links.

### 20260726.125208 – Initial release

- Added HACS discovery via WebSocket with a filesystem fallback, ZIP installation, backups, downloads, deletion and checksum verification during restore.
- Supported Jinja templates in `custom_templates`, safety backups and transactional replacement of existing extensions.
- Added a responsive Ingress interface, a Supervisor restart dialog and CSRF protection for operations that change data.
