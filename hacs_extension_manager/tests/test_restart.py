"""Reconcile pending files with a confirmed Home Assistant process change."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from activation import BRIDGE, RestartQueue, outcome
from supervisor import HomeAssistantClient, SupervisorError


class RestartTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.marker = self.root / ".ha_run.lock"
        self.path = self.root / "restart_queue.json"
        self.queue = RestartQueue(self.path)
        self.client = Mock(spec=HomeAssistantClient)
        self.ws = self.client.websocket_command
        self.ws.return_value = {"state": "RUNNING", "safe_mode": False, "recovery_mode": False}
        self.start(100)
        self.record("room", 200)

    def start(self, timestamp):
        self.marker.write_text(json.dumps({"pid": 1, "start_ts": timestamp, "version": 1}))

    def record(self, name, when):
        with patch("activation.time", return_value=when):
            self.queue.record(name, name, outcome("loaded"))

    def sync(self):
        return self.queue.sync_core(self.client, self.root)

    def test_external_restart_confirmed_without_bridge(self):
        self.assertFalse(self.sync())
        self.queue = RestartQueue(self.path)
        self.assertFalse(self.sync())
        self.ws.assert_not_called()
        self.start(300)
        marker = self.marker.read_bytes()
        self.assertTrue(self.sync())
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertFalse(self.sync())
        self.ws.assert_called_once_with({"type": "get_config"})
        self.assertFalse(RestartQueue(self.path).entries)

    def test_failed_probe_then_later_changes_survive(self):
        self.queue.observe({"run_id": "first"})
        self.start(300)
        self.ws.side_effect = SupervisorError("offline")
        self.assertFalse(self.sync())
        self.queue.observe({"run_id": "second"})
        self.assertIn("room", self.queue.entries)
        self.record("another", 400)
        self.queue = RestartQueue(self.path)
        self.ws.side_effect = None
        self.assertTrue(self.sync())
        self.queue.observe({"run_id": "third"})
        entries = self.queue.public_entries()
        self.assertEqual(set(entries), {"another"})
        self.assertEqual(set(entries["another"]), {"name", "reason", "message"})
        self.start(500)
        self.assertTrue(self.sync())

    def test_repeat_install_after_restart_does_not_clear_newer_change(self):
        self.start(300)
        self.record("room", 300)
        self.assertFalse(self.sync())
        self.record("room", 400)
        self.assertFalse(self.sync())
        self.ws.assert_not_called()

    def test_startup_recovery_and_process_races_are_not_success(self):
        self.start(300)
        for response in (
            None, {}, {"state": "STARTING"}, {"state": "STOPPING"},
            {"state": "RUNNING", "safe_mode": True},
            {"state": "RUNNING", "recovery_mode": True},
        ):
            with self.subTest(response=response):
                self.ws.return_value = response
                self.assertFalse(self.sync())
                self.assertIn("room", self.queue.entries)
        self.ws.side_effect = lambda _: self.start(400) or {"state": "RUNNING"}
        self.assertFalse(self.sync())
        self.assertIn("room", self.queue.entries)

    def test_missing_and_invalid_process_markers(self):
        self.queue.observe({"run_id": "first"})
        with patch.object(Path, "lstat", side_effect=PermissionError()):
            self.assertFalse(self.sync())
            self.queue.observe({"run_id": "second"})
        self.assertIn("room", self.queue.entries)
        self.marker.unlink()
        self.assertFalse(self.sync())
        self.marker.symlink_to(self.path)
        self.assertFalse(self.sync())
        self.marker.unlink()
        for value in ("", "{}", "[]", "{", "1" * 5000,
                      '{"version": 2, "start_ts": 300}', '{"version": 1, "start_ts": "300"}',
                      '{"version": 1, "start_ts": 1e99}', '{"version": 1, "start_ts": NaN}'):
            with self.subTest(value=value[:32]):
                self.marker.write_text(value)
                self.assertFalse(self.sync())
        self.ws.assert_not_called()
        self.assertIn("room", self.queue.entries)

    def test_legacy_queue_uses_last_write(self):
        self.path.write_text(json.dumps({"entries": {
            "room": {"name": "Room", "reason": "loaded", "message": "legacy message"},
        }}))
        os.utime(self.path, (200, 200))
        self.queue = RestartQueue(self.path)
        self.assertFalse(self.sync())
        self.start(300)
        self.assertTrue(self.sync())

    def test_bridge_fallback_never_clears_an_unobserved_install(self):
        self.marker.unlink()
        self.assertFalse(self.sync())
        self.queue.observe({"run_id": "old"})
        self.queue.observe({"state": "unknown"})
        self.record("late", 400)
        self.queue.observe({"run_id": "new"})
        self.assertEqual(set(self.queue.entries), {"late"})
        self.queue.observe({"run_id": "next"})
        self.assertFalse(self.queue.entries)

    def test_first_activation_clears_only_changes_before_bridge_install(self):
        self.marker.unlink()
        self.assertFalse(self.sync())
        self.record(f"custom_components/{BRIDGE}", 300)
        self.record("late", 400)
        self.queue.observe({"run_id": "first"})
        self.assertEqual(set(self.queue.entries), {"late"})
