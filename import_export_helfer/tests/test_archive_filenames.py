"""Regression tests for portable, alias-based automation export filenames.

The helper is loaded using AST to avoid requiring Home Assistant, Flask or YAML
when running these filename-only unit tests.
"""
from __future__ import annotations

import ast
import hashlib
import re
import unittest
import unicodedata
from pathlib import Path


_SOURCE = Path(__file__).resolve().parents[1] / "app" / "main.py"
_MODULE = ast.parse(_SOURCE.read_text(encoding="utf-8"))
_HELPER = next(
    fn for fn in _MODULE.body
    if isinstance(fn, ast.FunctionDef) and fn.name == "make_automation_export_filename"
)
_NAMESPACE = {"hashlib": hashlib, "re": re, "unicodedata": unicodedata}
exec(compile(ast.Module(body=[_HELPER], type_ignores=[]), str(_SOURCE), "exec"), _NAMESPACE)
make_filename = _NAMESPACE["make_automation_export_filename"]


class AutomationArchiveNameTests(unittest.TestCase):
    def test_alias_instead_of_numeric_id(self):
        names = set()
        self.assertEqual(
            make_filename("Wohnzimmerlicht einschalten", "1769000049534", "yaml", names),
            "yaml_item/automation_wohnzimmerlicht_einschalten.yaml",
        )

    def test_portable_german_characters(self):
        self.assertEqual(
            make_filename("Küche & Außenlicht / Äpfel", "2", "yaml", set()),
            "yaml_item/automation_kueche_aussenlicht_aepfel.yaml",
        )

    def test_missing_and_unusable_alias_fall_back_to_id(self):
        names = set()
        self.assertEqual(make_filename("", "123", "yaml", names), "yaml_item/automation_123.yaml")
        self.assertEqual(make_filename("😀", "42", "yaml", names), "yaml_item/automation_42.yaml")

    def test_duplicate_aliases_are_never_overwritten(self):
        names = set()
        first = make_filename("Abendlicht", "1", "yaml", names)
        second = make_filename("Abendlicht", "2", "yaml", names)
        third = make_filename("Abendlicht", "2", "yaml", names)
        self.assertEqual(first, "yaml_item/automation_abendlicht.yaml")
        self.assertEqual(len(names), 3)
        self.assertNotEqual(first, second)
        self.assertNotEqual(second, third)
        self.assertTrue(second.startswith("yaml_item/automation_abendlicht_"))

    def test_path_traversal_is_sanitized(self):
        self.assertEqual(
            make_filename("../../etc/passwd", "3", "yaml", set()),
            "yaml_item/automation_etc_passwd.yaml",
        )

    def test_json_automation_is_supported(self):
        self.assertEqual(
            make_filename("Abendlicht", "1", "json", set()),
            "storage_item/automation_abendlicht.json",
        )

    def test_long_alias_is_bounded(self):
        self.assertLessEqual(
            len(make_filename("a" * 200, "100", "yaml", set())), 110
        )

    def test_import_metadata_is_still_the_source_of_truth(self):
        source = _SOURCE.read_text(encoding="utf-8")
        self.assertIn("zf.writestr('export_manifest.json', json.dumps(manifest, indent=2))", source)
        self.assertIn("'zip_path': filename", source)
        self.assertGreaterEqual(source.count("make_automation_export_filename("), 3)


if __name__ == "__main__":
    unittest.main()
