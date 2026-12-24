"""Klima-Entitaet: Ofen als Thermostat (Start/Stopp + Solltemperatur)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MAX_TEMP, MIN_TEMP, OP_MODE_MAP, RUNNING_OP_MODES
from .coordinator import PelletofenCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PelletofenCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PelletofenClimate(coordinator)])


class PelletofenClimate(CoordinatorEntity[PelletofenCoordinator], ClimateEntity):
    """Steuert den Ofen ueber eine Thermostat-Karte."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_translation_key = "pelletofen"
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_min_temp = MIN_TEMP
    _attr_max_temp = MAX_TEMP
    _attr_target_temperature_step = 1
    _enable_turn_on_off_backwards_compatibility = False

    def __init__(self, coordinator: PelletofenCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.serial}_climate"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial)},
            name="Pelletofen",
            manufacturer="Smart Electronics",
            model="Vittoria",
            serial_number=coordinator.serial,
        )

    def _op_mode(self) -> int | None:
        try:
            return int(self.coordinator.data.get("op_mode"))
        except (TypeError, ValueError):
            return None

    @property
    def current_temperature(self) -> float | None:
        return self.coordinator.data.get("room_temp")

    @property
    def target_temperature(self) -> float | None:
        return self.coordinator.data.get("room_temp_set")

    @property
    def hvac_mode(self) -> HVACMode:
        return HVACMode.HEAT if self._op_mode() in RUNNING_OP_MODES else HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        return HVACAction.HEATING if self._op_mode() in RUNNING_OP_MODES else HVACAction.OFF

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        op = self._op_mode()
        return {
            "betriebscode": op,
            "zustand": OP_MODE_MAP.get(op, f"Unbekannt (Code {op})"),
            "meldecode": self.coordinator.data.get("events"),
            "leistungsstufe": self.coordinator.data.get("power_level"),
            "luefter": self.coordinator.data.get("fan_speed"),
        }

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temp = kwargs.get(ATTR_TEMPERATURE)
        if temp is None:
            return
        await self.coordinator.api.async_set_temp(int(temp))
        await self.coordinator.async_request_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        await self.coordinator.api.async_power(hvac_mode == HVACMode.HEAT)
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self) -> None:
        await self.coordinator.api.async_power(True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        await self.coordinator.api.async_power(False)
        await self.coordinator.async_request_refresh()
