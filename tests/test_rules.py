"""Rules R1 to R3, at and around each threshold and window (D7)."""

import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

from monitor.detection import LoginEvent, rules

SCHEMA = Path(__file__).parent.parent / "monitor" / "schema.sql"


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    yield conn
    conn.close()


def store(conn, time, result="failure", account="emp-0042",
          source="203.0.113.25", known=True):
    """Save one event, as the API does before detection runs."""
    event = LoginEvent(
        event_id=str(uuid4()),
        account_id=account,
        account_known=known,
        timestamp=f"2026-12-08T{time}Z",
        result=result,
        source=source,
    )
    conn.execute(
        "INSERT INTO events (event_id, account_id, account_known, timestamp,"
        " result, source, received_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (event.event_id, account, known, event.timestamp, result, source,
         "2026-12-08T12:00:00Z"),
    )
    return event


def test_window_leaves_out_an_event_exactly_ten_minutes_old(conn):
    store(conn, "09:00:00")
    inside = store(conn, "09:00:01")
    now = store(conn, "09:10:00")

    assert rules.events_in_window("account_id", now, conn) == [inside, now]


def test_window_can_cross_midnight(conn):
    event = store(conn, "00:04:00")
    assert rules.window_start(event) == "2026-12-07T23:54:00Z"


def test_window_never_sees_a_later_event(conn):
    first = store(conn, "09:00:00")
    second = store(conn, "09:00:00")  # same second, arrived later
    store(conn, "09:00:01")

    assert rules.events_in_window("account_id", first, conn) == [first]
    assert rules.events_in_window("account_id", second, conn) == [first, second]


def test_window_keeps_accounts_and_sources_apart(conn):
    store(conn, "09:00:00", account="emp-0001", source="198.51.100.7")
    same_source = store(conn, "09:01:00", account="emp-0001")
    now = store(conn, "09:02:00")

    assert rules.events_in_window("account_id", now, conn) == [now]
    assert rules.events_in_window("source", now, conn) == [same_source, now]


def test_window_lookup_accepts_only_the_two_key_columns(conn):
    with pytest.raises(ValueError):
        rules.events_in_window("result", store(conn, "09:00:00"), conn)
