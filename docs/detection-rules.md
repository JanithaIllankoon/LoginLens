# Detection rules

LoginLens is committed to three rules, R1 to R3, the patterns set in the supervisor's brief. They are the core of the detection work and the baseline for the evaluation.

R4 and R5 are Group 9's **optional extensions**, each aimed at a pattern the first three cannot see. They are built only once R1–R3, the R2 priority and the dashboard work, and only if the team agrees to bring them into scope. Nothing in the core plan depends on them.

Four more ideas from the team are **context flags** instead of rules. They are also optional. They appear on the alert and its timeline to help the administrator decide, but they never raise an alert on their own and are not part of the detection scoring.

All thresholds below are defaults. Validation may choose only from an agreed grid (R1 from 5, 8 or 10; R2 from 4 or 6; R3 fixed at 3; window fixed at 10 minutes), and the result is the one frozen configuration used live, in tests and in the priority experiment ([D-20](decisions.md#d-20-one-frozen-rule-configuration)).

Alerts describe evidence, not conclusions. An alert says a pattern is consistent with an attack and shows the events. Only the administrator decides whether an account was compromised.

## Summary

| ID | Rule | Key | Window | Triggers when | Base priority | Origin | Scope |
|---|---|---|---|---|---|---|---|
| R1 | Repeated failures | account | 10 min | ≥ 5 unsuccessful attempts | Medium | Supervisor | Core |
| R2 | Failures across several accounts | source | 10 min | unsuccessful attempts on ≥ 4 distinct accounts | Medium, can be lowered | Supervisor | Core |
| R3 | Repeated failures, then a success | account | 10 min | ≥ 3 unsuccessful attempts since the last success, then a success | High | Supervisor | Core |
| R4 | Spray, then an unfamiliar success | source | 10 min | after R2 is met, the same source signs in to an account that is not familiar with it | High, never lowered | Group 9 | Optional |
| R5 | Success from many sources | account | 10 min | successful sign-ins from ≥ 3 distinct sources | High | Group 9 | Optional |

Each rule looks for a different pattern:

| Pattern | Looked for by |
|---|---|
| Password guessing against one account (brute force) | R1 |
| One source trying many accounts (password spraying, credential stuffing) | R2 |
| Repeated failures followed by a success: guessing that may have worked | R3 |
| *(optional)* A spray followed by a success on an unfamiliar account: a spray that may have worked | R4 |
| *(optional)* One account signing in from several places, with no failures at all: possibly stolen or shared credentials | R5 |

## How the rules fit together

The core rules form one escalation chain and one independent rule. The optional extensions add a second possible escalation and another independent rule.

```
Account chain:  R1 Repeated failures  ──a success follows──►  R3 Failures, then a success
Source rule:    R2 Failures across accounts
  (optional)    R2  ──an unfamiliar success follows──►  R4 Spray, then an unfamiliar success
  (optional)    R5 Success from many sources
```

R3 needs three unsuccessful attempts and R1 needs five, so a short sequence never reaches R1:

| Sequence on one account, within 10 minutes | Result |
|---|---|
| 3 failures, then a success | One **direct R3** alert with 4 linked events. No R1 alert. |
| 5 failures | One R1 alert with 5 linked events. |
| 5 failures, then a success | **One** alert, created as R1 and upgraded to R3, with all 6 events linked. |

When a chain escalates, the open alert is **upgraded** (rule, priority and explanation change, new events are attached). A second alert is not created, so an R1 that becomes R3 is never counted twice. R4 already depends on R2 being met, so it adds escalation evidence to the R2 alert rather than a separate detection.

## Common behaviour

These conventions were **agreed on 14 December 2026**. The ML features use the same outcome definition.

- **Unsuccessful attempt** means `result` is `failure` or `rate_limited`, in every rule. A `rate_limited` attempt was blocked before the password was checked, so it shows continued attempts, not a wrong password. Counting it keeps guessing visible after the portal's rate limiter starts blocking it.
- **Sliding window.** For a rule checked at event time *t*, the window holds events with a timestamp after *t* − 10 minutes and up to and including *t*. An event exactly 10 minutes before *t* is outside.
- **Ties.** Events with equal timestamps are taken in arrival order, so the result is repeatable.
- **When rules are checked.** R1 and R2 are checked only on an unsuccessful attempt, and R3 only on a success. While an R1 or R2 condition holds, each further qualifying unsuccessful attempt records another raw trigger. A success never creates an R1 or R2 trigger just because earlier failures are still in the lookback.
- **Event time, not arrival time.** Rules use the event `timestamp`. The time the monitor received the event is stored separately as `received_at`, so late deliveries from the portal outbox are visible.
- **One active alert per chain and episode.** While an alert for the same chain and key is Pending, and the new event falls within 10 minutes of its last supporting event, the event is attached to that alert. After a longer gap, the next trigger opens a new alert.
- **Closed alerts stay closed.** A Reviewed or Dismissed alert is never changed by later events. A new trigger opens a new alert.
- **Every alert stores** its rule, key, window start and end, an explanation sentence, its priority and the reason for it, any context flags, and links to exactly the events that met its condition plus those attached during its episode.
- **Every trigger and change is recorded.** Each time a rule's condition is met it is written to `rule_triggers`, and each time an alert is created or upgraded its rule, priority and reason are added to `alert_changes`, so an upgrade never erases the earlier decision.

Every rule is tested with a case one below the threshold, exactly at it, just outside the window, with tied timestamps, and (for R3) with a success in between. Tests also cover an episode that spans two five-minute buckets, and run at both the defaults and the frozen values.

## R1 Repeated failures

| | |
|---|---|
| Detects | Password guessing against one account. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | 5 or more unsuccessful attempts for the account, from any source. |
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
| Triggers | Unsuccessful attempts against 4 or more distinct accounts from the same source. |
| Why these values | On a shared office network one or two people mistyping in the same ten minutes is normal. Four or more different accounts failing from one source is more consistent with an attacker working through a list. |
| Assumes | One source usually represents one person. This is the assumption that breaks on shared networks. |
| Likely false alert | Several employees on the same office network mistyping at the start of the day. The context-aware priority handles this case (see the architecture). |
| Likely miss | An attacker who rotates sources so that each one stays below four accounts. |
| Explanation | `Failed sign-ins on 5 accounts from 203.0.113.25 between 09:01 and 09:07, 2 of them unknown accounts.` |
| Priority | Medium. Lowered to Low only when every affected account is known and familiar with the source (see the [architecture](architecture.md#context-aware-priority-r2) for the agreed familiarity criterion). Returns to Medium if an unfamiliar account joins while it is open. *(optional)* Upgraded to R4 if an unfamiliar success follows. |

## R3 Repeated failures, then a success

| | |
|---|---|
| Detects | Password guessing that may have worked. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | 3 or more unsuccessful attempts on the account since its last success in the window, followed by a successful sign-in to the same account. A success in between resets the count. |
| Why these values | Fail, fail, success is a common mistyped password, as the supervisor's meeting notes point out. Requiring three failures leaves that ordinary case out. A success after more guessing is more consistent with a found password, but the timeline is what the administrator decides on. |
| Relation to R1 | Three failures then a success raise R3 directly. Five or more failures raise R1 first, and the success upgrades that alert to R3. |
| Assumes | A genuine employee usually gets in within three attempts. |
| Likely false alert | An employee who finally remembers the password on the fourth try. The timeline shows the administrator whether the failures and the success came from the same familiar source. |
| Likely miss | An attacker who guesses correctly within two attempts, for example with a leaked password. |
| Explanation | `4 failed sign-ins for emp-0042, then a successful sign-in at 03:17 from 198.51.100.7.` |
| Priority | High. |

## R4 Spray, then an unfamiliar success (Group 9, optional)

Optional extension. Built only if the team brings it into scope after the core works.

| | |
|---|---|
| Detects | A password spray that may have worked: one source fails across many accounts, then signs in to an account it has no history with. |
| Key, window | `source`, 10 minutes. |
| Triggers | The R2 condition is met for the source, and **after that point**, within the same window, the source signs in successfully to an account that is **not familiar** with that source. A success before the spray reaches the R2 threshold does not count. |
| Why it could help | In a spray each account is usually tried only once or twice, so R1 and R3, which count failures per account, never fire. R2 shows the spray but not whether it succeeded. R4 adds that evidence to the open R2 alert as a possible escalation. The successful account is not required to have failed first, because in a real spray the account that falls usually succeeds on its first attempt. |
| Why familiarity is used | On an office network successful sign-ins happen all the time. Only a success on an account that does not normally sign in from that source is suspicious. This reuses the familiarity check built for the context-aware priority. |
| Assumes | An attacker's source has no history of successful sign-ins for the account it breaks into. |
| Likely false alert | A new employee's first sign-in from the office during a burst of other people's typing mistakes. |
| Likely miss | An attacker who sprays from one source and signs in from another. |
| Explanation | `Possible successful spray: failed sign-ins on 6 accounts from 203.0.113.25, then a successful sign-in to emp-0117 at 09:08. emp-0117 has no earlier successful sign-ins from this source.` The wording says "possible" because R4 cannot tell an attacker from a legitimate new user on the same network. |
| Priority | High. Never lowered by the context-aware priority. |

## R5 Success from many sources (Group 9, optional)

Based on Sasmitha's proposal. Optional extension, built only if the team brings it into scope after the core works.

| | |
|---|---|
| Detects | One account in use from several places at once, which is consistent with stolen or shared credentials. |
| Key, window | `account_id`, 10 minutes. |
| Triggers | Successful sign-ins to the account from 3 or more distinct sources. |
| Why it could help | It is the only rule that needs no failed attempts. An attacker with a working password never trips R1 to R4. |
| Why these values | Two sources in ten minutes is normal, for example moving from Wi-Fi to mobile data. Three or more is unusual for one person. |
| Assumes | One employee uses one or two networks at a time. |
| Likely false alert | A VPN that reconnects through different exit addresses. |
| Likely miss | An attacker who signs in from the same network as the employee, or who uses the account hours later. |
| Explanation | `emp-0042 signed in successfully from 3 sources (198.51.100.7, 203.0.113.80, 192.0.2.14) between 14:02 and 14:09.` |
| Priority | High. |

## Context flags (optional)

Context flags are an optional extension. They are worked out when an alert is created or updated, from data already in `monitor.db`, and shown next to the explanation and on the timeline. A flag on its own never creates an alert, so a scenario that only sets a flag (for example, a dormant account signing in once) is expected to produce **no alert**.

| Flag | Shown when | Origin |
|---|---|---|
| Outside working hours | A supporting event falls outside 07:00 to 19:00 Australia/Perth time, Monday to Friday. Timestamps are stored in UTC and converted before the check. | Dulmi |
| Dormant account | A known account that has an earlier successful sign-in, but none in the 30 days before the alert. A known account with no successful sign-in at all is "no history", not dormant. | Sasmitha |
| Unknown account | An affected account does not exist in the portal (`account_known` is `false`). Unknown accounts have no history by definition. | Sasmitha |
| New source for account | The account has no earlier successful sign-in from the source. Network-level version of Dulmi's unrecognised-device idea. | Dulmi, adapted |

## Ideas considered but not used as rules

| Idea | Decision | Reason |
|---|---|---|
| Login from an unrecognised device | Kept as the **New source for account** flag | The event format has no device data, and invented device fingerprints in synthetic data would not show anything meaningful. The source address gives the same "never seen before" signal. |
| Login outside working hours | Kept as a flag | Shift work, travel and late finishes would make it raise many false alerts on its own. It is useful evidence next to a stronger rule. |
| Login after 30 days without use | Kept as a flag | Leave and holidays would cause regular false alerts. It adds weight when another rule has already fired. |
| Attempts on accounts that don't exist | Kept as a flag and used in priority | R2 already counts these attempts, because the portal sends the attempted username. Unknown accounts are never treated as familiar, so a spray that includes them can't be moved down the queue. |
