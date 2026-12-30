"""Runs detection again for events left pending or in error."""

import sqlite3
from pathlib import Path

import click
from flask import current_app
from flask.cli import AppGroup, FlaskGroup

from common.db import get_db
from .events import process_detection


detection_cli = AppGroup(
    "detection",
    help="Detection engine commands."
)


def recover_events():
    """Recover pending and failed events in chronological order."""

    conn = get_db()

    rows = conn.execute(
        """
        SELECT event_id, account_id, account_known,
               timestamp, result, source
        FROM events
        WHERE detection_status IN ('pending', 'error')
        ORDER BY timestamp ASC, rowid ASC
        """
    ).fetchall()

    results = {
        "done": 0,
        "error": 0,
        "skipped": 0,
    }

    for row in rows:
        event = dict(row)

        # Convert the SQLite integer back into a Python boolean.
        event["account_known"] = bool(event["account_known"])

        status = process_detection(event, conn)
        results[status] += 1

    return results

def recover_on_startup(app):
    """Recover outstanding detection work when the monitor starts."""

    # Maintenance commands should not trigger an automatic recovery.
    context = click.get_current_context(silent=True)

    if context is not None:
        root = context.find_root()

        if (
            isinstance(root.command, FlaskGroup)
            and root.invoked_subcommand != "run"
        ):
            return

    # A new installation may not have an initialised database yet.
    database = Path(app.config["DATABASE"])

    if not database.is_file():
        return

    with app.app_context():
        try:
            results = recover_events()

        except (sqlite3.Error, RuntimeError):
            app.logger.exception(
                "Automatic detection recovery failed."
            )
            return

        if any(results.values()):
            app.logger.info(
                "Startup detection recovery: "
                "%s completed, %s failed, %s skipped.",
                results["done"],
                results["error"],
                results["skipped"]
            )


@detection_cli.command("rerun")
def rerun() -> None:
    """Run detection for every pending or error event."""

    try:
        results = recover_events()

    except RuntimeError as error:
        raise click.ClickException(str(error)) from error

    except sqlite3.Error as error:
        current_app.logger.exception(
            "Unable to recover stored events"
        )
        raise click.ClickException(
            "Database error during detection recovery."
        ) from error

    click.echo(
        f"Detection recovery complete: "
        f"{results['done']} completed, "
        f"{results['error']} failed, "
        f"{results['skipped']} skipped."
    )

    if results["error"]:
        raise click.ClickException(
            "Some events could not be recovered."
        )