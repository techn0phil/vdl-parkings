"""VDL API module for fetching parking data."""

import logging
import json

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

_LOGGER = logging.getLogger(__name__)

API_URL = "https://www.vdl.lu/fr/parking/data.json"


# pylint: disable=too-few-public-methods
class VdlParkingApi:
    """API client for fetching parking data from the VDL API."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._session = async_get_clientsession(hass)


    async def fetch(self) -> dict:
        """Fetch parking data from the VDL API."""
        timeout = aiohttp.ClientTimeout(total=15)

        async with self._session.get(API_URL, timeout=timeout) as response:
            content_type = response.headers.get("Content-Type", "")
            text = await response.text()

            response.raise_for_status()

            # Validate content-type before JSON parsing
            if "application/json" not in content_type:
                _LOGGER.warning(
                    "Unexpected content-type from API: %s. Response preview: %s",
                    content_type,
                    text[:200],
                )
                raise ValueError(
                    f"Unexpected content-type: {content_type}. "
                    "Expected application/json."
                )

            _LOGGER.debug("Response: %s; %s; %s...", response.status, content_type, text[:500])

            return json.loads(text)
