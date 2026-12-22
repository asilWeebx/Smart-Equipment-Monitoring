Create analytics.py with the calculations and alarm rules.

- summary(readings, field) -> {"average": float, "peak": float}.
  Both values are None when there are no readings.
- detect_events(reading, thresholds) -> list of Event. It finds too high temperature,
  too high vibration and too low oil level.
  thresholds has the keys "temperature_high", "vibration_high" and "oil_level_low",
  like config.ALARM_THRESHOLDS. The event kinds are "high_temperature",
  "high_vibration" and "low_oil_level". Event.value is the measured value and
  Event.threshold the limit it crossed.
