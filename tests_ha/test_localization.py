import json
from pathlib import Path
from string import Formatter
import unittest

from custom_components.illumination_ble.i18n import LOCALIZATIONS, strings
from custom_components.illumination_ble.const import EFFECTS, LEGACY_EFFECTS
from custom_components.illumination_ble.dashboard import build_dashboard

ROOT = Path("custom_components/illumination_ble")

def leaves(data, prefix=""):
    result = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        result.update(leaves(value, path) if isinstance(value, dict) else {path: value})
    return result

class LocalizationTests(unittest.TestCase):
    def test_all_languages_complete_and_placeholders_match(self):
        expected = leaves(LOCALIZATIONS["en"])
        for language in ("en", "pl", "de", "es"):
            actual = leaves(LOCALIZATIONS[language])
            self.assertEqual(set(actual), set(expected))
            for key, value in actual.items():
                self.assertTrue(value.strip(), (language, key))
                placeholders = lambda text: {field for _, field, _, _ in Formatter().parse(text) if field}
                self.assertEqual(placeholders(value), placeholders(expected[key]), (language, key))

    def test_native_ha_translations_include_all_effects_and_speed(self):
        expected = json.loads((ROOT / "translations/en.json").read_text())
        for language in LOCALIZATIONS:
            data = json.loads((ROOT / f"translations/{language}.json").read_text())
            self.assertEqual(set(leaves(data)), set(leaves(expected)))
            self.assertEqual(set(data["entity"]["light"]["lights"]["state_attributes"]["effect"]["state"]), {"off", *EFFECTS})
            self.assertEqual(data["entity"]["select"]["speed"]["name"], strings(language)["card"]["speed"])

    def test_regional_languages_and_english_fallback(self):
        for language in ("de-DE", "es_MX", "pl-PL", "en-GB"):
            self.assertEqual(strings(language), strings(language[:2]))
        self.assertEqual(strings("fr"), strings("en"))
        self.assertEqual(strings(), strings("en"))
        self.assertEqual(strings(None), strings("en"))
        self.assertEqual(strings(""), strings("en"))

    def test_dashboard_uses_dynamic_header_and_footer_in_every_language(self):
        for language in LOCALIZATIONS:
            config = build_dashboard([], language)
            self.assertEqual(config["title"], strings(language)["dashboard"]["title"])
            cards = config["views"][0]["cards"]
            self.assertEqual(cards[0], {"type": "custom:illumination-dashboard-text", "variant": "header"})
            self.assertEqual(cards[-1]["variant"], "footer")

    def test_effect_numbers_do_not_change_between_languages(self):
        self.assertEqual(list(EFFECTS.values()), list(LEGACY_EFFECTS.values()))
