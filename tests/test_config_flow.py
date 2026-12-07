"""Config flow tests."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dynamic_dashboard import const as c

PEOPLE = {
    c.CONF_PERSONS: ["person.resident"],
    c.CONF_PRESENCE_SENSORS: ["binary_sensor.hall_motion"],
    c.CONF_ENTRY_DOOR: "binary_sensor.front_door",
}
CAR = {
    c.CONF_CAR_TRACKER: "device_tracker.car",
    c.CONF_CAR_SPEED: "sensor.car_speed",
    c.CONF_CAR_ONLINE: "binary_sensor.car_online",
    c.CONF_CAR_BATTERY: "sensor.car_battery",
    c.CONF_CAR_RANGE: "sensor.car_range",
    c.CONF_CAR_CABLE: "binary_sensor.charge_cable",
    c.CONF_CAR_CHARGING: "sensor.charging",
    c.CONF_CAR_LOCK: "lock.car",
    c.CONF_CAR_COVERS: ["cover.trunk", "cover.windows"],
    c.CONF_CAR_NAV_ETA: "sensor.car_eta",
    c.CONF_CAR_NAV_DISTANCE: "sensor.car_distance",
    c.CONF_CAR_TRAFFIC_DELAY: "sensor.car_traffic_delay",
    c.CONF_CAR_ROUTE: "device_tracker.route",
}
CHECKS = {
    c.CONF_LIGHTS: ["light.hall"],
    c.CONF_DOORS: ["binary_sensor.front_door"],
    c.CONF_MEDIA: ["media_player.tv"],
}
CONTENT = {
    c.CONF_WEATHER: "weather.home",
    c.CONF_CALENDAR: "calendar.family",
    c.CONF_PV_SENSORS: ["sensor.solar_power"],
    c.CONF_PREHEAT: "switch.car_preheat",
}
CHIME = {
    c.CONF_CHIME_PLAYER: "media_player.hall",
    c.CONF_CHIME_FALLBACK: "media_player.kitchen",
}


async def test_user_flow_saves_options_with_car_and_behaviour_defaults(hass: HomeAssistant) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(c.DOMAIN, context={"source": config_entries.SOURCE_USER})
    for step, values in (
        ("user", PEOPLE),
        ("car", CAR),
        ("checks", CHECKS),
        ("content", CONTENT),
        ("behaviour", CHIME),
    ):
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == step
        result = await flow.async_configure(result["flow_id"], values)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.title == "Dynamic Dashboard"
    assert entry.data == {}
    assert entry.options == PEOPLE | CAR | CHECKS | CONTENT | c.DEFAULTS | CHIME


async def test_user_flow_skips_car_when_no_entities_are_selected(hass: HomeAssistant) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(c.DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow_id = result["flow_id"]
    for values in (PEOPLE, {c.CONF_CAR_COVERS: []}, {}, {}, {}):
        result = await flow.async_configure(flow_id, values)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options == PEOPLE | c.DEFAULTS


async def test_user_flow_requires_a_person_and_presence_sensor(hass: HomeAssistant) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(c.DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow_id = result["flow_id"]

    result = await flow.async_configure(flow_id, {c.CONF_PERSONS: []})
    assert result["step_id"] == "user"
    assert result["errors"] == {
        c.CONF_PERSONS: "persons_required",
        c.CONF_PRESENCE_SENSORS: "presence_sensors_required",
    }

    result = await flow.async_configure(flow_id, PEOPLE)
    assert result["step_id"] == "car"


async def test_user_flow_requires_a_tracker_when_car_entities_are_selected(
    hass: HomeAssistant,
) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(c.DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow_id = result["flow_id"]
    await flow.async_configure(flow_id, PEOPLE)

    result = await flow.async_configure(flow_id, {c.CONF_CAR_SPEED: "sensor.car_speed"})
    assert result["step_id"] == "car"
    assert result["errors"] == {c.CONF_CAR_TRACKER: "car_tracker_required"}

    result = await flow.async_configure(flow_id, CAR)
    assert result["step_id"] == "checks"


async def test_behaviour_requires_whole_minutes_and_stores_canonical_time(
    hass: HomeAssistant,
) -> None:
    flow = hass.config_entries.flow
    result = await flow.async_init(c.DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow_id = result["flow_id"]
    for values in (PEOPLE, {}, {}, {}):
        result = await flow.async_configure(flow_id, values)

    result = await flow.async_configure(flow_id, {c.CONF_QUIET_MINUTES: 1.5})
    assert result["step_id"] == "behaviour"
    assert result["errors"] == {c.CONF_QUIET_MINUTES: "whole_minutes_required"}

    result = await flow.async_configure(
        flow_id, {c.CONF_QUIET_MINUTES: 5.0, c.CONF_BEDTIME_START: "22:15"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options[c.CONF_BEDTIME_START] == "22:15:00"
    minutes = result["result"].options[c.CONF_QUIET_MINUTES]
    assert isinstance(minutes, int) and minutes == 5


async def test_options_flow_prefills_each_step_and_reloads_after_saving(
    hass: HomeAssistant,
) -> None:
    old_behaviour = c.DEFAULTS | CHIME | {c.CONF_QUIET_MINUTES: 15}
    entry = MockConfigEntry(
        domain=c.DOMAIN, data={}, options=PEOPLE | CAR | CHECKS | CONTENT | old_behaviour
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    states = []
    entry.async_on_state_change(lambda: states.append(entry.state))

    new_people = PEOPLE | {c.CONF_PERSONS: ["person.guest"]}
    new_checks = CHECKS | {c.CONF_LIGHTS: ["light.kitchen"]}
    new_content = {c.CONF_WEATHER: "weather.local"}
    new_behaviour = old_behaviour | {
        c.CONF_FAST_POLLING: True,
        c.CONF_QUIET_MINUTES: 20,
        c.CONF_SNOOZE_MINUTES: c.MAX_SNOOZE_MINUTES,
    }
    flow = hass.config_entries.options
    result = await flow.async_init(entry.entry_id)
    for step, original, updated in (
        ("init", PEOPLE, new_people),
        ("car", CAR, {}),
        ("checks", CHECKS, new_checks),
        ("content", CONTENT, new_content),
        ("behaviour", old_behaviour, new_behaviour),
    ):
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == step
        suggested = {
            key.schema: key.description["suggested_value"]
            for key in result["data_schema"].schema
            if key.description and "suggested_value" in key.description
        }
        assert suggested == original
        result = await flow.async_configure(result["flow_id"], updated)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == new_people | new_checks | new_content | new_behaviour
    assert entry.data == {}
    await hass.async_block_till_done()
    assert config_entries.ConfigEntryState.UNLOAD_IN_PROGRESS in states
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_single_instance(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=c.DOMAIN, data={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        c.DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_setup_and_unload(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=c.DOMAIN, data={}, title="Hallway")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED
