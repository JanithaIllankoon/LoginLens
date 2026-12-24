"""Tests for monitoring API authentication and validation."""

import json
import pytest
import sqlite3

from common.db import get_db
from datetime import datetime, timedelta, timezone
from uuid import uuid4


@pytest.fixture
def valid_event():
    return {
        "event_id": str(uuid4()),
        "account_id": "emp-0042",
        "account_known": True,
        "timestamp": "2026-12-08T03:15:27Z",
        "result": "failure",
        "source": "203.0.113.25",
    }


@pytest.fixture
def auth_headers(monitor_app):
    token = monitor_app.config["SERVICE_TOKEN"]

    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-token"},
        {"Authorization": "Bearer"},
        {"Authorization": "Basic wrong-token"},
    ],
)
def test_invalid_service_token(monitor_client, headers):
    response = monitor_client.post(
        "/api/events",
        json={},
        headers=headers,
        base_url="https://localhost",
    )

    assert response.status_code == 401


def test_valid_service_token(monitor_client, auth_headers):
    response = monitor_client.post(
        "/api/events",
        json={},
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_valid_event(
    monitor_client, auth_headers, valid_event
):
    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

@pytest.mark.parametrize(
    "field,value",
    [
        ("event_id", "invalid-uuid"),
        ("account_id", ""),
        ("account_id", "a" * 65),
        ("account_id", "emp\n0042"),
        ("account_known", "true"),
        ("account_known", 1),
        ("timestamp", "invalid-date"),
        ("timestamp", "2026-02-30T10:00:00Z"),
        ("result", "unknown"),
        ("source", "999.999.999.999"),
    ],
)
def test_invalid_event_fields(
    monitor_client, auth_headers, valid_event,
    field, value
):
    valid_event[field] = value

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_missing_field(
    monitor_client, auth_headers, valid_event
):
    del valid_event["account_id"]

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_unexpected_field(
    monitor_client, auth_headers, valid_event
):
    valid_event["password"] = "fictional-test-value"

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_future_timestamp(
    monitor_client, auth_headers, valid_event
):
    future_time = (
        datetime.now(timezone.utc)
        + timedelta(minutes=10)
    )

    valid_event["timestamp"] = future_time.strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_invalid_json(monitor_client, auth_headers):
    response = monitor_client.post(
        "/api/events",
        data="{invalid json",
        content_type="application/json",
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400


def test_oversized_request(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    body = json.dumps(valid_event).encode("utf-8")
    body = body.ljust(4097, b" ")

    assert len(body) == 4097

    response = monitor_client.post(
        "/api/events",
        data=body,
        content_type="application/json",
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Event exceeds 4 KB"
    assert stored_events(monitor_app) == []

def test_exact_size_limit(
    monitor_client, auth_headers, valid_event
):
    body = json.dumps(valid_event).encode("utf-8")
    body = body.ljust(4096, b" ")

    response = monitor_client.post(
        "/api/events",
        data=body,
        content_type="application/json",
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

def stored_events(monitor_app):
    """Read events from the temporary test database."""

    with monitor_app.app_context():
        rows = get_db().execute(
            "SELECT * FROM events"
        ).fetchall()

        return [dict(row) for row in rows]


def test_event_is_stored(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

    rows = stored_events(monitor_app)

    assert len(rows) == 1

    for field, value in valid_event.items():
        assert rows[0][field] == value

    assert rows[0]["received_at"]
    assert rows[0]["detection_status"] == "pending"


def test_duplicate_event(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    first_response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    original_rows = stored_events(monitor_app)

    second_response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 200
    assert len(original_rows) == 1
    assert stored_events(monitor_app) == original_rows


def test_conflicting_event(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    first_response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    original_rows = stored_events(monitor_app)

    valid_event["result"] = "success"

    second_response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert len(original_rows) == 1
    assert stored_events(monitor_app) == original_rows


def test_invalid_event_is_not_stored(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    valid_event["result"] = "invalid"

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400
    assert stored_events(monitor_app) == []


def test_database_error(
    monitor_client, monitor_app,
    auth_headers, valid_event, monkeypatch
):
    def failing_database():
        raise sqlite3.OperationalError(
            "Simulated database failure"
        )

    monkeypatch.setattr(
        "monitor.events.get_db",
        failing_database
    )

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 500
    assert stored_events(monitor_app) == []

def test_unauthorized_event_is_not_stored(
    monitor_client, monitor_app, valid_event
):
    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers={"Authorization": "Bearer wrong-token"},
        base_url="https://localhost",
    )

    assert response.status_code == 401
    assert stored_events(monitor_app) == []


def test_duplicate_json_field(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    body = json.dumps(valid_event)
    body = body[:-1] + ', "result": "success"}'

    response = monitor_client.post(
        "/api/events",
        data=body,
        content_type="application/json",
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400
    assert stored_events(monitor_app) == []


def test_valid_ipv6_event(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    valid_event["source"] = "2001:db8::1"

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

    rows = stored_events(monitor_app)

    assert len(rows) == 1
    assert rows[0]["source"] == "2001:db8::1"

def test_rate_limited_event(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    valid_event["result"] = "rate_limited"

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

    rows = stored_events(monitor_app)

    assert len(rows) == 1
    assert rows[0]["result"] == "rate_limited"

@pytest.mark.parametrize(
    "event_id, expected_status",
    [
        (
            "123e4567-e89b-42d3-a456-426614174000",
            201,
        ),
        (
            "123e4567-e89b-12d3-a456-426614174000",
            400,
        ),
        (
            "123E4567-E89B-42D3-A456-426614174000",
            400,
        ),
        (
            "123e4567e89b42d3a456426614174000",
            400,
        ),
    ],
    ids=[
        "valid-lowercase-uuid4",
        "invalid-uuid-version",
        "uppercase-uuid4",
        "non-canonical-uuid4",
    ],
)
def test_uuid_validation(
    monitor_client, monitor_app,
    auth_headers, valid_event,
    event_id, expected_status
):
    valid_event["event_id"] = event_id

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == expected_status

    rows = stored_events(monitor_app)

    if expected_status == 201:
        assert len(rows) == 1
        assert rows[0]["event_id"] == event_id
    else:
        assert rows == []

def test_unknown_account_event(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    valid_event["account_known"] = False

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 201

    rows = stored_events(monitor_app)

    assert len(rows) == 1
    assert rows[0]["account_known"] == 0


@pytest.mark.parametrize(
    "minutes, expected_status",
    [
        (4, 201),
        (6, 400),
    ],
    ids=[
        "four-minutes-accepted",
        "six-minutes-rejected",
    ],
)
def test_future_timestamp_boundary(
    monitor_client, monitor_app,
    auth_headers, valid_event,
    minutes, expected_status
):
    future_time = (
        datetime.now(timezone.utc)
        + timedelta(minutes=minutes)
    )

    valid_event["timestamp"] = future_time.strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    response = monitor_client.post(
        "/api/events",
        json=valid_event,
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == expected_status

    rows = stored_events(monitor_app)

    if expected_status == 201:
        assert len(rows) == 1
    else:
        assert rows == []

def test_wrong_content_type(
    monitor_client, monitor_app,
    auth_headers, valid_event
):
    response = monitor_client.post(
        "/api/events",
        data=json.dumps(valid_event),
        content_type="text/plain",
        headers=auth_headers,
        base_url="https://localhost",
    )

    assert response.status_code == 400
    assert stored_events(monitor_app) == []
