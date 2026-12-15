"""One integration, with a multiple-selection list of discovered light sets."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.helpers import selector

from .const import CONF_DASHBOARD, CONF_DASHBOARD_NAME, CONF_DEVICES, DOMAIN
from .i18n import strings
from ._vendor.illumination_ble.protocol import SERVICE_UUID


def inventory(hass, current=None):
    devices = dict(current or {})
    for info in bluetooth.async_discovered_service_info(hass, connectable=True):
        if SERVICE_UUID in {uuid.lower() for uuid in info.service_uuids}:
            devices[info.address.upper()] = info.name or info.address
    return devices


def schema(devices, selected=(), dashboard=True, dashboard_name=""):
    return vol.Schema({
        vol.Required(CONF_DEVICES, default=list(selected)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[{"value": address, "label": f"{name} · {address}"}
                         for address, name in sorted(devices.items(), key=lambda item: (item[1], item[0]))],
                multiple=True, mode=selector.SelectSelectorMode.LIST)),
        vol.Required(CONF_DASHBOARD, default=dashboard): selector.BooleanSelector(),
        vol.Optional(CONF_DASHBOARD_NAME, default=dashboard_name): selector.TextSelector(),
    })


class IlluminationFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_bluetooth(self, discovery_info):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        self._discovered = {discovery_info.address.upper(): discovery_info.name or discovery_info.address}
        self.context["title_placeholders"] = {"name": discovery_info.name or "I Illumination"}
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        self.context.setdefault("title_placeholders", {"name": "I Illumination"})
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        devices = inventory(self.hass, getattr(self, "_discovered", {}))
        default_name = strings(self.hass.config.language)["dashboard"]["title"]
        errors = {}
        if user_input is not None:
            selected = user_input[CONF_DEVICES]
            if not selected:
                errors["base"] = "no_devices_selected"
            elif any(address not in devices for address in selected):
                errors["base"] = "device_not_found"
            else:
                return self.async_create_entry(title="I Illumination", data={
                    CONF_DEVICES: {address: devices[address] for address in selected},
                    CONF_DASHBOARD: user_input[CONF_DASHBOARD],
                    CONF_DASHBOARD_NAME: user_input.get(CONF_DASHBOARD_NAME, default_name).strip() or default_name})
        elif not devices:
            errors["base"] = "no_devices_found"
        name = user_input.get(CONF_DASHBOARD_NAME, default_name) if user_input else default_name
        return self.async_show_form(step_id="user", data_schema=schema(devices, dashboard_name=name), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return IlluminationOptions()


class IlluminationOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        config = self.config_entry.options or self.config_entry.data
        devices = inventory(self.hass, config[CONF_DEVICES])
        default_name = strings(self.hass.config.language)["dashboard"]["title"]
        name = config.get(CONF_DASHBOARD_NAME, default_name)
        errors = {}
        if user_input is not None:
            selected = user_input[CONF_DEVICES]
            if not selected:
                errors["base"] = "no_devices_selected"
            elif any(address not in devices for address in selected):
                errors["base"] = "device_not_found"
            else:
                return self.async_create_entry(title="", data={
                    CONF_DEVICES: {address: devices[address] for address in selected},
                    CONF_DASHBOARD: user_input[CONF_DASHBOARD],
                    CONF_DASHBOARD_NAME: user_input.get(CONF_DASHBOARD_NAME, name).strip() or default_name})
            name = user_input.get(CONF_DASHBOARD_NAME, name)
        return self.async_show_form(step_id="init", data_schema=schema(
            devices, config[CONF_DEVICES], config.get(CONF_DASHBOARD, True), name), errors=errors)
