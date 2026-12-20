import importlib

import config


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
