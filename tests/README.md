# Tests

Run `python -m pytest` from the repository folder.

On Windows, using the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Current test coverage

The automated tests currently cover:

- Application setup, proxy secret validation and trusted client addresses.
- Session cookie configuration.
- Database initialisation, schema validation and foreign key enforcement.
- Detection engine foundation.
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

Monitoring API tests are located in [test_monitor_events.py](test_monitor_events.py).

## Still to write

- A regular employee cannot open the admin dashboard.
- A delivery failure is visible, and sign-in still completes within the agreed deadline.
- Detection failure recovery, including rerunning pending and failed events without duplicating alerts or evidence.
- Concurrent event submission and end-to-end event delivery.
- Each rule below, exactly at and just outside its threshold and window, with tied timestamps and an intervening success.
