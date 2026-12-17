"""Per-request language. Never store translated messages in shared state."""
from contextvars import ContextVar

from i18n_files import EN as FILES
from i18n_runtime import EN as RUNTIME
from i18n_ui import EN as UI

language = ContextVar("language", default="de")
EN = {
    **FILES, **RUNTIME, **UI,
    "Ungültige oder abgelaufene Sitzung.": "Session invalid or expired.",
    "Sicherheitskopie nicht gefunden.": "Backup not found.",
    "Löschen abgebrochen. Prüfen Sie unter Geräte & Dienste, ob die Integration noch eingerichtet ist.":
        "Deletion cancelled. Check Devices & services to see whether the integration is still configured.",
    "Es wurde keine ZIP-Datei ausgewählt.": "No ZIP file selected.",
    "Es sind ausschließlich ZIP-Dateien zulässig.": "Only ZIP files are supported.",
    "Home Assistant wird neu gestartet.": "Home Assistant is restarting.",
    "Die Datei ist größer als {limit} MB.": "The file exceeds {limit} MB.",
    "Die ZIP-Datei ist beschädigt oder unvollständig.": "The ZIP file is damaged or incomplete.",
    "Dateioperation fehlgeschlagen. Prüfen Sie Speicherplatz, Berechtigungen und das App-Protokoll.":
        "File operation failed. Check free space, permissions and the app log.",
    "Interner Fehler. Details stehen im App-Protokoll.": "Internal error. See the app log for details.",
    "Anfrage fehlgeschlagen (HTTP {code}).": "Request failed (HTTP {code}).",
}


def tr(message: str, **values: object) -> str:
    """Format after translation, keeping variable data out of the dictionary."""
    template = EN.get(message, message) if language.get() == "en" else message
    return template.format(**values) if values else template
