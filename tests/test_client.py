import asyncio
import unittest
from types import SimpleNamespace

from illumination_ble import IlluminationClient
from illumination_ble import protocol as p


class FakeBleak:
    def __init__(self):
        self.is_connected = False
        self.writes = []
        self.reply = True
        self.status = {p.Attribute.POWER: b"\x00", p.Attribute.BRIGHTNESS: b"\xc0\x3f",
                       p.Attribute.WORKING_MODE: b"\x02", p.Attribute.EFFECT: b"\x08\x02"}
        self.services = SimpleNamespace(get_service=lambda uuid: SimpleNamespace(
            get_characteristic=lambda uuid: SimpleNamespace(properties=["write"])))

    async def connect(self):
        self.is_connected = True

    async def disconnect(self):
        self.is_connected = False

    async def start_notify(self, char, callback):
        self.notify = callback

    async def write_gatt_char(self, uuid, data, *, response):
        self.writes.append(data)
        packet = p.decode(data)
        if self.reply:
            payload = packet.payload if packet.kind == p.MessageType.SET else self.status[packet.attribute]
            reply = p.Packet(p.MessageType.STATUS, packet.tid, packet.attribute, payload)
            await self.notify(None, bytearray(reply.to_bytes()))


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_state_and_serial_requests(self):
        fake = FakeBleak()
        async with IlluminationClient(client=fake) as lamp:
            state = await lamp.refresh()
            self.assertFalse(state.power)
            self.assertEqual(state.brightness, 0.5)
            await asyncio.gather(lamp.turn_on(), lamp.set_brightness(0.25), lamp.set_effect(2, 1))
            self.assertTrue(lamp.state.power)
            self.assertEqual(lamp.state.brightness, 0.25)
            self.assertEqual(lamp.state.effect, 2)
        self.assertFalse(fake.is_connected)

    async def test_timeout_disconnects(self):
        fake = FakeBleak()
        async with IlluminationClient(client=fake, timeout=0.01) as lamp:
            fake.reply = False
            with self.assertRaises(TimeoutError):
                await lamp.turn_on()
            self.assertFalse(fake.is_connected)
            with self.assertRaises(ConnectionError):
                await lamp.turn_on()

    async def test_indication_acknowledgement_and_listener(self):
        fake = FakeBleak()
        async with IlluminationClient(client=fake) as lamp:
            fake.reply = False
            seen = []
            unsubscribe = lamp.subscribe(seen.append)
            await lamp._notification(None, bytearray.fromhex("e4 11 02 7a 00 01 01"))
            self.assertEqual(fake.writes[-1], bytes.fromhex("e0 11 02 7a 00 01"))
            self.assertTrue(seen[-1].power)
            unsubscribe()
            await lamp._notification(None, bytearray.fromhex("e3 11 02 01 00 01 00"))
            self.assertEqual(len(seen), 1)

    async def test_mismatched_response_does_not_resolve_request(self):
        fake = FakeBleak()
        async with IlluminationClient(client=fake, timeout=0.02) as lamp:
            fake.reply = False
            request = asyncio.create_task(lamp.turn_on())
            await asyncio.sleep(0)
            await lamp._notification(None, bytearray.fromhex("e3 11 02 02 00 01 01"))
            await lamp._notification(None, bytearray.fromhex("e3 11 02 01 04 f0 08 02"))
            self.assertFalse(request.done())
            with self.assertRaises(TimeoutError):
                await request

    async def test_invalid_payload_fails_request_without_cache_change(self):
        fake = FakeBleak()
        async with IlluminationClient(client=fake) as lamp:
            fake.status[p.Attribute.POWER] = b"\x02"
            with self.assertRaises(p.ProtocolError):
                await lamp.read_attribute(p.Attribute.POWER)
            self.assertIsNone(lamp.state.power)
