<p align="center">
  <img src="branding/loginlens-banner.svg" alt="LoginLens: see why an alert fired" width="720">
</p>

# LoginLens

**Design and Evaluation of an Employee Login Security Monitoring System Using Rule-Based Detection and Machine Learning**

LoginLens is the product name. The title above is the formal project title recommended by the supervisor.

**Goal.** Develop and evaluate a prototype that records synthetic employee sign-ins, explains suspicious activity to administrators and compares rule-based detection with an offline Isolation Forest on the same unseen cases.

An employee portal sends every login attempt to a monitoring app. Detection rules look for suspicious patterns, and each alert comes with the reason it fired and the login events behind it on a timeline. The administrator reviews the evidence and records a decision.

> CSG3101 Applied Project, Group 9, Edith Cowan University (2026). Supervisor: Kavindu Yakupitiya.
>
> **Status: design stage.** The documents in `docs/` describe the planned system. The `portal/`, `monitor/`, `ml/`, `scenarios/` and `tests/` folders contain only READMEs so far. There is no runnable code, test suite, saved scenario, fitted model or measured result yet. Features below describe what will be built, not what exists.

## Scope

The [interactive screen preview](docs/supervisor-preview/README.md) shows the proposed employee portal and administrator workflow using fictional data. The [dashboard walkthrough](docs/diagrams/dashboard-preview.png), [high-level architecture](docs/diagrams/high-level-architecture.png), [full system flowchart](docs/diagrams/full-system-flowchart.png) and [viva deliverables](docs/supervisor-preview/viva.md) cover the current three-rule scope.

### Core (committed)

| Component | What it will do |
|---|---|
| **Employee portal** | Test employee registration and sign-in with Argon2id password hashing, session management and rate limiting. Every attempt becomes a login event. Passwords and session secrets never reach the logs. |
| **Monitoring API** | Receives login events as JSON over HTTPS, checks a service token and required fields, stores each event ID once and makes delivery failures visible. |
| **Detection rules R1–R3** | The three rules set by the supervisor: repeated failures on one account (R1), failures across several accounts from one source (R2), and repeated failures followed by a success (R3). Each rule has a defined time window and threshold, and each alert links to its supporting events. See [docs/detection-rules.md](docs/detection-rules.md). |
| **Context-aware priority (R2)** | Uses earlier successful logins from the same source to lower the priority of familiar shared-network activity, while keeping every alert available for review. |
| **Admin dashboard** | Admin-only access, filterable login history, an alert queue, a chronological evidence timeline, and Reviewed or Dismissed decisions saved with the reviewer, time and note. |
| **Offline ML experiment** | One Isolation Forest model, run by a standalone Python script, trained on normal activity and compared with R1–R3 on the same held-out windows of the independent [RBA Login Dataset](docs/datasets.md). The R2 priority is tested on generated office scenarios, because RBA has no shared office. Neither affects the live app. |

### Future work (designed, not built)

Group 9 designed these, but the prototype promises only the scope above, so that everything shown in the viva is built and tested ([D-22](docs/decisions.md#d-22-r4-r5-and-context-flags-become-future-work)). Each is in the Requirements Specification's Future Implementations, with how it would improve LoginLens.

- **R4 Spray, then an unfamiliar success:** would show which password sprays actually got into an account.
- **R5 Success from many sources:** would catch an attacker who already has the password and never fails.
- **Context flags** (unknown account, new source, dormant account, outside working hours): would give the administrator more evidence on each alert.

## How it works

```mermaid
flowchart LR
    E([Employee]) -->|HTTPS| P[Employee portal<br/>Flask]
    P --- PDB[(portal.db<br/>SQLite)]
    P -->|JSON login event<br/>HTTPS + service token| API
    SR[Demo replay<br/>development fixtures only] -->|same API, six fields only| API

    subgraph LIVE[Live system]
        subgraph M[Monitoring app · Flask]
            API[Monitoring API] --> MDB[(monitor.db<br/>SQLite)]
            API --> R[Detection engine<br/>R1–R3]
            R --> PR[R2 priority]
            PR --> MDB
            MDB --> D[Admin dashboard]
        end
    end

    A([Administrator]) -->|HTTPS + admin sign-in| D

    subgraph OFF[Offline evaluation, never in the live path]
        S[(RBA dataset and<br/>generated office scenarios)] --> ML[Evaluation script<br/>rules vs Isolation Forest]
    end
    R -. same rule code, imported .-> ML
```

| Document | Contents |
|---|---|
| [Project Proposal](docs/LoginLens%20Project%20Proposal.docx) ([PDF](docs/LoginLens%20Project%20Proposal.pdf)) | The final proposal, approved by the supervisor on 18 December 2026. This is the version the team builds from ([D-25](docs/decisions.md#d-25-the-supervisor-approved-proposal-is-the-baseline)). |
| [Architecture](docs/architecture.md) | Components, login sequence, data model, security, failure handling ([architecture](docs/diagrams/architecture-diagram.png), [component](docs/diagrams/component-diagram.png) and [deployment](docs/diagrams/deployment-diagram.png) and [use case](docs/diagrams/use-case-diagram.png) diagrams) |
| [Team roles](docs/team-roles.md) ([Word version](docs/LoginLens%20Team%20Roles.docx)) | Members, project roles, development roles (frontend, backend, ML), team capability alignment and who signs off each deliverable |
| [Detection rules](docs/detection-rules.md) | R1–R3, future rules and flags, and the ideas we considered |
| [Login event format](docs/event-format.md) | The contract between the portal and the monitoring API |
| [Deployment and HTTPS demo](docs/deployment.md) | Ports, Caddy setup and how to show the traffic is encrypted and authenticated |
| [Evaluation Plan](docs/LoginLens%20Evaluation%20Plan.docx) | The single evaluation protocol: detection comparison, priority evaluation and dashboard task. Other documents refer to it. |
| [Machine Learning Evaluation](docs/LoginLens%20Machine%20Learning%20Evaluation.docx) | The Isolation Forest method in more detail: implementation steps, training and scoring, data parts, features and the comparison with the rules. Follows the Evaluation Plan. |
| [Datasets](docs/datasets.md) | The public datasets the team prepared, whether each one fits, and how it maps to the event format |
| [Requirements traceability](docs/traceability.md) | Each supervisor requirement mapped to the design and its evidence |
| [Design decisions](docs/decisions.md) | What we chose, what we rejected and why |
| [Meetings and decision log](docs/meetings.md) | Supervision meetings, attendance and dated team decisions |
| [Dashboard screens](docs/diagrams/dashboard-preview.png) | [Interactive preview guide](docs/supervisor-preview/README.md) and [original navigation sketch](docs/diagrams/dashboard-wireframes.drawio) |

## Research questions

These are the supervisor's two questions. They are the questions the project answers.

1. How well do the three rules detect suspicious login activity, and what additional patterns or false alerts does Isolation Forest produce under the same test conditions?
2. Can past login history help prioritise alerts from shared networks while keeping suspicious cases visible for review?

The dashboard evaluation is a usability check of task performance (can an administrator find, explain and save a justified decision without coaching), not a third research question. It does not claim that one interface causes better decisions than another.

## Tech stack

| Area | Technology |
|---|---|
| Frontend | Jinja2, HTML, Bootstrap, JavaScript |
| Backend and database | Python, Flask, SQLite (`sqlite3`), one database per app |
| Networking | REST, JSON, HTTPS, `requests`, Caddy (the team's choice; the brief lists it as one option) |
| Security | Flask-Login, argon2-cffi, Flask-Limiter, Flask-WTF (CSRF protection, a team addition) |
| Machine learning | scikit-learn (Isolation Forest) in a standalone Python script; pandas optional |
| Testing | pytest, Flask test client |

## Repository layout

```
LoginLens/
├── portal/       Employee portal (registration, sign-in, event sending)          planned
├── monitor/      Monitoring API, detection rules, priority and admin dashboard   planned
├── ml/           Offline Isolation Forest evaluation script                      planned
├── scenarios/    Data preparation, priority scenarios and test fixtures         planned
├── tests/        pytest suites for both apps                                     planned
├── docs/         Architecture, event format, evaluation and design notes         drafted
└── branding/     Logo, icons and colour palette                                  done
```

## Getting started

Not available yet. Setup instructions will be written and checked on a second machine once the apps exist. Configuration will be read from environment variables; copy `.env.example` to `.env` and fill in your own values. Never commit `.env`.

## Evidence archive

Generated results are git-ignored (`ml/output/`, databases, model files) so they are not committed by accident. They still have to be handed over. The frozen scenarios, split manifest, run settings, raw outputs and final tables will be kept in an agreed shared archive, linked from here. **Archive location:** the *LoginLens Evidence* folder in the Files of the Group 9 MS Teams channel ([D-23](docs/decisions.md#d-23-remaining-technical-decisions-settled)).

## Milestones

Week numbers follow the supervisor's brief. Each goal is due by the end of its last week; the Project Manager adds calendar dates.

| Weeks | Goal | Target date |
|---|---|---|
| 1–3 | Architecture, event format and ownership agreed. One authenticated event travels from a real portal sign-in to the monitoring database: the attempt, its outbox record and the matching monitor row. | End of Week 3 |
| 4–6 | Three rules and R2 priority implemented. Dashboard shows and records a review for a live alert. Access and delivery checks in place. | End of Week 6 |
| 7–8 | Isolation Forest trained. Both methods evaluated once on the held-out RBA fortnight. Priority evaluation run. Dashboard task run with team testers. | End of Week 8 |
| 9–10 | Integration issues resolved, report completed, viva rehearsed, working prototype demonstrated. | End of Week 10 |

## Team

Group 9 members: Eran (team leader), Dulmi, Janitha, Sasmitha and Dulanjen. Full names, student IDs and courses are in [docs/team-roles.md](docs/team-roles.md#team-members).

Project roles keep the project running and development roles build it. The first name leads; anyone after it helps. Full duties, interface reviewers and who signs off each deliverable are in [docs/team-roles.md](docs/team-roles.md).

| Project role | Members |
|---|---|
| Project Manager | Eran |
| Technical Lead | Janitha, Sasmitha |
| Security Lead | Eran |
| Quality and Testing Lead | Dulanjen |
| Documentation and Presentation Lead | Dulmi |

| Members | Part | Builds |
|---|---|---|
| Janitha (lead), Sasmitha (helps) | Frontend | Every screen in the portal and the dashboard |
| Eran (lead), Dulmi (helps) | Backend (portal and accounts) | Portal logic, sign-in, outbox and sender, dashboard sign-in and roles |
| Dulmi (lead), Eran (helps), Dulanjen (helps) | Backend (API), security, DevOps | Event API, monitor database, Caddy and HTTPS, GitHub Actions |
| Janitha (lead), Sasmitha (helps), Dulanjen (helps) | Backend (detection engine) | Rules R1 to R3, alerts, R2 priority, rule tests |
| Sasmitha (lead), Janitha (helps) | Data and ML | RBA data, Isolation Forest, evaluation and results |

All login data in this project is either generated by the team or taken from a public dataset the supervisor has allowed (for example from Kaggle), with no real personal data. LoginLens is a university prototype and has not been hardened for production use.
