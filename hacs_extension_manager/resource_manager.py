"""Compatible ZIP extension manager with Lovelace resource registration."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from frontend_resources import (
    DashboardResourceError,
    entry_file,
    register_dashboard_resource,
    unregister_dashboard_resources,
)
from i18n import tr
from manager import ExtensionManager as BaseExtensionManager, InstallCandidate, ManagerError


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

    def _validate_staged(self, candidate: InstallCandidate, staging: Path) -> None:
        super()._validate_staged(candidate, staging)
        if candidate.category == "plugin":
            try:
                new_entry = entry_file(staging)
                installed = self.config_root / candidate.destination_relative
                if installed.exists() and entry_file(installed).name != new_entry.name:
                    raise ManagerError(tr("Der Name der Dashboard-Ressource stimmt nicht überein."))
            except DashboardResourceError as exc:
                raise ManagerError(str(exc)) from exc

    def _register_install(
        self, candidate: InstallCandidate, destination: Path
    ) -> dict[str, str] | None:
        if candidate.category != "plugin":
            return None
        try:
            return register_dashboard_resource(self.ha_client, destination, self.config_root)
        except DashboardResourceError as exc:
            raise ManagerError(tr("Installation abgebrochen: {exc}", exc=exc)) from exc

    def delete_extension(self, extension):
        if extension.category != "plugin" or extension.source in {"hacs", "marketplace"}:
            return super().delete_extension(extension)
        with self._lock:
            try:
                removed = unregister_dashboard_resources(
                    self.ha_client, Path(extension.path), self.config_root
                )
            except DashboardResourceError as exc:
                raise ManagerError(tr("Löschen abgebrochen: {exc}", exc=exc)) from exc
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
                if extension.category != "plugin" or extension.source in {"hacs", "marketplace"}:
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
