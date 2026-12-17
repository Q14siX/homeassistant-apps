"""Filesystem and ZIP management for HACS extensions."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import shutil
import stat
import tempfile
import threading
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from itertools import chain
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

from i18n import tr
from supervisor import HomeAssistantClient, SupervisorError

APP_VERSION = "20261217.104000"
ARCHIVE_FORMAT = "hacs-extension-manager/v1"
METADATA_NAME = "hacs-extension-manager.json"
IGNORED_NAMES = {".DS_Store", "Thumbs.db"}
IGNORED_PARTS = {"__MACOSX", "__pycache__", ".git", ".github", ".idea", ".vscode"}
CATEGORY_LABELS = {
    "integration": "Integration",
    "plugin": "Frontend",
    "theme": "Theme",
    "python_script": "Python-Skript",
    "template": "Template",
    "appdaemon": "AppDaemon",
    "netdaemon": "NetDaemon",
    "unknown": "Sonstige",
}


INSTALL_ROOTS = {
    "integration": ("custom_components",),
    "plugin": ("www/community",),
    "theme": ("themes",),
    "python_script": ("python_scripts",),
    "template": ("custom_templates",),
    "appdaemon": ("appdaemon/apps", "apps"),
    "netdaemon": ("netdaemon/apps",),
}
PROTECTED_DOMAINS = {"hacs", "marketplace", "hacs_manager_bridge"}


class ManagerError(RuntimeError):
    """User-facing extension manager error."""


@dataclass(slots=True)
class Extension:
    id: str
    category: str
    name: str
    path: str
    relative_path: str
    version: str = ""
    domain: str = ""
    repository: str = ""
    repository_id: str = ""
    source: str = "filesystem"
    size: int = 0
    modified: str = ""
    protected: bool = False
    pending_restart: bool = False
    warnings: list[str] = field(default_factory=list)

    def public(self) -> dict[str, Any]:
        data = asdict(self)
        data["category_label"] = tr(CATEGORY_LABELS.get(self.category, self.category))
        return data


@dataclass(slots=True)
class InstallCandidate:
    category: str
    name: str
    source_path: Path
    destination_relative: str
    version: str = ""
    domain: str = ""
    archive_metadata: dict[str, Any] = field(default_factory=dict)


class ExtensionManager:
    def __init__(
        self,
        config_root: str | Path,
        data_root: str | Path,
        ha_client: HomeAssistantClient | None = None,
        max_upload_mb: int = 250,
        create_safety_backup: bool = True,
        prefer_hacs_uninstall: bool = True,
    ) -> None:
        self.config_root = Path(config_root).resolve()
        self.data_root = Path(data_root).resolve()
        self.ha_client = ha_client or HomeAssistantClient()
        self.max_upload_bytes = max_upload_mb * 1024 * 1024
        self.max_uncompressed_bytes = max(self.max_upload_bytes * 5, 1024 * 1024 * 1024)
        self.create_safety_backup = create_safety_backup
        self.prefer_hacs_uninstall = prefer_hacs_uninstall
        self.archive_root = self.data_root / "archives"
        self.safety_root = self.data_root / "safety_backups"
        self.upload_root = self.data_root / "uploads"
        for path in (self.archive_root, self.safety_root, self.upload_root):
            path.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._hacs_status: dict[str, Any] = {
            "available": False,
            "source": "filesystem",
            "pending_restart": 0,
        }

    @property
    def hacs_status(self) -> dict[str, Any]:
        """Localize the shared scan status for the current request."""
        status = self._hacs_status.copy()
        if "error_template" in status:
            message = tr(status.pop("error_template"), **status.pop("error_fields"))
        elif status["available"]:
            message = tr("Marketplace verbunden") if status["source"] == "marketplace" else tr("HACS verbunden")
        else:
            message = tr("Noch nicht geprüft")
        return {**status, "message": message}

    # ---------- IDs and paths ----------
    @staticmethod
    def _encode_id(category: str, relative_path: str) -> str:
        raw = f"{category}\0{relative_path}".encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def _path_from_relative(self, relative_path: str) -> Path:
        candidate = (self.config_root / relative_path).resolve()
        try:
            candidate.relative_to(self.config_root)
        except ValueError as exc:
            raise ManagerError(tr("Pfad liegt außerhalb der Home-Assistant-Konfiguration.")) from exc
        return candidate

    # ---------- Scanning ----------
    def scan(self) -> list[Extension]:
        with self._lock:
            found: dict[tuple[str, str], Extension] = {}
            self._scan_filesystem(found)
            self._scan_hacs(found)
            items = list(found.values())
            for item in items:
                path = Path(item.path)
                item.size = self._path_size(path)
                item.modified = self._modified_iso(path)
            return sorted(items, key=lambda x: (x.category, x.name.lower()))

    def _scan_hacs(self, found: dict[tuple[str, str], Extension]) -> None:
        try:
            source, repositories = self.ha_client.list_extension_repositories()
        except SupervisorError as exc:
            self._hacs_status = {
                "available": False,
                "source": "filesystem",
                "error_template": exc.template,
                "error_fields": exc.fields,
                "pending_restart": 0,
            }
            return

        self._hacs_status = {
            "available": True,
            "source": source,
            "pending_restart": sum(repo.get("status") == "pending-restart" for repo in repositories),
        }
        # The catalog can supply metadata only for an existing, independently
        # detected extension of the same kind. Never use its path as a delete target.
        for repo in repositories:
            if not repo.get("installed") or not repo.get("local_path"):
                continue
            category = str(repo.get("category") or "")
            path = Path(str(repo["local_path"]))
            if path.is_relative_to("/config"):
                path = path.relative_to("/config")
            elif path.is_absolute():
                if not path.is_relative_to(self.config_root):
                    continue
                path = path.relative_to(self.config_root)
            # Single-file categories report the shared parent directory.
            if category in {"python_script", "template"} and repo.get("file_name"):
                filename = str(repo["file_name"])
                if filename != Path(filename).name:
                    continue
                if path.name != filename:
                    path /= filename
            item = found.get((category, path.as_posix()))
            if not item:
                continue
            if category == "integration" and repo.get("domain") != item.domain:
                continue
            item.source = source
            item.repository = str(repo.get("full_name") or "")
            item.repository_id = str(repo.get("id") or "")
            # IDs are tied to the provider. If a rescan loses the connection,
            # an already open menu must not delete the files by accident.
            item.id = self._encode_id(f"{source}:{item.repository_id}:{category}", item.relative_path)
            item.name = str(repo.get("name") or item.name)
            item.version = item.version or str(repo.get("installed_version") or "")
            item.pending_restart = repo.get("status") == "pending-restart"
            item.protected = item.protected or not item.repository_id

    def _scan_filesystem(self, found: dict[tuple[str, str], Extension]) -> None:
        # Integrations
        root = self.config_root / "custom_components"
        if root.is_dir():
            for directory in root.iterdir():
                if (
                    not directory.is_dir() or directory.is_symlink()
                    or directory.name.startswith(".") or directory.name == "hacs"
                ):
                    continue
                manifest = self._read_json(directory / "manifest.json")
                if not manifest:
                    continue
                self._add_filesystem_item(
                    found,
                    "integration",
                    directory,
                    str(manifest.get("name") or directory.name),
                    version=str(manifest.get("version") or ""),
                    domain=str(manifest.get("domain") or directory.name),
                )

        # Frontend repositories
        root = self.config_root / "www" / "community"
        if root.is_dir():
            for entry in root.iterdir():
                if entry.name.startswith("."):
                    continue
                self._add_filesystem_item(found, "plugin", entry, self._pretty_name(entry.name))

        # Themes (top-level files and folders)
        root = self.config_root / "themes"
        if root.is_dir():
            for entry in root.iterdir():
                if entry.name.startswith(".") or entry.name in IGNORED_NAMES:
                    continue
                if entry.is_dir() or entry.suffix.lower() in {".yaml", ".yml"}:
                    self._add_filesystem_item(found, "theme", entry, self._pretty_name(entry.stem))

        # Python scripts
        root = self.config_root / "python_scripts"
        if root.is_dir():
            for entry in root.glob("*.py"):
                self._add_filesystem_item(
                    found, "python_script", entry, self._pretty_name(entry.stem)
                )

        # Reusable Jinja templates (HACS template repositories)
        root = self.config_root / "custom_templates"
        if root.is_dir():
            for entry in root.glob("*.jinja"):
                self._add_filesystem_item(
                    found, "template", entry, self._pretty_name(entry.stem)
                )

        # AppDaemon apps
        for root in (
            self.config_root / "appdaemon" / "apps",
            self.config_root / "apps",
        ):
            if root.is_dir():
                for entry in root.iterdir():
                    if entry.name.startswith("."):
                        continue
                    self._add_filesystem_item(
                        found, "appdaemon", entry, self._pretty_name(entry.stem)
                    )

        # NetDaemon apps
        root = self.config_root / "netdaemon" / "apps"
        if root.is_dir():
            for entry in root.iterdir():
                if entry.name.startswith("."):
                    continue
                self._add_filesystem_item(
                    found, "netdaemon", entry, self._pretty_name(entry.stem)
                )

    def _add_filesystem_item(
        self,
        found: dict[tuple[str, str], Extension],
        category: str,
        path: Path,
        name: str,
        version: str = "",
        domain: str = "",
    ) -> None:
        try:
            if path.resolve() != path:
                return
            relative = path.relative_to(self.config_root).as_posix()
        except (ValueError, OSError, RuntimeError):
            return
        key = (category, relative)
        if key in found:
            return
        found[key] = Extension(
            id=self._encode_id(category, relative),
            category=category,
            name=name,
            path=str(path),
            relative_path=relative,
            version=version,
            domain=domain,
            source="filesystem",
            protected=category == "integration" and path.name in PROTECTED_DOMAINS,
        )

    def get_extension(self, extension_id: str) -> Extension:
        for item in self.scan():
            if item.id == extension_id:
                return item
        raise ManagerError(tr("Die Erweiterung oder ihre Quelle hat sich geändert. Bitte Liste aktualisieren."))

    # ---------- Archive ----------
    def create_archive(self, extension: Extension, target_dir: Path | None = None) -> Path:
        with self._lock:
            return self._write_archive(extension, target_dir or self.archive_root)

    def _write_archive(self, extension: Extension, target_dir: Path) -> Path:
        source = Path(extension.path)
        if not source.exists():
            raise ManagerError(tr("Die zu sichernde Erweiterung existiert nicht mehr."))
        if source.resolve() != source or not source.is_relative_to(self.config_root):
            raise ManagerError(tr("Das Sicherungsziel ist kein lokaler Erweiterungspfad."))
        if any(p.is_symlink() or not (p.is_dir() or p.is_file())
               for p in chain((source,), source.rglob("*"))):
            raise ManagerError(tr("Die Erweiterung enthält Links oder nicht unterstützte Dateien."))
        target_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().astimezone()
        safe_name = self._slug(extension.domain or extension.name or source.stem)[:100]
        metadata = {
            "format": ARCHIVE_FORMAT,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "app_version": APP_VERSION,
            "extension": extension.public(),
            "destination_relative": extension.relative_path,
            "payload_root": "payload",
            "source_type": "directory" if source.is_dir() else "file",
            "source_name": source.name,
            "sha256": self._tree_hash(source),
        }
        # Never truncate another backup, even on repeated uploads in one second.
        while True:
            target = target_dir / f"{safe_name}-{timestamp:%Y%m%d.%H%M%S}.zip"
            try:
                output = target.open("xb")
                break
            except FileExistsError:
                timestamp += timedelta(seconds=1)
        try:
            with output, zipfile.ZipFile(
                output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1
            ) as archive:
                archive.writestr(METADATA_NAME, json.dumps(metadata, ensure_ascii=False, indent=2))
                if source.is_dir():
                    archive.mkdir("payload/")
                    for path in self._iter_payload_files(source):
                        archive.write(path, f"payload/{path.relative_to(source).as_posix()}")
                    for directory in self._iter_empty_dirs(source):
                        archive.mkdir(f"payload/{directory.relative_to(source).as_posix()}/")
                else:
                    archive.write(source, f"payload/{source.name}")
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return target

    def delete_extension(self, extension: Extension) -> dict[str, Any]:
        with self._lock:
            if extension.protected:
                raise ManagerError(tr("Diese Erweiterung ist geschützt und kann nicht gelöscht werden."))
            path = Path(extension.path)
            if path.resolve() != path or not path.exists():
                raise ManagerError(tr("Die Erweiterung wurde verschoben oder entfernt."))

            safety_archive = None
            if self.create_safety_backup:
                safety_archive = self.create_archive(extension, self.safety_root)

            method = extension.source
            if method == "hacs" and not self.prefer_hacs_uninstall:
                method = "filesystem"
            if method == "filesystem":
                self._remove_path(path)
            else:
                if not extension.repository_id or not self.ha_client.available:
                    raise ManagerError(tr("Keine Verbindung zur Installationsquelle. Löschen abgebrochen."))
                try:
                    if method == "marketplace":
                        self.ha_client.uninstall_marketplace_repository(extension.repository_id)
                    elif method == "hacs":
                        self.ha_client.remove_hacs_repository(extension.repository_id)
                    else:
                        raise ManagerError(tr("Unbekannte Installationsquelle."))
                except SupervisorError as exc:
                    if exc.code == "repository_in_use":
                        raise ManagerError(
                            tr(
                                "Der Marketplace kann diese Integration nicht entfernen. "
                                "Sie ist in Home Assistant noch eingerichtet."
                            )
                        ) from exc
                    raise ManagerError(tr("Deinstallation nicht bestätigt. {exc}", exc=exc)) from exc
                if path.exists():
                    raise ManagerError(
                        tr(
                            "Die Installationsquelle hat noch Dateien zurückgelassen. "
                            "Bitte die Liste aktualisieren und die Installation prüfen."
                        )
                    )
            return {
                "deleted": True,
                "method": method,
                "warning": "",
                "safety_archive": str(safety_archive) if safety_archive else "",
            }

    # ---------- Installation ----------
    def install_zip(
        self,
        zip_path: Path,
        original_name: str,
        category_hint: str = "auto",
        overwrite: bool = True,
    ) -> dict[str, Any]:
        if zip_path.stat().st_size > self.max_upload_bytes:
            raise ManagerError(tr("Die ZIP-Datei überschreitet die konfigurierte Maximalgröße."))
        with self._lock, tempfile.TemporaryDirectory(prefix="hacs-ext-") as temp_name:
            root = Path(temp_name)
            try:
                self._safe_extract(zip_path, root)
            except (zipfile.BadZipFile, NotImplementedError, FileExistsError,
                    IsADirectoryError, NotADirectoryError) as exc:
                raise ManagerError(tr("Die ZIP-Datei kann nicht entpackt werden.")) from exc
            self._cleanup_extracted(root)
            candidate = self._detect_candidate(root, original_name, category_hint)
            destination = self._install_destination(candidate)
            destination.parent.mkdir(parents=True, exist_ok=True)

            # A private directory on the same filesystem preserves the entry filename
            # and leaves older interrupted transactions alone.
            work = Path(tempfile.mkdtemp(prefix=".hacs-install-", dir=destination.parent))
            staging = work / "new" / destination.name
            rollback = work / "old"
            previous_backup = None
            try:
                staging.parent.mkdir()
                self._copy_candidate(candidate, staging)
                self._validate_staged(candidate, staging)
                if destination.exists():
                    if not overwrite:
                        raise ManagerError(tr("Die Erweiterung ist bereits installiert."))
                    existing = self._extension_for_destination(candidate, destination)
                    previous_backup = self.create_archive(existing, self.safety_root)
                    destination.rename(rollback)
                try:
                    staging.rename(destination)
                    resource = self._register_install(candidate, destination)
                except Exception:
                    if not staging.exists() and destination.exists():
                        destination.rename(staging)
                    if rollback.exists():
                        rollback.rename(destination)
                    raise
            except Exception:
                # A failed rollback must never remove the last copy of the old files.
                if not rollback.exists():
                    shutil.rmtree(work, ignore_errors=True)
                raise

            warning = ""
            try:
                shutil.rmtree(work)
            except OSError as exc:
                warning = tr("Temporäre Sicherheitskopie konnte nicht bereinigt werden: {exc}", exc=exc)
            return {
                "installed": True,
                "category": candidate.category,
                "category_label": tr(CATEGORY_LABELS.get(candidate.category, candidate.category)),
                "name": candidate.name,
                "domain": candidate.domain if candidate.category == "integration" else "",
                "version": candidate.version,
                "destination": candidate.destination_relative,
                "replaced": previous_backup is not None,
                "safety_archive": str(previous_backup) if previous_backup else "",
                "resource_registration": resource,
                "warning": warning,
                "hacs_tracking_note": tr("Lokale ZIPs werden nicht automatisch im Marketplace registriert."),
            }

    def _register_install(
        self, candidate: InstallCandidate, destination: Path
    ) -> dict[str, str] | None:
        """Hook for registration after the swap and before rollback cleanup."""
        return None

    def _install_destination(self, candidate: InstallCandidate) -> Path:
        """Accept exactly one extension below a known root, including for v1 backups."""
        relative = PurePosixPath(candidate.destination_relative)
        if (relative.parent.as_posix() not in INSTALL_ROOTS.get(candidate.category, ())
                or relative.as_posix() != candidate.destination_relative
                or relative.name.startswith(".") or "\\" in relative.name
                or any(ord(char) < 32 for char in relative.name)):
            raise ManagerError(tr("Der Zielpfad passt nicht zum Erweiterungstyp."))
        if candidate.category == "integration":
            manifest = self._read_json(candidate.source_path / "manifest.json")
            domain = manifest.get("domain")
            if (not isinstance(domain, str) or not re.fullmatch(r"[a-z0-9_]+", domain)
                    or domain != relative.name or domain in PROTECTED_DOMAINS or domain in IGNORED_PARTS
                    or (candidate.domain and candidate.domain != domain)):
                raise ManagerError(tr("Die Integrationsdomain ist geschützt oder passt nicht zum Ziel."))
            candidate.domain = domain
            candidate.name = str(manifest.get("name") or domain)
            version = manifest.get("version")
            if not isinstance(version, str) or not version.strip():
                raise ManagerError(tr("In der manifest.json fehlt eine gültige Versionsangabe."))
            candidate.version = version
        destination = self.config_root / relative
        parent = self.config_root
        for part in relative.parts:
            parent /= part
            if parent.is_symlink():
                raise ManagerError(tr("Symbolische Links sind im Installationsziel nicht erlaubt."))
        if destination.exists() and destination.is_dir() != candidate.source_path.is_dir():
            raise ManagerError(tr("Die Erweiterung passt nicht zum vorhandenen Ziel."))
        return destination

    def _detect_candidate(
        self, root: Path, original_name: str, category_hint: str
    ) -> InstallCandidate:
        metadata_file = root / METADATA_NAME
        if metadata_file.is_file():
            metadata = self._read_json(metadata_file)
            if metadata.get("format") != ARCHIVE_FORMAT:
                raise ManagerError(tr("Unbekanntes Sicherungsformat."))
            relative = str(metadata.get("destination_relative") or "").strip()
            if not relative:
                raise ManagerError(tr("Die Sicherung enthält keinen gültigen Zielpfad."))
            extension = metadata.get("extension")
            if not isinstance(extension, dict) or extension.get("relative_path", relative) != relative:
                raise ManagerError(tr("Die Sicherungsdaten passen nicht zum Zielpfad."))
            category = str(extension.get("category") or "")
            if category not in INSTALL_ROOTS:
                raise ManagerError(tr("Die Sicherung enthält eine unbekannte Erweiterungskategorie."))
            source_name = metadata.get("source_name", Path(relative).name)
            if (source_name != Path(relative).name or not source_name or str(source_name).startswith(".")
                    or metadata.get("payload_root", "payload") != "payload"):
                raise ManagerError(tr("Die Sicherung enthält einen ungültigen Nutzdatenpfad."))
            source_path = root / "payload"
            source_type = metadata.get("source_type")
            if source_type == "file":
                source_path /= source_name
                if not source_path.is_file():
                    raise ManagerError(tr("Die Sicherung enthält die erwartete Datei nicht."))
            elif source_type != "directory" or not source_path.is_dir():
                raise ManagerError(tr("Die Sicherung enthält einen ungültigen Nutzdatentyp."))
            expected_hash = str(metadata.get("sha256") or "")
            if not (re.fullmatch(r"[a-f0-9]{64}", expected_hash)
                    and hmac.compare_digest(expected_hash, self._tree_hash(source_path))):
                raise ManagerError(tr("Die Prüfsumme der Sicherung ist ungültig."))
            return InstallCandidate(
                category=category,
                name=str(extension.get("name") or Path(relative).name),
                source_path=source_path,
                destination_relative=relative,
                version=str(extension.get("version") or ""),
                domain=str(extension.get("domain") or ""),
                archive_metadata=metadata,
            )

        manifests = [
            path
            for path in root.rglob("manifest.json")
            if not any(part in IGNORED_PARTS for part in path.parts)
        ]
        candidates: list[InstallCandidate] = []
        for manifest_path in manifests:
            manifest = self._read_json(manifest_path)
            domain = str(manifest.get("domain") or "").strip()
            if not re.fullmatch(r"[a-z0-9_]+", domain):
                continue
            component_dir = manifest_path.parent
            candidates.append(
                InstallCandidate(
                    category="integration",
                    name=str(manifest.get("name") or domain),
                    source_path=component_dir,
                    destination_relative=f"custom_components/{domain}",
                    version=str(manifest.get("version") or ""),
                    domain=domain,
                )
            )
        if len(candidates) > 1:
            raise ManagerError(tr("Mehrere Integrationen gefunden. Bitte pro ZIP nur eine Erweiterung verwenden."))
        if candidates:
            return candidates[0]
        effective_root = self._single_content_root(root)
        hint = self._guess_non_integration_category(effective_root)
        if (any(p.is_dir() for p in root.rglob("custom_components"))
                or (hint != "appdaemon" and next(root.rglob("__init__.py"), None))):
            raise ManagerError(tr("Die Integration enthält keine gültige manifest.json mit einer Domain."))
        if hint in {"theme", "netdaemon", "appdaemon"}:
            folder_name = "themes" if hint == "theme" else "apps"
            directories = [
                p for p in root.rglob(folder_name) if p.is_dir()
                and p.relative_to(root).parts.count(folder_name) == 1
            ]
            if len(directories) > 1:
                raise ManagerError(tr("Mehrere Erweiterungsverzeichnisse gefunden."))
            if directories:
                entries = list(directories[0].iterdir())
                if len(entries) != 1:
                    raise ManagerError(tr("Bitte nur eine Erweiterung je ZIP hochladen."))
                source = entries[0]
                category_root = INSTALL_ROOTS[hint][0]
                return InstallCandidate(
                    hint, self._pretty_name(source.stem), source, f"{category_root}/{source.name}"
                )
        label = effective_root.name if effective_root != root else Path(original_name).stem
        # Keep the installation path stable across versioned releases.
        label = re.sub(r"[-_.]v?(?:\d{4,}|\d+(?:\.\d+){1,3})(?:[._-]\d+)*$", "", label, flags=re.I)
        slug = self._slug(label)
        if hint == "plugin":
            return InstallCandidate(
                "plugin", self._pretty_name(slug), effective_root, f"www/community/{slug}"
            )
        if hint == "theme":
            # One YAML file can be restored as a file; otherwise use a directory.
            yaml_files = list(effective_root.glob("*.yaml")) + list(effective_root.glob("*.yml"))
            if effective_root == root and len(yaml_files) == 1 and len(list(root.iterdir())) == 1:
                source = yaml_files[0]
                return InstallCandidate(
                    "theme", self._pretty_name(source.stem), source, f"themes/{source.name}"
                )
            return InstallCandidate(
                "theme", self._pretty_name(slug), effective_root, f"themes/{slug}"
            )
        if hint == "python_script":
            py_files = list(effective_root.rglob("*.py"))
            if len(py_files) != 1:
                raise ManagerError(tr("Für ein Python-Skript muss die ZIP genau eine .py-Datei enthalten."))
            source = py_files[0]
            return InstallCandidate(
                "python_script",
                self._pretty_name(source.stem),
                source,
                f"python_scripts/{source.name}",
            )
        if hint == "appdaemon":
            return InstallCandidate(
                "appdaemon",
                self._pretty_name(slug),
                effective_root,
                f"appdaemon/apps/{slug}",
            )
        if hint == "netdaemon":
            return InstallCandidate(
                "netdaemon",
                self._pretty_name(slug),
                effective_root,
                f"netdaemon/apps/{slug}",
            )
        if hint == "template":
            files = list(effective_root.rglob("*.jinja"))
            if len(files) != 1:
                raise ManagerError(tr("Für ein Template ist genau eine .jinja-Datei erforderlich."))
            source = files[0]
            return InstallCandidate(
                "template",
                self._pretty_name(source.stem),
                source,
                f"custom_templates/{source.name}",
            )
        raise ManagerError(
            tr("Der Erweiterungstyp ist nicht eindeutig. Bitte eine ZIP mit genau einer Erweiterung wählen.")
        )

    @staticmethod
    def _guess_non_integration_category(root: Path) -> str:
        files = [p for p in root.rglob("*") if p.is_file()]
        suffixes = {p.suffix.lower() for p in files}
        kinds = sum(bool(suffixes & extensions) for extensions in (
            {".js", ".mjs", ".css"}, {".cs", ".csproj"}, {".py"}, {".jinja"},
        ))
        if kinds > 1:
            return "unknown"
        if suffixes & {".js", ".mjs", ".css"}:
            return "plugin"
        if suffixes & {".cs", ".csproj"}:
            return "netdaemon"
        if ".py" in suffixes:
            if root.name in {"appdaemon", "apps"} or any(
                {"appdaemon", "apps"} & set(p.relative_to(root).parts)
                or p.name.lower() == "apps.yaml" for p in files
            ):
                return "appdaemon"
            return "unknown" if suffixes & {".yaml", ".yml"} else "python_script"
        if ".jinja" in suffixes:
            return "template"
        if suffixes & {".yaml", ".yml"}:
            return "theme"
        return "unknown"

    def _copy_candidate(self, candidate: InstallCandidate, staging: Path) -> None:
        source = candidate.source_path
        if source.is_dir():
            shutil.copytree(source, staging, ignore=self._copy_ignore)
        else:
            staging.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, staging)

    def _validate_staged(self, candidate: InstallCandidate, staging: Path) -> None:
        if candidate.category == "integration":
            manifest_path = staging / "manifest.json"
            manifest = self._read_json(manifest_path)
            if not manifest:
                raise ManagerError(tr("Die Integration enthält keine gültige manifest.json."))
            if str(manifest.get("domain") or "") != candidate.domain:
                raise ManagerError(tr("Die Domain der Integration stimmt nach dem Kopieren nicht überein."))
            if not (staging / "__init__.py").is_file():
                raise ManagerError(tr("Die Integration enthält keine __init__.py."))
        elif candidate.category in {"python_script", "template"}:
            suffix = ".py" if candidate.category == "python_script" else ".jinja"
            if not staging.is_file() or staging.suffix != suffix or staging.name == "__init__.py":
                raise ManagerError(tr("Der Dateityp passt nicht zur Erweiterung."))
        elif candidate.category in {"theme", "appdaemon", "netdaemon"}:
            self._validate_content(candidate.category, staging)
        if not staging.exists():
            raise ManagerError(tr("Die Erweiterung konnte nicht in den Zielbereich kopiert werden."))

    @staticmethod
    def _validate_content(category: str, path: Path) -> None:
        suffixes = {
            "theme": {".yaml", ".yml"},
            "appdaemon": {".py"},
            "netdaemon": {".cs", ".csproj"},
        }[category]
        entries = path.rglob("*") if path.is_dir() else [path]
        if not any(item.is_file() and item.suffix.lower() in suffixes for item in entries):
            raise ManagerError(tr("Der Inhalt passt nicht zum Erweiterungstyp."))

    def _extension_for_destination(
        self, candidate: InstallCandidate, destination: Path
    ) -> Extension:
        relative = destination.relative_to(self.config_root).as_posix()
        manifest = {}
        if candidate.category == "integration":
            manifest = self._read_json(destination / "manifest.json")
            if manifest.get("domain") != candidate.domain:
                raise ManagerError(tr("Die vorhandene Installation gehört nicht zur erkannten Domain."))
        elif candidate.category in {"theme", "appdaemon", "netdaemon"}:
            self._validate_content(candidate.category, destination)
        return Extension(
            id=self._encode_id(candidate.category, relative),
            category=candidate.category,
            name=str(manifest.get("name") or candidate.name),
            path=str(destination),
            relative_path=relative,
            version=str(manifest.get("version") or ""),
            domain=candidate.domain,
            source="filesystem",
        )

    # ---------- ZIP safety ----------
    def _safe_extract(self, zip_path: Path, destination: Path) -> None:
        if not zipfile.is_zipfile(zip_path):
            raise ManagerError(tr("Die hochgeladene Datei ist keine gültige ZIP-Datei."))
        total_size = 0
        with zipfile.ZipFile(zip_path) as archive:
            members = archive.infolist()
            if not members:
                raise ManagerError(tr("Die ZIP-Datei ist leer."))
            paths = set()
            for member in members:
                posix = PurePosixPath(member.filename.replace("\\", "/"))
                if posix.is_absolute() or ".." in posix.parts:
                    raise ManagerError(tr("Die ZIP-Datei enthält einen unsicheren Pfad."))
                if not posix.parts:
                    continue
                if posix in paths or member.flag_bits & 1:
                    raise ManagerError(tr("ZIPs mit doppelten Pfaden oder Passwort sind nicht unterstützt."))
                paths.add(posix)
                mode = (member.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise ManagerError(tr("Symbolische Links in ZIP-Dateien sind nicht erlaubt."))
                total_size += member.file_size
                if total_size > self.max_uncompressed_bytes:
                    raise ManagerError(tr("Die entpackten Daten überschreiten das Sicherheitslimit."))
                if member.compress_size > 0 and member.file_size / member.compress_size > 250:
                    raise ManagerError(tr("Die ZIP-Datei weist ein verdächtiges Kompressionsverhältnis auf."))
            for member in members:
                archive.extract(member, destination)

    def _cleanup_extracted(self, root: Path) -> None:
        for path in sorted(root.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if path.name in IGNORED_NAMES or any(part in IGNORED_PARTS for part in path.parts):
                self._remove_path(path, missing_ok=True)

    # ---------- Helpers ----------
    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return {}

    @staticmethod
    def _pretty_name(value: str) -> str:
        return value.replace("-", " ").replace("_", " ").strip().title()

    @staticmethod
    def _slug(value: str) -> str:
        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9._-]+", "_", value)
        value = re.sub(r"_+", "_", value).strip("._-")
        return value or "extension"

    @staticmethod
    def _modified_iso(path: Path) -> str:
        try:
            return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
        except OSError:
            return ""

    @staticmethod
    def _path_size(path: Path) -> int:
        try:
            if path.is_file():
                return path.stat().st_size
            return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
        except OSError:
            return 0

    @staticmethod
    def _remove_path(path: Path, missing_ok: bool = False) -> None:
        if not path.exists() and not path.is_symlink():
            if missing_ok:
                return
            raise ManagerError(tr("Pfad existiert nicht: {path}", path=path))
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=missing_ok)

    @staticmethod
    def _iter_payload_files(root: Path) -> Iterable[Path]:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.name in IGNORED_NAMES or any(part in IGNORED_PARTS for part in path.parts):
                continue
            yield path

    @staticmethod
    def _iter_empty_dirs(root: Path) -> Iterable[Path]:
        for path in root.rglob("*"):
            if path.is_dir() and not any(path.iterdir()):
                yield path

    @staticmethod
    def _copy_ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set()
        for name in names:
            if name in IGNORED_NAMES or name in IGNORED_PARTS:
                ignored.add(name)
        return ignored

    @staticmethod
    def _tree_hash(path: Path) -> str:
        digest = hashlib.sha256()
        if path.is_file():
            digest.update(path.name.encode())
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            return digest.hexdigest()
        for file in sorted(p for p in path.rglob("*") if p.is_file()):
            if file.name in IGNORED_NAMES or any(part in IGNORED_PARTS for part in file.parts):
                continue
            digest.update(file.relative_to(path).as_posix().encode())
            with file.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _single_content_root(root: Path) -> Path:
        entries = [p for p in root.iterdir() if p.name not in IGNORED_NAMES]
        if len(entries) == 1 and entries[0].is_dir():
            return entries[0]
        return root
