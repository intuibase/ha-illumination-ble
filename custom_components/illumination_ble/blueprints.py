"""Install the bundled automation blueprints, including for HACS installs."""

from hashlib import sha256
import logging
from pathlib import Path

from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _install(source: Path, destination: Path, known: dict):
    destination.mkdir(parents=True, exist_ok=True)
    hashes = dict(known)
    protected = []
    for template in source.glob("*.yaml"):
        data = template.read_bytes()
        digest = sha256(data).hexdigest()
        target = destination / template.name
        if target.exists():
            previous = sha256(target.read_bytes()).hexdigest()
            if previous == digest:
                hashes[template.name] = digest
                continue
            if previous != known.get(template.name):
                protected.append(template.name)
                continue
        target.write_bytes(data)
        hashes[template.name] = digest
    return hashes, protected


async def async_setup_blueprints(hass):
    store = Store(hass, 1, f"{DOMAIN}.blueprints")
    known = await store.async_load() or {}
    hashes, protected = await hass.async_add_executor_job(
        _install, Path(__file__).parent / "blueprint_templates",
        Path(hass.config.path("blueprints", "automation", DOMAIN)), known)
    await store.async_save(hashes)
    for name in protected:
        _LOGGER.warning("Keeping locally modified blueprint %s; updated template is in the integration directory", name)
