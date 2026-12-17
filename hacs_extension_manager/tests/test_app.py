"""HTTP-level tests. The app writes to temporary folders and HA calls are mocked."""
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock, call, patch
from zipfile import ZipFile

from werkzeug.test import Client

from activation import BUNDLE, BRIDGE, RestartQueue, add_missing_bridge_icon
from supervisor import HomeAssistantClient, SupervisorError
from update_checker import UpdateChecker


class AppTests(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = base / "config"
        self.config.mkdir()
        self.data = base / "data"
        self.ha = Mock(spec=HomeAssistantClient)
        self.ha.available = True
        self.ha.list_extension_repositories.return_value = ("marketplace", [])
        self.ws = self.ha.websocket_command
        self.ws.side_effect = SupervisorError("Unknown command.", code="unknown_command")
        # A new module per test prevents cross-test state or a real update thread.
        spec = spec_from_file_location("app", Path(__file__).resolve().parents[1] / "app.py")
        self.module = module_from_spec(spec)
        with (
            patch.dict(os.environ, HOMEASSISTANT_CONFIG=str(self.config), APP_DATA=str(self.data)),
            patch("supervisor.HomeAssistantClient", return_value=self.ha),
            patch.object(UpdateChecker, "start"),
            patch.object(Path, "read_text", return_value="{}"),
        ):
            spec.loader.exec_module(self.module)
        self.client = Client(self.module.app)
        self.headers = {"X-CSRF-Token": self.module.CSRF_TOKEN}

    def post(self, url, expected=200, **kwargs):
        response = self.client.post("/api/" + url, headers=self.headers, **kwargs)
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, expected, response.get_json(silent=True))
        return response

    def state(self):
        response = self.client.get("/api/extensions")
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def upload(self, files, filename="unknown.zip", **fields):
        buf = BytesIO()
        with ZipFile(buf, "w") as archive:
            for name, value in files.items():
                archive.writestr(name, value)
        buf.seek(0)
        return self.post("install", data={"file": (buf, filename), **fields}).get_json()

    def install(self, version="1.0", domain="room", **fields):
        return self.upload({
            "manifest.json": json.dumps({"domain": domain, "name": domain, "version": version}),
            "__init__.py": f"VERSION = {version!r}",
        }, **fields)

    def test_language_selection_for_pages_and_upload_errors(self):
        for locale, query, language, title in (
            ("en-US", "", "en", "Drop ZIP files here"),
            ("en-US", "?lang=de", "de", "ZIP-Dateien hier ablegen"),
            ("de-DE", "?lang=en", "en", "Drop ZIP files here"),
            ("de-DE", "", "de", "ZIP-Dateien hier ablegen"),
        ):
            with self.subTest(locale=locale, query=query):
                page = self.client.get("/" + query, headers={"Accept-Language": locale})
                self.assertEqual(page.status_code, 200)
                html = page.get_data(as_text=True)
                self.assertIn(f'<html lang="{language}">', html)
                self.assertIn(f'<span id="uploadTitle">{title}</span>', html)
                self.assertRegex(html, r'<input [^>]*id="zipFile"[^>]* multiple\b')
        for lang, error in (("en", "No ZIP file selected."),
                            ("de", "Es wurde keine ZIP-Datei ausgewählt.")):
            response = self.client.post("/api/install", headers={**self.headers, "Accept-Language": lang})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.get_json()["error"], error)

    def test_restart_status_follows_external_core_and_marketplace(self):
        with patch("activation.time", return_value=200):
            self.assertTrue(self.install()["restart_required"])
        endpoint = "/api/restart/status?marketplace=1"
        marker = self.config / ".ha_run.lock"
        marker.write_text(json.dumps({"pid": 1, "version": 1, "start_ts": 300}))
        self.assertTrue(self.client.get(endpoint).get_json()["pending"])
        self.ws.side_effect = None
        self.ws.return_value = {"state": "STARTING"}
        self.assertTrue(self.client.get(endpoint).get_json()["pending"])
        self.ws.return_value = {"state": "RUNNING"}
        self.ha.list_extension_repositories.return_value = ("marketplace", [{"status": "pending-restart"}])
        status = self.client.get(endpoint).get_json()
        self.assertEqual(status["pending"], {})
        self.assertEqual(status["market_pending"], 1)
        self.ha.list_extension_repositories.side_effect = SupervisorError("offline")
        self.assertIsNone(self.client.get(endpoint).get_json()["market_pending"])
        self.ha.list_extension_repositories.side_effect = None
        self.ha.list_extension_repositories.return_value = ("marketplace", [])
        self.assertEqual(self.client.get(endpoint).get_json()["market_pending"], 0)
        self.assertFalse(self.state()["restart_required"])
        self.ha.restart_core.assert_not_called()

    def test_csrf_required_before_any_action(self):
        for endpoint in ("install", "bridge/install", "restart", "restart/acknowledge",
                         "extensions/example/delete", "extensions/example/archive",
                         "backups/example.zip", "dashboard-resources/repair", "update-status/check"):
            with self.subTest(endpoint=endpoint):
                response = self.client.post("/api/" + endpoint)
                self.assertEqual(response.status_code, 403)
                self.assertFalse(response.get_json()["ok"])
        self.assertFalse(self.ha.method_calls)
        self.assertFalse(list(self.config.iterdir()))

    def test_invalid_upload_is_rejected_without_restart(self):
        self.post("install", expected=400)
        for name in ("bad.zip", "bad.txt"):
            self.post("install", expected=400, data={"file": (BytesIO(b"bad"), name)})
        self.assertFalse(self.state()["restart_required"])
        self.assertFalse(list(self.module.MANAGER.upload_root.iterdir()))

    def test_explicit_update_check_refreshes_status_without_installing(self):
        self.ha.get_self_info.return_value = {"version": "1", "version_latest": "2"}
        check = self.post("update-status/check").get_json()
        self.assertTrue(check["update_available"])
        self.ha.reload_store.assert_called_once_with()
        self.ha.get_self_info.assert_called_once_with()
        status = self.client.get("/api/status").get_json()
        self.assertEqual(status["update"]["latest_version"], "2")
        self.assertEqual(status["version"], self.client.get("/health").get_json()["version"])
        self.assertFalse(status["restart_required"])
        self.ha.restart_core.assert_not_called()

    def test_auto_install_overwrite_and_download_both_versions(self):
        self.ws.side_effect = [
            {"domain": "room", "restart_required": False, "reason": "ready"},
            {"domain": "room", "restart_required": True, "reason": "loaded"},
        ]
        first = self.install()
        self.assertEqual(first["reason"], "ready")
        self.assertFalse(first["restart_required"])
        # Obsolete upload fields cannot override detection or disable replacement.
        second = self.install("2.0", category="template", overwrite="false")
        self.assertEqual(second["category"], "integration")
        self.assertTrue(second["replaced"])
        self.assertTrue(second["restart_required"])
        self.ws.assert_called_with({
            "type": f"{BRIDGE}/refresh", "operation": "install", "domain": "room", "version": "2.0",
        })
        state = self.state()
        self.assertEqual(state["pending"][first["destination"]]["reason"], "loaded")
        (item,) = state["items"]
        self.assertEqual(item["version"], "2.0")
        for location, version in (
            ("backups/" + Path(second["safety_archive"]).name, "1.0"),
            (f"extensions/{item['id']}/archive", "2.0"),
        ):
            response = self.post(location)
            self.assertEqual(response.mimetype, "application/zip")
            with ZipFile(BytesIO(response.data)) as backup:
                self.assertEqual(json.loads(backup.read("payload/manifest.json"))["version"], version)
        self.post("backups/missing.zip", expected=400)
        self.ha.restart_core.assert_not_called()

    def test_offline_queue_survives_app_restart_and_failed_core_restart(self):
        self.assertEqual(self.install()["reason"], "unavailable")
        self.install(domain="second")
        self.module.PENDING = RestartQueue(self.data / "restart_queue.json")
        self.assertEqual(len(self.state()["pending"]), 2)
        self.ha.restart_core.side_effect = SupervisorError("offline")
        self.post("restart", expected=400)
        self.assertEqual(len(self.state()["pending"]), 2)
        self.ha.restart_core.side_effect = None
        self.ha.restart_core.return_value = {}
        self.post("restart")
        self.assertFalse(self.state()["restart_required"])
        self.assertFalse(RestartQueue(self.data / "restart_queue.json").entries)

    def test_no_false_success_and_only_acknowledge_local_changes(self):
        self.ws.side_effect = [
            {"domain": "other", "restart_required": False, "reason": "ready"},
            {"domain": "room", "restart_required": True, "reason": "ready"},
            None,
        ]
        for version in ("1", "2", "3"):
            status = self.install(version)
            self.assertTrue(status["restart_required"])
            self.assertEqual(status["reason"], "error")
        self.ha.list_extension_repositories.return_value = (
            "marketplace", [{"status": "pending-restart", "installed": False}]
        )
        self.post("restart/acknowledge")
        state = self.state()
        self.assertFalse(state["pending"])
        self.assertTrue(state["restart_required"])
        self.ha.restart_core.assert_not_called()

    def test_delete_checks_config_entries_and_refreshes_discovery(self):
        self.install()
        (item,) = self.state()["items"]
        endpoint = f"extensions/{item['id']}/delete"
        self.ws.side_effect = [
            [{"domain": "room"}], [],
            {"domain": "room", "reason": "removed", "restart_required": False},
        ]
        self.post(endpoint, expected=400)
        self.ws.assert_called_with({"type": "config_entries/get", "domain": "room"})
        self.assertEqual(self.state()["count"], 1)
        deleted = self.post(endpoint).get_json()
        self.assertTrue(deleted["deleted"])
        self.assertFalse(deleted["restart_required"])
        self.assertTrue(Path(deleted["safety_archive"]).is_file())
        self.assertFalse(self.state()["pending"])
        self.assertEqual(self.state()["count"], 0)

    def test_marketplace_uninstall_respects_refusal_and_pending_restart(self):
        self.install()
        repo = {"id": "42", "category": "integration", "domain": "room",
                "installed": True, "local_path": "/config/custom_components/room"}
        self.ha.list_extension_repositories.return_value = ("marketplace", [repo])
        (item,) = self.state()["items"]
        endpoint = f"extensions/{item['id']}/delete"
        self.ha.uninstall_marketplace_repository.side_effect = SupervisorError(
            "busy", code="repository_in_use"
        )
        self.post(endpoint, expected=400)
        self.assertEqual(self.state()["count"], 1)

        def uninstall(repository_id):
            self.assertEqual(repository_id, "42")
            folder = self.config / "custom_components/room"
            for file in folder.iterdir():
                file.unlink()
            folder.rmdir()
            repo.update(installed=False, status="pending-restart")

        self.ha.uninstall_marketplace_repository.side_effect = uninstall
        result = self.post(endpoint).get_json()
        self.assertEqual(result["method"], "marketplace")
        self.assertTrue(result["restart_required"])
        self.assertEqual(self.state()["count"], 0)

    def test_themes_and_templates_reload_independently(self):
        self.ws.side_effect = [SupervisorError("offline"), {}, {}]
        first = self.upload({"night.yaml": "first"})
        self.assertEqual(first["reason"], "reload_failed")
        second = self.upload({"clock.jinja": "clock"})
        self.assertEqual(second["reason"], "reloaded")
        self.assertTrue(self.state()["restart_required"])
        self.upload({"night.yaml": "second"})
        self.assertFalse(self.state()["restart_required"])
        theme = call({"type": "call_service", "domain": "frontend", "service": "reload_themes"})
        template = call({"type": "call_service", "domain": "homeassistant",
                         "service": "reload_custom_templates"})
        self.assertEqual(self.ws.call_args_list, [theme, template, theme])

    def test_dashboard_card_registration_repair_and_removal(self):
        resources = []
        self.ha.get_lovelace_info.return_value = {"resource_mode": "storage"}
        self.ha.list_dashboard_resources.return_value = resources

        def register(url, resource_type):
            resources.append({"id": "1", "url": url, "res_type": resource_type})
            return resources[-1]

        self.ha.create_dashboard_resource.side_effect = register
        files = {"demo.js": "demo", "hacs.json": '{"name":"Demo"}'}
        first = self.upload(files)
        self.assertEqual(first["reason"], "www")
        self.assertEqual(first["resource_registration"]["status"], "created")
        self.assertTrue(self.upload(files)["restart_required"])
        self.post("restart/acknowledge")
        self.assertEqual(self.upload(files)["reason"], "browser")
        self.assertFalse(self.state()["restart_required"])
        resources.clear()
        repaired = self.post("dashboard-resources/repair").get_json()
        self.assertEqual(repaired["registered"], 1)
        (item,) = self.state()["items"]
        result = self.post(f"extensions/{item['id']}/delete").get_json()
        self.assertEqual(result["resources_removed"], 1)
        self.ha.delete_dashboard_resource.assert_called_once_with("1")
        self.assertFalse(result["restart_required"])

    def test_icon_migration_preserves_existing_and_unrelated_files(self):
        target = self.config / "custom_components" / BRIDGE
        self.assertFalse(add_missing_bridge_icon(self.config))
        self.assertFalse(target.exists())
        shutil.copytree(BUNDLE, target)
        icon = target / "brand" / "icon.png"
        icon.write_bytes(b"custom icon")
        self.assertFalse(add_missing_bridge_icon(self.config))
        self.assertEqual(icon.read_bytes(), b"custom icon")
        icon.unlink()
        icon.parent.rmdir()
        other = self.config / "other"
        other.mkdir()
        icon.parent.symlink_to(other, target_is_directory=True)
        self.assertFalse(add_missing_bridge_icon(self.config))
        self.assertFalse(list(other.iterdir()))
        icon.parent.unlink()
        (target / "manifest.json").write_text("{}")
        self.assertFalse(add_missing_bridge_icon(self.config))
        self.assertFalse(icon.exists())

    def test_install_bridge_once_and_detect_new_core_process(self):
        self.assertEqual(self.state()["bridge"]["state"], "absent")
        info = {"version": "2026.11.0"}
        run_id = None

        def respond(message):
            if message["type"] == "get_config":
                return info
            if message["type"] == f"{BRIDGE}/status":
                if not run_id:
                    raise SupervisorError("not loaded", code="unknown_command")
                return {"version": "1.0.0", "run_id": run_id}
            self.assertEqual(message["type"], f"{BRIDGE}/refresh")
            return {"domain": "room", "restart_required": True, "reason": "loaded"}

        self.ws.side_effect = respond
        self.post("bridge/install", expected=400)
        info.update(version="2026.12.2", safe_mode=True)
        self.post("bridge/install", expected=400)
        info.update(safe_mode=False)
        self.assertFalse(list(self.config.iterdir()))
        self.assertTrue(self.post("bridge/install").get_json()["restart_required"])
        manifest = self.config / "custom_components" / BRIDGE / "manifest.json"
        self.assertEqual(json.loads(manifest.read_text())["domain"], BRIDGE)
        icon = manifest.parent / "brand" / "icon.png"
        self.assertEqual(icon.read_bytes(), (BUNDLE.parents[1] / "icon.png").read_bytes())
        self.post("bridge/install", expected=400)
        self.assertEqual(self.state()["bridge"]["state"], "inactive")
        run_id = "first"
        state = self.state()
        self.assertEqual(state["bridge"]["state"], "active")
        self.assertNotIn("run_id", state["bridge"])
        self.assertFalse(state["pending"])
        self.install()
        self.assertTrue(self.state()["restart_required"])
        run_id = "next"
        self.assertFalse(self.state()["restart_required"])
        self.install()
        run_id = "restart-between-requests"
        self.install(version="3.0")
        self.assertTrue(self.state()["restart_required"])
        self.ha.restart_core.assert_not_called()
