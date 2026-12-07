"""Dynamic Dashboard entities through Home Assistant's state machine."""

from datetime import timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.dynamic_dashboard.const import DOMAIN


async def setup_dashboard(hass, options):
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_dashboard_entities_follow_sources_and_bedtime_deadline(hass, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-01-01T22:00:00+00:00")
    options = {
        "persons": ["person.alex"],
        "presence_sensors": ["binary_sensor.room", "binary_sensor.missing"],
        "lights": ["light.room"],
        "doors": ["binary_sensor.door"],
        "media": ["media_player.room"],
    }
    for entity_id, state in {
        "person.alex": "home",
        "sun.sun": "below_horizon",
        "binary_sensor.room": "on",
        "light.room": "on",
        "binary_sensor.door": "on",
        "media_player.room": "paused",
    }.items():
        hass.states.async_set(entity_id, state)
    freezer.tick(timedelta(minutes=11))
    await setup_dashboard(hass, options)

    house = "sensor.dynamic_dashboard_house_context"
    presence = "binary_sensor.dynamic_dashboard_downstairs_presence"
    all_clear = "binary_sensor.dynamic_dashboard_all_clear"
    assert hass.states.get(house).state == "evening"
    assert hass.states.get(house).attributes["device_class"] == "enum"
    assert hass.states.get(presence).state == "on"
    assert hass.states.get(presence).attributes["unavailable_sensors"] == ["binary_sensor.missing"]
    for key, source in {
        "lights_on": "light.room",
        "doors_open": "binary_sensor.door",
        "media_on": "media_player.room",
    }.items():
        state = hass.states.get(f"sensor.dynamic_dashboard_{key}")
        assert state.state == "1"
        assert state.attributes["entities"] == [source]
    assert hass.states.get(all_clear).state == "off"

    hass.states.async_set("binary_sensor.room", "off")
    hass.states.async_set("light.room", "off")
    hass.states.async_set("binary_sensor.door", "off")
    hass.states.async_set("media_player.room", "idle")
    await hass.async_block_till_done()
    assert hass.states.get(presence).state == "off"
    assert hass.states.get(house).state == "evening"
    assert hass.states.get(all_clear).state == "on"

    freezer.tick(timedelta(minutes=10))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    state = hass.states.get(house)
    assert state.state == "bedtime"
    assert state.attributes["latched"] is True
    assert state.attributes["since"] == "2026-01-01T22:21:00+00:00"
    assert "binary_sensor.missing" in state.attributes["reason"]

    hass.states.async_set("binary_sensor.room", "on")
    await hass.async_block_till_done()
    assert hass.states.get(house).state == "evening"
    assert hass.states.get(house).attributes["latched"] is False
