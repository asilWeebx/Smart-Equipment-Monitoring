Create mqtt_client.py. It receives MQTT messages, validates them and keeps the latest state.

Imports: json, logging, threading, time, datetime from datetime,
paho.mqtt.client as mqtt, config, and Reading from reading.
Read config.X inside the functions, not at import time.

Message format (provisional keys of the simulator, see docs/data_dictionary.md):
- Topic: <prefix>/industrial/<device>, where <prefix> is config.MQTT_TOPIC without "/#".
  Any other topic is unsupported.
- Payload: one flat JSON object.
- METADATA_KEYS = ("device_id", "timestamp", "run_id", "sequence", "synthetic")
- TELEMETRY_KEYS = ("temperature", "vibration", "pressure", "rotational_speed",
  "electrical_load", "status", "oil_level", "voltage", "current", "power",
  "noise_level", "operating_hours")
- "timestamp" is an ISO 8601 string, parse it with datetime.fromisoformat.

- class InvalidMessage(ValueError): unsupported topic or malformed payload.
- parse_message(topic: str, payload: bytes) -> Reading. Raises InvalidMessage for an
  unsupported topic, invalid UTF-8, invalid JSON, a non-object JSON or a missing field.
  Every key of METADATA_KEYS and TELEMETRY_KEYS is required.
  An invalid timestamp also raises InvalidMessage.
  Reading(topic=topic, device_id=str, timestamp=datetime, run_id=str,
  sequence=int, synthetic=bool, telemetry={key: data[key] for key in TELEMETRY_KEYS}).
- class LiveState with set_connected(connected), update(reading) and snapshot().
  update() also stores time.time() as the update time of that device.
  snapshot() returns {"connected": bool, "devices": {device_id: device}}.
  Each device is {"timestamp": str, "telemetry": dict, "updated": float, "stale": bool}.
  "timestamp" is reading.timestamp.isoformat().
  "stale" is True when the last update is older than config.STALE_SECONDS.
  Protect the data with threading.Lock.
- class MqttListener with __init__(live, on_reading), start() and stop().
  It connects to config.MQTT_HOST and config.MQTT_PORT.
  start() creates the client with mqtt.Client(mqtt.CallbackAPIVersion.VERSION2),
  assigns client.on_connect, client.on_disconnect and client.on_message,
  then calls reconnect_delay_set, connect_async and loop_start.
  When config.MQTT_TLS is True it calls tls_set(ca_certs=config.MQTT_CA_CERTS or None).
  It calls username_pw_set only when config.MQTT_USERNAME is not empty.
  It subscribes to config.MQTT_TOPIC, updates live and calls on_reading(reading).
  It sets live.set_connected(True) on connect and set_connected(False) on disconnect.
  An InvalidMessage is logged and skipped.
  stop() calls loop_stop and disconnect.
