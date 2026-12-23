from reading import Event, Reading

def summary(readings, field):
    """Return the average and peak of one telemetry field."""
    if not readings:
        return {"average": None, "peak": None}
    values = [reading.telemetry[field] for reading in readings]
    average = sum(values) / len(values) if values else None
    peak = max(values) if values else None
    return {"average": average, "peak": peak}

def compare_machines(readings):
    """Return the temperature and vibration summary of each machine."""
    groups = {}
    for reading in readings:
        groups.setdefault(reading.device_id, []).append(reading)
    result = {}
    for device_id, group in groups.items():
        result[device_id] = {
            "temperature": summary(group, "temperature"),
            "vibration": summary(group, "vibration"),
        }
    return result

def detect_events(reading, thresholds):
    """Return an Event for every alarm limit the reading crossed."""
    events = []
    if reading.telemetry["temperature"] > thresholds["temperature_high"]:
        events.append(Event(reading.device_id, reading.timestamp, "high_temperature", reading.telemetry["temperature"], thresholds["temperature_high"]))
    if reading.telemetry["vibration"] > thresholds["vibration_high"]:
        events.append(Event(reading.device_id, reading.timestamp, "high_vibration", reading.telemetry["vibration"], thresholds["vibration_high"]))
    if reading.telemetry["oil_level"] < thresholds["oil_level_low"]:
        events.append(Event(reading.device_id, reading.timestamp, "low_oil_level", reading.telemetry["oil_level"], thresholds["oil_level_low"]))
    return events
