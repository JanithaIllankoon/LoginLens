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
- RBA preparation: field mapping, date split, checksum and repeatable output.
- Fixtures and generated office scenarios: valid events that set off the expected rules.

Monitoring API tests are located in [test_monitor_events.py](test_monitor_events.py).

## Still to write

- A regular employee cannot open the admin dashboard.
- A delivery failure is visible, and sign-in still completes within the agreed deadline.
- Detection integration and failure recovery.
- Concurrent event submission and end-to-end event delivery.
- Each rule below, exactly at and just outside its threshold and window, with tied timestamps and an intervening success.
