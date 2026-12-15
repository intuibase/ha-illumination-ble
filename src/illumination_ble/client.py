"""BLE transport. Supply a BleakClient created by HA to reuse HA's adapter."""

import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
import logging
from typing import Any

from bleak import BleakClient, BleakScanner

from . import protocol as p

_LOGGER = logging.getLogger(__name__)


async def discover(timeout: float = 10.0) -> list[tuple[Any, Any]]:
    """Return (BLEDevice, AdvertisementData) pairs advertising the app's service."""
    found = await BleakScanner.discover(timeout=timeout, return_adv=True, service_uuids=[p.SERVICE_UUID])
    return list(found.values())


class IlluminationClient:
    def __init__(self, device: Any = None, *, client: Any = None, timeout: float = 5.0):
        if client is None and device is None:
            raise ValueError("Provide a BLEDevice/address or a BleakClient")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self._client = client if client is not None else BleakClient(device, disconnected_callback=self._disconnected)
        self.timeout = timeout
        self.state = p.LightState()
        self._request_lock = asyncio.Lock()
        self._write_lock = asyncio.Lock()
        self._pending: tuple[p.Packet, asyncio.Future] | None = None
        self._listeners: set[Callable[[p.LightState], None]] = set()
        self._ready = False
        self._write_response = True

    @property
    def is_connected(self) -> bool:
        return self._ready and self._client.is_connected

    def _disconnected(self, _client: Any) -> None:
        self._ready = False
        if self._pending is not None and not self._pending[1].done():
            self._pending[1].set_exception(ConnectionError("Lamp disconnected"))

    async def connect(self) -> None:
        if self.is_connected:
            return
        try:
            if not self._client.is_connected:
                await self._client.connect()
            service = self._client.services.get_service(p.SERVICE_UUID)
            if service is None:
                raise p.ProtocolError("Device has no FF00 service")
            write = service.get_characteristic(p.WRITE_UUID)
            notify = service.get_characteristic(p.NOTIFY_UUID)
            if write is None or notify is None:
                raise p.ProtocolError("Device has no FF01/FF02 characteristics")
            if "write" in write.properties:
                self._write_response = True
            elif "write-without-response" in write.properties:
                self._write_response = False
            else:
                raise p.ProtocolError("FF02 is not writable")
            # State belongs to this connection; don't present an old cache as current.
            self.state = p.LightState()
            await self._client.start_notify(notify, self._notification)
            self._ready = True
        except BaseException:
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        self._disconnected(self._client)
        if self._client.is_connected:
            await self._client.disconnect()

    async def __aenter__(self) -> "IlluminationClient":
        await self.connect()
        return self

    async def __aexit__(self, *_exc: Any) -> None:
        await self.disconnect()

    def subscribe(self, callback: Callable[[p.LightState], None]) -> Callable[[], None]:
        """Register a synchronous state listener; returns an unsubscribe function."""
        self._listeners.add(callback)
        return lambda: self._listeners.discard(callback)

    async def _write(self, packet: p.Packet) -> None:
        async with self._write_lock:
            _LOGGER.debug("TX %s", packet.to_bytes().hex(" "))
            await self._client.write_gatt_char(p.WRITE_UUID, packet.to_bytes(), response=self._write_response)

    async def _notification(self, _sender: Any, data: bytearray) -> None:
        _LOGGER.debug("RX %s", data.hex(" "))
        try:
            packet = p.decode(data)
        except p.ProtocolError:
            _LOGGER.warning("Ignoring unknown BLE frame: %s", data.hex(" "))
            return
        if packet.kind not in (p.MessageType.STATUS, p.MessageType.INDICATION):
            return
        # The APK acknowledges E4 using E0 with the indication's TID (see docs).
        if packet.kind == p.MessageType.INDICATION:
            try:
                await self._write(p.get(packet.attribute, tid=packet.tid))
            except Exception:
                _LOGGER.exception("Failed to acknowledge device indication")
        match = (self._pending is not None and packet.kind == p.MessageType.STATUS
                 and packet.attribute == self._pending[0].attribute
                 and packet.tid == self._pending[0].tid)
        try:
            changes = p.state_changes(packet)
        except p.ProtocolError as exc:
            _LOGGER.warning("Invalid device status: %s", exc)
            if match and not self._pending[1].done():
                self._pending[1].set_exception(exc)
            return
        if changes:
            self.state = replace(self.state, **changes)
            for callback in tuple(self._listeners):
                try:
                    callback(self.state)
                except Exception:
                    _LOGGER.exception("State listener failed")
        if match and not self._pending[1].done():
            self._pending[1].set_result(packet)

    async def _request(self, packet: p.Packet) -> p.Packet:
        async with self._request_lock:
            if not self.is_connected:
                raise ConnectionError("Connect to the lamp first")
            future = asyncio.get_running_loop().create_future()
            self._pending = packet, future
            try:
                # Bound both the GATT write and vendor response wait.
                async with asyncio.timeout(self.timeout):
                    await self._write(packet)
                    return await future
            except (TimeoutError, asyncio.CancelledError):
                # The APK uses TID=1. Drop the connection after an abandoned
                # request so a late reply cannot satisfy the next request.
                await self.disconnect()
                raise
            finally:
                if not future.done():
                    future.cancel()
                elif not future.cancelled():
                    future.exception()  # consume a disconnect error if write failed
                self._pending = None

    async def read_attribute(self, attribute: p.Attribute) -> p.Packet:
        return await self._request(p.get(attribute))

    async def refresh(self) -> p.LightState:
        """Read fields separately; read power last without inferring it from brightness."""
        for attr in (p.Attribute.WORKING_MODE, p.Attribute.BRIGHTNESS, p.Attribute.EFFECT, p.Attribute.POWER):
            await self.read_attribute(attr)
        return self.state

    async def read_version(self) -> str:
        await self.read_attribute(p.Attribute.VERSION)
        return self.state.version

    async def turn_on(self) -> None:
        await self._request(p.set_power(True))

    async def turn_off(self) -> None:
        await self._request(p.set_power(False))

    async def set_brightness(self, level: float) -> None:
        """0..1. APK treats this as switching to brightness mode; verify on hardware."""
        await self._request(p.set_brightness(level))

    async def set_effect(self, effect: int, speed: int = 2) -> None:
        """Effects 1..8; speed 1=0.5x, 2=1x, 3=2x. Raw effect 0 is undocumented."""
        await self._request(p.set_effect(effect, speed))

    async def set_working_mode(self, mode: p.WorkingMode) -> None:
        await self._request(p.set_working_mode(mode))

    async def sync_time(self, now: datetime | None = None) -> None:
        """Explicit only: changing the lamp's clock affects its stored schedules."""
        now = now or datetime.now().astimezone()
        await self._request(p.Packet(p.MessageType.SET, 1, p.Attribute.TIME,
                                    bytes([now.hour, now.minute, now.second])))
