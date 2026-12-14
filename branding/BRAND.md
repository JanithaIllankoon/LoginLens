# LoginLens brand

<img src="loginlens-logo.svg" alt="LoginLens logo" width="320">

The lens is the investigation; the bars inside it are login attempts; the red bar is the one that fired the alert. The style is bold, flat and sharp: solid fills, thick strokes, square corners. No rounded corners, gradients or shadows anywhere, including the dashboard.

## Files

| File | Use |
|---|---|
| `loginlens-logo.svg` | Main logo on light backgrounds |
| `loginlens-logo-dark.svg` | Logo on dark backgrounds (sidebar, dark mode) |
| `loginlens-icon.svg` | Icon on its own, transparent background |
| `loginlens-app-icon.svg` | Favicon, GitHub avatar, app icon |
| `loginlens-banner.svg` | README and slide header (black) |

The wordmark is outlined from DejaVu Sans Bold, so it looks the same everywhere without the font installed. For UI text, use Inter (or the system sans-serif) at weights 400 and 700, with 800 for large headings.

## Colours

Three brand colours: red, black and white. Everything else is a neutral grey that supports them.

| Role | Name | Hex | Use |
|---|---|---|---|
| Brand | Signal red | `#C8102E` | The alert bar in the logo, "Lens" in the wordmark, alert status |
| Brand | Ink black | `#0A0A0A` | Text, logo, sidebar, buttons, borders |
| Brand | White | `#FFFFFF` | Page and card background, text on black or red |
| Red pressed | Deep red | `#9E0B24` | Pressed state of red elements only |
| Muted text | Graphite | `#5C5C5C` | Labels, timestamps, captions |
| Muted on dark | Ash | `#BFBFBF` | Secondary text on black |
| Panel | Paper grey | `#F2F2F2` | Table header rows, filter bar, timeline background |
| Divider | Rule grey | `#D9D9D9` | Thin dividers between table rows |

Contrast on white: black 19.8:1, graphite 6.7:1, red 5.9:1 (white on red is also 5.9:1). All pass WCAG AA for normal text. Red on black is only 3.4:1, so use it on black for large text and graphics (the logo, the banner), not for small text.

## Shape

- **Corners.** Square everywhere: buttons, cards, badges, inputs, tables, modals. In Bootstrap, set `$enable-rounded: false`.
- **Borders.** 2 px solid black on cards and inputs. Dividers inside tables are 1 px rule grey.
- **Buttons.** Primary: solid black, white text. Secondary: white with a 2 px black border. Hover is darker grey (`#333333`); red is never used for buttons.
- **Focus.** A 3 px solid black outline with a 2 px offset, so keyboard focus is always visible.
- **Shadows.** None. Use a border or a paper grey panel to separate areas.

## Status in the dashboard

Red means "needs attention" and nothing else. It is never used for decoration in the dashboard. Badges are told apart by fill as well as colour, and always carry their text label, so they still read correctly in greyscale and for colour-blind users.

**Priority and status are separate.** Priority says how urgent an alert is. Status says where it is in the review workflow. A Low alert is still Pending until someone reviews it. They are shown in separate columns and never combined into one badge.

### Priority

| Priority | Style | Meaning |
|---|---|---|
| High | **Solid red** badge, white text | Review first |
| Medium | **Red outline** badge, red text | Default for R1 and R2 |
| Low | **Grey outline** badge, graphite text | Familiar shared network (R2 only). Still in the queue and reviewable |

### Status

| Status | Style | Meaning |
|---|---|---|
| Pending | **Black outline** badge, black text | No decision saved yet |
| Reviewed | **Solid black** badge, white text | Decision saved, action taken |
| Dismissed | **Paper grey fill** badge, graphite text | Decision saved, no action |

### Timeline markers

| Marker | Style |
|---|---|
| Failed or rate-limited login | Red square marker |
| Successful login | Black square marker |

### Default queue order

Pending alerts first, ordered High, Medium, then Low, newest first within each priority. Reviewed and dismissed alerts follow, newest first. A Low alert is never hidden or filtered out by default, and an alert whose priority changes moves to its new place the next time the queue loads.
