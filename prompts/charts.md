Create charts.py with two historical charts returned as PNG bytes.

- temperature_chart(readings) -> bytes
- vibration_chart(readings) -> bytes

Draw a line chart of the value over time with axis labels, units and a title.
Use matplotlib.figure.Figure and io.BytesIO, not pyplot.
An empty list of readings must also return a valid PNG.

The only imports are io and Figure from matplotlib.figure.
The telemetry keys are "temperature" (unit °C) and "vibration" (unit mm/s).
Both functions call one helper. It always draws the line, saves the figure and
returns the bytes. Only the "No data" text depends on readings:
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
      def vibration_chart(readings):
          """Return the vibration chart as PNG bytes."""
The titles are "Temperature" and "Vibration".
