"""English messages for filesystem, ZIP and dashboard operations."""

EN = {
    "Integration":
        "Integration",
    "Frontend":
        "Frontend",
    "Theme":
        "Theme",
    "Python-Skript":
        "Python script",
    "Template":
        "Template",
    "AppDaemon":
        "AppDaemon",
    "NetDaemon":
        "NetDaemon",
    "Sonstige":
        "Other",
    "Noch nicht geprüft":
        "Not checked yet",
    "Marketplace verbunden":
        "Connected to Marketplace",
    "HACS verbunden":
        "Connected to HACS",
    "Pfad liegt außerhalb der Home-Assistant-Konfiguration.":
        "The path is outside the Home Assistant configuration directory.",
    "Die Erweiterung oder ihre Quelle hat sich geändert. Bitte Liste aktualisieren.":
        "The extension or its source has changed. Refresh the list.",
    "Die zu sichernde Erweiterung existiert nicht mehr.":
        "The extension you want to back up no longer exists.",
    "Das Sicherungsziel ist kein lokaler Erweiterungspfad.":
        "Only local extensions can be backed up.",
    "Die Erweiterung enthält Links oder nicht unterstützte Dateien.":
        "The extension contains links or unsupported files.",
    "Diese Erweiterung ist geschützt und kann nicht gelöscht werden.":
        "This extension is protected and cannot be deleted.",
    "Die Erweiterung wurde verschoben oder entfernt.":
        "The extension has been moved or removed.",
    "Keine Verbindung zur Installationsquelle. Löschen abgebrochen.":
        "Cannot connect to the installation source. Deletion cancelled.",
    "Unbekannte Installationsquelle.":
        "Unknown installation source.",
    "Der Marketplace kann diese Integration nicht entfernen. Sie ist in Home Assistant noch eingerichtet.":
        "Marketplace cannot remove this integration while it is still configured in Home Assistant.",
    "Deinstallation nicht bestätigt. {exc}":
        "Could not confirm the uninstall. {exc}",
    "Die Installationsquelle hat noch Dateien zurückgelassen. Bitte die Liste aktualisieren und die Installation prüfen.":
        "The installation source left some files behind. Refresh the list and check the installation.",
    "Die ZIP-Datei überschreitet die konfigurierte Maximalgröße.":
        "The ZIP file exceeds the configured size limit.",
    "Die ZIP-Datei kann nicht entpackt werden.":
        "Could not extract the ZIP file.",
    "Die Erweiterung ist bereits installiert.":
        "This extension is already installed.",
    "Temporäre Sicherheitskopie konnte nicht bereinigt werden: {exc}":
        "Could not remove the temporary backup. {exc}",
    "Lokale ZIPs werden nicht automatisch im Marketplace registriert.":
        "Marketplace does not automatically register extensions installed from local ZIP files.",
    "Der Zielpfad passt nicht zum Erweiterungstyp.":
        "The destination path does not match the extension type.",
    "Die Integrationsdomain ist geschützt oder passt nicht zum Ziel.":
        "The integration domain is protected or does not match the destination.",
    "In der manifest.json fehlt eine gültige Versionsangabe.":
        "The manifest.json file must specify a valid version.",
    "Symbolische Links sind im Installationsziel nicht erlaubt.":
        "Symbolic links are not allowed in the installation path.",
    "Die Erweiterung passt nicht zum vorhandenen Ziel.":
        "The extension does not match the existing destination.",
    "Unbekanntes Sicherungsformat.":
        "Unknown backup format.",
    "Die Sicherung enthält keinen gültigen Zielpfad.":
        "The backup does not contain a valid destination path.",
    "Die Sicherungsdaten passen nicht zum Zielpfad.":
        "The backup data does not match the destination path.",
    "Die Sicherung enthält eine unbekannte Erweiterungskategorie.":
        "The backup contains an unknown extension type.",
    "Die Sicherung enthält einen ungültigen Nutzdatenpfad.":
        "The path to the extension files in the backup is invalid.",
    "Die Sicherung enthält die erwartete Datei nicht.":
        "The expected file is missing from the backup.",
    "Die Sicherung enthält einen ungültigen Nutzdatentyp.":
        "The backup contains an invalid payload type.",
    "Die Prüfsumme der Sicherung ist ungültig.":
        "The backup checksum is invalid.",
    "Mehrere Integrationen gefunden. Bitte pro ZIP nur eine Erweiterung verwenden.":
        "Multiple integrations found. Include only one extension per ZIP file.",
    "Die Integration enthält keine gültige manifest.json mit einer Domain.":
        "The integration needs a valid manifest.json file that specifies a domain.",
    "Mehrere Erweiterungsverzeichnisse gefunden.":
        "Multiple extension directories found.",
    "Bitte nur eine Erweiterung je ZIP hochladen.":
        "Upload only one extension per ZIP file.",
    "Für ein Python-Skript muss die ZIP genau eine .py-Datei enthalten.":
        "A Python script ZIP must contain exactly one .py file.",
    "Für ein Template ist genau eine .jinja-Datei erforderlich.":
        "A template requires exactly one .jinja file.",
    "Der Erweiterungstyp ist nicht eindeutig. Bitte eine ZIP mit genau einer Erweiterung wählen.":
        "Could not determine the extension type. Choose a ZIP file containing exactly one extension.",
    "Die Integration enthält keine gültige manifest.json.":
        "The integration does not contain a valid manifest.json file.",
    "Die Domain der Integration stimmt nach dem Kopieren nicht überein.":
        "The integration domain changed while copying the files.",
    "Die Integration enthält keine __init__.py.":
        "The integration is missing its __init__.py file.",
    "Der Dateityp passt nicht zur Erweiterung.":
        "The file type does not match the extension.",
    "Die Erweiterung konnte nicht in den Zielbereich kopiert werden.":
        "Could not copy the extension to its destination.",
    "Der Inhalt passt nicht zum Erweiterungstyp.":
        "The contents do not match the extension type.",
    "Die vorhandene Installation gehört nicht zur erkannten Domain.":
        "The existing installation belongs to a different domain.",
    "Die hochgeladene Datei ist keine gültige ZIP-Datei.":
        "The uploaded file is not a valid ZIP archive.",
    "Die ZIP-Datei ist leer.":
        "The ZIP file is empty.",
    "Die ZIP-Datei enthält einen unsicheren Pfad.":
        "The ZIP file contains an unsafe path.",
    "ZIPs mit doppelten Pfaden oder Passwort sind nicht unterstützt.":
        "ZIP files with duplicate paths or password protection are not supported.",
    "Symbolische Links in ZIP-Dateien sind nicht erlaubt.":
        "ZIP files cannot contain symbolic links.",
    "Die entpackten Daten überschreiten das Sicherheitslimit.":
        "The extracted files exceed the safety limit.",
    "Die ZIP-Datei weist ein verdächtiges Kompressionsverhältnis auf.":
        "The ZIP file has a suspiciously high compression ratio.",
    "Pfad existiert nicht: {path}":
        "The path {path} does not exist.",
    "Der Name der Dashboard-Ressource stimmt nicht überein.":
        "The dashboard resource name does not match.",
    "Installation abgebrochen: {exc}":
        "Installation cancelled. {exc}",
    "Löschen abgebrochen: {exc}":
        "Deletion cancelled. {exc}",
    "Ungültige hacs.json im Dashboard-Paket.":
        "The dashboard package contains an invalid hacs.json file.",
    "hacs.json muss ein JSON-Objekt enthalten.":
        "The hacs.json file must contain a JSON object.",
    "Die Erweiterung ist kein JavaScript/CSS-Modul.":
        "The extension must be a JavaScript or CSS module.",
    "Ungültiger 'filename' in hacs.json.":
        "The 'filename' field in hacs.json is invalid.",
    "Unsicherer Ressourcen-Dateiname in hacs.json.":
        "The resource filename in hacs.json is unsafe.",
    "Die in hacs.json definierte Ressource '{filename}' fehlt im Paket.":
        "The package is missing the resource '{filename}' specified in hacs.json.",
    "Kein JavaScript/CSS in Hauptverzeichnis oder dist/ gefunden.":
        "No JavaScript or CSS file was found in the root directory or dist/.",
    "Mehrere mögliche Dashboard-Ressourcen gefunden. Bitte den Einstiegspunkt in hacs.json als 'filename' angeben.":
        "Multiple dashboard resources found. Specify the entry point in the 'filename' field of hacs.json.",
    "Erweiterung liegt nicht unter www/community.":
        "The extension is outside www/community.",
    "Erweiterung benötigt einen eigenen Unterordner.":
        "The extension needs its own subfolder.",
    "Ressourcendatei liegt außerhalb von www.":
        "The resource file is outside the www directory.",
    "Ungültige Dashboard-Ressourcenliste von Home Assistant.":
        "Home Assistant returned an invalid list of dashboard resources.",
    "Dashboard-Ressource ohne gültige ID.":
        "The dashboard resource has no valid ID.",
    "Lovelace konnte nicht abgefragt werden: {exc}":
        "Could not query Lovelace. {exc}",
    "Dashboard-Ressourcen werden durch YAML verwaltet (lovelace: resource_mode: yaml). Die API darf sie nicht verändern.":
        "Dashboard resources are managed in YAML (lovelace: resource_mode: yaml). The API cannot change them.",
    "Mehrere Ressourcen für '{filename}' vorhanden. Bitte Duplikate bereinigen.":
        "Multiple resources found for '{filename}'. Remove the duplicates.",
    "Home Assistant konnte die Ressource nicht aktualisieren: {exc}":
        "Home Assistant could not update the resource. {exc}",
    "Home Assistant konnte die Ressource nicht anlegen (möglicherweise YAML-Modus oder nicht unterstützte API): {exc}":
        "Home Assistant could not create the resource. Check whether YAML mode is active or the API is unsupported. {exc}",
    "Home Assistant hat die neue Ressource nicht bestätigt.":
        "Home Assistant did not confirm the new resource.",
    "Registrierung und Rücknahme konnten nicht bestätigt werden. Bitte die Dashboard-Ressourcen überprüfen.":
        "Could not confirm registration or rollback. Check the dashboard resources.",
    "Ungültiges Frontend-Erweiterungsziel.":
        "Invalid frontend extension destination.",
    "Nur vollständige Dashboard-Plugins können gelöscht werden.":
        "Only entire dashboard plugins can be deleted.",
    "Die Ressource konnte nicht entfernt werden; Dateien bleiben erhalten: {exc}":
        "Could not remove the resource. The files are unchanged. {exc}",
}
