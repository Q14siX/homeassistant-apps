# Q14siX.de - Home Assistant Apps

<a href="https://buymeacoffee.com/q14six"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="200"></a>

## Deutsch

[Zur App-Übersicht](#enthaltene-apps) · [English](#english)

### Repository in Home Assistant hinzufügen

Klicke auf den folgenden Button, um das Repository direkt in Home Assistant hinzuzufügen:

[![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps%2F)

Alternativ manuell:

1. Öffne in Home Assistant den App-Store.
2. Öffne oben rechts das Menü.
3. Wähle **Repositories**.
4. Füge diese Repository-URL hinzu:

```text
https://github.com/Q14siX/homeassistant-apps
```

### Enthaltene Apps

| App | Funktionen |
| --- | --- |
| [Datenexport](./datenexport/) | Speichere Entitäten, Zeitraum und Dateiformat als Profil. Exportiere Verlauf oder CSV-Zählerstände als **XLSX, CSV oder JSON**. [Berechtigungen](./datenexport/README.md#berechtigungen) |
| [Gotify Server](./gotify/) | Betreibe deinen eigenen Push-Server mit dauerhaftem Datenspeicher. Öffne die Weboberfläche über die Seitenleiste und konfiguriere Datenbank, Sicherheit und Netzwerk. |
| [HACS Erweiterungsmanager](./hacs_extension_manager/) | Installiere und entferne HACS-Erweiterungen über die Ingress-Weboberfläche. Erstelle Sicherungen und stelle sie bei Bedarf wieder her. Nur für Administratoren. |
| [Import / Export Helfer](./import_export_helfer/) | Sichere einzelne Home-Assistant-Elemente wie Helfer und YAML-Konfigurationen und stelle sie bei Bedarf wieder her. |

#### Datenexport im Alltag

Lege für deinen Stromzähler ein Profil mit **Vormonat** und **CSV** an. Beim nächsten Klick auf **Herunterladen** berechnet die App den letzten vollständigen Kalendermonat neu. Du kannst auch die **letzten X Tage**, einen festen Zeitraum oder **alle verfügbaren Daten** wählen.

**Berechtigungen für Datenexport** · Der Supervisor stellt die Zugriffe automatisch bereit. Eine manuelle Einrichtung für die App entfällt. Die App erhält Administratorrechte für die Core-API und schreibgeschützten Zugriff auf das gesamte Home-Assistant-Konfigurationsverzeichnis. [Zweck und Umfang der Berechtigungen](./datenexport/README.md#berechtigungen)

Für den Entitätsverlauf gilt die Recorder-Aufbewahrung. Dateiprofile lesen die in der CSV gespeicherten Zählerstände. Langzeitstatistiken sind ausgenommen. [Installation und Bedienung](./datenexport/DOCS.md)

---

## English

[Browse apps](#included-apps) · [Deutsch](#deutsch)

### Add this repository to Home Assistant

Use the following button to add the repository directly to Home Assistant:

[![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps%2F)

Alternatively, add it manually:

1. Open the app store in Home Assistant.
2. Open the menu in the top right corner.
3. Select **Repositories**.
4. Add this repository URL:

```text
https://github.com/Q14siX/homeassistant-apps
```

### Included apps

| App | Features |
| --- | --- |
| [Datenexport](./datenexport/) | Save entities, a time range and a file format as a profile. Export history or CSV meter readings as **XLSX, CSV or JSON**. [Permissions](./datenexport/README.md#permissions) |
| [Gotify Server](./gotify/) | Host your own push notification server with persistent storage. Open the web interface from the sidebar and configure the database, security and networking. |
| [HACS Erweiterungsmanager](./hacs_extension_manager/) | Install, back up, remove and restore HACS extensions through the Ingress web interface. Administrators only. |
| [Import / Export Helfer](./import_export_helfer/) | Back up and restore individual Home Assistant items such as helpers and YAML configurations. |

#### Using Datenexport

Create a profile for your electricity meter and select **Vormonat** (previous month) and **CSV**. Each time you click **Herunterladen** (download), the app calculates the previous calendar month. You can also select the **last X days**, a fixed date range or **all available data**.

**Datenexport permissions** · Supervisor provides access automatically. No manual app permission setup is required. The app receives administrator access to the Core API and read-only access to the entire Home Assistant configuration directory. [Permission details](./datenexport/README.md#permissions)

Recorder retention applies to entity history. File profiles read the meter readings stored in the CSV. Long-term statistics are excluded. [Setup and usage guide in German](./datenexport/DOCS.md)
