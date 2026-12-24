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


RULES: dict[str, Rule] = {}
