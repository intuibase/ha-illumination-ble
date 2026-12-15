"""Generate labeled EN/DE/ES blueprints, keeping existing Polish file paths."""
import json
from pathlib import Path
import re
from translations_source import LOCALIZATIONS

root = Path(__file__).resolve().parents[1] / "blueprints/automation/illumination_ble"
quote = lambda value: json.dumps(value, ensure_ascii=False)
for language in ("en", "de", "es"):
    locale = LOCALIZATIONS[language]
    b = locale["blueprint"]
    for kind in ("schedule", "action_at_time"):
        source = (root / f"{kind}.yaml").read_text()
        title_key = "schedule_title" if kind == "schedule" else "action_title"
        desc_key = "schedule_description" if kind == "schedule" else "action_description"
        source = re.sub(r"(?m)^  name:.*$", "  name: " + quote(f"{b[title_key]} [{language.upper()}]"), source, count=1)
        source = re.sub(r"  description: >-\n(?:    [^\n]*\n)+", "  description: " + quote(b[desc_key]) + "\n", source, count=1)
        names = {"Zestawy lampek": "lights", "Godzina włączenia": "on_time", "Godzina wyłączenia": "off_time",
                 "Nastrój": "mode", "Jasność": "brightness", "Godzina zmiany": "at", "Co zrobić": "operation", "Efekt": "effect"}
        for original, key in names.items():
            source = source.replace(f"      name: {original}\n", f"      name: {quote(b[key])}\n")
        source = re.sub(r"(?m)^      description:.*jasności.*$", "      description: " + quote(b["brightness_description"]), source)
        source = re.sub(r"(?m)^      description:.*Używana dla.*$", "      description: " + quote(b["brightness_description"]), source)
        source = re.sub(r"(?m)^      description:.*Używany dla.*$", "      description: " + quote(b["effect_description"]), source)
        for original, key in {"Włącz": "on", "Wyłącz": "off", "Ustaw jasność": "set_brightness", "Wybierz efekt": "set_effect"}.items():
            source = source.replace(f"            - label: {original}\n", f"            - label: {quote(b[key])}\n")
        effects = {key: value for key, value in locale["effects"].items() if kind == "schedule" or key != "off"}
        options = "".join(f"            - label: {quote(label)}\n              value: {quote(key)}\n" for key, label in effects.items())
        if kind == "schedule":
            source = re.sub(r"(    mode:.*?          options:\n).*?(?=    brightness:)", lambda m: m[1] + options, source, flags=re.DOTALL)
        else:
            source = source.replace('default: "Stałe"', 'default: "steady"')
            source = re.sub(r"(    effect:.*?          options:\n).*?(?=triggers:)", lambda m: m[1] + options, source, flags=re.DOTALL)
        (root / f"{kind}_{language}.yaml").write_text(source)
