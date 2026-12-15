"""Run inside the HA test image. Uses real HA classes, with Bluetooth I/O mocked."""

from dataclasses import replace
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.components.light import ColorMode, EFFECT_OFF
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import LovelaceStorage
from homeassistant.components.lovelace.resources import ResourceStorageCollection

from custom_components.illumination_ble import config_flow
from custom_components.illumination_ble._vendor.illumination_ble import LightState, WorkingMode
from custom_components.illumination_ble.const import CONF_DASHBOARD, CONF_DASHBOARD_NAME, CONF_DEVICES, DOMAIN
from custom_components.illumination_ble.dashboard import async_update_dashboard, async_unload_dashboard, async_setup_card, CARD_URL
from custom_components.illumination_ble.light import IlluminationLight
from custom_components.illumination_ble.select import SpeedSelect
from custom_components.illumination_ble.coordinator import LampCoordinator

A = "12:34:56:78:9A:BC"
B = "12:34:56:78:9A:BD"
UUID = "0000ff00-0000-1000-8000-00805f9b34fb"


def entry_for(devices):
    return ConfigEntry(version=1, minor_version=1, domain=DOMAIN, title="I Illumination",
                       data={CONF_DEVICES: devices, CONF_DASHBOARD: True}, options={},
                       source="user", unique_id=DOMAIN, discovery_keys={}, subentries_data=[])


def info(address=A, name="Dowolna nazwa", services=(UUID,)):
    return SimpleNamespace(address=address, name=name, service_uuids=list(services))


class FakeLamp:
    def __init__(self, state):
        self.state = state
        self.calls = []

    async def turn_on(self):
        self.calls.append("on")
        self.state = replace(self.state, power=True)

    async def turn_off(self):
        self.calls.append("off")
        self.state = replace(self.state, power=False, effect=0)

    async def set_brightness(self, level):
        self.calls.append(("brightness", level))
        self.state = replace(self.state, brightness=level, working_mode=WorkingMode.BRIGHTNESS, power=True)

    async def set_effect(self, effect, speed):
        self.calls.append(("effect", effect, speed))
        self.state = replace(self.state, effect=effect, speed=speed, working_mode=WorkingMode.EFFECT, power=True)

    async def set_working_mode(self, mode):
        self.calls.append(("mode", mode))
        self.state = replace(self.state, working_mode=mode)


class FakeCoordinator:
    def __init__(self, hass, entry, address=A):
        self.hass = hass
        self.config_entry = entry
        self.address = address
        self.device_name = "Lampki testowe"
        self.data = LightState(True, 0.5, WorkingMode.EFFECT, 2, 2, "1.0.3")
        self.last_update_success = True
        self.last_exception = None

    async def execute(self, operation):
        self.lamp = FakeLamp(self.data)
        await operation(self.lamp)
        self.data = self.lamp.state


class IntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.temp.name)
        self.hass.config_entries = ConfigEntries(self.hass, {})
        dr.async_setup(self.hass)
        await dr.async_load(self.hass)
        await er.async_load(self.hass)

    async def asyncTearDown(self):
        await self.hass.async_stop()
        self.temp.cleanup()

    async def test_discovery_uses_service_not_name_or_mac_prefix(self):
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[
            info(name="Bez prefiksu Lamp"), info(B, "Lamp fałszywy", ["1234"]),
            info("01:02:03:04:05:06", "Inny producent adresu", [UUID.upper()]),
        ]):
            devices = config_flow.inventory(self.hass)
        self.assertIn(A, devices)
        self.assertIn("01:02:03:04:05:06", devices)
        self.assertNotIn(B, devices)

    async def test_flow_creates_multiple_sets(self):
        flow = config_flow.IlluminationFlow()
        flow.hass = self.hass
        flow.handler = DOMAIN
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[info(), info(B)]):
            result = await flow.async_step_user({CONF_DEVICES: [A, B], CONF_DASHBOARD: True})
        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(set(result["data"][CONF_DEVICES]), {A, B})

    async def test_empty_selection_rejected_and_saved_offline_sets_retained(self):
        flow = config_flow.IlluminationFlow()
        flow.hass = self.hass
        flow.handler = DOMAIN
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[]):
            result = await flow.async_step_user({CONF_DEVICES: [], CONF_DASHBOARD: True})
            self.assertEqual(result["errors"]["base"], "no_devices_selected")
            self.assertEqual(config_flow.inventory(self.hass, {A: "Choinka"}), {A: "Choinka"})

    async def test_custom_dashboard_name_saved_and_trimmed(self):
        flow = config_flow.IlluminationFlow()
        flow.hass = self.hass
        flow.handler = DOMAIN
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[info()]):
            result = await flow.async_step_user({CONF_DEVICES: [A], CONF_DASHBOARD: True,
                                                CONF_DASHBOARD_NAME: "  Świąteczny salon  "})
        self.assertEqual(result["data"][CONF_DASHBOARD_NAME], "Świąteczny salon")

    async def test_empty_dashboard_name_uses_localized_default(self):
        self.hass.config.language = "de"
        flow = config_flow.IlluminationFlow()
        flow.hass = self.hass
        flow.handler = DOMAIN
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[info()]):
            result = await flow.async_step_user({CONF_DEVICES: [A], CONF_DASHBOARD: True,
                                                CONF_DASHBOARD_NAME: "   "})
        self.assertEqual(result["data"][CONF_DASHBOARD_NAME], "Lichterketten")

    async def test_options_offer_existing_dashboard_name_and_allow_rename(self):
        entry = entry_for({A: "Choinka"})
        self.hass.config_entries._entries[entry.entry_id] = entry
        self.hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_DASHBOARD_NAME: "Salon"})
        flow = config_flow.IlluminationOptions()
        flow.hass = self.hass
        flow.handler = entry.entry_id
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[]):
            form = await flow.async_step_init()
            field = next(field for field in form["data_schema"].schema if field.schema == CONF_DASHBOARD_NAME)
            self.assertEqual(field.default(), "Salon")
            result = await flow.async_step_init({CONF_DEVICES: [A], CONF_DASHBOARD: True,
                                                CONF_DASHBOARD_NAME: "  Ogród  "})
        self.assertEqual(result["data"][CONF_DASHBOARD_NAME], "Ogród")
        self.assertEqual(set(result["data"][CONF_DEVICES]), {A})

    async def test_options_add_a_second_set_without_losing_offline_first_set(self):
        entry = entry_for({A: "Choinka"})
        self.hass.config_entries._entries[entry.entry_id] = entry
        flow = config_flow.IlluminationOptions()
        flow.hass = self.hass
        flow.handler = entry.entry_id
        flow.context = {}
        with patch.object(config_flow.bluetooth, "async_discovered_service_info", return_value=[info(B, "Okno")]):
            result = await flow.async_step_init({CONF_DEVICES: [A, B], CONF_DASHBOARD: False})
        self.assertEqual(set(result["data"][CONF_DEVICES]), {A, B})
        self.assertFalse(result["data"][CONF_DASHBOARD])

    async def test_unavailable_set_does_not_make_another_set_unavailable(self):
        entry = entry_for({A: "Choinka", B: "Okno"})
        first = LampCoordinator(self.hass, entry, A, "Choinka")
        second = LampCoordinator(self.hass, entry, B, "Okno")
        with patch("custom_components.illumination_ble.coordinator.bluetooth.async_ble_device_from_address", return_value=None):
            await first.async_refresh()
        self.assertFalse(first.last_update_success)
        with patch.object(second, "_async_update_data", AsyncMock(return_value=LightState(power=True))):
            await second.async_refresh()
        self.assertTrue(second.last_update_success)
        self.assertTrue(second.data.power)

    async def test_light_maps_exclusive_modes_and_preserves_requested_effect(self):
        coordinator = FakeCoordinator(self.hass, entry_for({A: "Choinka"}))
        light = IlluminationLight(coordinator)
        self.assertEqual(light.effect, "waves")
        self.assertEqual(light.color_mode, ColorMode.ONOFF)
        self.assertEqual(light.extra_state_attributes["stored_brightness"], 128)
        await light.async_turn_on(brightness=128)
        self.assertEqual(light.effect, EFFECT_OFF)
        self.assertEqual(light.color_mode, ColorMode.BRIGHTNESS)
        self.assertEqual(light.brightness, 128)
        await light.async_turn_on(effect="Miganie", brightness=128)
        self.assertEqual(light.effect, "twinkle")
        self.assertEqual(coordinator.lamp.calls, [("effect", 7, 2)])
        await light.async_turn_off()
        self.assertFalse(light.is_on)
        self.assertIsNone(light.effect)

    async def test_sets_are_independent(self):
        entry = entry_for({A: "Choinka", B: "Okno"})
        first = FakeCoordinator(self.hass, entry, A)
        second = FakeCoordinator(self.hass, entry, B)
        await IlluminationLight(first).async_turn_off()
        self.assertFalse(first.data.power)
        self.assertTrue(second.data.power)

    async def test_canonical_and_legacy_effect_commands_are_equivalent(self):
        coordinator = FakeCoordinator(self.hass, entry_for({A: "Choinka"}))
        light = IlluminationLight(coordinator)
        for value in ("Falowe", "waves"):
            await light.async_turn_on(effect=value)
            self.assertEqual(coordinator.lamp.calls, [("effect", 2, 2)])
            self.assertEqual(light.effect, "waves")

    async def test_card_is_a_registered_lovelace_resource_and_updates_in_place(self):
        resources = ResourceStorageCollection(self.hass, LovelaceStorage(self.hass, None))
        self.hass.data[LOVELACE_DATA] = SimpleNamespace(resources=resources)
        self.hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
        await resources.async_create_item({"url": CARD_URL.split("?")[0] + "?v=0.1.0", "res_type": "module"})
        with patch("custom_components.illumination_ble.dashboard.frontend.add_extra_js_url") as early_loader:
            await async_setup_card(self.hass)
            await async_setup_card(self.hass)
        early_loader.assert_not_called()
        self.assertEqual(len(resources.async_items()), 1)
        self.assertEqual(resources.async_items()[0]["url"], CARD_URL)
        self.hass.http.async_register_static_paths.assert_awaited_once()

    async def test_speed_does_not_leave_an_off_set_on_or_change_brightness_mode(self):
        coordinator = FakeCoordinator(self.hass, entry_for({A: "Choinka"}))
        coordinator.data = replace(coordinator.data, power=False, working_mode=WorkingMode.BRIGHTNESS)
        speed = SpeedSelect(coordinator)
        await speed.async_select_option("2×")
        self.assertFalse(coordinator.data.power)
        self.assertEqual(coordinator.data.working_mode, WorkingMode.BRIGHTNESS)
        self.assertEqual(speed.current_option, "2×")

    async def test_dashboard_created_per_selected_set_and_preserves_other_views(self):
        entry = entry_for({A: "Choinka", B: "Okno"})
        self.hass.config_entries._entries[entry.entry_id] = entry
        self.hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_DASHBOARD_NAME: "Salon"})
        registry = er.async_get(self.hass)
        for address, name in ((A, "Choinka"), (B, "Okno")):
            for domain, suffix in (("light", "light"), ("select", "speed")):
                registry.async_get_or_create(domain, DOMAIN, f"{address}_{suffix}",
                                             config_entry=entry, suggested_object_id=f"{name}_{suffix}")
        self.hass.data[LOVELACE_DATA] = SimpleNamespace(dashboards={})
        self.hass.data[DOMAIN] = {}
        with patch("custom_components.illumination_ble.dashboard.frontend.async_register_built_in_panel") as panel:
            await async_update_dashboard(self.hass, entry)
            dashboard = self.hass.data[LOVELACE_DATA].dashboards["illumination-lights"]
            saved = await dashboard.async_load(False)
            self.assertEqual(saved["title"], "Salon")
            self.assertEqual(panel.call_args.kwargs["sidebar_title"], "Salon")
            cards = [c for c in saved["views"][0]["cards"] if c["type"] == "custom:illumination-light-card"]
            self.assertEqual(len(cards), 2)
            self.assertTrue(all(c["entity"].startswith("light.") and c["speed_entity"].startswith("select.") for c in cards))
            saved["views"].append({"title": "Mój widok", "path": "mine", "cards": []})
            await dashboard.async_save(saved)
            self.hass.config_entries.async_update_entry(entry, options={**entry.data, CONF_DASHBOARD_NAME: "Zimowy ogród"})
            await async_update_dashboard(self.hass, entry)
            self.assertEqual((await dashboard.async_load(False))["title"], "Zimowy ogród")
            self.assertEqual(dashboard.config["title"], "Zimowy ogród")
            self.assertEqual(panel.call_args.kwargs["sidebar_title"], "Zimowy ogród")
            self.assertEqual(len((await dashboard.async_load(False))["views"]), 2)
            self.assertEqual(panel.call_count, 2)
        with patch("custom_components.illumination_ble.dashboard.frontend.async_remove_panel"):
            async_unload_dashboard(self.hass)
        self.assertNotIn("illumination-lights", self.hass.data[LOVELACE_DATA].dashboards)
