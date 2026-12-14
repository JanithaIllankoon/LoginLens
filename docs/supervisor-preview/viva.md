# Final system deliverables for the viva

**LoginLens · Group 9 · CSG3101 Applied Project · Week 10 demonstration plan**

The final demonstration will follow one employee sign-in through both applications to an administrator’s saved decision. The current interface preview uses fictional examples. The team will collect the evidence below from the working prototype.

## One continuous demonstration

| Step | What to show | Evidence to keep |
|---|---|---|
| 01 · Employee portal | Open a test account. Show three failed attempts followed by a successful sign-in inside ten minutes. Check the demo rate limit permits the successful attempt. | Four events with separate IDs, UTC times, account, known-account flag, result and source. |
| 02 · Delivery | Match an outbox entry to the event received by the monitoring API over verified HTTPS. Show the background sender and the two separate SQLite databases. | Matching event ID, delivery status and redacted certificate check. |
| 03 · Detection | Open the new High-priority R3 alert. Explain how the success completed the sequence and why this evidence alone cannot establish compromise. | One alert linked to all four attempts in chronological order. |
| 04 · Investigation | Compare the supporting attempts with recent history. Choose Reviewed or Dismissed, enter a justified note, save and reopen the alert. | The same decision, reviewer, time and note after reopening. |
| 05 · Shared office | Compare otherwise similar R2 cases with familiar and mixed histories. Keep the Low alert accessible and explain how an unfamiliar account can return it to Medium. | Original priority, adjusted priority, explanation and retained evidence for each case. |

## Checks to demonstrate

Show a non-admin being denied access, an invalid service token being rejected, an identical event being stored once and an outage leaving a visible pending event. Restore delivery and verify the matching monitor record. Use fictional data and keep credentials out of screenshots.

## Evidence to submit

| Deliverable | What the assessors can verify |
|---|---|
| Source and setup | Two Flask applications, schemas, sender, pinned dependencies, configuration example, HTTPS setup, operator commands and a clean installation check. |
| Testing and traceability | Automated checks, delivery recovery, evidence links for each requirement and the team’s integration records. |
| Offline detection comparison | RBA source and checksum, split manifest, preparation and scoring scripts, frozen settings, paired predictions, precision, recall, false alerts, misses and observed disagreements. |
| Priority and usability | Generated office scenarios, benign and suspicious downgrade counts, retention, permitted dashboard task observations, one change and a comparable repeat. |
| Report and viva | Results and limitations, diagrams, setup guide, final report, presentation and the evidence archive. Each member explains one design choice, their work and an integration check. |

**Scope boundary.** R1–R3 drive live alerts. Isolation Forest runs offline. The prototype excludes R4, R5 and additional context flags. The preview uses the initial 5/4/3 thresholds. The final demonstration uses the values frozen after validation.
