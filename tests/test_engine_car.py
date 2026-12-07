"""Engine tests: car context. Pure, no Home Assistant."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.dynamic_dashboard.engine import CarInput, EntitySnapshot, evaluate_car

TZ = ZoneInfo("Europe/Copenhagen")
NOW = datetime(2026, 12, 6, 17, 0, tzinfo=TZ)
HOME = (55.0, 10.0)
# ~0.0009 deg latitude ≈ 100 m; 0.0036 ≈ 400 m
NEAR_HOME = {"latitude": 55.0009, "longitude": 10.0}
FAR_FROM_HOME = {"latitude": 55.0036, "longitude": 10.0}


def snap(state: str, ago_min: float = 1, **attrs) -> EntitySnapshot:
    return EntitySnapshot(
        state=state, last_changed=NOW - timedelta(minutes=ago_min), attributes=attrs
    )


def make(**overrides) -> CarInput:
    base = CarInput(
        now=NOW,
        home=HOME,
        tracker=snap("home"),
        speed=snap("0.0"),
        online=snap("on"),
        battery=snap("74"),
        range_km=snap("296.5"),
        cable=snap("on"),
        lock=snap("locked"),
        covers={"cover.windows": snap("closed"), "cover.trunk": snap("closed")},
        nav_eta=snap("unavailable"),
        nav_distance=snap("unknown"),
        traffic_delay=snap("unknown"),
        route=snap("unknown"),
    )
    return replace(base, **overrides)


def test_not_configured_returns_none():
    assert evaluate_car(make(tracker=None)) is None


def test_home():
    car = evaluate_car(make())
    assert car.state == "home"
    assert car.battery == 74
    assert car.range_km == 296.5
    assert car.plugged is True
    assert car.secured is True
    assert car.problems == ()
    assert car.eta is None


@pytest.mark.parametrize("state", ["unavailable", "unknown"])
def test_tracker_unavailable(state):
    assert evaluate_car(make(tracker=snap(state))).state == "unavailable"


def test_away_without_route():
    assert evaluate_car(make(tracker=snap("not_home"))).state == "away"


def test_away_when_stale_is_unavailable():
    car = evaluate_car(make(tracker=snap("not_home", ago_min=31)))
    assert car.state == "unavailable"


def test_stale_uses_last_updated_when_given():
    tracker = EntitySnapshot(
        state="not_home",
        last_changed=NOW - timedelta(hours=3),
        last_updated=NOW - timedelta(minutes=2),
    )
    assert evaluate_car(make(tracker=tracker)).state == "away"


def test_home_is_never_stale():
    assert evaluate_car(make(tracker=snap("home", ago_min=600))).state == "home"


def heading_home_input(**extra) -> CarInput:
    eta = (NOW + timedelta(minutes=11, seconds=30)).isoformat()
    return make(
        tracker=snap("not_home"),
        nav_eta=snap(eta),
        nav_distance=snap("8.4"),
        traffic_delay=snap("2"),
        route=snap("not_home", **NEAR_HOME),
        **extra,
    )


def test_heading_home():
    car = evaluate_car(heading_home_input())
    assert car.state == "heading_home"
    assert car.eta == NOW + timedelta(minutes=11, seconds=30)
    assert car.minutes_left == 12
    assert car.distance_km == 8.4
    assert car.traffic_delay_min == 2


def test_route_elsewhere_is_away():
    inp = replace(heading_home_input(), route=snap("not_home", **FAR_FROM_HOME))
    car = evaluate_car(inp)
    assert car.state == "away"
    assert car.eta is None


def test_route_without_eta_is_away():
    inp = replace(heading_home_input(), nav_eta=snap("unavailable"))
    assert evaluate_car(inp).state == "away"


def test_route_missing_coordinates_is_away():
    inp = replace(heading_home_input(), route=snap("unknown"))
    assert evaluate_car(inp).state == "away"


def test_no_home_coordinates_is_away():
    assert evaluate_car(replace(heading_home_input(), home=None)).state == "away"


def test_eta_in_past_clamps_to_zero():
    inp = replace(heading_home_input(), nav_eta=snap((NOW - timedelta(minutes=1)).isoformat()))
    assert evaluate_car(inp).minutes_left == 0


def test_bad_eta_is_away():
    inp = replace(heading_home_input(), nav_eta=snap("not-a-date"))
    assert evaluate_car(inp).state == "away"


def test_unplugged():
    assert evaluate_car(make(cable=snap("off"))).plugged is False


def test_plugged_unknown():
    assert evaluate_car(make(cable=snap("unavailable"))).plugged is None
    assert evaluate_car(make(cable=None)).plugged is None


def test_non_numeric_battery():
    car = evaluate_car(make(battery=snap("unavailable"), range_km=None))
    assert car.battery is None
    assert car.range_km is None


def test_unlocked_and_open_trunk():
    car = evaluate_car(
        make(
            lock=snap("unlocked"),
            covers={"cover.windows": snap("closed"), "cover.trunk": snap("open")},
        )
    )
    assert car.secured is False
    assert car.problems == ("unlocked", "cover.trunk")


def test_secured_unknown_without_lock_or_covers():
    assert evaluate_car(make(lock=None, covers={})).secured is None


def test_unavailable_lock_is_not_secured():
    car = evaluate_car(make(lock=snap("unavailable")))
    assert car.secured is False
    assert car.problems == ("unlocked",)


def test_last_seen():
    car = evaluate_car(make(tracker=snap("home", ago_min=5)))
    assert car.last_seen == NOW - timedelta(minutes=5)


def test_no_route_entity_configured_is_away():
    assert evaluate_car(replace(heading_home_input(), route=None)).state == "away"


def test_distance_m():
    from custom_components.dynamic_dashboard.engine import distance_m

    # 0.0009 deg latitude ≈ 100 m
    assert distance_m((55.0, 10.0), (55.0009, 10.0)) == pytest.approx(100, abs=1)
    assert distance_m((55.0, 10.0), (55.0, 10.0)) == 0
