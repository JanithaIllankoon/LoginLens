# Architecture

LoginLens is two Flask applications, each with its own SQLite database, connected by an authenticated HTTPS API. Detection runs inside the monitoring app every time a new login event is stored. The offline Isolation Forest experiment imports the same rule code, so both methods are scored against identical rules.

The architecture is modelled in UML in one draw.io file, [diagrams/loginlens-architecture.drawio](diagrams/loginlens-architecture.drawio), with three pages. The PNG renders below are for the proposal, slides and report.

### Architecture diagram

The one-page overview for the proposal: who uses the system, the three subsystems, and what depends on what (dashed arrow = depends on).

![LoginLens architecture diagram](diagrams/architecture-diagram.png)

### Component diagram

The three subsystems, their components, and the interfaces between them (ball = provided, socket = required).

![LoginLens component diagram](diagrams/component-diagram.png)

### Deployment diagram

Where each part runs, and the protocol and port on every communication path.

![LoginLens deployment diagram](diagrams/deployment-diagram.png)

Related documents: [detection rules](detection-rules.md) · [event format](event-format.md) · [deployment and HTTPS demo](deployment.md) · [requirements traceability](traceability.md) · [design decisions](decisions.md)

## Components

| Component | Lives in | Responsibility |
|---|---|---|
| Employee portal | `portal/` | Test employee registration and sign-in, Argon2id hashing, sessions, rate limiting. Writes one login event per attempt to the outbox and sends it. |
| Monitoring API | `monitor/` | `POST /api/events`. Checks the service token (constant-time) and the fields, stores each `event_id` once, then runs detection. |
| Detection engine | `monitor/detection/` | Rules R1 to R5, alert creation and escalation, priority and context flags. Plain Python with no Flask imports, so the evaluation script can import it. |
| Admin dashboard | `monitor/` | Admin sign-in, filterable login history, alert queue, evidence timeline, review decisions. |
| Scenario replay | `scenarios/` | Posts labelled synthetic events to the monitoring API in time order, using the scenario's own timestamps and sources. Used for demos and to fill the system with test data. |
| Offline evaluation | `ml/` | Builds five-minute windows per source, trains Isolation Forest on normal windows, runs the detection engine on the same scenarios, and scores both. |

## Flow of one login attempt

1. An employee signs in on the portal. The portal checks the password with Argon2id. Attempts blocked by the rate limiter are recorded too.
2. The portal writes the login event to its outbox, then sends it to the monitoring API with the service token. A failed send stays `pending` with a retry count, so delivery failures are visible.
3. The API checks the token and the fields, then stores the event once per `event_id` with a `received_at` time. A duplicate returns `200` and changes nothing.
4. For a newly stored event, the detection engine runs every rule keyed on that event's account or source, over the window ending at the event's `timestamp`.
5. If a rule triggers, the engine creates an alert or upgrades the open one (R1 to R3, R2 to R4), stores the explanation, links the supporting events, and sets the priority and context flags.
6. The administrator signs in to the dashboard, opens the alert, reads the reason and the evidence timeline, and saves Reviewed or Dismissed with a note. The reviewer and time are recorded and shown when the alert is opened again.

### Sequence, including failure paths

```mermaid
sequenceDiagram
    autonumber
    actor E as Employee
    participant P as Portal
    participant PDB as portal.db
    participant API as Monitoring API<br/>(via Caddy)
    participant DE as Detection engine
    participant MDB as monitor.db
    participant D as Dashboard
    actor A as Administrator

    E->>P: Sign in (HTTPS)
    P->>P: Rate-limit check, then Argon2id password check
    P->>PDB: Save event to outbox (pending)
    P->>API: POST /api/events + service token (3 s timeout)
    alt Valid token and fields, new event_id
        API->>MDB: Insert event with detection_status = pending, commit
        API->>DE: Run rules for this account and source
        alt Rules run normally
            DE->>MDB: Create or upgrade alert, link evidence, mark event done
        else A rule raises an error
            DE->>MDB: Mark event detection_status = error, log it
        end
        API-->>P: 201 Created (event is stored either way)
        P->>PDB: Mark sent
    else Duplicate event_id
        API-->>P: 200 OK (a stored event still pending is picked up by the rerun)
        P->>PDB: Mark sent
    else Invalid field
        API-->>P: 400 Bad Request
        P->>PDB: Mark rejected, keep last_error
    else Wrong token, monitor down or certificate check fails
        P->>PDB: Stay pending, retry_count + 1, keep last_error
    end
    P-->>E: Sign-in result (never blocked by delivery)

    A->>D: Sign in, open alert queue
    D->>MDB: Read alert, supporting events, history
    A->>D: Save Reviewed or Dismissed + note
    D->>MDB: Insert review (reviewer, time)
```

## Detection

Full definitions, assumptions, likely false alerts and misses for each rule are in [detection-rules.md](detection-rules.md).

| ID | Rule | Key | Window | Triggers when | Base priority |
|---|---|---|---|---|---|
| R1 | Repeated failures | account | 10 min | ≥ 5 failed or rate-limited attempts | Medium |
| R2 | Failures across several accounts | source | 10 min | failures on ≥ 4 distinct accounts | Medium, can be lowered |
| R3 | Repeated failures, then a success | account | 10 min | ≥ 3 failures followed by a success | High |
| R4 | Spray, then an unfamiliar success | source | 10 min | after R2 is met, the source signs in to an account not familiar with it | High, never lowered |
| R5 | Success from many sources | account | 10 min | successful sign-ins from ≥ 3 distinct sources | High |

R1 to R3 are set by the supervisor's brief. R4 and R5 are Group 9's own rules. Windows and thresholds are starting values, tuned on the validation scenarios and frozen before the held-out test set is used.

### Alert lifecycle

- **Escalation, not duplication.** R3 upgrades an open R1 alert for the same account, and R4 upgrades an open R2 alert for the same source. A fail, fail, fail, success sequence produces one alert, not two.
- **One open alert per key.** While an alert for the same chain and key is open, and a new matching event falls within the window of its last supporting event, the event is attached to that alert.
- **Change history.** Every time an alert is created or upgraded, its rule, priority and priority reason are written to `alert_changes`. Upgrading an R2 alert to R4 therefore keeps the original R2 priority decision for the priority evaluation.
- **Status.** `pending` → `reviewed` or `dismissed`. Every alert stays in the queue regardless of priority.

### Detection engine structure

Each rule is a function `check(event, conn) -> Finding | None`, where `conn` is a `sqlite3` connection. Rule thresholds and windows live in one config module (`monitor/detection/config.py`), so tuning never touches rule logic. The monitoring app calls the engine after storing an event. The evaluation script loads each scenario into an in-memory SQLite database with the same schema and replays its events in time order through the same engine.

## Priority and context

### Context-aware priority (R2)

After R2 raises an alert, the engine checks each affected account's earlier successful sign-ins from the same source, before the alert window.

- **Familiar** means at least 2 successful sign-ins from that source, on at least 2 different days, in the 14 days before the window. This is a starting value, fixed before testing.
- Accounts that don't exist in the portal (`account_known` is `false`) are never familiar.
- If **every** affected account is familiar, the alert is shown as **Low** with the reason, for example `All 4 accounts signed in successfully from this source on at least 2 days in the past 14 days.`
- If history is limited or mixed, the priority stays **Medium** and the reason says which accounts were unfamiliar.
- R4 alerts are never lowered.

### Context flags

Flags add evidence to an alert without raising alerts or changing scores: **Outside working hours**, **Dormant account**, **Unknown account** and **New source for account**. Definitions are in [detection-rules.md](detection-rules.md#context-flags).

## Data model

### portal.db

| Table | Columns |
|---|---|
| `users` | `id`, `account_id` (unique), `password_hash`, `created_at` |
| `outbox` | `event_id` (PK), `payload` (JSON), `status` (`pending`, `sent` or `rejected`), `retry_count`, `last_error`, `created_at`, `sent_at` |

### monitor.db

| Table | Columns |
|---|---|
| `events` | `event_id` (PK), `account_id`, `account_known`, `timestamp`, `result`, `source`, `received_at`, `detection_status` (`pending`, `done` or `error`) |
| `alerts` | `alert_id` (PK), `rule_id`, `key_type` (`account` or `source`), `key_value`, `window_start`, `window_end`, `explanation`, `base_priority`, `priority`, `priority_reason`, `context_flags` (JSON), `status`, `created_at`, `updated_at` |
| `alert_events` | `alert_id`, `event_id` (links each alert to its supporting events) |
| `alert_changes` | `change_id` (PK), `alert_id`, `rule_id`, `priority`, `priority_reason`, `changed_at` (one row each time an alert is created or upgraded) |
| `reviews` | `review_id` (PK), `alert_id`, `reviewer_id`, `decision` (`reviewed` or `dismissed`), `note`, `reviewed_at` |
| `dashboard_users` | `id`, `username` (unique), `password_hash`, `role` (`admin` or `employee`), `created_at` |

Indexes on `events (account_id, timestamp)` and `events (source, timestamp)` keep the window queries fast.

## Application security

### Boundaries required by the brief

| Boundary | Control | Test that proves it |
|---|---|---|
| Portal → monitoring API | HTTPS through Caddy, certificate verified with `MONITOR_CA_BUNDLE`, service token compared with `hmac.compare_digest` | The API rejects a missing or wrong token with `401`. |
| Event storage | Unique `event_id` | Sending the same event twice stores one record. |
| Delivery | Outbox with status and retry count | Stopping the monitoring app leaves events `pending` and visible. |
| Dashboard | Flask-Login and a role check on every admin route | A `role = employee` account gets `403` on the dashboard. |
| Logs | Events carry no passwords, hashes, session IDs or tokens | Event payload and log output checked in tests. |

### Risks in our own design

| Risk | Why it applies here | Control | Test that proves it |
|---|---|---|---|
| **Stored XSS through usernames** | For unknown accounts, `account_id` is whatever the attacker typed, and it is shown to the administrator in the queue, explanation and timeline. | Jinja autoescaping stays on. Event-derived text is never passed through `\|safe` or `Markup`. Explanations are stored as plain text. Chart data goes to JavaScript with `\|tojson` and is never inserted with `innerHTML`. The API limits `account_id` to 64 characters with no control characters. | An event with `account_id` set to `<script>alert(1)</script>` shows as plain text in the queue, detail and timeline. |
| **Cross-site request forgery** | Saving a review, signing in, registering and signing out all change state using cookies. | Flask-WTF `CSRFProtect` on both apps (a small addition to the stack). `/api/events` is exempt because it uses the bearer token, not cookies. | A review POST without a CSRF token gets `400` and stores nothing. |
| **Session cookies colliding or leaking** | Both apps run on `localhost`. Browsers do not separate cookies by port, so two cookies named `session` overwrite each other. | `SESSION_COOKIE_NAME` is `portal_session` and `monitor_session`. Cookies are `Secure`, `HttpOnly` and `SameSite=Lax`, and the Flask-Login remember cookie gets the same flags. | Signing in to both apps in one browser keeps both sessions; the cookie flags appear in the response headers. |
| **Spoofed source address** | `source` comes from `X-Forwarded-For`. Binding to `127.0.0.1` keeps other machines out, but any program on the same machine can still call Flask directly, skip TLS and fake the header to slip past R2 and R4. | Flask binds to `127.0.0.1` only. Caddy adds a secret `X-LoginLens-Proxy` header to every request it forwards, and both apps reject any request without it before `ProxyFix(x_for=1)` reads the client address. Caddy ignores client-supplied `X-Forwarded-For` values. See [deployment](deployment.md). | A request straight to `127.0.0.1:5002` without the header gets `403`; a request through Caddy with a forged `X-Forwarded-For` header is stored with the real address. |
| **Malformed or oversized events** | A bad payload could break rules or the dashboard. | Strict field validation (see [event format](event-format.md#validation)), unknown fields rejected, request body limited to 4 KB with `MAX_CONTENT_LENGTH`. | Each invalid field gets `400` and nothing is stored. |
| **Guessing the admin password** | The dashboard sign-in is as exposed as the portal's. | Argon2id hashes and Flask-Limiter on the dashboard sign-in as well. | Too many dashboard sign-in attempts get `429`. |
| **Leaked service token** | Anyone holding the token can post any event. The replay script relies on this on purpose. | Long random token (`secrets.token_urlsafe(32)`) kept in `.env` only, a different value per environment, replaced if exposed. | `.env` is git-ignored; the repository contains no token. |

## Failure handling

| Situation | Behaviour |
|---|---|
| Monitoring app down, wrong token or certificate check fails | The sign-in still completes for the employee. Sending uses a 3-second timeout. The event stays `pending` with `retry_count` and `last_error`. |
| Event rejected with `400` | The outbox marks it `rejected` so it isn't retried forever. It stays visible with the error. |
| Retrying pending events | After each new event is sent, the portal also retries up to 20 of the oldest `pending` events. `flask outbox status` shows pending and rejected counts with the last error; `flask outbox retry` retries all pending events. |
| A rule raises an error | Store first, then detect. The event is committed with `detection_status = pending`, the API still returns `201`, and the event is marked `error` and logged with its `event_id`. |
| The app stops between storing and detecting | The event stays `pending`. If the portal resends it, the duplicate gets `200` and is not detected twice, but it is not lost either: the rerun below picks it up. |
| Rerunning detection | `flask detection rerun` runs detection for every `pending` or `error` event in timestamp order. The monitoring app also runs it automatically each time it starts, so no stored event is permanently skipped. |
| Events arrive late | Rules use the event `timestamp`, and `received_at` shows the delay. A late event is checked against the window ending at its own timestamp. A pattern that depends on events stored before it arrived can be missed. This is an accepted limitation of the prototype and is noted in the report. |

## Configuration

All secrets and addresses come from environment variables (see `.env.example`): `SERVICE_TOKEN`, `PROXY_SECRET`, `PORTAL_SECRET_KEY`, `MONITOR_SECRET_KEY`, `MONITOR_API_URL` and `MONITOR_CA_BUNDLE`. Rule thresholds and windows are in `monitor/detection/config.py`. Ports, Caddy setup and the HTTPS demo are in [deployment.md](deployment.md).

## Offline experiment

The Isolation Forest experiment runs separately on saved synthetic data, not inside the live app.

- **Units.** Events are grouped into five-minute windows per source. Both methods are scored on the same (source, window) units.
- **Mapping rules to windows.** A rule flags a window if any of its supporting events fall inside it. Account-based alerts (R1, R3, R5) flag every source window that contains one of their supporting events.
- **Split.** Complete scenarios are split into training, validation and test sets. Isolation Forest trains on normal windows from the training set. Rule thresholds and the model cutoff are fixed on the validation set. The test set is used once, for the final results.
- **Results.** Precision, recall, false alerts and missed detections are reported for R1 to R3 (the supervisor's evaluation question), for R1 to R5, and for Isolation Forest.

The context-aware priority is evaluated separately: the original and the adjusted priority are compared on the same R2 alerts, counting benign alerts moved down and suspicious alerts wrongly moved down. Each R2 decision is read from `alert_changes` as it was made, so an alert later upgraded to R4 still counts, including an R2 alert wrongly lowered before the spray succeeded.

## Open decisions

- Final windows and thresholds, after the validation runs.
- The familiarity criterion, fixed before testing.
- Working hours for the Outside working hours flag (currently 07:00 to 19:00 Perth time, Monday to Friday).
- Event format additions (`rate_limited`, `account_known`) need agreement from the portal and monitoring API owners.
