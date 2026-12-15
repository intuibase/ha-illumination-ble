from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, EFFECT_OFF, ColorMode, LightEntity, LightEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError

from ._vendor.illumination_ble import WorkingMode
from .const import EFFECTS, EFFECT_ALIASES, DOMAIN
from .entity import LampEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(IlluminationLight(coordinator) for coordinator in entry.runtime_data.values())


class IlluminationLight(LampEntity, LightEntity):
    _attr_name = None
    _attr_translation_key = "lights"
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = [EFFECT_OFF, *EFFECTS]
    _attr_icon = "mdi:string-lights"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_light"

    @property
    def is_on(self):
        return self.lamp_state.power if self.lamp_state else None

    @property
    def brightness(self):
        level = self.lamp_state.brightness if self.lamp_state else None
        return round(level * 255) if level is not None else None

    @property
    def effect(self):
        state = self.lamp_state
        if not state or not state.power:
            return None
        if state.working_mode == WorkingMode.BRIGHTNESS:
            return EFFECT_OFF
        return next((name for name, value in EFFECTS.items() if value == state.effect), None)

    @property
    def color_mode(self):
        return ColorMode.ONOFF if self.effect and self.effect != EFFECT_OFF else ColorMode.BRIGHTNESS

    @property
    def capability_attributes(self):
        # HA retains capability attributes when unavailable, but omits extras.
        error = self.coordinator.last_exception if not self.coordinator.last_update_success else None
        return {**super().capability_attributes,
                "connection_error": (str(error) or type(error).__name__) if error is not None else None}

    @property
    def extra_state_attributes(self):
        state = self.lamp_state
        return {"working_mode": state.working_mode.name.lower() if state and state.working_mode else None,
                "speed": state.speed if state else None,
                "stored_brightness": round(state.brightness * 255) if state and state.brightness is not None else None}

    async def async_turn_on(self, **kwargs):
        effect = kwargs.get(ATTR_EFFECT)
        if effect is not None and effect != EFFECT_OFF and effect not in EFFECT_ALIASES:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="unknown_effect",
                                     translation_placeholders={"effect": str(effect)})

        async def operate(lamp):
            if effect is not None and effect != EFFECT_OFF:
                await lamp.set_effect(EFFECT_ALIASES[effect], lamp.state.speed or 2)
            elif ATTR_BRIGHTNESS in kwargs or effect == EFFECT_OFF:
                level = kwargs[ATTR_BRIGHTNESS] / 255 if ATTR_BRIGHTNESS in kwargs else lamp.state.brightness
                await lamp.set_brightness(level if level is not None else 1.0)
            else:
                await lamp.turn_on()

        await self.coordinator.execute(operate)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.execute(lambda lamp: lamp.turn_off())
