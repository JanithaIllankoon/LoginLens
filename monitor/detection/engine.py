"""Runs the enabled rules for one event.

To build here: D3 (saving triggers and alerts) and D4 (the R2 priority).
"""

import sqlite3

from . import config
from .models import Finding, LoginEvent
from .rules import RULES


def run(event: LoginEvent, conn: sqlite3.Connection) -> list[Finding]:
    """Check one stored event. The caller owns the transaction."""
    findings = []
    for rule_id in config.ENABLED_RULES:
        finding = RULES[rule_id](event, conn)
        if finding is not None:
            findings.append(finding)
    return findings
