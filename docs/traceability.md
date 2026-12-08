# Requirements traceability

Every requirement from the supervisor's project brief and the first supervision meeting summary, where the design meets it, and the evidence that will prove it. Update **Status** as work progresses: Designed → Built → Tested.

## Employee portal

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| P1 | Registration and sign-in for test employees | `portal/`, `users` table | Test: register, then sign in, with the Flask test client | Portal | Designed |
| P2 | Argon2id password hashing | `users.password_hash` via argon2-cffi | Test: the stored hash starts with `$argon2id$` | Portal | Designed |
| P3 | Session management | Flask-Login, cookie flags in [architecture](architecture.md#application-security) | Test: a protected page redirects when signed out; the cookie has `Secure`, `HttpOnly` and `SameSite` | Portal | Designed |
| P4 | Rate limiting of repeated attempts | Flask-Limiter; blocked attempts become `rate_limited` events | Test: the attempt over the limit returns `429` and an event is still written | Portal | Designed |
| P5 | Record successes and failures with event ID, account, UTC timestamp, result and source | [event-format.md](event-format.md) | Test: every attempt produces an event that matches the format | Portal | Designed |
| P6 | Keep passwords and session secrets out of logs | Event format rule, no secrets in payloads or log lines | Test: event payloads and log output contain no password, hash, session ID or token | Portal | Designed |

## Event transmission and storage

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| A1 | Send events as JSON over HTTPS | Caddy with local CA, certificate checked against `MONITOR_CA_BUNDLE` | [Deployment demos](deployment.md#demonstrating-encryption) 1 and 2 | Monitoring API | Designed |
| A2 | Service token stored in an environment variable | `SERVICE_TOKEN` in `.env` | `.env.example`; `.env` is git-ignored | Monitoring API | Designed |
| A3 | Validate the token and event fields | API checks, constant-time token comparison | Tests: wrong or missing token gives `401`; a bad field gives `400` | Monitoring API | Designed |
| A4 | Save each event once per event ID | `events.event_id` primary key | Test: sending the same event twice gives `201`, then `200`, and one stored row | Monitoring API | Designed |
| A5 | Make delivery failures visible | Portal outbox with status and retry count | Test: monitor stopped → event stays `pending`; deployment demo 4 | Portal + Monitoring API | Designed |
| A6 | A separate SQLite database for each app | `portal.db`, `monitor.db` | Architecture diagram | Monitoring API | Designed |

## Detection and priority

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| D1 | Repeated failures for one account, with a justified window and threshold | R1 in [detection-rules.md](detection-rules.md) | Unit tests: one attempt below the threshold gives no alert; at the threshold gives an alert | Detection | Designed |
| D2 | Failures against multiple accounts from one source | R2 | Unit tests as D1 | Detection | Designed |
| D3 | Repeated failures followed by a success for the same account | R3, escalating R1 | Unit tests as D1, plus 5 failures then a success gives exactly one alert, upgraded from R1 to R3, with all 6 events linked; 3 failures then a success gives one R3 alert and no R1 alert | Detection | Designed |
| D4 | Store an explanation and the supporting events when a rule triggers | `alerts.explanation`, `alert_events` | Test: each alert has an explanation and at least one linked event | Detection | Designed |
| D5 | Show the reason and priority for each applicable alert, using earlier logins to prioritise shared-network alerts | Context-aware priority for R2, `priority_reason` | Priority evaluation (E1) | Detection | Designed |
| D6 | Explain what each rule assumes and how shared sources and typing errors cause false alerts | "Assumes" and "Likely false alert" rows in [detection-rules.md](detection-rules.md) | Report section | Detection | Designed |

## Administrator dashboard

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| B1 | Administrator-only access with role checks | `dashboard_users.role`, check on every admin route | Test: a `role = employee` account gets `403` | Dashboard | Designed |
| B2 | Searchable or filterable login history | Events view | Demo | Dashboard | Designed |
| B3 | Alert queue showing reason, time, priority and status, filterable by rule, status, account and date | Alert list view | Demo; usability test | Dashboard | Designed |
| B4 | Alert detail with supporting events in time order and relevant login history | Evidence timeline from `alert_events`, context flags | Demo; usability test | Dashboard | Designed |
| B5 | Mark Reviewed or Dismissed with a note; record who and when; show it when reopened | `reviews` table | Test: saving a review stores the reviewer and time, and the alert detail shows them | Dashboard | Designed |
| B6 | Usability test: testers find a pending alert, explain it and save a justified decision without coaching; improve one part and repeat | Usability plan | Usability findings in the report | Dashboard | Designed |

## Offline machine learning

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| M1 | Isolation Forest in a Python script, trained on normal synthetic activity | `ml/` evaluation script | Script and saved results | Data and ML | Designed |
| M2 | Features such as failure count, accounts attempted from a source and login frequency, in five-minute windows | [Offline experiment](architecture.md#offline-experiment) | Feature table in the report | Data and ML | Designed |
| M3 | Labelled scenarios split by whole scenario into training, validation and test sets | `scenarios/` | Scenario files and split list | Data and ML | Designed |
| M4 | Score both methods on the same windows: precision, recall, false alerts, missed detections; discuss a disagreement | Same detection engine run inside the evaluation script | Results tables for R1–R3, R1–R5 and Isolation Forest | Data and ML | Designed |

## Evaluation and delivery

| ID | Requirement | Where in the design | Evidence | Owner | Status |
|---|---|---|---|---|---|
| E1 | Compare original and context-aware priority on the same cases; count benign alerts moved down and suspicious alerts wrongly moved down | `base_priority` and `priority` stored side by side; `alert_changes` keeps each R2 decision even after an upgrade to R4 | Priority evaluation table | Detection | Designed |
| E2 | One-run Week 10 demo: login → authenticated event → explained alert → saved review | Whole architecture | Live demo | All | Designed |
| E3 | Source code with setup instructions, scenarios, experiment script and results, report | Repository layout | Final submission | All | Designed |
| E4 | GitHub to track contributions, integration work and issues | Repository | Commit history and issues | All | Designed |
