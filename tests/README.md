# Tests

Run `python -m pytest` from the repository folder.

On Windows, using the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Current test coverage

The automated tests currently cover:

- Dashboard preview navigation, filters, escaping and isolation from stored events ([test_dashboard_layout.py](test_dashboard_layout.py)).
- Real R1 detection through the monitoring API, including threshold behaviour, exact supporting event IDs, Medium priority and successful detection status updates.
- Application setup, proxy secret validation and trusted client addresses.
- Session cookie configuration.
- Database initialisation, schema validation and foreign key enforcement.
- Detection engine and rules R1 to R3, at and around each threshold and window ([test_rules.py](test_rules.py)).
- Monitoring API service-token authentication.
- Six-field JSON event validation.
- UUID version 4 and canonical lowercase formatting.
- IPv4 and IPv6 address validation.
- Known and unknown account events.
- Rate-limited event storage.
- Timestamp validation and future-time boundaries.
- Invalid JSON, duplicate JSON fields and incorrect content types.
- The 4 KB request body size limit.
- Event storage and received timestamps.
- Duplicate event prevention and conflicting event IDs.
- Database error handling and rejection of invalid or unauthorised events.
- Detection processing starts only after the original event has been committed.
- Correct conversion of validated events into detection engine input.
- Successful detection transactions and status updates to `done`.
- Rollback of simulated partial detection writes when detection fails.
- Preservation of the original event and status update to `error` after detection failure.
- Detection failure logging and HTTP `201` responses for successfully stored events.
- Prevention of repeated detection for duplicate and conflicting events.
- Prevention of detection processing for invalid and unauthorised events.
- RBA preparation: field mapping, date split, checksum and repeatable output.
- Fixtures and generated office scenarios: valid events that set off the expected rules.

Monitoring API tests are located in [test_monitor_events.py](test_monitor_events.py).

## Employee portal authentication (P3)

`test_portal_auth.py` covers:

- Argon2id password hashing and verification.
- Random password salts and invalid hashes.
- Employee registration and duplicate account prevention.
- Account ID normalisation and validation.
- Minimum password length enforcement.
- UTC registration timestamps.
- Successful and unsuccessful employee authentication.
- CSRF protection for registration, sign-in and sign-out.
- Authenticated sessions and protected homepage access.
- Sign-out and denial of access after session termination.

Run the portal authentication tests separately using:

`python -m pytest tests/test_portal_auth.py -v`

Tests use temporary databases and fictional employee accounts.

## Detection recovery (A5)

[test_detection_recovery.py](test_detection_recovery.py) covers:

- Recovery of events with `pending` and `error` detection statuses.
- Chronological processing and arrival order for equal timestamps.
- Exclusion of previously completed events.
- Rollback of simulated partial detection writes.
- Preservation of failed events and successful retry after a detection failure.
- Continued processing of other events after an individual failure.
- Automatic detection recovery when the application restarts.
- Compatibility with initial database creation and missing databases.
- Manual CLI recovery and reporting of successful and failed attempts.
- Prevention of concurrent detection processing of the same event.
- Recovery before Flask begins serving requests.
- Prevention of unintended recovery during maintenance commands.

Run the recovery tests separately using:

```bash
python -m pytest tests/test_detection_recovery.py -v
```

These tests use temporary SQLite databases and simulated detection writes. Full alert persistence and recovery integration testing remains dependent on D3.

## Still to write

- A regular employee cannot open the admin dashboard.
- A delivery failure is visible, and sign-in still completes within the agreed deadline.
- Integration testing of detection recovery with real persisted alerts and evidence after D3.
- Concurrent event submission and end-to-end event delivery.
- Saving triggers and alerts, and upgrading an open R1 alert to R3 (D3).
