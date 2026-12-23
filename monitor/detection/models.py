"""What goes into the detection engine and what comes out."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LoginEvent:
    """One stored event, with the six fields from docs/event-format.md."""

    event_id: str
    account_id: str
    account_known: bool
    timestamp: str
    result: str
    source: str


@dataclass(frozen=True)
class Finding:
    """One rule whose condition was met by one event."""

    rule_id: str
    key_type: str  # "account" or "source"
    key_value: str
    window_start: str
    window_end: str
    event_ids: tuple[str, ...]  # exactly the events that met the condition
    explanation: str
    base_priority: str  # "high" or "medium"
