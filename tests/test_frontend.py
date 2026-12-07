"""Dynamic Dashboard's frontend-facing HTTP and WebSocket interfaces."""

from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dynamic_dashboard.const import (
    CONF_PERSONS,
    CONF_WEATHER,
    DOMAIN,
    FRONTEND_JS,
    KEY_HOUSE_CONTEXT,
    WS_CONFIG,
)


async def test_websocket_returns_options_and_entity_ids(hass, hass_ws_client):
    """The strategy can retrieve options and renamed integration entities."""
    options = {CONF_WEATHER: "weather.home", CONF_PERSONS: ["person.alex"]}
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, DOMAIN, {})

    registry = er.async_get(hass)
    context = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_{KEY_HOUSE_CONTEXT}",
        config_entry=entry,
        translation_key=KEY_HOUSE_CONTEXT,
        suggested_object_id="renamed_context",
    )
    registry.async_get_or_create(
        "sensor", "unrelated", "other_context", translation_key=KEY_HOUSE_CONTEXT
    )

    client = await hass_ws_client()
    await client.send_json({"id": 1, "type": WS_CONFIG})
    reply = await client.receive_json()
    assert reply["success"]
    assert reply["result"] == {
        "options": options,
        "entities": {KEY_HOUSE_CONTEXT: context.entity_id},
    }


async def test_frontend_serves_javascript(hass, hass_client):
    """The globally registered module URL serves the committed JavaScript bundle."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()
    async with client.get(FRONTEND_JS) as response:
        assert response.status == 200
        assert response.content_type in {"application/javascript", "text/javascript"}
        assert "dynamic-dashboard-header" in await response.text()
