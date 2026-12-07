"""Config flow for Dynamic Dashboard."""

from __future__ import annotations

from typing import Any

import probatio as p
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import selector as s

from . import const as c


def _entity(
    domain: str | None = None,
    *,
    multiple: bool = False,
    device_class: str | list[str] | None = None,
) -> s.EntitySelector:
    config = s.EntitySelectorConfig(multiple=multiple)
    if domain is not None:
        config["filter"] = s.EntityFilterSelectorConfig(domain=domain)
        if device_class is not None:
            config["filter"]["device_class"] = device_class
    return s.EntitySelector(config)


def _number(*, step: float = 1, maximum: float | None = None) -> s.NumberSelector:
    config = s.NumberSelectorConfig(min=0, step=step, mode=s.NumberSelectorMode.BOX)
    if maximum is not None:
        config["max"] = maximum
    return s.NumberSelector(config)


_PEOPLE = p.Schema(
    {
        p.Required(c.CONF_PERSONS, default=list): _entity("person", multiple=True),
        p.Required(c.CONF_PRESENCE_SENSORS, default=list): _entity(
            "binary_sensor", multiple=True, device_class=["occupancy", "motion", "presence"]
        ),
        p.Optional(c.CONF_ENTRY_DOOR): _entity("binary_sensor", device_class="door"),
    }
)
_CAR = p.Schema(
    {
        p.Optional(c.CONF_CAR_TRACKER): _entity("device_tracker"),
        p.Optional(c.CONF_CAR_SPEED): _entity("sensor"),
        p.Optional(c.CONF_CAR_ONLINE): _entity("binary_sensor"),
        p.Optional(c.CONF_CAR_BATTERY): _entity("sensor"),
        p.Optional(c.CONF_CAR_RANGE): _entity("sensor"),
        p.Optional(c.CONF_CAR_CABLE): _entity("binary_sensor"),
        p.Optional(c.CONF_CAR_LOCK): _entity("lock"),
        p.Optional(c.CONF_CAR_COVERS): _entity("cover", multiple=True),
        p.Optional(c.CONF_CAR_NAV_ETA): _entity("sensor", device_class="timestamp"),
        p.Optional(c.CONF_CAR_NAV_DISTANCE): _entity("sensor"),
        p.Optional(c.CONF_CAR_TRAFFIC_DELAY): _entity("sensor"),
        p.Optional(c.CONF_CAR_ROUTE): _entity("device_tracker"),
    }
)
_CHECKS = p.Schema(
    {
        p.Optional(c.CONF_LIGHTS): _entity("light", multiple=True),
        p.Optional(c.CONF_DOORS): _entity("binary_sensor", multiple=True, device_class="door"),
        p.Optional(c.CONF_MEDIA): _entity("media_player", multiple=True),
    }
)
_CONTENT = p.Schema(
    {
        p.Optional(c.CONF_WEATHER): _entity("weather"),
        p.Optional(c.CONF_CALENDAR): _entity("calendar"),
        p.Optional(c.CONF_PV_SENSORS): _entity("sensor", multiple=True),
        p.Optional(c.CONF_PREHEAT): _entity(),
    }
)
_TIMES = (
    c.CONF_BEDTIME_START,
    c.CONF_BEDTIME_END,
    c.CONF_LATCH_END,
    c.CONF_MORNING_START,
    c.CONF_MORNING_END,
)
_MINUTES = (
    c.CONF_QUIET_MINUTES,
    c.CONF_ARRIVING_MINUTES,
    c.CONF_LEAVING_MINUTES,
    c.CONF_SNOOZE_MINUTES,
    c.CONF_PLUG_REMINDER_DELAY,
)
_BEHAVIOUR = p.Schema(
    {
        **{p.Required(key, default=c.DEFAULTS[key]): s.TimeSelector() for key in _TIMES},
        **{p.Required(key, default=c.DEFAULTS[key]): _number() for key in _MINUTES},
        p.Required(c.CONF_PLUG_THRESHOLD, default=c.DEFAULTS[c.CONF_PLUG_THRESHOLD]): _number(
            maximum=100
        ),
        p.Optional(c.CONF_CHIME_PLAYER): _entity("media_player"),
        p.Optional(c.CONF_CHIME_FALLBACK): _entity("media_player"),
        p.Required(c.CONF_CHIME_VOLUME, default=c.DEFAULTS[c.CONF_CHIME_VOLUME]): _number(
            step=0.01, maximum=1
        ),
        p.Required(
            c.CONF_FAST_POLLING, default=c.DEFAULTS[c.CONF_FAST_POLLING]
        ): s.BooleanSelector(),
    }
)

type _Input = dict[str, Any]


class DynamicDashboardConfigFlow(ConfigFlow, domain=c.DOMAIN):
    """Set up a Dynamic Dashboard entry."""

    VERSION = 1

    def __init__(self) -> None:
        """Collect values until the final step is submitted."""
        super().__init__()
        self._draft: _Input = {}

    async def async_step_user(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select people and presence sensors."""
        errors = {}
        if user_input is not None:
            if not user_input.get(c.CONF_PERSONS):
                errors[c.CONF_PERSONS] = "persons_required"
            if not user_input.get(c.CONF_PRESENCE_SENSORS):
                errors[c.CONF_PRESENCE_SENSORS] = "presence_sensors_required"
            if not errors:
                self._draft.update(user_input)
                return await self.async_step_car()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(_PEOPLE, user_input),
            errors=errors,
        )

    async def async_step_car(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select the optional car entities."""
        errors = {}
        if user_input is not None:
            selected = {key: value for key, value in user_input.items() if value}
            if selected and c.CONF_CAR_TRACKER not in selected:
                errors[c.CONF_CAR_TRACKER] = "car_tracker_required"
            else:
                self._draft.update(selected)
                return await self.async_step_checks()
        return self.async_show_form(
            step_id="car",
            data_schema=self.add_suggested_values_to_schema(_CAR, user_input),
            errors=errors,
        )

    async def async_step_checks(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select entities for the bedtime checklist."""
        if user_input is not None:
            self._draft.update(user_input)
            return await self.async_step_content()
        return self.async_show_form(step_id="checks", data_schema=_CHECKS)

    async def async_step_content(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select optional dashboard content."""
        if user_input is not None:
            self._draft.update(user_input)
            return await self.async_step_behaviour()
        return self.async_show_form(step_id="content", data_schema=_CONTENT)

    async def async_step_behaviour(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Set times, chime settings and other behaviour."""
        if user_input is not None:
            self._draft.update(user_input)
            return self.async_create_entry(title=c.DEFAULT_NAME, data={}, options=self._draft)
        return self.async_show_form(step_id="behaviour", data_schema=_BEHAVIOUR, last_step=True)
