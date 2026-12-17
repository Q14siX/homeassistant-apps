"""Single, user-confirmed setup of the optional HACS Manager Bridge."""

from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from . import DOMAIN


class BridgeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Home Assistant enforces single_config_entry from the manifest."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Require confirmation before enabling the admin commands."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=probatio.Schema({}))
        return self.async_create_entry(title="HACS Manager Bridge", data={})
