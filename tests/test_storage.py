import json
from datetime import datetime

import mysql.connector
import pytest

import storage
from reading import Event, Reading

BASE_TIME = datetime(2026, 12, 23, 10, 0, 0)


def make_reading(**changes):
    data = dict(
        topic="group01/industrial/machine01",
        device_id="machine01",
        timestamp=BASE_TIME,
        run_id="run-1",
        sequence=1,
        synthetic=False,
        telemetry={"temperature": 70.0, "vibration": 2.0},
    )
    data.update(changes)
    return Reading(**data)


def make_event(**changes):
    data = dict(
        device_id="machine01",
        timestamp=BASE_TIME,
        kind="temperature_high",
        value=92.0,
        threshold=80.0,
    )
    data.update(changes)
    return Event(**data)


# A fake MySQL that lives in memory, so the tests never touch a real database.
# It understands only the four statements storage.py uses and relies on the
# column order fixed in prompts/storage.md.

class FakeCursor:
    def __init__(self, db):
        self._db = db
        self._result = []

    def execute(self, sql, params=()):
        text = " ".join(sql.lower().split())
        params = tuple(params)
        self._db.queries.append((text, params))

        if "insert into readings" in text:
            key = (params[0], params[3], params[4])  # topic, run_id, sequence_number
            if key in self._db.reading_keys:
                raise mysql.connector.IntegrityError("duplicate message")
            self._db.reading_keys.add(key)
            self._db.readings.append(params)
        elif "insert into events" in text:
            self._db.events.append(params)
        elif "from readings" in text:
            device_id, start, end = params
            rows = [row for row in self._db.readings
                    if row[1] == device_id and start <= row[2] <= end]
            rows.sort(key=lambda row: row[2])  # recorded_at ASC
            self._result = rows
        elif "from events" in text:
            limit = params[0]
            rows = sorted(self._db.events, key=lambda row: row[1], reverse=True)
            self._result = rows[:limit]
        else:
            self._result = []

    def fetchall(self):
        return list(self._result)

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeConnection:
    def __init__(self, db):
        self._db = db
        self.committed = 0
        self.rolled_back = 0
        self.closed = False

    def cursor(self, *args, **kwargs):
        return FakeCursor(self._db)

    def commit(self):
        self.committed += 1

    def rollback(self):
        self.rolled_back += 1

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class FakeMySQL:
    def __init__(self):
        self.readings = []
        self.reading_keys = set()
        self.events = []
        self.queries = []
        self.connections = []
        self.config = None

    def connect(self, **config):
        self.config = config
        conn = FakeConnection(self)
        self.connections.append(conn)
        return conn


@pytest.fixture
def db(monkeypatch):
    fake = FakeMySQL()
    monkeypatch.setattr(mysql.connector, "connect", fake.connect)
    return fake


@pytest.fixture
def store(db):
    return storage.Storage({"host": "localhost", "database": "equipment"})


# save_reading

def test_save_reading_inserts_and_commits(store, db):
    assert store.save_reading(make_reading()) is True
    assert len(db.readings) == 1
    assert db.connections[0].committed == 1
    assert db.connections[0].closed is True


def test_save_reading_stores_telemetry_as_json_text(store, db):
    telemetry = {"temperature": 71.5, "vibration": 3.0}
    store.save_reading(make_reading(telemetry=telemetry))

    text, params = db.queries[0]
    assert "insert into readings" in text
    assert params[-1] == json.dumps(telemetry)


def test_duplicate_reading_returns_false(store, db):
    reading = make_reading(sequence=5)

    assert store.save_reading(reading) is True
    assert store.save_reading(reading) is False
    assert len(db.readings) == 1
    assert db.connections[1].rolled_back == 1
    assert db.connections[1].committed == 0


def test_same_sequence_but_different_run_is_not_a_duplicate(store, db):
    assert store.save_reading(make_reading(run_id="run-1", sequence=1)) is True
    assert store.save_reading(make_reading(run_id="run-2", sequence=1)) is True
    assert len(db.readings) == 2


# history

def test_history_returns_readings_oldest_first(store, db):
    store.save_reading(make_reading(sequence=3, timestamp=datetime(2026, 12, 23, 10, 0, 2)))
    store.save_reading(make_reading(sequence=1, timestamp=datetime(2026, 12, 23, 10, 0, 0)))
    store.save_reading(make_reading(sequence=2, timestamp=datetime(2026, 12, 23, 10, 0, 1)))

    history = store.history(
        "machine01", datetime(2026, 12, 23, 9, 0, 0), datetime(2026, 12, 23, 11, 0, 0)
    )

    assert [r.sequence for r in history] == [1, 2, 3]
    assert all(isinstance(r, Reading) for r in history)
    assert history[0].device_id == "machine01"
    assert history[0].telemetry == {"temperature": 70.0, "vibration": 2.0}


def test_history_filters_by_device_and_period(store, db):
    store.save_reading(make_reading(
        device_id="machine01", sequence=1, timestamp=datetime(2026, 12, 23, 10, 0, 0)))
    store.save_reading(make_reading(
        device_id="machine02", sequence=1, timestamp=datetime(2026, 12, 23, 10, 0, 0)))
    store.save_reading(make_reading(
        device_id="machine01", sequence=2, timestamp=datetime(2026, 12, 24, 10, 0, 0)))

    history = store.history(
        "machine01", datetime(2026, 12, 23, 0, 0, 0), datetime(2026, 12, 23, 23, 0, 0)
    )

    assert [(r.device_id, r.sequence) for r in history] == [("machine01", 1)]


def test_history_without_rows_is_empty(store, db):
    result = store.history(
        "machine01", datetime(2026, 12, 23, 0, 0, 0), datetime(2026, 12, 23, 23, 0, 0)
    )
    assert result == []


# save_event and events

def test_save_event_inserts_and_commits(store, db):
    store.save_event(make_event())

    assert len(db.events) == 1
    assert db.connections[0].committed == 1
    text, _ = db.queries[0]
    assert "insert into events" in text


def test_events_returns_newest_first(store, db):
    store.save_event(make_event(kind="a", timestamp=datetime(2026, 12, 23, 10, 0, 0)))
    store.save_event(make_event(kind="b", timestamp=datetime(2026, 12, 23, 10, 0, 2)))
    store.save_event(make_event(kind="c", timestamp=datetime(2026, 12, 23, 10, 0, 1)))

    events = store.events()

    assert [e.kind for e in events] == ["b", "c", "a"]
    assert all(isinstance(e, Event) for e in events)
    assert events[0].value == 92.0
    assert events[0].threshold == 80.0


def test_events_respects_limit(store, db):
    for second in range(5):
        store.save_event(make_event(timestamp=datetime(2026, 12, 23, 10, 0, second)))

    assert len(store.events(limit=2)) == 2
    _, params = db.queries[-1]
    assert params[-1] == 2


# connection lifecycle

def test_each_call_opens_and_closes_its_own_connection(store, db):
    store.save_reading(make_reading())
    store.history(
        "machine01", datetime(2026, 12, 23, 0, 0, 0), datetime(2026, 12, 23, 23, 0, 0)
    )

    assert len(db.connections) == 2
    assert all(conn.closed for conn in db.connections)


def test_connection_uses_the_given_config(store, db):
    store.save_reading(make_reading())
    assert db.config == {"host": "localhost", "database": "equipment"}
