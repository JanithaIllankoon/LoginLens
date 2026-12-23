"""Fixtures for every test file.

portal and monitor are test clients that look like requests from Caddy. Each
test gets its own empty databases.
"""

import pytest

import monitor
import portal

PROXY_SECRET = "test-proxy-secret"


def _test_app(module, name, tmp_path):
    app = module.create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "PROXY_SECRET": PROXY_SECRET,
            "SERVICE_TOKEN": "test-service-token",
            "DATABASE": str(tmp_path / f"{name}.db"),
        }
    )
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    return app


def _client_behind_caddy(app):
    client = app.test_client()
    client.environ_base["HTTP_X_LOGINLENS_PROXY"] = PROXY_SECRET
    client.environ_base["HTTP_X_FORWARDED_FOR"] = "203.0.113.25"
    client.environ_base["HTTP_X_FORWARDED_PROTO"] = "https"
    return client


@pytest.fixture
def portal_app(tmp_path):
    return _test_app(portal, "portal", tmp_path)


@pytest.fixture
def monitor_app(tmp_path):
    return _test_app(monitor, "monitor", tmp_path)


@pytest.fixture
def portal_client(portal_app):
    return _client_behind_caddy(portal_app)


@pytest.fixture
def monitor_client(monitor_app):
    return _client_behind_caddy(monitor_app)
