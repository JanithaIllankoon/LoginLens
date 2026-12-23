"""Settings both apps load the same way."""

import os


def require_env(name: str) -> str:
    """Return a secret from the environment, or stop the app from starting."""
    value = os.environ.get(name, "").strip()
    if not value or value == "change-me":
        raise RuntimeError(
            f"{name} is not set. Run scripts/setup.py, or fill it in in .env."
        )
    return value


def cookie_settings(session_cookie_name: str) -> dict:
    """Cookie flags from NFR5. Each app needs its own cookie name, because
    browsers don't separate localhost cookies by port."""
    return {
        "SESSION_COOKIE_NAME": session_cookie_name,
        "SESSION_COOKIE_SECURE": True,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "REMEMBER_COOKIE_NAME": f"{session_cookie_name}_remember",
        "REMEMBER_COOKIE_SECURE": True,
        "REMEMBER_COOKIE_HTTPONLY": True,
        "REMEMBER_COOKIE_SAMESITE": "Lax",
    }
