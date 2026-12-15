"""Install the custom component and blueprints into a chosen HA config folder."""

import argparse
from datetime import datetime
from pathlib import Path
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("config", type=Path, help="Home Assistant config directory")
parser.add_argument("--update", action="store_true", help="Back up and update an existing installation")
parser.add_argument("--docker-bluetooth", action="store_true", help="Add a read-only D-Bus volume to the adjacent Compose file")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
config = args.config.resolve()
if not (config / "configuration.yaml").is_file():
    parser.error("The target must be an existing HA config directory with configuration.yaml")
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
copies = [(root / "custom_components/illumination_ble", config / "custom_components/illumination_ble"),
          (root / "blueprints/automation/illumination_ble", config / "blueprints/automation/illumination_ble")]
for source, target in copies:
    if target.is_symlink():
        parser.error(f"Refusing a symbolic-link target: {target}")
    if target.exists() and not args.update:
        parser.error(f"Already exists: {target}. Use --update to back it up and replace files.")
compose = config.parent / "docker-compose.yml"
updated_compose = None
if args.docker_bluetooth:
    content = compose.read_text()
    if "/run/dbus:/run/dbus" not in content:
        anchor = "      - /etc/localtime:/etc/localtime:ro"
        if content.count(anchor) != 1:
            parser.error("Compose layout differs; add /run/dbus:/run/dbus:ro to the HA volumes manually")
        updated_compose = content.replace(anchor, anchor + "\n      - /run/dbus:/run/dbus:ro")
for source, target in copies:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        backup = root / "logs" / "install-backups" / stamp / target.parent.name / target.name
        shutil.copytree(target, backup)
        print(f"Backup: {backup}")
    shutil.copytree(source, target, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"Installed: {target}")
if updated_compose is not None:
    backup = compose.with_name(f"docker-compose.yml.before-illumination-{stamp}")
    shutil.copy2(compose, backup)
    compose.write_text(updated_compose)
    print(f"Added read-only D-Bus volume. Backup: {backup}")
print("Restart/recreate HA, add I Illumination, select the light sets and dashboard option.")
