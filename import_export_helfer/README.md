[![Version](https://img.shields.io/badge/version-20261208.174236-blue)](https://github.com/Q14siX/homeassistant-apps/tree/main/import_export_helfer) [![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/Q14siX/homeassistant-apps/blob/main/LICENSE) ![Languages](https://img.shields.io/badge/languages-1-blue.svg)

-----

# Import / Export Helfer – Home Assistant Add-on

<a href="https://buymeacoffee.com/q14six"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" width="200"></a>

Ein Add-on, um **einzelne Home‑Assistant‑Elemente gezielt zu exportieren und wieder zu importieren** – ideal zum Migrieren zwischen Instanzen oder für punktuelle Backups (Helfer, Automationen, Skripte, Szenen, Blueprints).

> Aktive App: [Import / Export Helfer im Sammel-Repository](https://github.com/Q14siX/homeassistant-apps/tree/main/import_export_helfer). Das frühere Einzelrepository ist archiviert und erhält keine neuen Versionen.

-----

## 🏷️ Lesbare Dateinamen für Automationen (20261208.174236)

Beim Export einzelner Automationen verwendet das ZIP-Archiv jetzt den **Alias** statt der internen numerischen ID als Dateinamen. Beispiel: Aus `automation_1769000049534.yaml` wird `automation_wohnzimmerlicht_einschalten.yaml`. Das gilt sowohl für YAML-Automationen (`.yaml`) als auch für gespeicherte Automationen (`.json`).

- Umlaute werden in Dateinamen lesbar umgesetzt (z. B. `ü` → `ue`); Sonderzeichen, Leerzeichen und Pfadtrennzeichen werden sicher bereinigt.
- Doppelte Aliasnamen erhalten einen eindeutigen Zusatz, damit im ZIP keine Datei überschrieben wird.
- Ist kein verwendbarer Alias vorhanden, wird weiterhin die ID als Dateiname verwendet.
- Die ursprünglichen Automations-IDs und YAML-/JSON-Inhalte bleiben unverändert. `export_manifest.json` verweist auf die tatsächlich erzeugten Dateien und erhält die eindeutige ID, damit bestehende Importabläufe funktionieren.
- Bereits erzeugte ältere ZIP-Exporte können weiterhin importiert werden, da der Import seine Zuordnung aus `export_manifest.json` liest.

## ✨ Funktionen

  - Export einzelner Elemente (z. B. **Helper**, **Automationen**, **Skripte**, **Szenen**, **Blueprints**)
  - Erkennung von Konflikten beim Import (z. B. `unique_id`, Namen) und Auswahl, wie damit verfahren wird
  - Unterstützung für **.storage** (UI‑Elemente) **und** YAML‑Dateien (z.B. `automations.yaml`, `scripts.yaml`)
  - **Vollständig responsive Benutzeroberfläche** – optimiert für Desktop und Mobilgeräte.
  - **Ingress‑Web‑UI** für einfache Bedienung (kein Port nötig)

> Typischer Anwendungsfall: Du betreibst eine zweite HA‑Instanz zu Testzwecken und willst Elemente **gezielt** zwischen Instanzen übertragen.

-----

## 📸 Screenshots

Die Benutzeroberfläche ist vollständig responsiv und passt sich an alle Bildschirmgrößen an.
### Desktop-Ansicht

| Exportieren | Importieren |
| :---: | :---: |
| ![DesktopExportieren](images/desktop_export.png) | ![DesktopImportieren](images/desktop_import.png) |

### Mobile-Ansicht

| Exportieren | Importieren |
| :---: | :---: |
| ![MobilExportieren](images/mobil_export.png) | ![MobilImportieren](images/mobil_import.png) |

-----

## 🧩 Installation (Add-on-Repository)

1.  In Home Assistant: **Einstellungen → Add-ons → Add-on‑Store → ⋮ (oben rechts) → Repositories**
2.  Repository‑URL eintragen:  
       `https://github.com/Q14siX/homeassistant-apps`
3.  Das Add-on **„Import / Export Helfer“** auswählen → **Installieren** → **Starten** → **Öffnen**

> Hinweis: Das Repo kann **ein einzelnes Add-on** enthalten. Achte darauf, dass im Repo‑Root eine `repository.json` liegt und das Add-on in einem Unterordner (z. B. `import_export_helfer/`) mit `config.yaml` vorhanden ist.

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FQ14siX%2Fhomeassistant-apps)

**Aktive Repository-Struktur:**

```text
homeassistant-apps/
├── repository.yaml
├── README.md
└── import_export_helfer/
    ├── config.yaml
    ├── Dockerfile
    ├── README.md
    ├── RELEASE.md
    └── app/
        └── main.py
```

In der Repository-Wurzel liegt die bereits vorhandene `repository.yaml`; eine zusätzliche `repository.json` ist nicht erforderlich.

-----

## 🔄 Update wird im Home-Assistant-App-Store nicht angeboten?

**Wichtig für bestehende Installationen:** Die frühere eigenständige Quelle `https://github.com/Q14siX/ha_import_export_helfer` ist **archiviert** und enthält nur `v20251107.1623`. Neue Versionen wie `20261208.174236` erscheinen ausschließlich in `https://github.com/Q14siX/homeassistant-apps`.

Home Assistant bildet die interne App-ID aus **Repository-ID und App-Slug**. Eine Installation aus dem alten Einzelrepository erhält daher **keine Updates** aus dem neuen Sammelrepository, selbst wenn App-Name und Slug identisch sind. Die Umstellung lässt sich nicht durch bloßes Neuladen der Repository-Daten beheben.

**Migration auf die dauerhaft gepflegte Quelle:** Vollständige Home-Assistant-Sicherung erstellen, das Sammelrepository `https://github.com/Q14siX/homeassistant-apps` im App-Store hinzufügen, anschließend die alte Installation aus dem Einzelrepository entfernen und die App aus dem Sammelrepository neu installieren. Vor dem Entfernen bestehende App-Einstellungen dokumentieren. Auch bei gleichen Namen bitte die Repository-Herkunft prüfen. Automationen und andere Home-Assistant-Konfigurationsdaten bleiben außerhalb dieser App unter `/config`; vor jeder Migration trotzdem sichern.

**Alternative ohne Neuinstallation:** Das alte Einzelrepository müsste von seinem Eigentümer zunächst entarchiviert und die neue Version dort veröffentlicht werden. Derzeit ist das Repository schreibgeschützt.

**Wenn die App bereits aus `homeassistant-apps` installiert wurde:** App-Store-Daten neu laden. Falls die Version danach nicht erscheint, zunächst Supervisor-Protokolle auf einen Fehler bei der Repository-Verarbeitung prüfen. Auf älteren Home-Assistant-Versionen kann zudem die Update-Entität kurzzeitig einen veralteten Stand anzeigen.

## ⚙️ Konfiguration / Betrieb

  - **Ingress** (empfohlen):  
      `ingress: true` im `config.yaml` des Add-ons.  
      *Kein* `ports:` notwendig. *Kein* `webui:` erforderlich.
  - **Statische Dateien** (UI): In der App **relative Pfade** verwenden (z. B. in Flask `url_for(...)`), damit Ingress korrekt rendert.
  - **Dateizugriff**: Für Export/Import wird Lese-/Schreibzugriff auf `/config` benötigt.
      - In `config.yaml`: `map: ["config:rw"]`
  - **Rollen**: Falls Supervisor‑APIs genutzt werden: `hassio_role: admin`

-----

## 🚀 Images (Optional: schnelleres Installieren)

Lässt du `image:` im `config.yaml` **weg**, baut der Supervisor lokal aus dem `Dockerfile`.  
Für schnellere Installation kannst du Multi‑Arch‑Images via **GHCR** bereitstellen und im Add-on setzen:

```yaml
image: "ghcr.io/q14six/import_export_helfer-{arch}"
```

Minimaler GitHub‑Actions‑Workflow (multi‑arch Build bei Git‑Tag):

```yaml
name: Build & Push Add-on
on:
  push:
    tags: ['*']

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-qemu-action@v3
      - uses: docker/setup-buildx-action@v3
      - name: Login GHCR
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Build & Push (multi-arch)
        uses: docker/build-push-action@v6
        with:
          context: ./import_export_helfer
          platforms: linux/amd64,linux/arm64,linux/arm/v7
          push: true
          tags: |
            ghcr.io/${{ github.repository_owner }}/import_export_helfer-amd64:${{ github.ref_name }}
            ghcr.io/${{ github.repository_owner }}/import_export_helfer-aarch64:${{ github.ref_name }}
            ghcr.io/${{ github.repository_owner }}/import_export_helfer-armv7:${{ github.ref_name }}
```

> **Wichtig:** Keine lokalen Image‑Namen wie `local/…` verwenden. Entweder `image:` **weglassen** (lokaler Build) oder auf eine Registry (z. B. GHCR) verweisen.

-----

## 🧪 Nutzung (kurz)

1.  Add-on starten → **Öffnen** (Ingress)
2.  **Export**: Elementtyp wählen → einzelne Einträge auswählen → Datei erzeugen.
3.  **Import**: Datei hochladen → Konflikte werden angezeigt → gewünschte Aktion wählen → importieren.

-----

## 🛠️ Troubleshooting

  - **Leeres/teilweises UI im Ingress** → Prüfe, dass alle Web‑Assets **relative Pfade** nutzen.
  - **„pull access denied for local/…“** → Entferne `image:` aus `config.yaml` **oder** verweise auf eine echte Registry (siehe oben).
  - **Rechteprobleme beim Schreiben** → `map: ["config:rw"]` im Add-on prüfen.
  - Logs ansehen: **Add-ons → Import / Export Helfer → Protokoll**.

-----

## 📦 Entwicklung lokal

  - Änderungen im Add-on‑Ordner committen und Add-on in HA neu starten.
  - Für Test‑Builds ohne Registry `image:` weglassen.
  - SemVer für `version` im `config.yaml` nutzen (z. B. `1.0.0`). Release‑Tag sollte zum Wert passen.

-----

## 📄 Lizenz

Dieses Repository steht unter der **MIT-Lizenz**. Siehe [`LICENSE`](https://github.com/Q14siX/homeassistant-apps/blob/main/LICENSE).
