from homeassistant.components.select import SelectEntity

from ._vendor.illumination_ble import WorkingMode
from .const import SPEEDS
from .entity import LampEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(SpeedSelect(coordinator) for coordinator in entry.runtime_data.values())


class SpeedSelect(LampEntity, SelectEntity):
    _attr_translation_key = "speed"
    _attr_icon = "mdi:speedometer"
    _attr_options = list(SPEEDS)

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_speed"

    @property
    def current_option(self):
        speed = self.lamp_state.speed if self.lamp_state else None
        return next((name for name, value in SPEEDS.items() if value == speed), None)

    async def async_select_option(self, option):
        async def operate(lamp):
            before = lamp.state
            await lamp.set_effect(before.effect or 8, SPEEDS[option])
            if before.working_mode == WorkingMode.BRIGHTNESS:
                await lamp.set_working_mode(WorkingMode.BRIGHTNESS)
            if not before.power:
                await lamp.turn_off()
        await self.coordinator.execute(operate)
