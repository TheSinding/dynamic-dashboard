"""Dynamic Dashboard actions through Home Assistant's service registry."""

from datetime import timedelta

import pytest
from homeassistant.core import Context
from homeassistant.exceptions import Unauthorized
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.dynamic_dashboard import const as c

from .helpers import setup_dashboard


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
            c.CONF_LIGHTS: ["light.room", "light.hall", "light.missing"],
            c.CONF_MEDIA: ["media_player.room", "media_player.hall", "media_player.missing"],
            c.CONF_CAR_LOCK: "lock.car",
        },
    )

    await hass.services.async_call(c.DOMAIN, c.SERVICE_LIGHTS_OFF, blocking=True)
    assert [call.data["entity_id"] for call in lights] == [["light.room"]]
    assert not media and not locks

    await hass.services.async_call(c.DOMAIN, c.SERVICE_GOOD_NIGHT, blocking=True)
    assert [call.data["entity_id"] for call in lights] == [["light.room"], ["light.room"]]
    assert [call.data["entity_id"] for call in media] == [["media_player.room"]]
    assert [call.data["entity_id"] for call in locks] == [["lock.car"]]

    hass.states.async_set("light.room", "off")
    hass.states.async_set("media_player.room", "unavailable")
    hass.states.async_set("lock.car", "locked")
    lights.clear()
    media.clear()
    locks.clear()
    await hass.services.async_call(c.DOMAIN, c.SERVICE_GOOD_NIGHT, blocking=True)
    assert not lights and not media and not locks


@pytest.mark.parametrize(
    ("domain", "action", "data", "minutes"),
    [
        (c.DOMAIN, c.SERVICE_SNOOZE, {c.ATTR_MINUTES: 2}, 2),
        (c.DOMAIN, c.SERVICE_SNOOZE, {c.ATTR_MINUTES: c.MAX_SNOOZE_MINUTES}, c.MAX_SNOOZE_MINUTES),
        (c.DOMAIN, c.SERVICE_SNOOZE, {}, 5),
        ("switch", "turn_on", {"entity_id": "switch.dynamic_dashboard_bedtime_snooze"}, 5),
    ],
)
async def test_snooze_expires_for_both_actions(hass, freezer, domain, action, data, minutes):
    snooze = "switch.dynamic_dashboard_bedtime_snooze"
    entry = await setup_dashboard(hass, {c.CONF_SNOOZE_MINUTES: 5})

    await hass.services.async_call(domain, action, data, blocking=True)
    assert hass.states.is_state(snooze, "on")
    freezer.tick(timedelta(seconds=30))
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=minutes, seconds=-31))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert hass.states.is_state(snooze, "on")
    freezer.tick(timedelta(seconds=1))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert hass.states.is_state(snooze, "off")


async def test_snooze_requires_control_permission(hass, hass_read_only_user):
    await setup_dashboard(hass, {})
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            c.DOMAIN,
            c.SERVICE_SNOOZE,
            blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )
    assert hass.states.is_state("switch.dynamic_dashboard_bedtime_snooze", "off")
