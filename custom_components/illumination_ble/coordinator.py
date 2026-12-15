"""Short BLE sessions shared by a light entity and its speed selector."""

import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
import logging

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ._vendor.illumination_ble import IlluminationClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
CONNECTION_ERRORS = (BleakError, ConnectionError, OSError, TimeoutError, ValueError)
RECONNECT_DELAY = 15


class LampCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, address, name):
        super().__init__(hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} {name}",
                         update_interval=timedelta(seconds=60), always_update=False)
        self.address = address
        self.device_name = name
        self._io_lock = asyncio.Lock()

    @asynccontextmanager
    async def session(self):
        device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if device is None:
            raise ConnectionError(f"{self.device_name} is outside Bluetooth range")
        bleak_client = await establish_connection(BleakClientWithServiceCache, device, self.device_name, max_attempts=3)
        async with IlluminationClient(client=bleak_client, timeout=8) as lamp:
            await lamp.read_version()
            yield lamp

    async def _async_update_data(self):
        async with self._io_lock:
            try:
                async with self.session() as lamp:
                    return await lamp.refresh()
            except CONNECTION_ERRORS as exc:
                raise UpdateFailed(str(exc) or type(exc).__name__, retry_after=RECONNECT_DELAY) from exc

    async def execute(self, operation):
        async with self._io_lock:
            try:
                async with self.session() as lamp:
                    await lamp.refresh()
                    await operation(lamp)
                    state = await lamp.refresh()
            except CONNECTION_ERRORS as exc:
                self.async_set_update_error(UpdateFailed(str(exc)))
                raise HomeAssistantError(translation_domain=DOMAIN, translation_key="control_failed",
                    translation_placeholders={"name": self.device_name, "error": str(exc)}) from exc
            self.async_set_updated_data(state)
