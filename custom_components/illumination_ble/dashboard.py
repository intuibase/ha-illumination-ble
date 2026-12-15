"""An optional dedicated dashboard; never changes the default dashboard."""

import logging
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import ConfigNotFound, LovelaceStorage
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.helpers import entity_registry as er

from .const import CONF_DASHBOARD_NAME, CONF_DEVICES, DASHBOARD_PATH, DOMAIN
from .i18n import strings

_LOGGER = logging.getLogger(__name__)
CARD_URL = "/illumination_ble/illumination-light-card.js?v=1.0.1"


async def async_setup_card(hass):
    state = hass.data.setdefault(DOMAIN, {})
    if not state.get("card_registered"):
        path = str(Path(__file__).parent / "www" / "illumination-light-card.js")
        await hass.http.async_register_static_paths([
            StaticPathConfig("/illumination_ble/illumination-light-card.js", path, cache_headers=False)])
        state["card_registered"] = True
    resources = hass.data[LOVELACE_DATA].resources
    # Keep one loading path. Extra modules can execute before HA replaces its
    # custom-element registry; a later Lovelace import then reuses that cached
    # module without registering the lost elements again (frontend #53890).
    if isinstance(resources, ResourceStorageCollection):
        if not resources.loaded:
            await resources.async_get_info()
        old = [item for item in resources.async_items() if item["url"].split("?")[0] == CARD_URL.split("?")[0]]
        if old:
            if old[0]["url"] != CARD_URL:
                await resources.async_update_item(old[0]["id"], {"url": CARD_URL, "res_type": "module"})
        else:
            await resources.async_create_item({"url": CARD_URL, "res_type": "module"})
    elif not any(item["url"].split("?")[0] == CARD_URL.split("?")[0] for item in (resources.async_items() or [])):
        _LOGGER.warning("Add %s as a module in lovelace.resources: YAML resources are managed by configuration.yaml", CARD_URL)


def build_dashboard(cards, language="en", name=None):
    t = strings(language)["dashboard"]
    return {"title": name or t["title"], "views": [{
        "title": t["view_title"], "path": "lights", "icon": "mdi:string-lights",
        "type": "masonry", "cards": [
            {"type": "custom:illumination-dashboard-text", "variant": "header"},
            *cards,
            {"type": "custom:illumination-dashboard-text", "variant": "footer"},
        ]}]}


async def async_update_dashboard(hass, entry):
    lovelace = hass.data[LOVELACE_DATA]
    t = strings(hass.config.language)["dashboard"]
    config = entry.options or entry.data
    title = config.get(CONF_DASHBOARD_NAME, "").strip() or t["title"]
    dashboard_id = f"{DOMAIN}_{entry.entry_id}"
    existing = lovelace.dashboards.get(DASHBOARD_PATH)
    if existing is not None and (not existing.config or existing.config.get("id") != dashboard_id):
        _LOGGER.warning("Dashboard path %s is already in use; leaving it untouched", DASHBOARD_PATH)
        return
    dashboard = existing or LovelaceStorage(hass, {
        "id": dashboard_id, "url_path": DASHBOARD_PATH, "title": title,
        "show_in_sidebar": True, "require_admin": False, "mode": "storage"})
    registry = er.async_get(hass)
    dashboard.config = {**dashboard.config, "title": title}
    cards = []
    for address, name in config[CONF_DEVICES].items():
        entity_id = registry.async_get_entity_id("light", DOMAIN, f"{address}_light")
        speed_id = registry.async_get_entity_id("select", DOMAIN, f"{address}_speed")
        if entity_id:
            cards.append({"type": "custom:illumination-light-card", "entity": entity_id,
                          "speed_entity": speed_id, "name": name})
    generated = build_dashboard(cards, hass.config.language, title)
    try:
        saved = await dashboard.async_load(False)
    except ConfigNotFound:
        saved = None
    # Keep user-added views. The dedicated generated lights view follows settings.
    if saved is not None:
        other_views = [view for view in saved.get("views", []) if view.get("path") != "lights"]
        generated["views"].extend(other_views)
    await dashboard.async_save(generated)
    lovelace.dashboards[DASHBOARD_PATH] = dashboard
    frontend.async_register_built_in_panel(
        hass, "lovelace", sidebar_title=title, sidebar_icon="mdi:string-lights",
        frontend_url_path=DASHBOARD_PATH, config={"mode": "storage"},
        update=existing is not None)
    hass.data[DOMAIN]["dashboard_active"] = True


def async_unload_dashboard(hass):
    state = hass.data.get(DOMAIN, {})
    if state.pop("dashboard_active", False):
        frontend.async_remove_panel(hass, DASHBOARD_PATH)
        hass.data[LOVELACE_DATA].dashboards.pop(DASHBOARD_PATH, None)
