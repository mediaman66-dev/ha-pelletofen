"""Einrichtungs-Dialog (Config Flow) der Pelletofen-Integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
    ConfigEntry,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import PelletofenApi, PelletofenAuthError, PelletofenConnError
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


def _user_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    d = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=d.get(CONF_HOST, "")): str,
            vol.Required(CONF_SERIAL, default=d.get(CONF_SERIAL, "")): str,
            vol.Required(CONF_EMAIL, default=d.get(CONF_EMAIL, "")): str,
            vol.Required(CONF_PASSWORD, default=d.get(CONF_PASSWORD, "")): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            vol.Optional(CONF_PORTAL, default=d.get(CONF_PORTAL, DEFAULT_PORTAL)): str,
            vol.Optional(
                CONF_SCAN_INTERVAL, default=d.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ): int,
        }
    )


async def _validate(hass, data: dict[str, Any]) -> dict[str, str]:
    """Verbindung und Login pruefen. Gibt ein errors-dict zurueck (leer = ok)."""
    session = async_get_clientsession(hass)
    api = PelletofenApi(
        session=session,
        host=data[CONF_HOST],
        serial=data[CONF_SERIAL],
        email=data[CONF_EMAIL],
        password=data[CONF_PASSWORD],
        portal=data.get(CONF_PORTAL, DEFAULT_PORTAL),
    )
    errors: dict[str, str] = {}
    try:
        await api.async_poll()
    except PelletofenConnError:
        errors["base"] = "cannot_connect"
    try:
        await api.async_login()
    except PelletofenAuthError:
        errors["base"] = "invalid_auth"
    except PelletofenConnError:
        # Portal nicht erreichbar: nur merken, falls das Lesen schon klappte
        errors.setdefault("base", "cannot_connect_portal")
    return errors


class PelletofenConfigFlow(ConfigFlow, domain=DOMAIN):
    """Erstellt einen Konfigurationseintrag."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SERIAL])
            self._abort_if_unique_id_configured()
            errors = await _validate(self.hass, user_input)
            if not errors:
                return self.async_create_entry(
                    title=f"Pelletofen {user_input[CONF_SERIAL]}",
                    data=user_input,
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_user_schema(user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PelletofenOptionsFlow()


class PelletofenOptionsFlow(OptionsFlow):
    """Erlaubt spaeteres Aendern von Portal und Abfrageintervall."""

    # self.config_entry wird von Home Assistant automatisch gesetzt und ist
    # eine read-only property – daher kein eigenes __init__.

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): int,
                vol.Optional(
                    CONF_PORTAL, default=current.get(CONF_PORTAL, DEFAULT_PORTAL)
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
