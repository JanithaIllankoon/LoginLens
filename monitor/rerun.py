"""Runs detection again for events left pending or in error.

To build here: A5. The app also has to run this when it starts.
"""

import click
from flask.cli import AppGroup

detection_cli = AppGroup("detection", help="Detection engine commands.")


@detection_cli.command("rerun")
def rerun() -> None:
    """Run detection for every pending or error event, in timestamp order."""
    raise click.ClickException("Not built yet (task A5).")
