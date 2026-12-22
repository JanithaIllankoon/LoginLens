# Meetings and decision log

Supervision meetings and dated team decisions. The unit asks for at least six hours of supervision meetings across the semester (Week 1 slides, slide 7), so record the actual duration of each one.

Only list a meeting as **held** once its minutes or summary confirm it took place. Until then it is **scheduled**.

## Supervision meetings

| Date | Status | Duration | Attendees | Decisions and actions (owner) | Record |
|---|---|---|---|---|---|
| Sun 6 December 2026 | Held | To be filled in | To be filled in | Project idea agreed. Supervisor set the shared-network contribution, dashboard tasks and fair comparison method. Bring a draft proposal on 8 December. | `Group_9_Supervision_Meeting_Summary.docx` |
| Tue 8 December 2026 | Scheduled, not yet confirmed | | | Proposal discussion: scope, one-page architecture, example event, one ordinary and one suspicious scenario, dashboard sketches, evaluation plan, named leads and a first-transfer date. | No minutes found |
| Thu 10 December 2026 | Scheduled, not yet confirmed | | | Next meeting named in the 6 December summary. | No minutes found |

**Total confirmed so far:** to be filled in, out of at least 6 hours.

## Items for the next supervision discussion

From the project audit of 14 December 2026. Record the outcome and date of each one below once settled.

Settled on 14 December 2026 (see Team decisions below): scope, the familiarity criterion, decision-time scoring, rule conventions, event format details, sending events outside sign-in, who tests the dashboard, the evaluation dataset, the frozen rule configuration and causal replay. Settled on 15 December 2026: `account_known`, schemas, engine and alert formats, versions, CSRF, the RBA date split, the evidence archive and milestone targets ([D-23](decisions.md#d-23-remaining-technical-decisions-settled)).

Nothing below blocks implementation. These are to tell the supervisor, show them, or get a confirmation:

1. **Team leads.** Who takes the Security, Quality and Testing, and Documentation and Presentation lead roles ([team-roles.md](team-roles.md#who-does-what)). A team item.
2. **Tell the supervisor:** the team uses Flask-WTF for CSRF protection, and proceeds with the date split for RBA ([D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset)); if whole-scenario testing is still wanted, a small unseen-scenario benchmark is added.
3. **Dataset permission record.** Record the date, wording and scope of the supervisor's permission to use public or our own data ([D-17](decisions.md#d-17-test-data-public-datasets-or-our-own)).
4. **Rule settings.** Show one table of default thresholds, the permitted validation candidates and that the frozen values drive the live rules, tests and priority experiment ([D-20](decisions.md#d-20-one-frozen-rule-configuration)).
5. **Training data profile.** Show the training-window table in [datasets.md](datasets.md) and one identical-feature example, and explain that the experiment measures agreement with dataset labels and may find little extra value from the model.
6. **Dashboard testing.** Confirm, before the Week 7 to 8 sessions, that recording internal team testing (time, assistance, errors, completion) is covered by the unit's arrangements ([D-18](decisions.md#d-18-dashboard-testers-are-team-members)).

Bring: the two demo scenarios (`demo-scenarios.csv` in the audit folder, demonstration only), the event JSON from [event-format.md](event-format.md), the [architecture diagram](diagrams/architecture-diagram.png) and the [dashboard wireframes](diagrams/dashboard-wireframes.png).

## Team decisions

One row per agreed decision, newest last. Link to the decision record where there is one.

| Date agreed | Decision | Agreed by | Record |
|---|---|---|---|
| 14 December 2026 | Core is R1–R3, R2 priority and offline Isolation Forest; R4, R5 and context flags optional | Group 9 | [D-10](decisions.md#d-10-three-committed-rules-extensions-optional) |
| 14 December 2026 | Familiar = 2 successful sign-ins from the source on 2 different UTC dates in the 14 days before the R2 window | Group 9 | [D-14](decisions.md#d-14-familiarity-criterion) |
| 14 December 2026 | Rule alerts scored at decision time (window of the completing event) | Group 9 | [D-13](decisions.md#d-13-score-rules-at-decision-time) |
| 14 December 2026 | Rule conventions: rate_limited counts as unsuccessful; event exactly 10 minutes earlier is outside; ties by arrival order; a success resets R3 | Group 9 | [Detection rules](detection-rules.md#common-behaviour) |
| 14 December 2026 | Event format: UUID v4, usernames trimmed and lowercased, timestamps in whole seconds | Group 9 | [Event format](event-format.md) |
| 14 December 2026 | Sign-in only writes the outbox; a separate sender delivers events | Group 9 | [D-12](decisions.md#d-12-sign-in-never-waits-for-delivery) |
| 14 December 2026 | Dashboard testers are team members who did not build the dashboard or prepare the cases; no outside participants; recording to be confirmed with the supervisor | Group 9 | [D-18](decisions.md#d-18-dashboard-testers-are-team-members) |
| 14 December 2026 | RBA is the main evaluation dataset, split by date (supervisor told, D-23); made-up data only for the priority experiment and test and demo fixtures | Group 9 | [D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset) |
| 14 December 2026 | R4, R5 and the context flags move to future work; the prototype delivers R1–R3, the R2 priority, the dashboard and the offline comparison | Group 9 | [D-22](decisions.md#d-22-r4-r5-and-context-flags-become-future-work) |
| 14 December 2026 | Thresholds 5/4/3 are defaults; validation picks from a fixed grid; one frozen configuration used everywhere | Group 9 | [D-20](decisions.md#d-20-one-frozen-rule-configuration) |
| 14 December 2026 | Offline replay inserts events one at a time in original order; trigger convention | Group 9 | [D-21](decisions.md#d-21-causal-offline-replay) |
| 15 December 2026 | Remaining technical decisions settled: account_known kept, schemas and formats, Python 3.12, Flask-WTF, date split, archive in MS Teams, milestone targets | Technical Lead | [D-23](decisions.md#d-23-remaining-technical-decisions-settled) |
| 15 December 2026 | Future implementations trimmed to eight | Technical Lead | [D-24](decisions.md#d-24-future-implementations-trimmed) |
| 18 December 2026 | Supervisor approved the proposal; the approved version, not the Canvas copy, is what the team builds from | Supervisor, recorded by Technical Lead | [D-25](decisions.md#d-25-the-supervisor-approved-proposal-is-the-baseline) |
| To be recorded | Supervisor allowed public datasets (for example Kaggle) or our own data for testing | Supervisor | [D-17](decisions.md#d-17-test-data-public-datasets-or-our-own) |

## Milestone record

| Milestone | Target date | Actual date | Evidence |
|---|---|---|---|
| First authenticated event transfer (portal attempt → outbox → monitor row) | 28 December 2026 | | |
| R1–R3 raise explained alerts and a review is saved | 15 January 2027 | | |
| Settings frozen before the held-out test | 15 January 2027 | | |
| Full one-run demo rehearsed | 5 February 2027 | | |
