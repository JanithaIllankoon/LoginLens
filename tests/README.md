# Tests

Run `python -m pytest` from the repository folder. The tests so far cover the app setup: proxy secret, cookie flags, databases and the detection engine shell.

Still to write, with the feature they belong to:

- the API rejects a missing or invalid service token
- a regular employee can't open the admin dashboard
- a repeated event ID creates one stored record, and the same ID with different contents is rejected
- a delivery failure is visible, and sign-in still completes within the agreed deadline
- each rule below, exactly at and just outside its threshold and window, with tied timestamps and an intervening success
