Create analytics.py with the calculations and alarm rules.

- summary(readings, field) -> {"average": float, "peak": float}.
  Both values are None when there are no readings.
- detect_events(reading, thresholds) -> list of Event. It finds too high temperature,
  too high vibration and too low oil level. The thresholds come from the parameter.
