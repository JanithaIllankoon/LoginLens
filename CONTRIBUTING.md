# Contributing

How Group 9 works on this repository. Setup is in the [README](README.md#getting-started).

## Adding a feature

1. Take one task from the Implementation Plan (P3, A2, D2 ...). Each task has one owner ([team roles](docs/team-roles.md)).
2. Branch from an up-to-date `main`:

   ```
   git switch main
   git pull
   git switch -c feature/portal-sign-in
   ```

3. Build it in the file listed below, with its tests in `tests/`.
4. Run `python -m pytest`.
5. Push and open a pull request into `main`. Someone who did not write it reviews it.

Commit messages are one short lowercase line, for example `added portal registration`.

## Where each task goes

| Task | What | File |
|---|---|---|
| P3, P4, P6, P8 | Accounts, sign-in, login events, rate limiting | `portal/auth.py`, `portal/templates/portal/` |
| P5, P7 | Outbox, sender, `flask outbox` commands | `portal/outbox.py` |
| A2, A3 | Event API, store then detect | `monitor/events.py` |
| A5 | `flask detection rerun` | `monitor/rerun.py` |
| B1 | Dashboard accounts, sign-in, admin check | `monitor/auth.py` |
| B2 | Dashboard layout | `monitor/templates/monitor/layout.html`, `common/static/loginlens.css` |
| B3 to B6 | Alert queue, detail, review form, login history | `monitor/dashboard.py`, `monitor/templates/monitor/` |
| D2 | Rules R1 to R3 | `monitor/detection/rules.py` |
| D3, D4 | Alerts, R2 priority | `monitor/detection/engine.py` |
| D8 | Frozen thresholds | `monitor/detection/config.py` |
| M1, M2 | Data preparation, fixtures, demo replay | `scenarios/` |
| M3 to M6 | Isolation Forest and scoring | `ml/` |

If a file gets long, split it. Commands and pages that are not built yet say so and name their task.

## Things to know

- **Database.** Use `get_db()` from `common/db.py`. To change a table, edit `schema.sql` and the [data model](docs/architecture.md#data-model) together, because a test compares them. Then everyone runs `flask init-db --reset`, which deletes their local data.
- **Event format, schemas and `run(event, conn)`** connect different people's work. Change them only when both sides agree.
- **Detection has no Flask imports.** The offline experiment uses the same code. A test checks this.
- **Forms** need `{{ csrf_token() }}` in a hidden `csrf_token` field, or they get a `400`.
- **Text from events** may come from an attacker. Never use `|safe` or `Markup` on it.
- **New package?** Add it with its exact version to that app's `requirements.txt`.
- **Tests** get `portal_client` and `monitor_client` from `tests/conftest.py`. They already send Caddy's headers. Use `https://localhost` as `base_url` when a test needs cookies, because the cookies are `Secure`.
- **Never commit** `.env`, databases or certificates.
