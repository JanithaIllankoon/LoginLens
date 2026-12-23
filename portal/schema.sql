-- portal.db, version 1 (docs/architecture.md, Data model).
-- Change it only through a pull request reviewed by both sides (D-23).

CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    account_id    TEXT NOT NULL UNIQUE CHECK (length(account_id) BETWEEN 1 AND 64),
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE outbox (
    event_id    TEXT PRIMARY KEY,
    payload     TEXT NOT NULL,  -- the six event fields as JSON
    status      TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'sent', 'rejected')),
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error  TEXT,
    created_at  TEXT NOT NULL,
    sent_at     TEXT
);

-- the sender reads pending events, oldest first
CREATE INDEX idx_outbox_status_created ON outbox (status, created_at);
