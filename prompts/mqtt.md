Create mqtt_client.py. It receives MQTT messages, validates them and keeps the latest state.

Imports: json, logging, threading, time, datetime and timezone from datetime,
paho.mqtt.client as mqtt, config, and Reading from reading.
Read config.X inside the functions, not at import time.

Message format (keys of the teacher's broker, see docs/data_dictionary.md):
- Topic: <prefix>/industrial/<machine>, where <prefix> is config.MQTT_TOPIC without "/#".
  Any other topic is unsupported.
- Payload: one flat JSON object.
Write these constants exactly like this. NUMBER_KEYS maps the JSON key to the name in telemetry:
      MACHINES = ("machine01", "machine02", "machine03")
      METADATA_KEYS = ("device_id", "timestamp", "run_id", "sequence", "synthetic")
      NUMBER_KEYS = {
          "temperature_c": "temperature",
          "vibration_mm_s": "vibration",
          "pressure_bar": "pressure",
          "rotational_speed_rpm": "rotational_speed",
          "motor_load_percent": "electrical_load",
          "oil_level_percent": "oil_level",
          "supply_voltage_v": "voltage",
          "current_a": "current",
          "humidity_percent": "humidity",
          "noise_db": "noise_level",
          "operating_hours": "operating_hours",
      }

- class InvalidMessage(ValueError): unsupported topic or malformed payload.
- is_number(value) -> bool. True and False are not numbers. The limit also rejects NaN and Infinity:
      def is_number(value):
          """Return True for a normal number, not for NaN, Infinity, text or a boolean."""
          return type(value) in (int, float) and abs(value) < 1e12
- parse_time(text) -> datetime in UTC:
      def parse_time(text):
          """Return the time of a message in UTC."""
          try:
              timestamp = datetime.fromisoformat(text)
              if timestamp.tzinfo is None:
                  raise InvalidMessage("timestamp without time zone")
              return timestamp.astimezone(timezone.utc)
          except (TypeError, ValueError, OverflowError) as error:
              raise InvalidMessage("invalid timestamp") from error
- parse_message(topic: str, payload: bytes) -> Reading. Raises InvalidMessage for
  every message that breaks a rule. Write it like this:
      def parse_message(topic, payload):
          """Validate one MQTT message and return it as a Reading."""
          prefix = config.MQTT_TOPIC.removesuffix("/#")
          parts = topic.split("/")
          if len(parts) != 3 or parts[:2] != [prefix, "industrial"] or parts[2] not in MACHINES:
              raise InvalidMessage("unsupported topic: " + topic)
          try:
              data = json.loads(payload.decode("utf-8"))
          except (ValueError, RecursionError) as error:
              raise InvalidMessage("malformed payload") from error
          if not isinstance(data, dict):
              raise InvalidMessage("payload is not a JSON object")
          for key in (*METADATA_KEYS, *NUMBER_KEYS, "running"):
              if key not in data:
                  raise InvalidMessage("missing field: " + key)
          if data["device_id"] != parts[2]:
              raise InvalidMessage("device_id does not match the topic")
          if type(data["sequence"]) is not int:
              raise InvalidMessage("invalid sequence")
          for key in ("synthetic", "running"):
              if type(data[key]) is not bool:
                  raise InvalidMessage("not a boolean: " + key)
          telemetry = {}
          for key, name in NUMBER_KEYS.items():
              if not is_number(data[key]):
                  raise InvalidMessage("not a number: " + key)
              telemetry[name] = data[key]
          telemetry["status"] = "running" if data["running"] else "stopped"
          return Reading(topic=topic, device_id=data["device_id"],
              timestamp=parse_time(data["timestamp"]), run_id=str(data["run_id"]),
              sequence=data["sequence"], synthetic=data["synthetic"],
              telemetry=telemetry)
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
  __init__ stores live and on_reading and sets self._client = None.
  start() begins with this check, so the dashboard also works without a broker:
      if not config.MQTT_HOST:
          logging.warning("MQTT_HOST is empty, the dashboard starts without MQTT")
          return
  Then start() does these steps in this order:
  1. client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2), then self._client = client
  2. assign client.on_connect, client.on_disconnect and client.on_message
  3. when config.MQTT_TLS is True: client.tls_set(ca_certs=config.MQTT_CA_CERTS or None)
  4. only when config.MQTT_USERNAME is not empty:
     client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
  5. client.reconnect_delay_set(min_delay=1, max_delay=30)
  6. client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
  7. client.loop_start()
  start() does not call subscribe.
  After start() the class has exactly these four methods. Write all four of them:
      def on_connect(self, client, userdata, flags, reason_code, properties):
          if reason_code.is_failure:
              logging.warning("MQTT connection failed")
              return
          client.subscribe(config.MQTT_TOPIC)
          self._live.set_connected(True)

      def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
          self._live.set_connected(False)

      def on_message(self, client, userdata, message):
          try:
              reading = parse_message(message.topic, message.payload)
              self._live.update(reading)
              self._on_reading(reading)
          except InvalidMessage as error:
              logging.warning("Invalid MQTT message: %s", error)

      def stop(self):
          if self._client is not None:
              self._client.loop_stop()
              self._client.disconnect()
  self._client is None in stop() when start() found no host.
