"""Control a specified light and restore its settings, recording each readback.

Run only against your own light: python examples/hardware_smoke.py ADDRESS
The test deliberately changes power, brightness, and effects for a few seconds.
It does not change the device clock or timers.
"""

import asyncio
from dataclasses import asdict
from datetime import datetime
import json
import logging
from pathlib import Path
import sys

from bleak import BleakScanner
from illumination_ble import Effect, IlluminationClient


async def main(address: str) -> None:
    device = await BleakScanner.find_device_by_address(address, timeout=15)
    if device is None:
        raise SystemExit("Light not found")
    report = {"device": device.name, "address": device.address,
              "timestamp": datetime.now().astimezone().isoformat(), "steps": []}
    async with IlluminationClient(device, timeout=10) as lamp:
        await lamp.read_version()
        original = await lamp.refresh()
        report["original"] = asdict(original)
        try:
            for name, operation in (
                ("off", lamp.turn_off),
                ("on", lamp.turn_on),
                ("brightness_50_percent", lambda: lamp.set_brightness(0.5)),
                ("waves_speed_1", lambda: lamp.set_effect(Effect.WAVES, 1)),
                ("steady_speed_2", lambda: lamp.set_effect(Effect.STEADY, 2)),
            ):
                await operation()
                await asyncio.sleep(2)
                state = asdict(await lamp.refresh())
                report["steps"].append({"action": name, "readback": state})
                print(name, json.dumps(state), flush=True)
        finally:
            try:
                if not lamp.is_connected:
                    await lamp.connect()
                await lamp.set_effect(original.effect, original.speed)
                await lamp.set_brightness(original.brightness)
                await lamp.set_working_mode(original.working_mode)
                if original.power:
                    await lamp.turn_on()
                else:
                    await lamp.turn_off()
                report["restored"] = asdict(await lamp.refresh())
                report["restore_matches"] = report["restored"] == report["original"]
                print("restored", json.dumps(report["restored"]), flush=True)
            finally:
                Path("logs").mkdir(exist_ok=True)
                Path("logs/hardware-smoke.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("illumination_ble").setLevel(logging.DEBUG)
    asyncio.run(main(sys.argv[1]))
