Create charts.py with two historical charts returned as PNG bytes.

- temperature_chart(readings) -> bytes
- vibration_chart(readings) -> bytes

Draw a line chart of the value over time with axis labels, units and a title.
Use matplotlib.figure.Figure and io.BytesIO, not pyplot.
An empty list of readings must also return a valid PNG.
