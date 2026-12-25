
from common.db import get_db
from portal.auth import (
    hash_password,
    verify_password,
    register_employee,
    load_user,
)


def test_password_uses_argon2id():
    password_hash = hash_password("TestPassword123!")

    assert password_hash.startswith("$argon2id$")
    assert password_hash != "TestPassword123!"


def test_correct_password():
    password_hash = hash_password("TestPassword123!")

    assert verify_password(password_hash, "TestPassword123!")


def test_incorrect_password():
    password_hash = hash_password("TestPassword123!")

    assert not verify_password(password_hash, "WrongPassword")


def test_password_hashes_use_random_salts():
    first_hash = hash_password("TestPassword123!")
    second_hash = hash_password("TestPassword123!")

    assert first_hash != second_hash


def test_invalid_password_hash():
    assert not verify_password("invalid-hash", "TestPassword123!")


def test_employee_registration(portal_app):
    with portal_app.app_context():
        assert register_employee("employee01", "TestPassword123!")

        user = get_db().execute(
            "SELECT * FROM users WHERE account_id = ?",
            ("employee01",),
        ).fetchone()

        assert user is not None
        assert user["account_id"] == "employee01"
        assert user["password_hash"] != "TestPassword123!"
        assert verify_password(
            user["password_hash"], "TestPassword123!"
        )
        assert user["created_at"]


def test_duplicate_account_registration(portal_app):
    with portal_app.app_context():
        assert register_employee("employee01", "TestPassword123!")
        assert not register_employee("employee01", "AnotherPassword123!")

        count = get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 1


def test_account_id_normalisation(portal_app):
    with portal_app.app_context():
        assert register_employee("  Employee01  ", "TestPassword123!")

        user = get_db().execute(
            "SELECT account_id FROM users"
        ).fetchone()

        assert user["account_id"] == "employee01"


def test_invalid_account_id(portal_app):
    with portal_app.app_context():
        assert not register_employee("", "TestPassword123!")
        assert not register_employee("   ", "TestPassword123!")
        assert not register_employee("a" * 65, "TestPassword123!")

        assert get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0] == 0


def test_empty_password(portal_app):
    with portal_app.app_context():
        assert not register_employee("employee01", "")

        assert get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0] == 0


def test_load_registered_user(portal_app):
    with portal_app.app_context():
        assert register_employee("employee01", "TestPassword123!")

        row = get_db().execute(
            "SELECT id FROM users WHERE account_id = ?",
            ("employee01",),
        ).fetchone()

        user = load_user(str(row["id"]))

        assert user is not None
        assert user.account_id == "employee01"
        assert user.is_authenticated


def test_load_invalid_user(portal_app):
    with portal_app.app_context():
        assert load_user("99999") is None
        assert load_user("invalid") is None


def test_short_password_rejected(portal_app):
    with portal_app.app_context():
        assert not register_employee("employee01", "a" * 14)

        count = get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 0


def test_minimum_password_length_accepted(portal_app):
    with portal_app.app_context():
        assert register_employee("employee01", "a" * 15)


def test_control_character_rejected(portal_app):
    with portal_app.app_context():
        assert not register_employee(
            "employee\x00name",
            "TestPassword123!"
        )

        assert not register_employee(
            "employee\nname",
            "TestPassword123!"
        )

        count = get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 0


def test_normalised_duplicate_registration(portal_app):
    with portal_app.app_context():
        assert register_employee(
            "Employee01", "TestPassword123!"
        )

        assert not register_employee(
            "  employee01  ", "AnotherPassword123!"
        )

        count = get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 1


def test_registration_timestamp_format(portal_app):
    from datetime import datetime

    with portal_app.app_context():
        assert register_employee(
            "employee01", "TestPassword123!"
        )

        user = get_db().execute(
            "SELECT created_at FROM users"
        ).fetchone()

        timestamp = user["created_at"]

        assert len(timestamp) == 20
        assert timestamp.endswith("Z")

        datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")


def test_registration_page(portal_client):
    response = portal_client.get(
        "/register",
        base_url="https://localhost",
    )

    assert response.status_code == 200
    assert b"Employee Registration" in response.data
    assert b"csrf_token" in response.data


def test_registration_requires_csrf(portal_client, portal_app):
    response = portal_client.post(
        "/register",
        data={
            "account_id": "employee02",
            "password": "TestPassword123!",
        },
        base_url="https://localhost",
    )

    assert response.status_code == 400

    with portal_app.app_context():
        count = get_db().execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        assert count == 0


def test_web_registration(portal_client, portal_app):
    import re

    page = portal_client.get(
        "/register",
        base_url="https://localhost",
    )

    token = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )

    assert token is not None

    response = portal_client.post(
        "/register",
        data={
            "account_id": "employee02",
            "password": "TestPassword123!",
            "csrf_token": token.group(1),
        },
        base_url="https://localhost",
        headers={"Referer": "https://localhost/register"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Account created successfully" in response.data

    with portal_app.app_context():
        user = get_db().execute(
            "SELECT * FROM users WHERE account_id = ?",
            ("employee02",),
        ).fetchone()

        assert user is not None
        assert verify_password(
            user["password_hash"],
            "TestPassword123!",
        )
