"""Filesystem, ZIP and dashboard messages follow the current user's language."""
import ast
from pathlib import Path
from string import Formatter
import tempfile
import unittest
from unittest.mock import Mock

from frontend_resources import DashboardResourceError, entry_file
from i18n import language
from i18n_files import EN
from manager import CATEGORY_LABELS, Extension, ExtensionManager, ManagerError
from supervisor import SupervisorError


class FileTranslationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.client = Mock()
        self.manager = ExtensionManager(self.root / "config", self.root / "data", self.client)
        self.addCleanup(language.reset, language.set("en"))

    def test_all_messages_have_translations_and_matching_format_fields(self):
        labels = set(CATEGORY_LABELS.values())
        for module in ("manager.py", "resource_manager.py", "frontend_resources.py"):
            code = Path(__file__).resolve().parents[1] / module
            for node in ast.walk(ast.parse(code.read_text(encoding="utf-8"))):
                if (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr"
                        and isinstance(node.args[0], ast.Constant)):
                    labels.add(node.args[0].value)
        for label in labels:
            with self.subTest(label=label):
                self.assertIn(label, EN)
                self.assertEqual(
                    {name for _, name, _, _ in Formatter().parse(label) if name},
                    {name for _, name, _, _ in Formatter().parse(EN[label]) if name},
                )

    def test_cached_labels_are_rendered_for_the_current_user(self):
        item = Extension("id", "python_script", "Sonstige", "p", "p")
        self.assertEqual(self.manager.hacs_status["message"], "Not checked yet")
        self.client.list_extension_repositories.return_value = ("marketplace", [])
        self.manager.scan()
        self.assertEqual(self.manager.hacs_status["message"], "Connected to Marketplace")
        self.assertEqual(item.public()["category_label"], "Python script")
        self.assertEqual(item.public()["name"], "Sonstige")
        language.set("de")
        self.assertEqual(self.manager.hacs_status["message"], "Marketplace verbunden")
        self.assertEqual(item.public()["category_label"], "Python-Skript")
        self.client.list_extension_repositories.side_effect = SupervisorError.translated(
            "Home-Assistant-WebSocket nicht erreichbar: {exc}", exc="offline {code}"
        )
        self.manager.scan()
        self.assertEqual(
            self.manager.hacs_status["message"], "Home-Assistant-WebSocket nicht erreichbar: offline {code}"
        )
        language.set("en")
        self.assertEqual(
            self.manager.hacs_status["message"], "Cannot connect to the Home Assistant WebSocket: offline {code}"
        )
        self.assertNotIn("error_fields", self.manager.hacs_status)

    def test_dynamic_fields_are_kept_verbatim(self):
        with self.assertRaisesRegex(ManagerError, r"path .*\{name\} does not exist"):
            self.manager._remove_path(self.root / "{name}")
        (self.root / "hacs.json").write_text('{"filename":"{id}.js"}')
        with self.assertRaisesRegex(DashboardResourceError, r"missing the resource '\{id\}.js'"):
            entry_file(self.root)
