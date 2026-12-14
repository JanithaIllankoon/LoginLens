# Employee portal

Planned. No code yet.

Flask app for test employee registration and sign-in. Hashes passwords with Argon2id, manages sessions, rate-limits repeated attempts, and sends a login event to the monitoring API for every attempt. Backlog retries run outside the sign-in request, so a slow or stopped monitor never delays sign-in.

Owner: portal lead. Connects to: [monitoring API](../monitor/README.md) using the [event format](../docs/event-format.md).
