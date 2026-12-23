"""Employee pages: registration, sign-in, sign-out and home.

To build here: P3 (accounts and sessions), P4 (login events), P6 (rate limiting).
"""

from flask import Blueprint, render_template

from .extensions import login_manager

bp = Blueprint("auth", __name__)


@login_manager.user_loader
def load_user(user_id: str):
    # P3: load the user from portal.db. until then nobody is ever signed in.
    return None


@bp.get("/")
def home():
    return render_template("portal/home.html")
