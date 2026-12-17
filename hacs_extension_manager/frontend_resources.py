"""Lovelace resource lifecycle for locally installed dashboard cards.

Uses supported WebSocket APIs, never writes Home Assistant .storage or YAML.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import parse_qs, urlsplit

from i18n import tr


class DashboardResourceError(RuntimeError):
    """The card resource cannot be installed or removed safely."""


def _hacs_metadata(directory: Path) -> dict[str, Any]:
    path = directory / "hacs.json"
    if not path.is_file():
        return {}
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise DashboardResourceError(tr("Ungültige hacs.json im Dashboard-Paket.")) from exc
    if not isinstance(result, dict):
        raise DashboardResourceError(tr("hacs.json muss ein JSON-Objekt enthalten."))
    return result


def entry_file(destination: Path) -> Path:
    """Select a single JS/MJS/CSS entrypoint, honoring hacs.json and dist."""
    supported = {".js", ".mjs", ".css"}
    if destination.is_file():
        if destination.suffix.lower() not in supported:
            raise DashboardResourceError(tr("Die Erweiterung ist kein JavaScript/CSS-Modul."))
        return destination
    meta = _hacs_metadata(destination)
    filename = meta.get("filename")
    if filename is not None:
        if not isinstance(filename, str) or not filename.strip():
            raise DashboardResourceError(tr("Ungültiger 'filename' in hacs.json."))
        path = PurePosixPath(filename.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts or path.suffix.lower() not in supported:
            raise DashboardResourceError(tr("Unsicherer Ressourcen-Dateiname in hacs.json."))
        relative = Path(*path.parts)
        bases = (destination, destination / "dist")
        if meta.get("content_in_root") is False:
            bases = tuple(reversed(bases))
        for base in bases:
            entry = base / relative
            if entry.is_file() and entry.resolve().is_relative_to(destination.resolve()):
                return entry
        raise DashboardResourceError(
            tr("Die in hacs.json definierte Ressource '{filename}' fehlt im Paket.", filename=filename)
        )
    candidates = sorted(
        p for base in (destination, destination / "dist") if base.is_dir()
        for p in base.iterdir() if p.is_file() and p.suffix.lower() in supported
    )
    preferred = [p for p in candidates if p.stem == destination.name]
    if len(preferred) == 1:
        return preferred[0]
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise DashboardResourceError(
            tr("Kein JavaScript/CSS in Hauptverzeichnis oder dist/ gefunden.")
        )
    raise DashboardResourceError(
        tr(
            "Mehrere mögliche Dashboard-Ressourcen gefunden. "
            "Bitte den Einstiegspunkt in hacs.json als 'filename' angeben."
        )
    )


def resource_spec(destination: Path, config_root: Path) -> tuple[str, str, str]:
    community = (config_root / "www" / "community").resolve()
    try:
        relative = destination.resolve().relative_to(community)
    except ValueError as exc:
        raise DashboardResourceError(tr("Erweiterung liegt nicht unter www/community.")) from exc
    if len(relative.parts) != 1:
        raise DashboardResourceError(tr("Erweiterung benötigt einen eigenen Unterordner."))
    entry = entry_file(destination)
    try:
        relative_entry = entry.resolve().relative_to((config_root / "www").resolve())
    except ValueError as exc:
        raise DashboardResourceError(tr("Ressourcendatei liegt außerhalb von www.")) from exc
    resource_type = "css" if entry.suffix.lower() == ".css" else "module"
    cache_key = hashlib.sha256(entry.read_bytes()).hexdigest()[:14]
    return f"/local/{relative_entry.as_posix()}?v={cache_key}&managed_by=hacs_extension_manager", resource_type, relative.parts[0]


def _resources(client: Any) -> list[dict[str, Any]]:
    result = client.list_dashboard_resources()
    if isinstance(result, dict):
        result = result.get("resources")
    if not isinstance(result, list):
        raise DashboardResourceError(tr("Ungültige Dashboard-Ressourcenliste von Home Assistant."))
    return [item for item in result if isinstance(item, dict)]


def _id(item: dict[str, Any]) -> str:
    value = item.get("id")
    if not isinstance(value, (str, int)) or not str(value).strip():
        raise DashboardResourceError(tr("Dashboard-Ressource ohne gültige ID."))
    return str(value)


def _type(item: dict[str, Any]) -> str:
    return str(item.get("res_type") or item.get("type") or "module")


def _owned(url: str) -> bool:
    return parse_qs(urlsplit(url).query).get("managed_by") == ["hacs_extension_manager"]


def _match(item: dict[str, Any], folder: str, filename: str) -> bool:
    url = item.get("url")
    if not isinstance(url, str):
        return False
    path = urlsplit(url).path
    return PurePosixPath(path).name == filename and (
        path.startswith(f"/local/community/{folder}/")
        or path.startswith(f"/hacsfiles/{folder}/")
    )


def _check_mode(client: Any) -> None:
    try:
        info = client.get_lovelace_info()
    except Exception as exc:
        # Legacy Home Assistant can lack lovelace/info; let the write API decide.
        if any(marker in str(exc).lower() for marker in ("unknown_command", "unknown command")):
            return
        raise DashboardResourceError(
            tr("Lovelace konnte nicht abgefragt werden: {exc}", exc=exc)
        ) from exc
    if isinstance(info, dict) and info.get("resource_mode") == "yaml":
        raise DashboardResourceError(
            tr(
                "Dashboard-Ressourcen werden durch YAML verwaltet "
                "(lovelace: resource_mode: yaml). Die API darf sie nicht verändern."
            )
        )


def register_dashboard_resource(
    client: Any, destination: Path, config_root: Path, *, repair: bool = False
) -> dict[str, str]:
    """Create/update once; never take control of HACS-managed resources."""
    _check_mode(client)
    url, resource_type, folder = resource_spec(destination, config_root)
    filename = PurePosixPath(urlsplit(url).path).name
    matches = [r for r in _resources(client) if _match(r, folder, filename)]
    if len(matches) > 1:
        raise DashboardResourceError(
            tr("Mehrere Ressourcen für '{filename}' vorhanden. Bitte Duplikate bereinigen.", filename=filename)
        )
    previous_url = previous_type = ""
    resource_id = None
    if matches:
        old = matches[0]
        previous_url = str(old.get("url") or "")
        previous_type = _type(old)
        if not _owned(previous_url):
            # Also protects the new built-in Marketplace's /local/community URLs.
            return {"status": "externally_managed", "url": previous_url}
        if repair:
            return {"status": "already_registered", "url": previous_url}
        if previous_url == url and previous_type == resource_type:
            return {"status": "already_registered", "url": url}
        resource_id = _id(old)
        status = "updated"
        try:
            client.update_dashboard_resource(resource_id, url, resource_type)
        except Exception as exc:
            raise DashboardResourceError(
                tr("Home Assistant konnte die Ressource nicht aktualisieren: {exc}", exc=exc)
            ) from exc
    else:
        status = "created"
        try:
            result = client.create_dashboard_resource(url, resource_type)
            if isinstance(result, dict) and result.get("id") is not None:
                resource_id = str(result["id"])
        except Exception as exc:
            raise DashboardResourceError(
                tr(
                    "Home Assistant konnte die Ressource nicht anlegen "
                    "(möglicherweise YAML-Modus oder nicht unterstützte API): {exc}", exc=exc
                )
            ) from exc
    try:
        current = [r for r in _resources(client) if r.get("url") == url]
        if len(current) != 1 or _type(current[0]) != resource_type:
            raise DashboardResourceError(tr("Home Assistant hat die neue Ressource nicht bestätigt."))
    except Exception as exc:
        try:
            if status == "updated":
                client.update_dashboard_resource(resource_id, previous_url, previous_type)
            elif status == "created":
                if not resource_id:
                    current = [r for r in _resources(client) if r.get("url") == url]
                    if len(current) == 1:
                        resource_id = _id(current[0])
                if resource_id:
                    client.delete_dashboard_resource(resource_id)
        except Exception:
            raise DashboardResourceError(
                tr(
                    "Registrierung und Rücknahme konnten nicht bestätigt werden. "
                    "Bitte die Dashboard-Ressourcen überprüfen."
                )
            ) from exc
        raise
    return {"status": status, "url": url}


def unregister_dashboard_resources(
    client: Any, destination: Path, config_root: Path
) -> list[dict[str, str]]:
    """Remove only entries within this local directory, not /hacsfiles URLs."""
    community = (config_root / "www" / "community").resolve()
    try:
        relative = destination.resolve().relative_to(community)
    except ValueError as exc:
        raise DashboardResourceError(tr("Ungültiges Frontend-Erweiterungsziel.")) from exc
    if len(relative.parts) != 1:
        raise DashboardResourceError(tr("Nur vollständige Dashboard-Plugins können gelöscht werden."))
    prefix = f"/local/community/{relative.parts[0]}/"
    records = [
        {"id": _id(item), "url": str(item["url"]), "type": _type(item)}
        for item in _resources(client)
        if isinstance(item.get("url"), str)
        and urlsplit(item["url"]).path.startswith(prefix)
        and _owned(item["url"])
    ]
    completed = []
    try:
        for record in records:
            client.delete_dashboard_resource(record["id"])
            completed.append(record)
    except Exception as exc:
        for record in completed:
            try:
                client.create_dashboard_resource(record["url"], record["type"])
            except Exception:
                pass
        raise DashboardResourceError(
            tr("Die Ressource konnte nicht entfernt werden; Dateien bleiben erhalten: {exc}", exc=exc)
        ) from exc
    return records
