# Requirements traceability

Every requirement from the supervisor's project brief and the first supervision meeting summary, where the design meets it, and the evidence that will prove it. Team-added Must requirements are listed at the end so they have evidence too.

- **IDs.** Trace rows use an `S-` prefix (supervisor) or `G-` prefix (Group 9). Implementation tasks in the Implementation Plan keep their own IDs (P1, A2, M1 …), so trace `S-M1` (the model) and task `M1` (the generator) are never confused. The Requirements Specification's Trace column uses these IDs.
- **Status.** Designed → Built → Tested. Each row is updated as implementation and supporting evidence become available. Tested requirements may still require end-to-end integration or deployment demonstrations.
- **Evidence link.** Filled in with a link to the test, screenshot, file or result once it exists. Empty means no evidence yet.
- **Owner.** The part of the system the evidence belongs to. Its developer is in [team-roles.md](team-roles.md#development-roles): Portal is the Portal and Accounts backend developer, Monitoring API the API, Security and DevOps backend developer, Detection the Detection Engine developer, Dashboard the Frontend Developer (with Portal and Accounts for sign-in and roles), and Data and ML the ML Engineer. Names are added once the team confirms them.

## Employee portal

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-P1 | Registration and sign-in for test employees | `portal/`, `users` table | Test: register, sign in and sign out with the Flask test client; registration refuses a duplicate, empty or over-64-character account ID (FR32) | Portal | Tested | [Portal authentication tests](../tests/test_portal_auth.py): `test_web_registration`, `test_web_login_success`, `test_employee_logout`, `test_duplicate_account_registration`, `test_invalid_account_id` |
| S-P2 | Argon2id password hashing | `users.password_hash` via argon2-cffi | Test: the stored hash starts with `$argon2id$` | Portal | Tested | [Password hashing tests](../tests/test_portal_auth.py): `test_password_uses_argon2id`, `test_correct_password`, `test_incorrect_password`, `test_employee_registration` |
| S-P3 | Session management | Flask-Login, cookie flags in [architecture](architecture.md#application-security) | Test: a protected page redirects when signed out; the cookie has `Secure`, `HttpOnly` and `SameSite` | Portal | Tested | [Session tests](../tests/test_portal_auth.py): `test_home_requires_login`, `test_authenticated_home_access`, `test_employee_logout`; [Cookie security tests](../tests/test_app_setup.py) |
| S-P4 | Rate limiting of repeated attempts | Flask-Limiter; blocked attempts become `rate_limited` events | Test: the attempt over the limit returns `429` and an event is still written | Portal | Designed | |
| S-P5 | Record successes and failures with event ID, account, UTC timestamp, result and source | [event-format.md](event-format.md) | Test: a success, a failure and a blocked attempt each produce one event with exactly the six fields | Portal | Designed | |
| S-P6 | Keep passwords and session secrets out of logs | Event format rule, no secrets in payloads or log lines | Test: event payloads and log output contain no password, hash, session ID or token | Portal | Designed | |

## Event transmission and storage

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-A1 | Send events as JSON over HTTPS | Caddy with local CA, certificate checked against `MONITOR_CA_BUNDLE` | [Deployment demos](deployment.md#demonstrating-encryption) 1 to 4: handshake, verified POST, matching stored ID, encrypted capture | Monitoring API | Designed | |
| S-A2 | Service token stored in an environment variable | `SERVICE_TOKEN` in `.env` | `.env.example`; `.env` is git-ignored | Monitoring API | Designed | |
| S-A3 | Validate the token and event fields | API checks, constant-time token comparison | Tests and deployment demos 7 and 8: wrong or missing token gives `401`; a bad field gives `400`; nothing stored | Monitoring API | Tested | [Implementation](../monitor/events.py); [Automated API tests](../tests/test_monitor_events.py). Local authentication and validation tests passed. A3 tests also confirm that rejected events do not reach detection; deployment demos pending. |
| S-A4 | Save each event once per event ID | `events.event_id` primary key, explicit duplicate check | Test: the same event twice gives `201`, then `200`, and one stored row; the same ID with changed contents gives `409` | Monitoring API | Tested | [Implementation](../monitor/events.py); [Automated API tests](../tests/test_monitor_events.py). Local storage and duplicate tests passed. A3 tests confirm that duplicate and conflicting events do not rerun detection. |
| S-A5 | Make delivery failures visible | Portal outbox with status and retry count, separate sender, `flask outbox status` (FR33) | Test: monitor stopped → event stays `pending`, sign-in still completes; deployment demo 6 | Portal + Monitoring API | Designed | |
| S-A6 | A separate SQLite database for each app | `portal.db`, `monitor.db` | Architecture diagram; both files present after `flask init-db` | Monitoring API | Designed | |
| S-A7 | First event transfer early (Weeks 1–3 milestone) | Implementation task I2 | A real portal attempt, its outbox row and the matching monitor row, with the date it first worked recorded in the [decision log](meetings.md) | Portal + Monitoring API | Designed | |

**A3 detection integration evidence.** The [monitoring API implementation](../monitor/events.py) and [automated API tests](../tests/test_monitor_events.py) verify that new events are committed before detection begins, successful detection writes are committed with status `done`, and simulated detection failures roll back partial writes while preserving the original event with status `error`. Duplicate, conflicting, invalid and unauthorised events do not trigger detection again. A3 and rules R1 to R3 have been approved and merged into main. Alert and evidence persistence (D3), context-aware priority (D4) and end-to-end integration remain pending.

**A5 detection recovery evidence (NFR10).** The [recovery implementation](../monitor/rerun.py), [detection transaction handling](../monitor/events.py) and [automated recovery tests](../tests/test_detection_recovery.py) verify that stored events with `pending` or `error` detection statuses are recovered in timestamp order, using arrival order for equal timestamps. Successful recovery marks events `done`, while failed detection rolls back partial writes, preserves the stored event and leaves it eligible for retry. Manual recovery through `flask detection rerun` and automatic recovery at application startup are tested. Additional tests verify concurrent processing protection, repeated recovery without duplicate simulated triggers, compatibility with database initialisation and the exclusion of maintenance commands from automatic recovery. A5 has been implemented and locally tested; pull request review and integration verification with D3 alert persistence remain pending.


## Detection and priority

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-D1 | Repeated failures for one account, with a justified window and threshold | R1 in [detection-rules.md](detection-rules.md), frozen configuration ([D-20](decisions.md#d-20-one-frozen-rule-configuration)) | Unit tests at the defaults and the frozen values: one below, exactly at, just outside the window, tied timestamps, an episode spanning two buckets | Detection | Tested | [Rules](../monitor/detection/rules.py); [Rule tests](../tests/test_rules.py). Tested at every value validation may choose; the frozen value is recorded at the freeze. |
| S-D2 | Failures against multiple accounts from one source | R2 | Unit tests as S-D1 | Detection | Tested | [Rules](../monitor/detection/rules.py); [Rule tests](../tests/test_rules.py). Tested at every value validation may choose; the frozen value is recorded at the freeze. |
| S-D3 | Repeated failures followed by a success for the same account | R3, escalating R1 | Unit tests as S-D1, plus: 3 failures then a success gives one direct R3 alert with 4 events and no R1; 5 failures then a success gives exactly one alert, upgraded from R1 to R3, with all 6 events linked; a success in between resets the R3 count | Detection | Built | [Rules](../monitor/detection/rules.py); [Rule tests](../tests/test_rules.py). The rule is tested. Upgrading an open R1 alert to R3 waits for D3. |
| S-D4 | Store an explanation and the supporting events when a rule triggers | `alerts.explanation`, `alert_events`, `rule_triggers` | Test: each alert has an explanation and links **exactly** the expected `event_id`s, and each trigger keeps its own exact events in `trigger_events`; a closed alert is not changed by later events; a gap longer than the window opens a new alert | Detection | Designed | |
| S-D5 | Show the reason and priority for each applicable alert, using earlier logins to prioritise shared-network alerts | Context-aware priority for R2, `priority_reason`, `r2_decisions` | Tests for familiar, unfamiliar, mixed and unknown histories; the reason is shown in the queue and alert detail (FR35); priority evaluation (S-E1) | Detection | Designed | |
| S-D6 | Explain what each rule assumes and how shared sources and typing errors cause false alerts | "Assumes" and "Likely false alert" rows in [detection-rules.md](detection-rules.md) | Report section | Detection | Designed | |

## Administrator dashboard

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-B1 | Administrator-only access with role checks | `dashboard_users.role`, check on every admin route, accounts created only by `flask create-admin` (FR34) | Test: a `role = employee` account gets `403` | Dashboard | Designed | |
| S-B2 | Searchable or filterable login history | Events view (W3) | Test: each filter returns only matching rows; demo | Dashboard | Designed | |
| S-B3 | Alert queue showing reason, time, priority and status, filterable by rule, status, account and date | Alert list view (W2) | Test: filters and default order (pending High, Medium, Low, newest first); a Low alert is still listed; an upgrade reorders it | Dashboard | Designed | |
| S-B4 | Alert detail with supporting events in time order and relevant login history | Evidence timeline from `alert_events`, recent history per affected account | Test: events in time order; for a multi-account R2 the history shows which account each row belongs to | Dashboard | Designed | |
| S-B5 | Mark Reviewed or Dismissed with a note; record who and when; show it when reopened | `reviews` table | Test: saving a review stores the reviewer, time and note, and the reopened alert shows all three; stale evidence triggers a warning | Dashboard | Designed | |
| S-B6 | Testers find a pending alert, explain it and save a justified decision without coaching; improve one part and repeat | Evaluation Plan §4 | Confirmation that recording internal team testing is covered by the unit's arrangements, then sessions with team members who did not build the dashboard or prepare the cases ([D-18](decisions.md#d-18-dashboard-testers-are-team-members)): completion, explanation, saved decision and difficulties | Dashboard | Designed | |

## Offline machine learning

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-M1 | Isolation Forest in a Python script, trained on normal synthetic activity | Standalone script in `ml/`, pinned dependencies | Script, saved settings and training row count | Data and ML | Designed | |
| S-M2 | Features such as failure count, accounts attempted from a source and login frequency, in five-minute windows | Total attempts, unsuccessful attempts and distinct accounts with unsuccessful attempts per source window ([Evaluation Plan](LoginLens%20Evaluation%20Plan.docx)) | Feature table in the report | Data and ML | Designed | |
| S-M3 | Labelled scenarios split by whole scenario into training, validation and test sets | RBA split by consecutive dates as the adaptation for a continuous log, the team proceeds and tells the supervisor (D-23) ([D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset)); generated priority scenarios kept whole | Preparation script, split manifest with dates and row counts, and the integrity checks in S-E6 | Data and ML | Built | [Preparation script](../scenarios/prepare_rba.py); [split manifest](../scenarios/rba-manifest.json); [tests](../tests/test_prepare_rba.py). Final priority scenarios wait for the freeze. |
| S-M4 | Score both methods on the same windows: precision, recall, false alerts, missed detections; discuss a disagreement | Same detection engine run inside the evaluation script, decision-time mapping | Results tables for R1–R3 and Isolation Forest (R1–R5 if built), paired agreement table, and a walked-through disagreement or the statement that none occurred | Data and ML | Designed | |

## Evaluation and delivery

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| S-E1 | Compare original and context-aware priority on the same cases; count benign alerts moved down and suspicious alerts wrongly moved down | Original rows in `r2_decisions`, kept even after reassessment | Priority evaluation table on generated office scenarios, including the familiar suspicious case and retention of every original R2 | Detection | Designed | |
| S-E2 | One-run Week 10 demo: login → authenticated event → explained alert → saved review | Whole architecture, starting from a real portal attempt | Live demo, plus wrong token, non-admin denial, duplicate stored once and a visible outage | All | Designed | |
| S-E3 | Source code with setup instructions, scenarios, experiment script and results, report | Repository layout, evidence archive | Final submission; setup checked on a second machine | All | Designed | |
| S-E4 | GitHub to track contributions, integration work and issues | Repository | Commit history and issues | All | Designed | |
| S-E5 | Fix the familiarity criterion before testing | [D-14](decisions.md#d-14-familiarity-criterion), agreed 14 December 2026 | Criterion and date in the [decision log](meetings.md#team-decisions), the same in the Evaluation Plan, FR19, OD2 and DP5 | Detection | Designed | |
| S-E6 | Dataset integrity: splits kept apart, test set used once | Evaluation Plan §3, [datasets](datasets.md) | RBA checksum; split manifest; checks that the date splits do not overlap, event IDs are unique and both classes are present; file hashes recorded at the freeze | Data and ML | Built | [Split manifest](../scenarios/rba-manifest.json) with the checksum, dates, counts and file hashes. The freeze itself is still to come. |
| S-E7 | Improve one part of the dashboard and repeat the task with a comparable example | Evaluation Plan §4 | Description of the change and the repeat results with a comparable case | Dashboard | Designed | |
| S-E8 | Evidence handed over: frozen scenarios, settings, raw outputs and final tables | Evidence archive: *LoginLens Evidence* folder in the Group 9 MS Teams Files (D-23) | Archive link in the README | Data and ML | Designed | |
| S-E9 | In the viva, each member explains one implementation decision and shows their component working with the rest | Phase 5 of the Implementation Plan | Per-member decision and integration check, listed in the report | All | Designed | |

## Team-added Must requirements

| ID | Requirement | Where in the design | Evidence needed | Owner | Status | Evidence link |
|---|---|---|---|---|---|---|
| G-1 | CSRF protection on every state-changing form (NFR4) | Flask-WTF `CSRFProtect` | Test: a review POST without a token gets `400` and stores nothing | Dashboard, Portal | Designed | |
| G-2 | Event-derived text always escaped (NFR6) | Jinja autoescaping, `\|tojson` | Test: `<script>` as `account_id` shows as text in the queue, detail and timeline | Dashboard | Designed | |
| G-3 | Apps reachable only through Caddy, real client address (NFR7) | `127.0.0.1` binding, proxy secret, `ProxyFix(x_for=1)` | Test and deployment demo 9: direct call gets `403`; a forged `X-Forwarded-For` is ignored | Monitoring API | Designed | |
| G-4 | One plain-sentence explanation per alert (NFR13) | Explanation templates | Test: every alert has a non-empty one-sentence explanation | Detection | Designed | |
| G-5 | Synthetic or permitted public data only, no labels on the wire (NFR18) | Scenario files, six-field API, [D-17](decisions.md#d-17-test-data-public-datasets-or-our-own) | Dataset sources and licences recorded; example payload and linked result with no labels or credentials; testers use fictional demo identities | Data and ML | Designed | |

**Targets without evidence yet.** NFR11 (performance), NFR16 (accessibility) and NFR17 (portability) are Should requirements. They stay targets until a repeatable check exists: a timed detection run on 50,000 events, a contrast and keyboard check of the dashboard, and a run on each operating system.
