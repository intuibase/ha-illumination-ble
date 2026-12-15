# Changelog

## 1.0.1

- Retry failed status checks after 15 seconds, with normal 60-second polling restored after recovery.
- Add a translated **Retry connection** button for unavailable lights using HA's native entity update action.
- Show the last connection error on each unavailable light card.
- Verify automatic recovery after repeated timeouts and manual retry without opening or reloading a dashboard.

## 1.0.0

- First stable release of the Home Assistant integration and standalone Python BLE API.
- Power, brightness, eight lighting effects and three effect speeds, with device state readback.
- Discovery and selection of multiple light sets, with independent light and speed entities.
- Optional named dashboard with custom controls and a brightness slider that keeps the selected value while commands complete.
- Automatic Home Assistant language selection with English, Polish, German and Spanish interfaces.
- Automation blueprints for schedules, power, brightness and effects.
- HACS installation and updates, with a manual-install archive and checksums.
- Python API and BLE protocol documentation.

## 0.2.3

- Publish validated GitHub releases for HACS updates, with a manual-install archive and checksums.
- Document the tested JUMI light set with user-supplied controller photos.
- Always follow the resolved HA profile language for the card, heading and footer; ignore manual card-language overrides.
- Default to English when HA does not supply a supported language, independently of browser language.
- Start the standalone demo in English and test automatic language selection in Chromium.

## 0.2.2

- Keep the selected brightness visible while the BLE command runs and until HA publishes the matching state.
- Restore the last known brightness with a translated error on failure or missing state confirmation.
- Test delayed service replies, stale state updates, repeated adjustments and errors in Chromium.

## 0.2.1

- Load custom cards exclusively as Lovelace resources. Early extra-module loading could lose their definitions when HA initializes its scoped custom-element registry.
- Refresh the resource URL so affected browser sessions can load the fixed registration path.
- Document resource configuration for dashboards using YAML resources.

## 0.2.0

- English, Polish, German and Spanish for configuration, entities, effects, errors and custom controls.
- Dashboard headings, tagline and footer follow the viewer's HA language.
- English, German and Spanish versions of both automation blueprints.
- Language-independent effect identifiers; legacy Polish command names remain accepted.
- Register the custom card as a Lovelace resource and update its cache URL.
- Configurable dashboard name during setup and in integration options.

## 0.1.0

- Local Bluetooth LE API for I Illumination / Jumi Christmas lights.
- Power, brightness, eight effects, three speeds and device state readback.
- Home Assistant discovery by FF00 service UUID and selection of multiple light sets.
- Separate light and speed entities for each set, with independent availability.
- Optional dashboard and bundled custom control card.
- Bundled scheduling and timed-action automation blueprints, installed automatically.
- HACS repository structure, local brand assets, MIT license and CI workflows.
- Hardware checks on LampA17C40AA, firmware 1.0.3; automated tests on HA 2026.9.2.
