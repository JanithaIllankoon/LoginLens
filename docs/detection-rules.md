# Detection rules

LoginLens raises alerts with five rules. R1 to R3 are the patterns set in the supervisor's brief. R4 and R5 are Group 9's own rules, chosen because each one catches an attack the first three cannot see.

Four more ideas from the team are used as **context flags** instead of rules. They appear on the alert and its timeline to help the administrator decide, but they never raise an alert on their own and are not part of the detection scoring.

All windows and thresholds below are starting values. They are tuned on the validation scenarios and then frozen before the held-out test set is used.

## Summary

| ID | Rule | Key | Window | Triggers when | Base priority | Origin |
|---|---|---|---|---|---|---|
| R1 | Repeated failures | account | 10 min | ≥ 5 failed or rate-limited attempts | Medium | Supervisor |
| R2 | Failures across several accounts | source | 10 min | failures on ≥ 4 distinct accounts | Medium, can be lowered | Supervisor |
| R3 | Repeated failures, then a success | account | 10 min | ≥ 3 failures followed by a success | High | Supervisor |
| R4 | Spray, then an unfamiliar success | source | 10 min | after R2 is met, the same source signs in to an account that is not familiar with it | High, never lowered | Group 9 |
| R5 | Success from many sources | account | 10 min | successful sign-ins from ≥ 3 distinct sources | High | Group 9 |

Each rule covers a different attack:

| Attack | Caught by |
|---|---|
| Password guessing against one account (brute force) | R1 |
| One source trying many accounts (password spraying, credential stuffing) | R2 |
| Guessing that worked | R3 |
| Spraying that worked | R4 |
| Stolen credentials used from several places, with no failures at all | R5 |

## How the rules fit together

The rules form two escalation chains and one independent rule.

```
Account chain:  R1 Repeated failures  ──a success follows──►  R3 Failures, then a success
Source chain:   R2 Failures across accounts  ──an unfamiliar success follows──►  R4 Spray, then an unfamiliar success
Independent:    R5 Success from many sources
```

When a chain escalates, the open alert is **upgraded** (rule, priority and explanation change, new events are attached). A second alert is not created. This stops a fail, fail, fail, success sequence from being counted twice, which the architecture notes flagged as an overlap between R1 and R3.

## Common behaviour

- **Sliding window.** Each rule looks at the events for its key in the window that ends at the newest event's `timestamp`.
- **Event time, not arrival time.** Rules use the event `timestamp`. The time the monitor received the event is stored separately as `received_at`, so late deliveries from the portal outbox are visible.
- **One open alert per key.** While an alert for the same chain and key is still open, and the new event falls within the window of its last supporting event, the event is attached to that alert. After that, a new alert is created.
- **Failed attempts** means `result` is `failure` or `rate_limited`.
- **Every alert stores** its rule, key, window start and end, an explanation sentence, its priority and the reason for it, its context flags, and links to every supporting event.
- **Every change is recorded.** Each time an alert is created or upgraded, its rule, priority and reason are added to `alert_changes`, so an upgrade never erases the earlier decision.

## R1 Repeated failures

| | |
|---|---|
| Detects | Password guessing against one account. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | 5 or more failed attempts for the account, from any source. |
| Why these values | An employee who forgets a password usually tries 1 to 3 times and then resets it. Five failures in ten minutes goes beyond that. Counting `rate_limited` attempts keeps guessing visible after the portal's rate limiter starts blocking it. |
| Assumes | A genuine employee rarely fails more than four times in ten minutes. |
| Likely false alert | An employee who keeps typing an old password after changing it. |
| Likely miss | Slow guessing, for example one attempt every five minutes, which stays below the threshold. |
| Explanation | `6 failed sign-ins for emp-0042 between 03:10 and 03:16 from 2 sources.` |
| Priority | Medium. Upgraded to R3 if a success follows. |

## R2 Failures across several accounts

| | |
|---|---|
| Detects | One source trying many accounts: password spraying or credential stuffing. |
| Key, window | `source`, 10 minutes. |
| Triggers | Failed attempts against 4 or more distinct accounts from the same source. |
| Why these values | On a shared office network one or two people mistyping in the same ten minutes is normal. Four or more different accounts failing from one source is more consistent with an attacker working through a list. |
| Assumes | One source usually represents one person. This is the assumption that breaks on shared networks. |
| Likely false alert | Several employees on the same office network mistyping at the start of the day. The context-aware priority handles this case (see the architecture). |
| Likely miss | An attacker who rotates sources so that each one stays below four accounts. |
| Explanation | `Failed sign-ins on 5 accounts from 203.0.113.25 between 09:01 and 09:07, 2 of them unknown accounts.` |
| Priority | Medium. Lowered to Low only when every affected account is known and familiar with the source. Upgraded to R4 if an unfamiliar success follows. |

## R3 Repeated failures, then a success

| | |
|---|---|
| Detects | Password guessing that worked. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | 3 or more failed attempts on the account, followed by a successful sign-in to the same account. |
| Why these values | Fail, fail, success is a common mistyped password, as the supervisor's meeting notes point out. Requiring three failures leaves that ordinary case out. A success after more guessing is more likely to mean the password was found. |
| Assumes | A genuine employee usually gets in within three attempts. |
| Likely false alert | An employee who finally remembers the password on the fourth try. The timeline shows the administrator whether the failures and the success came from the same familiar source. |
| Likely miss | An attacker who guesses correctly within two attempts, for example with a leaked password. |
| Explanation | `4 failed sign-ins for emp-0042, then a successful sign-in at 03:17 from 198.51.100.7.` |
| Priority | High. |

## R4 Spray, then an unfamiliar success (Group 9)

| | |
|---|---|
| Detects | A password spray that may have worked: one source fails across many accounts, then signs in to an account it has no history with. |
| Key, window | `source`, 10 minutes. |
| Triggers | The R2 condition is met for the source, and **after that point**, within the same window, the source signs in successfully to an account that is **not familiar** with that source. A success before the spray reaches the R2 threshold does not count. |
| Why it is needed | In a spray each account is usually tried only once or twice, so R1 and R3, which count failures per account, never fire. R2 shows the spray but not whether it succeeded. R4 links the two. The successful account is not required to have failed first, because in a real spray the account that falls usually succeeds on its first attempt. |
| Why familiarity is used | On an office network successful sign-ins happen all the time. Only a success on an account that does not normally sign in from that source is suspicious. This reuses the familiarity check built for the context-aware priority. |
| Assumes | An attacker's source has no history of successful sign-ins for the account it breaks into. |
| Likely false alert | A new employee's first sign-in from the office during a burst of other people's typing mistakes. |
| Likely miss | An attacker who sprays from one source and signs in from another. |
| Explanation | `Possible successful spray: failed sign-ins on 6 accounts from 203.0.113.25, then a successful sign-in to emp-0117 at 09:08. emp-0117 has no earlier successful sign-ins from this source.` The wording says "possible" because R4 cannot tell an attacker from a legitimate new user on the same network. |
| Priority | High. Never lowered by the context-aware priority. |

## R5 Success from many sources (Group 9)

Based on Sasmitha's proposal.

| | |
|---|---|
| Detects | One account in use from several places at once: stolen or shared credentials. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | Successful sign-ins to the account from 3 or more distinct sources. |
| Why it is needed | It is the only rule that needs no failed attempts. An attacker with a working password never trips R1 to R4. |
| Why these values | Two sources in ten minutes is normal, for example moving from Wi-Fi to mobile data. Three or more is unusual for one person. |
| Assumes | One employee uses one or two networks at a time. |
| Likely false alert | A VPN that reconnects through different exit addresses. |
| Likely miss | An attacker who signs in from the same network as the employee, or who uses the account hours later. |
| Explanation | `emp-0042 signed in successfully from 3 sources (198.51.100.7, 203.0.113.80, 192.0.2.14) between 14:02 and 14:09.` |
| Priority | High. |

## Context flags

Context flags are worked out when an alert is created or updated, from data already in `monitor.db`. They are shown next to the explanation and on the timeline.

| Flag | Shown when | Origin |
|---|---|---|
| Outside working hours | A supporting event falls outside 07:00 to 19:00 Australia/Perth time, Monday to Friday. Timestamps are stored in UTC and converted before the check. | Dulmi |
| Dormant account | The account had no successful sign-in for 30 or more days before the alert. | Sasmitha |
| Unknown account | An affected account does not exist in the portal (`account_known` is `false`). | Sasmitha |
| New source for account | The account has no earlier successful sign-in from the source. Network-level version of Dulmi's unrecognised-device idea. | Dulmi, adapted |

## Ideas considered but not used as rules

| Idea | Decision | Reason |
|---|---|---|
| Login from an unrecognised device | Kept as the **New source for account** flag | The event format has no device data, and invented device fingerprints in synthetic data would not show anything meaningful. The source address gives the same "never seen before" signal. |
| Login outside working hours | Kept as a flag | Shift work, travel and late finishes would make it raise many false alerts on its own. It is useful evidence next to a stronger rule. |
| Login after 30 days without use | Kept as a flag | Leave and holidays would cause regular false alerts. It adds weight when another rule has already fired. |
| Attempts on accounts that don't exist | Kept as a flag and used in priority | R2 already counts these attempts, because the portal sends the attempted username. Unknown accounts are never treated as familiar, so a spray that includes them can't be moved down the queue. |
