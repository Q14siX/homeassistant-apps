"""Simulate the Marketplace/HACS socket protocol against actual files."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from manager import ExtensionManager, ManagerError
from supervisor import HomeAssistantClient, SupervisorError


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "config"
        self.path = self.root / "custom_components" / "sample"
        self.path.mkdir(parents=True)
        (self.path / "manifest.json").write_text(json.dumps({
            "name": "Sample", "domain": "sample", "version": "2.0",
        }))
        self.repo = {
            "installed": True, "category": "integration", "domain": "sample",
            "local_path": "/config/custom_components/sample", "installed_version": "1.0",
            "full_name": "example/sample", "id": 123, "status": "pending-restart",
        }
        self.client = HomeAssistantClient("test-token")
        self.ws = Mock(return_value=[self.repo])
        self.client.websocket_command = self.ws
        self.manager = ExtensionManager(self.root, self.root.parent / "data", self.client)

    def test_detected_once_with_actual_zip_version_and_restart(self):
        (item,) = self.manager.scan()
        self.ws.assert_called_once_with({"type": "marketplace/repositories/list"})
        self.assertEqual(item.source, "marketplace")
        self.assertEqual(item.repository_id, "123")
        self.assertEqual(item.version, "2.0")
        self.assertTrue(item.public()["pending_restart"])
        self.assertEqual(self.manager.hacs_status["pending_restart"], 1)

    def test_legacy_fallback_only_for_unknown_command(self):
        self.ws.side_effect = [SupervisorError("Unknown command.", code="unknown_command"), [self.repo]]
        (item,) = self.manager.scan()
        self.assertEqual(item.source, "hacs")
        self.assertEqual(self.ws.call_args_list, [
            call({"type": "marketplace/repositories/list"}),
            call({"type": "hacs/repositories/list"}),
        ])
        self.ws.side_effect = lambda _: (self.path / "manifest.json").unlink() or self.path.rmdir()
        self.manager.delete_extension(item)
        self.ws.assert_called_with({"type": "hacs/repository/remove", "repository": "123"})

    def test_error_code_survives_socket(self):
        socket = Mock()
        socket.recv.side_effect = [
            '{"type":"auth_required"}', '{"type":"auth_ok"}',
            '{"type":"result","id":1,"success":false,"error":{"code":"unknown_command"}}',
        ]
        with patch("supervisor.websocket.create_connection", return_value=socket):
            with self.assertRaises(SupervisorError) as error:
                HomeAssistantClient("test-token").websocket_command({"type": "example"})
        socket.close.assert_called_once()
        self.assertEqual(error.exception.code, "unknown_command")

    def test_outage_cannot_turn_managed_id_into_local_delete(self):
        (item,) = self.manager.scan()
        self.ws.side_effect = SupervisorError("Access denied", code="unauthorized")
        with self.assertRaises(ManagerError):
            self.manager.get_extension(item.id)
        self.assertEqual(self.ws.call_count, 2)
        self.assertFalse(self.manager.hacs_status["available"])

    def test_refused_uninstall_never_deletes_files_even_if_hacs_option_off(self):
        self.manager.prefer_hacs_uninstall = False
        (item,) = self.manager.scan()
        self.ws.side_effect = SupervisorError("In use", code="repository_in_use")
        with self.assertRaisesRegex(ManagerError, "noch eingerichtet"):
            self.manager.delete_extension(item)
        self.ws.assert_called_with({"type": "marketplace/repository/uninstall", "repository": "123"})
        self.assertEqual(self.ws.call_count, 2)
        self.assertTrue((self.path / "manifest.json").exists())
        self.assertEqual(len(list(self.manager.safety_root.glob("*.zip"))), 1)

    def test_uninstall_does_not_remove_leftovers(self):
        (item,) = self.manager.scan()
        self.ws.return_value = None
        with self.assertRaisesRegex(ManagerError, "Dateien"):
            self.manager.delete_extension(item)
        self.assertTrue(self.path.exists())

    def test_template_targets_single_file_and_delegates_to_marketplace(self):
        root = self.root / "custom_templates"
        root.mkdir()
        target = root / "sample.jinja"
        target.write_text("Test")
        self.ws.return_value = [{
            "installed": True, "category": "template", "file_name": target.name,
            "local_path": "/config/custom_templates", "id": "456",
        }]
        _, item = self.manager.scan()
        self.assertEqual(Path(item.path), target)
        self.ws.side_effect = lambda _: target.unlink()
        self.assertEqual(self.manager.delete_extension(item)["method"], "marketplace")
        self.ws.assert_called_with({"type": "marketplace/repository/uninstall", "repository": "456"})
        self.assertTrue(root.exists())

    def test_catalog_cannot_create_a_new_untrusted_target(self):
        (self.path.parent / "alias").symlink_to(self.path, target_is_directory=True)
        self.ws.return_value = [
            dict(self.repo, local_path="/config"),
            dict(self.repo, local_path="/config/custom_components/alias"),
            dict(self.repo, local_path="/config/custom_components/../custom_components/sample"),
            dict(self.repo, category="template", file_name="../manifest.json"),
            dict(self.repo, domain="different"),
            dict(self.repo, installed=False),
        ]
        (item,) = self.manager.scan()
        self.assertEqual(item.source, "filesystem")
        self.assertEqual(Path(item.path), self.path)

    def test_bridge_is_visible_but_protected(self):
        self.path.rename(self.path.parent / "hacs_manager_bridge")
        (item,) = self.manager.scan()
        self.assertTrue(item.protected)
        with self.assertRaises(ManagerError):
            self.manager.delete_extension(item)
