"""B2 layout preview. Require B1 admin access before connecting B3 and B6 to SQLite."""

from collections import Counter

from flask import Blueprint, render_template, request

from . import dashboard_preview as preview

bp = Blueprint("dashboard", __name__)


def _filters(*fields):
    return {field: request.args.get(field, "").strip() for field in fields}


@bp.get("/")
def home():
    filters = _filters("rule", "account", "from", "to")
    alerts = preview.filtered_alerts(filters)
    counts = Counter(alert.status for alert in alerts)
    status = request.args.get("status", "")
    if status not in ("pending", "reviewed", "dismissed"):
        status = ""
    return render_template(
        "monitor/home.html", page_title="Alert Queue", preview_date=preview.DAY,
        pending_count=preview.PENDING, filters=filters, status=status,
        counts=counts, total=len(alerts),
        alerts=[a for a in alerts if not status or a.status == status],
    )


@bp.get("/history")
def history():
    filters = _filters("account", "source", "result", "from", "to")
    return render_template(
        "monitor/history.html", page_title="Login History", preview_date=preview.DAY,
        pending_count=preview.PENDING, filters=filters,
        events=preview.filtered_events(filters),
    )
