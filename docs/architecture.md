# Architecture

LoginLens is two Flask applications, each with its own SQLite database, connected by an authenticated HTTPS API. Detection runs inside the monitoring app every time a new login event is stored. The offline Isolation Forest experiment imports the same rule code, so the rules scored offline are the rules that run live.

This is the design. The skeleton of both apps exists, but no component below is finished yet.

The architecture is modelled in UML in one draw.io file, [diagrams/loginlens-architecture.drawio](diagrams/loginlens-architecture.drawio), with three pages. The PNG renders below are for the proposal, slides and report.

### Architecture diagram

For the supervisor discussion, use the [high-level architecture](diagrams/high-level-architecture.png) and [full system flowchart](diagrams/full-system-flowchart.png). They show the separate outbox sender, R1–R3, review workflow and offline evaluation. Both have editable sources in draw.io format ([architecture](diagrams/high-level-architecture.drawio), [flowchart](diagrams/full-system-flowchart.drawio)). The [screen preview](supervisor-preview/README.md) shows how an administrator works through an alert.

The one-page overview for the proposal: who uses the system, the three subsystems, and what depends on what (dashed arrow = depends on). Both apps are Flask with SQLite. The live system ends at the dashboard. The offline evaluation reuses the detection engine but never feeds back into the live app.

![LoginLens architecture diagram](diagrams/architecture-diagram.png)

### Component diagram

The three subsystems, their components, and the interfaces between them (ball = provided, socket = required).

![LoginLens component diagram](diagrams/component-diagram.png)

### Deployment diagram

Where each part runs, and the protocol and port on every communication path.

![LoginLens deployment diagram](diagrams/deployment-diagram.png)

Related documents: [detection rules](detection-rules.md) · [event format](event-format.md) · [deployment and HTTPS demo](deployment.md) · [Evaluation Plan](LoginLens%20Evaluation%20Plan.docx) · [requirements traceability](traceability.md) · [design decisions](decisions.md)

## Scope

**Delivered:** the portal, the monitoring API, rules R1–R3, the R2 context-aware priority, the dashboard and the offline Isolation Forest comparison. **Future work, not built:** R4, R5 and the context flags ([D-22](decisions.md#d-22-r4-r5-and-context-flags-become-future-work)). Their designs and how they would improve LoginLens are in [detection-rules.md](detection-rules.md#future-rules-and-flags-not-in-the-prototype).

## Use cases

![LoginLens use case diagram](diagrams/use-case-diagram.png)

Three people use LoginLens: an **employee** signs in to the portal, an **administrator** reviews alerts in the dashboard, and an **operator** (a team member) checks event delivery and runs the offline evaluation. The **outbox sender** is a background process that delivers each login event to the monitoring app. A dashboard user with the employee role can sign in but is refused on every admin page. The editable source is [use-case-diagram.drawio](diagrams/use-case-diagram.drawio).

## Components

| Component | Lives in | Responsibility |
|---|---|---|
| Employee portal | `portal/` | Test employee registration and sign-in, Argon2id hashing, sessions, rate limiting. Writes one login event per attempt to the outbox. |
| Outbox sender | `portal/` | A separate process (`flask outbox send --watch`) that delivers pending outbox events to the monitoring API in order. The sign-in request never waits for it. |
| Monitoring API | `monitor/` | `POST /api/events`. Checks the service token (constant-time) and the fields, stores each `event_id` once, then runs detection. |
| Detection engine | `monitor/detection/` | Rules R1–R3, alert creation and escalation, R2 priority. Plain Python with no Flask imports, so the evaluation script can import it. Which rules run is set in config, so the R1–R3 baseline can run on its own. |
| Admin dashboard | `monitor/` | Admin sign-in, filterable login history, alert queue, evidence timeline, review decisions. |
| Demo replay | `scenarios/` | Posts development fixtures to the monitoring API in time order, sending only the six event fields. Used for demos and screen work. It is not part of the scored evaluation, and the assessed demo run starts from a real portal sign-in. |
| Offline evaluation | `ml/` | Replays the prepared RBA data through the detection engine in memory, builds five-minute source windows, trains Isolation Forest on normal training windows and scores both methods. Runs the R2 priority experiment on generated office scenarios. Defined in the [Evaluation Plan](LoginLens%20Evaluation%20Plan.docx). |

## Flow of one login attempt

1. An employee signs in on the portal. The portal checks the password with Argon2id. Attempts blocked by the rate limiter are recorded too.
2. The portal writes the login event to its outbox as `pending` and returns the sign-in result straight away. Sign-in never contacts the monitoring app.
3. The outbox sender posts pending events, oldest first, with the service token. A failed send stays `pending` with a retry count and last error, so delivery failures are visible.
4. The API checks the token and the fields, then stores the event once per `event_id` with a `received_at` time. A repeat of the same event returns `200` and changes nothing. The same `event_id` with different contents returns `409`.
5. For a newly stored event, the detection engine runs every enabled rule keyed on that event's account or source, over the window ending at the event's `timestamp`.
6. If a rule triggers, the engine records the trigger, creates an alert or upgrades the open one (R1 to R3), stores the explanation, links the supporting events and sets the priority. All of this commits in one transaction together with marking the event `done`.
7. The administrator signs in to the dashboard, opens the alert, reads the reason and the evidence timeline, and saves Reviewed or Dismissed with a note. The reviewer, time and note are recorded and shown when the alert is opened again.

### Sequence, including failure paths

```mermaid
sequenceDiagram
    autonumber
    actor E as Employee
    participant P as Portal
    participant PDB as portal.db
    participant S as Outbox sender
    participant API as Monitoring API<br/>(via Caddy)
    participant DE as Detection engine
    participant MDB as monitor.db
    participant D as Dashboard
    actor A as Administrator

    E->>P: Sign in (HTTPS)
    P->>P: Rate-limit check, then Argon2id password check
    P->>PDB: Save event to outbox (pending)
    P-->>E: Sign-in result (never waits for delivery)

    S->>PDB: Read oldest pending events
    S->>API: POST /api/events + service token
    alt Valid token and fields, new event_id
        API->>MDB: Insert event with detection_status = pending, commit
        API->>DE: Run enabled rules for this account and source
        alt Rules run normally
            DE->>MDB: One transaction: trigger, alert, evidence links, alert_changes, mark event done
        else A rule raises an error
            DE->>MDB: Roll back detection writes, mark event detection_status = error, log it
        end
        API-->>S: 201 Created (event is stored either way)
        S->>PDB: Mark sent
    else Same event_id, same contents
        API-->>S: 200 OK (a stored event still pending is picked up by the rerun)
        S->>PDB: Mark sent
    else Same event_id, different contents
        API-->>S: 409 Conflict
        S->>PDB: Mark rejected, keep last_error
    else Invalid field
        API-->>S: 400 Bad Request
        S->>PDB: Mark rejected, keep last_error
    else Wrong token, monitor down, slow or certificate check fails
        S->>PDB: Stay pending, retry_count + 1, keep last_error
    end

    A->>D: Sign in, open alert queue
    D->>MDB: Read alert, supporting events, history
    A->>D: Save Reviewed or Dismissed + note
    D->>MDB: Insert review (reviewer, time, note)
```

## Detection

Full definitions, assumptions, likely false alerts and misses for each rule are in [detection-rules.md](detection-rules.md).

| ID | Rule | Key | Window | Triggers when | Base priority |
|---|---|---|---|---|---|
| R1 | Repeated failures | account | 10 min | ≥ 5 unsuccessful attempts | Medium |
| R2 | Failures across several accounts | source | 10 min | unsuccessful attempts on ≥ 4 distinct accounts | Medium, can be lowered |
| R3 | Repeated failures, then a success | account | 10 min | ≥ 3 unsuccessful attempts since the last success, then a success | High |

R1 to R3 are set by the supervisor's brief. Thresholds are defaults, chosen from an agreed grid on validation and frozen before the held-out test set is used ([D-20](decisions.md#d-20-one-frozen-rule-configuration)). R4, R5 and the context flags are future work ([D-22](decisions.md#d-22-r4-r5-and-context-flags-become-future-work)).

### Rule conventions (agreed 14 December 2026)

- **Unsuccessful attempt** means `result` is `failure` or `rate_limited`, in every rule and in the ML features. A `rate_limited` attempt was blocked before the password was checked, so it shows continued attempts, not a wrong password.
- **Window.** For a rule checked at event time *t*, the window holds events with a timestamp after *t* − 10 minutes and up to and including *t*. An event exactly 10 minutes earlier is outside.
- **Ties.** Events with equal timestamps are processed in arrival order (the `events` rowid), so the result is repeatable.
- **R3 sequence.** R3 counts unsuccessful attempts since the last success inside the window. A success in between resets the count.
- **When rules are checked.** R1 and R2 are checked only on an unsuccessful attempt, and R3 only on a success. While an R1 or R2 condition holds, each further qualifying unsuccessful attempt records another raw trigger. A success never creates an R1 or R2 trigger just because earlier failures are still in the lookback ([D-21](decisions.md#d-21-causal-offline-replay)).
- **Thresholds.** 5, 4 and 3 are defaults. Validation may pick from the agreed grid, and the result is the one frozen configuration used live, in tests and in the priority experiment ([D-20](decisions.md#d-20-one-frozen-rule-configuration)).

### Alert lifecycle

- **Escalation, not duplication.** R3 upgrades an open R1 alert for the same account. R3 needs only three unsuccessful attempts, which is below R1's threshold of five, so:
  - three failures then a success raise **one direct R3 alert** with four linked events and no R1 alert;
  - five failures then a success raise **one alert**, created as R1 and upgraded to R3, with all six events linked.
- **One active alert per chain and episode.** An alert is active while it is Pending and while each new matching event falls within 10 minutes of its last supporting event. New matching events in that time join it. After a longer gap the episode has expired, and the next trigger opens a new alert.
- **Closed alerts are never changed.** Once an alert is Reviewed or Dismissed, later events never modify it or its evidence. A new trigger opens a new alert.
- **Exact evidence.** Every alert links exactly the events that met its condition, plus later matching events attached during its episode. Tests assert the exact set of `event_id`s, not just that one link exists.
- **Raw triggers.** Every time a rule's condition is met, a row is written to `rule_triggers` before alerts are merged. The evaluation reads triggers, not dashboard alerts.
- **Change history.** Every time an alert is created or upgraded, its rule, priority and priority reason are written to `alert_changes`.
- **Stale evidence.** The alert detail page records the alert's `updated_at` when it is opened. If the alert changed before the review is saved, the dashboard warns the reviewer and shows the new evidence before saving. Each review row records who saved it, so two reviewers and a later escalation are both visible.
- **Status and priority are separate.** Status is `pending` → `reviewed` or `dismissed`. Priority is High, Medium or Low. Every alert stays in the queue regardless of priority. Default order: pending High, Medium, Low, newest first within each, then closed alerts.

### Detection engine structure

Each rule is a function `check(event, conn) -> Finding | None`, where `conn` is a `sqlite3` connection. Rule thresholds, windows and the set of enabled rules live in one config module (`monitor/detection/config.py`), so tuning never touches rule logic. The monitoring app calls the engine after storing an event.

Detection for one event runs in a single transaction: triggers, alert writes, evidence links, `alert_changes`, `r2_decisions` and `detection_status = done` commit together or not at all. A crash part-way leaves the event `pending` with no partial alert, so rerunning it cannot duplicate links or alerts.

The evaluation script never preloads data. It inserts events one at a time in original order (original timestamp, then CSV index) into an SQLite database with the same schema and runs the same engine after each insert, so no rule sees a later event ([D-21](decisions.md#d-21-causal-offline-replay)). Selection on validation stops at the test boundary; the final run replays from the start of the history weeks with the frozen rules and scores only the test fortnight. Each generated office episode runs in its own store. If 6 million events do not fit in memory, a disk-backed database is used and checked against the in-memory run on fixtures.

## Priority and context

### Context-aware priority (R2)

After R2 raises an alert, the engine checks each affected account's earlier successful sign-ins from the same source, before the alert window starts.

- **Familiar** means a known account with at least 2 successful sign-ins from that source, on at least 2 different UTC dates, in the 14 days immediately before the R2 window start. The history interval includes its first instant and excludes the window start and everything after it. Repeated days separate routine use from one busy session.
  - *Agreed 14 December 2026* ([D-14](decisions.md#d-14-familiarity-criterion)), replacing the Evaluation Plan draft's 3 successes in 30 days. The same value is used in the Evaluation Plan, FR19, OD2 and DP5, the scenario generator and the dashboard explanation.
- Accounts that don't exist in the portal (`account_known` is `false`) are never familiar.
- If **every** affected account is familiar, the alert is shown as **Low** with the reason, for example `All 4 accounts signed in successfully from this source on at least 2 days in the past 14 days.`
- If history is limited or mixed, the priority stays **Medium** and the reason says which accounts were unfamiliar.
- **Reassessment.** If an unfamiliar or unknown account later joins an open Low R2 alert, the priority returns to Medium with a new reason. The original decision is kept in `r2_decisions`.

The same history can lead to a correct downgrade (benign office typos) or a wrong one (an attacker on a familiar network). The priority evaluation reports both.

## Data model

### portal.db

| Table | Columns |
|---|---|
| `users` | `id`, `account_id` (unique), `password_hash`, `created_at` |
| `outbox` | `event_id` (PK), `payload` (JSON), `status` (`pending`, `sent` or `rejected`), `retry_count`, `last_error`, `created_at`, `sent_at` |

### monitor.db

| Table | Columns |
|---|---|
| `events` | `event_id` (PK), `account_id`, `account_known`, `timestamp`, `result`, `source`, `received_at`, `detection_status` (`pending`, `done` or `error`). The rowid gives arrival order for ties. |
| `rule_triggers` | `trigger_id` (PK), `rule_id`, `key_type`, `key_value`, `completing_event_id`, `triggered_at`, `alert_id` (one row every time a rule's condition is met, before alerts are merged) |
| `trigger_events` | `trigger_id`, `event_id` (the exact events that met the condition for that trigger, kept even when the merged alert's evidence grows later) |
| `alerts` | `alert_id` (PK), `rule_id`, `key_type` (`account` or `source`), `key_value`, `window_start`, `window_end`, `explanation`, `base_priority`, `priority`, `priority_reason`, `status`, `created_at`, `updated_at` |
| `alert_events` | `alert_id`, `event_id` (links each alert to its supporting events; unique pair) |
| `alert_changes` | `change_id` (PK), `alert_id`, `rule_id`, `priority`, `priority_reason`, `changed_at` (one row each time an alert is created, upgraded or reassessed) |
| `r2_decisions` | `decision_id` (PK), `alert_id`, `trigger_id`, `is_original` (true for the decision made at creation), `base_priority`, `adjusted_priority`, `priority_reason`, `affected_accounts` (JSON), `evidence_event_ids` (JSON), `history_cutoff` (the R2 window start), `decided_at` |
| `reviews` | `review_id` (PK), `alert_id`, `reviewer_id`, `decision` (`reviewed` or `dismissed`), `note`, `reviewed_at`, `alert_updated_at_seen` |
| `dashboard_users` | `id`, `username` (unique), `password_hash`, `role` (`admin` or `employee`), `created_at` |

Indexes on `events (account_id, timestamp)` and `events (source, timestamp)` keep the window queries fast.

## Application security

### Boundaries required by the brief

| Boundary | Control | Test that proves it |
|---|---|---|
| Portal → monitoring API | HTTPS through Caddy, certificate verified with `MONITOR_CA_BUNDLE`, service token compared with `hmac.compare_digest` | The API rejects a missing or wrong token with `401`; a verified POST is stored with the same `event_id`. |
| Event storage | Unique `event_id`, conflict detected explicitly | Sending the same event twice stores one record; the same ID with changed contents gets `409`. |
| Delivery | Outbox with status and retry count, sent by a separate process | Stopping the monitoring app leaves events `pending` and visible, and sign-in still completes. |
| Dashboard | Flask-Login and a role check on every admin route | A `role = employee` account gets `403` on the dashboard. |
| Logs | Events carry no passwords, hashes, session IDs or tokens | Event payload and log output checked in tests. |

### Risks in our own design

| Risk | Why it applies here | Control | Test that proves it |
|---|---|---|---|
| **Stored XSS through usernames** | For unknown accounts, `account_id` is whatever the attacker typed, and it is shown to the administrator in the queue, explanation and timeline. | Jinja autoescaping stays on. Event-derived text is never passed through `\|safe` or `Markup`. Explanations are stored as plain text. Chart data goes to JavaScript with `\|tojson` and is never inserted with `innerHTML`. The API limits `account_id` to 64 characters with no control characters. | An event with `account_id` set to `<script>alert(1)</script>` shows as plain text in the queue, detail and timeline. |
| **Cross-site request forgery** | Saving a review, signing in, registering and signing out all change state using cookies. | Flask-WTF `CSRFProtect` on both apps (a team addition to the recommended stack). `/api/events` is exempt because it uses the bearer token, not cookies. | A review POST without a CSRF token gets `400` and stores nothing. |
| **Session cookies colliding or leaking** | Both apps run on `localhost`. Browsers do not separate cookies by port, so two cookies named `session` overwrite each other. | `SESSION_COOKIE_NAME` is `portal_session` and `monitor_session`. Cookies are `Secure`, `HttpOnly` and `SameSite=Lax`, and the Flask-Login remember cookie gets the same flags. | Signing in to both apps in one browser keeps both sessions; the cookie flags appear in the response headers. |
| **Spoofed source address** | `source` is the client address. Binding to `127.0.0.1` keeps other machines out, but any program on the same machine can still call Flask directly, skip TLS and fake a forwarding header to slip past R2. | Flask binds to `127.0.0.1` only. Caddy adds a secret `X-LoginLens-Proxy` header to every request it forwards, and both apps reject any request without it before `ProxyFix(x_for=1)` sets `request.remote_addr` from Caddy's `X-Forwarded-For`. Caddy ignores client-supplied `X-Forwarded-For` values. See [deployment](deployment.md). | A request straight to `127.0.0.1:5002` without the header gets `403`; a request through Caddy with a forged `X-Forwarded-For` header is stored with the real address. |
| **Malformed or oversized events** | A bad payload could break rules or the dashboard. | Strict field validation (see [event format](event-format.md#validation)), unknown fields rejected, request body limited to 4 KB with `MAX_CONTENT_LENGTH`. | Each invalid field gets `400` and nothing is stored. |
| **Guessing the admin password** | The dashboard sign-in is as exposed as the portal's. | Argon2id hashes and Flask-Limiter on the dashboard sign-in as well. | Too many dashboard sign-in attempts get `429`. |
| **Leaked service token** | Anyone holding the token can post any event. The demo replay relies on this on purpose. | Long random token (`secrets.token_urlsafe(32)`) kept in `.env` only, a different value per environment, replaced if exposed. | `.env` is git-ignored; the repository contains no token. |

## Failure handling

| Situation | Behaviour |
|---|---|
| Monitoring app down, slow, wrong token or certificate check fails | The sign-in completes for the employee, because it only writes the outbox. The sender keeps the event `pending` with `retry_count` and `last_error` and tries again on its next pass. Each send uses a `requests` timeout of 2 s to connect and 5 s to read. This bounds a stalled send but is not a total-time limit, which is why sending is kept out of the sign-in request. |
| Measurable deadline | NFR9: with the monitor stopped, and with it slowed, and with events outstanding, every measured sign-in response completes within 3 s. The test also records the pending count and checks the events arrive once the monitor is back. |
| Event rejected with `400` or `409` | The outbox marks it `rejected` so it isn't retried forever. It stays visible with the error. |
| Backlog | The sender delivers pending events oldest first. `flask outbox status` shows pending and rejected counts with the last error; `flask outbox retry` retries all pending events once. |
| A rule raises an error | Store first, then detect. The event is committed with `detection_status = pending`, the API still returns `201`, the detection transaction is rolled back, and the event is marked `error` and logged with its `event_id`. |
| The app stops between storing and detecting | The event stays `pending` with no partial alert. If the sender resends it, the duplicate gets `200` and is not detected twice, but it is not lost either: the rerun below picks it up. |
| Rerunning detection | `flask detection rerun` runs detection for every `pending` or `error` event in timestamp order. The monitoring app also runs it automatically each time it starts, so no stored event is permanently skipped. |
| Events arrive late | Rules use the event `timestamp`, and `received_at` shows the delay. A late event is checked against the window ending at its own timestamp. A pattern that depends on events stored before it arrived can be missed. The prototype tests this by delivering the same fixture in order and with a delay and recording any detection that differs. The report limits its recovery claim to what that test shows. |

## Configuration

All secrets and addresses come from environment variables (see `.env.example`): `SERVICE_TOKEN`, `PROXY_SECRET`, `PORTAL_SECRET_KEY`, `MONITOR_SECRET_KEY`, `MONITOR_API_URL` and `MONITOR_CA_BUNDLE`. Rule thresholds, windows and enabled rules are in `monitor/detection/config.py`. Ports, Caddy setup and the HTTPS demo are in [deployment.md](deployment.md).

## Offline experiment

The Isolation Forest experiment runs separately on saved data, not inside the live app. The comparison uses the independent RBA Login Dataset ([datasets](datasets.md), [D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset)). The full method is in the [Evaluation Plan](LoginLens%20Evaluation%20Plan.docx). The points that shape the architecture:

- **Units.** One scored unit is a non-empty (source, UTC five-minute bucket). Buckets include their start and exclude their end, so 09:05 belongs to 09:05–09:10.
- **Labels.** A window is label-positive if at least one event in it is marked Is Attack IP or Is Account Takeover in RBA. Other windows are label-negative. Most positives come from address reputation, not from what each attempt did. The first two weeks are history: used for lookups, never scored. Labels and split are never sent through the API or used as features.
- **Features.** Per window: total attempts, unsuccessful attempts and distinct accounts with unsuccessful attempts.
- **Mapping rules to windows (decision time, agreed 14 December 2026).** A rule trigger flags only the bucket of the event that completed its condition, using that event's source. Each bucket is flagged at most once per method. Earlier evidence buckets are not credited, but all evidence stays on the alert timeline. If the team also reports which buckets contain any evidence, that is named *retrospective evidence coverage* and reported separately.
- **Baseline independence.** The R1–R3 baseline runs with only those rules enabled, inserting the RBA block one event at a time in original order. Results come from `rule_triggers`, not from merged dashboard alerts, so an upgraded R2 never disappears from the baseline.
- **Split.** The RBA block is split by consecutive dates into history, training, validation and test, the team's adaptation for a continuous log, which the supervisor is told about ([D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset)). A decision is scored in the split of the event that completed it. Isolation Forest trains on normal windows from the training weeks. Rule thresholds and the model cutoff are fixed on the validation set. The test set is used once, for the final results.
- **Results.** Precision, recall, false alerts and missed detections for R1–R3 and for Isolation Forest, plus a paired table showing which windows each method flagged.

Ten-minute rolling rule windows and five-minute ML summaries see different context, so the study compares two configured systems on matching outputs. It cannot isolate the algorithms on their own.

The context-aware priority is evaluated separately, on generated office scenarios, because RBA has no shared office: the original and adjusted priority are compared on the same R2 alerts, using the original rows in `r2_decisions`. Each original R2 is counted once, including any later upgraded or reassessed. Whether every original R2 is still retrievable with its evidence and review history is tested separately from whether it appears on the first screen of the queue.

## Open decisions

None block implementation ([D-23](decisions.md#d-23-remaining-technical-decisions-settled)). Final threshold values come out of validation by the agreed method ([D-20](decisions.md#d-20-one-frozen-rule-configuration)). The supervisor is asked to confirm that recording internal team testing is covered before the dashboard sessions.

Settled on 14 December 2026: the familiarity criterion, the rule conventions, decision-time scoring, the event format details, R4, R5 and the context flags as future work, and sending events outside sign-in. Settled on 15 December 2026: `account_known`, schemas, engine and alert formats, versions, CSRF, the archive and milestone targets. See the [decision log](meetings.md#team-decisions).
