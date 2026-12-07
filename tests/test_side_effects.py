"""Dashboard side effects observed through Home Assistant boundaries."""

from asyncio import Event, wait_for
from datetime import timedelta

import pytest
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.dynamic_dashboard import const as c

from .helpers import setup_dashboard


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
            c.CONF_CHIME_PLAYER: "media_player.primary",
            c.CONF_CHIME_FALLBACK: "media_player.backup",
            c.CONF_CHIME_VOLUME: 0.21,
            c.CONF_CAR_TRACKER: tracker,
            c.CONF_CAR_BATTERY: "sensor.battery",
            c.CONF_CAR_CABLE: cable,
            c.CONF_PLUG_REMINDER_DELAY: 0,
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
            "media_content_id": f"{hass.config.internal_url}{c.CHIME_URL}",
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


async def test_unload_cancels_an_in_flight_chime(hass):
    hass.config.internal_url = "http://ha.example.test:8123"
    player = "media_player.chime"
    hass.states.async_set(player, "idle")
    async_mock_service(hass, c.HA_MEDIA_PLAYER, "volume_set")
    started, cancelled, release = Event(), Event(), Event()

    async def play(_call):
        started.set()
        try:
            await release.wait()
        finally:
            cancelled.set()

    hass.services.async_register(c.HA_MEDIA_PLAYER, "play_media", play)
    entry = await setup_dashboard(hass, {c.CONF_CHIME_PLAYER: player})
    try:
        await hass.services.async_call(
            "select",
            "select_option",
            {
                c.ATTR_ENTITY_ID: "select.dynamic_dashboard_house_context_override",
                "option": "bedtime",
            },
            blocking=True,
        )
        await wait_for(started.wait(), timeout=2)
        assert await wait_for(hass.config_entries.async_unload(entry.entry_id), timeout=2)
        assert cancelled.is_set()
    finally:
        release.set()


async def test_missing_entity_repair_waits_for_startup_and_clears_on_return(hass, freezer):
    hass.states.async_set("light.unavailable", "unavailable")
    await setup_dashboard(
        hass, {c.CONF_LIGHTS: ["light.missing", "light.unavailable", "light.late"]}
    )
    registry = ir.async_get(hass)

    def dashboard_issues():
        return {
            issue.translation_placeholders["entity_id"]
            for issue in registry.issues.values()
            if issue.domain == c.DOMAIN
        }

    assert dashboard_issues() == set()
    hass.states.async_set("light.late", "off")
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert dashboard_issues() == {"light.missing"}

    hass.states.async_set("light.missing", "on")
    await hass.async_block_till_done()
    assert dashboard_issues() == set()
