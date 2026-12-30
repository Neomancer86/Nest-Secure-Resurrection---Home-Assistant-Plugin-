"""Keeps the latest status: pushed by the event stream, polled as a backstop."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ApiError, AuthError, NestSecureClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class NestSecureCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: NestSecureClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            # Motion expires on the server without a push, so poll as well.
            update_interval=timedelta(seconds=15),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self._with_extras(await self.client.status())
        except AuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err

    async def _with_extras(self, status: dict[str, Any]) -> dict[str, Any]:
        """Add history and tags. Keep the last copy if either call fails."""
        extras = {}
        for key, fetch in (("history", self.client.history), ("tags", self.client.tags)):
            try:
                extras[key] = await fetch()
            except AuthError:
                raise
            except ApiError as err:
                _LOGGER.debug("Could not read %s: %s", key, err)
                extras[key] = (self.data or {}).get(key)
        return {**status, **extras}

    async def change(self, call) -> None:
        """Run a command or settings change, then refresh."""
        try:
            await call
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_request_refresh()

    async def listen(self) -> None:
        while True:
            try:
                async for status in self.client.events():
                    self.async_set_updated_data(await self._with_extras(status))
            except AuthError:
                self.config_entry.async_start_reauth(self.hass)
                return
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                _LOGGER.debug("Event stream dropped: %s", err)
            await asyncio.sleep(5)
