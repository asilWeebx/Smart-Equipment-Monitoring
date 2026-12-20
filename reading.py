from dataclasses import dataclass, field
from datetime import datetime

@dataclass(frozen=True)
class Reading:
    """One validated MQTT message from one machine."""
    topic: str
    device_id: str
    timestamp: datetime
    run_id: str
    sequence: int
    synthetic: bool
    telemetry: dict


@dataclass(frozen=True)
class Event:
    """One abnormal condition found in a reading."""
    device_id: str
    timestamp: datetime
    kind: str
    value: float
    threshold: float
