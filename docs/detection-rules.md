# Detection rules

LoginLens delivers three rules, R1 to R3, the patterns set in the supervisor's brief. They are the detection work the team promises to build and demonstrate, and the baseline for the evaluation.

Group 9 also designed two more rules (R4 and R5) and four context flags. They are **not part of the prototype**: they are recorded as future implementations, with how each would improve LoginLens ([D-22](decisions.md#d-22-r4-r5-and-context-flags-become-future-work)). Their designs are kept at the end of this page so the work is not lost and can be explained in the viva.

All thresholds below are defaults. Validation may choose only from an agreed grid (R1 from 5, 8 or 10; R2 from 4 or 6; R3 fixed at 3; window fixed at 10 minutes), and the result is the one frozen configuration used live, in tests and in the priority experiment ([D-20](decisions.md#d-20-one-frozen-rule-configuration)).

Alerts describe evidence, not conclusions. An alert says a pattern is consistent with an attack and shows the events. Only the administrator decides whether an account was compromised.

## Summary

| ID | Rule | Key | Window | Triggers when | Base priority |
|---|---|---|---|---|---|
| R1 | Repeated failures | account | 10 min | ≥ 5 unsuccessful attempts | Medium |
| R2 | Failures across several accounts | source | 10 min | unsuccessful attempts on ≥ 4 distinct accounts | Medium, can be lowered |
| R3 | Repeated failures, then a success | account | 10 min | ≥ 3 unsuccessful attempts since the last success, then a success | High |

Each rule looks for a different pattern:

| Pattern | Looked for by |
|---|---|
| Password guessing against one account (brute force) | R1 |
| One source trying many accounts (password spraying, credential stuffing) | R2 |
| Repeated failures followed by a success: guessing that may have worked | R3 |


## How the rules fit together

The rules form one escalation chain and one independent rule.

```
Account chain:  R1 Repeated failures  ──a success follows──►  R3 Failures, then a success
Source rule:    R2 Failures across accounts
```

R3 needs three unsuccessful attempts and R1 needs five, so a short sequence never reaches R1:

| Sequence on one account, within 10 minutes | Result |
|---|---|
| 3 failures, then a success | One **direct R3** alert with 4 linked events. No R1 alert. |
| 5 failures | One R1 alert with 5 linked events. |
| 5 failures, then a success | **One** alert, created as R1 and upgraded to R3, with all 6 events linked. |

When a chain escalates, the open alert is **upgraded** (rule, priority and explanation change, new events are attached). A second alert is not created, so an R1 that becomes R3 is never counted twice.

## Common behaviour

These conventions were **agreed on 14 December 2026**. The ML features use the same outcome definition.

- **Unsuccessful attempt** means `result` is `failure` or `rate_limited`, in every rule. A `rate_limited` attempt was blocked before the password was checked, so it shows continued attempts, not a wrong password. Counting it keeps guessing visible after the portal's rate limiter starts blocking it.
- **Sliding window.** For a rule checked at event time *t*, the window holds events with a timestamp after *t* − 10 minutes and up to and including *t*. An event exactly 10 minutes before *t* is outside.
- **Ties.** Events with equal timestamps are taken in arrival order, so the result is repeatable.
- **When rules are checked.** R1 and R2 are checked only on an unsuccessful attempt, and R3 only on a success. While an R1 or R2 condition holds, each further qualifying unsuccessful attempt records another raw trigger. A success never creates an R1 or R2 trigger just because earlier failures are still in the lookback.
- **Event time, not arrival time.** Rules use the event `timestamp`. The time the monitor received the event is stored separately as `received_at`, so late deliveries from the portal outbox are visible.
- **One active alert per chain and episode.** While an alert for the same chain and key is Pending, and the new event falls within 10 minutes of its last supporting event, the event is attached to that alert. After a longer gap, the next trigger opens a new alert.
- **Closed alerts stay closed.** A Reviewed or Dismissed alert is never changed by later events. A new trigger opens a new alert.
- **Every alert stores** its rule, key, window start and end, an explanation sentence, its priority and the reason for it, and links to exactly the events that met its condition plus those attached during its episode.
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
| Priority | Medium. Lowered to Low only when every affected account is known and familiar with the source (see the [architecture](architecture.md#context-aware-priority-r2) for the agreed familiarity criterion). Returns to Medium if an unfamiliar account joins while it is open. |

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

## Future rules and flags (not in the prototype)

These were designed by Group 9 but moved to future work on 14 December 2026, so the prototype promises only what the team can build, test and show by Week 10 ([D-22](decisions.md#d-22-r4-r5-and-context-flags-become-future-work)). Each is listed in the Requirements Specification's Future Implementations with how it would improve LoginLens.

### R4 Spray, then an unfamiliar success

| | |
|---|---|
| Would detect | A password spray that may have worked: one source fails across many accounts, then signs in to an account it has no history with. |
| Design | The R2 condition is met for the source, and **after that point**, within 10 minutes, the source signs in successfully to an account that is **not familiar** with that source. The open R2 alert is upgraded to High and never lowered. |
| How it would improve LoginLens | R2 shows that a spray happened but not whether it succeeded, and R1 and R3 never fire on a spray because each account is tried only once or twice. R4 would tell the administrator which sprays need urgent action, without a second alert. It reuses the familiarity check already built for the R2 priority. |
| Example explanation | `Possible successful spray: failed sign-ins on 6 accounts from 203.0.113.25, then a successful sign-in to emp-0117 at 09:08. emp-0117 has no earlier successful sign-ins from this source.` |
| Likely false alert | A new employee's first sign-in from the office during a burst of other people's typing mistakes. |
| Why not now | It needs evaluation data with real shared-office history. RBA has none, so it could only be tested on made-up scenarios. |

### R5 Success from many sources

Based on Sasmitha's proposal.

| | |
|---|---|
| Would detect | One account signing in successfully from 3 or more distinct sources within 10 minutes, which is consistent with stolen or shared credentials. |
| How it would improve LoginLens | It is the only rule that needs no failed attempts. An attacker who already has the password never trips R1 to R3, so R5 would close the biggest gap in the current rules. |
| Example explanation | `emp-0042 signed in successfully from 3 sources (198.51.100.7, 203.0.113.80, 192.0.2.14) between 14:02 and 14:09.` |
| Likely false alert | A VPN that reconnects through different exit addresses. |
| Why not now | It adds a rule, its tests, its explanation and its own evaluation results. It is the cheapest future rule to add if time allows. |

### Context flags

Flags would add evidence to an alert without raising alerts on their own.

| Flag | Shown when | How it would improve LoginLens | Origin |
|---|---|---|---|
| Unknown account | An affected account does not exist in the portal (`account_known` is `false`). | Shows at a glance that an attacker is working through a username list (credential stuffing). Uses the `account_known` field events already carry. | Sasmitha |
| New source for account | The account has no earlier successful sign-in from the source. | Marks a success from somewhere the account has never been, which makes an R3 alert easier to judge. A network-level version of Dulmi's unrecognised-device idea. | Dulmi, adapted |
| Dormant account | A known account with an earlier success but none in the 30 days before the alert. | Highlights a forgotten or unused account suddenly in use, a common sign of takeover. | Sasmitha |
| Outside working hours | A supporting event falls outside agreed working hours (for example 07:00 to 19:00 Perth time, Monday to Friday). | Helps the administrator decide what to look at first, for example activity at 3 am on a Sunday. Needs agreed working hours and data with reliable time zones. | Dulmi |

## Ideas considered but not used as rules

| Idea | Decision | Reason |
|---|---|---|
| Login from an unrecognised device | Future **New source for account** flag | The event format has no device data, and invented device fingerprints in synthetic data would not show anything meaningful. The source address gives the same "never seen before" signal. |
| Login outside working hours | Future flag | Shift work, travel and late finishes would make it raise many false alerts on its own. It is useful evidence next to a stronger rule. |
| Login after 30 days without use | Future flag | Leave and holidays would cause regular false alerts. It adds weight when another rule has already fired. |
| Attempts on accounts that don't exist | Used in the R2 priority now; future flag | R2 already counts these attempts, because the portal sends the attempted username. Unknown accounts are never treated as familiar, so a spray that includes them can't be moved down the queue. |
