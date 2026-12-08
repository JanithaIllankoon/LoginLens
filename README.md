<p align="center">
  <img src="branding/loginlens-banner.svg" alt="LoginLens: see why an alert fired" width="720">
</p>

# LoginLens

**Employee login security monitoring with explainable alerts.**

LoginLens watches employee sign-ins and helps an administrator decide whether a suspicious login needs action. An employee portal sends every login attempt to a monitoring app. Detection rules look for suspicious patterns, and each alert comes with the reason it fired and the login events behind it on a timeline. The administrator reviews the evidence and records a decision.

> CSG3101 Applied Project, Group 9, Edith Cowan University (2026). Status: in development.

## Features

| Component | What it does |
|---|---|
| **Employee portal** | Test employee registration and sign-in with Argon2id password hashing, session management and rate limiting. Every attempt becomes a login event. Passwords and session secrets never reach the logs. |
| **Monitoring API** | Receives login events as JSON over HTTPS, checks a service token and required fields, stores each event ID once and makes delivery failures visible. |
| **Detection rules** | Five rules: repeated failures on one account, failures across several accounts from one source, and repeated failures followed by a success, plus two of our own: a password spray followed by an unfamiliar success, and successful sign-ins from several sources at once. Each rule has a defined time window and threshold, each alert links to its supporting events, and context flags (outside working hours, dormant account, unknown account, new source) add evidence. See [docs/detection-rules.md](docs/detection-rules.md). |
| **Context-aware priority** | Uses earlier successful logins from the same source to lower the priority of familiar shared-network activity, while keeping every alert available for review. |
| **Admin dashboard** | Admin-only access, filterable login history, an alert queue, a chronological evidence timeline, and Reviewed or Dismissed decisions saved with the reviewer, time and note. |
| **Offline ML experiment** | An Isolation Forest model trained on synthetic normal activity and scored against the rules on the same held-out scenarios (precision, recall, false alerts, missed detections). |

## How it works

```mermaid
flowchart LR
    E([Employee]) -->|HTTPS| P[Employee portal<br/>Flask]
    P --- PDB[(portal.db)]
    P -->|JSON login event<br/>HTTPS + service token| API
    SR[Scenario replay] -->|same API| API

    subgraph M[Monitoring app · Flask]
        API[Monitoring API] --> MDB[(monitor.db)]
        API --> R[Detection engine<br/>R1 to R5]
        R --> PR[Priority and context flags]
        PR --> MDB
        MDB --> D[Admin dashboard]
    end

    A([Administrator]) -->|HTTPS + admin sign-in| D
    S[(Synthetic scenarios)] --> SR
    S -.-> ML[Offline evaluation<br/>rules vs Isolation Forest]
    R -. same rule code .-> ML
```

| Document | Contents |
|---|---|
| [Architecture](docs/architecture.md) | Components, login sequence, data model, security, failure handling ([architecture](docs/diagrams/architecture-diagram.png), [component](docs/diagrams/component-diagram.png) and [deployment](docs/diagrams/deployment-diagram.png) diagrams) |
| [Detection rules](docs/detection-rules.md) | R1 to R5, context flags, and the ideas we considered |
| [Login event format](docs/event-format.md) | The contract between the portal and the monitoring API |
| [Deployment and HTTPS demo](docs/deployment.md) | Ports, Caddy setup and how to show the traffic is encrypted |
| [Requirements traceability](docs/traceability.md) | Each supervisor requirement mapped to the design and its evidence |
| [Design decisions](docs/decisions.md) | What we chose, what we rejected and why |
| [Dashboard wireframes](docs/diagrams/dashboard-wireframes.png) | Admin dashboard screens and navigation ([draw.io source](docs/diagrams/dashboard-wireframes.drawio)) |

## Research questions

1. How well do the three rules detect suspicious login activity, and what additional patterns or false alerts does Isolation Forest produce under the same test conditions?
2. Can past login history help prioritise alerts from shared networks while keeping suspicious cases visible for review?

## Tech stack

| Area | Technology |
|---|---|
| Frontend | Jinja2, HTML, Bootstrap, JavaScript (Chart.js optional) |
| Backend and database | Python, Flask, SQLite (`sqlite3`), one database per app |
| Networking | REST, JSON, HTTPS, `requests`, Caddy |
| Security | Flask-Login, argon2-cffi, Flask-Limiter, Flask-WTF (CSRF protection) |
| Machine learning | scikit-learn (Isolation Forest) |
| Testing | pytest, Flask test client |

## Repository layout

```
LoginLens/
├── portal/       Employee portal (registration, sign-in, event sending)
├── monitor/      Monitoring API, detection rules, priority and admin dashboard
├── ml/           Offline Isolation Forest experiment and evaluation
├── scenarios/    Labelled synthetic login scenarios
├── tests/        pytest suites for both apps
├── docs/         Architecture, event format and design notes
└── branding/     Logo, icons and colour palette
```

## Getting started

Setup instructions will be added as the portal and monitoring app are built. Configuration is read from environment variables; copy `.env.example` to `.env` and fill in your own values. Never commit `.env`.

## Milestones

| Weeks | Goal |
|---|---|
| 1–3 | Architecture, event format and ownership agreed. One event travels from the portal to the monitoring database over the authenticated connection. |
| 4–6 | Three rules implemented. Dashboard shows and records a review for a live alert. Access and delivery checks in place. |
| 7–8 | Isolation Forest trained. Both methods evaluated on held-out scenarios. Priority and usability evaluations run. |
| 9–10 | Integration issues resolved, report completed, working prototype demonstrated. |

## Team

| Area | Responsibility |
|---|---|
| Portal | Employee portal, authentication and session handling |
| Monitoring API | Event API, HTTPS setup and event storage |
| Detection | Detection rules, event correlation, alert generation and prioritisation |
| Dashboard | Dashboard, investigation timeline and review workflow |
| Data and ML | Synthetic data, ML experiment and results analysis |

All login data in this project is synthetic. LoginLens is a university prototype and has not been hardened for production use.
