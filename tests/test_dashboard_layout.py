"""B2 uses only the fictional supervisor examples until admin access is ready."""

import pytest

from common import db


@pytest.mark.parametrize(("path", "title"), [("/", "Alert Queue"), ("/history", "Login History")])
def test_dashboard_navigation(monitor_client, path, title):
    response = monitor_client.get(path)
    assert response.status_code == 200
    assert f"<h1>{title}</h1>" in response.text
    assert f'href="{path}" aria-current="page"' in response.text
    assert response.text.count('aria-current="page"') == 1
    assert "Sample Data Only" in response.text
    assert f'aria-label="About {title}"' in response.text
    assert 'id="dashboard-help"' in response.text
    assert monitor_client.get("/common/dashboard.js").status_code == 200
    assert 'href="#main"' in response.text
    assert 'id="main"' in response.text


def test_preview_does_not_expose_stored_events(monitor_app, monitor_client):
    with monitor_app.app_context():
        conn = db.get_db()
        conn.execute(
            """INSERT INTO events (event_id, account_id, account_known, timestamp, result,
                                   source, received_at)
               VALUES ('test-event', 'private-user', 1, '2026-12-15T09:00:00Z', 'success',
                       '192.0.2.111', '2026-12-15T09:00:01Z')"""
        )
        conn.commit()
    for path in ("/", "/history"):
        body = monitor_client.get(path).text
        assert "private-user" not in body
        assert "192.0.2.111" not in body


def test_queue_filters_include_secondary_accounts(monitor_client):
    body = monitor_client.get("/?status=pending&rule=R2&account=EMP-0074").text
    assert "Alert #1045" in body
    assert "Alert #1044" not in body
    assert 'class="badge priority-medium"' in body
    assert 'class="badge status-pending"' in body
    assert 'href="/history?source=203.0.113.25"' in body


def test_review_status_and_dates(monitor_client):
    body = monitor_client.get("/?status=reviewed&from=2026-12-15&to=2026-12-15").text
    assert "Alert #1043" in body
    assert "Alert #1048" not in body
    assert "No alerts match" in monitor_client.get("/?to=2026-12-14").text


def test_history_filters(monitor_client):
    body = monitor_client.get("/history?source=198.51.100.7&result=success").text
    assert "emp-0042" in body
    assert "emp-0017" not in body
    assert "09:42:18" in body
    assert "09:41:42" not in body
    assert 'class="badge result-success">Success' in body
    limited = monitor_client.get("/history?result=rate_limited").text
    assert 'class="badge result-rate_limited">Rate Limited' in limited
    assert "No attempts match" in monitor_client.get("/history?from=2026-12-16").text


@pytest.mark.parametrize("path", ["/", "/history"])
def test_account_filter_is_escaped(monitor_client, path):
    body = monitor_client.get(path, query_string={"account": '"><script>alert(1)</script>'}).text
    assert "<script>alert(1)" not in body
    assert "&lt;script&gt;" in body
