"""Refresh custom integration discovery without importing or unloading target code."""

import asyncio
import logging
import re
import sys
from typing import Any
from uuid import uuid4

import probatio

from homeassistant import loader
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import translation

DOMAIN = "hacs_manager_bridge"
VERSION = "1.0.0"
_RUN_ID = uuid4().hex
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Enable the commands for the lifetime of the single config entry."""
    hass.data[DOMAIN] = asyncio.Lock()
    websocket_api.async_register_command(hass, _status)
    websocket_api.async_register_command(hass, _refresh)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Disable both commands, including queued refresh requests."""
    lock = hass.data.pop(DOMAIN)
    async with lock:
        pass  # Finish any scan already in progress before unloading.


def _valid_domain(value: Any) -> str:
    """Reject paths, module names and malformed domains before scanning."""
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9_]{1,255}", value):
        raise probatio.Invalid("Invalid integration domain")
    return value


@websocket_api.websocket_command({probatio.Required("type"): f"{DOMAIN}/status"})
@websocket_api.require_admin
@callback
def _status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Report the version loaded in Core, independent of the files on disk."""
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "disabled", "Bridge is disabled")
        return
    connection.send_result(msg["id"], {"version": VERSION, "run_id": _RUN_ID})


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/refresh",
        probatio.Required("domain"): _valid_domain,
        probatio.Required("operation"): probatio.In(("install", "delete")),
        probatio.Required("version"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _refresh(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Never claim readiness unless Core confirmed discovery for this domain."""
    lock = hass.data.get(DOMAIN)
    if lock is None:
        connection.send_error(msg["id"], "disabled", "Bridge is disabled")
        return

    domain = msg["domain"]
    async with lock:
        if hass.data.get(DOMAIN) is not lock:
            connection.send_error(msg["id"], "disabled", "Bridge is disabled")
            return
        try:
            reason = await _scan(hass, domain, msg["operation"], msg["version"])
        except Exception:
            _LOGGER.exception("Could not check discovery for %s", domain)
            reason = "error"
        connection.send_result(
            msg["id"],
            {
                "domain": domain,
                "reason": reason,
                "restart_required": reason not in ("ready", "removed"),
            },
        )


async def _scan(hass: HomeAssistant, domain: str, operation: str, version: str) -> str:
    """Mirror Marketplace discovery and require matching, usable UI metadata."""
    if (
        domain == DOMAIN
        or hass.config.safe_mode
        or hass.config.recovery_mode
        or not hasattr(loader, "async_clear_custom_components_cache")
        or not hasattr(translation, "async_invalidate_translations")
    ):
        return "unsupported"

    # The bridge is itself a custom component, so Core already mounted this folder.
    previous = None
    if operation == "delete":
        previous = (await loader.async_get_custom_components(hass)).get(domain)
    loader.async_clear_custom_components_cache(hass)
    try:
        translation.async_invalidate_translations(hass, {domain})
        found = await loader.async_get_custom_components(hass)
    finally:
        translation.async_invalidate_translations(hass, {domain})

    # Check after the scan, including domains resolved while it was running.
    try:
        loader.async_get_loaded_integration(hass, domain)
    except loader.IntegrationNotLoaded:
        pass
    else:
        return "loaded"
    if f"custom_components.{domain}" in sys.modules or domain in hass.config.components:
        return "loaded"
    if hass.config_entries.async_entries(domain):
        return "configured"

    integration = found.get(domain)
    if operation == "delete":
        if integration is not None or previous is None:
            return "unsupported"
        integration = previous
    if integration is None or integration.pkg_path != f"custom_components.{domain}":
        return "missing"
    manifest = integration.manifest
    if manifest.get("is_built_in") or manifest.get("overwrites_built_in", True):
        return "builtin"
    if version and manifest.get("version") != version:
        return "version_mismatch"
    if manifest.get("config_flow") is not True:
        return "yaml"
    if operation == "delete":
        return "removed"
    if not integration.platforms_exists(("config_flow",)):
        return "missing"
    return "ready"
