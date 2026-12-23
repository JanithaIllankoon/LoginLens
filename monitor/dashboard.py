"""Admin dashboard pages.

To build here: B3 (alert queue), B4 (alert detail), B5 (review form) and
B6 (login history). Put the B1 admin check on every route before it shows data.
"""

from flask import Blueprint, render_template

bp = Blueprint("dashboard", __name__)


@bp.get("/")
def home():
    return render_template("monitor/home.html")
