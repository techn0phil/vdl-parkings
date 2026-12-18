"""Config flow for VDL Parkings integration."""

import json
import logging

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import VdlParkingApi
from .const import DOMAIN, CONF_PARKINGS


_LOGGER = logging.getLogger(__name__)


def _get_selected_parkings(entry: config_entries.ConfigEntry) -> list[str]:
    """Return selected parking IDs from options first, falling back to data."""
    return entry.options.get(CONF_PARKINGS, entry.data.get(CONF_PARKINGS, []))


async def _async_get_parking_options(
    hass: HomeAssistant,
) -> tuple[list[SelectOptionDict], dict[str, str]]:
    """Fetch and format sorted parking options from the VDL API."""
    errors: dict[str, str] = {}
    options: list[SelectOptionDict] = []

    api = VdlParkingApi(hass)

    try:
        data = await api.fetch()
        parkings = data.get("parking", [])
        options = [
            SelectOptionDict(value=str(p["id"]), label=p["title"])
            for p in sorted(parkings, key=lambda p: p["title"].casefold())
        ]
    except (aiohttp.ClientError, TimeoutError, ValueError, json.JSONDecodeError) as err:
        _LOGGER.warning("Unable to fetch VDL parkings: %s", err)
        errors["base"] = "cannot_connect"
    except Exception:  # pylint: disable=broad-except
        _LOGGER.exception("Unexpected error when calling VDL API")
        errors["base"] = "unknown"

    return options, errors


def _build_parking_schema(
    options: list[SelectOptionDict], default: list[str]
) -> vol.Schema:
    """Build the multi-select schema for parkings."""
    return vol.Schema({
        vol.Required(CONF_PARKINGS, default=default): SelectSelector(
            SelectSelectorConfig(
                options=options,
                multiple=True,
                mode=SelectSelectorMode.LIST,
                sort=True,
            )
        )
    })


class VdlParkingConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for VDL Parkings."""

    VERSION = 1


    def is_matching(self, _) -> bool:
        """Check if this flow matches another flow."""
        return False


    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> "VdlParkingOptionsFlow":
        """Create the options flow."""
        return VdlParkingOptionsFlow()


    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        options, errors = await _async_get_parking_options(self.hass)

        if user_input is not None and not errors:
            selected_ids: list[str] = user_input.get(CONF_PARKINGS, [])

            if not selected_ids:
                errors[CONF_PARKINGS] = "no_parking_selected"
            else:
                _LOGGER.info(
                    "Selected %s parkings (ids: %s)",
                    len(selected_ids),
                    selected_ids
                )

                return self.async_create_entry(
                    title="Parkings",
                    data={CONF_PARKINGS: selected_ids},
                )

        default_selection = (
            user_input.get(CONF_PARKINGS, []) if user_input is not None else []
        )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_parking_schema(options, default_selection),
            errors=errors
        )


class VdlParkingOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for VDL Parkings."""

    async def async_step_init(self, user_input=None):
        """Manage the selected parkings."""
        options, errors = await _async_get_parking_options(self.hass)
        current_selected: list[str] = _get_selected_parkings(self.config_entry)

        if user_input is not None and not errors:
            selected_ids: list[str] = user_input.get(CONF_PARKINGS, [])

            if not selected_ids:
                errors[CONF_PARKINGS] = "no_parking_selected"
            else:
                _LOGGER.info(
                    "Updated options to %s parkings (ids: %s)",
                    len(selected_ids),
                    selected_ids,
                )

                return self.async_create_entry(
                    title="",
                    data={CONF_PARKINGS: selected_ids},
                )

        default_selection = (
            user_input.get(CONF_PARKINGS, current_selected)
            if user_input is not None
            else current_selected
        )

        return self.async_show_form(
            step_id="init",
            data_schema=_build_parking_schema(options, default_selection),
            errors=errors,
        )
