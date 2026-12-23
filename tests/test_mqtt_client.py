import json
from datetime import datetime
from unittest.mock import MagicMock

import paho.mqtt.client as mqtt
import pytest
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode

import config
import mqtt_client
from mqtt_client import InvalidMessage, LiveState, MqttListener, parse_message
from reading import Reading

TOPIC = "group01/industrial/machine01"

TELEMETRY = {
    "temperature": 72.5,
    "vibration": 2.1,
    "pressure": 6.2,
    "rotational_speed": 1480,
    "electrical_load": 64.0,
    "status": "running",
    "oil_level": 81.0,
    "voltage": 400.2,
    "current": 38.5,
    "power": 21.3,
    "noise_level": 78.0,
    "operating_hours": 1203.5,
}


def make_message(**changes):
    message = {
        "device_id": "machine01",
        "timestamp": "2026-12-23T10:00:00.000+00:00",
        "run_id": "run-1",
        "sequence": 7,
        "synthetic": True,
        **TELEMETRY,
    }
    message.update(changes)
    return message


def encode(message):
    return json.dumps(message).encode("utf-8")


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setattr(config, "MQTT_HOST", "broker.test")
    monkeypatch.setattr(config, "MQTT_PORT", 8883)
    monkeypatch.setattr(config, "MQTT_TLS", True)
    monkeypatch.setattr(config, "MQTT_CA_CERTS", "")
    monkeypatch.setattr(config, "MQTT_USERNAME", "student")
    monkeypatch.setattr(config, "MQTT_PASSWORD", "secret")
    monkeypatch.setattr(config, "MQTT_TOPIC", "group01/#")
    monkeypatch.setattr(config, "STALE_SECONDS", 10)


@pytest.fixture
def clock(monkeypatch):
    now = {"time": 1000.0}
    monkeypatch.setattr(mqtt_client.time, "time", lambda: now["time"])
    return now


@pytest.fixture
def fake_client(monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(mqtt_client.mqtt, "Client", lambda *args, **kwargs: client)
    return client


# parse_message

def test_valid_message_becomes_reading():
    reading = parse_message(TOPIC, encode(make_message()))

    assert isinstance(reading, Reading)
    assert reading.topic == TOPIC
    assert reading.device_id == "machine01"
    assert reading.timestamp == datetime.fromisoformat("2026-12-23T10:00:00.000+00:00")
    assert reading.run_id == "run-1"
    assert reading.sequence == 7
    assert reading.synthetic is True
    assert reading.telemetry == TELEMETRY


def test_broken_json_is_rejected():
    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, b'{"device_id": "machine01", "temp')


def test_invalid_utf8_is_rejected():
    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, b"\xff\xfe\xfa")


@pytest.mark.parametrize("payload", [b"[1, 2, 3]", b"42", b'"text"'])
def test_json_that_is_not_an_object_is_rejected(payload):
    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, payload)


@pytest.mark.parametrize("key", ["temperature", "oil_level", "device_id", "sequence"])
def test_missing_field_is_rejected(key):
    message = make_message()
    del message[key]

    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, encode(message))


def test_invalid_timestamp_is_rejected():
    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, encode(make_message(timestamp="yesterday")))


@pytest.mark.parametrize("sequence", ["abc", None, [1]])
def test_sequence_that_is_not_a_number_is_rejected(sequence):
    with pytest.raises(InvalidMessage):
        parse_message(TOPIC, encode(make_message(sequence=sequence)))


def test_listener_survives_a_bad_sequence(fake_client):
    received = []
    MqttListener(LiveState(), received.append).start()

    bad = mqtt.MQTTMessage(topic=TOPIC.encode())
    bad.payload = encode(make_message(sequence="abc"))
    fake_client.on_message(fake_client, None, bad)

    assert received == []


@pytest.mark.parametrize("topic", [
    "group01/office/printer01",
    "group02/industrial/machine01",
    "group01/industrial",
])
def test_unsupported_topic_is_rejected(topic):
    with pytest.raises(InvalidMessage):
        parse_message(topic, encode(make_message()))


def test_invalid_message_is_a_value_error():
    assert issubclass(InvalidMessage, ValueError)


# LiveState

def test_snapshot_without_data():
    assert LiveState().snapshot() == {"connected": False, "devices": {}}


def test_snapshot_shows_connection():
    live = LiveState()

    live.set_connected(True)
    assert live.snapshot()["connected"] is True

    live.set_connected(False)
    assert live.snapshot()["connected"] is False


def test_snapshot_keeps_latest_reading_of_each_device(clock):
    live = LiveState()
    live.update(parse_message(TOPIC, encode(make_message(temperature=70.0))))
    clock["time"] = 1002.0
    live.update(parse_message(TOPIC, encode(make_message(temperature=75.0, sequence=8))))
    live.update(parse_message(
        "group01/industrial/machine02", encode(make_message(device_id="machine02"))
    ))

    devices = live.snapshot()["devices"]

    assert set(devices) == {"machine01", "machine02"}
    assert devices["machine01"] == {
        "timestamp": "2026-12-23T10:00:00+00:00",
        "telemetry": {**TELEMETRY, "temperature": 75.0},
        "updated": 1002.0,
        "stale": False,
    }


def test_snapshot_marks_old_data_as_stale(clock):
    live = LiveState()
    live.update(parse_message(TOPIC, encode(make_message())))

    clock["time"] = 1005.0
    assert live.snapshot()["devices"]["machine01"]["stale"] is False

    clock["time"] = 1011.0
    assert live.snapshot()["devices"]["machine01"]["stale"] is True


# MqttListener, with a fake client instead of a real broker

def test_listener_connects_with_tls_and_password(fake_client):
    MqttListener(LiveState(), lambda reading: None).start()

    fake_client.tls_set.assert_called_once_with(ca_certs=None)
    fake_client.username_pw_set.assert_called_once_with("student", "secret")
    fake_client.connect_async.assert_called_once()
    assert fake_client.connect_async.call_args.args[:2] == ("broker.test", 8883)
    fake_client.loop_start.assert_called_once()


def test_listener_uses_ca_certificate(fake_client, monkeypatch):
    monkeypatch.setattr(config, "MQTT_CA_CERTS", "certs/ca.crt")

    MqttListener(LiveState(), lambda reading: None).start()

    fake_client.tls_set.assert_called_once_with(ca_certs="certs/ca.crt")


def test_listener_without_tls_and_user(fake_client, monkeypatch):
    monkeypatch.setattr(config, "MQTT_TLS", False)
    monkeypatch.setattr(config, "MQTT_USERNAME", "")

    MqttListener(LiveState(), lambda reading: None).start()

    fake_client.tls_set.assert_not_called()
    fake_client.username_pw_set.assert_not_called()


def test_listener_handles_connection_and_messages(fake_client):
    live = LiveState()
    received = []
    listener = MqttListener(live, received.append)
    listener.start()

    fake_client.on_connect(
        fake_client, None, mqtt.ConnectFlags(session_present=False),
        ReasonCode(PacketTypes.CONNACK, "Success"), None,
    )
    fake_client.subscribe.assert_called_once()
    assert fake_client.subscribe.call_args.args[0] == "group01/#"
    assert live.snapshot()["connected"] is True

    good = mqtt.MQTTMessage(topic=TOPIC.encode())
    good.payload = encode(make_message())
    fake_client.on_message(fake_client, None, good)

    broken = mqtt.MQTTMessage(topic=TOPIC.encode())
    broken.payload = b"{broken"
    fake_client.on_message(fake_client, None, broken)

    assert len(received) == 1
    assert received[0].device_id == "machine01"
    assert "machine01" in live.snapshot()["devices"]

    fake_client.on_disconnect(
        fake_client, None, mqtt.DisconnectFlags(is_disconnect_packet_from_server=False),
        ReasonCode(PacketTypes.DISCONNECT, "Normal disconnection"), None,
    )
    assert live.snapshot()["connected"] is False

    listener.stop()
    fake_client.loop_stop.assert_called_once()
    fake_client.disconnect.assert_called_once()
