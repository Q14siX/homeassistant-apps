"""Compatible ZIP extension manager with Lovelace resource registration."""
from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Any

from frontend_resources import (
    DashboardResourceError,
    entry_file,
    register_dashboard_resource,
    unregister_dashboard_resources,
)
from manager import APP_VERSION, CATEGORY_LABELS, ExtensionManager as BaseExtensionManager, ManagerError


class ExtensionManager(BaseExtensionManager):
    """Keep the original manager's features and extend the frontend lifecycle."""

    def _detect_candidate(self, root: Path, original_name: str, category_hint: str):
        candidate = super()._detect_candidate(root, original_name, category_hint)
        if candidate.category != "plugin" or candidate.archive_metadata:
            return candidate
        metadata = self._read_json(candidate.source_path / "hacs.json")
        declared = metadata.get("name")
        if isinstance(declared, str) and declared.strip():
            slug = self._slug(declared).replace("_", "-")
            candidate.name = declared.strip()
        else:
            stem = Path(original_name).stem
            stem = re.sub(r"(?:[-_.]v?)\d{4,}(?:[-_.]\d+)*$", "", stem, flags=re.I)
            stem = re.sub(r"(?:[-_.]v?)\d+(?:\.\d+){1,3}$", "", stem, flags=re.I)
            slug = self._slug(stem).replace("_", "-")
        candidate.destination_relative = f"www/community/{slug}"
        return candidate

    def install_zip(
        self,
        zip_path: Path,
        original_name: str,
        category_hint: str = "auto",
        overwrite: bool = False,
    ) -> dict[str, Any]:
        if zip_path.stat().st_size > self.max_upload_bytes:
            raise ManagerError("Die ZIP-Datei überschreitet die konfigurierte Maximalgröße.")
        with self._lock, tempfile.TemporaryDirectory(prefix="hacs-ext-") as temp_name:
            temp_root = Path(temp_name)
            extract_root = temp_root / "extracted"
            extract_root.mkdir()
            self._safe_extract(zip_path, extract_root)
            self._cleanup_extracted(extract_root)
            candidate = self._detect_candidate(extract_root, original_name, category_hint)
            destination = self._path_from_relative(candidate.destination_relative)

            previous_backup: Path | None = None
            if destination.exists():
                if not overwrite:
                    raise ManagerError(
                        f"Das Ziel '{candidate.destination_relative}' existiert bereits. "
                        "Aktivieren Sie 'Vorhandene Erweiterung ersetzen'."
                    )
                existing = self._extension_for_destination(candidate, destination)
                previous_backup = self.create_archive(existing, self.safety_root)

            staging = destination.parent / f".{destination.name}.installing-{os.getpid()}"
            rollback = destination.parent / f".{destination.name}.rollback-{os.getpid()}"
            self._remove_path(staging, missing_ok=True)
            self._remove_path(rollback, missing_ok=True)
            destination.parent.mkdir(parents=True, exist_ok=True)
            resource = None
            committed = False
            try:
                self._copy_candidate(candidate, staging)
                self._validate_staged(candidate, staging)
                if candidate.category == "plugin":
                    # Validate the entrypoint before replacing any old version.
                    entry_file(staging)
                if destination.exists():
                    destination.rename(rollback)
                staging.rename(destination)
                committed = True
                if candidate.category == "plugin":
                    resource = register_dashboard_resource(
                        self.ha_client, destination, self.config_root
                    )
            except Exception as exc:
                self._remove_path(staging, missing_ok=True)
                if committed:
                    self._remove_path(destination, missing_ok=True)
                if rollback.exists():
                    rollback.rename(destination)
                if isinstance(exc, DashboardResourceError):
                    raise ManagerError(
                        "Installation abgebrochen, bisherige Dateien wiederhergestellt: " + str(exc)
                    ) from exc
                raise

            cleanup_warning = ""
            try:
                self._remove_path(rollback, missing_ok=True)
            except OSError as exc:
                cleanup_warning = f"Temporäre Sicherheitskopie konnte nicht bereinigt werden: {exc}"

            return {
                "installed": True,
                "category": candidate.category,
                "category_label": CATEGORY_LABELS.get(candidate.category, candidate.category),
                "name": candidate.name,
                "version": candidate.version,
                "destination": candidate.destination_relative,
                "replaced": bool(previous_backup),
                "safety_archive": str(previous_backup) if previous_backup else "",
                "resource_registration": resource,
                "warning": cleanup_warning,
                "hacs_tracking_note": (
                    "Lokal aus ZIP installiert. HACS/Marketplace führt das Paket nicht "
                    "als selbst heruntergeladene Erweiterung."
                ),
            }

    def delete_extension(self, extension):
        if extension.category != "plugin" or extension.source == "hacs":
            return super().delete_extension(extension)
        with self._lock:
            try:
                removed = unregister_dashboard_resources(
                    self.ha_client, Path(extension.path), self.config_root
                )
            except DashboardResourceError as exc:
                raise ManagerError("Löschen abgebrochen: " + str(exc)) from exc
            try:
                result = super().delete_extension(extension)
            except Exception:
                for record in removed:
                    try:
                        self.ha_client.create_dashboard_resource(
                            record["url"], record["type"]
                        )
                    except Exception:
                        pass
                raise
            result["resources_removed"] = len(removed)
            return result

    def repair_frontend_resources(self) -> dict[str, Any]:
        """Repair local ZIP cards without modifying HACS or Marketplace entries."""
        results = []
        with self._lock:
            for extension in self.scan():
                if extension.category != "plugin" or extension.source == "hacs":
                    continue
                path = Path(extension.path)
                if not path.is_dir() or not (path / "hacs.json").is_file():
                    continue
                try:
                    record = register_dashboard_resource(
                        self.ha_client, path, self.config_root, repair=True
                    )
                    results.append({
                        "name": extension.name,
                        "status": record["status"],
                        "url": record["url"],
                    })
                except Exception as exc:
                    results.append({
                        "name": extension.name,
                        "status": "error",
                        "message": str(exc),
                    })
        return {
            "checked": len(results),
            "registered": sum(1 for r in results if r["status"] == "created"),
            "updated": sum(1 for r in results if r["status"] == "updated"),
            "errors": sum(1 for r in results if r["status"] == "error"),
            "results": results,
        }
