"""Pure decision logic for Dynamic Dashboard.

No Home Assistant imports: everything is passed in as plain snapshots so the
logic is deterministic and unit-testable. The coordinator builds the inputs
and applies side effects.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from typing import Any, Final

HOME: Final = "home"
ON: Final = "on"
UNAVAILABLE_STATES: Final = frozenset({"unavailable", "unknown"})
BELOW_HORIZON: Final = "below_horizon"

AUTO: Final = "auto"
AWAY: Final = "away"
ARRIVING: Final = "arriving"
LEAVING: Final = "leaving"
BEDTIME: Final = "bedtime"
MORNING: Final = "morning"
EVENING: Final = "evening"
DAYTIME: Final = "daytime"
HOUSE_STATES: Final = (MORNING, DAYTIME, EVENING, LEAVING, ARRIVING, AWAY, BEDTIME)


@dataclass(frozen=True)
class EntitySnapshot:
    """Minimal view of an entity state."""

    state: str
    last_changed: datetime
    attributes: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Options:
    """Tunable behaviour. Times are local wall-clock times."""

    bedtime_start: time = time(21, 0)
    bedtime_end: time = time(2, 0)
    latch_end: time = time(5, 30)
    morning_start: time = time(5, 30)
    morning_end: time = time(9, 0)
    quiet_minutes: int = 10
    arriving_minutes: int = 10
    leaving_minutes: int = 2


@dataclass(frozen=True)
class Presence:
    """Combined downstairs presence."""

    on: bool
    off_since: datetime | None
    unavailable: tuple[str, ...] = ()


@dataclass(frozen=True)
class HouseContext:
    """Result of house evaluation."""

    state: str
    since: datetime
    reason: str
    latched: bool = False

    @classmethod
    def latched_since(cls, since: datetime) -> HouseContext:
        """A previous result representing bedtime latched since `since`."""
        return cls(state=BEDTIME, since=since, reason="latched", latched=True)


@dataclass(frozen=True)
class HouseInput:
    """Everything evaluate_house needs."""

    now: datetime
    persons: Mapping[str, EntitySnapshot]
    presence: Mapping[str, EntitySnapshot]
    entry_door: EntitySnapshot | None
    car_tracker: EntitySnapshot | None
    sun: EntitySnapshot | None
    snoozed: bool
    override: str
    previous: HouseContext | None
    options: Options = field(default_factory=Options)


def in_window(t: time, start: time, end: time) -> bool:
    """True if t is in [start, end), supporting windows that cross midnight."""
    if start <= end:
        return start <= t < end
    return t >= start or t < end


def evaluate_presence(sensors: Mapping[str, EntitySnapshot]) -> Presence:
    """Any sensor on → on. Unavailable/unknown count as off but are reported."""
    unavailable = tuple(sorted(eid for eid, s in sensors.items() if s.state in UNAVAILABLE_STATES))
    if any(s.state == ON for s in sensors.values()):
        return Presence(on=True, off_since=None, unavailable=unavailable)
    off_since = max((s.last_changed for s in sensors.values()), default=None)
    return Presence(on=False, off_since=off_since, unavailable=unavailable)


def _recent(snapshot: EntitySnapshot | None, now: datetime, minutes: int) -> bool:
    return snapshot is not None and now - snapshot.last_changed < timedelta(minutes=minutes)


def _bedtime_latched(inp: HouseInput, presence: Presence, someone_home: bool) -> bool:
    opts = inp.options
    t = inp.now.time()
    if presence.on or inp.snoozed:
        return False
    previous_latched = inp.previous is not None and inp.previous.latched
    if previous_latched:
        # Latch holds from bedtime start until latch end (crossing midnight).
        return in_window(t, opts.bedtime_start, opts.latch_end)
    quiet = presence.off_since is None or inp.now - presence.off_since >= timedelta(
        minutes=opts.quiet_minutes
    )
    return someone_home and in_window(t, opts.bedtime_start, opts.bedtime_end) and quiet


def evaluate_house(inp: HouseInput) -> HouseContext:
    """Pick exactly one house context, first match wins."""
    now = inp.now
    presence = evaluate_presence(inp.presence)
    someone_home = any(p.state == HOME for p in inp.persons.values())
    latched = _bedtime_latched(inp, presence, someone_home)

    state, reason = _pick_state(inp, presence, someone_home, latched)

    if presence.unavailable:
        reason += f" (unavailable: {', '.join(presence.unavailable)})"

    since = inp.previous.since if inp.previous and inp.previous.state == state else now
    return HouseContext(state=state, since=since, reason=reason, latched=latched)


def _pick_state(
    inp: HouseInput, presence: Presence, someone_home: bool, latched: bool
) -> tuple[str, str]:
    opts = inp.options
    now = inp.now

    if inp.override != AUTO:
        return inp.override, f"override: {inp.override}"

    if inp.persons and not someone_home:
        return AWAY, "nobody home"

    arrivals = [
        eid
        for eid, s in {
            **inp.persons,
            **({"car": inp.car_tracker} if inp.car_tracker else {}),
        }.items()
        if s.state == HOME and _recent(s, now, opts.arriving_minutes)
    ]
    if arrivals:
        return ARRIVING, f"arrived: {', '.join(arrivals)}"

    if not presence.on and _recent(inp.entry_door, now, opts.leaving_minutes):
        return LEAVING, "entry door used and downstairs quiet"

    if latched:
        return BEDTIME, f"no presence downstairs for {opts.quiet_minutes}+ min"

    if presence.on and in_window(now.time(), opts.morning_start, opts.morning_end):
        return MORNING, "morning and presence downstairs"

    if inp.sun is not None and inp.sun.state == BELOW_HORIZON:
        return EVENING, "sun below horizon"

    return DAYTIME, "default"
