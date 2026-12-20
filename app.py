from flask import Flask, jsonify, render_template

def create_app(live=None, storage=None):
    app = Flask(__name__)

    @app.route('/')
    def index():
        return render_template("index.html")

    @app.route('/health')
    def health():
        return jsonify({"status": "ok"})

    @app.route('/api/live')
    def api_live():
        if live is None:
            return jsonify({"connected": False, "devices": {}})
        else:
            return jsonify(live.snapshot())

    return app
