# Version 20261217.102021

## Update

1. Den App-Store in Home Assistant neu laden und **HACS Erweiterungsmanager** aktualisieren.
2. Die App starten und bei einem noch geöffneten Fenster die Seite aktualisieren.
3. Für die direkte Erkennung lokaler ZIP-Integrationen unter **Verwaltung** die optionale Bridge installieren. Home Assistant Core einmal neu starten, anschließend **HACS Manager Bridge** unter **Geräte & Dienste → Integration hinzufügen** einrichten.

Die bisherige App-Konfiguration bleibt gültig. Eine lokal hochgeladene ZIP wird jetzt direkt installiert. Das vorherige Paket wird bei jedem Austausch gesichert, auch wenn Sicherungen vor dem Löschen deaktiviert sind. Für Änderungen an laufenden Integrationen kann weiterhin ein Core-Neustart nötig sein.

## Prüfung

Die Tests unter `tests/` prüfen API-Aufrufe, Archivverarbeitung, Wiederherstellung, Marketplace und HACS in temporären Verzeichnissen. Sie verwenden simulierte Antworten für Supervisor und Marketplace. Der separate Bridge-Test verwendet die echte Loader-, Config-Flow- und WebSocket-Implementierung von Home Assistant Core 2026.12.2 in einem isolierten Prozess.

Zum Ausführen im App-Verzeichnis mit den Python-Abhängigkeiten des Dockerfiles:

```sh
python -m unittest discover -s tests
```

Der Bridge-Test wird ohne Home Assistant übersprungen. In einer separaten Python-3.14-Umgebung mit `homeassistant==2026.12.2` kann er einzeln ausgeführt werden.

```sh
python -m unittest discover -s tests -p test_bridge.py
```

Ein Test über den Supervisor einer produktiven Home-Assistant-OS-Installation steht aus.
