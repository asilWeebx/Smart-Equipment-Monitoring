import io
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from matplotlib.figure import Figure
from matplotlib.image import imread

from charts import temperature_chart, vibration_chart
from reading import Reading

START = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
CHARTS = [
    (temperature_chart, "Temperature", "°C", [60.0, 75.0, 68.0]),
    (vibration_chart, "Vibration", "mm/s", [1.5, 3.0, 2.2]),
]


@pytest.fixture
def readings():
    result = []
    for number, (temperature, vibration) in enumerate([(60.0, 1.5), (75.0, 3.0), (68.0, 2.2)]):
        telemetry = {"temperature": temperature, "vibration": vibration, "oil_level": 70.0}
        result.append(Reading("group01/industrial/machine01", "machine01",
                              START + timedelta(seconds=number), "run-1", number, True, telemetry))
    return result


@pytest.fixture
def saved(monkeypatch):
    """Remember every figure that is saved, to check what was drawn."""
    figures = []
    original = Figure.savefig

    def savefig(self, *args, **kwargs):
        figures.append(self)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", savefig)
    return figures


def check_png(data):
    """Decode the whole image, not only its signature."""
    assert isinstance(data, bytes)
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    height, width = imread(io.BytesIO(data), format="png").shape[:2]
    assert height > 100 and width > 100


@pytest.mark.parametrize("chart, title, unit, values", CHARTS)
def test_chart_is_valid_png(readings, chart, title, unit, values):
    check_png(chart(readings))


@pytest.mark.parametrize("chart, title, unit, values", CHARTS)
def test_empty_chart_is_valid_png(saved, chart, title, unit, values):
    check_png(chart([]))
    assert "No data" in [text.get_text() for text in saved[0].axes[0].texts]


@pytest.mark.parametrize("chart, title, unit, values", CHARTS)
def test_chart_shows_the_right_values(readings, saved, chart, title, unit, values):
    chart(readings)
    line = saved[0].axes[0].lines[0]
    assert list(line.get_ydata()) == values
    assert list(line.get_xdata()) == [reading.timestamp for reading in readings]


@pytest.mark.parametrize("chart, title, unit, values", CHARTS)
def test_chart_has_title_labels_and_units(readings, saved, chart, title, unit, values):
    chart(readings)
    axes = saved[0].axes[0]
    assert title in axes.get_title()
    assert axes.get_xlabel() != ""
    assert unit in axes.get_ylabel()


def test_pyplot_is_not_used():
    # pyplot keeps global state and is not safe in Flask threads
    assert "pyplot" not in Path("charts.py").read_text(encoding="utf-8")
