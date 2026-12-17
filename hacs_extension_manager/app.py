"""Ingress web UI for the HACS Extension Manager app."""
from __future__ import annotations

import json
import os
import secrets
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any

from flask import Flask, g, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge
from werkzeug.utils import secure_filename

from activation import (
    BRIDGE, RestartQueue, activate, add_missing_bridge_icon, bridge_status,
    install_bridge, outcome, refresh_bridge_icon,
)
from i18n import language, tr
from i18n_ui import EN as UI_EN
from manager import APP_VERSION, ManagerError
from resource_manager import ExtensionManager
from supervisor import HomeAssistantClient, SupervisorError
from update_checker import UpdateChecker


def load_options() -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "max_upload_mb": 250,
        "create_safety_backup": True,
        "prefer_hacs_uninstall": True,
        "automatic_update_check": True,
        "update_check_interval_hours": 6,
    }
    try:
        loaded = json.loads(Path("/data/options.json").read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            defaults.update(loaded)
    except (OSError, json.JSONDecodeError):
        pass
    return defaults


OPTIONS = load_options()
CONFIG_ROOT = Path(os.environ.get("HOMEASSISTANT_CONFIG", "/homeassistant"))
DATA_ROOT = Path(os.environ.get("APP_DATA", "/data"))
HA_CLIENT = HomeAssistantClient()
UPDATE_CHECKER = UpdateChecker(
    HA_CLIENT,
    APP_VERSION,
    DATA_ROOT,
    enabled=bool(OPTIONS["automatic_update_check"]),
    interval_hours=int(OPTIONS["update_check_interval_hours"]),
)
UPDATE_CHECKER.start()

MANAGER = ExtensionManager(
    CONFIG_ROOT,
    DATA_ROOT,
    ha_client=HA_CLIENT,
    max_upload_mb=int(OPTIONS["max_upload_mb"]),
    create_safety_backup=bool(OPTIONS["create_safety_backup"]),
    prefer_hacs_uninstall=bool(OPTIONS["prefer_hacs_uninstall"]),
)

app = Flask(__name__, static_url_path="/static")
CSRF_TOKEN = secrets.token_urlsafe(32)
app.config.update(
    MAX_CONTENT_LENGTH=MANAGER.max_upload_bytes + 1024 * 1024,
    SECRET_KEY=secrets.token_hex(32),
    JSON_AS_ASCII=False,
)
# One Gunicorn worker. Serialize file changes, activation and the explicit restart.
OPERATIONS = threading.RLock()
PENDING = RestartQueue(DATA_ROOT / "restart_queue.json")
if add_missing_bridge_icon(MANAGER.config_root):
    # Avoid delaying app startup when Core is still starting or offline.
    threading.Thread(target=refresh_bridge_icon, args=(HA_CLIENT,), daemon=True).start()


def sync_restart():
    PENDING.sync_core(HA_CLIENT, MANAGER.config_root)
    bridge = bridge_status(HA_CLIENT, MANAGER.config_root)
    PENDING.observe(bridge)
    return bridge


def runtime():
    bridge = sync_restart()
    marketplace = MANAGER.hacs_status.get("pending_restart", 0)
    return {
        "bridge": {k: v for k, v in bridge.items() if k != "run_id"},
        "pending": PENDING.public_entries(),
        "restart_required": bool(PENDING.entries or marketplace),
    }


@app.before_request
def choose_language():
    requested = request.args.get("lang")
    if requested not in ("de", "en"):
        requested = request.accept_languages.best_match(("de", "en"), default="de")
    g.language_token = language.set(requested)


@app.teardown_request
def restore_language(_exc):
    token = g.pop("language_token", None)
    if token is not None:
        language.reset(token)


@app.before_request
def csrf_protection():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.path.startswith("/api/"):
        supplied = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(supplied, CSRF_TOKEN):
            return jsonify({"ok": False, "error": tr("Ungültige oder abgelaufene Sitzung.")}), 403
    return None


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; img-src 'self' data:; connect-src 'self'; "
        "frame-ancestors 'self'"
    )
    return response


@app.get("/")
def index():
    return render_template("index.html", version=APP_VERSION, csrf_token=CSRF_TOKEN,
                           max_mb=OPTIONS["max_upload_mb"], lang=language.get(), tr=tr,
                           messages=UI_EN if language.get() == "en" else {})


@app.get("/health")
def health():
    return jsonify({"status": "ok", "version": APP_VERSION})


@app.get("/api/status")
def status():
    with OPERATIONS:
        current = runtime()
    return jsonify(
        {
            "version": APP_VERSION,
            "config_root": str(CONFIG_ROOT),
            **current,
            "hacs": MANAGER.hacs_status,
            "max_upload_mb": OPTIONS["max_upload_mb"],
            "update": UPDATE_CHECKER.public_status(),
        }
    )


@app.get("/api/update-status")
def update_status():
    return jsonify({"ok": True, **UPDATE_CHECKER.public_status()})


@app.post("/api/update-status/check")
def check_update_status():
    return jsonify({"ok": True, **UPDATE_CHECKER.check(force=True)})


@app.get("/api/extensions")
def extensions():
    with OPERATIONS:
        items = MANAGER.scan()
        return jsonify({
            "items": [item.public() for item in items],
            "hacs": MANAGER.hacs_status,
            "count": len(items),
            "safety_on_delete": MANAGER.create_safety_backup,
            **runtime(),
        })


@app.post("/api/bridge/install")
def setup_bridge():
    with OPERATIONS:
        sync_restart()
        install_bridge(HA_CLIENT, MANAGER.config_root)
        result = outcome("bridge")
        PENDING.record(f"custom_components/{BRIDGE}", "HACS Manager Bridge", result)
        return jsonify({"ok": True, **result})


@app.post("/api/backups/<filename>")
def download_backup(filename: str):
    target = MANAGER.safety_root / filename
    if not filename.endswith(".zip") or target.is_symlink() or not target.is_file():
        raise ManagerError(tr("Sicherheitskopie nicht gefunden."))
    return send_file(target, as_attachment=True, download_name=filename, mimetype="application/zip")


@app.post("/api/extensions/<extension_id>/archive")
def archive(extension_id: str):
    with OPERATIONS:
        extension = MANAGER.get_extension(extension_id)
        archive_path = MANAGER.create_archive(extension)
    return send_file(
        archive_path,
        as_attachment=True,
        download_name=archive_path.name,
        mimetype="application/zip",
        max_age=0,
    )


@app.post("/api/extensions/<extension_id>/delete")
def delete(extension_id: str):
    with OPERATIONS:
        sync_restart()
        item = MANAGER.get_extension(extension_id)
        if item.category == "integration" and item.source == "filesystem" and HA_CLIENT.available:
            entries = HA_CLIENT.websocket_command({"type": "config_entries/get", "domain": item.domain})
            if not isinstance(entries, list) or entries:
                raise ManagerError(tr("Löschen abgebrochen. Prüfen Sie unter Geräte & Dienste, ob die Integration noch eingerichtet ist."))
        result = MANAGER.delete_extension(item)
        if result["method"] == "marketplace":
            # Core already refreshed discovery and reports any pending restart.
            status = outcome("browser" if item.category == "plugin" else "uninstalled")
            if item.category == "integration":
                try:
                    _, repos = HA_CLIENT.list_extension_repositories()
                    repo = next((r for r in repos if str(r.get("id")) == item.repository_id), None)
                    if not repo or repo.get("status") not in {"default", "pending-restart"}:
                        status = outcome("unsupported")
                    elif repo["status"] == "pending-restart":
                        status = outcome("marketplace")
                except SupervisorError:
                    status = outcome("unsupported")
        else:
            status = activate(HA_CLIENT, item.category, item.domain, item.version, "delete")
        PENDING.record(item.relative_path, item.name, status)
        return jsonify({"ok": True, **result, **status})


@app.post("/api/install")
def install():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        raise ManagerError(tr("Es wurde keine ZIP-Datei ausgewählt."))
    filename = secure_filename(upload.filename)
    if not filename.lower().endswith(".zip"):
        raise ManagerError(tr("Es sind ausschließlich ZIP-Dateien zulässig."))
    with tempfile.TemporaryDirectory(dir=MANAGER.upload_root) as tmp:
        temp_path = Path(tmp) / "upload.zip"
        upload.save(temp_path)
        with OPERATIONS:
            sync_restart()
            had_www = (MANAGER.config_root / "www").is_dir() and not any(
                entry["reason"] == "www" for entry in PENDING.entries.values()
            )
            result = MANAGER.install_zip(temp_path, filename, category_hint="auto", overwrite=True)
            status = activate(HA_CLIENT, result["category"], result["domain"],
                              result["version"], "install", had_www=had_www)
            PENDING.record(result["destination"], result["name"], status)
            return jsonify({"ok": True, **result, **status})


@app.post("/api/dashboard-resources/repair")
def repair_dashboard_resources():
    """Opt-in repair of missing entries for existing locally installed cards."""
    with OPERATIONS:
        result = MANAGER.repair_frontend_resources()
    return jsonify({"ok": True, **result})


@app.get("/api/restart/status")
def restart_status():
    """Check pending changes without walking the extension directories."""
    with OPERATIONS:
        if PENDING.entries:
            sync_restart()
        market_pending = None
        if request.args.get("marketplace") == "1":
            try:
                _, repos = HA_CLIENT.list_extension_repositories()
                market_pending = sum(r.get("status") == "pending-restart" for r in repos)
            except SupervisorError:
                pass  # Unknown is distinct from an empty list.
        return jsonify({"ok": True, "pending": PENDING.public_entries(), "market_pending": market_pending})


@app.post("/api/restart")
def restart():
    with OPERATIONS:
        result = HA_CLIENT.restart_core()
        PENDING.clear()
    return jsonify({"ok": True, "message": tr("Home Assistant wird neu gestartet."), "result": result})


@app.post("/api/restart/acknowledge")
def acknowledge_restart():
    """For an external restart when no bridge can identify the Core process."""
    with OPERATIONS:
        PENDING.clear()
        return jsonify({"ok": True})


@app.errorhandler(ManagerError)
@app.errorhandler(SupervisorError)
def expected_error(exc):
    return jsonify({"ok": False, "error": str(exc)}), 400


@app.errorhandler(RequestEntityTooLarge)
def too_large(_exc):
    return jsonify(
        {
            "ok": False,
            "error": tr("Die Datei ist größer als {limit} MB.", limit=OPTIONS["max_upload_mb"]),
        }
    ), 413


@app.errorhandler(zipfile.BadZipFile)
def invalid_archive(exc):
    return jsonify({"ok": False, "error": tr("Die ZIP-Datei ist beschädigt oder unvollständig.")}), 400


@app.errorhandler(OSError)
def filesystem_error(exc):
    app.logger.exception("Dateioperation fehlgeschlagen")
    return jsonify({"ok": False, "error": tr("Dateioperation fehlgeschlagen. Prüfen Sie Speicherplatz, Berechtigungen und das App-Protokoll.")}), 500


@app.errorhandler(Exception)
def unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return jsonify({"ok": False, "error": tr("Anfrage fehlgeschlagen (HTTP {code}).", code=exc.code)}), exc.code
    app.logger.exception("Unbehandelter Fehler")
    return jsonify({"ok": False, "error": tr("Interner Fehler. Details stehen im App-Protokoll.")}), 500
