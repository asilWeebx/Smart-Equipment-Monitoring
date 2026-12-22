Extend app.py and templates/index.html to the full dashboard. Keep the existing routes.

- Show all 12 telemetry fields of each machine, updated every second without reloading.
- Show the MQTT status, the last update time and a "stale" mark for old data.
  The "updated" and "stale" values come from live.snapshot().
- Show the alarm thresholds from config.ALARM_THRESHOLDS.
- Show the event history and the average and peak temperature and vibration.
- Show the two charts with a choice of machine and time range.
- When there is no data, the page still opens and shows "No data".
