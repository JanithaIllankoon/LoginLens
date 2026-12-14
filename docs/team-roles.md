# Team roles

Group 9 has five members. The work is split into **project roles**, which keep the project running, and **development roles**, which build the system, the way earlier CSG3101 groups combined them (for example "Project Manager / Backend Developer"). A role can have two or three people; the first name listed leads it and the others help. Everyone writes code, as the unit asks: technical work is never left to one person, and nobody does only management.

The members are listed below, and [who does what](#who-does-what) shows the roles filled so far. A Word version for the proposal and the Project Management Reports is [LoginLens Team Roles.docx](LoginLens%20Team%20Roles.docx); when roles change, update both. The [assignment table](#who-does-what) is what the proposal's *Team Capability Alignment* section is built from (role, course and the course learning outcomes each person's tasks match).

## Team members

| Name | Course | Note |
|---|---|---|
| Eran | Cyber Security | Team leader |
| Dulanjen | Computer Science, majoring in Cybersecurity | |
| Janitha | Software Engineering | |
| Dulmi | Computer Science, majoring in Cybersecurity | |
| Sasmitha | Software Engineering | |

## Project roles

These keep the project running. Each role has someone who covers it during assessment weeks or absence.

| Role | Responsible for | Owns these deliverables |
|---|---|---|
| **Project Manager** | Plans the schedule and milestones, keeps the project tracker up to date, shares out tasks evenly, chairs team meetings, is the main contact with the supervisor and unit coordinator, books supervision meetings (at least six hours over the semester), watches risks and raises problems early. | Project schedule (Gantt chart), project tracker, risk register, Project Management Reports, signed group contract, supervisor meeting records |
| **Technical Lead** (architecture and integration) | Owns the overall design and the event format between the two apps, sets up the GitHub repository, branch rules and code reviews, makes sure the pieces fit together, and keeps the demo machine working. Settles technical disagreements, or takes them to the team. | Architecture documents and diagrams, event format, integration tasks (I1 to I7), the one-run Week 10 demo |
| **Security Lead** | Owns the security requirements (NFR1 to NFR8): HTTPS with Caddy, the service token, the proxy secret, password hashing, session cookies, CSRF and output escaping. Reviews every pull request that touches security, and runs the security checks before each milestone. | Security section of the architecture, HTTPS and encryption demo, security test results |
| **Quality and Testing Lead** | Sets how testing is done, keeps the GitHub Actions test run passing, checks that every requirement has evidence in the [traceability table](traceability.md), and runs acceptance checks before each demo. Organises the dashboard task sessions (D-18) but does not take part as a tester if they built or prepared any of it. | Test plan, test results, traceability evidence, acceptance checklist |
| **Documentation and Presentation Lead** | Keeps every document consistent in wording, numbering and style ([BRAND.md](../branding/BRAND.md)), manages references, puts together the final report from each member's sections, and prepares the slides and the viva run-through. | Final report, presentation slides, evidence archive, document version history |

**Shared by everyone, whatever their role:**

- **Meeting minutes rotate.** As the group contract says, members take turns taking minutes. Minutes record who attended, what was agreed, who was given which task and by when, and what was finished since the last meeting. They are kept in the [meetings log](meetings.md).
- **Contribution log.** Each member keeps a record of their own work, the sources they used, and the problems they solved and how, for the individual parts of the assessment.
- **Code review.** Every pull request is reviewed by one other member before it is merged.
- **Communication.** MS Teams for chat and files, ECU email for anything formal. No side channels.
- **Viva.** Each member presents and answers questions on their own development work.

## Development roles

The build is split by layer: one frontend developer, three backend developers (each with their own part of the server side) and one ML engineer. Security and DevOps work sits with the backend developer who runs the HTTPS setup. Task IDs are from the Implementation Plan.

| Development role | Layer | What they build | Tasks | Workload |
|---|---|---|---|---|
| **Frontend Developer** | Frontend | Every screen in both apps: portal register, sign-in and home pages; dashboard layout, alert queue, alert detail and timeline, login history and review form; the Flask views that render them; styling to [BRAND.md](../branding/BRAND.md), accessibility and output escaping | Portal pages (with P3), B2 to B7 | Medium to high |
| **Backend Developer (Portal and Accounts)** | Backend | Portal app and database, registration and sign-in logic, password hashing, sessions, rate limiting, login events, the outbox and its sender, outbox commands, CSRF; dashboard sign-in, roles and the create-admin command | P1 to P8, B1 | Medium |
| **Backend Developer (API, Security and DevOps)** | Backend, security, DevOps | Monitoring app and database, the event API (token, field checks, duplicates), store-then-detect, detection rerun; Caddy and HTTPS certificates; GitHub Actions; encryption evidence | A1 to A5, I1, I3, I5 | Medium to high |
| **Backend Developer (Detection Engine)** | Backend | The detection engine with no Flask imports, rules R1 to R3, alerts and evidence links, escalation, the R2 priority, rule tests, threshold selection and freeze | D1 to D4, D7, D8 | High |
| **ML Engineer** | Data and ML | RBA data preparation, demo fixtures and replay, office scenario generator, five-minute windows and features, Isolation Forest, scoring rules and model, priority evaluation, results analysis | M1 to M7 | High |

Joint work: the first event transfer (I2) is run by the portal and API backend developers together. The demo script (I4) and setup instructions (I6) belong to the Technical Lead; the evidence archive (I7) to the Documentation Lead.

### By layer

The same work seen by layer, so every layer has a clear owner:

| Layer | What it includes | Owner |
|---|---|---|
| Frontend | Jinja2 templates, Bootstrap and the override stylesheet, page views, forms, accessibility (NFR16), escaping (NFR6) | Frontend Developer |
| Backend | Flask apps, authentication, outbox and sender, event API, detection engine | The three backend developers, each for their own part |
| Database | `portal.db` schema (P2); `monitor.db` schema (A1), agreed with the detection and frontend developers (DP2) | Portal and API backend developers |
| ML and data | RBA preparation, scenarios, fixtures, Isolation Forest, evaluation scripts | ML Engineer |
| Security | HTTPS, token, proxy secret, hashing, cookies, CSRF, escaping review | Security Lead, with each developer for their own code |
| DevOps | Caddy, certificates, GitHub Actions, demo machine setup | Backend Developer (API, Security and DevOps) |
| Testing | Each developer tests their own code; the Quality and Testing Lead sets the test plan and keeps the test run passing | Everyone, led by the Quality and Testing Lead |

### Interface reviewers

Each connection between two parts is checked from both sides, by someone who did not build it. Where the same people work on both sides, the check goes to another member ([how shared roles work](#how-shared-roles-work)).

| Development role | Checks the interface with |
|---|---|
| Frontend Developer | Detection Engine (alert record and explanation format, DP8); Portal and Accounts (portal forms) |
| Backend Developer (Portal and Accounts) | API, Security and DevOps (event format and transfer) |
| Backend Developer (API, Security and DevOps) | Portal and Accounts; Detection Engine (engine interface, DP7) |
| Backend Developer (Detection Engine) | API, Security and DevOps; Frontend; ML Engineer |
| ML Engineer | Detection Engine (shared engine used offline) |

## Who does what

The first name in each row leads the role; anyone after it helps. Blank rows are still to be agreed. How the work is shared inside a role is in [How shared roles work](#how-shared-roles-work).

**Project roles**

| Project role | Members |
|---|---|
| Project Manager | Eran |
| Technical Lead | Janitha |
| Security Lead | |
| Quality and Testing Lead | |
| Documentation and Presentation Lead | |

**Development roles**

| Development role | Members |
|---|---|
| Frontend Developer | Janitha, Sasmitha |
| Backend Developer (Portal and Accounts) | Eran, Dulmi |
| Backend Developer (API, Security and DevOps) | Dulmi, Eran, Dulanjen |
| Backend Developer (Detection Engine) | Janitha, Sasmitha, Dulanjen |
| ML Engineer | Sasmitha, Janitha |

For the proposal, each member's title combines their roles, for example "Project Manager / Backend Developer (Portal and Accounts)". Add the course learning outcomes each member's tasks match; student IDs and courses are in [Team members](#team-members).

## How shared roles work

Most roles have two or three people. These rules keep shared work from overlapping and keep every person's contribution visible.

- **One owner per task.** Every task in the Implementation Plan (P1, D2, M4 and so on) has exactly one owner, recorded in the plan's Owner column, in the project tracker and on its GitHub issue. Others may pair on it, but the owner answers for it from build to tests. Two people never build the same thing separately, which the unit warns against.
- **What the lead does.** At the start of each phase, the lead proposes how the role's tasks are shared out so the load is even, and the team confirms it at the next meeting. The lead keeps the role's parts consistent (one approach, one code style, the agreed interfaces), checks the role's work is finished and tested before each milestone, and reports progress to the Project Manager. The lead does not have to do the most work.
- **What helpers do.** Own the tasks they are given, from code to tests, and raise problems with the lead early.
- **Independent checks.** Every pull request is reviewed by a member who did not write it. An interface check is done by someone who did not build either side. For example, Janitha and Sasmitha are on both Frontend and Detection, so the alert format between them (DP8) is checked by Eran or Dulmi.
- **Credit.** Each person commits their own work and is assigned their own issues. When two people pair on a task, the commit carries a `Co-authored-by` line so both are credited. Everyone keeps their own contribution log, including for work inside a shared role, and the final report lists each member's tasks.
- **Changes.** If someone is overloaded or unavailable, the lead moves tasks to another member of the role, and the change is recorded in the minutes and the tracker.

## Who is responsible for each deliverable

**R** does the work, **A** signs it off (one person), **C** is consulted, **I** is kept informed. "All" means every member contributes their own part.

| Deliverable | Project Manager | Technical Lead | Security Lead | Quality and Testing Lead | Documentation Lead |
|---|---|---|---|---|---|
| Project proposal and group contract | A, R | C | C | C | R |
| Schedule, tracker and Project Management Reports | A, R | I | I | I | C |
| Architecture, event format and diagrams | I | A, R | C | C | C |
| Working portal and monitoring app | R | A, R | R | R | R |
| Security controls and HTTPS demo | I | C | A, R | C | I |
| Tests, CI and traceability evidence | I | C | C | A, R | I |
| Offline evaluation results | I | C | I | C | A, R |
| Dashboard task sessions | C | I | I | A, R | I |
| Final report | C | C | C | C | A, R |
| Presentation and viva | R | R | R | R | A, R |

Each developer is responsible (**R**) for building and testing their own part. The table covers who is accountable for each deliverable as a whole.
