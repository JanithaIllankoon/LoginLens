# LoginLens supervisor preview

For the supervisor meeting, open [Start here.html](pack/Start%20here.html) locally with the [pack](pack/) folder intact. To share the interactive preview by itself, send [LoginLens.html](pack/LoginLens.html). The [17 individual screenshots](pack/Screens/) and the [shared-network comparison](pack/Shared-network-priority.png) are also available as PNGs.

Open [the screen preview](index.html) in a browser. Press **Esc** for the [screen menu](index.html#screens). The preview runs locally with fictional data and the existing brand assets. It needs no server or real login. The final desktop design uses sharp corners, solid fills, a black sidebar and text labels for priority and review status.

## Suggested walkthrough

1. Start in the [alert queue](index.html#queue). The Pending tab and rule, account and date filters work together. Search for an individual account in a multi-account R2 case.
2. Open [#1048](index.html#case-1048). Read the three failures and the success in time order. Compare the current source with the two earlier successful sign-ins.
3. Choose Reviewed or Dismissed, enter a reason and save. Return to All alerts and reopen the same row to show the reviewer, decision, timestamp and note. Reload the page to reset the demo.
4. Compare [#1045](index.html#case-1045) with [#1044](index.html#case-1044). The first retains Medium priority. The second moves to Low because every affected account has two earlier successful sign-ins on two distinct UTC dates from that source within the 14 days before the window. Both remain Pending until reviewed.
5. Use [login history](index.html#history) to filter by result, account, source or date. The initial records are examples. Event IDs are shortened for display and the full ID appears on hover.
6. Press Esc to switch to [registration](index.html#register), [employee sign-in](index.html#employee), [administrator sign-in](index.html#admin), [access denied](index.html#denied), [rate limiting](index.html#limited) or the [changed-evidence warning](index.html#stale).

The three-failure R3 example is independent of the R1 threshold. The R1 upgrade and four-account R2 examples use the starting values. Update sample sizes if the final configuration changes. Times and review identity are fixed for reproducible screens. The registration example uses an illustrative eight-character minimum. Passwords are dummy values. This HTML prototype does not authenticate, send events, run detection or store data beyond the current page session. Employee and dashboard examples are independent.

## Project files

- [High-level architecture](../diagrams/high-level-architecture.png) and [editable draw.io source](../diagrams/high-level-architecture.drawio)
- [Full system flowchart](../diagrams/full-system-flowchart.png) and [editable draw.io source](../diagrams/full-system-flowchart.drawio)
- [Existing use case](../diagrams/use-case-diagram.png)
- [Dashboard walkthrough](../diagrams/dashboard-preview.png)
- [Final system deliverables for the viva](viva.md)
- [Supervision record and discussion items](../meetings.md)

The Evaluation Plan v0.7, FR19, FR21–25, FR32–35 and decisions D-12 through D-23 inform the preview. The earlier navigation wireframe is retained as design history. Use these full-colour examples for the current scope.

## Exporting the screens

The supplied standalone LoginLens.html works by itself. To regenerate it and the 17 screen PNGs from the repository, run `node docs/supervisor-preview/export.cjs "output-folder"` with Node.js, Playwright and its Chromium browser available. Set `LOGINLENS_CHROMIUM` if using a separate Chromium executable. The exporter embeds the styles, JavaScript and SVG logos. It only writes the portable HTML and Screens directory.
