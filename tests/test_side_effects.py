"""Dashboard side effects observed through Home Assistant boundaries."""

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from .test_entities import setup_dashboard


@pytest.mark.parametrize(
    ("transition", "primary_state", "player"),
    [
        ("bedtime", "idle", "media_player.primary"),
        ("reminder", "unavailable", "media_player.backup"),
    ],
)
async def test_chime_plays_once_per_transition_and_stays_silent_when_off(
    hass, transition, primary_state, player
):
    hass.config.internal_url = "http://ha.example.test:8123"
    volume = async_mock_service(hass, "media_player", "volume_set")
    play = async_mock_service(hass, "media_player", "play_media")
    tracker = "device_tracker.car"
    cable = "binary_sensor.cable"
    for entity_id, state in {
        "media_player.primary": primary_state,
        "media_player.backup": "idle",
        tracker: "home",
        cable: "on",
        "sensor.battery": "25",
    }.items():
        hass.states.async_set(entity_id, state)
    await setup_dashboard(
        hass,
        {
            "chime_player": "media_player.primary",
            "chime_fallback": "media_player.backup",
            "chime_volume": 0.21,
            "car_tracker": tracker,
            "car_battery": "sensor.battery",
            "car_cable": cable,
            "plug_reminder_delay": 0,
        },
    )
    assert not volume and not play

    async def set_transition(active):
        if transition == "bedtime":
            await hass.services.async_call(
                "select",
                "select_option",
                {
                    "entity_id": "select.dynamic_dashboard_house_context_override",
                    "option": "bedtime" if active else "daytime",
                },
                blocking=True,
            )
        else:
            hass.states.async_set(cable, "off" if active else "on")
        await hass.async_block_till_done()

    await set_transition(True)
    hass.states.async_set("sensor.battery", "24")
    await hass.async_block_till_done()
    assert [dict(call.data) for call in volume] == [{"entity_id": player, "volume_level": 0.21}]
    assert [dict(call.data) for call in play] == [
        {
            "entity_id": player,
            "media_content_id": "http://ha.example.test:8123/dynamic_dashboard/chime.mp3",
            "media_content_type": "music",
        }
    ]

    await set_transition(False)
    await set_transition(True)
    assert len(volume) == len(play) == 2

    await hass.services.async_call(
        "switch",
        "turn_off",
        {"entity_id": "switch.dynamic_dashboard_dashboard_chime"},
        blocking=True,
    )
    await set_transition(False)
    await set_transition(True)
    assert len(volume) == len(play) == 2
