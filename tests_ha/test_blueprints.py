from pathlib import Path
import tempfile
import unittest

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA, PLATFORM_SCHEMA
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.util.yaml import load_yaml
from homeassistant.core import HomeAssistant


class BlueprintTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.hass = HomeAssistant(self.temp.name)

    async def asyncTearDown(self):
        await self.hass.async_stop()
        self.temp.cleanup()

    async def test_blueprints_and_all_four_actions_validate_in_ha(self):
        for path in Path("blueprints/automation/illumination_ble").glob("*.yaml"):
            blueprint = Blueprint(load_yaml(str(path)), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
            self.assertIsNone(blueprint.validate())
            for operation in ("on", "off", "brightness", "effect"):
                with self.subTest(path=path, operation=operation):
                    config = {"lights": ["light.choinka", "light.okno"]}
                    if "operation" in blueprint.inputs:
                        config["operation"] = operation
                    inputs = BlueprintInputs(blueprint, {"use_blueprint": {"path": str(path), "input": config}})
                    inputs.validate()
                    substituted = inputs.async_substitute()
                    PLATFORM_SCHEMA(substituted)
