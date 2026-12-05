"""Diagnostics support for WD MyCloud EX2 Ultra."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import WDConfigEntry
from .const import CONF_AUTH_PASSWORD, CONF_COMMUNITY, CONF_PRIV_PASSWORD, CONF_USERNAME

TO_REDACT = {
    CONF_COMMUNITY, CONF_USERNAME, CONF_AUTH_PASSWORD, CONF_PRIV_PASSWORD,
    "serial", "_mac", "_hostname",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: WDConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    data = dict(entry.runtime_data.data or {})
    data.pop("_raw", None)
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "data": async_redact_data(data, TO_REDACT),
    }
