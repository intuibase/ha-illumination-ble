"""Wire format recovered from the supplied Android APK; no Bluetooth I/O."""

from dataclasses import dataclass
from enum import IntEnum
import math
import struct

SERVICE_UUID = "0000ff00-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000ff01-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000ff02-0000-1000-8000-00805f9b34fb"
BRIGHTNESS_MAX = 32640


class MessageType(IntEnum):
    GET = 0xE0
    SET = 0xE1
    SET_NO_ACK = 0xE2
    STATUS = 0xE3
    INDICATION = 0xE4
    CONFIRM = 0xE5


class Attribute(IntEnum):
    POWER = 0x0100
    BRIGHTNESS = 0x0121
    WORKING_MODE = 0xF001
    EFFECT = 0xF004
    SCHEDULER = 0xF011
    TIME = 0xF01F
    VERSION = 0xFF01
    SCHEDULER_UPLOAD = 0xFF12


class Effect(IntEnum):
    COMBINATION = 1
    WAVES = 2
    SEQUENTIAL = 3
    SLOW_GLOW = 4
    CHASING = 5
    SLOW_FADE = 6
    TWINKLE = 7
    STEADY = 8


class WorkingMode(IntEnum):
    EFFECT = 1
    BRIGHTNESS = 2


class ProtocolError(ValueError):
    """Invalid or incomplete device message."""


@dataclass(frozen=True)
class Packet:
    kind: MessageType
    tid: int
    attribute: int
    payload: bytes = b""

    def to_bytes(self) -> bytes:
        return struct.pack("<BBBBH", self.kind, 0x11, 0x02, self.tid, self.attribute) + self.payload


def decode(data: bytes | bytearray) -> Packet:
    if len(data) < 6 or data[1:3] != b"\x11\x02":
        raise ProtocolError("Expected at least 6 bytes and vendor header 11 02")
    try:
        kind = MessageType(data[0])
    except ValueError as exc:
        raise ProtocolError(f"Unknown message type: {data[0]:02x}") from exc
    return Packet(kind, data[3], int.from_bytes(data[4:6], "little"), bytes(data[6:]))


def get(attribute: Attribute, *, tid: int = 1) -> Packet:
    return Packet(MessageType.GET, tid, attribute)


def set_power(on: bool) -> Packet:
    if not isinstance(on, bool):
        raise ValueError("on must be bool")
    return Packet(MessageType.SET, 1, Attribute.POWER, bytes([on]))


def set_brightness(level: float) -> Packet:
    """level is 0.0..1.0; the APK truncates rather than rounds."""
    if not math.isfinite(level) or not 0 <= level <= 1:
        raise ValueError("brightness must be finite and between 0.0 and 1.0")
    return Packet(MessageType.SET, 1, Attribute.BRIGHTNESS, struct.pack("<H", int(level * BRIGHTNESS_MAX)))


def set_effect(effect: int, speed: int = 2) -> Packet:
    if isinstance(effect, bool) or not isinstance(effect, int) or not 0 <= effect <= 8:
        raise ValueError("effect must be an integer from 0 to 8 (0 is undocumented)")
    if isinstance(speed, bool) or not isinstance(speed, int) or not 1 <= speed <= 3:
        raise ValueError("speed must be 1, 2 or 3")
    return Packet(MessageType.SET, 1, Attribute.EFFECT, bytes([effect, speed]))


def set_working_mode(mode: WorkingMode) -> Packet:
    return Packet(MessageType.SET, 1, Attribute.WORKING_MODE, bytes([WorkingMode(mode)]))


@dataclass(frozen=True)
class LightState:
    """None means not yet read. Brightness and effect are separate device modes."""

    power: bool | None = None
    brightness: float | None = None
    working_mode: WorkingMode | None = None
    effect: int | None = None
    speed: int | None = None
    version: str | None = None


def state_changes(packet: Packet) -> dict:
    """Parse known fields, requiring complete payloads before changing state."""
    if packet.kind not in (MessageType.STATUS, MessageType.INDICATION):
        return {}
    p = packet.payload
    attr = packet.attribute
    sizes = {Attribute.POWER: 1, Attribute.BRIGHTNESS: 2, Attribute.WORKING_MODE: 1,
             Attribute.EFFECT: 2, Attribute.TIME: 8, Attribute.VERSION: 3,
             Attribute.SCHEDULER_UPLOAD: 3}
    if attr not in sizes:
        return {}
    if len(p) < sizes[attr]:
        raise ProtocolError(f"Truncated payload for {attr:04x}: {p.hex()}")

    def power(value: int) -> bool:
        if value not in (0, 1):
            raise ProtocolError(f"Invalid power: {value}")
        return bool(value)

    def mode(value: int) -> WorkingMode:
        try:
            return WorkingMode(value)
        except ValueError as exc:
            raise ProtocolError(f"Invalid working mode: {value}") from exc

    def effect(value: int, speed: int) -> dict:
        if not 0 <= value <= 8 or not 1 <= speed <= 3:
            raise ProtocolError(f"Invalid effect/speed: {value}/{speed}")
        return {"effect": value, "speed": speed}

    def brightness(value: bytes) -> float:
        return min(int.from_bytes(value, "little") / BRIGHTNESS_MAX, 1.0)

    if attr == Attribute.POWER or attr == Attribute.SCHEDULER_UPLOAD:
        return {"power": power(p[0])}
    if attr == Attribute.BRIGHTNESS:
        return {"brightness": brightness(p[:2])}
    if attr == Attribute.WORKING_MODE:
        return {"working_mode": mode(p[0])}
    if attr == Attribute.EFFECT:
        return effect(p[0], p[1])
    if attr == Attribute.VERSION:
        version = ".".join(str(n) for n in p[:3])
        if len(p) == 4:
            raise ProtocolError("Incomplete extended firmware version")
        if len(p) >= 5:
            suffix = {0x61: "a", 0x62: "b", 0x63: "c"}.get(p[3])
            if suffix is None:
                raise ProtocolError(f"Unknown firmware build status: {p[3]}")
            version += f"{suffix}{p[4]}"
        return {"version": version}
    # TIME replies contain a packed state snapshot, not an hour/minute echo.
    return {"power": power(p[0] & 15), "working_mode": mode(p[0] >> 4),
            "brightness": brightness(p[1:3]), **effect(p[3] & 15, p[3] >> 4)}
