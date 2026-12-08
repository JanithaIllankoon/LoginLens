# Design decisions

Short records of the main architecture decisions: what we chose, what we rejected and what it costs us. Each one is written so a team member can explain it in the viva. Add a new record when a decision changes; don't rewrite an old one.

## D-01 Two Flask apps with a database each

- **Context.** The portal is what an attacker would target. The monitoring app holds the evidence and the review decisions.
- **Decision.** Two separate Flask apps, `portal.db` and `monitor.db`, connected only by the event API.
- **Rejected.** One app with one database. Simpler, but the logs would live inside the system being watched, and the event format would not be a real contract between the apps.
- **Consequence.** Events must cross a network boundary, which is why we need HTTPS, a service token and delivery handling. The monitoring app also can't see `portal.db`, which is why the event carries `account_known`.

## D-02 SQLite

- **Context.** A prototype with synthetic data and one demo machine. The supervisor recommended `sqlite3`.
- **Decision.** SQLite through Python's built-in `sqlite3`, with indexes on `(account_id, timestamp)` and `(source, timestamp)`.
- **Rejected.** PostgreSQL or MySQL. More setup for every team member and nothing we need at this scale.
- **Consequence.** One writer at a time, which is fine for a demo. Moving to a server database would be future work for real deployment.

## D-03 Outbox before sending

- **Context.** The brief requires delivery failures to be visible, and an event lost while the monitor is down would be invisible.
- **Decision.** The portal saves every event to an `outbox` table first, then sends it, and records `pending`, `sent` or `rejected` with the retry count and last error.
- **Rejected.** Sending directly and logging failures to a file. Failed events would be hard to see and impossible to resend.
- **Consequence.** Events can arrive late, so the rules use the event `timestamp`, and `received_at` is stored too.

## D-04 Detect when each event is stored

- **Context.** The administrator should see an alert as soon as the pattern is complete, and the demo must show the full flow in one run.
- **Decision.** After an event is committed, the API runs the rules for that event's account and source. Store first, then detect: the event is saved as `pending` and only marked `done` once detection has run, so a rule error or a crash never loses it.
- **Rejected.** A scheduled job that scans every few minutes. It needs a scheduler process and delays alerts, which makes the live demo harder to follow.
- **Consequence.** Each request does a few extra indexed queries. A rerun command, also run at start-up, finishes detection for any event left `pending` or `error`. Late events can miss patterns that depend on events stored before they arrived (see the architecture's failure handling).

## D-05 Rules as a plain Python module

- **Context.** The rules and Isolation Forest must be scored on the same scenarios, and the comparison is only fair if the rules tested offline are the rules running live.
- **Decision.** `monitor/detection/` has no Flask imports. Each rule is `check(event, conn) -> Finding | None`, and thresholds live in one config module.
- **Rejected.** Writing the rules inside Flask views, then re-implementing them in the evaluation script. Two copies would drift apart.
- **Consequence.** The evaluation script replays scenarios into an in-memory SQLite database and calls the same engine. Rules are easy to unit-test.

## D-06 Escalate alerts instead of duplicating them

- **Context.** R3 overlaps R1 (fail ×3 then success also meets "repeated failures"), and R4 overlaps R2.
- **Decision.** An open R1 alert is upgraded to R3, and an open R2 alert to R4, keeping all supporting events. New events for the same key join the open alert.
- **Rejected.** Raising every rule separately. It double-counts in the evaluation and clutters the admin's queue.
- **Consequence.** An alert's rule can change while it is open, so the dashboard shows when and why it was upgraded.

## D-07 Caddy for HTTPS

- **Context.** We need real certificate checking between the apps, not `verify=False`, and an encryption demo the supervisor can see.
- **Decision.** Caddy as a reverse proxy with its local certificate authority. The portal verifies against Caddy's root certificate.
- **Rejected.** Flask's `ssl_context="adhoc"`, which gives self-signed certificates the portal can't verify, and real public certificates, which need a domain and internet access.
- **Consequence.** One extra process to run, and the Caddy-to-Flask hop is plain HTTP on loopback, which we show and explain in the demo. Loopback only keeps other machines out, so Caddy also sends a shared secret header that both apps require.

## D-08 Context flags instead of more rules

- **Context.** On top of the supervisor's three rules, team members proposed five more detection ideas, and we were asked to keep only the strongest.
- **Decision.** Five rules (R1 to R5). Off-hours, dormant account, unknown account and new source become context flags shown on the alert.
- **Rejected.** Making every idea a rule. Off-hours and dormant-account rules would raise frequent false alerts on their own and blur the evaluation.
- **Consequence.** The ideas still help the administrator decide. This supports our question about whether showing the reason and timeline improves decisions, without inflating false-alert counts.

## D-09 Separate dashboard accounts with roles

- **Context.** The dashboard must be admin-only, and the two apps don't share a database.
- **Decision.** `dashboard_users` in `monitor.db` with a `role` column (`admin` or `employee`). Every admin route checks the role.
- **Rejected.** Signing in to the dashboard with portal accounts. It would need a single sign-on link between the apps, which is out of scope.
- **Consequence.** Admins have separate credentials. The "regular employee is rejected" test uses a `role = employee` dashboard account.
