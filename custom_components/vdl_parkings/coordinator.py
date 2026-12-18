"""Data coordinator for VDL Parkings integration."""

from datetime import timedelta

import logging
import json

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import VdlParkingApi
from .const import DOMAIN


_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = 60


class VdlParkingCoordinator(DataUpdateCoordinator):
    """Coordinator to manage fetching VDL Parkings data."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.api = VdlParkingApi(hass)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL),
        )


    async def _async_update_data(self) -> dict:
        try:
            data = await self.api.fetch()
        except aiohttp.ClientResponseError as err:
            raise UpdateFailed(
                f"VDL API unavailable (HTTP {err.status}: {err.message})"
            ) from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise UpdateFailed(
                f"VDL API connection error: {err}"
            ) from err
        except (ValueError, json.JSONDecodeError) as err:
            raise UpdateFailed(
                f"VDL API invalid response: {err}"
            ) from err

        parkings = {}

        for parking in data["parking"]:
            parking_id = str(parking["id"])
            total_capacity = parking["total"]
            available_spaces = parking["actuel"]
            occupied_spaces = max(total_capacity - available_spaces, 0)

            parkings[parking_id] = {
                "id": parking_id,
                "name": parking["title"],
                "open": bool(parking["ouvert"]),
                "full": bool(parking["complet"]),
                "out_of_service": bool(parking["panne"]),
                "total_capacity": total_capacity,
                "available_spaces": available_spaces,
                "occupied_spaces": occupied_spaces,
                "occupancy_rate": (
                    round(occupied_spaces / total_capacity * 100)
                    if total_capacity > 0
                    else 0
                ),
                "latitude": parking["coords"]["latitude"],
                "longitude": parking["coords"]["longitude"],
            }

        return parkings
