<p align="center">
  <img src="https://raw.githubusercontent.com/Q14siX/homeassistant-apps/main/hacs_extension_manager/logo.png" alt="HACS Erweiterungsmanager" />
</p>

# HACS Erweiterungsmanager

[![Home Assistant App](https://img.shields.io/badge/Home%20Assistant-App-41BDF5?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/apps/)
[![Version](https://img.shields.io/badge/Version-20261217.104000-blue)](https://github.com/Q14siX/homeassistant-apps/tree/main/hacs_extension_manager)
[![Platforms](https://img.shields.io/badge/Platforms-amd64%20%7C%20aarch64-informational)](https://github.com/Q14siX/homeassistant-apps)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

<a href="https://buymeacoffee.com/q14six"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="200"></a>

[Deutsch](#deutsch) · [English](#english)

## Deutsch

Mit dem HACS Manager installieren, sichern und entfernen Sie Erweiterungen in Home Assistant. Die App zeigt Einträge aus dem Marketplace oder dem bisherigen HACS zusammen mit lokal installierten Erweiterungen. Sie benötigen den Home-Assistant-Supervisor und Administratorrechte.

### Neu in 20261217.104000

- Die HACS Manager Bridge verwendet jetzt das blaue Manager-Icon. Beim Start ergänzt die App die fehlende Datei bei einer unveränderten Bridge aus der Vorversion. Eigene Icons bleiben erhalten.
- Die Oberfläche unterstützt Deutsch und Englisch. Sie übernimmt die Browsersprache. Die Sprachauswahl oben rechts speichert Ihre Einstellung im Browser.
- Sie können mehrere ZIP-Dateien gleichzeitig auswählen oder ablegen. Der Manager verarbeitet sie nacheinander und zeigt jedes Ergebnis einzeln an.
- Ein Klick auf eine Tabellenzeile öffnet die Details. Ein gültiger GitHub-Verweis im Format `Inhaber/Repository` führt in einem neuen Tab zum Projekt.
- Der Manager prüft auch außerhalb der App ausgelöste Core-Neustarts. Sobald er den Neustart bestätigt, entfernt er die zugehörigen lokalen Hinweise. Bei unklarem Status bleiben sie sichtbar.

**Für dieses App-Update ist kein Core-Neustart nötig.** Laden Sie die Seite nach dem Update neu. Eine eingerichtete HACS Manager Bridge können Sie unverändert weiterverwenden.

### Installation und erste Schritte

1. Unter **Einstellungen → Apps → App-Store** das Menü **Repositorys** öffnen und die folgende Adresse hinzufügen.

   ```text
   https://github.com/Q14siX/homeassistant-apps
   ```

2. **HACS Erweiterungsmanager** installieren oder aktualisieren, die App starten und die Weboberfläche öffnen.
3. Optional ab Core 2026.12.2 für die direkte Erkennung neuer Integrationen **Verwaltung → Bridge installieren** wählen. Core einmal neu starten und danach unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** die **HACS Manager Bridge** einrichten.
4. Auf die Uploadfläche klicken und eine oder mehrere vertrauenswürdige ZIP-Dateien auswählen oder die Dateien dort ablegen. Die Installation beginnt sofort. Verwenden Sie pro ZIP genau eine Erweiterung. Die App erkennt den Typ und sichert eine vorhandene Version vor dem Ersetzen.
5. Die Rückmeldung zur Einrichtung beachten. Für bereits geladenen Python-Code ist weiterhin ein Core-Neustart nötig.

Über die Spaltenüberschriften sortieren Sie die Tabelle. Suche und Filter greifen sofort. Das Menü am rechten Zeilenende bietet **Details**, **Sichern**, **Sichern & löschen** und **Löschen**. Das Farbschema folgt dem System.

[Handbuch](DOCS.md#deutsch) · [Update-Hinweise](RELEASE.md#deutsch) · [Änderungsprotokoll](CHANGELOG.md#deutsch) · [MIT-Lizenz](LICENSE)

## English

HACS Manager lets you install, back up and remove Home Assistant extensions. The app lists Marketplace or legacy HACS entries alongside locally installed extensions. You need Home Assistant Supervisor and an administrator account.

### What's new in 20261217.104000

- HACS Manager Bridge now uses the blue manager icon. At startup, the app adds the missing file to an unmodified bridge from the previous release. Existing icons are preserved.
- The interface supports English and German. It follows your browser language. Use the language selector at the top right to save your preference in that browser.
- Select or drop multiple ZIP files at once. The manager processes them in order and displays a separate result for each file.
- Select a table row to view the extension's details. A valid GitHub reference in the form `owner/repository` opens the project in a new tab.
- The manager also checks for Core restarts initiated outside the app. It clears the corresponding local reminders once it confirms a restart and keeps them visible if the result is uncertain.

**This app update does not require a Core restart.** Refresh the page after updating. You can keep your existing HACS Manager Bridge setup.

### Installation and first steps

1. In **Settings → Apps → App store**, open **Repositories** from the menu and add the following URL.

   ```text
   https://github.com/Q14siX/homeassistant-apps
   ```

2. Install or update **HACS Erweiterungsmanager**, start the app and open its web interface.
3. For optional discovery of new integrations on Core 2026.12.2 or later, select **Management → Install bridge**. Restart Core once, then add **HACS Manager Bridge** under **Settings → Devices & services → Add integration**.
4. Click the upload area to select one or more trusted ZIP files or drop them there. Installation starts immediately. Use one extension per ZIP. The app detects the extension type and backs up any existing version before replacing it.
5. Check the result for setup instructions. Changes to Python code already loaded by Core still require a Core restart.

Select a column heading to sort. Search and filters apply immediately. The menu at the end of each row offers **Details**, **Back up**, **Back up & delete** and **Delete**. The color scheme follows your system settings.

[User guide](DOCS.md#english) · [Update notes](RELEASE.md#english) · [Changelog](CHANGELOG.md#english) · [MIT license](LICENSE)
