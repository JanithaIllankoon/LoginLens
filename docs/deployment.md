# Deployment and HTTPS demo

This is how LoginLens runs for development and the Week 10 demo, and how we show that traffic between the two apps is encrypted and authenticated. The supervisor's brief asks for "a documented way to demonstrate encrypted communication between the Flask applications"; this page is that.

The brief names Caddy as one option for HTTPS. Using it is the team's implementation choice (see [D-07](decisions.md#d-07-caddy-for-https)). The `Caddyfile` and both apps run. The event sender and the demos below are not built yet.

**The one-machine layout below is the assessed path.** All demo evidence is captured on it.

## Layout on one machine

![LoginLens deployment diagram](diagrams/deployment-diagram.png)

| Process | Listens on | Reached by |
|---|---|---|
| Employee portal (Flask) | `127.0.0.1:5001` | Caddy (requests without the proxy secret are refused) |
| Monitoring app (Flask) | `127.0.0.1:5002` | Caddy (requests without the proxy secret are refused) |
| Caddy | `https://localhost:8444` → portal, `https://localhost:8443` → monitor | Browsers, the portal's event sender, the scenario replay script |

Both Flask apps bind to `127.0.0.1`, never `0.0.0.0`, so other machines cannot reach them. Loopback alone does not make Caddy the only caller: any program on the same machine can still connect to ports 5001 and 5002. So Caddy adds a secret `X-LoginLens-Proxy` header to every request it forwards, and both apps refuse any request without it. A local program that skips Caddy cannot skip TLS or send a forged `X-Forwarded-For` header.

```
Browser ──HTTPS──► Caddy :8444 ──HTTP on loopback──► portal 127.0.0.1:5001
                                                         │
                                                         │ event over HTTPS, service token,
                                                         │ certificate checked against MONITOR_CA_BUNDLE
                                                         ▼
Browser ──HTTPS──► Caddy :8443 ──HTTP on loopback──► monitor 127.0.0.1:5002
```

Exactly two hops are plain HTTP: Caddy :8444 → portal `127.0.0.1:5001`, and Caddy :8443 → monitor `127.0.0.1:5002`. Both stay on the loopback interface and never leave the machine. Every other connection, including the portal's outbox sender posting events to `https://localhost:8443`, uses TLS with certificate verification.

## Caddy configuration

The [Caddyfile](../Caddyfile) in the repository:

```
{
	local_certs
	skip_install_trust
	auto_https disable_redirects
	default_bind 127.0.0.1 ::1
}

https://localhost:8443 {
	reverse_proxy 127.0.0.1:5002 {
		header_up X-LoginLens-Proxy {env.PROXY_SECRET}
	}
}

https://localhost:8444 {
	reverse_proxy 127.0.0.1:5001 {
		header_up X-LoginLens-Proxy {env.PROXY_SECRET}
	}
}
```

- `local_certs` makes Caddy issue certificates from its own local certificate authority (CA). No internet access or domain name is needed.
- `skip_install_trust` stops Caddy from adding its CA to the computer without asking. Each person runs `caddy trust` once instead.
- `default_bind` keeps Caddy on this computer. Without it, other machines on the same network could open both apps. Remove it only for the two-machine fallback.
- `auto_https disable_redirects` stops Caddy from also opening port 80 for HTTP-to-HTTPS redirects.
- `localhost` can be `127.0.0.1` or `::1`, so a local sign-in may be recorded with either as its `source`.
- Caddy sets `X-Forwarded-For` to the real client address and ignores any value the client sends, because no trusted proxies are configured.
- `header_up` sets `X-LoginLens-Proxy` to the value of `PROXY_SECRET` from the environment, replacing any value a client sends. Caddy and both apps read the same `PROXY_SECRET`.

### The CA certificate

The portal checks the monitoring app's certificate against Caddy's root certificate. Point `MONITOR_CA_BUNDLE` in `.env` at it:

| OS | Default path |
|---|---|
| Windows | `%AppData%\Caddy\pki\authorities\local\root.crt` |
| macOS | `~/Library/Application Support/Caddy/pki/authorities/local/root.crt` |
| Linux | `~/.local/share/caddy/pki/authorities/local/root.crt` |

`caddy trust` adds the same root to the system store so browsers accept the certificates without a warning. The portal never uses `verify=False`.

### Flask behind Caddy

Each app first checks that the request carries `X-LoginLens-Proxy` matching `PROXY_SECRET` (compared with `hmac.compare_digest`) and returns `403` if not. Only then does Werkzeug's `ProxyFix(app.wsgi_app, x_for=1, x_proto=1)` apply. It trusts exactly one proxy (Caddy), so `request.remote_addr` becomes the real client address used as the event `source`.

## Start-up order

`python scripts/dev.py` does steps 2 to 4 in one terminal. To run each part yourself:

1. Run `scripts/setup.py` once. It creates `.env` and both databases.
2. Start the monitoring app on `127.0.0.1:5002` (`flask run` in `monitor/`).
3. Start the portal on `127.0.0.1:5001` (`flask run` in `portal/`).
4. Start Caddy (`caddy run --envfile .env` in the repository folder).
5. Start the outbox sender (`flask outbox send --watch` in the portal folder). Sign-in works without it, but events stay `pending` until it runs.
6. Open `https://localhost:8444` (portal) and `https://localhost:8443` (dashboard).

## Running on two machines (fallback, not assessed)

Use this only if the one-machine layout cannot be used. Each machine then needs its own Caddy:

- **Monitoring machine:** Caddy serves the monitor on its LAN address, for example `https://192.168.1.20:8443` with `tls internal`, and forwards to `127.0.0.1:5002`.
- **Portal machine:** Caddy still serves the portal on `https://localhost:8444` and forwards to `127.0.0.1:5001` over loopback. Copy the monitoring machine's `root.crt` here and point `MONITOR_CA_BUNDLE` and `MONITOR_API_URL` at the monitoring machine.

Each machine needs its own `PROXY_SECRET` check, and the event source becomes the portal user's address on that machine. Any evidence captured this way is labelled as the fallback layout in the report.

## Demonstrating encryption

Run these in the demo, in this order. Each one produces evidence for the report. A TLS handshake on its own does not prove an event was accepted, so demos 2 and 3 tie the encrypted request to a stored record.

| # | Demo | What it shows |
|---|---|---|
| 1 | `curl -v --cacert <root.crt> https://localhost:8443/api/events` | The TLS 1.3 handshake, and a certificate issued by Caddy Local Authority. |
| 2 | Sign in once on the portal. Show the outbox row as `sent` and its `event_id` | A real sign-in produced an event and the verified POST was accepted (`201`). |
| 3 | Look up that `event_id` in `monitor.db` | The same event is stored once in the monitoring database. |
| 4 | Wireshark on the loopback adapter (Npcap Loopback on Windows), filter `tcp.port == 8443`, during demo 2 | Only TLS "Application Data" records. Follow TCP Stream shows no readable JSON, account IDs or token. |
| 5 | Same capture with filter `tcp.port == 5002` | The decrypted JSON on the Caddy-to-Flask hop. This shows where TLS ends and why that hop is kept on loopback. |
| 6 | Point `MONITOR_CA_BUNDLE` at a wrong certificate and sign in | The sign-in still completes, the sender's connection is refused (certificate check fails), and the event stays `pending` in the outbox with the error. This also demonstrates a visible delivery failure. |
| 7 | `curl` to `/api/events` with no token, then a wrong token | `401 Unauthorized` both times, and nothing is stored. |
| 8 | `curl` a valid token with an invalid field (for example `"result": "maybe"`) | `400 Bad Request`, and nothing is stored. |
| 9 | `curl http://127.0.0.1:5002/api/events`, skipping Caddy | `403 Forbidden`, because the proxy secret header is missing. |
| 10 | Stop the outbox sender, sign in, show the outbox row `pending`; start the sender again | The row changes from `pending` to `sent`, and the same `event_id` is stored once in `monitor.db`. This shows delivery recovers without affecting sign-in. |

Screenshots of 1, 2, 3, 4 and 6 go into the report's security evidence section.

**Handling the evidence.** Redact the service token, proxy secret and session cookies from every screenshot and terminal output before it goes into the report. Raw capture files (`.pcapng`) stay on the demo machine and are not submitted, because the loopback capture in demo 5 contains readable event data and headers.
