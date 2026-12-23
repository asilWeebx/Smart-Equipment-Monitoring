import io
from datetime import datetime, timedelta, timezone
from matplotlib.figure import Figure

def draw_chart(readings, field, title, unit):
    """Draw one telemetry field over time and return the PNG bytes."""
    figure = Figure(figsize=(8, 4))
    axes = figure.subplots()
    times = [reading.timestamp for reading in readings]
    values = [reading.telemetry[field] for reading in readings]
    axes.plot(times, values)
    axes.set_title(title)
    axes.set_xlabel("Time")
    axes.set_ylabel(f"{title}, {unit}")
    if not readings:
        # Show a message in the middle of the empty chart
        axes.text(0.5, 0.5, "No data", ha="center", va="center", transform=axes.transAxes)
    # Rotate the time labels so they do not overlap
    figure.autofmt_xdate()
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png")
    return buffer.getvalue()

def temperature_chart(readings):
    """Return the temperature chart as PNG bytes."""
    return draw_chart(readings, "temperature", "Temperature", "°C")

def vibration_chart(readings):
    """Return the vibration chart as PNG bytes."""
    return draw_chart(readings, "vibration", "Vibration", "mm/s")
