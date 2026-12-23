"""The event outbox: saving events, and the separate process that sends them.

To build here: P5 (outbox and sender) and P7 (status and retry). The sender runs
on its own, never inside the sign-in request (D-12).
"""

import click
from flask.cli import AppGroup

outbox_cli = AppGroup("outbox", help="Deliver login events to the monitoring app.")


@outbox_cli.command("send")
@click.option("--watch", is_flag=True, help="Keep running and send new events.")
def send(watch: bool) -> None:
    """Send pending events, oldest first."""
    raise click.ClickException("Not built yet (task P5).")


@outbox_cli.command("status")
def status() -> None:
    """Show pending, sent and rejected counts with the last errors."""
    raise click.ClickException("Not built yet (task P7).")


@outbox_cli.command("retry")
def retry() -> None:
    """Try every pending event once."""
    raise click.ClickException("Not built yet (task P7).")
