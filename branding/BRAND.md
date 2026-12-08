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

Red means "needs attention" and nothing else. It is never used for decoration in the dashboard. Statuses are told apart by fill as well as colour, so they still read correctly in greyscale and for colour-blind users.

| Status | Style | Meaning |
|---|---|---|
| Needs review | **Solid red** badge, white text | Suspicious, normal or high priority |
| Lower priority | **Red outline** badge, red text | Familiar shared network, still reviewable |
| Reviewed | **Solid black** badge, white text | Decision saved, action taken |
| Dismissed | **Grey outline** badge, graphite text | Decision saved, no action |
| Failed login | Red square marker | Timeline event |
| Successful login | Black square marker | Timeline event |
