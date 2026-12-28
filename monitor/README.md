# Monitoring app

The monitoring application runs, and the event API (A2) has been implemented, tested and merged. Rules R1 to R3 have been implemented, tested and merged into main. Detection integration (A3) has been implemented and locally tested. Detection recovery (A5), alert persistence (D3), context-aware priority (D4) and administrator dashboard functionality are still under development.

[CONTRIBUTING.md](../CONTRIBUTING.md#where-each-task-goes) shows where each task goes.

Run `flask` commands from this folder: `flask run`, `flask init-db`, `flask routes`.

The Flask application uses its own SQLite database.

## Implemented functionality

### Dashboard layout (B2)

Open `/` for the alert queue or `/history` for login history through the monitoring app's Caddy address. The layout uses fictional examples from the supervisor walkthrough on 15 December 2026. Use the filters or follow a queue row's arrow to see login attempts from that source. Show All clears the filters.

The dashboard applies Stoa to the LoginLens branding. Priority, review status and login results use solid pills with a dot and a text label. Other controls stay square. The info button beside each heading explains the view.

Both pages use [layout.html](templates/monitor/layout.html). The sidebar shows the pending count and a preview notice. B1 will supply the account and sign-out controls in the `account` block. Require the admin check on both routes before replacing [dashboard_preview.py](dashboard_preview.py) with database queries in B3 and B6. The preview never reads the monitoring database.

### Monitoring API (A2)

- Receives login events through `POST /api/events`.
- Authenticates requests using the configured service token.
- Validates the six event fields according to [event-format.md](../docs/event-format.md).
- Enforces canonical lowercase UUID version 4 formatting.
- Rejects requests exceeding 4 KB with HTTP `400`.
- Stores valid events with a received timestamp and initial detection status of `pending`.
- Prevents duplicate event storage.
- Rejects conflicting event IDs.
- Handles database errors without exposing internal error details.

### Detection integration (A3)

- Commits each newly received event before running detection.
- Converts the validated event into a `LoginEvent` object and calls the existing detection engine.
- Runs detection within a separate database transaction.
- Commits successful detection writes together with updating the event status to `done`.
- Rolls back partial detection writes if detection fails.
- Preserves the original stored event, marks failed detection as `error` and logs the event ID.
- Returns HTTP `201` when the event has been stored, even if detection fails.
- Prevents duplicate, conflicting, invalid and unauthorised requests from triggering additional detection processing.

Automated API and detection integration tests are available in [test_monitor_events.py](../tests/test_monitor_events.py).

### Detection rules (D2)

- Rules R1 to R3 are implemented and tested in [rules.py](detection/rules.py), with their settings in [config.py](detection/config.py).
- The monitoring API calls the detection engine for newly stored events through A3.
- Rule findings are not yet persisted as alerts; this will be implemented in D3.
- R4, R5 and context flags are future work, not part of the prototype.

## Remaining functionality

- **API reliability and integration testing (A4):** Remaining concurrent submission and end-to-end delivery tests.
- **Detection failure recovery (A5):** Recover and rerun pending or failed detection.
- **Alerts (D3):** Save each trigger and alert with its supporting events, and upgrade an open R1 alert to R3.
- **Context-aware priority:** Lowers the priority of familiar shared-network R2 activity without hiding it.
- **Admin dashboard:** Sign-in and roles (B1), live queue and history (B3, B6), evidence timeline (B4) and review decisions (B5).

Owners: monitoring API lead, detection lead, dashboard lead (names in the [README](../README.md#team)).
