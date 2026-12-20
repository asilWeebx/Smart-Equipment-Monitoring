import config
import main


class FakeApp:
    def run(self, **settings):
        self.settings = settings


def test_main_runs_app_on_configured_port(monkeypatch):
    app = FakeApp()
    monkeypatch.setattr(main, "create_app", lambda: app)
    main.main()
    assert app.settings["host"] == "0.0.0.0"
    assert app.settings["port"] == config.APP_PORT
