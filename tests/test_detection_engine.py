"""The engine shell. Tests for each rule (D7) go in their own file."""

import subprocess
import sys
from pathlib import Path

from monitor.detection import Finding, LoginEvent, config, engine, run

EVENT = LoginEvent(
    event_id="3f9c2b7e-8d41-4a6f-9b0e-2c5d7a1e4f63",
    account_id="emp-0042",
    account_known=True,
    timestamp="2026-12-08T03:15:27Z",
    result="failure",
    source="203.0.113.25",
)


def test_detection_does_not_import_flask():
    code = "import sys, monitor.detection; sys.exit('flask' in sys.modules)"
    root = Path(__file__).parent.parent
    assert subprocess.run([sys.executable, "-c", code], cwd=root).returncode == 0


def test_run_uses_only_enabled_rules(monkeypatch):
    finding = Finding("R1", "account", "emp-0042", "start", "end",
                      (EVENT.event_id,), "Reason.", "medium")
    monkeypatch.setattr(engine, "RULES", {
        "R1": lambda event, conn: finding,
        "R2": lambda event, conn: None,
        "R3": lambda event, conn: 1 / 0,  # not enabled, so never called
    })
    monkeypatch.setattr(config, "ENABLED_RULES", ("R1", "R2"))

    assert run(EVENT, conn=None) == [finding]


def test_every_enabled_rule_exists():
    assert set(config.ENABLED_RULES) <= set(engine.RULES)
