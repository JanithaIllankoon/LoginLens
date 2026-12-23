"""The event API. The contract is docs/event-format.md.

To build here: A2 (token, validation, duplicates, 4 KB limit) and A3 (store the
event, then run detection).
"""

from flask import Blueprint, jsonify

bp = Blueprint("events", __name__, url_prefix="/api")


@bp.post("/events")
def receive_event():
    return jsonify(error="Not built yet (task A2)."), 501
