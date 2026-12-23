"""Employee portal: registration, sign-in and the event outbox."""

import os

from flask import Flask

from common import db, proxy, settings, ui


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    if test_config is None:
        app.config.update(
            SECRET_KEY=settings.require_env("PORTAL_SECRET_KEY"),
            PROXY_SECRET=settings.require_env("PROXY_SECRET"),
            SERVICE_TOKEN=settings.require_env("SERVICE_TOKEN"),
            MONITOR_API_URL=os.environ.get("MONITOR_API_URL"),
            MONITOR_CA_BUNDLE=os.environ.get("MONITOR_CA_BUNDLE"),
            DATABASE=os.path.join(app.instance_path, "portal.db"),
        )
    else:
        app.config.update(test_config)
    app.config.update(settings.cookie_settings("portal_session"))
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    from . import auth, outbox
    from .extensions import csrf, limiter, login_manager

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(ui.bp)
    app.register_blueprint(auth.bp)
    app.cli.add_command(outbox.outbox_cli)

    proxy.trust_only_caddy(app)
    return app
