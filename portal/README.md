# Employee portal

The app runs, but registration, sign-in and event delivery are not built yet. [CONTRIBUTING.md](../CONTRIBUTING.md#where-each-task-goes) shows where each task goes.

Run `flask` commands from this folder: `flask run`, `flask init-db`, `flask routes`.

Flask app for test employee registration and sign-in. Hashes passwords with Argon2id, manages sessions, rate-limits repeated attempts, and sends a login event to the monitoring API for every attempt. Backlog retries run outside the sign-in request, so a slow or stopped monitor never delays sign-in.

Owner: portal lead. Connects to: [monitoring API](../monitor/README.md) using the [event format](../docs/event-format.md).
