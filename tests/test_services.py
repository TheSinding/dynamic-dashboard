"""Dynamic Dashboard actions through Home Assistant's service registry."""

from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.dynamic_dashboard.const import DOMAIN

from .test_entities import setup_dashboard


async def test_lights_off_and_good_night_only_target_active_configured_entities(hass):
    lights = async_mock_service(hass, "light", "turn_off")
    media = async_mock_service(hass, "media_player", "turn_off")
    locks = async_mock_service(hass, "lock", "lock")
    for entity_id, state in {
        "light.room": "on",
        "light.hall": "off",
        "light.unconfigured": "on",
        "media_player.room": "paused",
        "media_player.hall": "idle",
        "media_player.unconfigured": "playing",
        "lock.car": "unlocked",
        "lock.unconfigured": "unlocked",
    }.items():
        hass.states.async_set(entity_id, state)
    await setup_dashboard(
        hass,
        {
            "lights": ["light.room", "light.hall", "light.missing"],
            "media": ["media_player.room", "media_player.hall", "media_player.missing"],
            "car_lock": "lock.car",
        },
    )

    await hass.services.async_call(DOMAIN, "lights_off", blocking=True)
    assert [call.data["entity_id"] for call in lights] == [["light.room"]]
    assert not media and not locks

    await hass.services.async_call(DOMAIN, "good_night", blocking=True)
    assert [call.data["entity_id"] for call in lights] == [["light.room"], ["light.room"]]
    assert [call.data["entity_id"] for call in media] == [["media_player.room"]]
    assert [call.data["entity_id"] for call in locks] == [["lock.car"]]

    hass.states.async_set("light.room", "off")
    hass.states.async_set("media_player.room", "unavailable")
    hass.states.async_set("lock.car", "locked")
    lights.clear()
    media.clear()
    locks.clear()
    await hass.services.async_call(DOMAIN, "good_night", blocking=True)
    assert not lights and not media and not locks
