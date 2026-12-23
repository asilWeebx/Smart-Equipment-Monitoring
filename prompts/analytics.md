Create analytics.py with the calculations and alarm rules.

Import only Event from reading. The limits are given as the thresholds parameter.
The telemetry keys are "temperature", "vibration" and "oil_level" (provisional keys
of the simulator, see docs/data_dictionary.md).

- summary(readings, field) -> {"average": float, "peak": float}.
  The values are reading.telemetry[field] of every reading. Peak is the maximum.
  Both values are None when there are no readings.
- compare_machines(readings) -> dict. It compares the machines.
  readings is one list with the readings of all machines mixed together.
  Group the readings by reading.device_id, then return for each machine
  {device_id: {"temperature": summary(group, "temperature"),
               "vibration": summary(group, "vibration")}}.
  An empty list gives an empty dict.
- detect_events(reading, thresholds) -> list of Event. It finds too high temperature,
  too high vibration and too low oil level.
  thresholds has the keys "temperature_high", "vibration_high" and "oil_level_low",
  like config.ALARM_THRESHOLDS. The event kinds are "high_temperature",
  "high_vibration" and "low_oil_level". Event.value is the measured value and
  Event.threshold the limit it crossed.
  Temperature and vibration are too high when value > limit. Oil is too low when
  value < limit. A value equal to the limit is not an event.
  Check the three rules in this order: temperature, vibration, oil level. One reading
  can give several events. Without events return an empty list.
  Event.device_id and Event.timestamp are copied from the reading.
