# Monitoring app

The app runs, but the API, rules and dashboard are not built yet. [CONTRIBUTING.md](../CONTRIBUTING.md#where-each-task-goes) shows where each task goes.

Run `flask` commands from this folder: `flask run`, `flask init-db`, `flask routes`.

Flask app with its own SQLite database. Will contain:

- **Monitoring API**: validates the service token and event fields, stores each event ID once.
- **Detection rules**: the three required rules (R1–R3) with defined time windows and thresholds, each alert linked to its supporting events. R4, R5 and context flags are future work, not part of the prototype.
- **Context-aware priority**: lowers the priority of familiar shared-network R2 activity without hiding it.
- **Admin dashboard**: alert queue, evidence timeline and review decisions.

Owners: monitoring API lead, detection lead, dashboard lead (names in the [README](../README.md#team)).
