<p align="center">
  <img src="branding/loginlens-banner.svg" alt="LoginLens: see why an alert fired" width="720">
</p>

# LoginLens

LoginLens records employee sign-ins, detects suspicious activity and shows administrators why each alert fired. It also compares rule-based detection with a machine learning model (Isolation Forest).

CSG3101 Applied Project, Group 9, Edith Cowan University. Supervisor: Kavindu Yakupitiya.

> **Status:** development started. Both apps run behind HTTPS, but the features are not built yet.

## How it works

1. An employee signs in through the **portal**, which records every attempt.
2. The **monitoring app** receives each attempt over HTTPS and checks it against three rules: repeated failures on one account, failures across several accounts from one source, and failures followed by a success.
3. The administrator opens the alert on the **dashboard**, sees the reason and timeline, and saves a decision.
4. Separately, an **offline experiment** compares the rules with Isolation Forest on a public dataset.

See the [dashboard preview](docs/diagrams/dashboard-preview.png) and the [architecture diagram](docs/diagrams/high-level-architecture.png).

**Built with:** Python, Flask, SQLite, Bootstrap, Caddy, scikit-learn and pytest.

## Getting started

You need [Git](https://git-scm.com), [Python 3.12](https://www.python.org/downloads/) and [Caddy 2](https://caddyserver.com/docs/install). On Windows:

```
winget install Python.Python.3.12
winget install CaddyServer.Caddy
```

Open a new terminal, then run these from the repository folder:

| Step | Windows (PowerShell) | macOS, Linux |
|---|---|---|
| 1. Set up | `py -3.12 scripts/setup.py` | `python3.12 scripts/setup.py` |
| 2. Activate | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| 3. Run everything | `python scripts/dev.py` | `python scripts/dev.py` |
| 4. First time only, in a second terminal while step 3 runs | `caddy trust` | `caddy trust` |

Step 1 installs the packages, writes `.env` with new secrets and creates both databases. Step 4 makes your browser accept Caddy's local certificates. It adds a certificate authority to your computer, and `caddy untrust` removes it.

Open the portal at https://localhost:8444 and the dashboard at https://localhost:8443. Run the tests with `python -m pytest`.

If PowerShell refuses to activate, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

## Folders

| Folder | Contents |
|---|---|
| `portal/` | Employee portal |
| `monitor/` | Event API and admin dashboard, with the rules in `monitor/detection/` |
| `common/` | Security setup, database access and page style used by both apps |
| `ml/`, `scenarios/` | Offline experiment, and test and demo data |
| `tests/` | pytest tests, also run by GitHub Actions on every push |
| `scripts/` | Setup and run scripts |

[CONTRIBUTING.md](CONTRIBUTING.md) shows which file each task belongs in and how to get a change into `main`.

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
