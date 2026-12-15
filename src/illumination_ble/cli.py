"""Command line diagnostics and control for a specified light."""

import argparse
import asyncio
from dataclasses import asdict
import json
import logging

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakError

from .client import IlluminationClient, discover
from .protocol import decode, state_changes


def output(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


async def run(args) -> None:
    if args.command == "decode":
        packet = decode(bytes.fromhex(args.hex))
        output({"kind": packet.kind.name, "tid": packet.tid,
                "attribute": f"{packet.attribute:04x}", "payload": packet.payload.hex(),
                "state": state_changes(packet)})
        return
    if args.command == "scan":
        found = await discover(args.timeout)
        output([{"address": dev.address, "name": adv.local_name or dev.name,
                 "rssi": adv.rssi, "services": adv.service_uuids} for dev, adv in found])
        return
    if not args.address:
        raise ValueError("Use --address MAC for this command")
    device = await BleakScanner.find_device_by_address(args.address, timeout=args.timeout)
    if device is None:
        raise ConnectionError(f"Device {args.address} not found; close the phone app and check range")
    if args.command == "inspect":
        async with BleakClient(device) as client:
            output([{"service": service.uuid, "characteristics": [
                {"uuid": c.uuid, "properties": c.properties} for c in service.characteristics]}
                for service in client.services])
        return
    async with IlluminationClient(device, timeout=args.timeout) as lamp:
        if args.command == "on":
            await lamp.turn_on()
        elif args.command == "off":
            await lamp.turn_off()
        elif args.command == "brightness":
            await lamp.set_brightness(args.percent / 100)
        elif args.command == "effect":
            await lamp.set_effect(args.number, args.speed)
        elif args.command == "sync-time":
            await lamp.sync_time()
        if args.command == "monitor":
            lamp.subscribe(lambda state: output(asdict(state)))
            await lamp.refresh()
            await asyncio.sleep(args.seconds)
        else:
            await lamp.read_version()
            output(asdict(await lamp.refresh()))


def main() -> None:
    parser = argparse.ArgumentParser(description="I Illumination local BLE API")
    parser.add_argument("--address", help="Bluetooth address/UUID of your light")
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--debug", action="store_true", help="Log raw TX/RX frames")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "inspect", "status", "on", "off", "sync-time"):
        commands.add_parser(name)
    brightness = commands.add_parser("brightness", help="Set brightness, 0..100 percent")
    brightness.add_argument("percent", type=float)
    effect = commands.add_parser("effect", help="Set effect 1..8 (0 undocumented)")
    effect.add_argument("number", type=int, choices=range(9))
    effect.add_argument("--speed", type=int, choices=(1, 2, 3), default=2)
    monitor = commands.add_parser("monitor")
    monitor.add_argument("--seconds", type=float, default=30)
    decode_cmd = commands.add_parser("decode", help="Decode an offline hex frame")
    decode_cmd.add_argument("hex")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    logging.getLogger("bleak").setLevel(logging.WARNING)
    try:
        asyncio.run(run(args))
    except (ValueError, ConnectionError, TimeoutError, BleakError, OSError) as exc:
        parser.exit(1, f"Error: {exc or type(exc).__name__}\n")


if __name__ == "__main__":
    main()
