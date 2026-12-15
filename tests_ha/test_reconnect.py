"""Exercise real HA scheduling after an initially unreachable light set."""

import asyncio
from contextlib import asynccontextmanager
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from custom_components.illumination_ble.coordinator import LampCoordinator
from custom_components.illumination_ble.light import IlluminationLight
from custom_components.illumination_ble._vendor.illumination_ble import LightState, WorkingMode


class ReconnectTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.temp.name)
        self.entry = ConfigEntry(version=1, minor_version=1, domain="illumination_ble",
                                 title="Test", data={}, options={}, source="user",
                                 unique_id="illumination_ble", discovery_keys={}, subentries_data=[])

    async def asyncTearDown(self):
        await self.hass.async_stop()
        self.temp.cleanup()

    async def test_scheduled_retry_recovers_after_repeated_timeouts_without_a_dashboard(self):
        coordinator = LampCoordinator(self.hass, self.entry, "12:34:56:78:9A:BC", "Test lights")
        state = LightState(True, 0.5, WorkingMode.BRIGHTNESS, 8, 2, "1.0.3")
        attempts = asyncio.Queue()
        count = 0

        async def refresh():
            return state

        @asynccontextmanager
        async def session():
            nonlocal count
            count += 1
            attempts.put_nowait(count)
            if count <= 2:
                raise TimeoutError("Bluetooth connection timed out")
            yield SimpleNamespace(refresh=refresh)

        coordinator.session = session
        light = IlluminationLight(coordinator)
        listener = Mock()
        unsubscribe = None
        try:
            with self.assertLogs("custom_components.illumination_ble.coordinator", level="ERROR") as logs:
                # Integration setup refreshes before entity listeners are attached.
                await coordinator.async_refresh()
                self.assertEqual(await attempts.get(), 1)
                self.assertFalse(light.available)
                self.assertIn("timed out", light.capability_attributes["connection_error"])
                unsubscribe = coordinator.async_add_listener(listener)

                for expected_attempt in (2, 3):
                    # Fire the actual scheduled HA callback without waiting in real time.
                    timer = coordinator._unsub_refresh.__self__
                    remaining = timer.when() - self.hass.loop.time()
                    self.assertGreater(remaining, 13)
                    self.assertLessEqual(remaining, 16)
                    callback, args = timer._callback, timer._args
                    timer.cancel()
                    callback(*args)
                    self.assertEqual(await asyncio.wait_for(attempts.get(), 2), expected_attempt)

                self.assertTrue(light.available)
                self.assertEqual(coordinator.data, state)
                self.assertIsNone(light.capability_attributes["connection_error"])
                remaining = coordinator._unsub_refresh.__self__.when() - self.hass.loop.time()
                self.assertGreater(remaining, 58)
                self.assertLessEqual(remaining, 61)

            # HA deliberately suppresses repeated identical failures until recovery.
            self.assertEqual(len(logs.output), 1)
            listener.assert_called_once()
        finally:
            if unsubscribe:
                unsubscribe()

    async def test_native_entity_update_retries_an_unavailable_light_immediately(self):
        coordinator = LampCoordinator(self.hass, self.entry, "12:34:56:78:9A:BC", "Test lights")
        state = LightState(power=True)
        count = 0

        async def refresh():
            return state

        @asynccontextmanager
        async def session():
            nonlocal count
            count += 1
            if count == 1:
                raise TimeoutError()
            yield SimpleNamespace(refresh=refresh)

        coordinator.session = session
        light = IlluminationLight(coordinator)
        with self.assertLogs("custom_components.illumination_ble.coordinator", level="ERROR"):
            await coordinator.async_refresh()
        self.assertFalse(light.available)
        self.assertEqual(light.capability_attributes["connection_error"], "TimeoutError")
        unsubscribe = coordinator.async_add_listener(Mock())
        try:
            # CoordinatorEntity.async_update is HA's homeassistant.update_entity path.
            await asyncio.wait_for(light.async_update(), 2)
            self.assertEqual(count, 2)
            self.assertTrue(light.available)
            self.assertEqual(coordinator.data, state)
            self.assertIsNone(light.capability_attributes["connection_error"])
        finally:
            unsubscribe()
