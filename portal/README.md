# Employee portal

Flask app for test employee registration and sign-in. Hashes passwords with Argon2id, manages sessions, rate-limits repeated attempts, and sends a login event to the monitoring API for every attempt.

Owner: portal lead. Connects to: [monitoring API](../monitor/README.md) using the [event format](../docs/event-format.md).
