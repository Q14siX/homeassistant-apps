"""Activate installed files only through acknowledged Home Assistant operations."""
from __future__ import annotations

import json
import logging
from pathlib import Path
import re
import shutil
import tempfile
from time import time
from typing import Any

from i18n import tr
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
        "message": tr(MESSAGES[reason]),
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
        raise ManagerError(tr("Für die Bridge wird Home Assistant Core ab 2026.12.2 benötigt."))
    if info.get("safe_mode") or info.get("recovery_mode"):
        raise ManagerError(tr("Die Bridge kann nur im normalen Betrieb installiert werden."))
    root = config / "custom_components"
    destination = root / BRIDGE
    if root.is_symlink() or destination.is_symlink() or destination.exists():
        raise ManagerError(tr("Der Zielordner der Bridge ist bereits belegt oder verlinkt."))
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".bridge-") as tmp:
        staged = Path(tmp) / BRIDGE
        shutil.copytree(BUNDLE, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        staged.rename(destination)


def add_missing_bridge_icon(config: Path) -> bool:
    """Supply the missing asset to the original bridge, leaving existing files alone."""
    root = config / "custom_components"
    installed = root / BRIDGE
    brand = installed / "brand"
    icon = brand / "icon.png"
    try:
        if (root.is_symlink() or installed.is_symlink() or not installed.is_dir()
                or brand.is_symlink() or icon.is_symlink() or icon.exists()):
            return False
        # Restrict the one-time migration to our own, unmodified bridge.
        for name in ("manifest.json", "__init__.py"):
            path = installed / name
            if (path.is_symlink() or not path.is_file()
                    or path.read_bytes() != (BUNDLE / name).read_bytes()):
                return False
        brand.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=brand) as tmp:
            staged = Path(tmp) / "icon.png"
            shutil.copyfile(BUNDLE / "brand" / "icon.png", staged)
            icon.hardlink_to(staged)  # Atomic, fails if another writer created the icon.
        return True
    except OSError:
        _LOGGER.warning("Bridge-Icon konnte nicht ergänzt werden.", exc_info=True)
        return False


def refresh_bridge_icon(client: HomeAssistantClient) -> None:
    """Let an already running v1 bridge discover the new brand directory."""
    try:
        status = client.websocket_command({"type": f"{BRIDGE}/status"})
        if not isinstance(status, dict) or status.get("version") != "1.0.0":
            return
        # v1 excludes its own domain. Its read-only refresh command scans all
        # manifests before looking up the requested domain. Probe an unused name
        # so the scan does not invalidate translations of a running integration.
        client.websocket_command({
            "type": f"{BRIDGE}/refresh", "operation": "install",
            "domain": f"{BRIDGE}_brand", "version": "",
        })
    except SupervisorError:
        _LOGGER.info("Das Bridge-Icon wird beim nächsten Einlesen der Integrationen sichtbar.")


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


def _core_start(marker: Path) -> float | None:
    """Read Core runner's process marker without acquiring or changing its lock."""
    try:
        if marker.is_symlink() or not marker.is_file():
            return None
        with marker.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            return None
        data = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        return None  # The runner truncates the file before writing a fresh JSON object.
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        return None
    started = data.get("start_ts")
    return started if type(started) in (float, int) and 0 < started <= time() else None


class RestartQueue:
    """Local changes survive an app restart. Call under the app's operation lock."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: dict[str, dict[str, Any]] = {}
        self.run_id = ""
        self._observed_run = ""
        self._use_marker = False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                self.run_id = data.get("run_id", "")
                # The last write is an upper bound for changes in legacy queues.
                modified = path.stat().st_mtime
                for key, entry in data["entries"].items():
                    if not isinstance(entry, dict) or not isinstance(entry.get("reason"), str):
                        continue
                    created = entry.get("created_at")
                    if type(created) not in (int, float) or not 0 < created <= time():
                        entry["created_at"] = modified
                    entry.setdefault("run_id", self.run_id)
                    self.entries[key] = entry
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            _LOGGER.warning("Neustartliste konnte nicht gelesen werden.")

    def public_entries(self) -> dict[str, dict[str, str]]:
        """Always render for the current request, including entries saved by older versions."""
        return {
            path: {
                "name": entry.get("name", path),
                "reason": entry["reason"],
                "message": tr(MESSAGES.get(entry["reason"], MESSAGES["unsupported"])),
            }
            for path, entry in self.entries.items()
        }

    def sync_core(self, client: HomeAssistantClient, config: Path) -> bool:
        """A newer runner is evidence only after normal Core startup is complete."""
        marker = config / ".ha_run.lock"
        self._use_marker = True
        try:
            marker.lstat()
        except FileNotFoundError:
            self._use_marker = False
            return False
        except OSError:
            return False
        if not self.entries:
            return False
        started = _core_start(marker)
        if started is None:
            return False
        completed = [
            path for path, entry in self.entries.items()
            if type(entry.get("created_at")) in (float, int) and 0 < entry["created_at"] < started
        ]
        if not completed:
            return False
        try:
            info = client.websocket_command({"type": "get_config"})
        except SupervisorError:
            return False
        if (not isinstance(info, dict) or info.get("state") != "RUNNING"
                or info.get("safe_mode") or info.get("recovery_mode")
                or _core_start(marker) != started):
            return False
        for path in completed:
            del self.entries[path]
        self._save()
        return True

    def _save(self) -> None:
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"entries": self.entries, "run_id": self.run_id}), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            _LOGGER.exception("Neustartliste bleibt nur im Arbeitsspeicher verfügbar.")

    def observe(self, bridge: dict[str, str]) -> None:
        self._observed_run = run_id = bridge.get("run_id", "")
        if not run_id:
            return
        # Older installations may not have .ha_run.lock. A changed bridge
        # process can only confirm work observed during the previous run.
        changed = self.run_id != run_id
        bridge_entry = self.entries.get(f"custom_components/{BRIDGE}")
        for path, entry in list(self.entries.items()):
            if entry.get("run_id") == run_id:
                continue
            if not self._use_marker and (entry.get("run_id") or (
                bridge_entry and entry["created_at"] <= bridge_entry["created_at"]
            )):
                del self.entries[path]
            else:
                entry["run_id"] = run_id
            changed = True
        self.run_id = run_id
        if changed:
            self._save()

    def record(self, path: str, name: str, status: dict[str, Any]) -> None:
        if status["restart_required"]:
            self.entries[path] = {
                "name": name, "reason": status["reason"],
                "created_at": time(), "run_id": self._observed_run,
            }
        else:
            self.entries.pop(path, None)
        self._save()

    def clear(self) -> None:
        self.entries.clear()
        self._save()
