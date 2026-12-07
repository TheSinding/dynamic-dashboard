"""Translate HA states into engine inputs and publish the resulting dashboard state."""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from typing import cast

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import const, engine

_LOGGER = logging.getLogger(__name__)
_MISSING = engine.EntitySnapshot(STATE_UNAVAILABLE, datetime.fromtimestamp(0, UTC))
_SOURCE_KEYS = (
    const.CONF_PERSONS,
    const.CONF_PRESENCE_SENSORS,
    const.CONF_ENTRY_DOOR,
    *const.CAR_KEYS,
    const.CONF_LIGHTS,
    const.CONF_DOORS,
    const.CONF_MEDIA,
    const.CONF_WEATHER,
    const.CONF_CALENDAR,
    const.CONF_PV_SENSORS,
    const.CONF_PREHEAT,
    const.CONF_CHIME_PLAYER,
    const.CONF_CHIME_FALLBACK,
)


@dataclass(frozen=True)
class DashboardOutput:
    """The latest dashboard state, shared by every read-only entity."""

    house: engine.HouseContext
    presence: engine.Presence
    checks: engine.Checks


type DashboardEntry = ConfigEntry[DashboardCoordinator]


class DashboardCoordinator(DataUpdateCoordinator[DashboardOutput]):
    """Re-evaluate on source changes and the minute tick, without polling sources."""

    def __init__(self, hass: HomeAssistant, entry: DashboardEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=const.DOMAIN)
        self._control_entity_ids: dict[str, str] = {}
        self._options = entry.options
        options = const.DEFAULTS | self._options
        self._house_options = engine.Options(
            bedtime_start=time.fromisoformat(cast(str, options[const.CONF_BEDTIME_START])),
            bedtime_end=time.fromisoformat(cast(str, options[const.CONF_BEDTIME_END])),
            latch_end=time.fromisoformat(cast(str, options[const.CONF_LATCH_END])),
            morning_start=time.fromisoformat(cast(str, options[const.CONF_MORNING_START])),
            morning_end=time.fromisoformat(cast(str, options[const.CONF_MORNING_END])),
            quiet_minutes=cast(int, options[const.CONF_QUIET_MINUTES]),
            arriving_minutes=cast(int, options[const.CONF_ARRIVING_MINUTES]),
            leaving_minutes=cast(int, options[const.CONF_LEAVING_MINUTES]),
        )
        self.source_entity_ids = frozenset(
            entity_id for key in _SOURCE_KEYS for entity_id in self._source_ids(key)
        )

    @callback
    def async_start(self, entry: DashboardEntry) -> None:
        """Seed the output and bind subscriptions to the entry lifetime."""
        self.async_recompute()
        entry.async_on_unload(
            async_track_state_change_event(
                self.hass, self.source_entity_ids | {const.SUN_ENTITY_ID}, self.async_recompute
            )
        )
        entry.async_on_unload(
            async_track_time_interval(self.hass, self.async_recompute, timedelta(minutes=1))
        )

    @callback
    def async_watch_control(self, key: str, entity_id: str) -> Callable[[], None]:
        """Listen to a control under its actual entity ID until the entity is removed."""
        self._control_entity_ids[key] = entity_id
        unsubscribe = async_track_state_change_event(self.hass, [entity_id], self.async_recompute)

        @callback
        def remove() -> None:
            unsubscribe()
            self._control_entity_ids.pop(key)

        return remove

    def control_entity_id(self, key: str) -> str | None:
        """Return the active control entity ID, including any registry rename."""
        return self._control_entity_ids.get(key)

    def _control_state(self, key: str) -> str | None:
        entity_id = self.control_entity_id(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    @property
    def snoozed(self) -> bool:
        """Whether the bedtime snooze switch is on."""
        return self._control_state(const.KEY_BEDTIME_SNOOZE) == STATE_ON

    @property
    def chime_enabled(self) -> bool:
        """Whether chimes are enabled (on by default)."""
        return self._control_state(const.KEY_DASHBOARD_CHIME) != STATE_OFF

    def _source_ids(self, key: str) -> list[str]:
        value = self._options.get(key)
        if isinstance(value, str):
            return [value] if value else []
        return value or []

    def _snapshot(self, entity_id: str | None) -> engine.EntitySnapshot | None:
        if entity_id is None:
            return None
        if (state := self.hass.states.get(entity_id)) is None:
            return _MISSING
        return engine.EntitySnapshot(
            state=state.state,
            last_changed=state.last_changed,
            attributes=state.attributes,
            last_updated=state.last_updated,
        )

    def _sources(self, key: str) -> Mapping[str, engine.EntitySnapshot]:
        return {
            entity_id: self._snapshot(entity_id) or _MISSING for entity_id in self._source_ids(key)
        }

    @callback
    def async_recompute(self, _event_or_time=None) -> None:
        """Publish the current result if it differs from the previous one."""
        output = self._evaluate()
        if output != self.data:
            self.async_set_updated_data(output)

    async def _async_update_data(self) -> DashboardOutput:
        """Allow HA's explicit entity update to recompute from local states."""
        return self._evaluate()

    def _evaluate(self) -> DashboardOutput:
        now = dt_util.now()
        presence = self._sources(const.CONF_PRESENCE_SENSORS)
        door = self._snapshot(self._options.get(const.CONF_ENTRY_DOOR))
        override = self._control_state(const.KEY_HOUSE_CONTEXT_OVERRIDE)
        house = engine.evaluate_house(
            engine.HouseInput(
                now=now,
                persons=self._sources(const.CONF_PERSONS),
                presence=presence,
                entry_door=door if door and door.state == STATE_ON else None,
                car_tracker=None,
                sun=self._snapshot(const.SUN_ENTITY_ID),
                snoozed=self.snoozed,
                override=override if override in engine.HOUSE_STATES else engine.AUTO,
                previous=self.data.house if self.data is not None else None,
                options=self._house_options,
            )
        )
        checks = engine.evaluate_checks(
            engine.ChecksInput(
                lights=self._sources(const.CONF_LIGHTS),
                doors=self._sources(const.CONF_DOORS),
                media=self._sources(const.CONF_MEDIA),
                car=None,
            )
        )
        return DashboardOutput(house, engine.evaluate_presence(presence), checks)
