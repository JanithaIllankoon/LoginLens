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

Settled on 14 December 2026 (see Team decisions below): scope, the familiarity criterion, decision-time scoring, rule conventions, event format details and sending events outside sign-in. Still open:

1. Recording real testers in the dashboard task. The supervisor allowed public or self-made datasets for testing ([D-17](decisions.md#d-17-test-data-public-datasets-or-our-own)); confirm whether that also covers recording testers' times, errors and feedback, or whether to use a scripted walkthrough instead.
2. Names of the five leads and their interface reviewers.
3. A calendar date for the first event transfer.
4. `account_known` in the event format, confirmed by the portal and monitoring API leads.
5. Confirm the dataset plan in [datasets.md](datasets.md): RBA as the main public dataset, Splunk spray recordings as suspicious examples, Loghub as reference only, LANL not used for now.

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
| To be recorded | Supervisor allowed public datasets (for example Kaggle) or our own data for testing | Supervisor | [D-17](decisions.md#d-17-test-data-public-datasets-or-our-own) |

## Milestone record

| Milestone | Target date | Actual date | Evidence |
|---|---|---|---|
| First authenticated event transfer (portal attempt → outbox → monitor row) | To be agreed | | |
| R1–R3 raise explained alerts and a review is saved | To be agreed | | |
| Settings frozen before the held-out test | To be agreed | | |
| Full one-run demo rehearsed | To be agreed | | |
