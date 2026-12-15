from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from custom_components.illumination_ble.blueprints import _install


class BlueprintInstallTests(unittest.TestCase):
    def test_installs_updates_and_preserves_user_modifications(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            source.mkdir()
            destination = Path(folder) / "installed"
            (source / "schedule.yaml").write_text("version one")
            known, protected = _install(source, destination, {})
            self.assertFalse(protected)
            self.assertEqual((destination / "schedule.yaml").read_text(), "version one")
            (source / "schedule.yaml").write_text("version two")
            known, protected = _install(source, destination, known)
            self.assertFalse(protected)
            self.assertEqual((destination / "schedule.yaml").read_text(), "version two")
            (destination / "schedule.yaml").write_text("user changes")
            (source / "schedule.yaml").write_text("version three")
            known, protected = _install(source, destination, known)
            self.assertEqual(protected, ["schedule.yaml"])
            self.assertEqual((destination / "schedule.yaml").read_text(), "user changes")

    def test_matching_manual_install_gets_registered_without_rewriting(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            source.mkdir()
            destination = Path(folder) / "installed"
            destination.mkdir()
            for path in (source, destination):
                (path / "schedule.yaml").write_bytes(b"same content")
            known, protected = _install(source, destination, {})
            self.assertFalse(protected)
            self.assertEqual(known["schedule.yaml"], sha256(b"same content").hexdigest())
