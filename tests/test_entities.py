"""Dynamic Dashboard entities through Home Assistant's state machine."""

from datetime import timedelta

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)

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
        "entry_door": "binary_sensor.door",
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
    entry = await setup_dashboard(hass, options)

    house = "sensor.dynamic_dashboard_house_context"
    presence = "binary_sensor.dynamic_dashboard_downstairs_presence"
    all_clear = "binary_sensor.dynamic_dashboard_all_clear"
    assert hass.states.get(house).state == "evening"
    assert hass.states.get(house).attributes["device_class"] == "enum"
    registry_entry = er.async_get(hass).async_get(house)
    assert registry_entry.translation_key == "house_context"
    assert registry_entry.unique_id == f"{entry.entry_id}_house_context"
    device = dr.async_get(hass).async_get(registry_entry.device_id)
    assert device.name == "Dynamic Dashboard"
    assert device.entry_type == dr.DeviceEntryType.SERVICE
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

    hass.states.async_set("binary_sensor.door", "on")
    await hass.async_block_till_done()
    assert hass.states.get(house).state == "leaving"
    hass.states.async_set("binary_sensor.door", "off")
    await hass.async_block_till_done()
    assert hass.states.get(house).state == "leaving"

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(house).state == "leaving"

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


async def test_controls_change_house_context_and_restore_from_saved_states(hass, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-01-01T22:00:00+00:00")
    hass.states.async_set("person.alex", "home")
    hass.states.async_set("binary_sensor.room", "off")
    hass.states.async_set("sun.sun", "below_horizon")
    freezer.tick(timedelta(minutes=11))
    entry = await setup_dashboard(
        hass, {"persons": ["person.alex"], "presence_sensors": ["binary_sensor.room"]}
    )

    house = "sensor.dynamic_dashboard_house_context"
    override = "select.dynamic_dashboard_house_context_override"
    snooze = "switch.dynamic_dashboard_bedtime_snooze"
    chime = "switch.dynamic_dashboard_dashboard_chime"

    async def call(entity_id, service, **data):
        await hass.services.async_call(
            entity_id.split(".", 1)[0], service, {"entity_id": entity_id, **data}, blocking=True
        )
        await hass.async_block_till_done()

    assert hass.states.get(house).state == "bedtime"
    assert hass.states.get(override).state == "auto"
    assert hass.states.get(snooze).state == "off"
    assert hass.states.get(chime).state == "on"
    await call(snooze, "turn_on")
    assert hass.states.get(house).state == "evening"
    await call(override, "select_option", option="away")
    assert hass.states.get(house).state == "away"
    await call(chime, "turn_off")

    saved = [hass.states.get(entity_id) for entity_id in (snooze, chime, override)]
    assert await hass.config_entries.async_unload(entry.entry_id)
    mock_restore_cache(hass, saved)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(override).state == "away"
    assert hass.states.get(snooze).state == "on"
    assert hass.states.get(chime).state == "off"
    assert hass.states.get(house).state == "away"
    await call(override, "select_option", option="auto")
    assert hass.states.get(house).state == "evening"
    await call(snooze, "turn_off")
    assert hass.states.get(house).state == "bedtime"


async def test_optional_car_entities_follow_sources_and_remind_once_per_arrival(hass, freezer):
    freezer.move_to("2026-01-01T20:00:00+00:00")
    options = {
        "car_tracker": "device_tracker.car",
        "car_battery": "sensor.battery",
        "car_range": "sensor.range",
        "car_cable": "binary_sensor.cable",
        "car_lock": "lock.car",
        "car_covers": ["cover.trunk"],
        "car_route": "device_tracker.destination",
        "car_nav_eta": "sensor.eta",
        "car_nav_distance": "sensor.distance",
        "car_traffic_delay": "sensor.traffic",
        "plug_reminder_delay": 5,
    }
    tracker = "device_tracker.car"
    route = "device_tracker.destination"
    cable = "binary_sensor.cable"
    eta = "2026-01-01T20:20:00+00:00"
    for entity_id, state in {
        tracker: "not_home",
        cable: "off",
        "sensor.battery": "38",
        "sensor.range": "135",
        "lock.car": "unlocked",
        "cover.trunk": "open",
        "sensor.eta": eta,
        "sensor.distance": "12.5",
        "sensor.traffic": "2",
    }.items():
        hass.states.async_set(entity_id, state)
    hass.states.async_set(
        route, "home", {"latitude": hass.config.latitude, "longitude": hass.config.longitude}
    )
    entry = await setup_dashboard(hass, options)

    car = "sensor.dynamic_dashboard_car_context"
    needs_plug = "binary_sensor.dynamic_dashboard_car_needs_plug"
    unsecured = "binary_sensor.dynamic_dashboard_car_unsecured"
    reminder = "binary_sensor.dynamic_dashboard_car_plug_reminder"
    dismiss = "button.dynamic_dashboard_dismiss_car_plug_reminder"
    all_clear = "binary_sensor.dynamic_dashboard_all_clear"
    state = hass.states.get(car)
    assert state.state == "heading_home"
    assert state.attributes["eta"] == eta
    assert state.attributes["minutes_left"] == 20
    assert state.attributes["distance_km"] == 12.5
    assert state.attributes["traffic_delay_min"] == 2
    assert hass.states.get(all_clear).state == "on"

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(tracker, "home")
    await hass.async_block_till_done()
    state = hass.states.get(car)
    assert state.state == "home"
    assert state.attributes["eta"] is None
    assert state.attributes["battery"] == 38
    assert state.attributes["range_km"] == 135
    assert state.attributes["plugged"] is False
    assert state.attributes["secured"] is False
    assert state.attributes["problems"] == ["unlocked", "cover.trunk"]
    assert hass.states.get(unsecured).state == "on"
    assert hass.states.get(unsecured).attributes["problems"] == ["unlocked", "cover.trunk"]
    assert hass.states.get(needs_plug).state == "on"
    assert hass.states.get(all_clear).state == "off"
    assert hass.states.get(reminder).state == "off"

    freezer.tick(timedelta(minutes=4))
    hass.states.async_set(tracker, "home", {"gps_accuracy": 10})
    await hass.async_block_till_done()
    assert hass.states.get(car).attributes["last_seen"] == "2026-01-01T20:05:00+00:00"
    assert hass.states.get(reminder).state == "off"
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert hass.states.get(reminder).state == "on"

    await hass.services.async_call("button", "press", {"entity_id": dismiss}, blocking=True)
    assert hass.states.get(reminder).state == "off"
    hass.states.async_set(cable, "on")
    await hass.async_block_till_done()
    assert hass.states.get(needs_plug).state == "off"
    hass.states.async_set(cable, "off")
    await hass.async_block_till_done()
    assert hass.states.get(reminder).state == "off"

    # Unavailable reports don't constitute a departure and re-arrival.
    hass.states.async_set(tracker, "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(car).state == "unavailable"
    hass.states.async_set(tracker, "home")
    freezer.tick(timedelta(minutes=6))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert hass.states.get(reminder).state == "off"

    hass.states.async_set(tracker, "not_home")
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(tracker, "home")
    await hass.async_block_till_done()
    assert hass.states.get(reminder).state == "off"
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass, dt_util.utcnow(), fire_all=True)
    await hass.async_block_till_done()
    assert hass.states.get(reminder).state == "on"

    hass.config_entries.async_update_entry(entry, options={})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert all(
        hass.states.get(entity_id) is None
        for entity_id in (car, needs_plug, unsecured, reminder, dismiss)
    )
    assert hass.states.get(all_clear).state == "on"
