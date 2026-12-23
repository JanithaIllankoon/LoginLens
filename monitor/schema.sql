-- monitor.db, version 1 (docs/architecture.md, Data model).
-- Change it only through a pull request reviewed by both sides (D-23).

-- Events with the same timestamp are taken in arrival order, which is the rowid.
-- Don't add WITHOUT ROWID and don't VACUUM: both would lose that order.
CREATE TABLE events (
    event_id         TEXT PRIMARY KEY,
    account_id       TEXT NOT NULL CHECK (length(account_id) BETWEEN 1 AND 64),
    account_known    INTEGER NOT NULL CHECK (account_known IN (0, 1)),
    timestamp        TEXT NOT NULL,
    result           TEXT NOT NULL CHECK (result IN ('success', 'failure', 'rate_limited')),
    source           TEXT NOT NULL,
    received_at      TEXT NOT NULL,
    detection_status TEXT NOT NULL DEFAULT 'pending'
                     CHECK (detection_status IN ('pending', 'done', 'error'))
);
CREATE INDEX idx_events_account_time ON events (account_id, timestamp);
CREATE INDEX idx_events_source_time ON events (source, timestamp);

CREATE TABLE alerts (
    alert_id        INTEGER PRIMARY KEY,
    rule_id         TEXT NOT NULL,
    key_type        TEXT NOT NULL CHECK (key_type IN ('account', 'source')),
    key_value       TEXT NOT NULL,
    window_start    TEXT NOT NULL,
    window_end      TEXT NOT NULL,
    explanation     TEXT NOT NULL,
    base_priority   TEXT NOT NULL CHECK (base_priority IN ('high', 'medium', 'low')),
    priority        TEXT NOT NULL CHECK (priority IN ('high', 'medium', 'low')),
    priority_reason TEXT,
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'reviewed', 'dismissed')),
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

-- every event that supports an alert, including ones that joined later
CREATE TABLE alert_events (
    alert_id INTEGER NOT NULL REFERENCES alerts (alert_id),
    event_id TEXT NOT NULL REFERENCES events (event_id),
    PRIMARY KEY (alert_id, event_id)
);

-- one row each time an alert is created, upgraded or reassessed
CREATE TABLE alert_changes (
    change_id       INTEGER PRIMARY KEY,
    alert_id        INTEGER NOT NULL REFERENCES alerts (alert_id),
    rule_id         TEXT NOT NULL,
    priority        TEXT NOT NULL CHECK (priority IN ('high', 'medium', 'low')),
    priority_reason TEXT,
    changed_at      TEXT NOT NULL
);

-- one row each time a rule's condition is met, before alerts are merged
CREATE TABLE rule_triggers (
    trigger_id          INTEGER PRIMARY KEY,
    rule_id             TEXT NOT NULL,
    key_type            TEXT NOT NULL CHECK (key_type IN ('account', 'source')),
    key_value           TEXT NOT NULL,
    completing_event_id TEXT NOT NULL REFERENCES events (event_id),
    triggered_at        TEXT NOT NULL,
    alert_id            INTEGER REFERENCES alerts (alert_id)
);

-- the exact events that met the condition, never extended afterwards
CREATE TABLE trigger_events (
    trigger_id INTEGER NOT NULL REFERENCES rule_triggers (trigger_id),
    event_id   TEXT NOT NULL REFERENCES events (event_id),
    PRIMARY KEY (trigger_id, event_id)
);

-- every R2 priority decision, so a later change never hides the original (D-15)
CREATE TABLE r2_decisions (
    decision_id        INTEGER PRIMARY KEY,
    alert_id           INTEGER NOT NULL REFERENCES alerts (alert_id),
    trigger_id         INTEGER NOT NULL REFERENCES rule_triggers (trigger_id),
    is_original        INTEGER NOT NULL CHECK (is_original IN (0, 1)),
    base_priority      TEXT NOT NULL CHECK (base_priority IN ('high', 'medium', 'low')),
    adjusted_priority  TEXT NOT NULL CHECK (adjusted_priority IN ('high', 'medium', 'low')),
    priority_reason    TEXT NOT NULL,
    affected_accounts  TEXT NOT NULL,  -- JSON list
    evidence_event_ids TEXT NOT NULL,  -- JSON list
    history_cutoff     TEXT NOT NULL,
    decided_at         TEXT NOT NULL
);

CREATE TABLE dashboard_users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'employee')),
    created_at    TEXT NOT NULL
);

CREATE TABLE reviews (
    review_id             INTEGER PRIMARY KEY,
    alert_id              INTEGER NOT NULL REFERENCES alerts (alert_id),
    reviewer_id           INTEGER NOT NULL REFERENCES dashboard_users (id),
    decision              TEXT NOT NULL CHECK (decision IN ('reviewed', 'dismissed')),
    note                  TEXT NOT NULL,
    reviewed_at           TEXT NOT NULL,
    alert_updated_at_seen TEXT NOT NULL
);
