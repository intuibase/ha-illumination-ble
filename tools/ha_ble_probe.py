"""Read a specified light from inside HA's container, using HA's installed Bleak.

docker exec -i HA_CONTAINER python - MAC < tools/ha_ble_probe.py
This is a read-only transport check; no clock or light settings are changed.
"""

import asyncio
from dataclasses import asdict
import json
import sys

sys.path.insert(0, "/config")
from bleak import BleakScanner
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from custom_components.illumination_ble._vendor.illumination_ble import IlluminationClient


async def main(address):
    device = await BleakScanner.find_device_by_address(address, timeout=15)
    if device is None:
        raise SystemExit("Light not visible from HA's container")
    client = await establish_connection(BleakClientWithServiceCache, device, device.name or address)
    async with IlluminationClient(client=client, timeout=8) as lamp:
        await lamp.read_version()
        print(json.dumps({"device": device.name, "state": asdict(await lamp.refresh())}, indent=2))


asyncio.run(main(sys.argv[1]))
