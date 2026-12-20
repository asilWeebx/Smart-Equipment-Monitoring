Create app.py with one function: def create_app(live=None, storage=None)

Import Flask, jsonify and render_template from flask.
Inside create_app write app = Flask(__name__), then three routes, then return app:

- GET /, function index(): returns render_template("index.html")
- GET /health, function health(): returns jsonify({"status": "ok"})
- GET /api/live, function api_live(): returns jsonify({"connected": False, "devices": {}})
  when live is None, otherwise it returns jsonify(live.snapshot())

The routes are nested functions inside create_app. There is no global app variable.
Do not name a route function live or storage, these are the parameters.
Do not start the server, do not use threads and do not import MQTT or MySQL here.
