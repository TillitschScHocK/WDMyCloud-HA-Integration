"""Sensor platform for WD MyCloud EX2 Ultra integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfInformation, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WDConfigEntry
from .const import SENSORS
from .entity import WDEntity

_LOGGER = logging.getLogger(__name__)

_DC_MAP = {
    "temperature": SensorDeviceClass.TEMPERATURE,
    "data_size":   SensorDeviceClass.DATA_SIZE,
    "data_rate":   SensorDeviceClass.DATA_RATE,
    "duration":    SensorDeviceClass.DURATION,
    "timestamp":   SensorDeviceClass.TIMESTAMP,
}
_SC_MAP = {
    "measurement":      SensorStateClass.MEASUREMENT,
    "total_increasing": SensorStateClass.TOTAL_INCREASING,
}
_EC_MAP = {"diagnostic": EntityCategory.DIAGNOSTIC}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WDConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up WD EX2 Ultra sensors from config entry."""
    coordinator = entry.runtime_data

    async_add_entities(WDEx2UltraSensor(coordinator, entry, s) for s in SENSORS)

    added_disks: set[str] = set()

    @callback
    def _add_dynamic() -> None:
        if coordinator.data is None:
            return
        new: list[SensorEntity] = []
        for disk in coordinator.data.get("_disks", []):
            idx = disk["index"]
            if idx in added_disks:
                continue
            added_disks.add(idx)
            model = disk.get("model", "")
            label = f"Disk {idx}" + (f" ({model})" if model else "")
            new += [
                WDEx2UltraDiskSensor(
                    coordinator, entry, idx, "temperature",
                    name=f"{label} Temperature",
                    unit=UnitOfTemperature.CELSIUS,
                    icon="mdi:thermometer",
                    device_class=SensorDeviceClass.TEMPERATURE,
                    state_class=SensorStateClass.MEASUREMENT,
                ),
                WDEx2UltraDiskCapacitySensor(coordinator, entry, idx, name=f"{label} Capacity"),
                WDEx2UltraDiskSensor(
                    coordinator, entry, idx, "model",
                    name=f"Disk {idx} Model", icon="mdi:information-outline",
                    entity_category=EntityCategory.DIAGNOSTIC,
                ),
                WDEx2UltraDiskSensor(
                    coordinator, entry, idx, "vendor",
                    name=f"Disk {idx} Vendor", icon="mdi:information-outline",
                    entity_category=EntityCategory.DIAGNOSTIC,
                ),
            ]
            # Only some firmware versions implement the disk status column.
            if disk.get("status") is not None:
                new.append(WDEx2UltraDiskSensor(
                    coordinator, entry, idx, "status",
                    name=f"{label} Health", icon="mdi:shield-check",
                ))
        if new:
            async_add_entities(new)

    _add_dynamic()
    entry.async_on_unload(coordinator.async_add_listener(_add_dynamic))


# ---------------------------------------------------------------------------
# Sensor classes
# ---------------------------------------------------------------------------

class WDEx2UltraSensor(WDEntity, SensorEntity):
    """Static scalar sensor backed by a single OID (or computed)."""

    def __init__(self, coordinator, entry: WDConfigEntry, sensor_def: dict) -> None:
        super().__init__(coordinator, entry)
        self._def = sensor_def
        self._attr_unique_id = f"{entry.entry_id}_{sensor_def['key']}"
        self._attr_name = sensor_def["name"]
        self._attr_native_unit_of_measurement = sensor_def.get("unit")
        self._attr_icon = sensor_def.get("icon")
        self._attr_device_class = _DC_MAP.get(sensor_def.get("device_class"))
        self._attr_state_class = _SC_MAP.get(sensor_def.get("state_class"))
        self._attr_entity_category = _EC_MAP.get(sensor_def.get("entity_category"))
        self._attr_entity_registry_enabled_default = sensor_def.get("enabled_default", True)
        if "precision" in sensor_def:
            self._attr_suggested_display_precision = sensor_def["precision"]

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._def["key"])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attr_oids = self._def.get("attr_oids")
        if not attr_oids or self.coordinator.data is None:
            return None
        raw = self.coordinator.data.get("_raw", {})
        return {name: raw.get(oid) for name, oid in attr_oids.items()}


class WDEx2UltraDiskSensor(WDEntity, SensorEntity):
    """Dynamic sensor for one metric of one physical disk."""

    def __init__(self, coordinator, entry, disk_index, metric, name, unit=None,
                 icon=None, device_class=None, state_class=None,
                 entity_category=None) -> None:
        super().__init__(coordinator, entry)
        self._idx = disk_index
        self._metric = metric
        self._attr_unique_id = f"{entry.entry_id}_disk_{disk_index}_{metric}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_device_class = device_class
        self._attr_state_class = state_class
        self._attr_entity_category = entity_category

    def _disk(self) -> dict | None:
        if self.coordinator.data is None:
            return None
        for d in self.coordinator.data.get("_disks", []):
            if d["index"] == self._idx:
                return d
        return None

    @property
    def native_value(self) -> Any:
        disk = self._disk()
        return disk.get(self._metric) if disk else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._metric != "temperature" or not (disk := self._disk()):
            return None
        return {"vendor": disk.get("vendor"), "model": disk.get("model"), "serial": disk.get("serial")}


class WDEx2UltraDiskCapacitySensor(WDEx2UltraDiskSensor):
    """Disk capacity sensor: raw value in GB, displayed in TB."""

    def __init__(self, coordinator, entry, disk_index, name) -> None:
        super().__init__(
            coordinator, entry, disk_index, "capacity", name,
            unit=UnitOfInformation.TERABYTES, icon="mdi:harddisk",
            device_class=SensorDeviceClass.DATA_SIZE,
            state_class=SensorStateClass.MEASUREMENT,
        )
        self._attr_suggested_display_precision = 2

    @property
    def native_value(self) -> float | None:
        disk = self._disk()
        gb = disk.get("capacity_gb") if disk else None
        return round(gb / 1000, 2) if gb is not None else None
