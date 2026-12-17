"""English translations for activation, Supervisor and app update checks."""

EN = {
    # Home Assistant activation
    "Unter Einstellungen → Geräte & Dienste können Sie die Integration jetzt hinzufügen.":
        "You can now add the integration under Settings → Devices & services.",
    "Der Marketplace hat die Deinstallation bestätigt.":
        "The Marketplace confirmed the uninstall.",
    "Der Marketplace fordert für diese Änderung einen Neustart an.":
        "The Marketplace requires a restart to apply this change.",
    "Home Assistant hat die Integration aus der Liste entfernt.":
        "Home Assistant removed the integration from the list.",
    "Home Assistant hat den bisherigen Code bereits geladen.":
        "Home Assistant has already loaded the previous code.",
    "Für diese Integration ist bereits ein Eintrag in Home Assistant vorhanden.":
        "This integration already has a configuration entry in Home Assistant.",
    "Die Integration hat keinen Einrichtungsdialog. Prüfen Sie auch die YAML-Konfiguration.":
        "This integration has no setup dialog. Check the YAML configuration as well.",
    "Home Assistant konnte die Integration oder ihren Einrichtungsdialog nicht erkennen. Prüfen Sie die Protokolle.":
        "Home Assistant could not detect the integration or its setup dialog. Check the logs.",
    "Diese Erweiterung betrifft eine mitgelieferte Integration.":
        "This extension affects a built-in integration.",
    "Home Assistant meldet eine andere Version als die installierte.":
        "Home Assistant reports a different version from the one installed.",
    "Home Assistant konnte die Änderung im laufenden Betrieb nicht bestätigen.":
        "Home Assistant could not confirm the change while running.",
    "Die HACS Manager Bridge ist nicht aktiv. Sie können sie unter Verwaltung einrichten.":
        "HACS Manager Bridge is inactive. You can set it up under Management.",
    "Die Prüfung in Home Assistant ist fehlgeschlagen. Prüfen Sie die Protokolle.":
        "The Home Assistant check failed. Check the logs.",
    "Laden Sie das Dashboard im Browser neu.":
        "Reload the dashboard in your browser.",
    "Der Ordner www wurde neu angelegt. Home Assistant stellt ihn nach einem Neustart bereit.":
        "Home Assistant will serve the newly created www folder after a restart.",
    "Home Assistant hat das Neuladen bestätigt.":
        "Home Assistant confirmed the reload.",
    "Neuladen fehlgeschlagen. Prüfen Sie, ob der zugehörige Dienst eingerichtet ist.":
        "Reload failed. Check that the corresponding service is set up.",
    "Prüfen Sie die Änderung im zugehörigen Dienst.":
        "Check the change in the corresponding service.",
    "Fügen Sie nach dem Neustart unter Geräte & Dienste die HACS Manager Bridge hinzu.":
        "After restarting, add HACS Manager Bridge under Devices & services.",
    "Für die Bridge wird Home Assistant Core ab 2026.12.2 benötigt.":
        "The bridge requires Home Assistant Core 2026.12.2 or later.",
    "Die Bridge kann nur im normalen Betrieb installiert werden.":
        "You can only install the bridge when Home Assistant is running in normal mode.",
    "Der Zielordner der Bridge ist bereits belegt oder verlinkt.":
        "The bridge folder already exists or is a symbolic link.",
    # Supervisor and Core WebSocket
    "SUPERVISOR_TOKEN ist nicht verfügbar.":
        "SUPERVISOR_TOKEN is unavailable.",
    "Supervisor ist nicht erreichbar: {exc}":
        "Cannot reach the Supervisor: {exc}",
    "Supervisor-Anfrage wurde abgelehnt ({status}): {detail}":
        "The Supervisor rejected the request ({status}): {detail}",
    "Supervisor-Anfrage fehlgeschlagen.":
        "The Supervisor request failed.",
    "Supervisor lieferte keine gültigen App-Informationen.":
        "The Supervisor returned invalid app information.",
    "Unerwartete WebSocket-Antwort: {reply}":
        "Unexpected WebSocket response: {reply}",
    "Home-Assistant-Authentifizierung fehlgeschlagen: {auth}":
        "Home Assistant authentication failed: {auth}",
    "WebSocket-Befehl fehlgeschlagen.":
        "The WebSocket command failed.",
    "Home-Assistant-WebSocket nicht erreichbar: {exc}":
        "Cannot connect to the Home Assistant WebSocket: {exc}",
    "Der Marketplace lieferte keine Repository-Liste.":
        "The Marketplace did not return a list of repositories.",
    "HACS lieferte keine Repository-Liste.":
        "HACS did not return a list of repositories.",
    "Home Assistant meldet keine gültige Ressourcenliste.":
        "Home Assistant returned an invalid resource list.",
    # Update checks
    "Update-Prüfung wurde noch nicht ausgeführt.":
        "No update check has run yet.",
    "Die App-Version hat sich geändert. Der Update-Status wird neu geprüft.":
        "The app version has changed. Checking for updates again.",
    "Automatische Update-Prüfung ist deaktiviert.":
        "Automatic update checks are disabled.",
    "Update-Prüfung ist außerhalb von Home Assistant OS nicht verfügbar.":
        "Update checks are only available on Home Assistant OS.",
    "Unerwarteter Fehler bei der Update-Prüfung.":
        "An unexpected error occurred while checking for updates.",
    "Update-Prüfung wird automatisch erneut versucht.":
        "The app will check for updates again automatically.",
    "Neueste App-Version wird geprüft …":
        "Checking for the latest app version …",
    "Supervisor ist nicht erreichbar.":
        "Cannot reach the Supervisor.",
    "Neue Version {latest} ist verfügbar.":
        "Version {latest} is available.",
    "Die installierte App-Version ist aktuell.":
        "The installed app is up to date.",
    "Der App-Store konnte nicht vollständig aktualisiert werden.":
        "The app store could not be fully refreshed.",
    "Update-Status konnte nicht ermittelt werden.":
        "Could not determine the update status.",
}
