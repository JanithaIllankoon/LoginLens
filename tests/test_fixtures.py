"""The handmade fixtures are valid, and each one sets off the rules it should."""

import json
import sqlite3
from pathlib import Path

import pytest

from monitor.detection import LoginEvent, config, run
from monitor.events import validate_event
from scenarios.scenario_files import (event_fields, read_scenarios,
                                      write_scenarios)

ROOT = Path(__file__).parent.parent
FOLDER = ROOT / "scenarios" / "fixtures"
SCENARIOS = read_scenarios(FOLDER / "fixtures.csv")
MANIFEST = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))["scenarios"]


def test_manifest_lists_every_fixture():
    assert list(MANIFEST) == list(SCENARIOS)


def test_event_ids_are_unique():
    ids = [row["event_id"] for rows in SCENARIOS.values() for row in rows]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("name", SCENARIOS)
def test_fixture_would_be_accepted_by_the_api(name):
    for row in SCENARIOS[name]:
        assert validate_event(event_fields(row)) is None


@pytest.mark.parametrize("name", SCENARIOS)
def test_fixture_is_one_story_in_time_order(name):
    rows = SCENARIOS[name]
    assert [row["timestamp"] for row in rows] == sorted(row["timestamp"] for row in rows)
    for column in ("split", "label", "family", "group_id"):
        assert len({row[column] for row in rows}) == 1


@pytest.mark.skipif(not {"R1", "R2", "R3"} <= set(config.ENABLED_RULES),
                    reason="needs rules R1 to R3 (task D2)")
@pytest.mark.parametrize("name", SCENARIOS)
def test_fixture_sets_off_the_expected_rules(name, monkeypatch):
    # the manifest is for the default thresholds, whatever D8 freezes later
    monkeypatch.setattr(config, "R1_MIN_FAILURES", 5)
    monkeypatch.setattr(config, "R2_MIN_ACCOUNTS", 4)
    monkeypatch.setattr(config, "R3_MIN_FAILURES", 3)
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "monitor" / "schema.sql").read_text(encoding="utf-8"))
    fired = []
    for row in SCENARIOS[name]:
        event = LoginEvent(**event_fields(row))
        conn.execute(
            "INSERT INTO events (event_id, account_id, account_known, timestamp,"
            " result, source, received_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (*event_fields(row).values(), row["timestamp"]))
        fired += [finding.rule_id for finding in run(event, conn)]
    conn.close()

    assert fired == MANIFEST[name]["expected_rules"]


def test_labels_are_never_part_of_the_event():
    [row, *_] = SCENARIOS["demo-r3"]
    assert set(event_fields(row)) == {
        "event_id", "account_id", "account_known", "timestamp", "result", "source"}


def test_writing_and_reading_gives_the_same_rows(tmp_path):
    rows = [row for scenario in SCENARIOS.values() for row in scenario]
    write_scenarios(tmp_path / "copy.csv", rows)
    assert read_scenarios(tmp_path / "copy.csv") == SCENARIOS
    assert ((tmp_path / "copy.csv").read_bytes().splitlines()
            == (FOLDER / "fixtures.csv").read_bytes().splitlines())


def test_wrong_columns_are_refused(tmp_path):
    (tmp_path / "bad.csv").write_text("event_id,result\n1,failure\n", encoding="utf-8")
    with pytest.raises(ValueError, match="agreed columns"):
        read_scenarios(tmp_path / "bad.csv")
