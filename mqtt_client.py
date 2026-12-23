import json
import logging
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt
import config
from reading import Reading

METADATA_KEYS = ("device_id", "timestamp", "run_id", "sequence", "synthetic")
TELEMETRY_KEYS = ("temperature", "vibration", "pressure", "rotational_speed",
                  "electrical_load", "status", "oil_level", "voltage", "current", "power",
                  "noise_level", "operating_hours")

class InvalidMessage(ValueError):
    pass

def parse_message(topic: str, payload: bytes) -> Reading:
    prefix = config.MQTT_TOPIC.removesuffix("/#")
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != prefix or parts[1] != "industrial":
        raise InvalidMessage("unsupported topic: " + topic)
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InvalidMessage("malformed payload") from error
    if not isinstance(data, dict):
        raise InvalidMessage("payload is not a JSON object")
    for key in METADATA_KEYS + TELEMETRY_KEYS:
        if key not in data:
            raise InvalidMessage("missing field: " + key)
    try:
        timestamp = datetime.fromisoformat(data["timestamp"])
    except (TypeError, ValueError) as error:
        raise InvalidMessage("invalid timestamp") from error
    try:
        sequence = int(data["sequence"])
    except (TypeError, ValueError) as error:
        raise InvalidMessage("invalid sequence") from error
    return Reading(topic=topic, device_id=str(data["device_id"]),
                  timestamp=timestamp, run_id=str(data["run_id"]),
                  sequence=sequence, synthetic=bool(data["synthetic"]),
                  telemetry={key: data[key] for key in TELEMETRY_KEYS})

class LiveState:
    def __init__(self):
        self._lock = threading.Lock()
        self._connected = False
        self._devices = {}

    def set_connected(self, connected):
        with self._lock:
            self._connected = connected

    def update(self, reading):
        with self._lock:
            self._devices[reading.device_id] = (reading, time.time())

    def snapshot(self):
        with self._lock:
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

class MqttListener:
    def __init__(self, live, on_reading):
        self._live = live
        self._on_reading = on_reading
        self._client = None

    def start(self):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self._client = client
        client.on_connect = self.on_connect
        client.on_disconnect = self.on_disconnect
        client.on_message = self.on_message
        if config.MQTT_TLS:
            client.tls_set(ca_certs=config.MQTT_CA_CERTS or None)
        if config.MQTT_USERNAME:
            client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
        client.reconnect_delay_set(min_delay=1, max_delay=30)
        client.connect_async(config.MQTT_HOST, config.MQTT_PORT)
        client.loop_start()

    def stop(self):
        self._client.loop_stop()
        self._client.disconnect()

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
        except InvalidMessage as e:
            logging.warning("Invalid MQTT message: %s", e)
