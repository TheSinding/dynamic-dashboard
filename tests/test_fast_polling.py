"""Fast car polling through the Home Assistant update_entity action."""

from asyncio import Event
from datetime import timedelta

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.dynamic_dashboard.const import CONF_CAR_ONLINE, CONF_CAR_TRACKER, DOMAIN


async def _setup_dashboard(hass, options):
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _advance(hass, freezer, seconds=60):
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()


async def test_online_car_is_not_polled_without_opt_in(hass, freezer):
    calls = async_mock_service(hass, "homeassistant", "update_entity")
    tracker, online = "device_tracker.car", "binary_sensor.car_online"
    hass.states.async_set(tracker, "not_home")
    hass.states.async_set(online, "on")
    await _setup_dashboard(hass, {CONF_CAR_TRACKER: tracker, CONF_CAR_ONLINE: online})

    await _advance(hass, freezer)
    assert not calls


async def test_unload_cancels_an_in_flight_car_refresh(hass, freezer):
    started, cancelled = Event(), Event()

    async def refresh(_call):
        started.set()
        try:
            await Event().wait()
        finally:
            cancelled.set()

    hass.services.async_register("homeassistant", "update_entity", refresh)
    tracker, online = "device_tracker.car", "binary_sensor.car_online"
    hass.states.async_set(tracker, "not_home")
    hass.states.async_set(online, "on")
    entry = await _setup_dashboard(
        hass, {CONF_CAR_TRACKER: tracker, CONF_CAR_ONLINE: online, "fast_polling": True}
    )
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass, dt_util.utcnow())
    await started.wait()

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert cancelled.is_set()


async def test_moving_car_is_polled_each_minute_until_home_or_unload(hass, freezer):
    calls = async_mock_service(hass, "homeassistant", "update_entity")
    tracker = "device_tracker.car"
    speed = "sensor.speed"
    hass.states.async_set(tracker, "home")
    hass.states.async_set(speed, "12.5")
    hass.states.async_set("binary_sensor.car_online", "off")
    entry = await _setup_dashboard(
        hass,
        {
            "fast_polling": True,
            "car_tracker": tracker,
            "car_speed": speed,
            "car_online": "binary_sensor.car_online",
            "car_nav_eta": "sensor.eta",
            "car_nav_distance": "sensor.distance",
            "car_traffic_delay": "sensor.traffic",
            "car_route": "device_tracker.destination",
            "car_battery": "sensor.battery",
        },
    )

    await _advance(hass, freezer)
    assert not calls
    hass.states.async_set(tracker, "not_home")
    await _advance(hass, freezer, 59)
    assert not calls
    await _advance(hass, freezer, 1)
    assert len(calls) == 1
    await _advance(hass, freezer)
    targets = {
        tracker,
        speed,
        "sensor.eta",
        "sensor.distance",
        "sensor.traffic",
        "device_tracker.destination",
    }
    assert [set(call.data["entity_id"]) for call in calls] == [targets, targets]

    hass.states.async_set(tracker, "home")
    await _advance(hass, freezer)
    assert len(calls) == 2

    hass.states.async_set(tracker, "not_home")
    hass.states.async_set(speed, "0")
    await _advance(hass, freezer)
    assert len(calls) == 2

    hass.states.async_set(speed, "12.5")
    await _advance(hass, freezer)
    assert len(calls) == 3
    assert await hass.config_entries.async_unload(entry.entry_id)
    await _advance(hass, freezer)
    assert len(calls) == 3


@pytest.mark.parametrize(
    ("enabled", "tracker"),
    [(True, "device_tracker.car"), (False, "device_tracker.car"), (True, None)],
    ids=["enabled", "disabled", "no-car"],
)
async def test_online_car_polling_respects_options_and_stops_when_parked(
    hass, freezer, enabled, tracker
):
    calls = async_mock_service(hass, "homeassistant", "update_entity")
    hass.states.async_set("device_tracker.car", "not_home")
    hass.states.async_set("binary_sensor.car_online", "on")
    options = {"fast_polling": enabled, "car_online": "binary_sensor.car_online"}
    if tracker:
        options["car_tracker"] = tracker
    if not enabled or not tracker:
        options["car_speed"] = "sensor.speed"
        hass.states.async_set("sensor.speed", "12.5")
    await _setup_dashboard(hass, options)

    await _advance(hass, freezer)
    expected = [[tracker]] if enabled and tracker else []
    assert [call.data["entity_id"] for call in calls] == expected

    hass.states.async_set("binary_sensor.car_online", "off")
    await _advance(hass, freezer)
    assert [call.data["entity_id"] for call in calls] == expected
