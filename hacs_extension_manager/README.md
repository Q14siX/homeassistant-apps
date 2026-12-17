<p align="center">
  <img src="https://raw.githubusercontent.com/Q14siX/homeassistant-apps/main/hacs_extension_manager/logo.png" alt="HACS Erweiterungsmanager" />
</p>

# HACS Erweiterungsmanager

[![Home Assistant App](https://img.shields.io/badge/Home%20Assistant-App-41BDF5?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/apps/)
[![Version](https://img.shields.io/badge/Version-20261217.102021-blue)](https://github.com/Q14siX/homeassistant-apps/tree/main/hacs_extension_manager)
[![Architektur](https://img.shields.io/badge/Architektur-amd64%20%7C%20aarch64-informational)](https://github.com/Q14siX/homeassistant-apps)
[![Lizenz](https://img.shields.io/badge/Lizenz-MIT-green)](LICENSE)

<a href="https://buymeacoffee.com/q14six"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="200"></a>

Mit dem HACS Manager installieren, sichern und entfernen Sie Erweiterungen in Home Assistant. Die App verbindet sich mit dem Marketplace oder dem bisherigen HACS. Auch lokale Erweiterungen lassen sich über die Ingress-Oberfläche verwalten.

## Neu in 20261217.102021

- Die Tabelle lässt sich nach Name, Kategorie, Quelle, Version, Größe und Änderungsdatum sortieren. Suche und Filter greifen sofort.
- Ein ZIP-Upload startet die Installation. Vor dem automatischen Ersetzen legt die App eine Sicherung an.
- Über das Menü am Ende jeder Zeile erreichen Sie Details, Sicherung und Löschen.
- Die Oberfläche übernimmt das helle oder dunkle Farbschema des Systems.
- Die optionale **HACS Manager Bridge** erkennt geeignete neue Integrationen direkt in Home Assistant Core ab 2026.12.2. Bereits geladener Code bleibt bis zum Neustart aktiv.

## Installation und Aktualisierung

Fügen Sie dieses Repository unter **Einstellungen → Apps → App-Store → Repositorys** hinzu.

```text
https://github.com/Q14siX/homeassistant-apps
```

Installieren oder aktualisieren Sie **HACS Erweiterungsmanager** und starten Sie die App. Die Oberfläche finden Sie unter **HACS Manager**. Zugriff haben Administratoren.

## Erste Schritte

1. Für die optionale Neustartprüfung **Verwaltung → Bridge installieren** wählen. Home Assistant Core einmal neu starten. Anschließend unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** die **HACS Manager Bridge** einrichten.
2. Eine vertrauenswürdige ZIP über **ZIP installieren** auswählen oder auf der markierten Fläche ablegen. Die Installation beginnt sofort.
3. Den Hinweis zur Einrichtung oder zum Neustart beachten. Bei mehreren Änderungen genügt in der Regel ein gemeinsamer Neustart.

Lokale ZIPs werden nicht automatisch beim Marketplace registriert. Die Versionsanzeige der App bezieht sich bei Integrationen auf die installierten Dateien. Ein ausstehender Neustart kann bedeuten, dass Home Assistant noch die vorherige Version ausführt.

## Dokumentation

- [Ausführliche Dokumentation](DOCS.md)
- [Änderungsprotokoll](CHANGELOG.md)
- [Release-Hinweise](RELEASE.md)

## Lizenz

Veröffentlicht unter der [MIT-Lizenz](LICENSE).
