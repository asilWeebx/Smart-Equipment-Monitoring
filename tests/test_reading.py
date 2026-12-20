from dataclasses import FrozenInstanceError, fields
from datetime import datetime

import pytest

from reading import Event, Reading


def test_reading_fields():
    names = [field.name for field in fields(Reading)]
    assert names == ["topic", "device_id", "timestamp", "run_id", "sequence", "synthetic", "telemetry"]


def test_event_fields():
    names = [field.name for field in fields(Event)]
    assert names == ["device_id", "timestamp", "kind", "value", "threshold"]


def test_event_cannot_be_changed():
    event = Event("machine01", datetime(2026, 12, 21), "temperature", 95.0, 80.0)
    with pytest.raises(FrozenInstanceError):
        event.value = 10.0
