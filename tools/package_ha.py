"""Build a portable HA archive without the original APK or device logs."""

from pathlib import Path
import json
from zipfile import ZipFile, ZIP_DEFLATED
from distribution_policy import assert_publishable

root = Path(__file__).resolve().parents[1]
version = json.loads((root / "custom_components/illumination_ble/manifest.json").read_text())["version"]
output = root / f"dist/illumination_ble-ha-{version}.zip"
output.parent.mkdir(exist_ok=True)
files = []
for folder in ("custom_components/illumination_ble", "blueprints/automation/illumination_ble"):
    files.extend(path for path in sorted((root / folder).rglob("*"))
                 if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc")
files.extend(root / name for name in (
    "README.md", "src/illumination_ble/README.md", "docs/card-preview.png", "docs/card-preview.html",
    "docs/jumi-controller.jpg", "docs/jumi-controller-label.jpg", "LICENSE", "hacs.json"))
assert_publishable(path.relative_to(root).as_posix() for path in files)
with ZipFile(output, "w", ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, path.relative_to(root))
print(output)
