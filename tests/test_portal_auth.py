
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
    assert b'href="/login"' in response.data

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


def test_authenticate_valid_employee(portal_app):
    from portal.auth import register_employee, authenticate_employee

    with portal_app.app_context():
        assert register_employee("employee10", "TestPassword123!")

        user = authenticate_employee("employee10", "TestPassword123!")

        assert user is not None
        assert user.account_id == "employee10"


def test_authenticate_wrong_password(portal_app):
    from portal.auth import register_employee, authenticate_employee

    with portal_app.app_context():
        assert register_employee("employee11", "TestPassword123!")

        assert authenticate_employee("employee11", "WrongPassword") is None


def test_authenticate_unknown_employee(portal_app):
    from portal.auth import authenticate_employee

    with portal_app.app_context():
        assert authenticate_employee("unknown_employee", "TestPassword123!") is None


def test_authenticate_case_insensitive_account(portal_app):
    from portal.auth import register_employee, authenticate_employee

    with portal_app.app_context():
        assert register_employee("employee12", "TestPassword123!")

        user = authenticate_employee("EMPLOYEE12", "TestPassword123!")

        assert user is not None
        assert user.account_id == "employee12"


def test_authenticate_empty_password(portal_app):
    from portal.auth import register_employee, authenticate_employee

    with portal_app.app_context():
        assert register_employee("employee13", "TestPassword123!")

        assert authenticate_employee("employee13", "") is None


def test_authenticate_account_with_spaces(portal_app):
    from portal.auth import register_employee, authenticate_employee

    with portal_app.app_context():
        assert register_employee("employee14", "TestPassword123!")

        user = authenticate_employee("  employee14  ", "TestPassword123!")

        assert user is not None
        assert user.account_id == "employee14"

def submit_employee_login(client, account_id, password):
    """Submit the sign-in form with a valid CSRF token."""
    import re

    page = client.get(
        "/login",
        base_url="https://localhost",
    )

    assert page.status_code == 200

    token = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )

    assert token is not None

    return client.post(
        "/login",
        data={
            "account_id": account_id,
            "password": password,
            "csrf_token": token.group(1),
        },
        base_url="https://localhost",
        headers={"Referer": "https://localhost/login"},
        follow_redirects=False,
    )


def test_web_login_success(portal_client, portal_app):
    from portal.auth import register_employee

    with portal_app.app_context():
        assert register_employee("employee20", "TestPassword123!")

    response = submit_employee_login(
        portal_client, "employee20", "TestPassword123!"
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    with portal_client.session_transaction(
        base_url="https://localhost"
    ) as session:
        assert "_user_id" in session


def test_web_login_wrong_password(portal_client, portal_app):
    from portal.auth import register_employee

    with portal_app.app_context():
        assert register_employee("employee21", "TestPassword123!")

    response = submit_employee_login(
        portal_client, "employee21", "WrongPassword"
    )

    assert response.status_code == 200
    assert b"Invalid account ID or password." in response.data

    with portal_client.session_transaction(
        base_url="https://localhost"
    ) as session:
        assert "_user_id" not in session


def test_web_login_unknown_account(portal_client):
    response = submit_employee_login(
        portal_client, "unknown_employee", "TestPassword123!"
    )

    assert response.status_code == 200
    assert b"Invalid account ID or password." in response.data

    with portal_client.session_transaction(
        base_url="https://localhost"
    ) as session:
        assert "_user_id" not in session


def test_web_login_without_csrf(portal_client):
    response = portal_client.post(
        "/login",
        data={
            "account_id": "employee20",
            "password": "TestPassword123!",
        },
        base_url="https://localhost",
        headers={"Referer": "https://localhost/login"},
    )

    assert response.status_code == 400

def test_home_requires_login(portal_client):
    from urllib.parse import urlsplit

    response = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert response.status_code == 302
    assert urlsplit(response.headers["Location"]).path == "/login"

def test_authenticated_home_access(portal_client, portal_app):
    from portal.auth import register_employee

    with portal_app.app_context():
        assert register_employee(
            "employee30", "TestPassword123!"
        )

    login_response = submit_employee_login(
        portal_client, "employee30", "TestPassword123!"
    )

    assert login_response.status_code == 302

    response = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert response.status_code == 200
    assert b"employee30" in response.data

    refreshed_page = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert refreshed_page.status_code == 200

def test_employee_logout(portal_client, portal_app):
    import re
    from urllib.parse import urlsplit

    with portal_app.app_context():
        assert register_employee(
            "employee31", "TestPassword123!"
        )

    login_response = submit_employee_login(
        portal_client, "employee31", "TestPassword123!"
    )

    assert login_response.status_code == 302

    page = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert page.status_code == 200

    token = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        page.get_data(as_text=True),
    )

    assert token is not None

    response = portal_client.post(
        "/logout",
        data={"csrf_token": token.group(1)},
        base_url="https://localhost",
        headers={"Referer": "https://localhost/"},
    )

    assert response.status_code == 302
    assert urlsplit(response.headers["Location"]).path == "/login"

    with portal_client.session_transaction(
        base_url="https://localhost"
    ) as session:
        assert "_user_id" not in session

    protected_page = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert protected_page.status_code == 302

    assert urlsplit(
        protected_page.headers["Location"]
    ).path == "/login"

def test_logout_requires_post_and_csrf(portal_client, portal_app):
    from portal.auth import register_employee

    with portal_app.app_context():
        assert register_employee(
            "employee32", "TestPassword123!"
        )

    response = submit_employee_login(
        portal_client, "employee32", "TestPassword123!"
    )

    assert response.status_code == 302

    response = portal_client.get(
        "/logout",
        base_url="https://localhost",
    )

    assert response.status_code == 405

    response = portal_client.post(
        "/logout",
        base_url="https://localhost",
        headers={"Referer": "https://localhost/"},
    )

    assert response.status_code == 400

    response = portal_client.get(
        "/",
        base_url="https://localhost",
    )

    assert response.status_code == 200