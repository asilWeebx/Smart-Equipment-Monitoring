import pytest

from app import create_app


class FakeLive:
    def snapshot(self):
        return {"connected": True, "devices": {"machine01": {}}}


@pytest.fixture
def client():
    return create_app().test_client()


def test_index_page_opens(client):
    assert client.get("/").status_code == 200


def test_health_does_not_need_mqtt(client):
    assert client.get("/health").json == {"status": "ok"}


def test_live_api_without_data(client):
    assert client.get("/api/live").json == {"connected": False, "devices": {}}


def test_live_api_returns_live_state():
    client = create_app(live=FakeLive()).test_client()
    assert client.get("/api/live").json["devices"] == {"machine01": {}}
