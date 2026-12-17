"""Language switches should affect both fresh and persisted status messages."""
import json
from pathlib import Path
from string import Formatter
import tempfile
import unittest
from unittest.mock import Mock, patch

from activation import MESSAGES, RestartQueue, outcome
from i18n import language
from i18n_runtime import EN
from supervisor import HomeAssistantClient, SupervisorError
from update_checker import UpdateChecker


class RuntimeLanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(language.reset, language.set("de"))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_templates_and_activation_messages(self):
        def fields(text):
            return sorted(key for _, key, _, _ in Formatter().parse(text) if key)

        for de, en in EN.items():
            self.assertEqual(fields(de), fields(en), de)
        self.assertEqual(outcome("browser")["message"], MESSAGES["browser"])
        language.set("en")
        for reason, template in MESSAGES.items():
            self.assertEqual(outcome(reason)["message"], EN[template])

    def test_queue_retranslates_old_and_new_entries_without_mutating_cache(self):
        path = self.root / "restart_queue.json"
        path.write_text(json.dumps({"entries": {
            "old": {"reason": "loaded", "name": "Old", "message": MESSAGES["loaded"]},
        }}))
        queue = RestartQueue(path)
        language.set("en")
        queue.record("new", "New", outcome("yaml"))
        queue = RestartQueue(path)
        before = path.read_bytes()
        for locale in ("en", "de", "en"):
            language.set(locale)
            entries = queue.public_entries()
            self.assertEqual(entries["old"]["message"], outcome("loaded")["message"])
            self.assertEqual(entries["new"]["message"], outcome("yaml")["message"])
        self.assertEqual(path.read_bytes(), before)

    def test_cached_update_with_warning_switches_in_both_directions(self):
        client = HomeAssistantClient("test-token")
        check = UpdateChecker(client, "1", self.root)
        warning = Mock(status_code=503)
        warning.json.return_value = {"message": "offline {detail}"}
        info = Mock(status_code=200)
        info.json.return_value = {"data": {"version": "1", "version_latest": "2"}}
        with patch("supervisor.requests.request", side_effect=[warning, info]) as request:
            german = check.check(force=True)
            self.assertIn("Neue Version 2", german["message"])
            language.set("en")
            for reader in (check, UpdateChecker(client, "1", self.root)):
                result = reader.check()
                self.assertEqual(result, reader.public_status())
                self.assertIn("Version 2 is available.", result["message"])
                self.assertIn("app store", result["message"])
                self.assertIn("rejected the request (503)", result["error"])
                self.assertIn("offline {detail}", result["error"])
                self.assertNotIn("error_fields", result)
            language.set("de")
            self.assertEqual(check.public_status(), german)
            self.assertEqual(request.call_count, 2)

    def test_legacy_formatted_cache_and_live_errors(self):
        (self.root / "update_status.json").write_text(json.dumps({
            "installed_version": "1", "latest_version": "2", "update_available": True,
            "message": "Neue Version 2 ist verfügbar. Der App-Store konnte nicht vollständig aktualisiert werden.",
            "error": "Supervisor-Anfrage wurde abgelehnt (502): offline",
        }))
        client = HomeAssistantClient("test-token")
        checker = UpdateChecker(client, "1", self.root)
        language.set("en")
        status = checker.public_status()
        self.assertIn("Version 2 is available.", status["message"])
        self.assertIn("app store", status["message"])
        self.assertIn("rejected the request (502): offline", status["error"])
        with patch.object(client, "websocket_command", return_value=None):
            with self.assertRaisesRegex(SupervisorError, "Marketplace did not return"):
                client.list_extension_repositories()
        client.token = ""
        status = checker.check(force=True)
        self.assertEqual(status["error"], "SUPERVISOR_TOKEN is unavailable.")
        language.set("de")
        self.assertEqual(checker.check()["error"], "SUPERVISOR_TOKEN ist nicht verfügbar.")
