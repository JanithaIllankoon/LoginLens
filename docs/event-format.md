# Login event format

Every login attempt on the employee portal produces one event. The portal sends it to the monitoring API as JSON over HTTPS. This is the contract between the two apps, so change it only with agreement from both sides.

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
| `event_id` | string | UUID v4 created by the portal. Unique per attempt; used to drop duplicates. |
| `account_id` | string | The account the attempt was made against. For usernames that don't exist, send the attempted username so attacks on unknown accounts stay visible. |
| `account_known` | boolean | `true` if `account_id` exists in the portal, `false` otherwise. The monitoring app has no access to `portal.db`, so this is how it knows. Used for the Unknown account flag and the familiarity check. |
| `timestamp` | string | UTC, ISO 8601, ending in `Z`. |
| `result` | string | `success`, `failure` or `rate_limited`. Use `rate_limited` when Flask-Limiter blocks the attempt before the password is checked; the portal's `429` handler must still write the event. R1 counts `failure` and `rate_limited` together. |
| `source` | string | Client IP address. Behind Caddy, read it from `X-Forwarded-For` (Werkzeug `ProxyFix`), not `request.remote_addr`. |

Never include passwords, password hashes, session IDs or tokens in an event.

## Validation

The API rejects an event with `400` if any of these fail. Nothing is stored.

| Field | Check |
|---|---|
| `event_id` | A valid UUID. |
| `account_id` | 1 to 64 characters, no control characters. The portal's username field has the same limit, so a real attempt is never rejected. |
| `account_known` | A JSON boolean. |
| `timestamp` | ISO 8601 ending in `Z`, and no more than 5 minutes in the future. Past timestamps are allowed so that scenarios can be replayed. |
| `result` | One of `success`, `failure` or `rate_limited`. |
| `source` | A valid IPv4 or IPv6 address (`ipaddress.ip_address`). |
| Whole body | Valid JSON, at most 4 KB, no fields other than the six above. |

`account_known` and `rate_limited` were added for the detection rules (see [detection-rules.md](detection-rules.md)). The portal and monitoring API owners still need to agree to them.

The scenario replay script sends events in exactly this format through the same endpoint and token, using each scenario's own timestamps and sources.

## Responses

| Status | Meaning |
|---|---|
| `201 Created` | Event stored. |
| `200 OK` | Duplicate `event_id`; already stored, nothing changed. |
| `400 Bad Request` | Missing or invalid field. |
| `401 Unauthorized` | Missing or wrong service token. |

## Delivery

The portal saves each event in an outbox table before sending it. Failed sends keep a `pending` status with a retry count, so delivery failures are visible and can be retried.

The portal verifies the monitoring app's HTTPS certificate against the CA bundle in `MONITOR_CA_BUNDLE`, not with `verify=False`. The API compares the service token in constant time (`hmac.compare_digest`).
