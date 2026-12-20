from pathlib import Path


def load_page():
    return Path("templates/index.html").read_text(encoding="utf-8")


def test_page_has_status_and_devices():
    page = load_page()
    assert 'id="status"' in page
    assert 'id="devices"' in page
    assert "No data" in page


def test_page_updates_without_reloading():
    page = load_page()
    assert "setInterval" in page
    assert "/api/live" in page
    assert "location.reload" not in page
