# illumination_ble

An asynchronous Python library for controlling lights through a local
Bluetooth LE attribute protocol. It provides discovery, power, brightness,
effects, speed, firmware version and state readback.

The [Home Assistant integration](../../README.md) uses a bundled copy of this
library. The protocol implementation is shared with the standalone Python API
and CLI.

## Installation

Requires **Python 3.11 or newer** and **Bleak**. From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

## Discovery and connection

`discover()` returns `(BLEDevice, AdvertisementData)` pairs advertising the
service UUID listed below. Use the address to identify a device and its name
for display.

```python
import asyncio
from illumination_ble import discover

async def main():
    for device, advertisement in await discover(timeout=10):
        print(device.address, advertisement.local_name or device.name)

asyncio.run(main())
```

Pass your device's address or a `BLEDevice` to `IlluminationClient`:

```python
import asyncio
from illumination_ble import Effect, IlluminationClient

async def main():
    async with IlluminationClient("AA:BB:CC:DD:EE:FF", timeout=8) as light:
        print(await light.read_version())
        await light.turn_on()
        await light.set_effect(Effect.WAVES, speed=2)
        print(await light.refresh())

asyncio.run(main())
```

Replace the example address with the address returned by discovery.
The context manager connects, subscribes to notifications and disconnects on
exit. To supply an existing Bleak client, use
`IlluminationClient(client=bleak_client, timeout=8)`. The context manager also
disconnects a supplied client on exit.

## API reference

Except for `subscribe()` and the properties, the methods below are asynchronous.

| Method or property | Behavior |
| --- | --- |
| `connect()` / `disconnect()` | Open or close a session explicitly. |
| `is_connected` | Whether the transport and notification subscription are ready. |
| `read_version()` | Read and return the firmware version string. |
| `refresh()` | Read working mode, brightness, effect/speed and power; return `LightState`. |
| `turn_on()` / `turn_off()` | Set power independently of brightness. |
| `set_brightness(level)` | Set a normalized level from `0.0` to `1.0`; switch to brightness mode. |
| `set_effect(effect, speed=2)` | Select an `Effect` or effect number and a speed from `1` to `3`; switch to effect mode. |
| `set_working_mode(mode)` | Select `WorkingMode.EFFECT` or `WorkingMode.BRIGHTNESS`. |
| `sync_time(now=None)` | Set the device's hour, minute and second; default to the current local time. |
| `read_attribute(attribute)` | Send a GET for an `Attribute` and return the response `Packet`. |
| `state` | Latest `LightState` snapshot received in this session. |
| `subscribe(callback)` | Register a synchronous state callback and return an unsubscribe function. |

Brightness and effects are separate modes. Setting brightness replaces an
active effect. Setting an effect replaces brightness-control mode.
Read `power` independently; a brightness value does not determine the power state.

`state` is a cache, not a live query. Call `refresh()` after a command to read
back the complete state. Connecting starts a new cache with unknown fields.
`refresh()` does not read the firmware version; call `read_version()` separately.

The library changes the device clock only when `sync_time()` is called.
Changing the clock can affect schedules stored on the device.

### State

`LightState` is an immutable dataclass. Each field is `None` until it is read
or received in a notification.

| Field | Value |
| --- | --- |
| `power` | `True` or `False`. |
| `brightness` | Normalized float, `0.0`–`1.0`. |
| `working_mode` | `WorkingMode.EFFECT` (`1`) or `WorkingMode.BRIGHTNESS` (`2`). |
| `effect` | Effect number; see the table below. |
| `speed` | `1`, `2` or `3`. |
| `version` | Firmware version string, such as `1.0.3`. |

Subscribe while a session is open:

```python
unsubscribe = light.subscribe(lambda state: print(state))
await light.refresh()
# Keep the session open to receive further notifications.
unsubscribe()
```

### Effects and speeds

| Number | Enum | Effect |
| --- | --- | --- |
| `1` | `Effect.COMBINATION` | Combination |
| `2` | `Effect.WAVES` | Waves |
| `3` | `Effect.SEQUENTIAL` | Sequential |
| `4` | `Effect.SLOW_GLOW` | Slow glow |
| `5` | `Effect.CHASING` | Chasing |
| `6` | `Effect.SLOW_FADE` | Slow fade |
| `7` | `Effect.TWINKLE` | Twinkle |
| `8` | `Effect.STEADY` | Steady |

Effect `0` may appear in device state but is not a named effect. Use the power
methods to turn the lights off.

| Speed value | Playback speed |
| --- | --- |
| `1` | `0.5×` |
| `2` | `1×` |
| `3` | `2×` |

## BLE protocol

### GATT service and characteristics

| Role | UUID |
| --- | --- |
| Service | `0000ff00-0000-1000-8000-00805f9b34fb` |
| Notifications | `0000ff01-0000-1000-8000-00805f9b34fb` |
| Command writes | `0000ff02-0000-1000-8000-00805f9b34fb` |

Subscribe to FF01 before sending commands to FF02. The client uses GATT writes
with a response when supported, otherwise writes without a response.
Protocol replies arrive through FF01 independently of GATT write acknowledgements.

### Frame layout

```text
TYPE 11 02 TID ATTR_LO ATTR_HI [PAYLOAD...]
```

| Byte offset | Size | Meaning |
| --- | --- | --- |
| `0` | 1 | Message type. |
| `1`–`2` | 2 | Constant header: `11 02`. |
| `3` | 1 | Transaction identifier (TID). |
| `4`–`5` | 2 | Attribute identifier, little-endian. |
| `6` onward | Variable | Attribute payload. |

Multi-byte integers are little-endian. This frame layer has no separate length
or checksum field. The client uses TID `01` for requests and serializes them.

| Type | Meaning |
| --- | --- |
| `E0` | GET attribute. |
| `E1` | SET attribute with a protocol reply. |
| `E2` | SET attribute without a protocol reply. |
| `E3` | Status or request response. |
| `E4` | Unsolicited indication. |
| `E5` | Defined confirmation type; not used by the client's indication handler. |

The client matches an E3 reply to the pending request by attribute and TID.
For an E4 indication, it sends an E0 frame with the indication's TID and
attribute, then applies the indicated state update.

### Attributes

| Identifier | Attribute | Payload |
| --- | --- | --- |
| `0100` | Power | One byte: `00` off, `01` on. |
| `0121` | Brightness | Unsigned 16-bit value, `0`–`32640` (`0x7F80`). |
| `F001` | Working mode | One byte: `01` effect, `02` brightness. |
| `F004` | Effect and speed | Two bytes: effect number, then speed value. |
| `F01F` | Clock / combined state | SET: hour, minute, second. Status: packed state described below. |
| `FF01` | Firmware version | Major, minor and patch bytes; optionally a build suffix and number. |

Brightness conversion:

```text
wire_value = int(level * 32640)
level = min(wire_value / 32640, 1.0)
```

The conversion to the wire value truncates rather than rounds.
For example, `0.5` becomes `16320`, encoded as `C0 3F`.

A three-byte firmware payload `01 00 03` becomes `1.0.3`. An extended payload
adds an ASCII `a`, `b` or `c` byte followed by a build-number byte, for example
`01 00 03 62 02` becomes `1.0.3b2`.

Additional attribute identifiers are `F011` for device schedules and `FF12`
for schedule-related status. The high-level API does not expose schedule
editing. For FF12, the state parser reads the first payload byte as power
and requires at least three payload bytes.

### Combined state response

An F01F status payload contains at least eight bytes:

| Payload offset | Meaning |
| --- | --- |
| `0` | Power in the low nibble; working mode in the high nibble. |
| `1`–`2` | Brightness as an unsigned 16-bit little-endian value. |
| `3` | Effect in the low nibble; speed in the high nibble. |
| `4`–`7` | Packed device schedule fields; not represented in `LightState`. |

An F01F status response is a state snapshot, not an echo of the three clock
bytes sent by `sync_time()`.

### Frame examples

All values below are hexadecimal bytes:

```text
GET power          e0 11 02 01 00 01
Power on           e1 11 02 01 00 01 01
Power off          e1 11 02 01 00 01 00
Brightness 50%     e1 11 02 01 21 01 c0 3f
Waves, speed 1x    e1 11 02 01 04 f0 02 02
Steady, speed 1x   e1 11 02 01 04 f0 08 02
GET version        e0 11 02 01 01 ff
Version 1.0.3      e3 11 02 01 01 ff 01 00 03
```

The `illumination_ble.protocol` module provides `Packet`, `Attribute`,
`MessageType`, `get()`, `set_power()`, `set_brightness()`, `set_effect()`,
`set_working_mode()`, `decode()` and `state_changes()` for working with frames
without opening a BLE connection.

## Timeouts and errors

The constructor's `timeout` defaults to five seconds per request and covers
both the GATT write and the wait for the protocol reply. A timeout or cancelled
request disconnects the session so a late reply cannot complete a later request
that reuses the same TID. Reconnect before issuing another command.

Invalid arguments or malformed attribute payloads raise `ValueError` or
`ProtocolError`, a `ValueError` subclass. Disconnection and transport failures
can raise `ConnectionError` or Bleak exceptions. Unknown incoming frames are
logged and ignored.

See the [main README](../../README.md#python-api-and-cli) for CLI usage and the
[MIT license](../../LICENSE) for licensing.
