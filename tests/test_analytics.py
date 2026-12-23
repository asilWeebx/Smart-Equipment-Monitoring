from datetime import datetime, timezone

import pytest

import config
from analytics import compare_machines, detect_events, summary
from reading import Event, Reading

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
LIMITS = {"temperature_high": 80.0, "vibration_high": 4.5, "oil_level_low": 25.0}


def make_reading(device_id="machine01", temperature=60.0, vibration=2.0, oil_level=70.0):
    telemetry = {"temperature": temperature, "vibration": vibration, "oil_level": oil_level}
    topic = "group01/industrial/" + device_id
    return Reading(topic, device_id, NOW, "run-1", 1, True, telemetry)


# Average and peak

def test_summary_of_temperature():
    # The peak is in the middle, so returning the last value would fail
    readings = [make_reading(temperature=value) for value in (60.0, 90.0, 75.0)]
    assert summary(readings, "temperature") == {"average": 75.0, "peak": 90.0}


def test_summary_of_vibration():
    readings = [make_reading(vibration=value) for value in (1.0, 4.0, 2.5)]
    assert summary(readings, "vibration") == {"average": 2.5, "peak": 4.0}


def test_summary_of_one_reading():
    assert summary([make_reading(temperature=61.5)], "temperature") == {"average": 61.5, "peak": 61.5}


def test_summary_of_negative_values():
    readings = [make_reading(temperature=value) for value in (-10.0, -4.0)]
    assert summary(readings, "temperature") == {"average": -7.0, "peak": -4.0}


def test_summary_without_readings():
    assert summary([], "temperature") == {"average": None, "peak": None}


# Comparison of the machines

def test_compare_three_machines():
    # The machines are mixed, as they arrive from the broker
    readings = [
        make_reading("machine01", temperature=60.0, vibration=1.0),
        make_reading("machine02", temperature=80.0, vibration=3.0),
        make_reading("machine03", temperature=50.0, vibration=2.0),
        make_reading("machine01", temperature=70.0, vibration=2.0),
        make_reading("machine02", temperature=90.0, vibration=5.0),
    ]
    assert compare_machines(readings) == {
        "machine01": {
            "temperature": {"average": 65.0, "peak": 70.0},
            "vibration": {"average": 1.5, "peak": 2.0},
        },
        "machine02": {
            "temperature": {"average": 85.0, "peak": 90.0},
            "vibration": {"average": 4.0, "peak": 5.0},
        },
        "machine03": {
            "temperature": {"average": 50.0, "peak": 50.0},
            "vibration": {"average": 2.0, "peak": 2.0},
        },
    }


def test_compare_without_readings():
    assert compare_machines([]) == {}


# Alarm rules

def test_normal_reading_has_no_events():
    assert detect_events(make_reading(), LIMITS) == []


@pytest.mark.parametrize("field, value, kind, limit", [
    ("temperature", 80.1, "high_temperature", 80.0),
    ("vibration", 4.6, "high_vibration", 4.5),
    ("oil_level", 24.9, "low_oil_level", 25.0),
])
def test_alarm_rule_fires(field, value, kind, limit):
    reading = make_reading("machine02", **{field: value})
    assert detect_events(reading, LIMITS) == [Event("machine02", NOW, kind, value, limit)]


@pytest.mark.parametrize("field, value", [
    ("temperature", 79.9), ("temperature", 80.0),
    ("vibration", 4.4), ("vibration", 4.5),
    ("oil_level", 25.1), ("oil_level", 25.0),
])
def test_alarm_rule_does_not_fire(field, value):
    assert detect_events(make_reading(**{field: value}), LIMITS) == []


def test_one_reading_can_have_several_events():
    reading = make_reading(temperature=95.0, vibration=6.0, oil_level=10.0)
    kinds = [event.kind for event in detect_events(reading, LIMITS)]
    assert kinds == ["high_temperature", "high_vibration", "low_oil_level"]


def test_limits_come_from_the_parameter():
    limits = {"temperature_high": 50.0, "vibration_high": 1.0, "oil_level_low": 90.0}
    assert [event.threshold for event in detect_events(make_reading(), limits)] == [50.0, 1.0, 90.0]


def test_config_thresholds_are_accepted():
    limit = config.ALARM_THRESHOLDS["temperature_high"]
    reading = make_reading(
        temperature=limit + 1,
        vibration=config.ALARM_THRESHOLDS["vibration_high"],
        oil_level=config.ALARM_THRESHOLDS["oil_level_low"],
    )
    events = detect_events(reading, config.ALARM_THRESHOLDS)
    assert events == [Event("machine01", NOW, "high_temperature", limit + 1, limit)]
