Create storage.py. It saves readings and events in MySQL and reads them back.
The tables are in db/init.sql.

Imports: json, mysql.connector, and Reading and Event from reading.
Build every SQL string with %s placeholders and pass the values as a tuple.
Never format values into the SQL string yourself.

class Storage:
- __init__(self, mysql_config: dict): store it as self._config, do not connect here.
- Every method opens its own connection and closes it, so the tests can replace
  mysql.connector.connect with a fake one:
      conn = mysql.connector.connect(**self._config)
      try:
          cursor = conn.cursor()
          ...
      finally:
          conn.close()
  Do not keep a connection open between calls.

- save_reading(self, reading) -> bool:
  INSERT one row into readings with the columns in this exact order:
      topic, device_id, recorded_at, run_id, sequence_number, is_synthetic, telemetry
  and the values in the same order:
      reading.topic, reading.device_id, reading.timestamp, reading.run_id,
      reading.sequence, reading.synthetic, json.dumps(reading.telemetry)
  Store telemetry as JSON text with json.dumps.
  The UNIQUE KEY (topic, run_id, sequence_number) rejects a duplicate message.
  Catch mysql.connector.IntegrityError, call conn.rollback() and return False.
  On success call conn.commit() and return True.

- history(self, device_id, start, end) -> list of Reading, oldest first:
  SELECT topic, device_id, recorded_at, run_id, sequence_number, is_synthetic, telemetry
  FROM readings
  WHERE device_id = %s AND recorded_at BETWEEN %s AND %s
  ORDER BY recorded_at ASC
  with the values (device_id, start, end).
  Read the rows with cursor.fetchall() and rebuild each one, by column position:
      Reading(topic=row[0], device_id=row[1], timestamp=row[2], run_id=row[3],
              sequence=row[4], synthetic=bool(row[5]), telemetry=json.loads(row[6]))

- save_event(self, event):
  INSERT into events the columns in this exact order:
      device_id, recorded_at, kind, measured_value, threshold_value
  with the values (event.device_id, event.timestamp, event.kind,
      event.value, event.threshold).
  Then call conn.commit().

- events(self, limit=50) -> list of Event, newest first:
  SELECT device_id, recorded_at, kind, measured_value, threshold_value
  FROM events ORDER BY recorded_at DESC LIMIT %s
  with the values (limit,).
  Read the rows with cursor.fetchall() and rebuild each one, by column position:
      Event(device_id=row[0], timestamp=row[1], kind=row[2],
            value=row[3], threshold=row[4])

Use a plain cursor from conn.cursor(), run cursor.execute(sql, values), and for the
SELECT methods read the result with cursor.fetchall().
Write short, simple functions that a student can explain.
