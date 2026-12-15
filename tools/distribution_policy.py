"""Keep private instructions and Android application materials out of releases."""

from pathlib import PurePosixPath

PROJECT_IMAGES = {
    "custom_components/illumination_ble/brand/icon.png",
    "custom_components/illumination_ble/brand/icon@2x.png",
    "docs/card-preview.png",
    "docs/jumi-controller.jpg",
    "docs/jumi-controller-label.jpg",
}
ANDROID_SUFFIXES = {".apk", ".aab", ".apks", ".xapk", ".dex", ".smali", ".jar", ".class", ".ttf", ".otf"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}


def assert_publishable(paths):
    for name in paths:
        path = PurePosixPath(name)
        private_or_android = (
            path.name in {"AGENTS.md", "AndroidManifest.xml", "apktool.yml"}
            or ".paplo" in path.parts
            or path.suffix.lower() in ANDROID_SUFFIXES
            or any(part.startswith(("smali", "IIllumination_")) for part in path.parts)
        )
        if private_or_android:
            raise ValueError(f"Not allowed in the public distribution: {name}")
        if path.suffix.lower() in IMAGE_SUFFIXES and path.as_posix() not in PROJECT_IMAGES:
            raise ValueError(f"Unreviewed image in the public distribution: {name}")
