import logging
import config
from analytics import detect_events
from app import create_app
from mqtt_client import LiveState, MqttListener
from storage import Storage

# The alarms that last now: device id -> set of event kinds
active_alarms = {}

def handle_reading(storage, reading):
    """Save one reading and the alarms that start with it."""
    try:
        saved = storage.save_reading(reading)
        if not saved:
            return
        events = detect_events(reading, config.ALARM_THRESHOLDS)
        active = active_alarms.get(reading.device_id, set())
        for event in events:
            if event.kind not in active:
                storage.save_event(event)
        active_alarms[reading.device_id] = {event.kind for event in events}
    except Exception as e:
        logging.exception("Could not save the reading")

def main():
    """Connect MQTT, MySQL, alarm events and the dashboard."""
    logging.basicConfig(level=logging.INFO)
    live = LiveState()
    storage = Storage(config.MYSQL_CONFIG)
    listener = MqttListener(live, lambda reading: handle_reading(storage, reading))
    listener.start()
    try:
        app = create_app(live, storage)
        app.run(host="0.0.0.0", port=config.APP_PORT)
    finally:
        listener.stop()

if __name__ == "__main__":
    main()
