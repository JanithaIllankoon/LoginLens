"""Generates the office scenarios for the R2 priority experiment (M1, used in M6).

RBA has no shared office, so these are made up: fictional staff who all sign in
from one address. The families are defined in the Evaluation Plan, section 2.3.
Every scenario stands alone, so each one is replayed into its own empty database.
"""

import random
import uuid
from datetime import datetime, timedelta
from typing import NamedTuple


class Family(NamedTuple):
    name: str
    label: str
    expected_priority: str | None  # None: too few accounts for an R2 alert
    count: int


FAMILIES = (
    Family("familiar-typos", "benign", "low", 40),
    Family("new-starter", "benign", "medium", 40),
    Family("unfamiliar-spray", "suspicious", "medium", 40),
    Family("familiar-spray", "suspicious", "low", 40),
    Family("mixed", "benign", "medium", 20),
    Family("mixed", "suspicious", "medium", 20),
    Family("unknown-accounts", "suspicious", "medium", 40),
    Family("below-threshold", "benign", None, 20),
    Family("below-threshold", "suspicious", None, 20),
)

STAFF = [f"emp-{number:04}" for number in range(1, 13)]
STARTERS = [f"emp-{number:04}" for number in range(101, 109)]
UNKNOWN = ["admin", "administrator", "guest", "root", "support", "test"]

HISTORY_DAYS = 21  # more than the 14 days the familiarity check looks at
FIRST_DAY = datetime(2026, 3, 2)
# times are UTC. 00:00 UTC is 08:00 in Perth, so an office morning is one UTC date
MORNING_SECONDS = 90 * 60


class Attempt(NamedTuple):
    time: datetime
    account: str
    result: str
    source: str
    known: bool = True
    history: bool = False


def _weekday(day: datetime) -> bool:
    return day.weekday() < 5


def build_history(rng: random.Random, day: datetime, office: str,
                  starters: list[str]) -> list[Attempt]:
    """Three ordinary weeks before the episode, all from the office address."""
    attempts = []
    days = [day - timedelta(days=back) for back in range(HISTORY_DAYS, 0, -1)]
    workdays = [each for each in days if _weekday(each)]
    for workday in workdays:
        present = [person for person in STAFF if rng.random() < 0.9]
        # at most one typo a day, so the history can never look like R2
        typo = rng.choice(present) if present and rng.random() < 0.3 else None
        for person in present:
            time = workday + timedelta(seconds=rng.randrange(MORNING_SECONDS))
            if person == typo:
                attempts.append(Attempt(time, person, "failure", office, history=True))
                time += timedelta(seconds=rng.randint(8, 20))
            attempts.append(Attempt(time, person, "success", office, history=True))
    # a new starter has signed in on one day at most, and familiar needs two
    for person in starters:
        if rng.random() < 0.5:
            time = workdays[-1] + timedelta(seconds=rng.randrange(MORNING_SECONDS))
            attempts.append(Attempt(time, person, "success", office, history=True))
    return attempts


def build_typos(rng: random.Random, start: datetime, office: str,
                accounts: list[str]) -> list[Attempt]:
    """Staff who each mistype once or twice, then get in. Never enough for R3."""
    attempts = []
    delays = sorted(rng.randrange(6 * 60) for _ in accounts)
    for account, delay in zip(accounts, delays):
        time = start + timedelta(seconds=delay)
        for _ in range(rng.choice((1, 1, 2))):
            attempts.append(Attempt(time, account, "failure", office))
            time += timedelta(seconds=rng.randint(8, 20))
        attempts.append(Attempt(time, account, "success", office))
    return attempts


def build_spray(rng: random.Random, start: datetime, source: str,
                accounts: list[str]) -> list[Attempt]:
    """One source trying each account once, a few seconds apart."""
    attempts = []
    time = start
    for account in accounts:
        attempts.append(
            Attempt(time, account, "failure", source, known=account not in UNKNOWN))
        time += timedelta(seconds=rng.randint(5, 40))
    return attempts


def build_scenario(family: Family, number: int, seed: int, r2_accounts: int) -> list[dict]:
    """All rows of one scenario: its history, then one episode."""
    scenario_id = f"{family.name}-{family.label}-{number:02}"
    # its own generator, so adding a scenario never changes the others
    rng = random.Random(f"{seed}/{scenario_id}")
    office = f"203.0.113.{rng.randint(1, 254)}"
    outside = f"198.51.100.{rng.randint(1, 254)}"
    day = FIRST_DAY + timedelta(days=HISTORY_DAYS + rng.randrange(180))
    while not _weekday(day):
        day += timedelta(days=1)

    size = r2_accounts + rng.randint(0, 2)
    others: list[str] = []
    if family.name == "new-starter":
        others = rng.sample(STARTERS, 1)
    elif family.name == "mixed":
        others = rng.sample(STARTERS, rng.randint(2, size - 2))
    elif family.name == "unknown-accounts":
        others = rng.sample(UNKNOWN, rng.randint(1, 2))
    elif family.name == "below-threshold":
        size = r2_accounts - 1
    accounts = rng.sample(STAFF, size - len(others)) + others
    rng.shuffle(accounts)
    # the evaluation counts the first R2 decision, so someone unfamiliar has to
    # be among the accounts that set it off, not join afterwards
    while others and not set(others) & set(accounts[:r2_accounts]):
        rng.shuffle(accounts)

    start = day + timedelta(seconds=rng.randrange(MORNING_SECONDS))
    starters = [account for account in others if account in STARTERS]
    attempts = build_history(rng, day, office, starters)
    if family.label == "benign":
        attempts += build_typos(rng, start, office, accounts)
    else:
        source = outside if family.name == "unfamiliar-spray" else office
        attempts += build_spray(rng, start, source, accounts)

    attempts.sort(key=lambda attempt: attempt.time)
    return [
        {
            "scenario_id": scenario_id,
            "split": "test",
            "label": family.label,  # the whole scenario's label, history included
            "family": family.name,
            "group_id": scenario_id,
            "history_only": attempt.history,
            "event_id": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
            "account_id": attempt.account,
            "account_known": attempt.known,
            "timestamp": attempt.time.isoformat() + "Z",
            "result": attempt.result,
            "source": attempt.source,
        }
        for attempt in attempts
    ]
