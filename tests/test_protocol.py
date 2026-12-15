import unittest

from illumination_ble import protocol as p


class ProtocolTests(unittest.TestCase):
    def test_apk_command_vectors(self):
        vectors = [
            (p.get(p.Attribute.POWER), "e0 11 02 01 00 01"),
            (p.set_power(True), "e1 11 02 01 00 01 01"),
            (p.set_power(False), "e1 11 02 01 00 01 00"),
            (p.set_brightness(1), "e1 11 02 01 21 01 80 7f"),
            (p.set_brightness(0.5), "e1 11 02 01 21 01 c0 3f"),
            (p.set_brightness(0), "e1 11 02 01 21 01 00 00"),
            (p.set_effect(p.Effect.STEADY, 2), "e1 11 02 01 04 f0 08 02"),
            (p.set_working_mode(p.WorkingMode.BRIGHTNESS), "e1 11 02 01 01 f0 02"),
        ]
        for packet, expected in vectors:
            with self.subTest(expected=expected):
                self.assertEqual(packet.to_bytes(), bytes.fromhex(expected))
                self.assertEqual(p.decode(packet.to_bytes()), packet)

    def test_state_snapshot(self):
        packet = p.decode(bytes.fromhex("e3 11 02 01 1f f0 21 c0 3f 28 ff ff ff ff"))
        self.assertEqual(p.state_changes(packet), {
            "power": True, "working_mode": p.WorkingMode.BRIGHTNESS,
            "brightness": 0.5, "effect": 8, "speed": 2})

    def test_version(self):
        self.assertEqual(p.state_changes(p.decode(bytes.fromhex("e3 11 02 01 01 ff 01 02 03 62 04"))),
                         {"version": "1.2.3b4"})

    def test_read_brightness_does_not_infer_power(self):
        self.assertEqual(p.state_changes(p.decode(bytes.fromhex("e3 11 02 01 21 01 80 7f"))),
                         {"brightness": 1})

    def test_reject_bad_frames(self):
        for data in (b"", b"\xe3\x11", bytes.fromhex("e3 00 02 01 00 01"),
                     bytes.fromhex("ff 11 02 01 00 01")):
            with self.subTest(data=data), self.assertRaises(p.ProtocolError):
                p.decode(data)
        for data in ("e3 11 02 01 21 01 80", "e3 11 02 01 00 01 02",
                     "e3 11 02 01 04 f0 09 02", "e3 11 02 01 04 f0 08 00",
                     "e3 11 02 01 01 f0 03", "e3 11 02 01 1f f0 21"):
            with self.subTest(data=data), self.assertRaises(p.ProtocolError):
                p.state_changes(p.decode(bytes.fromhex(data)))

    def test_validate_inputs(self):
        for level in (-0.1, 1.1, float("nan"), float("inf")):
            with self.subTest(level=level), self.assertRaises(ValueError):
                p.set_brightness(level)
        for effect, speed in ((-1, 2), (9, 2), (1, 0), (1, 4), (True, 1), (1.5, 2)):
            with self.subTest(effect=effect, speed=speed), self.assertRaises(ValueError):
                p.set_effect(effect, speed)
