"""Dynamic Dashboard integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CHIME_URL, FRONTEND_JS, URL_BASE
from .coordinator import DashboardCoordinator, DashboardEntry
from .websocket import async_register_websocket

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SWITCH, Platform.SELECT)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the dashboard's frontend integration."""
    root = Path(__file__).parent
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(URL_BASE, str(root / "frontend"), False),
            StaticPathConfig(CHIME_URL, str(root / "sounds" / "chime.mp3"), True),
        ]
    )
    frontend.add_extra_js_url(hass, FRONTEND_JS)
    async_register_websocket(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DashboardEntry) -> bool:
    """Set up Dynamic Dashboard from a config entry."""
    entry.runtime_data = DashboardCoordinator(hass, entry)
    entry.runtime_data.async_start(entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DashboardEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
