"""Diagnostics for VDL Parkings integration."""


from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_PARKINGS, DOMAIN


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Return diagnostics for a config entry."""

    coordinator = hass.data[DOMAIN][entry.entry_id]

    selected_parkings = entry.options.get(
        CONF_PARKINGS, entry.data.get(CONF_PARKINGS, [])
    )

    return {
        "entry": {
            "data": dict(entry.data),
            "options": dict(entry.options),
            "selected_parkings": selected_parkings,
        },
        "coordinator_data": coordinator.data,
    }
