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
- **Amended by [D-22](#d-22-r4-r5-and-context-flags-become-future-work).** R4 is future work, so the only upgrade built is R1 to R3.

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
- **Amended by [D-10](#d-10-three-committed-rules-extensions-optional), then [D-22](#d-22-r4-r5-and-context-flags-become-future-work).** R4, R5 and the context flags became optional, then future work. The earlier link to a question about whether the reason and timeline improve decisions is dropped: the dashboard evaluation measures task performance, not a causal improvement.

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
- **Amended by [D-22](#d-22-r4-r5-and-context-flags-become-future-work).** The extensions are no longer optional scope; they are future work.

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

- **Status.** Permitted by the supervisor verbally. The date, the exact wording and its scope are still to be recorded in the [meetings log](meetings.md).
- **Context.** The evaluation needs labelled login data. The plan assumed we would generate all of it.
- **Decision.** The supervisor allowed either a public dataset (for example from Kaggle) or data we create ourselves. A public dataset is used only if each event can be mapped to the six event fields, each event or window has a normal or suspicious label, its licence allows this use, and it holds no real personal data. Otherwise, or to fill missing case families, we generate our own.
- **Consequence.** The source, licence, version and any field mapping of every dataset used are recorded in the evidence archive. Test data stays unseen until the single test run. For a continuous log with no scenarios, such as RBA, that means a date split instead of a whole-scenario split ([D-19](#d-19-rba-is-the-main-evaluation-dataset)), which the team proceeds with and tells the supervisor about. This permission is about test data. The dashboard task is covered by [D-18](#d-18-dashboard-testers-are-team-members).

## D-18 Dashboard testers are team members

- **Status.** Agreed 14 December 2026.
- **Context.** The supervisor asked for a few testers to find, explain and review an alert without coaching, then a repeat after one improvement. Recruiting outside people would mean collecting data about them, which can need approval.
- **Decision.** Eligible team members perform the task using fictional accounts. Each tester is someone who did not build the dashboard and did not prepare the test cases. Another member prepares the cases and the answer rubric and keeps them hidden until the session. No outside participants are recruited. If a member of the judging panel tries the dashboard at the demo, that is part of the assessment, not a study, and nothing about them is recorded.
- **Before recording.** Before recording individual task observations (time, assistance, errors, completion), we confirm with the supervisor or unit coordinator that this internal testing and recording are covered by the unit's arrangements, and document the permitted measures. If only an inspection of the system is permitted, we report workflow checks instead and agree with the supervisor how to meet the usability request.
- **Rejected.** Outside volunteers. They add approval work for a small, descriptive check.
- **Consequence.** Team membership alone does not settle how the unit classifies this exercise, so that confirmation comes first. Team members already know how the system works, so the results show whether the screens support the task, not how a new administrator would do. The report states this limitation and the small number of testers. The question of whether the reason and timeline improve decisions over a summary alone stays outside the conclusions.

## D-19 RBA is the main evaluation dataset

- **Status.** Agreed by Group 9 on 14 December 2026. The team proceeds with the date split below and tells the supervisor; if whole-scenario testing is still required, the small benchmark described below is added ([D-23](#d-23-remaining-technical-decisions-settled)).
- **Context.** The plan was to generate about 350 scenarios ourselves. Data we design ourselves invites the question of whether the attacks were made easy for our rules. The RBA Login Dataset (Wiefling et al., 2022) is independent, labelled and maps to our event format ([datasets](datasets.md)).
- **Decision.** The rules-versus-Isolation Forest comparison uses the first 12 weeks of RBA, split by date into history, training, validation and test. Made-up data is used only for the R2 priority experiment, because RBA has no shared office (none of 161 R2 cases in eight weeks had all accounts familiar), and for test and demo fixtures, which are never scored.
- **Rejected.** Generating all evaluation data. Rejected because independent data makes the comparison more credible.
- **Split.** The supervisor's method splits complete scenarios so events from one scenario stay together. RBA is one continuous log with no scenario identifier, so it is split by consecutive dates. Each five-minute source window belongs to one period, and a rule may use earlier events across the boundary as it would in live monitoring. Sources and accounts recur across periods, so this measures performance on later activity in the same service, not on unseen users or independent incidents. We tell the supervisor this is our adaptation for a continuous log. If whole-scenario testing is still required, we add a separate small benchmark of unseen generated scenarios, scored for both methods on its own, with development fixtures kept out of it.
- **Consequence.** The results inherit RBA's character: a high failure rate on ordinary addresses, address-level labels, very few takeovers and no verified shared offices. Unknown accounts, `rate_limited` attempts and time-of-day effects are not evaluated on RBA and are reported as limitations.

## D-20 One frozen rule configuration

- **Status.** Agreed by Group 9 on 14 December 2026; the final values are set on validation.
- **Context.** The requirements fix R1 at 5 and R2 at 4, but validation may choose other values. A different R1 changes how R1 and R3 combine, and a higher R2 can stop the four-account office cases from reaching the priority experiment.
- **Decision.** 5, 4 and 3 within 10 minutes are the **defaults**. Validation may choose only from an agreed candidate grid with the window fixed at 10 minutes and R3 fixed at 3: R1 from 5, 8 or 10 and R2 from 4 or 6. The selected values become the one **frozen configuration** used by the live rules, the acceptance tests and the priority experiment. The final priority scenarios are generated after the freeze, so every family has qualifying episodes at the frozen R2.
- **Consequence.** Tests run at the defaults (regression) and at the frozen values. At every candidate, three failures then a success raise a direct R3. At the frozen R1, that many failures then a success raise one upgraded alert with all supporting events. The priority experiment depends on the freeze.

## D-21 Causal offline replay

- **Status.** Agreed by Group 9 on 14 December 2026.
- **Context.** Loading a whole block before running rules, or starting a fresh database for each split, would let a rule see later events or lose its earlier lookback.
- **Decision.** The evaluation inserts events one at a time in original order (original timestamp, then CSV index) and runs the shared engine after each insert, exactly as the live API does. Selection on validation stops at the test boundary. The final run replays from the start of the history weeks with the frozen rules and scores only the test fortnight. Each generated office episode runs in its own independent store.
- **Trigger convention.** R1 and R2 are checked only on an unsuccessful attempt. While the condition holds, each further qualifying unsuccessful attempt records another raw trigger. R3 is checked only on a success. A success never creates an R1 or R2 trigger just because earlier failures are still in the lookback.
- **Consequence.** Replaying 6 million events may be slow. Elapsed time and peak memory are benchmarked on the training weeks before Week 7, with a disk-backed SQLite fallback whose results are checked against the in-memory run on fixtures.

## D-22 R4, R5 and context flags become future work

- **Status.** Agreed by Group 9 on 14 December 2026. Amends [D-08](#d-08-context-flags-instead-of-more-rules) and [D-10](#d-10-three-committed-rules-extensions-optional).
- **Context.** D-10 kept R4, R5 and the four context flags as optional extensions "if time allows". Optional scope still has to be specified, tested and explained, and anything mentioned in the requirements can be asked about in the viva. R4 and the working-hours flag also cannot be evaluated on RBA, which has no shared offices and no reliable time zone.
- **Decision.** The prototype delivers only R1–R3, the R2 priority, the dashboard and the offline Isolation Forest comparison. R4, R5 and the four context flags move to Future Implementations, each with how it would improve LoginLens. Their designs stay in [detection-rules.md](detection-rules.md#future-rules-and-flags-not-in-the-prototype).
- **Rejected.** Keeping them optional. It leaves the promised deliverables unclear.
- **Consequence.** Every requirement in the specification is something the team commits to build and demonstrate. `account_known` stays in the event format, because the R2 priority needs it (an unknown account is never familiar). If time is left after Week 9, the team may add R5 or the Unknown account flag as a clearly labelled extra, without changing the assessed results.

## D-23 Remaining technical decisions settled

- **Status.** Decided by the Technical Lead on 15 December 2026, within the supervisor's recommended stack. Shared with the team at the next meeting.
- **Context.** Several items were still marked open or drafted. None needed the supervisor to decide, and leaving them open would hold up Phase 0.
- **Decisions.**
  - **`account_known` stays in the event format.** The portal already knows whether the username exists, and the monitoring app needs it so an unknown account is never treated as familiar in the R2 priority.
  - **Database schemas.** The tables in the [architecture data model](architecture.md#data-model) are version 1 of `portal.db` and `monitor.db`. Changes go through a pull request reviewed by the developers on both sides.
  - **Detection engine interface.** `run(event, conn)` returns a list of findings, as drafted (DP7). The live API and the evaluation script call the same function.
  - **Alert record and explanation format.** The `alerts` table and the one-sentence explanation templates in [detection-rules.md](detection-rules.md) are the format the dashboard reads (DP8).
  - **Scenario file format.** CSV with the six event fields plus `label`, `family`, `group_id`, `history_only` and `split`, as in [scenarios/README.md](../scenarios/README.md) (DP9).
  - **Versions.** Python 3.12 on every machine (the requirements allow 3.11 or later), Flask 3, Caddy 2, scikit-learn 1.x; exact versions pinned in each `requirements.txt` in Week 1. The demo runs on one team laptop with Windows 11, set up by the Technical Lead; every member can run the stack on their own machine.
  - **CSRF protection.** Flask-WTF `CSRFProtect`, the standard extension for Flask forms. The supervisor is told at the next meeting; it does not need approval.
  - **RBA date split.** The team proceeds with the date split ([D-19](#d-19-rba-is-the-main-evaluation-dataset)), the usual method for a time-ordered log, and tells the supervisor. If the supervisor still wants whole-scenario testing, the small unseen-scenario benchmark is added; nothing else changes.
  - **Evidence archive.** A folder named *LoginLens Evidence* in the Files of the Group 9 MS Teams channel, as the unit asks groups to keep their work in Teams.
  - **Milestone targets.** By the end of Weeks 3, 6, 8 and 10, matching the milestones in the [README](../README.md#milestones). The Project Manager adds calendar dates.
- **Still needing the supervisor (not blocking).** Confirmation that recording internal team testing is covered by the unit's arrangements ([D-18](#d-18-dashboard-testers-are-team-members)), needed before the dashboard sessions in Weeks 7 to 8; and the date and wording of the dataset permission ([D-17](#d-17-test-data-public-datasets-or-our-own)), which is a record, not a decision.
- **Consequence.** Implementation can start without waiting on any decision. Final threshold values are not a decision: they come out of validation by the agreed method ([D-20](#d-20-one-frozen-rule-configuration)).

## D-24 Future implementations trimmed

- **Status.** Decided by the Technical Lead on 15 December 2026. Amends [D-22](#d-22-r4-r5-and-context-flags-become-future-work).
- **Context.** The Future Implementations list had grown to 17 entries, several of them small or overlapping.
- **Decision.** Keep eight, grouped by theme: R4, R5, context flags (one entry for all four), device and location signals, live ML scoring, alert notifications, validation on real organisational data, and production readiness (admin multi-factor sign-in, server database and job queue, token rotation or mutual TLS, backups and monitoring). Summary charts and re-checking late events are dropped.
- **Consequence.** The future work section reads as a short, credible roadmap.


## D-25 The supervisor-approved proposal is the baseline

- **Status.** Approved by the supervisor on 18 December 2026 in the Group 9 chat ("Please go ahead and submit this", 13:47), in reply to *Group 9 - LoginLens Project Proposal (team, fixed).docx*. Recorded by the Technical Lead the same day.
- **Context.** The copy uploaded to Canvas on 18 December is a different version. It replaces the supervisor's two research questions with one asking whether alert reasons and timelines lead to better decisions, trains Isolation Forest on records exported from our own portal instead of the RBA date split, marks shared-network activity as not flagged although R2 still fires on it, and runs to 27 pages against 21.
- **Decision.** Implementation, tests and the final report follow the approved version, kept in Word in the Group 9 MS Teams files because it embeds the signed contract. PDF copies of both versions, without the contract, are in [proposal/](proposal/README.md). It matches the other documents in `docs/`, so nothing else changes.
- **Rejected.** Building from the Canvas copy. Its research question needs a comparison study the plan does not include, and its ML method contradicts its own requirements (FR28, FR29, FR31).
- **Consequence.** Where the two copies differ, the approved version wins. Whether the Canvas copy is replaced is for the team and the supervisor to settle; it does not change what is built.
