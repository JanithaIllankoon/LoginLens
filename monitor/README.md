# Monitoring app

Planned. No code yet.

Flask app with its own SQLite database. Will contain:

- **Monitoring API**: validates the service token and event fields, stores each event ID once.
- **Detection rules**: the three required rules (R1–R3) with defined time windows and thresholds, each alert linked to its supporting events. R4, R5 and context flags are optional extensions, built only once the core works.
- **Context-aware priority**: lowers the priority of familiar shared-network R2 activity without hiding it.
- **Admin dashboard**: alert queue, evidence timeline and review decisions.

Owners: monitoring API lead, detection lead, dashboard lead (names in the [README](../README.md#team)).
