# Team roles

Group 9 has five members. Each member holds **one project role** and **one technical area**, the way earlier CSG3101 groups combined them (for example "Project Manager / Portal Lead"). Everyone writes code, as the unit asks: technical work is never left to one person, and nobody does only management.

Names are added once the team agrees who takes what. The [assignment table](#who-does-what) is what the proposal's *Team Capability Alignment* section is built from (role, course and the course learning outcomes each person's tasks match).

## Project roles

These keep the project running. Each role has a backup who covers it during assessment weeks or absence.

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
- **Viva.** Each member presents and answers questions on their own technical area.

## Technical areas

Each area has one lead who builds it and one interface reviewer from a connecting area, so every connection between parts is checked from both sides. Task IDs are from the Implementation Plan.

| Area | What it covers | Tasks | Interface reviewer | Workload |
|---|---|---|---|---|
| **Portal** | Employee registration, sign-in and sign-out, password hashing, rate limiting, login events and the outbox sender | P1 to P8 | Monitoring API lead | Medium |
| **Monitoring API** | Event API, service token, field checks, duplicate handling, event storage, Caddy and HTTPS | A1 to A4, with I1 (HTTPS) | Portal lead, Detection lead | Medium |
| **Detection** | Rules R1 to R3, escalation, alerts and evidence, the R2 priority, rule tests and threshold selection | D1 to D4, D7, D8 | Monitoring API lead, Dashboard lead | High |
| **Dashboard** | Admin sign-in and roles, alert queue, alert detail and timeline, login history, review decisions, the dashboard task | B1 to B8 | Detection lead | Medium to high |
| **Data and ML** | RBA data preparation, office scenario generator, Isolation Forest, rules-versus-model comparison, priority evaluation, results tables | M1 to M7 | Detection lead | High |

## Suggested pairing

A pairing that balances the load: the heaviest technical areas go with the lighter project roles, and each role sits next to the work it depends on most. The team can swap freely, as long as each member keeps one role and one area.

| Project role | Technical area | Why it fits |
|---|---|---|
| Project Manager | Portal | The portal is a well-defined area, which leaves time for coordination, meetings and reports. |
| Technical Lead | Dashboard | The dashboard is where every part comes together in the demo, and its lead already needs the whole design in view. |
| Security Lead | Monitoring API | Most security requirements (HTTPS, token, proxy secret, input checks) live in the API and Caddy setup. |
| Quality and Testing Lead | Detection | The rules need the most careful tests (below, at and just over each threshold), so the testing lead builds them with testing in mind. |
| Documentation and Presentation Lead | Data and ML | The evaluation results are the largest part of the final report, so their author is best placed to write it up. Each member still drafts the report sections for their own area. |

## Who does what

To be filled in when the team agrees.

| Member | Course | Project role | Technical area | Backup for | Interface reviewer for |
|---|---|---|---|---|---|
| To be confirmed | | Project Manager | Portal | Technical Lead | Monitoring API |
| To be confirmed | | Technical Lead | Dashboard | Project Manager | Detection |
| To be confirmed | | Security Lead | Monitoring API | Quality and Testing Lead | Portal, Detection |
| To be confirmed | | Quality and Testing Lead | Detection | Security Lead | Monitoring API, Dashboard, Data and ML |
| To be confirmed | | Documentation and Presentation Lead | Data and ML | Project Manager (reports) | |

For the proposal, add each member's course and the course learning outcomes their tasks match.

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

Each technical area lead is responsible (**R**) for building and testing their own area. The table covers who is accountable for each deliverable as a whole.
