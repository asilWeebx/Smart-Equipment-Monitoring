Create mqtt_client.py. It receives MQTT messages, validates them and keeps the latest state.

- class InvalidMessage(ValueError): unsupported topic or malformed payload.
- parse_message(topic: str, payload: bytes) -> Reading. Raises InvalidMessage for an
  unsupported topic, invalid UTF-8, invalid JSON, a non-object JSON or a missing field.
- class LiveState with set_connected(connected), update(reading) and snapshot().
  snapshot() returns {"connected": bool, "devices": {device_id: {...}}}.
  Protect the data with threading.Lock.
- class MqttListener with __init__(live, on_reading), start() and stop().
  It subscribes to config.MQTT_TOPIC, updates live and calls on_reading(reading).
  An InvalidMessage is logged and skipped.
