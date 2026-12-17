"""Integration test using Home Assistant Core 2026.12.2 in a temporary config.

Run with Python 3.14 and the homeassistant package. No live HA or ports needed.
"""

import asyncio
from importlib.util import find_spec
import json
import logging
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

DOMAIN = "hacs_manager_bridge"
BRIDGE = Path(__file__).resolve().parents[1] / "companion" / DOMAIN


@unittest.skipUnless(find_spec("homeassistant"), "requires Home Assistant Core")
class TestBridge(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from homeassistant import bootstrap, loader
        from homeassistant.components.websocket_api import ActiveConnection
        from homeassistant.config_entries import ConfigEntries
        from homeassistant.core import HomeAssistant

        self.loader = loader
        config = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(config) / "custom_components"
        # Reproduce the first release, whose loader entry has no brand directory.
        shutil.copytree(BRIDGE, self.root / DOMAIN, ignore=shutil.ignore_patterns("brand"))
        hass = self.hass = HomeAssistant(config)
        self.addAsyncCleanup(hass.async_stop, force=True)
        loader.async_setup(hass)
        hass.config_entries = ConfigEntries(hass, {})
        await bootstrap.async_load_base_functionality(hass)
        # Dispatch real WebSocket messages in memory without an HTTP listener.
        hass.config.components.add("websocket_api")
        self.assertIn(DOMAIN, await loader.async_get_config_flows(hass))
        flow = hass.config_entries.flow
        initial = await flow.async_init(DOMAIN, context={"source": "user"})
        self.assertEqual(initial["type"], "form")
        result = await flow.async_configure(initial["flow_id"], {})
        self.entry = result["result"]
        self.assertIn(self.entry, hass.config_entries.async_loaded_entries(DOMAIN))
        self.user = SimpleNamespace(is_admin=True, name="Test")
        self.responses = asyncio.Queue()
        self.ws = ActiveConnection(
            logging.getLogger(__name__),
            hass,
            self.responses.put_nowait,
            self.user,
            None,
            None,
        )

    async def request(self, command, **fields):
        self.ws.async_handle(
            {"id": self.ws.last_id + 1, "type": f"{DOMAIN}/{command}", **fields}
        )
        data = await asyncio.wait_for(self.responses.get(), 5)
        return data if isinstance(data, dict) else json.loads(data)

    async def check(self, domain, reason, operation="install", version="1.0.0"):
        response = await self.request(
            "refresh", domain=domain, operation=operation, version=version
        )
        self.assertTrue(response["success"], response)
        self.assertEqual(
            response["result"],
            {
                "domain": domain,
                "reason": reason,
                "restart_required": reason not in ("ready", "removed"),
            },
        )

    def install(self, domain, version="1.0.0", ui=True):
        target = self.root / domain
        target.mkdir(exist_ok=True)
        (target / "__init__.py").write_text(
            f"VERSION = {version!r}\nasync def async_setup_entry(hass, entry): pass\n"
        )
        manifest = {
            "domain": domain,
            "name": domain,
            "version": version,
            "config_flow": ui,
        }
        (target / "manifest.json").write_text(json.dumps(manifest))
        if ui:
            (target / "config_flow.py").write_text(
                "from homeassistant.config_entries import ConfigFlow\n"
                f"class Flow(ConfigFlow, domain={domain!r}):\n"
                "    async def async_step_user(self, user_input=None):\n"
                "        return self.async_create_entry(title='Test', data={})\n"
            )

    async def check_icon_migration(self):
        from unittest.mock import Mock

        from homeassistant.components.brands import BrandsIntegrationView
        from homeassistant.components.brands.const import ALLOWED_IMAGES

        from activation import add_missing_bridge_icon, refresh_bridge_icon

        view = BrandsIntegrationView(self.hass)
        self.assertIsNone(await view._serve_from_custom_integration(DOMAIN, "icon.png"))
        config = self.root.parent
        self.assertTrue(await asyncio.to_thread(add_missing_bridge_icon, config))
        self.assertFalse(await asyncio.to_thread(add_missing_bridge_icon, config))
        loop = asyncio.get_running_loop()

        def dispatch(message):
            fields = message.copy()
            name, command = fields.pop("type").split("/")
            self.assertEqual(name, DOMAIN)
            future = asyncio.run_coroutine_threadsafe(self.request(command, **fields), loop)
            reply = future.result(timeout=10)
            self.assertTrue(reply["success"], reply)
            return reply["result"]

        client = Mock()
        client.websocket_command.side_effect = dispatch
        await asyncio.to_thread(refresh_bridge_icon, client)
        expected = (BRIDGE / "brand" / "icon.png").read_bytes()
        self.assertTrue(expected.startswith(b"\x89PNG\r\n\x1a\n"))
        for image in ALLOWED_IMAGES:
            response = await view._serve_from_custom_integration(DOMAIN, image)
            self.assertIsNotNone(response, image)
            self.assertEqual(response.body, expected)
        self.assertFalse((self.root / f"{DOMAIN}_brand").exists())

    async def test_bridge_lifecycle(self):
        """One continuous Core run distinguishes discovery from code replacement."""
        entries = self.hass.config_entries
        status = (await self.request("status"))["result"]
        manifest = json.loads((BRIDGE / "manifest.json").read_text())
        self.assertEqual(status["version"], manifest["version"])
        self.assertRegex(status["run_id"], "^[0-9a-f]{32}$")
        await self.check_icon_migration()
        duplicate = await entries.flow.async_init(DOMAIN, context={"source": "user"})
        self.assertEqual(duplicate["type"], "abort")

        fields = {"domain": "bridge_example", "operation": "install", "version": ""}
        self.user.is_admin = False
        for command, args in (("status", {}), ("refresh", fields)):
            response = await self.request(command, **args)
            self.assertEqual(response["error"]["code"], "unauthorized")
        self.user.is_admin = True
        for invalid in (
            {"domain": "../x"},
            {"domain": 1},
            {"operation": "execute"},
            {"path": "/x"},
        ):
            response = await self.request("refresh", **(fields | invalid))
            self.assertEqual(response["error"]["code"], "invalid_format")

        domain = fields["domain"]
        self.assertNotIn(domain, await self.loader.async_get_config_flows(self.hass))
        self.install(domain)
        await self.check(domain, "ready")
        self.assertIn(domain, await self.loader.async_get_config_flows(self.hass))
        self.assertNotIn(f"custom_components.{domain}", sys.modules)
        self.install(domain, "2.0.0")
        await self.check(domain, "version_mismatch")
        await self.check(domain, "ready", version="2.0.0")
        entry = await entries.flow.async_init(domain, context={"source": "user"})
        self.assertIn(entry["result"], entries.async_loaded_entries(domain))
        self.install(domain, "3.0.0")
        await self.check(domain, "loaded", version="3.0.0")
        self.assertEqual(sys.modules[f"custom_components.{domain}"].VERSION, "2.0.0")

        self.install("bridge_unconfigured")
        await self.check("bridge_unconfigured", "ready")
        shutil.rmtree(self.root / "bridge_unconfigured")
        await self.check("bridge_unconfigured", "removed", operation="delete")
        flows = await self.loader.async_get_config_flows(self.hass)
        self.assertNotIn("bridge_unconfigured", flows)
        self.install("bridge_yaml", ui=False)
        await self.check("bridge_yaml", "yaml")
        self.install("uptime")
        await self.check("uptime", "builtin")
        await self.check("bridge_missing", "missing")
        self.hass.config.safe_mode = True
        await self.check("bridge_yaml", "unsupported")
        self.hass.config.safe_mode = False

        await entries.async_unload(self.entry.entry_id)
        for command, args in (("status", {}), ("refresh", fields)):
            response = await self.request(command, **args)
            self.assertEqual(response["error"]["code"], "disabled")
        await entries.async_setup(self.entry.entry_id)
        self.assertEqual((await self.request("status"))["result"], status)
