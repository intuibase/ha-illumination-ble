"""Check failures that must prevent publishing an inconsistent release."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from check_release import release_notes
from distribution_policy import assert_publishable


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.component = self.root / "custom_components/illumination_ble"
        self.component.mkdir(parents=True)
        (self.component / "manifest.json").write_text(json.dumps({"version": "1.2.3"}))
        (self.root / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
        (self.component / "dashboard.py").write_text('CARD_URL = "/illumination_ble/illumination-light-card.js?v=1.2.3"\n')
        (self.root / "CHANGELOG.md").write_text('# Changelog\n\n## 1.2.3\n\n- This release.\n\n## 1.2.2\n\n- Old release.\n')

    def test_extracts_only_matching_release_notes(self):
        self.assertEqual(release_notes(self.root, "v1.2.3"), "- This release.\n")

    def test_rejects_nonstable_or_malformed_tags(self):
        for tag in ("1.2.3", "v1.2", "v1.2.3-beta1", "v01.2.3", "v1.2.3\n"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release_notes(self.root, tag)

    def test_rejects_manifest_or_python_version_mismatch(self):
        for file in (self.component / "manifest.json", self.root / "pyproject.toml"):
            original = file.read_text()
            file.write_text(original.replace("1.2.3", "1.2.4"))
            with self.subTest(file=file.name), self.assertRaisesRegex(ValueError, "versions must match"):
                release_notes(self.root, "v1.2.3")
            file.write_text(original)

    def test_rejects_stale_frontend_resource(self):
        file = self.component / "dashboard.py"
        file.write_text(file.read_text().replace("1.2.3", "1.2.2"))
        with self.assertRaisesRegex(ValueError, "resource URL"):
            release_notes(self.root, "v1.2.3")

    def test_rejects_missing_or_empty_changelog(self):
        for text in ("# Changelog\n## 1.2.2\n- Older\n", "# Changelog\n## 1.2.3\n\n## 1.2.2\n- Older\n"):
            (self.root / "CHANGELOG.md").write_text(text)
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "changelog"):
                release_notes(self.root, "v1.2.3")

    def test_rejects_private_instructions_and_android_materials(self):
        for path in ("AGENTS.md", "docs/AGENTS.md", ".paplo/protocol.md", "docs/.paplo/local.md",
                     "original.apk", "classes.dex", "Example.smali",
                     "assets/original.ttf", "decompiled/AndroidManifest.xml", "smali/Foo.txt",
                     "docs/ct_1.png", "IIllumination_1.0.2_apkcombo.com/res/values/strings.xml"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                assert_publishable([path])

    def test_accepts_project_sources_and_user_hardware_photos(self):
        assert_publishable(["README.md", "custom_components/illumination_ble/light.py",
                            "custom_components/illumination_ble/brand/icon.png",
                            "docs/card-preview.png", "docs/jumi-controller.jpg",
                            "docs/jumi-controller-label.jpg"])


if __name__ == "__main__":
    unittest.main()
