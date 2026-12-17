"""Install real ZIP archives in temporary Home Assistant configuration trees."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

from manager import INSTALL_ROOTS, METADATA_NAME, PROTECTED_DOMAINS, ManagerError
from resource_manager import ExtensionManager


def integration(version="1.0", domain="room", prefix=""):
    return {
        prefix + "manifest.json": json.dumps({"domain": domain, "name": "Room", "version": version}),
        prefix + "__init__.py": f"VERSION = {version!r}",
    }


class ZipInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.config = self.base / "config"
        self.client = Mock()
        self.manager = ExtensionManager(
            self.config, self.base / "data", self.client, create_safety_backup=False
        )
        self.room = self.config / "custom_components/room"

    def install(self, files, filename="unknown.zip"):
        path = self.base / "in.zip"
        with ZipFile(path, "w") as archive:
            for name, value in files.items():
                archive.writestr(name, value)
        return self.manager.install_zip(path, filename, "auto", True)

    def test_auto_replace_and_restore_preserves_original_version(self):
        first = self.install(integration(prefix="repo-main/custom_components/room/"))
        self.assertFalse(first["replaced"])
        second = self.install(integration("2.0"), "whatever-20261010.181211.zip")
        self.assertTrue(second["replaced"])
        self.assertEqual(second["domain"], "room")
        self.assertEqual(second["version"], "2.0")
        third = self.install(integration("3.0", prefix="room/"))
        self.assertNotEqual(second["safety_archive"], third["safety_archive"])
        backup = Path(second["safety_archive"])
        self.assertRegex(backup.name, r"^room-\d{8}\.\d{6}\.zip$")
        with ZipFile(backup) as archive:
            self.assertEqual(json.loads(archive.read(METADATA_NAME))["extension"]["version"], "1.0")
        restored = self.manager.install_zip(backup, backup.name)
        self.assertEqual(restored["version"], "1.0")
        self.assertEqual((self.room / "__init__.py").read_text(), "VERSION = '1.0'")

    def test_bad_metadata_cannot_change_target_or_source(self):
        self.install(integration())
        result = self.install(integration("2.0"))
        with ZipFile(result["safety_archive"]) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        for name in (".storage/core.config_entries", "custom_components", "custom_components/other",
                     "custom_components/../room", "custom_components/.hidden", "/outside"):
            with self.subTest(target=name):
                meta = json.loads(files[METADATA_NAME])
                meta["destination_relative"] = meta["extension"]["relative_path"] = name
                meta["source_name"] = meta["extension"]["domain"] = Path(name).name
                with self.assertRaises(ManagerError):
                    self.install({**files, METADATA_NAME: json.dumps(meta)})
        with self.assertRaises(ManagerError):
            self.install({**files, "payload/__init__.py": "bad"})
        self.assertEqual((self.room / "__init__.py").read_text(), "VERSION = '2.0'")

    def test_v1_hacs_backup_uses_payload_version_even_if_metadata_refers_to_update(self):
        # Older releases wrote the incoming version into backups of the outgoing files.
        original = integration("1.2.3")
        digest = hashlib.sha256()
        for name, value in sorted(original.items()):
            digest.update(name.encode())
            digest.update(value.encode())
        metadata = {
            "format": "hacs-extension-manager/v1",
            "app_version": "20261208.171100",
            "extension": {
                "category": "integration", "domain": "room", "source": "hacs",
                "relative_path": "custom_components/room", "version": "2.0",
            },
            "destination_relative": "custom_components/room",
            "source_name": "room", "source_type": "directory",
            "payload_root": "payload", "sha256": digest.hexdigest(),
        }
        self.install(integration("2.0"))
        restored = self.install({METADATA_NAME: json.dumps(metadata), **integration("1.2.3", prefix="payload/")})
        self.assertEqual(restored["version"], "1.2.3")
        backup = Path(restored["safety_archive"])
        reverted = self.manager.install_zip(backup, backup.name)
        self.assertEqual(reverted["version"], "2.0")

    def test_protected_ambiguous_malformed_or_unsafe_zip(self):
        invalid = [
            {**integration(), **integration(prefix="extra/")},
            {**integration(), **integration(domain="other", prefix="other/")},
            {"manifest.json": "{}", "__init__.py": ""},
            {"manifest.json": '{"domain": "room"}'},
            {"manifest.json": '{"domain": "room"}', "__init__.py": ""},
            {"sample.js": "bad", "sample.py": "bad"},
            {"apps/one/one.py": "", "apps/two/two.py": ""},
            {"../outside": "bad"},
            {"unknown.txt": "bad"},
            {"test.py": "", "other.py": ""},
            *[integration(domain=domain) for domain in PROTECTED_DOMAINS],
        ]
        for files in invalid:
            with self.subTest(files=files), self.assertRaises(ManagerError):
                self.install(files)
        self.assertFalse(self.room.exists())

    def test_never_replace_wrong_content_or_follow_symlink(self):
        self.room.mkdir(parents=True)
        other = self.room / "manifest.json"
        other.write_text('{"domain":"unrelated"}')
        with self.assertRaises(ManagerError):
            self.install(integration())
        self.assertTrue(other.exists())
        self.room.rename(self.config / "elsewhere")
        self.room.symlink_to(self.config / "elsewhere", target_is_directory=True)
        with self.assertRaises(ManagerError):
            self.install(integration())

    def test_backup_failure_retains_current_version(self):
        self.install(integration())
        with patch.object(self.manager, "create_archive", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.install(integration("2.0"))
        self.assertEqual((self.room / "__init__.py").read_text(), "VERSION = '1.0'")
        self.assertEqual(list(self.room.parent.iterdir()), [self.room])

    def test_non_integration_detection_and_file_restore(self):
        for name, category in [
            ("hacs-repo-main/custom_templates/clock.jinja", "template"),
            ("night.yaml", "theme"),
            ("python_scripts/hello.py", "python_script"),
            ("appdaemon/apps/demo/app.py", "appdaemon"),
            ("repo-main/themes/dusk/dusk.yaml", "theme"),
            ("repo-main/apps/motion/motion.cs", "netdaemon"),
            ("demo.cs", "netdaemon"),
        ]:
            with self.subTest(name=name):
                result = self.install({name: "old"}, "demo-20261217.103000.zip")
                self.assertEqual(result["category"], category)
                self.assertEqual(result["domain"], "")
                self.assertEqual(Path(result["destination"]).parent.as_posix(), INSTALL_ROOTS[category][0])
                new = self.install({name: "new"}, "demo-20261217.105500.zip")
                self.assertTrue(new["replaced"])
                backup = Path(new["safety_archive"])
                restored = self.manager.install_zip(backup, backup.name)
                self.assertEqual(restored["destination"], result["destination"])

    def test_safety_backup_of_large_compressible_asset_is_restorable(self):
        self.install({**integration(), "data": "A" * 100000})
        backup = Path(self.install(integration("2.0"))["safety_archive"])
        self.manager.install_zip(backup, backup.name)
        self.assertEqual((self.room / "data").stat().st_size, 100000)

    def test_resource_failure_restores_old_files(self):
        with patch("resource_manager.register_dashboard_resource", return_value={"status": "created"}):
            self.install({"demo.css": "old"}, "demo-1.0.zip")
        self.client.get_lovelace_info.return_value = {"resource_mode": "yaml"}
        with self.assertRaises(ManagerError):
            self.install({"demo.css": "new"}, "demo-2.0.zip")
        self.assertEqual((self.config / "www/community/demo/demo.css").read_text(), "old")
        with self.assertRaises(ManagerError):
            self.install({"different.css": "new"}, "demo-3.0.zip")
