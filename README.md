<p align="center">
  <img src="branding/loginlens-banner.svg" alt="LoginLens: see why an alert fired" width="720">
</p>

# LoginLens

LoginLens records employee sign-ins, detects suspicious activity and shows administrators why each alert fired. It also compares rule-based detection with a machine learning model (Isolation Forest).

CSG3101 Applied Project, Group 9, Edith Cowan University. Supervisor: Kavindu Yakupitiya.

> **Status:** design finished, development starting. There is no runnable code yet.

## How it works

1. An employee signs in through the **portal**, which records every attempt.
2. The **monitoring app** receives each attempt over HTTPS and checks it against three rules: repeated failures on one account, failures across several accounts from one source, and failures followed by a success.
3. The administrator opens the alert on the **dashboard**, sees the reason and timeline, and saves a decision.
4. Separately, an **offline experiment** compares the rules with Isolation Forest on a public dataset.

See the [dashboard preview](docs/diagrams/dashboard-preview.png) and the [architecture diagram](docs/diagrams/high-level-architecture.png).

**Built with:** Python, Flask, SQLite, Bootstrap, Caddy, scikit-learn and pytest.

## Milestones

✅ done · ⬜ to do. Every task, with its dates and owners, is in the [progress checklist](docs/progress.md).

| | Milestone | Deadline |
|---|---|---|
| ✅ | **Assignment 1:** project proposal | 18 Dec 2026 |
| ⬜ | First sign-in event stored by the monitoring app | 28 Dec 2026 |
| ⬜ | Alert investigated and review saved on the dashboard | 15 Jan 2027 |
| ⬜ | Rules and Isolation Forest compared | 24 Jan 2027 |
| ⬜ | Final acceptance review with the supervisor | 29 Jan 2027 |
| ⬜ | **Assignment 3:** presentation and demonstration | 7 Feb 2027 |
| ⬜ | **Assignment 2:** final project outputs | 9 Feb 2027 |
| ⬜ | **Assignment 4:** individual portfolio | 12 Feb 2027 |

## Documents

| Topic | Files |
|---|---|
| Proposal | [Submitted version](docs/proposal/submitted/) · [Team draft](docs/proposal/draft/) |
| Plans | [Requirements](docs/LoginLens%20Requirements%20Specification.docx) · [Implementation](docs/LoginLens%20Implementation%20Plan.docx) · [Evaluation](docs/LoginLens%20Evaluation%20Plan.docx) · [Machine learning](docs/LoginLens%20Machine%20Learning%20Evaluation.docx) |
| Design | [Architecture](docs/architecture.md) · [Detection rules](docs/detection-rules.md) · [Event format](docs/event-format.md) · [Deployment](docs/deployment.md) · [Datasets](docs/datasets.md) |
| Records | [Decisions](docs/decisions.md) · [Meetings](docs/meetings.md) · [Requirements traceability](docs/traceability.md) |

Test results will be kept in the *LoginLens Evidence* folder in the Group 9 MS Teams files.

## Team

| Member | Main role | Builds |
|---|---|---|
| Eran (team leader) | Project Manager, Security Lead | Portal and accounts |
| Janitha | Technical Lead | Frontend and detection rules |
| Sasmitha | Technical Lead (support) | Data and machine learning |
| Dulmi | Documentation and Presentation Lead | Monitoring API and HTTPS |
| Dulanjen | Quality and Testing Lead | Testing, API and detection support |

Full responsibilities are in [team roles](docs/team-roles.md).

All login data is generated or from a public dataset. LoginLens is a university prototype, not a production system.
