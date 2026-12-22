Create storage.py. It saves readings and events in MySQL. The tables are in db/init.sql.

class Storage:
- __init__(mysql_config: dict)
- save_reading(reading) -> bool. Returns False when the same topic, run_id and
  sequence are already stored.
- history(device_id, start, end) -> list of Reading, oldest first.
- save_event(event)
- events(limit=50) -> list of Event, newest first.

Use mysql.connector and %s parameters. Store telemetry as JSON text.
Every method opens its own connection with mysql.connector.connect(**mysql_config)
and closes it, so the tests can replace mysql.connector.connect with a fake one.
