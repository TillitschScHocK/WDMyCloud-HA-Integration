"""Binary sensor platform for WD MyCloud EX2 Ultra."""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WDConfigEntry
from .const import SERVICES
from .entity import WDEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WDConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [
        WDFanBinarySensor(coordinator, entry),
        WDLanBinarySensor(coordinator, entry),
    ]
    entities += [WDServiceBinarySensor(coordinator, entry, key) for key in SERVICES]
    async_add_entities(entities)


class WDFanBinarySensor(WDEntity, BinarySensorEntity):
    """Fan running (the EX2 Ultra stops its fan when cool)."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_name = "Fan"
    _attr_icon = "mdi:fan"

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_fan_running"

    @property
    def is_on(self) -> bool | None:
        status = (self.coordinator.data or {}).get("fan_status")
        return None if status is None else status == "Running"


class WDLanBinarySensor(WDEntity, BinarySensorEntity):
    """LAN link up/down."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_name = "LAN Link"

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_lan_link"

    @property
    def is_on(self) -> bool | None:
        status = (self.coordinator.data or {}).get("network_status")
        return None if status is None else status == "up"


class WDServiceBinarySensor(WDEntity, BinarySensorEntity):
    """A NAS service, detected from the running process list."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator, entry, key: str) -> None:
        super().__init__(coordinator, entry)
        svc = SERVICES[key]
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_service_{key}"
        self._attr_name = svc["name"]
        self._attr_icon = "mdi:server-network"
        self._attr_entity_registry_enabled_default = svc["default"]

    @property
    def is_on(self) -> bool | None:
        services = (self.coordinator.data or {}).get("_services")
        if not services:
            return None
        return services.get(self._key)
