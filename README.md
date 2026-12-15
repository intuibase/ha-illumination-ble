# I Illumination BLE

<!-- repository-links:start -->
[GitHub](https://github.com/intuibase/ha-illumination-ble) · [Report an issue](https://github.com/intuibase/ha-illumination-ble/issues) · [Add to HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=intuibase&repository=ha-illumination-ble&category=integration)
<!-- repository-links:end -->

Control JUMI Christmas lights locally over Bluetooth LE with Home Assistant
or Python. Turn your lights on and off, adjust brightness, choose effects
and schedule changes throughout the day.

![Light control card](docs/card-preview.png)

## Features

- Control multiple light sets independently.
- Adjust brightness, choose from eight effects and set the effect speed.
- Create a dashboard with a custom control card for each set and a name of your choice.
- Schedule lighting with automation blueprints for power, brightness and effects.
- Use English, Polish, German or Spanish automatically based on your HA profile language, with English as the fallback.
- Access the same controls through a standalone Python library and CLI.

## Compatible lights

Supports **[JUMI](https://www.jumi.com.pl/)** lights designed for the
**I Illumination** app with the **MLS LED Driver** controller pictured below.
The label identifies a **31 V / 7.2 W** output and an **IP44** rating.

<a href="docs/jumi-controller-label.jpg"><img src="docs/jumi-controller.jpg" alt="MLS LED Driver controller for JUMI Christmas lights" width="640"></a>

Click the photo to view the controller label.

## Install with HACS

Requirements: **Home Assistant 2026.9.2 or newer**, its **Bluetooth** integration
and a Bluetooth adapter within range of your lights.

The adapter must support reliable active BLE connections; discovery alone is
not enough for control. Check HA's [adapter compatibility list](https://www.home-assistant.io/connectivity/bluetooth/#installing-a-usb-bluetooth-adapter)
before choosing hardware. An ESPHome Bluetooth proxy with active connections
enabled can also provide the connection.

1. Open **HACS → menu → Custom repositories**.
2. Add `https://github.com/intuibase/ha-illumination-ble` with the category **Integration**.
3. Download **I Illumination BLE** and restart Home Assistant.
4. Power on the lights and close the I Illumination phone app to free the Bluetooth connection.
5. Open **Settings → Devices & services** and select the discovered **I Illumination**
   integration, or use **Add integration** to add it manually.
6. Select your light sets. Enable dashboard creation if desired and enter a dashboard name.

Each set gets a light entity and an effect-speed selector. To change the
selected sets or dashboard name later, open the integration options.
Leave the dashboard name blank to use the default in HA's main language.

The control card and automation blueprints are installed with the integration.

### Manual installation

Download the integration from [Releases](https://github.com/intuibase/ha-illumination-ble/releases).
Copy the `custom_components/illumination_ble` directory into your Home Assistant
configuration directory, restart HA and follow the setup steps above.

### Home Assistant Container

On a Linux host, enable BlueZ and give the HA container access to D-Bus.
Add these settings to the Home Assistant service in your Compose file:

```yaml
network_mode: host
volumes:
  - /run/dbus:/run/dbus:ro
cap_add:
  - NET_ADMIN
  - NET_RAW
```

Recreate the container to apply the changes. Connect your USB Bluetooth
adapter to the host and configure it through HA's Bluetooth integration.
See [Bluetooth permissions for HA Container](https://www.home-assistant.io/integrations/bluetooth/#additional-details-for-container)
for the full requirements.

## Control your lights

**Calm** provides steady light with adjustable brightness. Moving the brightness
slider switches to Calm and replaces the active effect.

The effect dropdown offers **Combination**, **Waves**, **Sequential**, **Slow glow**,
**Chasing**, **Slow fade**, **Twinkle** and **Steady**. The four shortcut buttons
select **Calm**, **Steady**, **Waves** and **Twinkle**. Effect speeds are
**0.5×**, **1×** and **2×**.

Calm and Steady are separate choices: Calm enables brightness control, while
Steady is one of the eight effects.

Your selected brightness stays visible while a command is being applied.
If the update fails, the card displays an error and returns to the last
confirmed value. Availability and connection errors are shown separately
for each light set.

Status checks run every 60 seconds. A failed check is retried 15 seconds after
the attempt finishes, even when the dashboard is closed. An unavailable light
shows its last connection error and a **Retry connection** button, which requests
a fresh status check without reloading the integration.

### Dashboard and custom cards

Enable the dashboard during setup or through integration options. The
integration manages its **Lights** view. Put your own cards in additional
views to keep them when the integration options change.

To add a control card to an existing dashboard:

```yaml
type: custom:illumination-light-card
entity: light.christmas_lights
speed_entity: select.christmas_lights_effect_speed
name: Living room Christmas lights
```

Replace the example entity IDs with those from your HA entity registry.
The card follows your HA profile language automatically.

The card resource is registered automatically when Lovelace manages resources
through the UI. If you manage resources in YAML, add this to `configuration.yaml`,
reload resources and refresh your browser:

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /illumination_ble/illumination-light-card.js?v=1.0.1
      type: module
```

Register the file as a Lovelace module rather than an entry in
`frontend.extra_module_url`.

The [interactive card preview](docs/card-preview.html) lets you explore the
controls using demo data.

## Automations

Open **Settings → Automations & scenes → Blueprints** and choose a **Lights**
blueprint:

- **Evening schedule:** turn one or more sets on and off at chosen times.
- **A change at a chosen time:** turn lights on or off, set brightness or select an effect.

Choose the light sets, times and settings, then save the automation.
Blueprints are available in English (`[EN]`), German (`[DE]`), Spanish (`[ES]`)
and Polish (files without a language suffix). Automations run in Home Assistant.

For your own automations, use the standard `light.turn_on`, `light.turn_off`
and `select.select_option` actions. Effect identifiers are independent of
the interface language:

`combination`, `waves`, `sequential`, `slow_glow`, `chasing`, `slow_fade`, `twinkle`, `steady`.

Use `effect: off` to select Calm. For example:

```yaml
action: light.turn_on
target:
  entity_id: light.christmas_lights
data:
  effect: waves
```

Set brightness and effects in separate actions. If both are included in a
single action, the effect takes priority.

## Python API and CLI

See the [library README](src/illumination_ble/README.md) for the API reference,
BLE protocol, frame layout and command examples.

Requires **Python 3.11 or newer**. From the repository directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/illumination scan
.venv/bin/illumination --address AA:BB:CC:DD:EE:FF status
.venv/bin/illumination --address AA:BB:CC:DD:EE:FF brightness 50
.venv/bin/illumination --address AA:BB:CC:DD:EE:FF effect 2 --speed 1
.venv/bin/illumination --address AA:BB:CC:DD:EE:FF off
```

Replace `AA:BB:CC:DD:EE:FF` with your light set's address from `scan`.

```python
import asyncio
from bleak import BleakScanner
from illumination_ble import IlluminationClient, Effect

async def main():
    device = await BleakScanner.find_device_by_address("AA:BB:CC:DD:EE:FF")
    if device is None:
        raise RuntimeError("Lights not found")
    async with IlluminationClient(device) as lamp:
        await lamp.turn_on()
        await lamp.set_effect(Effect.WAVES, speed=2)
        print(await lamp.refresh())

asyncio.run(main())
```

Use `refresh()` to read the current state after a change, and
`subscribe(callback)` to receive state updates. CLI commands also include
`inspect` for GATT services, `monitor` for notifications and `sync-time` to
set the device clock. Add `--debug` to log protocol frames.

## Updates

HACS notifies you when a new release is available. Download the update through
HACS and restart Home Assistant. Your selected light sets and dashboard name
remain saved. After a card update, close and reopen the dashboard's browser
tab if the controls still show the previous version.

## License

[MIT](LICENSE).
