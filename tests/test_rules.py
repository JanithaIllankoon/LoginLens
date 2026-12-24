"""Rules R1 to R3, at and around each threshold and window (D7)."""

import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

from monitor.detection import LoginEvent, config, rules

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


def ids(*events):
    return tuple(event.event_id for event in events)


# R1: every value validation may choose (D-20)

@pytest.mark.parametrize("threshold", [5, 8, 10])
def test_r1_triggers_exactly_at_the_threshold(conn, monkeypatch, threshold):
    monkeypatch.setattr(config, "R1_MIN_FAILURES", threshold)
    events = [store(conn, f"09:00:{n:02}") for n in range(threshold)]

    assert rules.check_r1(events[-2], conn) is None  # one below
    assert rules.check_r1(events[-1], conn).event_ids == ids(*events)


def test_r1_finding(conn):
    store(conn, "03:09:59", result="success")
    events = [store(conn, f"03:1{n}:00") for n in range(5)]
    events.append(store(conn, "03:16:00", source="198.51.100.7"))

    finding = rules.check_r1(events[-1], conn)

    assert (finding.rule_id, finding.base_priority) == ("R1", "medium")
    assert (finding.key_type, finding.key_value) == ("account", "emp-0042")
    assert finding.window_start == "2026-12-08T03:06:00Z"
    assert finding.window_end == "2026-12-08T03:16:00Z"
    assert finding.event_ids == ids(*events)  # the success is not evidence
    assert finding.explanation == (
        "6 failed sign-ins for emp-0042 between 03:10 and 03:16 from 2 sources.")


def test_r1_ignores_failures_outside_the_window(conn):
    store(conn, "09:00:00")
    for minute in range(1, 4):
        store(conn, f"09:0{minute}:00")

    assert rules.check_r1(store(conn, "09:10:00"), conn) is None


def test_r1_counts_failures_in_the_same_second(conn):
    events = [store(conn, "09:00:00") for _ in range(5)]

    assert rules.check_r1(events[3], conn) is None
    assert rules.check_r1(events[4], conn).event_ids == ids(*events)


def test_r1_counts_rate_limited_attempts(conn):
    for second in range(4):
        store(conn, f"09:00:0{second}")
    blocked = store(conn, "09:00:04", result="rate_limited")

    assert rules.check_r1(blocked, conn) is not None


def test_r1_is_not_checked_on_a_success(conn):
    for second in range(5):
        store(conn, f"09:00:0{second}")

    assert rules.check_r1(store(conn, "09:00:05", result="success"), conn) is None


def test_r1_triggers_again_on_each_further_failure(conn):
    events = [store(conn, f"09:00:0{second}") for second in range(6)]

    assert len(rules.check_r1(events[4], conn).event_ids) == 5
    assert len(rules.check_r1(events[5], conn).event_ids) == 6


def test_r1_does_not_add_up_different_accounts(conn):
    for number in range(4):
        store(conn, "09:00:00", account=f"emp-000{number}")

    assert rules.check_r1(store(conn, "09:00:01"), conn) is None


def test_r1_across_two_five_minute_buckets(conn):
    """The worked check in the Evaluation Plan, section 3.5."""
    for time in ("09:03:00", "09:04:00"):
        store(conn, time, source="198.51.100.7")
    events = [store(conn, f"09:0{minute}:00") for minute in (5, 6, 7)]

    assert rules.check_r1(events[1], conn) is None
    assert "from 2 sources" in rules.check_r1(events[2], conn).explanation
