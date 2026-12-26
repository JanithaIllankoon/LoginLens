"""Checks that hold for both apps: proxy secret, cookies, settings, databases."""

import sqlite3

import flask
import pytest

from common import db, settings
from common.proxy import trust_only_caddy


@pytest.fixture(params=["portal", "monitor"])
def name(request):
    return request.param


@pytest.fixture
def app(name, request):
    return request.getfixturevalue(f"{name}_app")


@pytest.fixture
def client(name, request):
    return request.getfixturevalue(f"{name}_client")


def test_home_page_loads_through_caddy(client):
    from urllib.parse import urlsplit

    response = client.get(
        "/",
        base_url="https://localhost",
    )

    if client.application.name == "portal":
        assert response.status_code == 302
        assert urlsplit(response.headers["Location"]).path == "/login"

        login_page = client.get(
            response.headers["Location"],
            base_url="https://localhost",
        )

        assert login_page.status_code == 200

    else:
        assert response.status_code == 200


def test_styles_and_logo_are_served(client):
    for file in ("loginlens.css", "loginlens-app-icon.svg",
                 "vendor/bootstrap/bootstrap.min.css"):
        assert client.get(f"/common/{file}").status_code == 200


@pytest.mark.parametrize("headers", [
    {},
    {"X-LoginLens-Proxy": ""},
    {"X-LoginLens-Proxy": "wrong"},
    {"X-LoginLens-Proxy": "wr\u00f6ng"},
])
def test_request_without_the_proxy_secret_is_refused(app, headers):
    assert app.test_client().get("/", headers=headers).status_code == 403


def test_only_the_address_added_by_caddy_is_believed():
    app = flask.Flask(__name__)
    app.config["PROXY_SECRET"] = "s"
    app.add_url_rule("/ip", view_func=lambda: flask.request.remote_addr)
    trust_only_caddy(app)

    response = app.test_client().get("/ip", headers={
        "X-LoginLens-Proxy": "s",
        "X-Forwarded-For": "198.51.100.9, 203.0.113.25",
    })
    assert response.text == "203.0.113.25"


def test_cookie_flags(app, name):
    assert app.config["SESSION_COOKIE_NAME"] == f"{name}_session"
    for cookie in ("SESSION_COOKIE", "REMEMBER_COOKIE"):
        assert app.config[f"{cookie}_SECURE"] is True
        assert app.config[f"{cookie}_HTTPONLY"] is True
        assert app.config[f"{cookie}_SAMESITE"] == "Lax"


@pytest.mark.parametrize("value", [None, "", "  ", "change-me"])
def test_app_does_not_start_without_a_real_secret(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("PROXY_SECRET", raising=False)
    else:
        monkeypatch.setenv("PROXY_SECRET", value)
    with pytest.raises(RuntimeError, match="PROXY_SECRET"):
        settings.require_env("PROXY_SECRET")


def test_init_db_keeps_an_existing_database(app):
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code != 0
    assert "already exists" in result.output


def test_init_db_reset_starts_again(app, name):
    table = {"portal": "users", "monitor": "dashboard_users"}[name]
    conn = db.connect(app.config["DATABASE"])
    conn.execute(f"DROP TABLE {table}")
    conn.close()

    result = app.test_cli_runner().invoke(args=["init-db", "--reset"], input="y\n")

    assert result.exit_code == 0, result.output
    conn = db.connect(app.config["DATABASE"])
    assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
    conn.close()


def test_foreign_keys_are_enforced(monitor_app):
    with monitor_app.app_context():
        with pytest.raises(sqlite3.IntegrityError):
            db.get_db().execute("INSERT INTO alert_events VALUES (1, 'no-such-event')")
