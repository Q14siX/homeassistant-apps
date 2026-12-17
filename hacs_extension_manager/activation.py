"""Activate installed files only through acknowledged Home Assistant operations."""
from __future__ import annotations

import json
import logging
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any

from manager import ManagerError
from supervisor import HomeAssistantClient, SupervisorError

_LOGGER = logging.getLogger(__name__)
BRIDGE = "hacs_manager_bridge"
BUNDLE = Path(__file__).parent / "companion" / BRIDGE
RELOAD = {
    "theme": ("frontend", "reload_themes"),
    "template": ("homeassistant", "reload_custom_templates"),
    "python_script": ("python_script", "reload"),
}
MESSAGES = {
    "ready": "Unter Einstellungen → Geräte & Dienste können Sie die Integration jetzt hinzufügen.",
    "uninstalled": "Der Marketplace hat die Deinstallation bestätigt.",
    "marketplace": "Der Marketplace fordert für diese Änderung einen Neustart an.",
    "removed": "Home Assistant hat die Integration aus der Liste entfernt.",
    "loaded": "Home Assistant hat den bisherigen Code bereits geladen.",
    "configured": "Für diese Integration ist bereits ein Eintrag in Home Assistant vorhanden.",
    "yaml": "Die Integration hat keinen Einrichtungsdialog. Prüfen Sie auch die YAML-Konfiguration.",
    "missing": "Home Assistant konnte die Integration oder ihren Einrichtungsdialog nicht erkennen. Prüfen Sie die Protokolle.",
    "builtin": "Diese Erweiterung betrifft eine mitgelieferte Integration.",
    "version_mismatch": "Home Assistant meldet eine andere Version als die installierte.",
    "unsupported": "Home Assistant konnte die Änderung im laufenden Betrieb nicht bestätigen.",
    "unavailable": "Die HACS Manager Bridge ist nicht aktiv. Sie können sie unter Verwaltung einrichten.",
    "error": "Die Prüfung in Home Assistant ist fehlgeschlagen. Prüfen Sie die Protokolle.",
    "browser": "Laden Sie das Dashboard im Browser neu.",
    "www": "Der Ordner www wurde neu angelegt. Home Assistant stellt ihn nach einem Neustart bereit.",
    "reloaded": "Home Assistant hat das Neuladen bestätigt.",
    "reload_failed": "Neuladen fehlgeschlagen. Prüfen Sie, ob der zugehörige Dienst eingerichtet ist.",
    "external": "Prüfen Sie die Änderung im zugehörigen Dienst.",
    "bridge": "Fügen Sie nach dem Neustart unter Geräte & Dienste die HACS Manager Bridge hinzu.",
}


def outcome(reason: str) -> dict[str, Any]:
    return {
        "reason": reason,
        "message": MESSAGES[reason],
        "restart_required": reason not in {"ready", "removed", "uninstalled", "browser", "reloaded", "external"},
    }


def activate(client: HomeAssistantClient, category: str, domain: str, version: str,
             operation: str, *, had_www: bool = True) -> dict[str, Any]:
    """The file transaction is complete. A failed refresh never undoes or repeats it."""
    if category == "plugin":
        return outcome("browser" if had_www else "www")
    if category in RELOAD:
        component, service = RELOAD[category]
        try:
            client.websocket_command({"type": "call_service", "domain": component, "service": service})
        except SupervisorError:
            return outcome("reload_failed")
        return outcome("reloaded")
    if category in {"appdaemon", "netdaemon"}:
        return outcome("external")
    if category != "integration" or not domain:
        return outcome("unsupported")
    try:
        result = client.websocket_command({
            "type": f"{BRIDGE}/refresh", "operation": operation,
            "domain": domain, "version": version,
        })
    except SupervisorError as exc:
        return outcome("unavailable" if exc.code in {"unknown_command", "disabled"} else "error")
    if not isinstance(result, dict) or result.get("domain") != domain:
        return outcome("error")
    reason = result.get("reason")
    expected = "ready" if operation == "install" else "removed"
    if result.get("restart_required") is False and reason == expected:
        return outcome(expected)
    if reason in ("loaded", "configured", "yaml", "missing", "builtin",
                  "version_mismatch", "unsupported"):
        return outcome(reason)
    return outcome("error")


def install_bridge(client: HomeAssistantClient, config: Path) -> None:
    """Only copy our packaged bridge on explicit request, never modify existing code."""
    info = client.websocket_command({"type": "get_config"})
    version = str(info.get("version", "")) if isinstance(info, dict) else ""
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
    if not match or tuple(map(int, match.groups())) < (2026, 12, 2):
        raise ManagerError("Für die Bridge wird Home Assistant Core ab 2026.12.2 benötigt.")
    if info.get("safe_mode") or info.get("recovery_mode"):
        raise ManagerError("Die Bridge kann nur im normalen Betrieb installiert werden.")
    root = config / "custom_components"
    destination = root / BRIDGE
    if root.is_symlink() or destination.is_symlink() or destination.exists():
        raise ManagerError("Der Zielordner der Bridge ist bereits belegt oder verlinkt.")
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".bridge-") as tmp:
        staged = Path(tmp) / BRIDGE
        shutil.copytree(BUNDLE, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        staged.rename(destination)


def bridge_status(client: HomeAssistantClient, config: Path) -> dict[str, str]:
    if not (config / "custom_components" / BRIDGE).is_dir():
        return {"state": "absent"}
    try:
        status = client.websocket_command({"type": f"{BRIDGE}/status"})
    except SupervisorError as exc:
        return {"state": "inactive" if exc.code in {"unknown_command", "disabled"} else "unknown"}
    if isinstance(status, dict) and isinstance(status.get("run_id"), str) and status["run_id"]:
        return {"state": "active", "version": str(status.get("version", "")), "run_id": status["run_id"]}
    return {"state": "unknown"}


class RestartQueue:
    """Local changes survive an app restart. Call under the app's operation lock."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: dict[str, dict[str, str]] = {}
        self.run_id = ""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                self.entries = data["entries"]
                self.run_id = data.get("run_id", "")
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            _LOGGER.warning("Neustartliste konnte nicht gelesen werden.")

    def _save(self) -> None:
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"entries": self.entries, "run_id": self.run_id}), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            _LOGGER.exception("Neustartliste bleibt nur im Arbeitsspeicher verfügbar.")

    def observe(self, bridge: dict[str, str]) -> None:
        run_id = bridge.get("run_id")
        if not run_id or self.run_id == run_id:
            return
        if self.run_id or f"custom_components/{BRIDGE}" in self.entries:
            self.entries.clear()
        self.run_id = run_id
        self._save()

    def record(self, path: str, name: str, status: dict[str, Any]) -> None:
        if status["restart_required"]:
            self.entries[path] = {"name": name, "message": status["message"], "reason": status["reason"]}
        else:
            self.entries.pop(path, None)
        self._save()

    def clear(self) -> None:
        self.entries.clear()
        self._save()
