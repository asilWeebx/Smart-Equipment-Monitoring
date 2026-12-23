import json
import mysql.connector
from reading import Reading, Event

class Storage:
    def __init__(self, mysql_config: dict):
        self._config = mysql_config

    def save_reading(self, reading) -> bool:
        conn = mysql.connector.connect(**self._config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO readings "
                "(topic, device_id, recorded_at, run_id, sequence_number, is_synthetic, telemetry) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    reading.topic,
                    reading.device_id,
                    reading.timestamp,
                    reading.run_id,
                    reading.sequence,
                    reading.synthetic,
                    json.dumps(reading.telemetry),
                )
            )
            conn.commit()
            return True
        except mysql.connector.IntegrityError:
            conn.rollback()
            return False
        finally:
            conn.close()

    def history(self, device_id, start, end) -> list[Reading]:
        conn = mysql.connector.connect(**self._config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT topic, device_id, recorded_at, run_id, sequence_number, is_synthetic, telemetry "
                "FROM readings "
                "WHERE device_id = %s AND recorded_at BETWEEN %s AND %s "
                "ORDER BY recorded_at ASC",
                (device_id, start, end)
            )
            rows = cursor.fetchall()
            return [
                Reading(
                    topic=row[0],
                    device_id=row[1],
                    timestamp=row[2],
                    run_id=row[3],
                    sequence=row[4],
                    synthetic=bool(row[5]),
                    telemetry=json.loads(row[6]),
                )
                for row in rows
            ]
        finally:
            conn.close()

    def save_event(self, event):
        conn = mysql.connector.connect(**self._config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO events "
                "(device_id, recorded_at, kind, measured_value, threshold_value) "
                "VALUES (%s, %s, %s, %s, %s)",
                (
                    event.device_id,
                    event.timestamp,
                    event.kind,
                    event.value,
                    event.threshold,
                )
            )
            conn.commit()
        finally:
            conn.close()

    def events(self, limit=50) -> list[Event]:
        conn = mysql.connector.connect(**self._config)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT device_id, recorded_at, kind, measured_value, threshold_value "
                "FROM events "
                "ORDER BY recorded_at DESC "
                "LIMIT %s",
                (limit,)
            )
            rows = cursor.fetchall()
            return [
                Event(
                    device_id=row[0],
                    timestamp=row[1],
                    kind=row[2],
                    value=row[3],
                    threshold=row[4],
                )
                for row in rows
            ]
        finally:
            conn.close()
