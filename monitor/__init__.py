"""Monitoring app: event API, detection engine and admin dashboard.

Keep Flask out of this file. The offline experiment imports monitor.detection,
which loads this file first, and it must not need Flask (NFR14).
"""


def create_app(test_config: dict | None = None):
    from .app import build_app

    return build_app(test_config)
