# Login event format

Every login attempt on the employee portal produces one event. The portal sends it to the monitoring API as JSON over HTTPS. This is the contract between the two apps, so change it only with agreement from both sides.

An event has exactly six fields. Scenario labels, splits and other test metadata are never part of an event: they stay in the offline scenario files.

## Request

```
POST /api/events
Authorization: Bearer <SERVICE_TOKEN>
Content-Type: application/json
```

```json
{
  "event_id": "3f9c2b7e-8d41-4a6f-9b0e-2c5d7a1e4f63",
  "account_id": "emp-0042",
  "account_known": true,
  "timestamp": "2026-12-08T03:15:27Z",
  "result": "failure",
  "source": "203.0.113.25"
}
```

## Fields

| Field | Type | Rules |
|---|---|---|
| `event_id` | string | UUID version 4 created by the portal (`uuid.uuid4()`), in lowercase canonical form. Unique per attempt; used to drop duplicates. |
| `account_id` | string | The account the attempt was made against. For usernames that don't exist, send the attempted username so attacks on unknown accounts stay visible. Normalisation (agreed 14 December 2026): the portal trims leading and trailing spaces and lowercases the username once, before both the account lookup and the event, so `EMP-0042` and `emp-0042` are one account. The API stores the value as received. |
| `account_known` | boolean | `true` if `account_id` exists in the portal, `false` otherwise. The monitoring app has no access to `portal.db`, so this is how it knows. Used by the familiarity check (an unknown account is never familiar). |
| `timestamp` | string | UTC, ISO 8601, ending in `Z`, in whole seconds (`YYYY-MM-DDTHH:MM:SSZ`), so every producer uses the same precision. |
| `result` | string | `success`, `failure` or `rate_limited`. Use `rate_limited` when Flask-Limiter blocks the attempt before the password is checked; the portal's `429` handler must still write the event. R1 counts `failure` and `rate_limited` together. |
| `source` | string | Client IP address. The portal reads `request.remote_addr` **after** the proxy-secret check and Werkzeug's [`ProxyFix(x_for=1)`](https://werkzeug.palletsprojects.com/en/stable/middleware/proxy_fix/) have run. ProxyFix replaces `remote_addr` with the address Caddy put in `X-Forwarded-For`, so the portal never parses that header itself. Authorised demo replay keeps the fixture's own synthetic source. |

Never include passwords, password hashes, session IDs or tokens in an event.

## Validation

The API rejects an event with `400` if any of these fail. Nothing is stored.

| Field | Check |
|---|---|
| `event_id` | A valid UUID, version 4. |
| `account_id` | 1 to 64 characters, no control characters. The portal's username field has the same limit, so a real attempt is never rejected. |
| `account_known` | A JSON boolean. |
| `timestamp` | `YYYY-MM-DDTHH:MM:SSZ`, and no more than 5 minutes in the future. Past timestamps are allowed so that demo fixtures can be replayed. |
| `result` | One of `success`, `failure` or `rate_limited`. |
| `source` | A valid IPv4 or IPv6 address (`ipaddress.ip_address`). |
| Whole body | Valid JSON, at most 4 KB, no fields other than the six above. |

`account_known` and `rate_limited` were added for the detection rules (see [detection-rules.md](detection-rules.md)). `rate_limited`, the UUID version, account normalisation and timestamp precision were agreed on 14 December 2026. The portal and monitoring API leads still need to confirm `account_known`.

The demo replay script sends development fixtures in exactly this format through the same endpoint and token, using each fixture's own timestamps and sources. It sends only the six fields. Labels and split stay in the offline files, and labelled evaluation scenarios are never replayed through the API.

## Responses

| Status | Meaning |
|---|---|
| `201 Created` | Event stored. |
| `200 OK` | Duplicate `event_id` with identical contents; already stored, nothing changed. |
| `400 Bad Request` | Missing or invalid field. |
| `409 Conflict` | The `event_id` is already stored with different contents. Nothing changed. The portal marks it rejected. |
| `401 Unauthorized` | Missing or wrong service token. |

## Delivery

The portal saves each event in an outbox table during sign-in. A separate sender process delivers it, so sign-in never waits for the monitor. Failed sends keep a `pending` status with a retry count, so delivery failures are visible and can be retried.

The API detects a duplicate by looking up the `event_id` explicitly, not by treating every database integrity error as a duplicate. Any other database error returns `500` and the event stays `pending` in the outbox.

The portal verifies the monitoring app's HTTPS certificate against the CA bundle in `MONITOR_CA_BUNDLE`, not with `verify=False`. The API compares the service token in constant time (`hmac.compare_digest`).
