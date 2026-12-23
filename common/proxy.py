"""Only accept requests that came through Caddy (NFR7)."""

import hmac

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix


class RequireProxySecret:
    """Answer 403 unless Caddy's X-LoginLens-Proxy header is present and correct."""

    def __init__(self, wsgi_app, secret: str):
        self.wsgi_app = wsgi_app
        self.secret = secret.encode()

    def __call__(self, environ, start_response):
        # removed from environ so the secret can't end up in a log or error page
        sent = environ.pop("HTTP_X_LOGINLENS_PROXY", "").encode("latin-1")
        if not hmac.compare_digest(sent, self.secret):
            start_response("403 Forbidden", [("Content-Type", "text/plain")])
            return [b"Forbidden"]
        return self.wsgi_app(environ, start_response)


def trust_only_caddy(app: Flask) -> None:
    """Check the secret first, and only then believe X-Forwarded-For."""
    behind_proxy = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    app.wsgi_app = RequireProxySecret(behind_proxy, app.config["PROXY_SECRET"])
