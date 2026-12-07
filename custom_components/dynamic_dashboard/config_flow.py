"""Config flow for Dynamic Dashboard."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import probatio as p
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryBaseFlow,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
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
        p.Optional(c.CONF_CAR_CHARGING): _entity("sensor"),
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
        **{
            p.Required(key, default=c.DEFAULTS[key]): _number(
                maximum=c.MAX_SNOOZE_MINUTES if key == c.CONF_SNOOZE_MINUTES else None
            )
            for key in _MINUTES
        },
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


class _DashboardSteps(ConfigEntryBaseFlow):
    """Share the wizard between initial setup and options editing."""

    def __init__(self) -> None:
        super().__init__()
        self._initial_values: Mapping[str, Any] = {}
        # Rebuild from submissions so clearing an optional field removes it.
        self._draft: _Input = {}

    def _show_step(
        self,
        step_id: str,
        schema: p.Schema,
        user_input: _Input | None = None,
        errors: dict[str, str] | None = None,
        *,
        last_step: bool = False,
    ) -> ConfigFlowResult:
        values = self._initial_values if user_input is None else user_input
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, values),
            errors=errors,
            last_step=last_step,
        )

    async def _async_people(self, step_id: str, user_input: _Input | None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if not user_input.get(c.CONF_PERSONS):
                errors[c.CONF_PERSONS] = "persons_required"
            if not user_input.get(c.CONF_PRESENCE_SENSORS):
                errors[c.CONF_PRESENCE_SENSORS] = "presence_sensors_required"
            if not errors:
                self._draft.update(user_input)
                return await self.async_step_car()
        return self._show_step(step_id, _PEOPLE, user_input, errors)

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
        return self._show_step("car", _CAR, user_input, errors)

    async def async_step_checks(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select entities for the bedtime checklist."""
        if user_input is not None:
            self._draft.update(user_input)
            return await self.async_step_content()
        return self._show_step("checks", _CHECKS)

    async def async_step_content(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Select optional dashboard content."""
        if user_input is not None:
            self._draft.update(user_input)
            return await self.async_step_behaviour()
        return self._show_step("content", _CONTENT)

    async def async_step_behaviour(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Set times, chime settings and other behaviour."""
        errors = {}
        if user_input is not None:
            errors = {
                key: "whole_minutes_required"
                for key in _MINUTES
                if not float(user_input[key]).is_integer()
            }
            if not errors:
                self._draft.update(user_input)
                self._draft.update({key: int(user_input[key]) for key in _MINUTES})
                self._draft.update(
                    {key: cv.time(user_input[key]).isoformat(timespec="seconds") for key in _TIMES}
                )
                return self._finish()
        return self._show_step("behaviour", _BEHAVIOUR, user_input, errors, last_step=True)

    def _finish(self) -> ConfigFlowResult:
        raise NotImplementedError


class DynamicDashboardOptionsFlow(_DashboardSteps, OptionsFlowWithReload):
    """Edit dashboard options and reload the entry when they change."""

    async def async_step_init(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Start editing at the people and presence step."""
        self._initial_values = self.config_entry.options
        return await self._async_people("init", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(title="", data=self._draft)


class DynamicDashboardConfigFlow(_DashboardSteps, ConfigFlow, domain=c.DOMAIN):
    """Set up a Dynamic Dashboard entry."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> DynamicDashboardOptionsFlow:
        """Return the options flow for this entry."""
        return DynamicDashboardOptionsFlow()

    async def async_step_user(self, user_input: _Input | None = None) -> ConfigFlowResult:
        """Start setup at the people and presence step."""
        return await self._async_people("user", user_input)

    def _finish(self) -> ConfigFlowResult:
        return self.async_create_entry(title=c.DEFAULT_NAME, data={}, options=self._draft)
