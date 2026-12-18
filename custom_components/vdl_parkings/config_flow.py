"""Config flow for VDL Parkings integration."""

import logging
import json

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import VdlParkingApi
from .const import DOMAIN, CONF_PARKINGS


_LOGGER = logging.getLogger(__name__)


class VdlParkingConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for VDL Parkings."""

    def is_matching(self, _) -> bool:
        """Check if this flow matches another flow."""
        return False  # No unique matching needed for generic multi-parking setup


    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        errors: dict[str, str] = {}
        options: list[SelectOptionDict] = []
        already_configured_ids: set[str] = {
            parking_id
            for entry in self._async_current_entries()
            for parking_id in entry.data.get(CONF_PARKINGS, [])
        }

        api = VdlParkingApi(self.hass)

        try:
            data = await api.fetch()
            parkings = data.get("parking", [])
            available_parkings = [
                p for p in parkings
                if str(p["id"]) not in already_configured_ids
            ]

            if not available_parkings and not errors:
                return self.async_abort(reason="all_parkings_configured")

            options = [
                SelectOptionDict(value=str(p["id"]), label=p["title"])
                for p in sorted(available_parkings, key=lambda p: p["title"].casefold())
            ]
        except (aiohttp.ClientError, TimeoutError, ValueError, json.JSONDecodeError) as err:
            _LOGGER.warning("Unable to fetch VDL parkings: %s", err)
            errors["base"] = "cannot_connect"
        except Exception:  # pylint: disable=broad-except
            _LOGGER.exception("Unexpected error when calling VDL API")
            errors["base"] = "unknown"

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

        schema = vol.Schema({
            vol.Required(CONF_PARKINGS, default=[]): SelectSelector(
                SelectSelectorConfig(
                    options=options,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    sort=True,
                )
            )
        })

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors
        )
