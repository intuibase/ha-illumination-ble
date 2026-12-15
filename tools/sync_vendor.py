"""Copy the tested library into the installable HA integration, without PyPI."""

from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
target = root / "custom_components/illumination_ble/_vendor/illumination_ble"
target.mkdir(parents=True, exist_ok=True)
for name in ("__init__.py", "client.py", "protocol.py"):
    shutil.copyfile(root / "src/illumination_ble" / name, target / name)
(target.parent / "__init__.py").write_text('"""Vendored local library. Regenerate with tools/sync_vendor.py."""\n')
license_path = root / "LICENSE"
if license_path.exists():
    shutil.copyfile(license_path, root / "custom_components/illumination_ble/LICENSE")
