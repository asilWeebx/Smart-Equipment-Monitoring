Create templates/index.html, the first version of the dashboard page.

It is a complete HTML page with the title "Smart Equipment Monitoring", a paragraph
with id "status" that shows "MQTT disconnected" and a div with id "devices" that
shows "No data".

Its JavaScript calls fetch("/api/live") every second with setInterval and writes
"MQTT connected" or "MQTT disconnected" into the status paragraph, depending on
the field "connected" of the JSON answer. Do not reload the page.
