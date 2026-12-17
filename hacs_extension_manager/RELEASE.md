# HACS Manager 20261217.104000

[Deutsch](#deutsch) · [English](#english)

## Deutsch

### App aktualisieren

1. Den App-Store in Home Assistant neu laden und **HACS Erweiterungsmanager** aktualisieren.
2. Die App starten und ein bereits geöffnetes Browserfenster aktualisieren.
3. Die Sprache bei Bedarf wechseln. Der Browser speichert Ihre Auswahl.

**Für dieses Update ist kein Neustart von Home Assistant Core nötig.** Die Einstellungen der App und der Bridge bleiben erhalten. Offene Neustarthinweise für zuvor geänderte Erweiterungen gelten weiter.

### Änderungen seit 20261217.102021

Die HACS Manager Bridge verwendet jetzt das blaue Manager-Icon. Beim Start ergänzt die App die fehlende Datei bei einer unveränderten Bridge aus der Vorversion. Eigene Icons bleiben erhalten.

Sie können auf die gesamte Uploadfläche klicken oder mehrere ZIP-Dateien dort ablegen. Pro ZIP ist eine Erweiterung vorgesehen. Die Installation folgt der Auswahlreihenfolge. Jede Datei erhält ein eigenes Ergebnis und bei einem Austausch eine Sicherheitskopie. Bei Fehlern fährt der Manager mit der nächsten Datei fort.

Die Oberfläche ist auf Deutsch und Englisch verfügbar und folgt zunächst der Browsersprache. Ein Klick auf eine Zeile öffnet die Details. Dort führen gültige GitHub-Verweise direkt zum Repository in einem neuen Tab. Der Manager prüft auch externe Core-Neustarts und entfernt zugehörige lokale Hinweise, sobald er den Neustart bestätigen kann.

Wer von einer älteren Version wechselt, sollte vor dem ersten Upload die [Hinweise zur ZIP-Installation](DOCS.md#deutsch) lesen. Das Auswählen oder Ablegen einer ZIP startet die Installation sofort. Auch ältere Pakete können die vorhandene Version nach einer Sicherung ersetzen.

### Tests ausführen

Im App-Verzeichnis mit den Python-Abhängigkeiten des Dockerfiles ausführen. Die Tests verwenden temporäre Verzeichnisse und simulierte Antworten von Supervisor und Marketplace.

```sh
python -m unittest discover -s tests
```

Ohne Home Assistant wird der Bridge-Test übersprungen. In einer separaten Python-3.14-Umgebung mit `homeassistant==2026.12.2` und den App-Abhängigkeiten prüft er die Erkennung, Einrichtung, Icon-Anzeige und WebSocket-Befehle in einem isolierten Core-Prozess.

```sh
python -m unittest discover -s tests -p test_bridge.py
```

Ein Test über den Supervisor einer produktiven Home-Assistant-OS-Installation steht aus.

## English

### Update the app

1. Refresh the Home Assistant app store and update **HACS Erweiterungsmanager**.
2. Start the app and refresh any browser tab already displaying it.
3. Switch languages if needed. Your browser saves your choice.

**This update does not require a Home Assistant Core restart.** Your app settings and existing bridge setup stay in place. Pending restarts for earlier changes to extensions still apply.

### Changes since 20261217.102021

HACS Manager Bridge now uses the blue manager icon. At startup, the app adds the missing file to an unmodified bridge from the previous release. Existing icons are preserved.

Click anywhere in the upload area or drop several ZIP files there. Use one extension per ZIP. The manager processes files in selection order, reports each result and creates a backup for each replacement. If one file fails, installation continues with the next file.

The interface now supports English and German and initially follows your browser language. Select a row to open its details. Valid GitHub links there open the repository in a new tab. The manager also checks for Core restarts initiated outside the app and clears the corresponding local reminders once it can confirm the restart.

If you're upgrading from an earlier version, review the [ZIP installation instructions](DOCS.md#english) before your first upload. Selecting or dropping a ZIP starts installation immediately. Even an older package can replace the existing version after a backup.

### Run the tests

Run the following command in the app directory with the Python dependencies listed in the Dockerfile. Tests use temporary directories and simulated Supervisor and Marketplace responses.

```sh
python -m unittest discover -s tests
```

The bridge test is skipped when Home Assistant is unavailable. Use a separate Python 3.14 environment with `homeassistant==2026.12.2` and the app dependencies to test discovery, setup, icon delivery and WebSocket commands in an isolated Core process.

```sh
python -m unittest discover -s tests -p test_bridge.py
```

Testing through Supervisor on a live Home Assistant OS installation is still pending.
