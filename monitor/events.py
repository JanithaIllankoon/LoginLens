"""The event API. The contract is docs/event-format.md.
Stores validated events before running detection."""

import hmac
import ipaddress
import json
import re
import unicodedata
import sqlite3


from datetime import datetime, timedelta, timezone
from uuid import UUID

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from common.db import get_db
from .detection import LoginEvent, run


bp = Blueprint("events", __name__, url_prefix="/api")

MAX_EVENT_BYTES = 4096

REQUIRED_FIELDS = {
    "event_id",
    "account_id",
    "account_known",
    "timestamp",
    "result",
    "source",
}


def valid_service_token():
    """Validate the supplied service token."""

    authorization = request.headers.get("Authorization", "")
    scheme, separator, token = authorization.partition(" ")

    expected_token = current_app.config.get("SERVICE_TOKEN")

    if (
        scheme.lower() != "bearer"
        or not separator
        or not token
        or not expected_token
    ):
        return False

    return hmac.compare_digest(
        token.encode("utf-8"),
        expected_token.encode("utf-8")
    )


def unique_fields(pairs):
    """Reject duplicate JSON field names."""

    event = {}

    for key, value in pairs:
        if key in event:
            raise ValueError("Duplicate JSON field")
        event[key] = value

    return event


def validate_event(event):
    """Validate the six required login event fields."""

    if not isinstance(event, dict):
        return "Event must be a JSON object"

    if set(event) != REQUIRED_FIELDS:
        return "Missing or unexpected event fields"

    # Validate field types.
    for field in REQUIRED_FIELDS - {"account_known"}:
        if not isinstance(event[field], str):
            return f"Invalid type for {field}"

        if any(
            unicodedata.category(char) in ("Cc", "Cs")
            for char in event[field]
        ):
            return f"Invalid characters in {field}"

    # Validate event ID.
    try:
        event_uuid = UUID(event["event_id"])

        if (
            event_uuid.version != 4
            or str(event_uuid) != event["event_id"]
        ):
            return "Invalid event ID"

    except ValueError:
        return "Invalid event ID"

    # Validate account ID.
    if not 1 <= len(event["account_id"]) <= 64:
        return "Invalid account ID length"

    # Validate account_known.
    if not isinstance(event["account_known"], bool):
        return "account_known must be a boolean"

    # Validate timestamp.
    timestamp_format = (
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
        r"T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
    )

    if not re.fullmatch(
        timestamp_format, event["timestamp"]
    ):
        return "Invalid timestamp format"

    try:
        timestamp = datetime.strptime(
            event["timestamp"],
            "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)

    except ValueError:
        return "Invalid timestamp"

    if timestamp > datetime.now(timezone.utc) + timedelta(minutes=5):
        return "Timestamp is too far in the future"

    # Validate login result.
    if event["result"] not in {
        "success", "failure", "rate_limited"
    }:
        return "Invalid login result"

    # Validate source IP address.
    try:
        ipaddress.ip_address(event["source"])

    except ValueError:
        return "Invalid source IP address"

    return None

def process_detection(event, conn):
    """Run detection for a stored event that still needs processing."""

    event_id = event["event_id"]

    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute(
                """
                SELECT detection_status
                FROM events
                WHERE event_id = ?
                """,
                (event_id,)
            ).fetchone()

            # Do not process missing or already completed events.
            if existing is None or existing["detection_status"] == "done":
                return "skipped"

            run(LoginEvent(**event), conn)

            conn.execute(
                """
                UPDATE events
                SET detection_status = ?
                WHERE event_id = ?
                """,
                ("done", event_id)
            )

        return "done"

    except Exception:
        current_app.logger.exception(
            "Detection failed for event %s",
            event_id
        )

        try:
            with conn:
                conn.execute(
                    """
                    UPDATE events
                    SET detection_status = ?
                    WHERE event_id = ?
                    AND detection_status IN ('pending', 'error')
                    """,
                    ("error", event_id)
                )

        except sqlite3.Error:
            current_app.logger.exception(
                "Unable to update detection status for event %s",
                event_id
            )

        return "error"

def store_event(event):
    """Store a new event or identify a duplicate."""

    try:
        conn = get_db()

        with conn:
            # Prevent concurrent writes during the duplicate check.
            conn.execute("BEGIN IMMEDIATE")

            existing = conn.execute(
                """
                SELECT event_id, account_id, account_known,
                       timestamp, result, source
                FROM events
                WHERE event_id = ?
                """,
                (event["event_id"],)
            ).fetchone()

            if existing is not None:
                identical = all(
                    existing[field] == event[field]
                    for field in REQUIRED_FIELDS
                )

                if identical:
                    return jsonify(
                        status="duplicate",
                        event_id=event["event_id"]
                    ), 200

                return jsonify(
                    error="Conflicting event ID"
                ), 409

            received_at = datetime.now(
                timezone.utc
            ).strftime("%Y-%m-%dT%H:%M:%SZ")

            conn.execute(
                """
                INSERT INTO events (
                    event_id,
                    account_id,
                    account_known,
                    timestamp,
                    result,
                    source,
                    received_at,
                    detection_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["event_id"],
                    event["account_id"],
                    int(event["account_known"]),
                    event["timestamp"],
                    event["result"],
                    event["source"],
                    received_at,
                    "pending"
                )
            )

        process_detection(event, conn)

        return jsonify(
            status="stored",
            event_id=event["event_id"]
        ), 201

    except (sqlite3.Error, RuntimeError):
        current_app.logger.exception(
            "Database error while storing event %s",
            event["event_id"]
        )

        return jsonify(
            error="Database error"
        ), 500

@bp.post("/events")
def receive_event():
    """Authenticate and validate incoming login events."""

    if not valid_service_token():
        return jsonify(error="Unauthorized"), 401

    if request.mimetype != "application/json":
        return jsonify(error="JSON content required"), 400

    # Allow one extra byte to detect an oversized body.
    request.max_content_length = MAX_EVENT_BYTES + 1

    try:
        if (
            request.content_length is not None
            and request.content_length > MAX_EVENT_BYTES
        ):
            raise RequestEntityTooLarge()

        body = request.get_data()

        if len(body) > MAX_EVENT_BYTES:
            raise RequestEntityTooLarge()

        event = json.loads(
            body.decode("utf-8"),
            object_pairs_hook=unique_fields
        )

    except RequestEntityTooLarge:
        return jsonify(error="Event exceeds 4 KB"), 400

    except (ValueError, RecursionError):
        return jsonify(error="Invalid JSON"), 400

    validation_error = validate_event(event)

    if validation_error:
        return jsonify(error=validation_error), 400

    return store_event(event)
