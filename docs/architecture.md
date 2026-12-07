# Architecture

LoginLens is two Flask applications, each with its own SQLite database, connected by an authenticated HTTPS API.

```mermaid
flowchart LR
    E([Employee]) -->|HTTPS| P[Employee portal]
    P --- PDB[(portal.db<br/>users, sessions, outbox)]
    P -->|JSON event + service token| C{{Caddy<br/>HTTPS}}
    C --> API

    subgraph M[Monitoring app]
        API[Monitoring API] --> MDB[(monitor.db<br/>events, alerts, reviews)]
        MDB --> R[Detection rules]
        R --> PR[Context-aware priority]
        PR --> D[Admin dashboard]
    end

    A([Administrator]) -->|HTTPS| D
```

## Flow of one login attempt

1. An employee signs in on the portal. The portal checks the password (Argon2id) and records the attempt.
2. The portal writes a login event to its outbox and sends it to the monitoring API with the service token.
3. The API checks the token and fields, then stores the event once per `event_id`.
4. The detection rules check recent events against their time windows and thresholds. When a rule triggers, an alert is stored with its explanation and supporting events.
5. For the shared-network rule, the priority step checks earlier successful logins from the same source. If every affected account is familiar, the alert shows lower priority with the reason.
6. The administrator opens the alert, reads the evidence timeline and saves Reviewed or Dismissed with a note. The reviewer and time are recorded.

## Detection rules

| Rule | Pattern | Keyed by | Window | Threshold |
|---|---|---|---|---|
| R1 | Repeated failures | Account | TBD | TBD |
| R2 | Failures across several accounts | Source | TBD | TBD |
| R3 | Repeated failures, then a success | Account | TBD | TBD |

Windows and thresholds are fixed on the validation scenarios before any final testing. R3 overlaps R1, so a fail, fail, success sequence must not be counted as two separate alerts.

## Offline experiment

The Isolation Forest experiment runs separately on saved synthetic data, not inside the live app. Events are grouped into five-minute windows per source. Both methods are scored on the same (source, window) units: a rule flags a window if any of its supporting events fall inside it.
