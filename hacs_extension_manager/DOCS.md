# HACS Erweiterungsmanager

## App hinzufügen

1. In Home Assistant **Einstellungen → Apps → App-Store** öffnen.
2. Im Menü **Repositorys** wählen und `https://github.com/Q14siX/homeassistant-apps` hinzufügen.
3. **HACS Erweiterungsmanager** installieren oder aktualisieren und die App starten.
4. Über **Weboberfläche öffnen** aufrufen oder **In Seitenleiste anzeigen** aktivieren.

Die App benötigt den Home-Assistant-Supervisor und ist für Administratoren bestimmt. Sie kann Erweiterungen im Konfigurationsordner verändern. Verwenden Sie nur ZIP-Dateien aus vertrauenswürdigen Quellen und halten Sie eine vollständige Home-Assistant-Sicherung bereit.

## Optionale Bridge einrichten

Die mitgelieferte **HACS Manager Bridge** erweitert Home Assistant Core ab Version 2026.12.2 um eine Prüfung für lokal installierte Integrationen. Die App funktioniert auch ohne Bridge. Dann empfiehlt sie nach dem Austausch von Integrationsdateien vorsorglich einen Neustart.

1. Oben rechts **Verwaltung** öffnen. Auf kleinen Displays ist das die Schaltfläche mit den zwei Reglern.
2. **Bridge installieren** wählen und bestätigen. Die App kopiert die mitgelieferten Dateien nach `custom_components/hacs_manager_bridge`. Ein vorhandenes Verzeichnis wird nicht überschrieben.
3. **Ansehen → Jetzt neu starten** wählen. Es genügt ein Neustart von Home Assistant Core.
4. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **HACS Manager Bridge** suchen und die Einrichtung bestätigen.
5. Die Liste im Manager aktualisieren. Unter **Verwaltung** wird die geladene Bridge-Version angezeigt.

Die Bridge liest die Liste benutzerdefinierter Integrationen neu ein und prüft unter anderem die Domain, die Version und den Einrichtungsdialog. Nur Administratoren dürfen die beiden WebSocket-Befehle der Bridge aufrufen. Sie entlädt keinen laufenden Python-Code. Ihre internen Core-Schnittstellen können sich mit Home-Assistant-Updates ändern. Wenn die Prüfung nicht möglich ist, empfiehlt der Manager einen Neustart.

Zum Deaktivieren die Bridge unter **Geräte & Dienste** deaktivieren oder entfernen. Zum vollständigen Entfernen anschließend nur den Ordner `custom_components/hacs_manager_bridge` entfernen und Core neu starten. Die App selbst löscht den Ordner nicht.

## Installieren, aktualisieren oder wiederherstellen

**ZIP installieren** öffnet die Dateiauswahl. Mit der Auswahl einer Datei oder dem Ablegen auf der Uploadfläche beginnt die Installation sofort. Auch eine ältere Version kann eine neuere ersetzen. Der Manager erkennt den Typ und ermittelt den Zielpfad aus dem Paket. Bei Integrationen ist die Domain aus der `manifest.json` entscheidend.

Eine ZIP sollte genau eine Erweiterung enthalten. Unterstützt werden Integrationen mit `manifest.json`, Versionsangabe und `__init__.py`, Dashboard-Karten, Themes, Python-Skripte, Jinja-Templates, AppDaemon- und NetDaemon-Anwendungen. Integrationen dürfen direkt im Archiv, in einem Unterordner oder in einem GitHub-Archiv unter `custom_components/<domain>` liegen. Bei mehrdeutigen Paketen die gewünschte Erweiterung einzeln verpacken.

Vor dem Austausch prüft die App die neue Version in einem temporären Verzeichnis und sichert die vorhandene Erweiterung. Die Sicherung ist über die Erfolgsmeldung sofort als ZIP herunterladbar. Schlägt die Sicherung fehl, bleibt die bisherige Version erhalten. Scheitert der Dateiaustausch oder die Registrierung der Dashboard-Ressource, versucht die App, den vorherigen Stand wiederherzustellen. Ein späterer Fehler beim Neuladen von Home Assistant macht die erfolgreiche Dateiinstallation nicht rückgängig.

ZIP-Sicherungen aus dem Manager enthalten `hacs-extension-manager.json` und die Dateien unter `payload/`. Zur Wiederherstellung die Sicherung wie eine gewöhnliche ZIP auswählen. Die App prüft die SHA-256-Prüfsumme und den Zielpfad. Die Sicherung umfasst die Erweiterungsdateien. Für die Konfiguration, Geräte und Entitäten wird eine vollständige Home-Assistant-Sicherung benötigt.

## Wann ist ein Neustart nötig?

| Änderung | Nächster Schritt |
| --- | --- |
| Neu erkannte Integration mit Einrichtungsdialog | Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** einrichten. |
| Update vor der ersten Einrichtung | Die Bridge prüft, ob Core die neue Version unmittelbar zur Einrichtung anbieten kann. |
| Bereits geladene, konfigurierte oder per YAML eingerichtete Integration | Core neu starten. Bei YAML die Anleitung der jeweiligen Integration beachten. |
| Dashboard-Karte | Dashboard im Browser neu laden. Wurde der Ordner `www` erstmals angelegt, kann zuvor ein Core-Neustart nötig sein. |
| Theme, Jinja-Template oder Python-Skript | Die App fordert den passenden Dienst zum Neuladen an. Bei Fehlern Dienst und Konfiguration prüfen. |
| AppDaemon oder NetDaemon | Im jeweiligen Dienst prüfen, ob er die Änderung übernommen hat. |

Der Manager zeigt ausstehende Änderungen gesammelt an. Über **Ansehen** erhalten Sie die Gründe. **Später** lässt die Hinweise stehen. **Jetzt neu starten** fordert den Neustart von Core beim Supervisor an. Ohne Bestätigung startet der Manager Home Assistant nicht neu.

Bei aktivierter Bridge erkennt der Manager beim Aktualisieren der Liste einen externen Wechsel des Core-Prozesses. Ohne Bridge können Sie einen bereits erfolgten Neustart im Dialog bestätigen. Das entfernt lokale Hinweise. Meldungen des Marketplace werden separat von Home Assistant verwaltet.

## Tabelle und Aktionen

- Die Suche reagiert während der Eingabe. Sie berücksichtigt Namen, Domain, Pfad, Repository, Quelle, Kategorie und Version.
- Quelle und Kategorie wirken sofort zusammen mit der Suche. **Alle** hebt den Quellenfilter auf.
- Ein Klick auf eine Spaltenüberschrift sortiert die Tabelle. Ein weiterer Klick kehrt die Reihenfolge um. Auf schmalen Bildschirmen enthält die Sortierauswahl auch ausgeblendete Spalten.
- Das Menü rechts in jeder Zeile enthält **Details**, **Sichern**, **Sichern & löschen** und **Löschen**. Löschen erfordert eine Bestätigung. Bei geschützten Einträgen ist es gesperrt.
- **Sichern & löschen** startet den Download vor der Löschung. Der Browser kann der App nicht bestätigen, dass eine Datei tatsächlich gespeichert wurde. Wer den Download zuerst kontrollieren möchte, verwendet **Sichern** und danach **Löschen**.
- Die Ansicht folgt dem hellen oder dunklen Farbschema des Systems.

## Quellen und Dashboard-Ressourcen

Die App liest den Marketplace und bei älteren Installationen HACS über WebSocket aus. Einträge werden mit den vorhandenen Dateien abgeglichen. Die lokale Versionsangabe einer Integration stammt aus dem Manifest. Die laufende Version kann bis zum Neustart abweichen. Eine lokale ZIP wird durch den Upload nicht als Marketplace-Download registriert. Bei lokal überschriebenen Marketplace-Paketen kann der Katalog noch eine frühere Version führen.

Bei fehlender Verbindung zeigt der Manager nur den Dateibestand. Kontrollieren Sie die Quelle vor dem Löschen. Eine vom Marketplace abgelehnte Deinstallation wird abgebrochen. Noch eingerichtete Integrationen zunächst unter **Geräte & Dienste** prüfen.

Lokale Dashboard-Karten werden über die Ressourcen-API registriert. Bei mehreren möglichen Startdateien den Dateinamen in `hacs.json` unter `filename` angeben. Bereits extern verwaltete Ressourcen bleiben erhalten. **Verwaltung → Ressourcen reparieren** ergänzt fehlende Einträge für lokale Karten mit `hacs.json`. Bei YAML-verwalteten Dashboard-Ressourcen ist die automatische Registrierung nicht möglich.

## App-Optionen

| Option | Wirkung |
| --- | --- |
| `max_upload_mb` | Maximale Größe eines Uploads in MB, standardmäßig 250. |
| `create_safety_backup` | Interne Sicherung vor dem Löschen. Ersetzungen werden immer gesichert. |
| `prefer_hacs_uninstall` | Bisheriges HACS zum Entfernen verwenden. Für den Marketplace bleibt die Deinstallation über Core aktiv. |
| `automatic_update_check` | Regelmäßig beim Supervisor nach einer neuen App-Version suchen. |
| `update_check_interval_hours` | Abstand zwischen Prüfungen in Stunden, standardmäßig 6. |

**Verwaltung → Auf Updates prüfen** aktualisiert den App-Store und fragt die neueste App-Version ab. Aktualisiert wird über **Einstellungen → Apps** oder die automatische Aktualisierung des Supervisors.

Interne Sicherheitskopien liegen unter `/data/safety_backups` im persistenten App-Speicher. Heruntergeladene Archive werden auch unter `/data/archives` erstellt. Die App entfernt diese Kopien nicht automatisch. Bei häufigen Updates den freien Speicherplatz beachten.
