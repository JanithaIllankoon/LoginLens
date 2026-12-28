"""Fictional examples from the supervisor walkthrough, isolated from live records."""

from datetime import date, datetime, timedelta
from typing import NamedTuple

DAY = date(2026, 12, 15)


class Alert(NamedTuple):
    alert_id: int
    time: str
    rule: str
    source: str
    accounts: tuple[str, ...]
    explanation: str
    priority: str
    status: str = "pending"


class Event(NamedTuple):
    time: str
    account: str
    source: str
    result: str


ALERTS = (
    Alert(1048, "09:42:18", "R3", "198.51.100.7", ("emp-0042",) * 4,
          "3 failures followed by a success", "high"),
    Alert(1047, "09:26:42", "R3", "203.0.113.64", ("emp-0017",) * 6,
          "5 failures followed by a success", "high"),
    Alert(1046, "09:14:07", "R1", "192.0.2.91", ("emp-0086",) * 5,
          "4 failures and 1 blocked attempt", "medium"),
    Alert(1045, "09:07:52", "R2", "203.0.113.25", ("emp-0012", "emp-0031", "emp-0068", "emp-0074"),
          "Failed sign-ins across 4 accounts", "medium"),
    Alert(1044, "08:51:20", "R2", "192.0.2.14", ("emp-0014", "emp-0029", "emp-0036", "emp-0052"),
          "Failed sign-ins across 4 familiar accounts", "low"),
    Alert(1043, "08:28:33", "R1", "198.51.100.8", ("emp-0059",) * 5,
          "5 failed sign-ins in 10 minutes", "medium", "reviewed"),
    Alert(1042, "08:11:05", "R3", "192.0.2.56", ("emp-0027",) * 4,
          "3 failures followed by a success", "high", "dismissed"),
    Alert(1041, "07:54:14", "R1", "203.0.113.12", ("emp-0063",) * 5,
          "5 failed sign-ins in 10 minutes", "medium", "reviewed"),
)
PENDING = sum(alert.status == "pending" for alert in ALERTS)


def _events(alert):
    raised = datetime.strptime(alert.time, "%H:%M:%S")
    for index, account in enumerate(reversed(alert.accounts)):
        time = raised - timedelta(seconds=(0, 36, 83, 162, 209, 261)[index])
        result = "failure"
        if index == 0 and alert.rule == "R3":
            result = "success"
        elif index == 0 and alert.alert_id == 1046:
            result = "rate_limited"
        yield Event(time.strftime("%H:%M:%S"), account, alert.source, result)


EVENTS = tuple(event for alert in ALERTS for event in _events(alert))


def _in_range(filters):
    day = DAY.isoformat()
    return filters["from"] <= day <= (filters["to"] or day)


def filtered_alerts(filters):
    if not _in_range(filters):
        return []
    account = filters["account"].lower()
    return [
        alert for alert in ALERTS
        if (not filters["rule"] or alert.rule == filters["rule"])
        and any(account in name for name in alert.accounts)
    ]


def filtered_events(filters):
    if not _in_range(filters):
        return []
    account = filters["account"].lower()
    return [
        event for event in EVENTS
        if account in event.account and filters["source"] in event.source
        and (not filters["result"] or event.result == filters["result"])
    ]
