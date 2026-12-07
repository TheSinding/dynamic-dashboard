"""Pure decision logic for Dynamic Dashboard.

No Home Assistant imports: everything is passed in as plain snapshots so the
logic is deterministic and unit-testable. The coordinator builds the inputs
and applies side effects.
"""

from __future__ import annotations

import math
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
    last_updated: datetime | None = None

    @property
    def updated(self) -> datetime:
        """Last update time, falling back to last change."""
        return self.last_updated or self.last_changed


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


# --- car ----------------------------------------------------------------------

LOCKED: Final = "locked"
CLOSED: Final = "closed"
CAR_HOME: Final = "home"
CAR_HEADING_HOME: Final = "heading_home"
CAR_AWAY: Final = "away"
CAR_UNAVAILABLE: Final = "unavailable"
CAR_STATES: Final = (CAR_HOME, CAR_HEADING_HOME, CAR_AWAY, CAR_UNAVAILABLE)
MEDIA_OFF_STATES: Final = frozenset({"off", "idle", "standby", *UNAVAILABLE_STATES})


@dataclass(frozen=True)
class CarInput:
    """Snapshots of the configured car entities. Any may be None if not configured."""

    now: datetime
    home: tuple[float, float] | None
    tracker: EntitySnapshot | None
    speed: EntitySnapshot | None = None
    online: EntitySnapshot | None = None
    battery: EntitySnapshot | None = None
    range_km: EntitySnapshot | None = None
    cable: EntitySnapshot | None = None
    lock: EntitySnapshot | None = None
    covers: Mapping[str, EntitySnapshot] = field(default_factory=dict)
    nav_eta: EntitySnapshot | None = None
    nav_distance: EntitySnapshot | None = None
    traffic_delay: EntitySnapshot | None = None
    route: EntitySnapshot | None = None
    stale_minutes: int = 30
    home_radius_m: float = 200.0


@dataclass(frozen=True)
class CarContext:
    """Result of car evaluation."""

    state: str
    last_seen: datetime
    eta: datetime | None = None
    minutes_left: int | None = None
    distance_km: float | None = None
    traffic_delay_min: float | None = None
    battery: float | None = None
    range_km: float | None = None
    plugged: bool | None = None
    secured: bool | None = None
    problems: tuple[str, ...] = ()


def _number(snapshot: EntitySnapshot | None) -> float | None:
    if snapshot is None:
        return None
    try:
        return float(snapshot.state)
    except ValueError:
        return None


def _timestamp(snapshot: EntitySnapshot | None) -> datetime | None:
    if snapshot is None or snapshot.state in UNAVAILABLE_STATES:
        return None
    try:
        return datetime.fromisoformat(snapshot.state)
    except ValueError:
        return None


def distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance in metres (haversine)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def _coords(snapshot: EntitySnapshot | None) -> tuple[float, float] | None:
    if snapshot is None:
        return None
    lat, lon = snapshot.attributes.get("latitude"), snapshot.attributes.get("longitude")
    if lat is None or lon is None:
        return None
    return float(lat), float(lon)


def _plugged(cable: EntitySnapshot | None) -> bool | None:
    if cable is None or cable.state not in (ON, "off"):
        return None
    return cable.state == ON


def _security(inp: CarInput) -> tuple[bool | None, tuple[str, ...]]:
    if inp.lock is None and not inp.covers:
        return None, ()
    problems: list[str] = []
    if inp.lock is not None and inp.lock.state != LOCKED:
        problems.append("unlocked")
    problems += sorted(eid for eid, c in inp.covers.items() if c.state != CLOSED)
    return not problems, tuple(problems)


def _route_home_eta(inp: CarInput) -> datetime | None:
    """ETA if an active nav route ends at home, else None."""
    destination = _coords(inp.route)
    eta = _timestamp(inp.nav_eta)
    if inp.home is None or destination is None or eta is None:
        return None
    if distance_m(destination, inp.home) > inp.home_radius_m:
        return None
    return eta


def evaluate_car(inp: CarInput) -> CarContext | None:
    """Car state and attributes. None if no car tracker is configured."""
    if inp.tracker is None:
        return None

    secured, problems = _security(inp)
    common = {
        "last_seen": inp.tracker.updated,
        "battery": _number(inp.battery),
        "range_km": _number(inp.range_km),
        "plugged": _plugged(inp.cable),
        "secured": secured,
        "problems": problems,
    }

    state = inp.tracker.state
    if state in UNAVAILABLE_STATES:
        return CarContext(state=CAR_UNAVAILABLE, **common)
    if state == HOME:
        return CarContext(state=CAR_HOME, **common)
    if inp.now - inp.tracker.updated > timedelta(minutes=inp.stale_minutes):
        return CarContext(state=CAR_UNAVAILABLE, **common)

    eta = _route_home_eta(inp)
    if eta is None:
        return CarContext(state=CAR_AWAY, **common)
    return CarContext(
        state=CAR_HEADING_HOME,
        eta=eta,
        minutes_left=max(0, math.ceil((eta - inp.now).total_seconds() / 60)),
        distance_km=_number(inp.nav_distance),
        traffic_delay_min=_number(inp.traffic_delay),
        **common,
    )


# --- checks -------------------------------------------------------------------


@dataclass(frozen=True)
class ChecksInput:
    """Configured check entities plus car result."""

    lights: Mapping[str, EntitySnapshot]
    doors: Mapping[str, EntitySnapshot]
    media: Mapping[str, EntitySnapshot]
    car: CarContext | None
    plug_threshold: float = 50


@dataclass(frozen=True)
class Checks:
    """Things that need attention before bed. Empty/False means fine."""

    lights_on: tuple[str, ...]
    doors_open: tuple[str, ...]
    media_on: tuple[str, ...]
    car_needs_plug: bool
    car_unsecured: bool

    @property
    def all_clear(self) -> bool:
        """True if nothing needs attention."""
        return not (
            self.lights_on
            or self.doors_open
            or self.media_on
            or self.car_needs_plug
            or self.car_unsecured
        )


def car_needs_plug(car: CarContext | None, threshold: float) -> bool:
    """Car is home, known unplugged, and battery known below threshold."""
    return (
        car is not None
        and car.state == CAR_HOME
        and car.plugged is False
        and car.battery is not None
        and car.battery < threshold
    )


def evaluate_checks(inp: ChecksInput) -> Checks:
    """Evaluate bedtime checks."""
    car = inp.car
    return Checks(
        lights_on=tuple(sorted(e for e, s in inp.lights.items() if s.state == ON)),
        doors_open=tuple(sorted(e for e, s in inp.doors.items() if s.state == ON)),
        media_on=tuple(sorted(e for e, s in inp.media.items() if s.state not in MEDIA_OFF_STATES)),
        car_needs_plug=car_needs_plug(car, inp.plug_threshold),
        car_unsecured=car is not None and car.state == CAR_HOME and car.secured is False,
    )


# --- car plug reminder --------------------------------------------------------


@dataclass(frozen=True)
class ReminderInput:
    """Inputs for the car plug reminder."""

    now: datetime
    car: CarContext | None
    arrived_at: datetime | None
    dismissed_at: datetime | None
    house_state: str
    plug_threshold: float = 50
    delay_minutes: int = 10


def evaluate_reminder(inp: ReminderInput) -> bool:
    """Remind to plug in: home long enough, needs plug, not dismissed, not bedtime."""
    if inp.arrived_at is None or inp.house_state == BEDTIME:
        return False
    if not car_needs_plug(inp.car, inp.plug_threshold):
        return False
    if inp.now - inp.arrived_at < timedelta(minutes=inp.delay_minutes):
        return False
    return inp.dismissed_at is None or inp.dismissed_at < inp.arrived_at
