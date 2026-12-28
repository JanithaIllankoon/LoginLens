"""Rules R1 to R3, as defined in docs/detection-rules.md.

    R1  one account keeps failing             password guessing         Medium
    R2  one address fails on many accounts    password spraying         Medium
    R3  failures, then a success              guessing that may work    High

Each rule gets one new event and answers "does this event complete my pattern?".
It returns a Finding if so, or None. The event must already be stored.
A finding means "this looks suspicious", not "this is an attack". The
administrator decides that.

To add a rule, put it in RULES and turn it on in config.ENABLED_RULES.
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
    """Ten minutes before the event. Example: 09:10:00 gives 09:00:00."""
    end = datetime.fromisoformat(event.timestamp.removesuffix("Z"))
    return (end - timedelta(minutes=config.WINDOW_MINUTES)).isoformat() + "Z"


def events_in_window(
    column: str, event: LoginEvent, conn: sqlite3.Connection
) -> list[LoginEvent]:
    """The last 10 minutes for this event's account or address, oldest first.

    column "account_id" is used by R1 and R3, and "source" (the address) by R2.

    Example, for a new event at 09:10:00:
        09:00:00  left out, exactly 10 minutes old
        09:00:01  kept
        09:10:00  kept, this is the new event itself

    Same second: A and B both happen at 09:10:00 and A arrived first. Checking A
    sees only A. Checking B sees A and B. So a rule never sees a later event, and
    running detection again gives the same answer.
    """
    # only these two names can reach the SQL text below, never user input
    if column not in ("account_id", "source"):
        raise ValueError(f"Can't look up events by {column}")
    # rowid is SQLite's own counter, so a smaller rowid means it arrived earlier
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
    """2026-12-08T03:15:27Z gives 03:15, for the explanation sentence."""
    return event.timestamp[11:16]


def _count(number: int, noun: str) -> str:
    """1 gives "1 source", 2 gives "2 sources"."""
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


def check_r1(event: LoginEvent, conn: sqlite3.Connection) -> Finding | None:
    """R1: one account fails 5 or more times in 10 minutes.

    Catches someone guessing the password of one account.

    Example, emp-0042:
        09:00 fail, 09:01 fail, 09:02 fail, 09:03 fail    nothing yet (4)
        09:04 fail                                        R1 fires (5)
        09:05 fail                                        R1 fires again (6)

    A success in between does not reset the count, because those failures still
    happened: fail, fail, fail, success, fail, fail fires R1 on the last one.

    Misses password spraying, where each account fails only once or twice. R2
    is for that.
    """
    # R1 counts failures, so a successful sign-in can never complete it
    if event.result not in UNSUCCESSFUL:
        return None
    # all failures on this account, even if they came from different addresses
    failures = [e for e in events_in_window("account_id", event, conn)
                if e.result in UNSUCCESSFUL]
    # a forgotten password is usually 1 to 3 tries, so stay quiet below 5
    if len(failures) < config.R1_MIN_FAILURES:
        return None

    # "6 failed sign-ins for emp-0042 between 03:10 and 03:16 from 2 sources."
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
    """R2: one address fails on 4 or more different accounts in 10 minutes.

    Catches password spraying: one common password tried on many accounts.

    Example, address 203.0.113.25:
        09:00 emp-0001 fail    nothing yet (1 account)
        09:01 emp-0002 fail    nothing yet (2)
        09:02 emp-0003 fail    nothing yet (3)
        09:03 emp-0004 fail    R2 fires (4)

    It counts accounts, not attempts. emp-0001 failing 10 times is 1 account.

    False alarm: four staff in one office who all mistype at 9 am look the same.
    The R2 priority (D4) will lower the alert to Low if all of them normally sign
    in from that address, but it never hides it.
    """
    if event.result not in UNSUCCESSFUL:
        return None
    failures = [e for e in events_in_window("source", event, conn)
                if e.result in UNSUCCESSFUL]
    # a set keeps each account once, however many times it failed
    accounts = {e.account_id for e in failures}
    if len(accounts) < config.R2_MIN_ACCOUNTS:
        return None

    # "Failed sign-ins on 5 accounts from 203.0.113.25 between 09:01 and 09:07,
    # 2 of them unknown accounts."
    explanation = (
        f"Failed sign-ins on {len(accounts)} accounts from {event.source} "
        f"between {_clock(failures[0])} and {_clock(event)}"
    )
    # usernames that don't exist, like "admin", hint at someone trying a list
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
    """R3: 3 or more failures on an account, then a success, in 10 minutes.

    Catches guessing that may have worked. It is High because the attacker might
    already be inside.

    Fires:       fail, fail, fail, success
    Stays quiet: fail, fail, success, fail, fail, success
                 (two typos twice: each success ends its own run of 2)

    With R1: 3 failures then a success is R3 only. 5 failures then a success is
    R1 on the fifth failure, then R3 on the success.
    """
    # the opposite of R1 and R2: only a successful sign-in can complete R3
    if event.result != "success":
        return None
    # go through the earlier events in order. [:-1] leaves out the success itself
    failures: list[LoginEvent] = []
    for earlier in events_in_window("account_id", event, conn)[:-1]:
        if earlier.result in UNSUCCESSFUL:
            failures.append(earlier)
        else:
            failures.clear()  # an earlier success ends that run, so start again
    if len(failures) < config.R3_MIN_FAILURES:
        return None

    # "4 failed sign-ins for emp-0042, then a successful sign-in at 03:17 from
    # 198.51.100.7." The evidence is the failures plus the success.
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


# the engine looks rules up here by name and runs those in config.ENABLED_RULES
RULES: dict[str, Rule] = {"R1": check_r1, "R2": check_r2, "R3": check_r3}
