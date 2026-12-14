# Design decisions

Short records of the main architecture decisions: what we chose, what we rejected and what it costs us. Each one is written so a team member can explain it in the viva. Add a new record when a decision changes; don't rewrite an old one. An older record that has been changed carries an **Amended** note pointing to the newer record.

Records D-10 to D-16 come from the project audit of 14 December 2026 and were agreed the same day. Agreed dates are also listed in the [meetings and decision log](meetings.md).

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
- **Amended by [D-12](#d-12-sign-in-never-waits-for-delivery).** Sending now happens in a separate process, not in the sign-in request.

## D-04 Detect when each event is stored

- **Context.** The administrator should see an alert as soon as the pattern is complete, and the demo must show the full flow in one run.
- **Decision.** After an event is committed, the API runs the rules for that event's account and source. Store first, then detect: the event is saved as `pending` and only marked `done` once detection has run, so a rule error or a crash never loses it.
- **Rejected.** A scheduled job that scans every few minutes. It needs a scheduler process and delays alerts, which makes the live demo harder to follow.
- **Consequence.** Each request does a few extra indexed queries. A rerun command, also run at start-up, finishes detection for any event left `pending` or `error`. Detection for one event commits in a single transaction, so a crash never leaves a partial alert to be duplicated on rerun. Late events can miss patterns that depend on events stored before they arrived (see the architecture's failure handling). An ordered replay does not test this, so the same fixture is also delivered with a delay and any missed detection is reported separately from the clean offline results. The report claims recovery only as far as that test shows.

## D-05 Rules as a plain Python module

- **Context.** The rules and Isolation Forest must be scored on the same scenarios, and the comparison is only fair if the rules tested offline are the rules running live.
- **Decision.** `monitor/detection/` has no Flask imports. Each rule is `check(event, conn) -> Finding | None`, and thresholds live in one config module.
- **Rejected.** Writing the rules inside Flask views, then re-implementing them in the evaluation script. Two copies would drift apart.
- **Consequence.** The evaluation script replays scenarios into an in-memory SQLite database and calls the same engine. Rules are easy to unit-test.

## D-06 Escalate alerts instead of duplicating them

- **Context.** R3 overlaps R1 when five or more failures are followed by a success, and R4 (optional) depends on R2.
- **Correction (14 December 2026).** The original wording said fail ×3 then success also meets R1. It does not: R1 needs five unsuccessful attempts. Three failures then a success raise a direct R3 alert with four linked events. Five failures then a success raise one alert, created as R1 and upgraded to R3, with six linked events.
- **Decision.** An open R1 alert is upgraded to R3, and *(optional)* an open R2 alert to R4 as possible escalation, keeping all supporting events. New events for the same key join the open alert while it is Pending and within its episode.
- **Rejected.** Raising every rule separately. It double-counts in the evaluation and clutters the admin's queue.
- **Consequence.** An alert's rule can change while it is open, so the dashboard shows when and why it was upgraded.

## D-07 Caddy for HTTPS

- **Context.** We need real certificate checking between the apps, not `verify=False`, and an encryption demo the supervisor can see. The brief lists Caddy as one option for HTTPS; it does not require it. This is the team's implementation choice.
- **Decision.** Caddy as a reverse proxy with its local certificate authority. The portal verifies against Caddy's root certificate.
- **Rejected.** Flask's `ssl_context="adhoc"`, which gives self-signed certificates the portal can't verify, and real public certificates, which need a domain and internet access.
- **Consequence.** One extra process to run, and the Caddy-to-Flask hop is plain HTTP on loopback, which we show and explain in the demo. Loopback only keeps other machines out, so Caddy also sends a shared secret header that both apps require.

## D-08 Context flags instead of more rules

- **Context.** On top of the supervisor's three rules, team members proposed five more detection ideas, and we were asked to keep only the strongest.
- **Decision.** Five rules (R1 to R5). Off-hours, dormant account, unknown account and new source become context flags shown on the alert.
- **Rejected.** Making every idea a rule. Off-hours and dormant-account rules would raise frequent false alerts on their own and blur the evaluation.
- **Consequence.** The ideas still help the administrator decide, without inflating false-alert counts.
- **Amended by [D-10](#d-10-three-committed-rules-extensions-optional).** R4, R5 and the context flags are now optional extensions. The earlier link to a question about whether the reason and timeline improve decisions is dropped: the dashboard evaluation measures task performance, not a causal improvement.

## D-09 Separate dashboard accounts with roles

- **Context.** The dashboard must be admin-only, and the two apps don't share a database.
- **Decision.** `dashboard_users` in `monitor.db` with a `role` column (`admin` or `employee`). Every admin route checks the role.
- **Rejected.** Signing in to the dashboard with portal accounts. It would need a single sign-on link between the apps, which is out of scope.
- **Consequence.** Admins have separate credentials. The "regular employee is rejected" test uses a `role = employee` dashboard account.

## D-10 Three committed rules, extensions optional

- **Context.** The brief requires three rules. R4, R5 and the context flags had become compulsory through the escalation, alert-detail and results requirements, which put the core plan at risk.
- **Decision.** Commit to R1–R3, the R2 priority and the offline Isolation Forest. R4, R5, the context flags and their results tables are optional extensions, built only after the core works and only if signed into scope.
- **Rejected.** Keeping five rules as the plan. A delay in the extensions would delay the required results.
- **Consequence.** A three-rule build satisfies every core requirement. The R1–R3 baseline is always run and reported on its own.

## D-11 Alerts describe evidence, not conclusions

- **Context.** Several rule descriptions said a guess or spray "worked". The rules see a pattern of events, not whether an account was compromised.
- **Decision.** Explanations and documents say a pattern is consistent with an attack and show the events. The administrator makes the judgement.
- **Consequence.** R3 reads "may have worked", and R4 explanations say "possible successful spray".

## D-12 Sign-in never waits for delivery

- **Status.** Agreed 14 December 2026.
- **Context.** The sign-in request used to send its own event and retry up to 20 pending ones, each with a 3-second `requests` timeout. A `requests` timeout limits each connect and read, not the total time, so a slow monitor could hold up sign-in well past 3 seconds.
- **Decision.** Sign-in only writes the outbox row. A separate sender process delivers pending events oldest first.
- **Rejected.** Shorter timeouts on the sign-in path. They still give no total-time guarantee.
- **Consequence.** NFR9 becomes measurable: sign-in response time is measured with the monitor stopped and slowed, with events outstanding. Events reach the monitor a few seconds after sign-in instead of during it.

## D-13 Score rules at decision time

- **Status.** Agreed 14 December 2026.
- **Context.** Mapping an alert to every window holding its evidence can credit a rule for a window before it fired, and one alert can mark several sources.
- **Decision.** For the primary comparison, a rule trigger flags only the five-minute bucket and source of the event that completed its condition. All evidence stays on the timeline. If evidence-based mapping is also reported, it is named retrospective evidence coverage and kept separate.
- **Consequence.** Some suspicious windows with early evidence count as misses for the rules. The Evaluation Plan includes a worked example.

## D-14 Familiarity criterion

- **Status.** Agreed 14 December 2026.
- **Context.** The Evaluation Plan used three successes in 30 days; the architecture used two successes on two days in 14 days. They give different answers for the same history.
- **Decision.** A known account is familiar with a source when it has at least two successful sign-ins from it on two different UTC dates in the 14 days before the R2 window starts. Repeated days separate routine use from one busy session.
- **Consequence.** Recorded once and copied to the Evaluation Plan, FR19, OD2, DP5, the generator and the dashboard explanation.

## D-15 Snapshot every R2 priority decision

- **Context.** An alert's priority and evidence can change after creation (reassessment, optional R4 upgrade), which would hide the decision the priority evaluation needs.
- **Decision.** At creation, store the R2 trigger, original and adjusted priority, affected accounts, evidence IDs and history cutoff in `r2_decisions`. A later unfamiliar account joining an open R2 prompts reassessment, written as a new row.
- **Consequence.** Each original R2 is counted once in the evaluation, including those later upgraded.

## D-16 One evaluation protocol

- **Context.** The Evaluation Plan, the separate ML paper and the implementation plan described the evaluation differently (features, data source, labels, scoring).
- **Decision.** The [Evaluation Plan](LoginLens%20Evaluation%20Plan.docx) is the single protocol. Other documents refer to it instead of restating it.
- **Consequence.** A change to the method is made in the Evaluation Plan first.

## D-17 Test data: public datasets or our own

- **Status.** Permitted by the supervisor (date to be recorded in the [meetings log](meetings.md)).
- **Context.** The evaluation needs labelled login data. The plan assumed we would generate all of it.
- **Decision.** The supervisor allowed either a public dataset (for example from Kaggle) or data we create ourselves. A public dataset is used only if each event can be mapped to the six event fields, each event or window has a normal or suspicious label, its licence allows this use, and it holds no real personal data. Otherwise, or to fill missing case families, we generate our own.
- **Consequence.** The source, licence, version and any field mapping of every dataset used are recorded in the evidence archive. Whole-scenario splitting and the single test run apply to public data too. This permission is about test data. The dashboard task is covered by [D-18](#d-18-dashboard-testers-are-team-members).

## D-18 Dashboard testers are team members

- **Status.** Agreed 14 December 2026.
- **Context.** The supervisor asked for a few testers to find, explain and review an alert without coaching, then a repeat after one improvement. Recruiting outside people would mean collecting data about them, which can need approval.
- **Decision.** The testers are Group 9 members. Each tester is someone who did not build the dashboard and did not prepare the test cases. Another member prepares the cases and the answer rubric and keeps them hidden until the session. No outside participants are recruited. If a member of the judging panel tries the dashboard at the demo, that is part of the assessment, not a study, and nothing about them is recorded.
- **Rejected.** Outside volunteers. They add approval work for a small, descriptive check.
- **Consequence.** No participant data is collected, so no approval is needed. Team members already know how the system works, so the results show whether the screens support the task, not how a new administrator would do. The report states this limitation and the small number of testers.

## D-19 RBA is the main evaluation dataset

- **Status.** Agreed 14 December 2026.
- **Context.** The plan was to generate about 350 scenarios ourselves. Data we design ourselves invites the question of whether the attacks were made easy for our rules. The RBA Login Dataset (Wiefling et al., 2022) is independent, labelled and maps to our event format ([datasets](datasets.md)).
- **Decision.** The rules-versus-Isolation Forest comparison uses the first 12 weeks of RBA, split by date into history, training, validation and test. Made-up data is used only for the R2 priority experiment, because RBA has no shared office (none of 161 R2 cases in eight weeks had all accounts familiar), and for test and demo fixtures, which are never scored.
- **Rejected.** Generating all evaluation data. Rejected because independent data makes the comparison more credible.
- **Consequence.** The results inherit RBA's character: a high normal failure rate, address-level attack labels, very few takeovers and no shared offices. Unknown accounts, `rate_limited` attempts and time-of-day effects are not evaluated on RBA and are reported as limitations.

