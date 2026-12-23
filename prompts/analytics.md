Create analytics.py with the calculations and alarm rules.

The only import is: from reading import Event, Reading
The file has three plain functions and no classes. Results are plain dicts and lists.
Do not import config: the limits are given as the thresholds parameter.
The telemetry keys are "temperature", "vibration" and "oil_level" (provisional keys
of the simulator, see docs/data_dictionary.md).

- summary(readings, field) -> {"average": float, "peak": float}.
  The values are reading.telemetry[field] of every reading. Peak is the maximum.
  Both values are None when there are no readings:
      if not readings:
          return {"average": None, "peak": None}
- compare_machines(readings) -> dict. It compares the machines.
  readings is one list with the readings of all machines mixed together.
  First group them by machine, then use summary() for each group:
      groups = {}
      for reading in readings:
          groups.setdefault(reading.device_id, []).append(reading)
  Then build the result. Its keys are the device ids:
      result = {}
      for device_id, group in groups.items():
          result[device_id] = {
              "temperature": summary(group, "temperature"),
              "vibration": summary(group, "vibration"),
          }
      return result
  There is no oil level in the comparison. An empty list gives an empty dict.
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

Start each function with its docstring:
      def summary(readings, field):
          """Return the average and peak of one telemetry field."""
      def compare_machines(readings):
          """Return the temperature and vibration summary of each machine."""
      def detect_events(reading, thresholds):
          """Return an Event for every alarm limit the reading crossed."""
Put a short English comment above each of the three alarm rules.
