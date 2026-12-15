"""Run: python examples/control.py AA:BB:CC:DD:EE:FF (use your light's address)."""

import asyncio
import sys

from bleak import BleakScanner
from illumination_ble import Effect, IlluminationClient


async def main(address: str) -> None:
    device = await BleakScanner.find_device_by_address(address)
    if device is None:
        raise SystemExit("Light not found")
    async with IlluminationClient(device) as lamp:
        print(await lamp.refresh())
        await lamp.turn_on()
        await lamp.set_effect(Effect.STEADY)
        print(await lamp.refresh())


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
