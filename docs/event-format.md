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
| `timestamp` | string | UTC, ISO 8601, ending in `Z`. |
| `result` | string | `success` or `failure`. Proposed: `rate_limited` for attempts blocked by the rate limiter. |
| `source` | string | Client IP address. Behind Caddy, read it from `X-Forwarded-For` (Werkzeug `ProxyFix`), not `request.remote_addr`. |

Never include passwords, password hashes, session IDs or tokens in an event.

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
