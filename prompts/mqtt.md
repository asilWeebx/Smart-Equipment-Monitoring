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
  Step 1, the topic: prefix = config.MQTT_TOPIC.removesuffix("/#") and
  parts = topic.split("/"). The topic is supported only when len(parts) == 3,
  parts[0] == prefix and parts[1] == "industrial". Otherwise raise InvalidMessage.
  Step 2: decode the payload and parse the JSON.
  Step 3: every key of METADATA_KEYS and TELEMETRY_KEYS is required.
  Step 4: an invalid timestamp also raises InvalidMessage.
  Reading(topic=topic, device_id=str, timestamp=datetime, run_id=str,
  sequence=int, synthetic=bool, telemetry={key: data[key] for key in TELEMETRY_KEYS}).
- class LiveState with set_connected(connected), update(reading) and snapshot().
  Protect the data with threading.Lock.
  __init__: self._lock = threading.Lock(), self._connected = False, self._devices = {}.
  update() only stores a pair, nothing else:
      self._devices[reading.device_id] = (reading, time.time())
  update() does not calculate "stale".
  snapshot() builds a new dict every time, with the lock held:
      now = time.time()
      devices = {}
      for device_id, (reading, updated) in self._devices.items():
          devices[device_id] = {
              "timestamp": reading.timestamp.isoformat(),
              "telemetry": dict(reading.telemetry),
              "updated": updated,
              "stale": now - updated > config.STALE_SECONDS,
          }
      return {"connected": self._connected, "devices": devices}
  snapshot() returns every device, stale devices too.
- class MqttListener with __init__(live, on_reading), start() and stop().
  start() does these steps in this order:
  1. client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
  2. assign client.on_connect, client.on_disconnect and client.on_message
  3. when config.MQTT_TLS is True: client.tls_set(ca_certs=config.MQTT_CA_CERTS or None)
  4. only when config.MQTT_USERNAME is not empty:
     client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
  5. client.reconnect_delay_set(min_delay=1, max_delay=30)
  6. client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
  7. client.loop_start()
  start() does not call subscribe.
  on_connect(client, userdata, flags, reason_code, properties):
      if reason_code.is_failure:
          logging.warning(...) and return
      client.subscribe(config.MQTT_TOPIC)
      self._live.set_connected(True)
  on_connect must call client.subscribe, the subscription is made only there.
  on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
  call live.set_connected(False).
  on_message(client, userdata, message): reading = parse_message(message.topic,
  message.payload), then live.update(reading) and on_reading(reading).
  An InvalidMessage is logged with logging.warning and skipped.
  stop() calls loop_stop and disconnect.
