# Monitoring app

The monitoring application runs, and the event API (A2) has been implemented and locally tested. Detection engine integration, detection rules and administrator dashboard functionality are still under development.

[CONTRIBUTING.md](../CONTRIBUTING.md#where-each-task-goes) shows where each task goes.

Run `flask` commands from this folder: `flask run`, `flask init-db`, `flask routes`.

The Flask application uses its own SQLite database.

## Implemented functionality

### Monitoring API (A2)

- Receives login events through `POST /api/events`.
- Authenticates requests using the configured service token.
- Validates the six event fields according to [event-format.md](../docs/event-format.md).
- Enforces canonical lowercase UUID version 4 formatting.
- Rejects requests exceeding 4 KB with HTTP `400`.
- Stores valid events with a received timestamp and pending detection status.
- Prevents duplicate event storage.
- Rejects conflicting event IDs.
- Handles database errors without exposing internal error details.

Automated API tests are available in [test_monitor_events.py](../tests/test_monitor_events.py).

## Remaining functionality

- **Detection integration (A3):** Run detection after storing an event.
- **Detection failure recovery (A5):** Recover and rerun pending or failed detection.
- **Detection rules:** The three required rules (R1–R3) with defined time windows and thresholds, each alert linked to its supporting events. R4, R5 and context flags are future work, not part of the prototype.
- **Context-aware priority:** Lowers the priority of familiar shared-network R2 activity without hiding it.
- **Admin dashboard:** Alert queue, evidence timeline and review decisions.

Owners: monitoring API lead, detection lead, dashboard lead (names in the [README](../README.md#team)).
