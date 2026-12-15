"""Validate a stable release tag and extract its changelog without publishing."""

import argparse
import ast
import json
from pathlib import Path
import re
import tomllib


def release_notes(root, tag):
    if not re.fullmatch(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", tag):
        raise ValueError("Release tag must use the stable vMAJOR.MINOR.PATCH format")
    version = tag[1:]
    component = root / "custom_components/illumination_ble"
    manifest = json.loads((component / "manifest.json").read_text())
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    if manifest["version"] != version or project["version"] != version:
        raise ValueError("Tag, manifest.json and pyproject.toml versions must match")
    dashboard = ast.parse((component / "dashboard.py").read_text())
    urls = [ast.literal_eval(node.value) for node in dashboard.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "CARD_URL" for target in node.targets)]
    if urls != [f"/illumination_ble/illumination-light-card.js?v={version}"]:
        raise ValueError("Update the card resource URL to the release version")
    changelog = (root / "CHANGELOG.md").read_text()
    section = re.search(rf"^## {re.escape(version)}\s*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if section is None or not section[1].strip():
        raise ValueError(f"Missing changelog notes for {version}")
    return section[1].strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--notes-file", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        notes = release_notes(root, args.tag)
    except ValueError as exc:
        parser.error(str(exc))
    if args.notes_file:
        args.notes_file.write_text(notes)
    print(f"Release {args.tag}: version, frontend resource and changelog match")


if __name__ == "__main__":
    main()
