"""Dynamic Dashboard's frontend-facing HTTP and WebSocket interfaces."""

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dynamic_dashboard.const import (
    ATTR_ENTITIES,
    CONF_CAR_CHARGING,
    CONF_CHIME_PLAYER,
    CONF_LIGHTS,
    CONF_PERSONS,
    CONF_WEATHER,
    DOMAIN,
    FRONTEND_JS,
    KEY_HOUSE_CONTEXT,
    WS_CONFIG,
    WS_OPTIONS,
)


async def test_websocket_returns_options_and_entity_ids(hass, hass_ws_client):
    """The strategy can retrieve options and renamed integration entities."""
    options = {
        CONF_WEATHER: "weather.home",
        CONF_PERSONS: ["person.alex"],
        CONF_CAR_CHARGING: "sensor.charging",
    }
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, DOMAIN, {})

    registry = er.async_get(hass)
    original_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{KEY_HOUSE_CONTEXT}"
    )
    context = registry.async_update_entity(original_id, new_entity_id="sensor.renamed_context")
    registry.async_get_or_create(
        "sensor", "unrelated", "other_context", translation_key="other_context"
    )
    await hass.async_block_till_done()

    client = await hass_ws_client()
    await client.send_json({"id": 1, "type": WS_CONFIG})
    reply = await client.receive_json()
    assert reply["success"]
    assert reply["result"][WS_OPTIONS] == options
    assert reply["result"][ATTR_ENTITIES][KEY_HOUSE_CONTEXT] == context.entity_id
    assert "other_context" not in reply["result"][ATTR_ENTITIES]


async def test_websocket_only_returns_readable_dashboard_sources(
    hass, hass_ws_client, hass_read_only_user, hass_read_only_access_token
):
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={
            CONF_WEATHER: "weather.private",
            CONF_LIGHTS: ["light.shared", "light.private"],
            CONF_CHIME_PLAYER: "media_player.shared",
        },
    )
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, DOMAIN, {})
    hass_read_only_user.mock_policy(
        {
            "entities": {
                "entity_ids": {"light.shared": {POLICY_READ: True}, "media_player.shared": True},
            },
        }
    )
    client = await hass_ws_client(access_token=hass_read_only_access_token)
    await client.send_json({"id": 1, "type": WS_CONFIG})
    reply = await client.receive_json()
    assert reply["success"]
    assert reply["result"] == {WS_OPTIONS: {CONF_LIGHTS: ["light.shared"]}, ATTR_ENTITIES: {}}


async def test_frontend_serves_javascript(hass, hass_client):
    """The globally registered module URL serves the committed JavaScript bundle."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()
    async with client.get(FRONTEND_JS) as response:
        assert response.status == 200
        assert response.content_type in {"application/javascript", "text/javascript"}
        assert "dynamic-dashboard-header" in await response.text()
