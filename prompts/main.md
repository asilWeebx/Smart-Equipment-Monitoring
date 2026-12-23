Create main.py, which connects MQTT, MySQL, alarm events and the dashboard.

Every valid MQTT message updates the live state, is saved in MySQL, and is
checked against the alarm limits. The dashboard shows the live state and the
history from MySQL.

Use exactly these imports, at module level. The tests replace these names:
    import logging

    import config
    from analytics import detect_events
    from app import create_app
    from mqtt_client import LiveState, MqttListener
    from storage import Storage

handle_reading(storage, reading):
- It is called for every valid MQTT message.
- saved = storage.save_reading(reading)
- If saved is False the message is a duplicate: return without saving events.
- For each event in detect_events(reading, config.ALARM_THRESHOLDS)
  call storage.save_event(event).
  Read config.ALARM_THRESHOLDS inside the function, never copy the limits.
- Put all of this inside try / except Exception, and in the except block call
  logging.exception("Could not save the reading").
  The function must never raise, because it runs in the MQTT network thread.

main():
- logging.basicConfig(level=logging.INFO)
- live = LiveState()
- storage = Storage(config.MYSQL_CONFIG)
- listener = MqttListener(live, lambda reading: handle_reading(storage, reading))
- listener.start()
- Then use try / finally:
      try:
          app = create_app(live, storage)
          app.run(host="0.0.0.0", port=config.APP_PORT)
      finally:
          listener.stop()
  so the MQTT client stops when the web server stops or fails.

Give handle_reading and main a one-line docstring each, for example
    """Save one reading and its alarm events."""
Write short, simple functions that a student can explain.

The file must end with these two lines, because Docker starts the application
with "python main.py":
    if __name__ == "__main__":
        main()
