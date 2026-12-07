# LoginLens brand

<img src="loginlens-logo.svg" alt="LoginLens logo" width="320">

The lens is the investigation; the bars inside it are login attempts; the coral bar is the one that fired the alert. The design is bold and flat: solid fills, thick strokes, no gradients or shadows.

## Files

| File | Use |
|---|---|
| `loginlens-logo.svg` | Main logo on light backgrounds |
| `loginlens-logo-dark.svg` | Logo on dark backgrounds (sidebar, dark mode) |
| `loginlens-icon.svg` | Icon on its own, transparent background |
| `loginlens-app-icon.svg` | Favicon, GitHub avatar, app icon |
| `loginlens-banner.svg` | README and slide header |

The wordmark is outlined from DejaVu Sans Bold, so it looks the same everywhere without the font installed. For UI text, use Inter (or the system sans-serif) at weights 400 and 700.

## Colours

| Role | Name | Hex | Use |
|---|---|---|---|
| Ink | Lens ink | `#111827` | Headings, body text, sidebar, logo |
| Primary | Lens teal | `#0D9488` | Buttons, links, active filters |
| Primary hover | Deep teal | `#0F766E` | Hover and pressed states |
| Primary on dark | Bright teal | `#2DD4BF` | Teal on dark backgrounds |
| Background | Surface | `#F8FAFC` | Page background |
| Card | White | `#FFFFFF` | Cards, tables, panels |
| Border | Line | `#E2E8F0` | Dividers, card borders |
| Muted text | Slate | `#64748B` | Labels, timestamps, captions |

## Status colours

Teal is never used for alert status, and coral and amber are never used for decoration. In the dashboard they always mean something.

| Status | Hex | Meaning |
|---|---|---|
| Alert / normal priority | `#F2545B` | Suspicious, needs review |
| Lower priority | `#F59E0B` | Familiar shared network, still reviewable |
| Reviewed | `#0F766E` | Decision saved, action taken |
| Dismissed | `#64748B` | Decision saved, no action |
| Failed login | `#F2545B` | Timeline event |
| Successful login | `#0D9488` | Timeline event |
