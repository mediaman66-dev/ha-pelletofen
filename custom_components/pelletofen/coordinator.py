"""DataUpdateCoordinator: holt die Ofenwerte zyklisch vom Modul."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PelletofenApi, PelletofenConnError
from .const import (
    CONF_EMAIL,
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORTAL,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL,
    DEFAULT_PORTAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class PelletofenCoordinator(DataUpdateCoordinator[dict]):
    """Haelt die zuletzt gelesenen Ofenwerte vor."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        data = {**entry.data, **entry.options}
        session = async_get_clientsession(hass)
        self.api = PelletofenApi(
            session=session,
            host=data[CONF_HOST],
            serial=data[CONF_SERIAL],
            email=data[CONF_EMAIL],
            password=data[CONF_PASSWORD],
            portal=data.get(CONF_PORTAL, DEFAULT_PORTAL),
        )
        self.serial = data[CONF_SERIAL]
        scan = data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan),
        )

    async def _async_update_data(self) -> dict:
        try:
            return await self.api.async_poll()
        except PelletofenConnError as err:
            raise UpdateFailed(str(err)) from err
