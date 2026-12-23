"""Dashboard accounts, sign-in and the admin role check.

To build here: B1. Every dashboard route needs the admin check, which answers
403 for any other role.
"""

import click
from flask.cli import with_appcontext

from .extensions import login_manager


@login_manager.user_loader
def load_user(user_id: str):
    # B1: load the user from dashboard_users. until then nobody is ever signed in.
    return None


@click.command("create-admin")
@with_appcontext
def create_admin() -> None:
    """Create a dashboard account. This is the only way to make one (FR34)."""
    raise click.ClickException("Not built yet (task B1).")
