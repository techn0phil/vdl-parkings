"""The VDL Parkings integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import CONF_PARKINGS, DOMAIN
from .coordinator import VdlParkingCoordinator
from .zone import create_parking_zones, remove_parking_zones


PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Async setup of the VDL Parkings integration from config entry."""

    coordinator = VdlParkingCoordinator(hass)

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await create_parking_zones(hass, coordinator, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up deselected devices/entities and reload entry when options change."""
    selected_ids: set[str] = set(
        entry.options.get(CONF_PARKINGS, entry.data.get(CONF_PARKINGS, []))
    )

    # Remove devices of deselected parkings (also removes their entities)
    device_registry = dr.async_get(hass)
    for device_entry in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        for identifier in device_entry.identifiers:
            # Format de votre identifier : (DOMAIN, entry.entry_id, parking_id)
            if len(identifier) == 3 and identifier[0] == DOMAIN:
                parking_id = str(identifier[2])
                if parking_id not in selected_ids:
                    device_registry.async_remove_device(device_entry.id)
                break

    # Additional safety check for any entity that might not have a device associated with it
    entity_registry = er.async_get(hass)
    valid_prefixes = tuple(f"vdl_parking_{pid}_" for pid in selected_ids)
    for entity_entry in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        if not entity_entry.unique_id.startswith(valid_prefixes):
            entity_registry.async_remove(entity_entry.entity_id)

    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Async unload of the VDL Parkings integration config entry."""

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up parking zones when the integration entry is permanently removed."""

    await remove_parking_zones(hass, entry)
