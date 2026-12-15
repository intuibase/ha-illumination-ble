"""Bundle automation templates so HACS installs contain all required files."""

from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
target = root / "custom_components/illumination_ble/blueprint_templates"
target.mkdir(parents=True, exist_ok=True)
for path in (root / "blueprints/automation/illumination_ble").glob("*.yaml"):
    shutil.copyfile(path, target / path.name)
