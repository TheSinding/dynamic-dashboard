"""WebSocket configuration for the dashboard strategy."""

import probatio as p
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, WS_CONFIG


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Register the dashboard configuration command."""
    websocket_api.async_register_command(hass, ws_config)


@websocket_api.websocket_command({p.Required("type"): WS_CONFIG})
@callback
def ws_config(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Return the entry's options and its entity IDs keyed by translation key."""
    entries = hass.config_entries.async_entries(DOMAIN)
    if not entries:
        connection.send_result(msg["id"], {})
        return

    entry = entries[0]
    entities = {
        entity.translation_key: entity.entity_id
        for entity in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if entity.platform == DOMAIN
        and entity.translation_key
        and not entity.disabled_by
        and connection.user.permissions.check_entity(entity.entity_id, "read")
    }
    connection.send_result(msg["id"], {"options": dict(entry.options), "entities": entities})
