"""WebSocket configuration for the dashboard strategy."""

import probatio as p
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from . import const

_DASHBOARD_OPTIONS = (
    const.CONF_PERSONS,
    const.CONF_WEATHER,
    const.CONF_CALENDAR,
    const.CONF_PV_SENSORS,
    const.CONF_PREHEAT,
    const.CONF_LIGHTS,
    const.CONF_MEDIA,
    const.CONF_DOORS,
    const.CONF_CAR_BATTERY,
    const.CONF_CAR_RANGE,
    const.CONF_CAR_CABLE,
    const.CONF_CAR_CHARGING,
    const.CONF_CAR_LOCK,
)


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Register the dashboard configuration command."""
    websocket_api.async_register_command(hass, ws_config)


@websocket_api.websocket_command({p.Required("type"): const.WS_CONFIG})
@callback
def ws_config(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Return only readable dashboard sources and integration entities."""
    entries = hass.config_entries.async_entries(const.DOMAIN)
    if not entries:
        connection.send_result(msg["id"], {})
        return

    entry = entries[0]
    check_entity = connection.user.permissions.check_entity
    options = {}
    for key in _DASHBOARD_OPTIONS:
        value = entry.options.get(key)
        if isinstance(value, list):
            options[key] = [eid for eid in value if check_entity(eid, POLICY_READ)]
        elif isinstance(value, str) and value and check_entity(value, POLICY_READ):
            options[key] = value

    entities = {
        entity.translation_key: entity.entity_id
        for entity in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if entity.platform == const.DOMAIN
        and entity.translation_key
        and not entity.disabled_by
        and check_entity(entity.entity_id, POLICY_READ)
    }
    connection.send_result(msg["id"], {const.WS_OPTIONS: options, const.ATTR_ENTITIES: entities})
