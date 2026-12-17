# HACS Manager

[Deutsch](https://github.com/Q14siX/homeassistant-apps/blob/main/hacs_extension_manager/DOCS.md#deutsch) · [English](https://github.com/Q14siX/homeassistant-apps/blob/main/hacs_extension_manager/DOCS.md#english)

## Deutsch

### App hinzufügen

1. In Home Assistant **Einstellungen → Apps → App-Store** öffnen.
2. Im Menü **Repositorys** wählen und `https://github.com/Q14siX/homeassistant-apps` hinzufügen.
3. **HACS Erweiterungsmanager** installieren oder aktualisieren und die App starten.
4. Über **Weboberfläche öffnen** aufrufen oder **In Seitenleiste anzeigen** aktivieren.

Die App benötigt den Home-Assistant-Supervisor und ist für Administratoren bestimmt. Sie kann Erweiterungen im Konfigurationsordner verändern. Verwenden Sie nur ZIP-Dateien aus vertrauenswürdigen Quellen und halten Sie eine vollständige Home-Assistant-Sicherung bereit.

### Sprache und Darstellung

Beim ersten Öffnen richtet sich die App nach der Browsersprache. Wählen Sie oben rechts neben **Verwaltung** die gewünschte Sprache. Der Browser speichert Ihre Auswahl für den nächsten Aufruf. In einem anderen Browser oder nach dem Löschen der Websitedaten können Sie die Sprache erneut wählen.

Die Tag- und Nachtansicht folgt dem System. Für einen Sprachwechsel und das App-Update auf Version 20261217.104000 ist kein Core-Neustart nötig. Eine bereits eingerichtete Bridge bleibt aktiv.

### Optionale Bridge einrichten

Die mitgelieferte **HACS Manager Bridge** erweitert Home Assistant Core ab Version 2026.12.2 um eine Prüfung für lokal installierte Integrationen. Die App funktioniert auch ohne Bridge. Dann empfiehlt sie nach dem Austausch von Integrationsdateien vorsorglich einen Neustart.

1. Oben rechts **Verwaltung** öffnen. Auf kleinen Displays ist das die Schaltfläche mit den zwei Reglern.
2. **Bridge installieren** wählen und bestätigen. Die App kopiert die mitgelieferten Dateien nach `custom_components/hacs_manager_bridge`. Ein vorhandenes Verzeichnis wird nicht überschrieben.
3. **Ansehen → Jetzt neu starten** wählen. Es genügt ein Neustart von Home Assistant Core.
4. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **HACS Manager Bridge** suchen und die Einrichtung bestätigen.
5. Die Liste im Manager aktualisieren. Unter **Verwaltung** wird die geladene Bridge-Version angezeigt.

Die HACS Manager Bridge verwendet jetzt das blaue Manager-Icon. Beim Start ergänzt die App die fehlende Datei bei einer unveränderten Bridge aus der Vorversion. Eigene Icons bleiben erhalten. Die Datei liegt unter `custom_components/hacs_manager_bridge/brand/icon.png`. Bei aktiver Bridge stößt der Manager eine erneute Erkennung an. Laden Sie bei Bedarf **Geräte & Dienste** im Browser neu. Ist die Bridge beim App-Start nicht erreichbar, erscheint das Icon beim nächsten Einlesen der Integrationen. Die Bridge muss dafür nicht neu installiert werden.

Die Bridge liest die Liste benutzerdefinierter Integrationen neu ein und prüft unter anderem die Domain, die Version und den Einrichtungsdialog. Nur Administratoren dürfen die beiden WebSocket-Befehle der Bridge aufrufen. Sie entlädt keinen laufenden Python-Code. Ihre internen Core-Schnittstellen können sich mit Home-Assistant-Updates ändern. Wenn die Prüfung nicht möglich ist, empfiehlt der Manager einen Neustart.

Zum Deaktivieren die Bridge unter **Geräte & Dienste** deaktivieren oder entfernen. Zum vollständigen Entfernen anschließend nur den Ordner `custom_components/hacs_manager_bridge` entfernen und Core neu starten. Die App selbst löscht den Ordner nicht.

### Installieren, aktualisieren oder wiederherstellen

1. Klicken Sie an eine beliebige Stelle der Uploadfläche oder auf **ZIP installieren**. Wählen Sie eine oder mehrere ZIP-Dateien aus. Alternativ ziehen Sie die Dateien gemeinsam auf die Fläche.
2. **Die Installation beginnt sofort.** Der Manager verarbeitet die Dateien nacheinander in der Reihenfolge der Auswahl. Er erkennt den Typ und das Ziel jeder Erweiterung. Bei Integrationen bestimmt die Domain aus der `manifest.json` den Zielordner.
3. Prüfen Sie die Ergebnisse pro Datei und laden Sie bei Bedarf die zugehörigen Sicherheitskopien herunter. Schlägt eine Installation fehl, fährt der Manager mit der nächsten Datei fort.

**Achten Sie auf die Reihenfolge.** Auch eine ältere Version kann eine neuere ersetzen. Enthält die Auswahl mehrere Versionen derselben Erweiterung, bleibt die zuletzt erfolgreich installierte Version auf der Festplatte.

Verwenden Sie pro ZIP genau eine Erweiterung. Unterstützt werden Integrationen mit `manifest.json`, Versionsangabe und `__init__.py`, Dashboard-Karten, Themes, Python-Skripte, Jinja-Templates, AppDaemon- und NetDaemon-Anwendungen. Integrationen dürfen direkt im Archiv, in einem Unterordner oder in einem GitHub-Archiv unter `custom_components/<domain>` liegen. Bei mehrdeutigen Paketen die gewünschte Erweiterung einzeln verpacken.

Vor dem Austausch prüft die App die neue Version in einem temporären Verzeichnis und sichert die vorhandene Erweiterung. Die Sicherung ist über die Erfolgsmeldung sofort als ZIP herunterladbar. Schlägt die Sicherung fehl, bleibt die bisherige Version erhalten. Scheitert der Dateiaustausch oder die Registrierung der Dashboard-Ressource, versucht die App, den vorherigen Stand wiederherzustellen. Ein späterer Fehler beim Neuladen von Home Assistant macht die erfolgreiche Dateiinstallation nicht rückgängig.

ZIP-Sicherungen aus dem Manager enthalten `hacs-extension-manager.json` und die Dateien unter `payload/`. Zur Wiederherstellung die Sicherung wie eine gewöhnliche ZIP auswählen. Die App prüft den SHA-256-Wert und den Zielpfad. Die Sicherung umfasst die Erweiterungsdateien. Für die Konfiguration, Geräte und Entitäten wird eine vollständige Home-Assistant-Sicherung benötigt.

### Wann ist ein Neustart nötig?

| Änderung | Nächster Schritt |
| --- | --- |
| Neu erkannte Integration mit Einrichtungsdialog | Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** einrichten. |
| Update vor der ersten Einrichtung | Die Bridge prüft, ob Core die neue Version unmittelbar zur Einrichtung anbieten kann. |
| Bereits geladene, konfigurierte oder per YAML eingerichtete Integration | Core neu starten. Bei YAML die Anleitung der jeweiligen Integration beachten. |
| Dashboard-Karte | Dashboard im Browser neu laden. Wurde der Ordner `www` erstmals angelegt, kann zuvor ein Core-Neustart nötig sein. |
| Theme, Jinja-Template oder Python-Skript | Die App fordert den passenden Dienst zum Neuladen an. Bei Fehlern Dienst und Konfiguration prüfen. |
| AppDaemon oder NetDaemon | Im jeweiligen Dienst prüfen, ob er die Änderung übernommen hat. |

Der Manager zeigt ausstehende Änderungen gesammelt an. Über **Ansehen** erhalten Sie die Gründe. **Später** lässt die Hinweise stehen. **Jetzt neu starten** fordert den Neustart von Core beim Supervisor an. Ohne Bestätigung startet der Manager Home Assistant nicht neu.

Auch wenn Sie Home Assistant außerhalb der App neu starten, prüft der Manager den Neustart automatisch. Sobald er ihn bestätigen kann, entfernt er die zugehörigen lokalen Hinweise. Bei unklarem Status bleiben sie sichtbar. Ein Neustart der App allein reicht für Änderungen an laufenden Integrationen nicht aus. Home Assistant verwaltet die Meldungen des Marketplace separat.

### Tabelle und Aktionen

- Die Suche reagiert während der Eingabe. Sie berücksichtigt Namen, Domain, Pfad, Repository, Quelle, Kategorie und Version.
- Quelle und Kategorie wirken sofort zusammen mit der Suche. **Alle** hebt den Quellenfilter auf.
- Ein Klick auf eine Spaltenüberschrift sortiert die Tabelle. Ein weiterer Klick kehrt die Reihenfolge um. Auf schmalen Bildschirmen enthält die Sortierauswahl auch ausgeblendete Spalten.
- Ein Klick oder Tipp auf die Zeile öffnet die Details der Erweiterung. Enthält der Eintrag ein gültiges GitHub-Repository im Format `Inhaber/Repository`, öffnet sich das Projekt über diesen Link in einem neuen Tab.
- Das Menü rechts in jeder Zeile enthält **Details**, **Sichern**, **Sichern & löschen** und **Löschen**. Löschen erfordert eine Bestätigung. Bei geschützten Einträgen ist es gesperrt.
- **Sichern & löschen** startet den Download vor der Löschung. Der Browser kann der App nicht bestätigen, dass eine Datei tatsächlich gespeichert wurde. Wer den Download zuerst kontrollieren möchte, verwendet **Sichern** und danach **Löschen**.

### Quellen und Dashboard-Ressourcen

Die App liest den Marketplace und bei älteren Installationen HACS über WebSocket aus. Einträge werden mit den vorhandenen Dateien abgeglichen. Die lokale Versionsangabe einer Integration stammt aus dem Manifest. Die laufende Version kann bis zum Neustart abweichen. Eine lokale ZIP wird durch den Upload nicht als Marketplace-Download registriert. Bei lokal überschriebenen Marketplace-Paketen kann der Katalog noch eine frühere Version führen.

Bei fehlender Verbindung zeigt der Manager nur den Dateibestand. Kontrollieren Sie die Quelle vor dem Löschen. Eine vom Marketplace abgelehnte Deinstallation wird abgebrochen. Noch eingerichtete Integrationen zunächst unter **Geräte & Dienste** prüfen.

Lokale Dashboard-Karten werden über die Ressourcen-API registriert. Bei mehreren möglichen Startdateien den Dateinamen in `hacs.json` unter `filename` angeben. Bereits extern verwaltete Ressourcen bleiben erhalten. **Verwaltung → Ressourcen reparieren** ergänzt fehlende Einträge für lokale Karten mit `hacs.json`. Bei YAML-verwalteten Dashboard-Ressourcen ist die automatische Registrierung nicht möglich.

### App-Optionen

| Option | Wirkung |
| --- | --- |
| `max_upload_mb` | Maximale Größe pro ZIP-Datei in MB, standardmäßig 250. |
| `create_safety_backup` | Interne Sicherung vor dem Löschen. Ersetzungen werden immer gesichert. |
| `prefer_hacs_uninstall` | Bisheriges HACS zum Entfernen verwenden. Für den Marketplace bleibt die Deinstallation über Core aktiv. |
| `automatic_update_check` | Regelmäßig beim Supervisor nach einer neuen App-Version suchen. |
| `update_check_interval_hours` | Abstand zwischen Prüfungen in Stunden, standardmäßig 6. |

**Verwaltung → Auf Updates prüfen** lädt den App-Store neu und fragt die neueste App-Version ab. Aktualisiert wird über **Einstellungen → Apps** oder die automatische Aktualisierung des Supervisors.

Interne Sicherheitskopien liegen unter `/data/safety_backups` im persistenten App-Speicher. Heruntergeladene Archive werden auch unter `/data/archives` erstellt. Die App entfernt diese Kopien nicht automatisch. Bei häufigen Updates den freien Speicherplatz beachten.

## English

### Add the app

1. In Home Assistant, go to **Settings → Apps → App store**.
2. Open **Repositories** from the menu and add `https://github.com/Q14siX/homeassistant-apps`.
3. Install or update **HACS Erweiterungsmanager** and start the app.
4. Select **Open web UI** or enable **Show in sidebar**.

The app requires Home Assistant Supervisor and administrator access. It can change extension files in your Home Assistant configuration directory. Only use ZIP files from sources you trust and keep a full Home Assistant backup available.

### Language and appearance

The app initially follows your browser language. Use the language selector next to **Management** at the top right to choose English or German. Your browser saves the setting for future visits. If you switch browsers or clear site data, you can choose the language again.

The light and dark themes follow your system settings. You can change languages and update the app to 20261217.104000 without restarting Core. If you already set up the bridge, you can keep using it.

### Set up the optional bridge

The included **HACS Manager Bridge** lets Home Assistant Core 2026.12.2 and later check newly installed local integrations. You can also use the app without the bridge. In this case, the app recommends restarting Core after replacing integration files.

1. Open **Management** at the top right. On smaller screens, look for the button with two sliders.
2. Select **Install bridge** and confirm. The app copies the included files to `custom_components/hacs_manager_bridge`. It leaves an existing directory untouched.
3. Choose **Review → Restart now**. Only Home Assistant Core needs to restart.
4. Go to **Settings → Devices & services → Add integration**, search for **HACS Manager Bridge** and confirm setup.
5. Refresh the list in HACS Manager. **Management** now shows the bridge version running in Core.

HACS Manager Bridge now uses the blue manager icon. At startup, the app adds the missing file to an unmodified bridge from the previous release. Existing icons are preserved. The file is located at `custom_components/hacs_manager_bridge/brand/icon.png`. The manager requests a new scan if the bridge is active. Refresh **Devices & services** in your browser if needed. If the bridge is unavailable at app startup, the icon appears the next time Home Assistant scans the integrations. You can keep your existing bridge installation.

The bridge refreshes the list of custom integrations and checks the domain, installed version and availability of a setup flow. Both bridge WebSocket commands require administrator access. Code already loaded in Python stays in memory. The internal Core interfaces the bridge relies on may change in future releases. The manager recommends restarting Core if the check is unavailable.

To disable the bridge, disable or remove its entry under **Devices & services**. For a complete uninstall, follow that step by deleting only the `custom_components/hacs_manager_bridge` folder and restarting Core. The app leaves this folder in place.

### Install, update or restore an extension

1. Click anywhere in the upload area or select **Install ZIP**. Choose one or more ZIP files. You can also drag all the files into the upload area together.
2. **Installation starts immediately.** The manager processes files one at a time in selection order. It detects the type and destination of each extension. For integrations, the domain in `manifest.json` determines the destination folder.
3. Check each result and download any backups you need. If one file fails to install, the manager continues with the next file.

**Check the order of the files.** An older version can replace a newer one. If you select several versions of the same extension, the last one installed successfully stays on disk.

Use one extension per ZIP. Supported packages include integrations with a `manifest.json`, version and `__init__.py`, dashboard cards, themes, Python scripts, Jinja templates, AppDaemon apps and NetDaemon apps. An integration can be at the root of the archive, inside a folder or under `custom_components/<domain>` in a GitHub archive. If a package is ambiguous, create a ZIP containing only the extension you want to install.

Before replacing an extension, the app checks the new files in a temporary directory and backs up the existing version. You can download the backup ZIP directly from the success message. If the backup fails, the existing version stays in place. If file replacement or dashboard resource registration fails, the app attempts to restore the previous files. If Home Assistant later fails to reload, the newly installed files stay in place.

Backups created by the manager contain `hacs-extension-manager.json` and files under `payload/`. To restore a backup, select it like any other ZIP. The app verifies the SHA-256 checksum and destination. This backup covers extension files. Use a full Home Assistant backup for settings, devices and entities.

### When do I need to restart?

| Change | Next step |
| --- | --- |
| Newly detected integration with a setup flow | Go to **Settings → Devices & services → Add integration** to set it up. |
| Update before first setup | The bridge checks whether Core can offer the new version for setup immediately. |
| Integration already loaded, configured or set up in YAML | Restart Core. For YAML, also follow the integration's instructions. |
| Dashboard card | Refresh the dashboard in your browser. If the app just created the `www` folder, you may need to restart Core first. |
| Theme, Jinja template or Python script | The app requests the relevant reload action. If it fails, check that the action is available and the configuration is correct. |
| AppDaemon or NetDaemon | Check the corresponding service to confirm it has applied the change. |

The manager groups pending changes. Select **Review** to see why a restart is needed. **Later** keeps the reminders visible. **Restart now** asks Supervisor to restart Core. The manager waits for your confirmation before requesting a restart.

The manager also checks automatically for Home Assistant restarts initiated outside the app. It clears the corresponding local reminders once it confirms the restart. If the status is uncertain, reminders remain visible. Restarting only the app cannot apply changes to running integrations. Home Assistant manages Marketplace notifications separately.

### Table and actions

- Search filters the list as you type. It covers name, domain, path, repository, source, category and version.
- Source and category filters work together with the search. Choose **All** to clear the source filter.
- Select a column heading to sort. Select it again to reverse the order. The sort selector on narrow screens includes hidden columns.
- Select any row to open the extension's details. If the entry has a valid GitHub repository in the form `owner/repository`, select that link to open the project in a new tab.
- The menu at the end of each row offers **Details**, **Back up**, **Back up & delete** and **Delete**. Deletion requires confirmation and is disabled for protected entries.
- **Back up & delete** starts a download before deleting the extension. The browser cannot confirm that the file reached your device. To verify the download first, choose **Back up**, check the file and then choose **Delete**.

### Sources and dashboard resources

The app reads the Marketplace, or legacy HACS on older installations, over WebSocket and matches the entries with files on disk. The version shown for an integration comes from its local manifest. Core may still be running an earlier version until you restart it. Uploading a ZIP does not register it as a Marketplace download. After a local update to a Marketplace extension, the catalog may still list the previously installed version.

If the connection is unavailable, the manager lists only local files. Check the source before deleting. If the Marketplace rejects an uninstall request, the manager stops. Check **Devices & services** for integrations that still have a configuration entry.

The app registers local dashboard cards through the resources API. When several files could serve as the entry point, specify `filename` in `hacs.json`. The app preserves resources managed elsewhere. **Management → Repair resources** adds missing entries for local cards with a `hacs.json` file. Automatic registration is unavailable for dashboard resources managed in YAML.

### App options

| Option | Effect |
| --- | --- |
| `max_upload_mb` | Maximum size per ZIP file in MB. The default is 250. |
| `create_safety_backup` | Make an internal backup before deletion. The app always backs up files before replacing them. |
| `prefer_hacs_uninstall` | Use legacy HACS to uninstall its extensions. Core always handles Marketplace removals. |
| `automatic_update_check` | Ask Supervisor periodically if a newer version of the app is available. |
| `update_check_interval_hours` | Hours between automatic checks. The default is 6. |

**Management → Check for updates** refreshes the app store and checks the latest app version. Update the app under **Settings → Apps** or enable Supervisor's automatic updates.

Internal backups are stored in `/data/safety_backups` in persistent app storage. Archives created for download are also stored in `/data/archives`. The app keeps these copies. Check available disk space if you frequently update extensions.

[Zur deutschen Anleitung](https://github.com/Q14siX/homeassistant-apps/blob/main/hacs_extension_manager/DOCS.md#deutsch)
