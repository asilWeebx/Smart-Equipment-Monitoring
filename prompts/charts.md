Create charts.py with two historical charts returned as PNG bytes.

- temperature_chart(readings) -> bytes
- vibration_chart(readings) -> bytes

Draw a line chart of the value over time with axis labels, units and a title.
Use matplotlib.figure.Figure and io.BytesIO, not pyplot.
An empty list of readings must also return a valid PNG.

The telemetry keys are "temperature" (unit °C) and "vibration" (unit mm/s).
Both functions call one helper, draw_chart(readings, field, title, unit) -> bytes:
1. figure = Figure(figsize=(8, 4)) and axes = figure.subplots()
2. times are reading.timestamp and values are reading.telemetry[field]
3. axes.plot(times, values)
4. axes.set_title(title), axes.set_xlabel("Time"), axes.set_ylabel(title + ", " + unit)
5. when readings is empty, write "No data" in the middle of the axes with axes.text
6. figure.autofmt_xdate(), then save with figure.savefig(buffer, format="png")
   and return buffer.getvalue()
The titles are "Temperature" and "Vibration".

Start each function with its docstring:
      def draw_chart(readings, field, title, unit):
          """Draw one telemetry field over time and return the PNG bytes."""
      def temperature_chart(readings):
          """Return the temperature chart as PNG bytes."""
      def vibration_chart(readings):
          """Return the vibration chart as PNG bytes."""
