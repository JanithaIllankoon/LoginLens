"""Automated tests for A5 detection recovery."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from click.testing import CliRunner
from flask.cli import FlaskGroup

import monitor
from common.db import get_db
from monitor import events


def insert_event(
    app,
    timestamp="2026-12-08T09:00:00Z",
    status="pending",
    account_known=True,
):
    """Insert a stored event with a specified detection status."""

    event = {
        "event_id": str(uuid4()),
        "account_id": "emp-0042",
        "account_known": account_known,
        "timestamp": timestamp,
        "result": "failure",
        "source": "203.0.113.25",
    }

    with app.app_context():
        conn = get_db()

        with conn:
            conn.execute(
                """
                INSERT INTO events (
                    event_id,
                    account_id,
                    account_known,
                    timestamp,
                    result,
                    source,
                    received_at,
                    detection_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["event_id"],
                    event["account_id"],
                    int(event["account_known"]),
                    event["timestamp"],
                    event["result"],
                    event["source"],
                    event["timestamp"],
                    status,
                ),
            )

    return event


def event_status(app, event_id):
    """Return the current detection status of a stored event."""

    with app.app_context():
        row = get_db().execute(
            """
            SELECT detection_status
            FROM events
            WHERE event_id = ?
            """,
            (event_id,),
        ).fetchone()

        return row["detection_status"]


def trigger_ids(app):
    """Return the event IDs associated with saved rule triggers."""

    with app.app_context():
        rows = get_db().execute(
            """
            SELECT completing_event_id
            FROM rule_triggers
            ORDER BY trigger_id
            """
        ).fetchall()

        return [row["completing_event_id"] for row in rows]



def test_recovery_order_and_completed_events(
    monitor_app, monkeypatch
):
    """Recover outstanding events in timestamp and arrival order."""

    late = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:05:00Z",
    )

    early = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:00:00Z",
        status="error",
        account_known=False,
    )

    tied = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:00:00Z",
    )

    completed = insert_event(
        monitor_app,
        timestamp="2026-12-08T08:55:00Z",
        status="done",
    )

    processed = []

    def fake_run(event, conn):
        processed.append(
            (event.event_id, event.account_known)
        )
        return []

    monkeypatch.setattr(events, "run", fake_run)

    result = monitor_app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert result.exit_code == 0, result.output
    assert "3 completed" in result.output

    assert processed == [
        (early["event_id"], False),
        (tied["event_id"], True),
        (late["event_id"], True),
    ]

    for event in (early, tied, late, completed):
        assert event_status(
            monitor_app, event["event_id"]
        ) == "done"

    # Running recovery again must not process completed events.
    second_result = monitor_app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert second_result.exit_code == 0
    assert "0 completed" in second_result.output
    assert len(processed) == 3


def test_recovery_failure_rolls_back_and_can_retry(
    monitor_app, monkeypatch, caplog
):
    """Rollback failed detection and continue recovering other events."""

    failing = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:00:00Z",
    )

    succeeding = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:01:00Z",
    )

    should_fail = True

    def fake_run(event, conn):
        conn.execute(
            """
            INSERT INTO rule_triggers (
                rule_id,
                key_type,
                key_value,
                completing_event_id,
                triggered_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "R1",
                "account",
                event.account_id,
                event.event_id,
                event.timestamp,
            ),
        )

        if (
            should_fail
            and event.event_id == failing["event_id"]
        ):
            raise RuntimeError("Simulated detection failure")

        return []

    monkeypatch.setattr(events, "run", fake_run)

    result = monitor_app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert result.exit_code == 1
    assert "1 completed" in result.output
    assert "1 failed" in result.output

    assert event_status(
        monitor_app, failing["event_id"]
    ) == "error"

    assert event_status(
        monitor_app, succeeding["event_id"]
    ) == "done"

    # The failed detection transaction must leave no partial trigger.
    assert trigger_ids(monitor_app) == [
        succeeding["event_id"]
    ]

    assert failing["event_id"] in caplog.text

    # Remove the simulated failure and retry.
    should_fail = False

    retry = monitor_app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert retry.exit_code == 0
    assert "1 completed" in retry.output

    assert event_status(
        monitor_app, failing["event_id"]
    ) == "done"

    assert trigger_ids(monitor_app) == [
        succeeding["event_id"],
        failing["event_id"],
    ]

    # A further recovery must not create duplicate triggers.
    third_result = monitor_app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert third_result.exit_code == 0
    assert len(trigger_ids(monitor_app)) == 2



def test_startup_recovers_outstanding_events(
    monitor_app, monkeypatch
):
    """Recover pending and error events when the app restarts."""

    pending = insert_event(
        monitor_app,
        status="pending",
    )

    failed = insert_event(
        monitor_app,
        timestamp="2026-12-08T09:01:00Z",
        status="error",
    )

    completed = insert_event(
        monitor_app,
        status="done",
    )

    processed = []

    def fake_run(event, conn):
        processed.append(event.event_id)
        return []

    monkeypatch.setattr(events, "run", fake_run)

    restarted_app = monitor.create_app(
        dict(monitor_app.config)
    )

    assert processed == [
        pending["event_id"],
        failed["event_id"],
    ]

    for event in (pending, failed, completed):
        assert event_status(
            restarted_app, event["event_id"]
        ) == "done"

    # Another restart must not rerun completed detection.
    monitor.create_app(dict(monitor_app.config))

    assert len(processed) == 2


def test_startup_without_database(
    monitor_app, tmp_path
):
    """Allow a new installation to initialise its database."""

    database = tmp_path / "new-monitor.db"

    config = dict(monitor_app.config)
    config["DATABASE"] = str(database)

    app = monitor.create_app(config)

    assert not database.exists()

    result = app.test_cli_runner().invoke(
        args=["init-db"]
    )

    assert result.exit_code == 0, result.output
    assert database.exists()


def test_recovery_without_database(
    monitor_app, tmp_path
):
    """Return a helpful error when recovery has no database."""

    database = tmp_path / "missing-monitor.db"

    config = dict(monitor_app.config)
    config["DATABASE"] = str(database)

    app = monitor.create_app(config)

    result = app.test_cli_runner().invoke(
        args=["detection", "rerun"]
    )

    assert result.exit_code == 1
    assert "flask init-db" in result.output
    assert not database.exists()



def test_cli_reports_recovery_results(
    monitor_app, monkeypatch
):
    """Manual recovery must report work done by the command itself."""

    pending = insert_event(monitor_app)
    processed = []

    def fake_run(event, conn):
        processed.append(event.event_id)
        return []

    monkeypatch.setattr(events, "run", fake_run)

    cli = FlaskGroup(
        create_app=lambda: monitor.create_app(
            dict(monitor_app.config)
        ),
        load_dotenv=False,
    )

    result = CliRunner().invoke(
        cli, ["detection", "rerun"]
    )

    assert result.exit_code == 0, result.output
    assert "1 completed" in result.output
    assert processed == [pending["event_id"]]

    assert event_status(
        monitor_app, pending["event_id"]
    ) == "done"


def test_concurrent_detection_processes_event_once(
    monitor_app, monkeypatch
):
    """Two recovery attempts must not detect the same event twice."""

    pending = insert_event(monitor_app)
    processed = []
    barrier = Barrier(2)

    def fake_run(event, conn):
        processed.append(event.event_id)
        return []

    monkeypatch.setattr(events, "run", fake_run)

    def attempt_detection():
        with monitor_app.app_context():
            conn = get_db()

            barrier.wait(timeout=5)

            return events.process_detection(
                pending, conn
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(attempt_detection)
        second = executor.submit(attempt_detection)

        statuses = [
            first.result(timeout=15),
            second.result(timeout=15),
        ]

    assert sorted(statuses) == ["done", "skipped"]

    assert processed == [pending["event_id"]]

    assert event_status(
        monitor_app, pending["event_id"]
    ) == "done"


def test_flask_run_recovers_before_serving(
    monitor_app, monkeypatch
):
    """Recover outstanding events before the Flask server starts."""

    pending = insert_event(monitor_app)
    processed = []
    server_started = []

    def fake_run(event, conn):
        processed.append(event.event_id)
        return []

    def fake_server(host, port, app, **kwargs):
        assert event_status(
            monitor_app, pending["event_id"]
        ) == "done"

        server_started.append(True)

    monkeypatch.setattr(events, "run", fake_run)
    monkeypatch.setattr("werkzeug.serving.run_simple", fake_server)
    monkeypatch.setattr("flask.cli.run_simple", fake_server, raising=False)

    cli = FlaskGroup(
        create_app=lambda: monitor.create_app(
            dict(monitor_app.config)
        ),
        load_dotenv=False,
    )

    result = CliRunner().invoke(
        cli,
        ["run", "--no-reload", "--no-debugger"],
    )

    assert result.exit_code == 0, result.output
    assert server_started == [True]
    assert processed == [pending["event_id"]]


def test_maintenance_command_does_not_recover_events(
    monitor_app, monkeypatch
):
    """Inspecting routes must not modify pending detection work."""

    pending = insert_event(monitor_app)
    processed = []

    def fake_run(event, conn):
        processed.append(event.event_id)
        return []

    monkeypatch.setattr(events, "run", fake_run)

    cli = FlaskGroup(
        create_app=lambda: monitor.create_app(
            dict(monitor_app.config)
        ),
        load_dotenv=False,
    )

    result = CliRunner().invoke(
        cli, ["routes"]
    )

    assert result.exit_code == 0, result.output
    assert processed == []

    assert event_status(
        monitor_app, pending["event_id"]
    ) == "pending"