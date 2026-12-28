# Employee portal

Employee registration, sign-in, session management and
sign-out have been implemented as part of P3.

The portal supports:

- Employee account registration and account ID validation.
- Duplicate account prevention.
- Argon2id password hashing and verification.
- Employee authentication using Flask-Login.
- Protected employee homepage.
- CSRF-protected registration, sign-in and sign-out.
- Automated authentication and session management tests.

The current registration, sign-in and homepage templates
are temporary functional interfaces for backend testing.
Final frontend styling will be completed separately.

Login event recording, rate limiting, the event outbox
and event delivery are pending implementation.

Run `flask` commands from this folder: `flask run`,
`flask init-db`, `flask routes`.

See [CONTRIBUTING.md](../CONTRIBUTING.md#where-each-task-goes)
for task locations.

Owner: portal lead. Connects to:
[monitoring API](../monitor/README.md) using the
[event format](../docs/event-format.md).