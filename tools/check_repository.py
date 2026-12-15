"""Offline checks for a self-contained HACS integration and synchronized copies."""

import json
from pathlib import Path
import subprocess
from distribution_policy import assert_publishable
from translations_source import LOCALIZATIONS

root = Path(__file__).resolve().parents[1]
component = root / "custom_components/illumination_ble"
public_files = subprocess.check_output(
    ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=root
).decode().split("\0")
assert_publishable(name for name in public_files if name)
manifest = json.loads((component / "manifest.json").read_text())
for key in ("domain", "name", "version", "documentation", "issue_tracker", "codeowners"):
    assert manifest.get(key), f"Missing manifest field: {key}"
assert manifest["domain"] == component.name
assert json.loads((root / "hacs.json").read_text())["name"]
assert (component / "brand/icon.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
assert (root / "LICENSE").read_text().startswith("MIT License")
for name in ("__init__.py", "client.py", "protocol.py"):
    assert (root / "src/illumination_ble" / name).read_bytes() == (component / "_vendor/illumination_ble" / name).read_bytes(), f"Run tools/sync_vendor.py: {name}"
for path in (root / "blueprints/automation/illumination_ble").glob("*.yaml"):
    assert path.read_bytes() == (component / "blueprint_templates" / path.name).read_bytes(), f"Run tools/sync_blueprints.py: {path.name}"
for path in (component / "translations").glob("*.json"):
    json.loads(path.read_text())
assert json.loads((component / "locales.json").read_text()) == LOCALIZATIONS, "Run tools/build_translations.py"
for language in LOCALIZATIONS:
    assert (component / "translations" / f"{language}.json").is_file()
assert (component / "strings.json").read_bytes() == (component / "translations/en.json").read_bytes()
embedded = "const LOCALIZATIONS = " + json.dumps(LOCALIZATIONS, ensure_ascii=False, separators=(",", ":")) + ";"
assert embedded in (component / "www/illumination-light-card.js").read_text(), "Run tools/build_translations.py"
assert len([p for p in (root / "custom_components").iterdir() if p.is_dir() and p.name != "__pycache__"]) == 1
print("HACS structure, manifest, license, brand and bundled files: OK")
