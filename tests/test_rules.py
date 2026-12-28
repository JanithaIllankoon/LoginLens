"""Rules R1 to R3, at and around each threshold and window (D7).

Each test stores a few logins, then asks one rule about the last one. Example:
store 5 failures, check that R1 is quiet on the 4th and fires on the 5th.
"""

import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

from monitor.detection import LoginEvent, config, rules, run

SCHEMA = Path(__file__).parent.parent / "monitor" / "schema.sql"


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    yield conn
    conn.close()


def store(conn, time, result="failure", account="emp-0042",
          source="203.0.113.25", known=True):
    """Save one login, as the API does before detection runs.

    store(conn, "09:00:00") is a failed login for emp-0042 at 09:00:00.
    """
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


# R1. Tested at 5, 8 and 10, because D8 may choose any of them (D-20)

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


# R2. Tested at 4 and 6 for the same reason

@pytest.mark.parametrize("threshold", [4, 6])
def test_r2_triggers_exactly_at_the_threshold(conn, monkeypatch, threshold):
    monkeypatch.setattr(config, "R2_MIN_ACCOUNTS", threshold)
    events = [store(conn, f"09:00:{n:02}", account=f"emp-{n:04}")
              for n in range(threshold)]

    assert rules.check_r2(events[-2], conn) is None  # one below
    assert rules.check_r2(events[-1], conn).event_ids == ids(*events)


def test_r2_finding(conn):
    store(conn, "09:00:30", account="emp-0009", result="success")
    events = [
        store(conn, "09:01:00", account="emp-0001"),
        store(conn, "09:02:00", account="emp-0002"),
        store(conn, "09:03:00", account="admin", known=False),
        store(conn, "09:04:00", account="root", known=False),
        store(conn, "09:07:00", account="emp-0003"),
    ]

    finding = rules.check_r2(events[-1], conn)

    assert (finding.rule_id, finding.base_priority) == ("R2", "medium")
    assert (finding.key_type, finding.key_value) == ("source", "203.0.113.25")
    assert finding.window_start == "2026-12-08T08:57:00Z"
    assert finding.window_end == "2026-12-08T09:07:00Z"
    assert finding.event_ids == ids(*events)
    assert finding.explanation == (
        "Failed sign-ins on 5 accounts from 203.0.113.25 between 09:01 and 09:07, "
        "2 of them unknown accounts.")


@pytest.mark.parametrize("unknown, ending", [
    (0, "between 09:00 and 09:03."),
    (1, "between 09:00 and 09:03, 1 of them an unknown account."),
])
def test_r2_explanation_with_few_unknown_accounts(conn, unknown, ending):
    for n in range(4):
        event = store(conn, f"09:0{n}:00", account=f"user-{n}", known=n >= unknown)

    assert rules.check_r2(event, conn).explanation.endswith(ending)


def test_r2_counts_accounts_not_attempts(conn):
    for second in range(6):
        event = store(conn, f"09:00:0{second}", account=f"emp-000{second % 3}")

    assert rules.check_r2(event, conn) is None


def test_r2_keeps_every_attempt_as_evidence(conn):
    accounts = ["emp-0001", "emp-0001", "emp-0002", "emp-0003", "emp-0004"]
    events = [store(conn, f"09:00:0{n}", account=account)
              for n, account in enumerate(accounts)]

    assert rules.check_r2(events[-1], conn).event_ids == ids(*events)


def test_r2_ignores_failures_outside_the_window(conn):
    store(conn, "09:00:00", account="emp-0001")
    store(conn, "09:01:00", account="emp-0002")
    store(conn, "09:02:00", account="emp-0003")

    assert rules.check_r2(store(conn, "09:10:00", account="emp-0004"), conn) is None


def test_r2_counts_tied_and_rate_limited_attempts(conn):
    for n in range(3):
        store(conn, "09:00:00", account=f"emp-000{n}")
    blocked = store(conn, "09:00:00", account="emp-0003", result="rate_limited")

    assert rules.check_r2(blocked, conn) is not None


def test_r2_does_not_add_up_different_sources(conn):
    for n in range(4):
        event = store(conn, f"09:00:0{n}", account=f"emp-000{n}",
                      source=f"203.0.113.{n}")

    assert rules.check_r2(event, conn) is None


def test_r2_is_not_checked_on_a_success(conn):
    for n in range(4):
        store(conn, f"09:00:0{n}", account=f"emp-000{n}")
    success = store(conn, "09:00:05", account="emp-0004", result="success")

    assert rules.check_r2(success, conn) is None


# R3. Its limit is always 3

def test_r3_triggers_exactly_at_three_failures(conn):
    store(conn, "09:00:00", account="emp-0001")
    store(conn, "09:00:01", account="emp-0001")
    two = store(conn, "09:00:02", account="emp-0001", result="success")
    events = [store(conn, f"09:00:0{second}") for second in range(3)]
    events.append(store(conn, "09:00:03", result="success"))

    assert rules.check_r3(two, conn) is None
    assert rules.check_r3(events[-1], conn).event_ids == ids(*events)


def test_r3_finding(conn):
    for minute in range(4):
        store(conn, f"03:1{minute}:00")
    success = store(conn, "03:17:00", result="success", source="198.51.100.7")

    finding = rules.check_r3(success, conn)

    assert (finding.rule_id, finding.base_priority) == ("R3", "high")
    assert (finding.key_type, finding.key_value) == ("account", "emp-0042")
    assert finding.window_start == "2026-12-08T03:07:00Z"
    assert finding.window_end == "2026-12-08T03:17:00Z"
    assert finding.explanation == (
        "4 failed sign-ins for emp-0042, then a successful sign-in at 03:17 "
        "from 198.51.100.7.")


def test_r3_starts_again_after_a_success(conn):
    store(conn, "09:00:00")
    store(conn, "09:01:00")
    store(conn, "09:02:00", result="success")
    store(conn, "09:03:00")
    store(conn, "09:04:00")

    assert rules.check_r3(store(conn, "09:05:00", result="success"), conn) is None


def test_r3_uses_only_failures_since_the_last_success(conn):
    store(conn, "09:00:00")
    store(conn, "09:01:00", result="success")
    events = [store(conn, f"09:0{minute}:00") for minute in (2, 3, 4)]
    events.append(store(conn, "09:05:00", result="success"))

    assert rules.check_r3(events[-1], conn).event_ids == ids(*events)


def test_r3_ignores_failures_outside_the_window(conn):
    for minute in range(3):
        store(conn, f"09:0{minute}:00")

    assert rules.check_r3(store(conn, "09:10:00", result="success"), conn) is None


def test_r3_uses_arrival_order_for_ties(conn):
    events = [store(conn, "09:00:00") for _ in range(3)]
    success = store(conn, "09:00:00", result="success")
    store(conn, "09:00:00")  # arrived after the success

    assert rules.check_r3(success, conn).event_ids == ids(*events, success)


def test_r3_counts_rate_limited_attempts(conn):
    for second in range(3):
        store(conn, f"09:00:0{second}", result="rate_limited")

    assert rules.check_r3(store(conn, "09:00:03", result="success"), conn)


def test_r3_ignores_other_accounts(conn):
    for second in range(3):
        store(conn, f"09:00:0{second}", account="emp-0001")

    assert rules.check_r3(store(conn, "09:00:03", result="success"), conn) is None


# all rules together, through the engine

def triggered(conn, results):
    """Which rules each login sets off, one second apart.

    ["failure", "failure", "failure", "success"] gives [[], [], [], ["R3"]].
    """
    fired = []
    for second, result in enumerate(results):
        event = store(conn, f"09:00:{second:02}", result=result)
        fired.append([finding.rule_id for finding in run(event, conn)])
    return fired


def test_three_failures_then_a_success_is_r3_only(conn):
    assert triggered(conn, ["failure"] * 3 + ["success"]) == [[], [], [], ["R3"]]


@pytest.mark.parametrize("r1", [5, 8, 10])
def test_r1_failures_then_a_success_is_r1_then_r3(conn, monkeypatch, r1):
    monkeypatch.setattr(config, "R1_MIN_FAILURES", r1)

    fired = triggered(conn, ["failure"] * r1 + ["success"])

    assert fired == [[]] * (r1 - 1) + [["R1"], ["R3"]]


def test_one_failure_can_set_off_r1_and_r2(conn):
    for _ in range(4):
        store(conn, "09:00:00")
    for n in range(3):
        store(conn, "09:00:01", account=f"emp-000{n}")
    event = store(conn, "09:00:02")

    assert [finding.rule_id for finding in run(event, conn)] == ["R1", "R2"]


def test_two_mistakes_then_a_success_is_normal(conn):
    assert triggered(conn, ["failure", "failure", "success"]) == [[], [], []]
