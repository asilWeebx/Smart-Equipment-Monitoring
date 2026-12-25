import ast
import logging
from datetime import datetime, timezone
from pathlib import Path

import pytest

import config
import main
from reading import Reading

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def no_active_alarms():
    """Every test starts without alarms of the test before it."""
    main.active_alarms.clear()


def make_reading(temperature=60.0, vibration=2.0, oil_level=70.0, device_id="machine01"):
    telemetry = {"temperature": temperature, "vibration": vibration, "oil_level": oil_level}
    return Reading("group01/industrial/" + device_id, device_id, NOW, "run-1", 1, True, telemetry)


class FakeStorage:
    def __init__(self, mysql_config=None, saved=True, error=None):
        self.mysql_config = mysql_config
        self.saved = saved
        self.error = error
        self.readings = []
        self.saved_events = []

    def save_reading(self, reading):
        if self.error:
            raise self.error
        self.readings.append(reading)
        return self.saved

    def save_event(self, event):
        self.saved_events.append(event)


# One reading

def test_reading_is_saved_without_events():
    storage = FakeStorage()
    reading = make_reading()
    main.handle_reading(storage, reading)
    assert storage.readings == [reading]
    assert storage.saved_events == []


def test_events_are_saved_for_every_crossed_limit():
    storage = FakeStorage()
    main.handle_reading(storage, make_reading(temperature=95.0, vibration=7.0, oil_level=10.0))
    kinds = {event.kind for event in storage.saved_events}
    assert kinds == {"high_temperature", "high_vibration", "low_oil_level"}


def test_limits_come_from_config(monkeypatch):
    # With a lower limit the same temperature becomes an event
    thresholds = {**config.ALARM_THRESHOLDS, "temperature_high": 50.0}
    monkeypatch.setattr(config, "ALARM_THRESHOLDS", thresholds)
    storage = FakeStorage()
    main.handle_reading(storage, make_reading(temperature=60.0))
    assert [event.kind for event in storage.saved_events] == ["high_temperature"]
    assert storage.saved_events[0].threshold == 50.0


def test_duplicate_reading_saves_no_events():
    storage = FakeStorage(saved=False)
    main.handle_reading(storage, make_reading(temperature=95.0))
    assert storage.saved_events == []


# One alarm is one event: it is saved when the alarm starts, not every second

def test_lasting_alarm_is_saved_once():
    storage = FakeStorage()
    for temperature in (95.0, 96.0, 97.0):
        main.handle_reading(storage, make_reading(temperature=temperature))
    assert [event.value for event in storage.saved_events] == [95.0]
    assert len(storage.readings) == 3


def test_alarm_is_saved_again_after_a_normal_value():
    storage = FakeStorage()
    for temperature in (95.0, 60.0, 96.0):
        main.handle_reading(storage, make_reading(temperature=temperature))
    assert [event.value for event in storage.saved_events] == [95.0, 96.0]


def test_second_alarm_is_saved_while_the_first_lasts():
    storage = FakeStorage()
    main.handle_reading(storage, make_reading(temperature=95.0))
    main.handle_reading(storage, make_reading(temperature=95.0, vibration=7.0))
    assert [event.kind for event in storage.saved_events] == ["high_temperature", "high_vibration"]


def test_machines_have_separate_alarms():
    storage = FakeStorage()
    for device_id in ("machine01", "machine02", "machine01", "machine02"):
        main.handle_reading(storage, make_reading(temperature=95.0, device_id=device_id))
    assert [event.device_id for event in storage.saved_events] == ["machine01", "machine02"]


def test_event_is_saved_later_when_mysql_failed():
    storage = FakeStorage(error=RuntimeError("MySQL is down"))
    main.handle_reading(storage, make_reading(temperature=95.0))
    storage.error = None
    main.handle_reading(storage, make_reading(temperature=96.0))
    assert [event.value for event in storage.saved_events] == [96.0]


def test_event_is_saved_later_when_only_the_event_failed(monkeypatch):
    storage = FakeStorage()

    def broken_save(event):
        raise RuntimeError("MySQL is down")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save_event", broken_save)
        main.handle_reading(storage, make_reading(temperature=95.0))
    main.handle_reading(storage, make_reading(temperature=96.0))
    assert [event.value for event in storage.saved_events] == [96.0]


def test_storage_error_is_logged_not_raised(caplog):
    storage = FakeStorage(error=RuntimeError("MySQL is down"))
    with caplog.at_level(logging.ERROR):
        main.handle_reading(storage, make_reading())
    assert any(record.levelno >= logging.ERROR for record in caplog.records)


# The whole application

@pytest.fixture
def parts(monkeypatch):
    """Replace every module with a fake and remember what main() did with them."""
    parts = {"run_error": None}

    class FakeLive:
        pass

    class FakeListener:
        def __init__(self, live, on_reading):
            self.live = live
            self.on_reading = on_reading
            self.started = False
            self.stopped = False
            parts["listener"] = self

        def start(self):
            self.started = True

        def stop(self):
            self.stopped = True

    class FakeApp:
        def __init__(self, live, storage):
            self.live = live
            self.storage = storage
            self.settings = None
            parts["app"] = self

        def run(self, **settings):
            self.settings = settings
            parts["started_before_run"] = parts["listener"].started
            if parts["run_error"]:
                raise parts["run_error"]

    def fake_storage(mysql_config):
        parts["storage"] = FakeStorage(mysql_config)
        return parts["storage"]

    monkeypatch.setattr(main, "LiveState", FakeLive)
    monkeypatch.setattr(main, "Storage", fake_storage)
    monkeypatch.setattr(main, "MqttListener", FakeListener)
    monkeypatch.setattr(main, "create_app", FakeApp)
    return parts


def test_main_runs_app_on_configured_port(parts):
    main.main()
    assert parts["app"].settings["host"] == "0.0.0.0"
    assert parts["app"].settings["port"] == config.APP_PORT


def test_storage_uses_mysql_config(parts):
    main.main()
    assert parts["storage"].mysql_config == config.MYSQL_CONFIG


def test_dashboard_gets_the_live_state_and_storage(parts):
    main.main()
    assert parts["app"].live is parts["listener"].live
    assert parts["app"].storage is parts["storage"]


def test_listener_starts_before_the_web_server(parts):
    main.main()
    assert parts["started_before_run"] is True


def test_listener_stops_when_the_web_server_stops(parts):
    main.main()
    assert parts["listener"].stopped is True


def test_listener_stops_when_the_web_server_fails(parts):
    parts["run_error"] = RuntimeError("port is busy")
    with pytest.raises(RuntimeError):
        main.main()
    assert parts["listener"].stopped is True


def test_main_starts_when_run_as_a_script():
    # Docker starts the application with "python main.py"
    tree = ast.parse(Path(main.__file__).read_text(encoding="utf-8"))
    blocks = [ast.unparse(node) for node in tree.body if isinstance(node, ast.If)]
    assert "if __name__ == '__main__':\n    main()" in blocks


def test_functions_have_docstrings():
    assert main.handle_reading.__doc__
    assert main.main.__doc__


def test_received_reading_reaches_storage(parts):
    main.main()
    reading = make_reading(temperature=95.0)
    parts["listener"].on_reading(reading)
    assert parts["storage"].readings == [reading]
    assert [event.kind for event in parts["storage"].saved_events] == ["high_temperature"]
