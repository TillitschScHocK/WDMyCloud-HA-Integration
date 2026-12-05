"""The WD MyCloud EX2 Ultra integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, CONF_HOST, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, SENSORS
from .snmp_helper import (
    CannotConnect,
    InvalidAuth,
    SnmpLibraryMissing,
    WDNasClient,
    sanitize_host,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

type WDConfigEntry = ConfigEntry[DataUpdateCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: WDConfigEntry) -> bool:
    """Set up WD EX2 Ultra from a config entry."""
    # Entries created before 1.2 have no unique_id: adopt the host so the
    # config flow can detect duplicates.
    if entry.unique_id is None:
        host = sanitize_host(entry.data[CONF_HOST])
        if not any(e.unique_id == host for e in hass.config_entries.async_entries(DOMAIN)):
            hass.config_entries.async_update_entry(entry, unique_id=host)

    scan_interval = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )

    try:
        # Creating the SnmpEngine reads MIB files from disk: keep it off the loop.
        client = await hass.async_add_executor_job(WDNasClient, dict(entry.data))
    except SnmpLibraryMissing as err:
        raise ConfigEntryNotReady(f"pysnmp not available: {err}") from err
    entry.async_on_unload(client.close)

    async def _async_update_data() -> dict:
        try:
            return await client.async_update(SENSORS)
        except (CannotConnect, InvalidAuth) as err:
            raise UpdateFailed(f"SNMP update failed: {err}") from err
        except Exception as err:
            _LOGGER.exception("Unexpected error during SNMP update")
            raise UpdateFailed(f"Unexpected SNMP error: {err}") from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        config_entry=entry,
        name=DOMAIN,
        update_method=_async_update_data,
        update_interval=timedelta(seconds=scan_interval),
    )

    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: WDConfigEntry) -> None:
    """Reload entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: WDConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
