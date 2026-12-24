"""Sensoren des Pelletofens."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, OP_MODE_MAP
from .coordinator import PelletofenCoordinator


@dataclass(frozen=True, kw_only=True)
class PelletofenSensorDescription(SensorEntityDescription):
    """Beschreibt einen Sensor samt Funktion, die den Wert aus den Rohdaten holt."""

    value_fn: Callable[[dict], Any]


def _op_mode_text(data: dict) -> str | None:
    raw = data.get("op_mode")
    try:
        op = int(raw)
    except (TypeError, ValueError):
        return None
    return OP_MODE_MAP.get(op, f"Unbekannt (Code {op})")


SENSORS: tuple[PelletofenSensorDescription, ...] = (
    PelletofenSensorDescription(
        key="room_temp",
        translation_key="raumtemperatur",
        name="Raumtemperatur",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda d: d.get("room_temp"),
    ),
    PelletofenSensorDescription(
        key="room_temp_set",
        translation_key="solltemperatur",
        name="Solltemperatur",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda d: d.get("room_temp_set"),
    ),
    PelletofenSensorDescription(
        key="power_level",
        translation_key="leistungsstufe",
        name="Leistungsstufe",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire",
        value_fn=lambda d: d.get("power_level"),
    ),
    PelletofenSensorDescription(
        key="fan_speed",
        translation_key="luefter",
        name="Lüfter",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan",
        value_fn=lambda d: d.get("fan_speed"),
    ),
    PelletofenSensorDescription(
        key="op_mode",
        translation_key="betriebscode",
        name="Betriebscode",
        icon="mdi:state-machine",
        value_fn=lambda d: d.get("op_mode"),
    ),
    PelletofenSensorDescription(
        key="events",
        translation_key="meldecode",
        name="Meldecode",
        icon="mdi:alert-circle-outline",
        value_fn=lambda d: d.get("events"),
    ),
    PelletofenSensorDescription(
        key="zustand",
        translation_key="zustand",
        name="Zustand",
        icon="mdi:fireplace",
        value_fn=_op_mode_text,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PelletofenCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(PelletofenSensor(coordinator, desc) for desc in SENSORS)


class PelletofenSensor(CoordinatorEntity[PelletofenCoordinator], SensorEntity):
    """Ein einzelner Ofen-Sensor."""

    _attr_has_entity_name = True
    entity_description: PelletofenSensorDescription

    def __init__(
        self, coordinator: PelletofenCoordinator, description: PelletofenSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.serial}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial)},
            name="Pelletofen",
            manufacturer="Smart Electronics",
            model="Vittoria",
            serial_number=coordinator.serial,
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)
