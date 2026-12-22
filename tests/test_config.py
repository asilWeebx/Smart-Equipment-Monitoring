import importlib

import dotenv
import pytest

import config


@pytest.fixture(autouse=True)
def restore_config():
    yield
    importlib.reload(config)


@pytest.fixture
def no_env_file(monkeypatch):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)


def test_settings_come_from_environment(monkeypatch):
    monkeypatch.setenv("MQTT_HOST", "broker.test")
    monkeypatch.setenv("MQTT_PORT", "2883")
    monkeypatch.setenv("MYSQL_PORT", "3399")
    importlib.reload(config)

    assert config.MQTT_HOST == "broker.test"
    assert config.MQTT_PORT == 2883
    assert config.MYSQL_CONFIG["port"] == 3399


def test_settings_have_all_values():
    assert isinstance(config.APP_PORT, int)
    assert config.MQTT_TOPIC.startswith("group01/")
    assert isinstance(config.MQTT_USERNAME, str)
    assert isinstance(config.MQTT_PASSWORD, str)
    assert set(config.MYSQL_CONFIG) == {"host", "port", "database", "user", "password"}


def test_tls_is_on_by_default(monkeypatch, no_env_file):
    for name in ("MQTT_TLS", "MQTT_PORT", "MQTT_CA_CERTS"):
        monkeypatch.delenv(name, raising=False)
    importlib.reload(config)

    assert config.MQTT_TLS is True
    assert config.MQTT_PORT == 8883
    assert config.MQTT_CA_CERTS == ""


def test_tls_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("MQTT_TLS", "False")
    monkeypatch.setenv("MQTT_CA_CERTS", "certs/ca.crt")
    importlib.reload(config)

    assert config.MQTT_TLS is False
    assert config.MQTT_CA_CERTS == "certs/ca.crt"


def test_default_thresholds(monkeypatch, no_env_file):
    for name in ("ALARM_TEMPERATURE_HIGH", "ALARM_VIBRATION_HIGH", "ALARM_OIL_LEVEL_LOW", "STALE_SECONDS"):
        monkeypatch.delenv(name, raising=False)
    importlib.reload(config)

    assert config.ALARM_THRESHOLDS == {
        "temperature_high": 80.0,
        "vibration_high": 4.5,
        "oil_level_low": 25.0,
    }
    assert config.STALE_SECONDS == 10


def test_thresholds_come_from_environment(monkeypatch):
    monkeypatch.setenv("ALARM_TEMPERATURE_HIGH", "70.5")
    monkeypatch.setenv("ALARM_OIL_LEVEL_LOW", "30")
    monkeypatch.setenv("STALE_SECONDS", "20")
    importlib.reload(config)

    assert config.ALARM_THRESHOLDS["temperature_high"] == 70.5
    assert config.ALARM_THRESHOLDS["oil_level_low"] == 30.0
    assert isinstance(config.ALARM_THRESHOLDS["vibration_high"], float)
    assert config.STALE_SECONDS == 20
