"""Builds the monitoring app."""

import os

from flask import Flask

from common import db, proxy, settings, ui

from . import auth, dashboard, events, rerun
from .extensions import csrf, limiter, login_manager


def build_app(test_config: dict | None = None) -> Flask:
    app = Flask("monitor")
    if test_config is None:
        app.config.update(
            SECRET_KEY=settings.require_env("MONITOR_SECRET_KEY"),
            PROXY_SECRET=settings.require_env("PROXY_SECRET"),
            SERVICE_TOKEN=settings.require_env("SERVICE_TOKEN"),
            DATABASE=os.path.join(app.instance_path, "monitor.db"),
        )
    else:
        app.config.update(test_config)
    app.config.update(settings.cookie_settings("monitor_session"))
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(ui.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(events.bp)
    csrf.exempt(events.bp)  # the API uses the service token, not cookies
    app.cli.add_command(auth.create_admin)
    app.cli.add_command(rerun.detection_cli)

    proxy.trust_only_caddy(app)

    # Recover pending and failed detection events at startup (A5).
    rerun.recover_on_startup(app)

    return app