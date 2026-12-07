"""Translate HA states into engine inputs and publish the resulting dashboard state."""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import convert
from homeassistant.util import dt as dt_util

from . import const, engine

if TYPE_CHECKING:
    from .switch import BedtimeSnoozeSwitch

_LOGGER = logging.getLogger(__name__)
_MISSING = engine.EntitySnapshot(STATE_UNAVAILABLE, datetime.fromtimestamp(0, UTC))
_FAST_POLL_KEYS = (
    const.CONF_CAR_TRACKER,
    const.CONF_CAR_SPEED,
    const.CONF_CAR_NAV_ETA,
    const.CONF_CAR_NAV_DISTANCE,
    const.CONF_CAR_TRAFFIC_DELAY,
    const.CONF_CAR_ROUTE,
)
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


def _snapshot_state(state: State) -> engine.EntitySnapshot:
    return engine.EntitySnapshot(
        state=state.state,
        last_changed=state.last_changed,
        attributes=state.attributes,
        last_updated=state.last_updated,
    )


@dataclass(frozen=True)
class DashboardOutput:
    """The latest dashboard state, shared by every read-only entity."""

    house: engine.HouseContext
    presence: engine.Presence
    car: engine.CarContext | None
    checks: engine.Checks
    car_plug_reminder: bool


type DashboardEntry = ConfigEntry[DashboardCoordinator]


class DashboardCoordinator(DataUpdateCoordinator[DashboardOutput]):
    """Re-evaluate on source changes and handle periodic dashboard work."""

    def __init__(self, hass: HomeAssistant, entry: DashboardEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=const.DOMAIN, always_update=False)
        self._control_entity_ids: dict[str, str] = {}
        self.snooze_switch: BedtimeSnoozeSwitch | None = None
        self._options = entry.options
        self._entry_door_id: str | None = self._options.get(const.CONF_ENTRY_DOOR) or None
        self._entry_door_opened: engine.EntitySnapshot | None = None
        self._car_tracker_id: str | None = self._options.get(const.CONF_CAR_TRACKER) or None
        options = const.DEFAULTS | self._options
        self._fast_polling = bool(options[const.CONF_FAST_POLLING])
        self._plug_threshold = cast(float, options[const.CONF_PLUG_THRESHOLD])
        self._reminder_delay = cast(int, options[const.CONF_PLUG_REMINDER_DELAY])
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
        door = self._snapshot(self._entry_door_id)
        if door is not None and door.state in (STATE_ON, STATE_OFF):
            self._entry_door_opened = door
        self.async_recompute()
        entry.async_on_unload(
            async_track_state_change_event(
                self.hass,
                self.source_entity_ids | {const.SUN_ENTITY_ID},
                self._async_source_changed,
            )
        )
        entry.async_on_unload(
            async_track_time_interval(self.hass, self._async_minute_tick, timedelta(minutes=1))
        )

    @callback
    def _async_minute_tick(self, _now: datetime) -> None:
        self.async_recompute()
        car = self.data.car
        if not self._fast_polling or car is None or car.state == engine.CAR_HOME:
            return

        online = self._snapshot(self._options.get(const.CONF_CAR_ONLINE))
        speed = self._snapshot(self._options.get(const.CONF_CAR_SPEED))
        value = convert(speed.state, float) if speed is not None else None
        if (online is not None and online.state == STATE_ON) or (value is not None and value > 0):
            targets = list(
                dict.fromkeys(eid for key in _FAST_POLL_KEYS for eid in self._source_ids(key))
            )
            assert self.config_entry is not None
            self.config_entry.async_create_background_task(
                self.hass,
                self.hass.services.async_call(
                    "homeassistant", "update_entity", {ATTR_ENTITY_ID: targets}, blocking=True
                ),
                "refresh dashboard car sources",
            )

    def entity_enabled(self, key: str | None) -> bool:
        """Whether the entry provides an entity for this translation key."""
        return self._car_tracker_id is not None or key not in const.CAR_ENTITY_KEYS

    @callback
    def _async_source_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id, state = event.data["entity_id"], event.data["new_state"]
        if entity_id == self._entry_door_id:
            self._track_door_opening(state)
        self.async_recompute()

    def _track_door_opening(self, door: State | None) -> None:
        if door is not None and door.state == STATE_ON:
            self._entry_door_opened = _snapshot_state(door)

    @callback
    def async_add_transition_listener(
        self, listener: Callable[[DashboardOutput, DashboardOutput], None]
    ) -> Callable[[], None]:
        """Listen for house-state or reminder changes, with no initial notification."""
        previous = self.data

        @callback
        def updated() -> None:
            nonlocal previous
            old, previous = previous, self.data
            if old.house.state != previous.house.state or (
                old.car_plug_reminder != previous.car_plug_reminder
            ):
                listener(old, previous)

        return self.async_add_listener(updated)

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

    async def async_snooze(self, minutes: int | None, context: Context) -> None:
        """Snooze on behalf of an authorized service caller."""
        switch = self.snooze_switch
        if switch is None:
            raise HomeAssistantError("The bedtime snooze switch is not available")
        if context.user_id is not None:
            user = await self.hass.auth.async_get_user(context.user_id)
            if user is None or not user.permissions.check_entity(switch.entity_id, POLICY_CONTROL):
                raise Unauthorized(context=context, entity_id=switch.entity_id)
        switch.async_set_context(context)
        await switch.async_snooze_for(minutes)

    @property
    def snoozed(self) -> bool:
        """Whether the bedtime snooze switch is on."""
        return self._control_state(const.KEY_BEDTIME_SNOOZE) == STATE_ON

    @property
    def chime_enabled(self) -> bool:
        """Whether the dashboard chime switch is on."""
        return self._control_state(const.KEY_DASHBOARD_CHIME) == STATE_ON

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
        return _snapshot_state(state)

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
        tracker = self._snapshot(self._car_tracker_id)
        override = self._control_state(const.KEY_HOUSE_CONTEXT_OVERRIDE)
        house = engine.evaluate_house(
            engine.HouseInput(
                now=now,
                persons=self._sources(const.CONF_PERSONS),
                presence=presence,
                entry_door=self._entry_door_opened,
                car_tracker=tracker,
                sun=self._snapshot(const.SUN_ENTITY_ID),
                snoozed=self.snoozed,
                override=override if override in engine.HOUSE_STATES else engine.AUTO,
                previous=self.data.house if self.data is not None else None,
                options=self._house_options,
            )
        )
        car = self._evaluate_car(now, tracker)
        checks = engine.evaluate_checks(
            engine.ChecksInput(
                lights=self._sources(const.CONF_LIGHTS),
                doors=self._sources(const.CONF_DOORS),
                media=self._sources(const.CONF_MEDIA),
                car=car,
                plug_threshold=self._plug_threshold,
            )
        )
        last_press = self._control_state(const.KEY_DISMISS_CAR_PLUG_REMINDER)
        dismissed_at = dt_util.parse_datetime(last_press) if last_press else None
        reminder = engine.evaluate_reminder(
            engine.ReminderInput(
                now=now,
                car=car,
                arrived_at=tracker.last_changed
                if tracker and tracker.state == engine.HOME
                else None,
                dismissed_at=dismissed_at if dismissed_at and dismissed_at.tzinfo else None,
                house_state=house.state,
                plug_threshold=self._plug_threshold,
                delay_minutes=self._reminder_delay,
            )
        )
        return DashboardOutput(house, engine.evaluate_presence(presence), car, checks, reminder)

    def _evaluate_car(
        self, now: datetime, tracker: engine.EntitySnapshot | None
    ) -> engine.CarContext | None:
        def source(key: str) -> engine.EntitySnapshot | None:
            return self._snapshot(self._options.get(key))

        return engine.evaluate_car(
            engine.CarInput(
                now=now,
                home=(self.hass.config.latitude, self.hass.config.longitude),
                tracker=tracker,
                speed=source(const.CONF_CAR_SPEED),
                online=source(const.CONF_CAR_ONLINE),
                battery=source(const.CONF_CAR_BATTERY),
                range_km=source(const.CONF_CAR_RANGE),
                cable=source(const.CONF_CAR_CABLE),
                lock=source(const.CONF_CAR_LOCK),
                covers=self._sources(const.CONF_CAR_COVERS),
                nav_eta=source(const.CONF_CAR_NAV_ETA),
                nav_distance=source(const.CONF_CAR_NAV_DISTANCE),
                traffic_delay=source(const.CONF_CAR_TRAFFIC_DELAY),
                route=source(const.CONF_CAR_ROUTE),
            )
        )
