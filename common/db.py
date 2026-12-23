"""SQLite access for both apps. Each app has its own file and its own schema.sql."""

import sqlite3
from pathlib import Path

import click
from flask import Flask, current_app, g
from flask.cli import with_appcontext


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> sqlite3.Connection:
    """The connection for this request or command. Closed automatically."""
    if "db" not in g:
        if not Path(current_app.config["DATABASE"]).exists():
            raise RuntimeError("The database does not exist yet. Run: flask init-db")
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@click.command("init-db")
@click.option("--reset", is_flag=True, help="Delete the existing database first.")
@with_appcontext
def init_db_command(reset: bool) -> None:
    """Create this app's database from its schema.sql."""
    path = Path(current_app.config["DATABASE"])
    if path.exists():
        if not reset:
            raise click.ClickException(
                f"{path} already exists. Use --reset to delete it and start again."
            )
        click.confirm(f"Delete {path} and everything in it?", abort=True)
        path.unlink()

    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(str(path))
    try:
        with current_app.open_resource("schema.sql") as schema:
            conn.executescript(schema.read().decode("utf-8"))
    finally:
        conn.close()
    click.echo(f"Created {path}")


def init_app(app: Flask) -> None:
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
