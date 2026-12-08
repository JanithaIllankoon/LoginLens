# Deployment and HTTPS demo

This is how LoginLens runs for development and the Week 10 demo, and how we show that traffic between the two apps is encrypted. The supervisor's brief asks for "a documented way to demonstrate encrypted communication between the Flask applications"; this page is that.

## Layout on one machine

![LoginLens deployment diagram](diagrams/deployment-diagram.png)

| Process | Listens on | Reached by |
|---|---|---|
| Employee portal (Flask) | `127.0.0.1:5001` | Caddy only |
| Monitoring app (Flask) | `127.0.0.1:5002` | Caddy only |
| Caddy | `https://localhost:8444` → portal, `https://localhost:8443` → monitor | Browsers, the portal's event sender, the scenario replay script |

Both Flask apps bind to `127.0.0.1`, never `0.0.0.0`. That way nothing can reach them except through Caddy, and nobody can send a forged `X-Forwarded-For` header straight to Flask.

```
Browser ──HTTPS──► Caddy :8444 ──HTTP on loopback──► portal 127.0.0.1:5001
                                                         │
                                                         │ event over HTTPS, service token,
                                                         │ certificate checked against MONITOR_CA_BUNDLE
                                                         ▼
Browser ──HTTPS──► Caddy :8443 ──HTTP on loopback──► monitor 127.0.0.1:5002
```

The hop from Caddy to Flask is plain HTTP, but it never leaves the machine (loopback only). Every connection that crosses a process boundary from outside uses TLS.

## Caddy configuration

Starting `Caddyfile` (to be confirmed when the HTTPS setup is built):

```
{
	local_certs
	auto_https disable_redirects
}

https://localhost:8443 {
	reverse_proxy 127.0.0.1:5002
}

https://localhost:8444 {
	reverse_proxy 127.0.0.1:5001
}
```

- `local_certs` makes Caddy issue certificates from its own local certificate authority (CA). No internet access or domain name is needed.
- `auto_https disable_redirects` stops Caddy from also opening port 80 for HTTP-to-HTTPS redirects.
- Caddy sets `X-Forwarded-For` to the real client address and ignores any value the client sends, because no trusted proxies are configured.

### The CA certificate

The portal checks the monitoring app's certificate against Caddy's root certificate. Point `MONITOR_CA_BUNDLE` in `.env` at it:

| OS | Default path |
|---|---|
| Windows | `%AppData%\Caddy\pki\authorities\local\root.crt` |
| macOS | `~/Library/Application Support/Caddy/pki/authorities/local/root.crt` |
| Linux | `~/.local/share/caddy/pki/authorities/local/root.crt` |

`caddy trust` adds the same root to the system store so browsers accept the certificates without a warning. The portal never uses `verify=False`.

### Flask behind Caddy

Each app wraps itself in Werkzeug's `ProxyFix(app.wsgi_app, x_for=1, x_proto=1)`. It trusts exactly one proxy (Caddy), so `request.remote_addr` becomes the real client address used as the event `source`.

## Start-up order

1. Copy `.env.example` to `.env` and fill in the values.
2. Start the monitoring app on `127.0.0.1:5002`.
3. Start the portal on `127.0.0.1:5001`.
4. Start Caddy with the `Caddyfile`.
5. Open `https://localhost:8444` (portal) and `https://localhost:8443` (dashboard).

## Running on two machines

If the portal and the monitoring app run on different laptops for the demo, Caddy runs on the monitoring machine. Its site address becomes the machine's LAN address, for example `https://192.168.1.20:8443` with `tls internal`. Copy that machine's `root.crt` to the portal machine and point `MONITOR_CA_BUNDLE` at it. The one-machine layout is the default.

## Demonstrating encryption

Run these in the demo, in this order. Each one produces evidence for the report.

| # | Demo | What it shows |
|---|---|---|
| 1 | `curl -v --cacert <root.crt> https://localhost:8443/api/events` | The TLS 1.3 handshake, and a certificate issued by Caddy Local Authority. |
| 2 | Wireshark on the loopback adapter (Npcap Loopback on Windows), filter `tcp.port == 8443`, then send a login | Only TLS "Application Data" records. Follow TCP Stream shows no readable JSON, account IDs or token. |
| 3 | Same capture with filter `tcp.port == 5002` | The decrypted JSON on the Caddy-to-Flask hop. This shows where TLS ends and why that hop is kept on loopback. |
| 4 | Point `MONITOR_CA_BUNDLE` at a wrong certificate and sign in | The portal refuses the connection (certificate check fails), and the event stays `pending` in the outbox. This also demonstrates a visible delivery failure. |
| 5 | `curl` to `/api/events` with no token, then a wrong token | `401 Unauthorized` both times. |

Screenshots of 1, 2 and 4 go into the report's security evidence section.
