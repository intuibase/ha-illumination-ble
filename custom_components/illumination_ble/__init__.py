"""I Illumination: independently controlled BLE light sets."""

import asyncio

from homeassistant.const import Platform
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import CONF_DASHBOARD, CONF_DEVICES, DOMAIN
from .coordinator import LampCoordinator
from .dashboard import async_setup_card, async_update_dashboard, async_unload_dashboard
from .blueprints import async_setup_blueprints

PLATFORMS = [Platform.LIGHT, Platform.SELECT]


async def async_setup_entry(hass, entry):
    config = entry.options or entry.data
    selected = config[CONF_DEVICES]
    # Deselecting a set removes only entities/devices belonging to this integration.
    entity_registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        if entity.unique_id.rsplit("_", 1)[0] not in selected:
            entity_registry.async_remove(entity.entity_id)
    device_registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        addresses = {value for domain, value in device.identifiers if domain == DOMAIN}
        if addresses and addresses.isdisjoint(selected):
            device_registry.async_update_device(device.id, remove_config_entry_id=entry.entry_id)

    entry.runtime_data = {address: LampCoordinator(hass, entry, address, name)
                          for address, name in selected.items()}
    # A missing set must not prevent the other sets from loading.
    await asyncio.gather(*(coordinator.async_refresh() for coordinator in entry.runtime_data.values()))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_setup_card(hass)
    await async_setup_blueprints(hass)
    if config.get(CONF_DASHBOARD, True):
        await async_update_dashboard(hass, entry)
    entry.async_on_unload(entry.add_update_listener(async_options_updated))
    return True


async def async_options_updated(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        async_unload_dashboard(hass)
        return True
    return False
