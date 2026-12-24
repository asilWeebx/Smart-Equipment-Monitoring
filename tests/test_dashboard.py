import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import config
from app import create_app
from reading import Event, Reading

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
PNG = b"\x89PNG\r\n\x1a\n fake image"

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
    "humidity": 45.0,
    "noise_level": 78.0,
    "operating_hours": 1203.5,
}


def make_reading(device_id, sequence, temperature):
    telemetry = {**TELEMETRY, "temperature": temperature}
    topic = "group01/industrial/" + device_id
    return Reading(topic, device_id, NOW, "run-1", sequence, True, telemetry)


class FakeLive:
    def __init__(self, *names):
        self.names = names

    def snapshot(self):
        device = {"timestamp": NOW.isoformat(), "telemetry": TELEMETRY, "updated": 1000.0, "stale": True}
        return {"connected": True, "devices": {name: device for name in self.names}}


class FakeStorage:
    def __init__(self):
        self.calls = []
        self.readings = {"machine01": [make_reading("machine01", 1, 70.0), make_reading("machine01", 2, 90.0)]}

    def history(self, device_id, start, end):
        self.calls.append((device_id, start, end))
        return self.readings.get(device_id, [])

    def events(self, limit=50):
        return [
            Event("machine02", datetime(2026, 12, 23, 10, 5), "low_oil_level", 20.0, 25.0),
            Event("machine01", NOW, "high_temperature", 90.0, 80.0),
        ]


class BrokenStorage:
    def history(self, device_id, start, end):
        raise ConnectionError("secret-host refused")

    def events(self, limit=50):
        raise ConnectionError("secret-host refused")


def fake_summary(readings, field):
    values = [reading.telemetry[field] for reading in readings]
    return {"average": sum(values) / len(values), "peak": max(values)}


@pytest.fixture
def drawn(monkeypatch):
    """Replace analytics and charts, and record what the charts receive."""
    calls = []

    def fake_chart(kind):
        def draw(readings):
            calls.append((kind, readings))
            return PNG
        return draw

    monkeypatch.setitem(sys.modules, "analytics", SimpleNamespace(summary=fake_summary))
    monkeypatch.setitem(sys.modules, "charts", SimpleNamespace(
        temperature_chart=fake_chart("temperature"), vibration_chart=fake_chart("vibration")))
    return calls


@pytest.fixture
def storage():
    return FakeStorage()


@pytest.fixture
def client(storage, drawn):
    return create_app(live=FakeLive("machine01"), storage=storage).test_client()


# Page

def test_page_opens_without_data():
    response = create_app().test_client().get("/")
    assert response.status_code == 200
    assert "No data" in response.text


def test_page_shows_configured_thresholds(monkeypatch):
    monkeypatch.setattr(config, "ALARM_THRESHOLDS",
                        {"temperature_high": 71.5, "vibration_high": 3.3, "oil_level_low": 18.5})
    page = create_app().test_client().get("/").text
    assert "temperature above 71.5" in page
    assert "vibration above 3.3" in page
    assert "oil level below 18.5" in page


def test_page_knows_all_telemetry_fields(client):
    page = client.get("/").text
    assert all(f"{field}: [" in page for field in TELEMETRY)
    assert "power: [" not in page


# Live data

def test_live_api_returns_all_fields_and_stale_mark(client):
    data = client.get("/api/live").json
    machine = data["devices"]["machine01"]
    assert data["connected"] is True
    assert machine["telemetry"] == TELEMETRY
    assert machine["stale"] is True
    assert machine["updated"] == 1000.0


# Events

def test_events_keep_order_and_have_utc_time(client):
    events = client.get("/api/events").json["events"]
    assert [event["device_id"] for event in events] == ["machine02", "machine01"]
    assert events[0] == {
        "device_id": "machine02",
        "timestamp": "2026-12-23T10:05:00+00:00",
        "kind": "low_oil_level",
        "value": 20.0,
        "threshold": 25.0,
    }


# Average and peak

def test_summary_compares_three_machines(client):
    data = client.get("/api/summary?minutes=60").json
    assert data["minutes"] == 60
    assert set(data["devices"]) == {"machine01", "machine02", "machine03"}
    assert data["devices"]["machine01"]["temperature"] == {"average": 80.0, "peak": 90.0}
    assert data["devices"]["machine02"]["vibration"] == {"average": None, "peak": None}


def test_summary_includes_new_machine_from_live_data(storage, drawn):
    client = create_app(live=FakeLive("machine04"), storage=storage).test_client()
    assert "machine04" in client.get("/api/summary").json["devices"]


# Charts

@pytest.mark.parametrize("kind", ["temperature", "vibration"])
def test_chart_uses_selected_machine_and_period(client, storage, drawn, kind):
    response = client.get(f"/api/charts/{kind}?device=machine01&minutes=60")

    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert response.data == PNG
    assert drawn == [(kind, storage.readings["machine01"])]

    device_id, start, end = storage.calls[0]
    assert device_id == "machine01"
    assert end - start == timedelta(minutes=60)
    assert end.utcoffset() == timedelta(0)
    assert abs(datetime.now(timezone.utc) - end) < timedelta(minutes=1)


@pytest.mark.parametrize("url, status", [
    ("/api/charts/temperature?minutes=7", 400),
    ("/api/charts/temperature?minutes=abc", 400),
    ("/api/charts/temperature?device=printer01", 400),
    ("/api/charts/pressure", 404),
    ("/api/summary?minutes=-5", 400),
])
def test_wrong_selection_is_rejected(client, storage, url, status):
    assert client.get(url).status_code == status
    assert storage.calls == []


# Missing parts must not stop the dashboard

def test_api_works_without_storage(drawn):
    client = create_app().test_client()
    assert client.get("/api/events").json == {"events": []}
    assert client.get("/api/summary").json["devices"]["machine01"]["temperature"] == {"average": None, "peak": None}
    assert client.get("/api/charts/vibration").status_code == 200
    assert drawn == [("vibration", [])]


@pytest.mark.parametrize("url", ["/api/events", "/api/summary", "/api/charts/temperature"])
def test_database_failure_does_not_stop_live_data(drawn, url):
    client = create_app(live=FakeLive("machine01"), storage=BrokenStorage()).test_client()
    response = client.get(url)

    assert response.status_code == 503
    assert "unavailable" in response.json["error"]
    assert "secret-host" not in response.text
    assert client.get("/").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/api/live").json["connected"] is True


@pytest.mark.parametrize("module, url", [("analytics", "/api/summary"), ("charts", "/api/charts/temperature")])
def test_missing_module_gives_503(client, monkeypatch, module, url):
    monkeypatch.setitem(sys.modules, module, None)
    assert client.get(url).status_code == 503
    assert client.get("/").status_code == 200
