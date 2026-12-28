# Tests

Run `python -m pytest` from the repository folder.

The tests cover application setup, proxy security, cookie
security flags, databases and detection engine functionality.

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

## Still to write

- The API rejects a missing or invalid service token.
- A regular employee cannot open the admin dashboard.
- A repeated event ID creates one stored record, and the
  same ID with different contents is rejected.
- A delivery failure is visible, and sign-in still completes
  within the agreed deadline.
- Each rule is tested below, exactly at and just outside
  its threshold and window, with tied timestamps and an
  intervening success.