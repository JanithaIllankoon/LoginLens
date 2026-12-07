# Monitoring app

Flask app with its own SQLite database. Contains:

- **Monitoring API**: validates the service token and event fields, stores each event ID once.
- **Detection rules**: three rules with defined time windows and thresholds, each alert linked to its supporting events.
- **Context-aware priority**: lowers the priority of familiar shared-network activity without hiding it.
- **Admin dashboard**: alert queue, evidence timeline and review decisions.

Owners: monitoring API lead, detection lead, dashboard lead.
