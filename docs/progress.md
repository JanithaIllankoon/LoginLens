# Progress checklist

✅ done · 🔄 in progress · ⬜ not started. Last updated 30 December 2026. When a task changes, update its mark and this date. Dates follow the proposal's schedule and Gantt chart; the main deadlines are in the [README](../README.md#milestones).

## Planning and design

| | Task | Planned start | Deadline | Owner |
|---|---|---|---|---|
| ✅ | Topic chosen, group formed, first supervisor meeting held | 21 Nov | 6 Dec | Everyone |
| ✅ | Group contract signed and submitted | 11 Dec | 12 Dec | Everyone |
| ✅ | Scope, architecture, event format and diagrams | 6 Dec | 18 Dec | Janitha, Sasmitha |
| ✅ | Requirements Specification, detection rules and Implementation Plan | 6 Dec | 18 Dec | Janitha, Sasmitha |
| ✅ | Evaluation Plan written, RBA dataset downloaded and checked | 4 Dec | 18 Dec | Dulanjen, Sasmitha, Janitha |
| ✅ | Proposal, WBS and Gantt chart | 7 Dec | 18 Dec | Eran, Dulmi |
| ✅ | Portal and dashboard wireframes, interactive preview | 6 Dec | 22 Dec | Janitha, Sasmitha |
| ⬜ | Supervisor confirms that team members can test the dashboard | 16 Dec | 18 Dec | Dulanjen |

## Setup and first event

| | Task | Planned start | Deadline | Owner |
|---|---|---|---|---|
| 🔄 | GitHub repository (done), then branch rules, issues and reviewers | 19 Dec | 20 Dec | Janitha, Sasmitha |
| 🔄 | Two Flask apps with pinned dependencies and private settings | 19 Dec | 22 Dec | Eran, Dulmi, Dulanjen |
| 🔄 | Caddy with trusted local HTTPS | 20 Dec | 23 Dec | Eran, Dulmi, Dulanjen |
| 🔄 | pytest and GitHub Actions | 21 Dec | 23 Dec | Dulanjen, Eran, Dulmi |
| ⬜ | First sign-in event sent over HTTPS and stored once | 22 Dec | 28 Dec | Eran, Dulmi, Dulanjen |

## Building the system

| | Task | Planned start | Deadline | Owner |
|---|---|---|---|---|
| 🔄 | Employee portal: registration, sign-in and sessions implemented (P3, under review); rate limiting and event delivery pending | 21 Dec | 4 Jan | Eran, Dulmi, Janitha, Sasmitha |
| 🔄 | Monitoring API: authentication, validation, event storage and duplicate prevention (A2) approved and merged; detection integration and transaction handling (A3) approved and merged; detection recovery (A5) implemented and locally tested, awaiting review; remaining API reliability and end-to-end integration testing (A4) pending | 21 Dec | 5 Jan | Dulmi, Eran, Dulanjen |
| 🔄 | Rule engine with R1, R2 and R3: rules built, tested and merged (D2, D7); live event detection integration approved and merged (A3); alert persistence, context-aware priority and threshold freeze remain pending | 23 Dec | 1 Jan | Janitha, Sasmitha, Dulanjen |
| ⬜ | Alerts with reasons, evidence, priority and R1 to R3 upgrade | 29 Dec | 5 Jan | Janitha, Sasmitha, Dulanjen |
| ⬜ | Context-aware R2 priority | 3 Jan | 10 Jan | Janitha, Sasmitha, Dulanjen |
| 🔄 | Dashboard layout (B2) built with sample data. Sign-in and roles (B1) pending | 23 Dec | 29 Dec | Janitha, Sasmitha, Eran, Dulmi |
| 🔄 | Login history and alert queue layouts with preview filters. Database integration (B3, B6) pending | 27 Dec | 5 Jan | Janitha, Sasmitha |
| ⬜ | Alert timeline and saved reviews | 3 Jan | 11 Jan | Janitha, Sasmitha, Eran, Dulmi |
| 🔄 | RBA data split and prepared (done), office scenario generator (done), final office scenarios generated after the thresholds are frozen | 15 Dec | 7 Jan | Sasmitha, Janitha |
| ⬜ | Rules and dashboard tested, integration complete | 3 Jan | 15 Jan | Everyone |
| ⬜ | Security and reliability testing | 10 Jan | 17 Jan | Dulanjen, Eran, Dulmi |

## Evaluation

| | Task | Planned start | Deadline | Owner |
|---|---|---|---|---|
| ⬜ | Five-minute windows and features | 7 Jan | 10 Jan | Sasmitha, Janitha |
| ⬜ | Isolation Forest trained, rule thresholds and model settings frozen | 10 Jan | 15 Jan | Sasmitha, Janitha, Dulanjen |
| ⬜ | Rules and Isolation Forest compared on the held-out fortnight | 16 Jan | 24 Jan | Sasmitha, Janitha |
| ⬜ | R2 priority evaluated on office scenarios | 16 Jan | 24 Jan | Janitha, Sasmitha |
| ⬜ | Dashboard usability sessions, one issue fixed and retested | 12 Jan | 23 Jan | Dulanjen, Janitha, Sasmitha |

## Final delivery

| | Task | Planned start | Deadline | Owner |
|---|---|---|---|---|
| ⬜ | Full regression run and defects fixed | 23 Jan | 28 Jan | Dulanjen, everyone |
| ⬜ | Installation and demo checked on a second laptop | 26 Jan | 29 Jan | Janitha, Sasmitha, Eran, Dulmi |
| ⬜ | Technical documentation, user guide and evidence archive | 19 Dec | 29 Jan | Dulmi, everyone |
| ⬜ | Final report | 23 Jan | 5 Feb | Dulmi, everyone |
| ⬜ | Slides, viva preparation and rehearsal | 30 Jan | 5 Feb | Dulmi, everyone |
| ⬜ | Source code, data and evidence package finalised | 5 Feb | 6 Feb | Dulmi, everyone |
| ⬜ | **Assignment 3:** presentation and live demonstration | 7 Feb | 7 Feb, 18:00 | Everyone |
| ⬜ | **Assignment 2:** final project outputs submitted | 9 Feb | 9 Feb, 18:00 | Everyone |
| ⬜ | **Assignment 4:** individual portfolio with video and slides | | 12 Feb, 18:00 | Each member |
| 🔄 | At least six hours of supervision meetings, recorded in the [meetings log](meetings.md) | 6 Dec | 5 Feb | Eran, everyone |
