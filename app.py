import logging
from datetime import datetime, timedelta, timezone

from flask import Flask, Response, abort, jsonify, render_template, request

import config

MACHINES = ["machine01", "machine02", "machine03"]
PERIODS = [5, 15, 60, 360]
SUMMARY_FIELDS = ["temperature", "vibration"]


class DataUnavailable(Exception):
    """The history cannot be read or processed at the moment."""


def utc_text(moment):
    """Return ISO text with a time zone. MySQL returns UTC times without one."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.isoformat()


def event_to_dict(event):
    return {
        "device_id": event.device_id,
        "timestamp": utc_text(event.timestamp),
        "kind": event.kind,
        "value": event.value,
        "threshold": event.threshold,
    }


def selected_minutes():
    """Return the period of the request. Only the offered periods are allowed."""
    minutes = request.args.get("minutes", default="15")
    if minutes not in [str(period) for period in PERIODS]:
        abort(400, description="minutes must be one of " + str(PERIODS))
    return int(minutes)


def read_history(storage, device_id, minutes):
    """Return the readings of one machine for the last minutes, oldest first."""
    if storage is None:
        return []
    end = datetime.now(timezone.utc)
    try:
        return storage.history(device_id, end - timedelta(minutes=minutes), end)
    except Exception as error:
        raise DataUnavailable("history") from error


def summarize(readings):
    """Return the average and peak of every summary field."""
    if not readings:
        return {field: {"average": None, "peak": None} for field in SUMMARY_FIELDS}
    try:
        import analytics
        return {field: analytics.summary(readings, field) for field in SUMMARY_FIELDS}
    except Exception as error:
        raise DataUnavailable("analytics") from error


def draw_chart(kind, readings):
    """Return the PNG bytes of one chart."""
    try:
        import charts
        if kind == "temperature":
            return charts.temperature_chart(readings)
        return charts.vibration_chart(readings)
    except Exception as error:
        raise DataUnavailable("charts") from error


def create_app(live=None, storage=None):
    app = Flask(__name__)

    def live_snapshot():
        if live is None:
            return {"connected": False, "devices": {}}
        return live.snapshot()

    def known_machines():
        return sorted(set(MACHINES) | set(live_snapshot()["devices"]))

    @app.errorhandler(DataUnavailable)
    def data_unavailable(error):
        logging.error("Data unavailable: %s", error, exc_info=error)
        return jsonify({"error": f"{error} unavailable"}), 503

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            machines=MACHINES,
            periods=PERIODS,
            thresholds=config.ALARM_THRESHOLDS,
            stale_seconds=config.STALE_SECONDS,
        )

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/api/live")
    def api_live():
        return jsonify(live_snapshot())

    @app.route("/api/events")
    def api_events():
        if storage is None:
            return jsonify({"events": []})
        try:
            events = storage.events()
        except Exception as error:
            raise DataUnavailable("events") from error
        return jsonify({"events": [event_to_dict(event) for event in events]})

    @app.route("/api/summary")
    def api_summary():
        minutes = selected_minutes()
        devices = {}
        for device_id in known_machines():
            devices[device_id] = summarize(read_history(storage, device_id, minutes))
        return jsonify({"minutes": minutes, "devices": devices})

    @app.route("/api/charts/<any(temperature, vibration):kind>")
    def api_chart(kind):
        minutes = selected_minutes()
        device_id = request.args.get("device", MACHINES[0])
        if device_id not in known_machines():
            abort(400, description="unknown device")
        image = draw_chart(kind, read_history(storage, device_id, minutes))
        return Response(image, mimetype="image/png", headers={"Cache-Control": "no-store"})

    return app
