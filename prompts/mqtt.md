Create mqtt_client.py. It receives MQTT messages, validates them and keeps the latest state.

- class InvalidMessage(ValueError): unsupported topic or malformed payload.
- parse_message(topic: str, payload: bytes) -> Reading. Raises InvalidMessage for an
  unsupported topic, invalid UTF-8, invalid JSON, a non-object JSON or a missing field.
- class LiveState with set_connected(connected), update(reading) and snapshot().
  update() also stores time.time() as the update time of that device.
  snapshot() returns {"connected": bool, "devices": {device_id: device}}.
  Each device is {"timestamp": str, "telemetry": dict, "updated": float, "stale": bool}.
  "stale" is True when the last update is older than config.STALE_SECONDS.
  Protect the data with threading.Lock.
- class MqttListener with __init__(live, on_reading), start() and stop().
  It connects to config.MQTT_HOST and config.MQTT_PORT.
  When config.MQTT_TLS is True it calls tls_set(ca_certs=config.MQTT_CA_CERTS or None).
  It calls username_pw_set only when config.MQTT_USERNAME is not empty.
  It subscribes to config.MQTT_TOPIC, updates live and calls on_reading(reading).
  It sets live.set_connected(True) on connect and set_connected(False) on disconnect.
  An InvalidMessage is logged and skipped.
