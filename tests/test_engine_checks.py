"""Engine tests: bedtime checks and car plug reminder. Pure, no Home Assistant."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.dynamic_dashboard.engine import (
    CarContext,
    ChecksInput,
    EntitySnapshot,
    ReminderInput,
    evaluate_checks,
    evaluate_reminder,
)

TZ = ZoneInfo("Europe/Copenhagen")
NOW = datetime(2026, 12, 6, 22, 0, tzinfo=TZ)


def snap(state: str, ago_min: float = 60) -> EntitySnapshot:
    return EntitySnapshot(state=state, last_changed=NOW - timedelta(minutes=ago_min))


def car(**kw) -> CarContext:
    base = CarContext(
        state="home",
        last_seen=NOW - timedelta(minutes=30),
        battery=42,
        plugged=False,
        secured=True,
    )
    return replace(base, **kw)


def checks(**kw) -> ChecksInput:
    base = ChecksInput(
        lights={"light.a": snap("off"), "light.b": snap("off")},
        doors={"binary_sensor.front": snap("off")},
        media={"media_player.tv": snap("off")},
        car=None,
        plug_threshold=50,
    )
    return replace(base, **kw)


# --- checks -----------------------------------------------------------------


def test_all_clear():
    res = evaluate_checks(checks())
    assert res.lights_on == ()
    assert res.doors_open == ()
    assert res.media_on == ()
    assert res.car_needs_plug is False
    assert res.car_unsecured is False
    assert res.all_clear is True


def test_lights_on_listed_sorted():
    res = evaluate_checks(
        checks(lights={"light.b": snap("on"), "light.a": snap("on"), "light.c": snap("off")})
    )
    assert res.lights_on == ("light.a", "light.b")
    assert res.all_clear is False


def test_doors_open():
    res = evaluate_checks(
        checks(doors={"binary_sensor.front": snap("on"), "binary_sensor.b": snap("off")})
    )
    assert res.doors_open == ("binary_sensor.front",)
    assert res.all_clear is False


@pytest.mark.parametrize(
    ("state", "counted"),
    [
        ("off", False),
        ("idle", False),
        ("standby", False),
        ("unavailable", False),
        ("unknown", False),
        ("on", True),
        ("playing", True),
        ("paused", True),
        ("buffering", True),
    ],
)
def test_media_states(state, counted):
    res = evaluate_checks(checks(media={"media_player.tv": snap(state)}))
    assert (res.media_on == ("media_player.tv",)) is counted


def test_car_needs_plug():
    res = evaluate_checks(checks(car=car()))
    assert res.car_needs_plug is True
    assert res.all_clear is False


@pytest.mark.parametrize(
    "kw",
    [
        {"battery": 50},
        {"battery": 80},
        {"plugged": True},
        {"plugged": None},
        {"battery": None},
        {"state": "away"},
    ],
)
def test_car_does_not_need_plug(kw):
    assert evaluate_checks(checks(car=car(**kw))).car_needs_plug is False


def test_car_unsecured_only_when_home():
    assert evaluate_checks(checks(car=car(plugged=True, secured=False))).car_unsecured is True
    assert (
        evaluate_checks(checks(car=car(plugged=True, secured=False, state="away"))).car_unsecured
        is False
    )
    assert evaluate_checks(checks(car=car(plugged=True, secured=None))).car_unsecured is False


def test_no_car_configured():
    res = evaluate_checks(checks(car=None))
    assert res.car_needs_plug is False
    assert res.car_unsecured is False


# --- reminder ---------------------------------------------------------------


def reminder(**kw) -> ReminderInput:
    base = ReminderInput(
        now=NOW,
        car=car(),
        arrived_at=NOW - timedelta(minutes=10),
        dismissed_at=None,
        house_state="evening",
        plug_threshold=50,
        delay_minutes=10,
    )
    return replace(base, **kw)


def test_reminder_on_after_delay():
    assert evaluate_reminder(reminder()) is True


def test_reminder_not_before_delay():
    assert evaluate_reminder(reminder(arrived_at=NOW - timedelta(minutes=9))) is False


def test_reminder_off_when_not_needed():
    assert evaluate_reminder(reminder(car=car(plugged=True))) is False
    assert evaluate_reminder(reminder(car=car(battery=90))) is False
    assert evaluate_reminder(reminder(car=None)) is False
    assert evaluate_reminder(reminder(car=car(state="away"))) is False


def test_reminder_off_during_bedtime():
    assert evaluate_reminder(reminder(house_state="bedtime")) is False


def test_reminder_dismissed_since_arrival():
    assert evaluate_reminder(reminder(dismissed_at=NOW - timedelta(minutes=1))) is False


def test_reminder_dismissal_before_arrival_is_ignored():
    assert evaluate_reminder(reminder(dismissed_at=NOW - timedelta(hours=5))) is True


def test_reminder_without_arrival_time():
    assert evaluate_reminder(reminder(arrived_at=None)) is False
