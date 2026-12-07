"""Dynamic Dashboard integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .chime import async_watch_chime
from .const import CHIME_URL, DOMAIN, FRONTEND_JS, URL_BASE
from .coordinator import DashboardCoordinator, DashboardEntry
from .repairs import async_watch_missing_entities
from .services import async_register_services
from .websocket import async_register_websocket

PLATFORMS = (
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up global dashboard assets, websocket command and actions."""
    root = Path(__file__).parent
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(URL_BASE, str(root / "frontend"), False),
            StaticPathConfig(CHIME_URL, str(root / "sounds" / "chime.mp3"), True),
        ]
    )
    frontend.add_extra_js_url(hass, FRONTEND_JS)
    async_register_websocket(hass)
    async_register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DashboardEntry) -> bool:
    """Set up Dynamic Dashboard from a config entry."""
    entry.runtime_data = DashboardCoordinator(hass, entry)
    _async_remove_unconfigured_entities(hass, entry)
    entry.runtime_data.async_start(entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_watch_chime(hass, entry)
    async_watch_missing_entities(hass, entry)
    return True


@callback
def _async_remove_unconfigured_entities(hass: HomeAssistant, entry: DashboardEntry) -> None:
    """Clear stale optional entities when removed in Options."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.platform == DOMAIN and not entry.runtime_data.entity_enabled(
            entity.translation_key
        ):
            registry.async_remove(entity.entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: DashboardEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
