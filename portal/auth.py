
"""Employee pages: registration, sign-in, sign-out and home.

To build here: P3 (accounts and sessions), P4 (login events), P6 (rate limiting).
"""

import sqlite3
import unicodedata
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    session,
)
from flask_login import (
    UserMixin,
    login_user,
    login_required,
    logout_user,
)

from common.db import get_db
from .extensions import login_manager

bp = Blueprint("auth", __name__)

password_hasher = PasswordHasher()
MIN_PASSWORD_LENGTH = 15
DUMMY_PASSWORD_HASH = password_hasher.hash("unused-dummy-password")

def hash_password(password: str) -> str:
    """Hash an employee password using Argon2id."""
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Check whether a password matches its stored hash."""
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False



def register_employee(account_id: str, password: str) -> bool:
    """Create an employee account with a securely hashed password."""

    account_id = account_id.strip().lower()

    # Validate account ID length.
    if not 1 <= len(account_id) <= 64:
        return False

    # Reject control characters in the account ID.
    if any(unicodedata.category(char) == "Cc" for char in account_id):
        return False

    # Enforce the minimum password length.
    if len(password) < MIN_PASSWORD_LENGTH:
        return False

    # Hash the password and record the creation time.
    password_hash = hash_password(password)
    created_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    db = get_db()

    try:
        db.execute(
            """
            INSERT INTO users (account_id, password_hash, created_at)
            VALUES (?, ?, ?)
            """,
            (account_id, password_hash, created_at),
        )

        db.commit()
        return True

    except sqlite3.IntegrityError:
        db.rollback()
        return False



class User(UserMixin):
    """Represent a registered employee account."""

    def __init__(self, id, account_id):
        self.id = id
        self.account_id = account_id

def authenticate_employee(account_id: str, password: str):
    """Authenticate an employee using their account ID and password."""

    account_id = account_id.strip().lower()

    employee = get_db().execute(
        """
        SELECT id, account_id, password_hash
        FROM users
        WHERE account_id = ?
        """,
        (account_id,),
    ).fetchone()

    # Reduce timing differences for unknown accounts.
    if employee is None:
        verify_password(DUMMY_PASSWORD_HASH, password)
        return None

    # Reject incorrect passwords.
    if not verify_password(employee["password_hash"], password):
        return None

    # Return the authenticated employee.
    return User(employee["id"], employee["account_id"])

@login_manager.user_loader
def load_user(user_id: str):
    """Load an employee account from the portal database."""

    try:
        employee_id = int(user_id)
    except (ValueError, TypeError):
        return None

    user = get_db().execute(
        "SELECT id, account_id FROM users WHERE id = ?",
        (employee_id,),
    ).fetchone()

    if user is None:
        return None

    return User(user["id"], user["account_id"])


@bp.get("/")
@login_required
def home():
    """Display the homepage for authenticated employees."""
    return render_template("portal/home.html")
    
@bp.route("/register", methods=["GET", "POST"])
def register():
    """Display and process the employee registration form."""

    if request.method == "POST":
        account_id = request.form.get("account_id", "")
        password = request.form.get("password", "")

        if register_employee(account_id, password):
            flash("Account created successfully.", "success")
            return redirect(url_for("auth.register"))

        flash(
            "Registration failed. Check your account ID "
            "and ensure your password contains at least "
            f"{MIN_PASSWORD_LENGTH} characters.",
            "danger",
        )

    return render_template(
        "portal/register.html",
        min_password_length=MIN_PASSWORD_LENGTH,
    )

@bp.route("/login", methods=["GET", "POST"])
def login():
    """Display and process the employee sign-in form."""

    if request.method == "POST":
        account_id = request.form.get("account_id", "")
        password = request.form.get("password", "")

        employee = authenticate_employee(account_id, password)

        if employee is not None:
            session.clear()
            login_user(employee, remember=False)

            flash("Signed in successfully.", "success")
            return redirect(url_for("auth.home"))

        flash("Invalid account ID or password.", "danger")

    return render_template("portal/login.html")

@bp.post("/logout")
@login_required
def logout():
    """End the authenticated employee session."""

    session.clear()
    logout_user()

    flash("You have been signed out successfully.", "success")

    return redirect(url_for("auth.login"))