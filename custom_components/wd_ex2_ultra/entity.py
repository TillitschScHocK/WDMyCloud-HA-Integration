"""Shared entity base for WD MyCloud EX2 Ultra."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import CONF_HOST, DOMAIN


def _mac(raw: str | None) -> str | None:
    """pysnmp renders the 6-byte ifPhysAddress as '0x0000c03cb61c'."""
    if not raw:
        return None
    hexstr = raw[2:] if raw.startswith("0x") else raw.encode("latin-1").hex()
    if len(hexstr) != 12:
        return None
    return ":".join(hexstr[i:i + 2] for i in range(0, 12, 2))


def device_info(entry: ConfigEntry, data: dict | None) -> DeviceInfo:
    data = data or {}
    kwargs: dict = {
        "identifiers": {(DOMAIN, entry.entry_id)},
        "name": f"WD MyCloud EX2 Ultra ({entry.data[CONF_HOST]})",
        "manufacturer": "Western Digital",
        "model": "MyCloud EX2 Ultra",
        "configuration_url": f"http://{entry.data[CONF_HOST]}",
    }
    if fw := data.get("firmware_version"):
        kwargs["sw_version"] = fw.split(" ")[0]
    if mac := _mac(data.get("_mac")):
        kwargs["connections"] = {(CONNECTION_NETWORK_MAC, mac)}
    return DeviceInfo(**kwargs)


class WDEntity(CoordinatorEntity[DataUpdateCoordinator]):
    """Base entity bound to the NAS device."""

    def __init__(self, coordinator: DataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = device_info(entry, coordinator.data)
