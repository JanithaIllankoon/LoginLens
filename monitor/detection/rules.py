"""Rules R1 to R3, as defined in docs/detection-rules.md.

Each rule is check(event, conn) -> Finding | None. The event must already be
stored. Add a new rule to RULES, then turn it on in config.ENABLED_RULES.
"""

import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

from . import config
from .models import Finding, LoginEvent

Rule = Callable[[LoginEvent, sqlite3.Connection], Finding | None]

# a rate_limited attempt was blocked before the password check, but it still
# shows that someone kept trying
UNSUCCESSFUL = ("failure", "rate_limited")


def window_start(event: LoginEvent) -> str:
    """The event's time minus the window length, in the same text format."""
    end = datetime.fromisoformat(event.timestamp.removesuffix("Z"))
    return (end - timedelta(minutes=config.WINDOW_MINUTES)).isoformat() + "Z"


def events_in_window(
    column: str, event: LoginEvent, conn: sqlite3.Connection
) -> list[LoginEvent]:
    """Events with the same account_id or source as this one, oldest first.

    The window starts just after t - 10 minutes and includes t. If several events
    have the same time as this one, only those that arrived before it count, so
    running detection again gives the same answer.
    """
    if column not in ("account_id", "source"):
        raise ValueError(f"Can't look up events by {column}")
    rows = conn.execute(
        f"""
        SELECT event_id, account_id, account_known, timestamp, result, source
        FROM events
        WHERE {column} = :key
          AND timestamp > :start
          AND timestamp <= :end
          AND (timestamp < :end
               OR rowid <= (SELECT rowid FROM events WHERE event_id = :event_id))
        ORDER BY timestamp, rowid
        """,
        {
            "key": getattr(event, column),
            "start": window_start(event),
            "end": event.timestamp,
            "event_id": event.event_id,
        },
    )
    return [LoginEvent(*row) for row in rows]


def _clock(event: LoginEvent) -> str:
    return event.timestamp[11:16]


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


def check_r1(event: LoginEvent, conn: sqlite3.Connection) -> Finding | None:
    """Repeated failures: many unsuccessful attempts on one account."""
    if event.result not in UNSUCCESSFUL:
        return None
    failures = [e for e in events_in_window("account_id", event, conn)
                if e.result in UNSUCCESSFUL]
    if len(failures) < config.R1_MIN_FAILURES:
        return None

    sources = {e.source for e in failures}
    return Finding(
        rule_id="R1",
        key_type="account",
        key_value=event.account_id,
        window_start=window_start(event),
        window_end=event.timestamp,
        event_ids=tuple(e.event_id for e in failures),
        explanation=(
            f"{len(failures)} failed sign-ins for {event.account_id} between "
            f"{_clock(failures[0])} and {_clock(event)} from "
            f"{_count(len(sources), 'source')}."
        ),
        base_priority="medium",
    )


def check_r2(event: LoginEvent, conn: sqlite3.Connection) -> Finding | None:
    """Failures across accounts: one source failing on many accounts."""
    if event.result not in UNSUCCESSFUL:
        return None
    failures = [e for e in events_in_window("source", event, conn)
                if e.result in UNSUCCESSFUL]
    accounts = {e.account_id for e in failures}
    if len(accounts) < config.R2_MIN_ACCOUNTS:
        return None

    explanation = (
        f"Failed sign-ins on {len(accounts)} accounts from {event.source} "
        f"between {_clock(failures[0])} and {_clock(event)}"
    )
    unknown = {e.account_id for e in failures if not e.account_known}
    if len(unknown) == 1:
        explanation += ", 1 of them an unknown account"
    elif unknown:
        explanation += f", {len(unknown)} of them unknown accounts"
    return Finding(
        rule_id="R2",
        key_type="source",
        key_value=event.source,
        window_start=window_start(event),
        window_end=event.timestamp,
        event_ids=tuple(e.event_id for e in failures),
        explanation=explanation + ".",
        base_priority="medium",
    )


def check_r3(event: LoginEvent, conn: sqlite3.Connection) -> Finding | None:
    """Repeated failures, then a success on the same account."""
    if event.result != "success":
        return None
    failures: list[LoginEvent] = []
    for earlier in events_in_window("account_id", event, conn)[:-1]:
        if earlier.result in UNSUCCESSFUL:
            failures.append(earlier)
        else:
            failures.clear()  # a success in between starts the count again
    if len(failures) < config.R3_MIN_FAILURES:
        return None

    return Finding(
        rule_id="R3",
        key_type="account",
        key_value=event.account_id,
        window_start=window_start(event),
        window_end=event.timestamp,
        event_ids=tuple(e.event_id for e in [*failures, event]),
        explanation=(
            f"{len(failures)} failed sign-ins for {event.account_id}, then a "
            f"successful sign-in at {_clock(event)} from {event.source}."
        ),
        base_priority="high",
    )


RULES: dict[str, Rule] = {"R1": check_r1, "R2": check_r2, "R3": check_r3}
