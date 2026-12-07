"""Engine tests: downstairs presence and house context. Pure, no Home Assistant."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.dynamic_dashboard.engine import (
    EntitySnapshot,
    HouseContext,
    HouseInput,
    Options,
    evaluate_house,
    evaluate_presence,
)

TZ = ZoneInfo("Europe/Copenhagen")
OPTS = Options()


def at(hh: int, mm: int = 0, day: int = 6) -> datetime:
    return datetime(2026, 12, day, hh, mm, tzinfo=TZ)


def snap(state: str, changed: datetime, **attrs) -> EntitySnapshot:
    return EntitySnapshot(state=state, last_changed=changed, attributes=attrs)


def make_input(
    now: datetime,
    *,
    presence_on: bool = False,
    presence_changed: datetime | None = None,
    persons: tuple[str, ...] = ("home", "home"),
    persons_changed: datetime | None = None,
    car: str | None = "home",
    car_changed: datetime | None = None,
    door_changed: datetime | None = None,
    sun: str = "below_horizon",
    snoozed: bool = False,
    override: str = "auto",
    previous: HouseContext | None = None,
) -> HouseInput:
    long_ago = now - timedelta(hours=5)
    pchanged = presence_changed or long_ago
    return HouseInput(
        now=now,
        persons={
            f"person.p{i}": snap(s, persons_changed or long_ago) for i, s in enumerate(persons)
        },
        presence={
            "binary_sensor.living": snap("on" if presence_on else "off", pchanged),
            "binary_sensor.kitchen": snap("off", long_ago),
        },
        entry_door=snap("off", door_changed or long_ago),
        car_tracker=None if car is None else snap(car, car_changed or long_ago),
        sun=snap(sun, long_ago),
        snoozed=snoozed,
        override=override,
        previous=previous,
        options=OPTS,
    )


# --- presence ---------------------------------------------------------------


def test_presence_on_if_any_on():
    now = at(22)
    p = evaluate_presence(
        {"a": snap("off", now - timedelta(hours=1)), "b": snap("on", now - timedelta(minutes=3))}
    )
    assert p.on is True
    assert p.off_since is None


def test_presence_off_since_latest_change():
    now = at(22)
    p = evaluate_presence(
        {
            "a": snap("off", now - timedelta(minutes=30)),
            "b": snap("off", now - timedelta(minutes=4)),
        }
    )
    assert p.on is False
    assert p.off_since == now - timedelta(minutes=4)


def test_presence_unavailable_counts_as_off_and_is_listed():
    now = at(22)
    p = evaluate_presence(
        {
            "a": snap("unavailable", now - timedelta(hours=2)),
            "b": snap("off", now - timedelta(hours=1)),
            "c": snap("unknown", now - timedelta(hours=3)),
        }
    )
    assert p.on is False
    assert p.unavailable == ("a", "c")


def test_presence_no_sensors_is_off():
    p = evaluate_presence({})
    assert p.on is False
    assert p.off_since is None


# --- simple states ----------------------------------------------------------


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"now": at(14), "sun": "above_horizon", "presence_on": True}, "daytime"),
        ({"now": at(17), "sun": "below_horizon", "presence_on": True}, "evening"),
        ({"now": at(7), "sun": "below_horizon", "presence_on": True}, "morning"),
        ({"now": at(7), "sun": "below_horizon", "presence_on": False}, "evening"),
        ({"now": at(9, 0), "sun": "above_horizon", "presence_on": True}, "daytime"),
        ({"now": at(14), "persons": ("not_home", "not_home")}, "away"),
        ({"now": at(14), "persons": ("not_home", "work")}, "away"),
    ],
)
def test_simple_states(kwargs, expected):
    now = kwargs.pop("now")
    assert evaluate_house(make_input(now, **kwargs)).state == expected


def test_one_person_home_is_not_away():
    assert evaluate_house(make_input(at(14), persons=("home", "not_home"))).state != "away"


def test_arriving_within_window():
    now = at(17)
    res = evaluate_house(make_input(now, persons_changed=now - timedelta(minutes=9)))
    assert res.state == "arriving"


def test_arriving_expires():
    now = at(17)
    res = evaluate_house(
        make_input(now, presence_on=True, persons_changed=now - timedelta(minutes=11))
    )
    assert res.state == "evening"


def test_arriving_by_car():
    now = at(17)
    res = evaluate_house(make_input(now, car_changed=now - timedelta(minutes=2)))
    assert res.state == "arriving"


def test_car_not_home_does_not_trigger_arriving():
    now = at(17)
    res = evaluate_house(
        make_input(now, presence_on=True, car="not_home", car_changed=now - timedelta(minutes=2))
    )
    assert res.state == "evening"


def test_leaving_door_recent_and_downstairs_quiet():
    now = at(8)
    res = evaluate_house(
        make_input(now, door_changed=now - timedelta(minutes=1), sun="above_horizon")
    )
    assert res.state == "leaving"


def test_not_leaving_if_presence_downstairs():
    now = at(8)
    res = evaluate_house(
        make_input(
            now, presence_on=True, door_changed=now - timedelta(minutes=1), sun="above_horizon"
        )
    )
    assert res.state == "morning"


def test_away_beats_arriving():
    now = at(17)
    res = evaluate_house(
        make_input(now, persons=("not_home", "not_home"), car_changed=now - timedelta(minutes=1))
    )
    assert res.state == "away"


# --- override ---------------------------------------------------------------


@pytest.mark.parametrize(
    "value", ["morning", "daytime", "evening", "leaving", "arriving", "away", "bedtime"]
)
def test_override(value):
    res = evaluate_house(make_input(at(14), override=value, sun="above_horizon"))
    assert res.state == value
    assert "override" in res.reason


# --- bedtime ----------------------------------------------------------------


def quiet_for(now: datetime, minutes: int) -> datetime:
    return now - timedelta(minutes=minutes)


def test_bedtime_enters_after_quiet_minutes():
    now = at(22)
    res = evaluate_house(make_input(now, presence_changed=quiet_for(now, 10)))
    assert res.state == "bedtime"
    assert res.latched is True


def test_bedtime_not_before_quiet_minutes():
    now = at(22)
    res = evaluate_house(make_input(now, presence_changed=quiet_for(now, 9)))
    assert res.state == "evening"
    assert res.latched is False


def test_bedtime_not_before_window():
    now = at(20, 59)
    assert evaluate_house(make_input(now)).state == "evening"


def test_bedtime_window_crosses_midnight():
    now = at(1, 30, day=7)
    assert evaluate_house(make_input(now)).state == "bedtime"


def test_bedtime_does_not_enter_after_window_end():
    now = at(2, 30, day=7)
    assert evaluate_house(make_input(now)).state == "evening"


def test_bedtime_needs_someone_home():
    now = at(22)
    assert evaluate_house(make_input(now, persons=("not_home", "not_home"))).state == "away"


def test_bedtime_latch_survives_window_end():
    prev = evaluate_house(make_input(at(1, 55, day=7)))
    assert prev.state == "bedtime"
    res = evaluate_house(make_input(at(2, 1, day=7), previous=prev))
    assert res.state == "bedtime"
    assert res.since == prev.since


def test_bedtime_latch_ends_at_latch_end():
    prev = evaluate_house(make_input(at(5, 29, day=7), previous=HouseContext.latched_since(at(23))))
    assert prev.state == "bedtime"
    res = evaluate_house(make_input(at(5, 30, day=7), previous=prev))
    assert res.state != "bedtime"
    assert res.latched is False


def test_bedtime_exits_on_presence():
    now = at(23)
    prev = evaluate_house(make_input(now))
    assert prev.state == "bedtime"
    res = evaluate_house(make_input(now + timedelta(minutes=1), presence_on=True, previous=prev))
    assert res.state == "evening"
    assert res.latched is False


def test_bedtime_blocked_by_snooze():
    assert evaluate_house(make_input(at(22), snoozed=True)).state == "evening"


def test_snooze_exits_latched_bedtime():
    prev = evaluate_house(make_input(at(22)))
    res = evaluate_house(make_input(at(22, 1), snoozed=True, previous=prev))
    assert res.state == "evening"
    assert res.latched is False


def test_away_wins_over_latch_and_latch_resumes():
    prev = evaluate_house(make_input(at(23)))
    away = evaluate_house(make_input(at(23, 5), persons=("not_home", "not_home"), previous=prev))
    assert away.state == "away"
    assert away.latched is True
    back = evaluate_house(make_input(at(23, 10), previous=away))
    assert back.state == "bedtime"


def test_since_kept_while_state_unchanged():
    first = evaluate_house(make_input(at(14), presence_on=True, sun="above_horizon"))
    second = evaluate_house(
        make_input(at(14, 30), presence_on=True, sun="above_horizon", previous=first)
    )
    assert second.state == "daytime"
    assert second.since == first.since == at(14)


def test_since_resets_on_change():
    first = evaluate_house(make_input(at(14), presence_on=True, sun="above_horizon"))
    second = evaluate_house(make_input(at(17), presence_on=True, previous=first))
    assert second.state == "evening"
    assert second.since == at(17)


def test_reason_mentions_unavailable_sensor():
    now = at(22)
    inp = make_input(now)
    inp = replace(
        inp,
        presence={
            **inp.presence,
            "binary_sensor.office": snap("unavailable", now - timedelta(hours=1)),
        },
    )
    res = evaluate_house(inp)
    assert res.state == "bedtime"
    assert "binary_sensor.office" in res.reason


def test_custom_options():
    now = at(20)
    opts = replace(OPTS, bedtime_start=OPTS.bedtime_start.replace(hour=19), quiet_minutes=5)
    inp = replace(make_input(now, presence_changed=quiet_for(now, 5)), options=opts)
    assert evaluate_house(inp).state == "bedtime"
