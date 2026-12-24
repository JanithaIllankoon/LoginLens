"""The generated office scenarios are what the Evaluation Plan describes (M1).

The checks here are written separately from the generator and the rules, so they
don't repeat the same mistake.
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from monitor.detection import LoginEvent, config, run
from monitor.events import validate_event
from scenarios import generate_office as office
from scenarios.scenario_files import event_fields, read_scenarios

SCHEMA = Path(__file__).parent.parent / "monitor" / "schema.sql"
CASES = [(family, number, r2) for family in office.FAMILIES
         for number in range(1, family.count + 1) for r2 in (4, 6)]


def when(row):
    return datetime.fromisoformat(row["timestamp"].removesuffix("Z"))


def failed_accounts(rows, end):
    """Accounts that failed in the ten minutes up to and including this row.

    This is R2's question, worked out again without using the rule.
    """
    return {row["account_id"] for row in rows
            if row["result"] != "success" and row["source"] == end["source"]
            and when(end) - timedelta(minutes=10) < when(row) <= when(end)}


def familiar(rows, account, source, before):
    """D-14: two successes, on two dates, in the 14 days before the window.

    Signed in Monday and Thursday: familiar. Three times on Monday: not.
    """
    dates = {when(row).date() for row in rows
             if row["account_id"] == account and row["source"] == source
             and row["account_known"] and row["result"] == "success"
             and before - timedelta(days=14) <= when(row) < before}
    return len(dates) >= 2


@pytest.fixture(scope="module")
def scenarios():
    return {(family, number, r2): office.build_scenario(family, number, 42, r2)
            for family, number, r2 in CASES}


def test_the_planned_number_of_scenarios():
    counts = {}
    for family in office.FAMILIES:
        counts[family.name] = counts.get(family.name, 0) + family.count
    assert counts.pop("below-threshold") == 40  # controls, counted separately
    assert set(counts.values()) == {40} and sum(counts.values()) == 240


def test_every_episode_gets_the_expected_priority(scenarios):
    for (family, _, r2), rows in scenarios.items():
        priorities = []
        for row in rows:
            accounts = failed_accounts(rows, row)
            if row["result"] == "success" or len(accounts) < r2:
                continue
            assert not row["history_only"]
            before = when(row) - timedelta(minutes=10)
            low = all(familiar(rows, account, row["source"], before)
                      for account in accounts)
            priorities.append("low" if low else "medium")
        # the evaluation counts the first decision, so every one must agree
        expected = {family.expected_priority} - {None}
        assert set(priorities) == expected, rows[0]["scenario_id"]


def test_each_account_fails_too_few_times_for_r1_or_r3(scenarios):
    for rows in scenarios.values():
        failures = [row["account_id"] for row in rows
                    if row["result"] == "failure" and not row["history_only"]]
        assert max(failures.count(account) for account in failures) <= 2


def test_history_covers_at_least_fourteen_days(scenarios):
    for rows in scenarios.values():
        first = when(rows[0])
        episode = min(when(row) for row in rows if not row["history_only"])
        assert rows[0]["history_only"] and episode - first >= timedelta(days=14)


def test_rows_are_valid_events_in_time_order_with_unique_ids(scenarios):
    ids = set()
    for (_, _, r2), rows in scenarios.items():
        times = [row["timestamp"] for row in rows]
        assert times == sorted(times)
        if r2 == 4:
            assert all(validate_event(event_fields(row)) is None for row in rows)
            assert ids.isdisjoint(row["event_id"] for row in rows)
            ids.update(row["event_id"] for row in rows)


def test_the_same_seed_gives_the_same_scenario():
    family = office.FAMILIES[0]
    assert (office.build_scenario(family, 1, 42, 4)
            == office.build_scenario(family, 1, 42, 4))
    assert (office.build_scenario(family, 1, 42, 4)
            != office.build_scenario(family, 1, 43, 4))


def test_generate_writes_the_scenarios_and_their_manifest(tmp_path, scenarios):
    manifest = office.generate(tmp_path / "a", 42, 4)

    saved = read_scenarios(tmp_path / "a" / "office-scenarios.csv")
    assert [each["scenario_id"] for each in manifest["scenarios"]] == list(saved)
    assert len(saved) == 280
    assert list(saved.values())[0] == scenarios[office.FAMILIES[0], 1, 4]
    assert office.generate(tmp_path / "b", 42, 4) == manifest  # same hash


@pytest.mark.skipif(not {"R1", "R2", "R3"} <= set(config.ENABLED_RULES),
                    reason="needs rules R1 to R3 (task D2)")
@pytest.mark.parametrize("family", office.FAMILIES, ids=lambda f: f"{f.name}-{f.label}")
@pytest.mark.parametrize("r2", [4, 6])
def test_only_r2_fires_and_only_in_the_episode(monkeypatch, scenarios, family, r2):
    monkeypatch.setattr(config, "R2_MIN_ACCOUNTS", r2)
    for number in range(1, 6):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        fired = set()
        for row in scenarios[family, number, r2]:
            conn.execute(
                "INSERT INTO events (event_id, account_id, account_known, timestamp,"
                " result, source, received_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (*event_fields(row).values(), row["timestamp"]))
            for finding in run(LoginEvent(**event_fields(row)), conn):
                fired.add((finding.rule_id, row["history_only"]))
        conn.close()
        assert fired == ({("R2", False)} if family.expected_priority else set())
