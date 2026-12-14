# Datasets

The supervisor allows a public dataset (for example from Kaggle) or data we create ourselves ([D-17](decisions.md#d-17-test-data-public-datasets-or-our-own)). This page assesses the four public datasets the team prepared against the conditions in D-17, and says how each one is used.

**Agreed 14 December 2026 ([D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset)).** The independent RBA dataset is the main evaluation data for the rules-versus-model comparison. Made-up data is used only where RBA cannot represent the case: the R2 priority experiment, and small fixtures for automated tests and the demo.

Checked on 14 December 2026 from each dataset's own page. RBA was then downloaded and checked row by row (see [What the RBA file contains](#what-the-rba-file-contains)). The other three have not been downloaded, so anything marked **check on download** must be confirmed against the real files before use.

## The conditions

A public dataset is used for the scored comparison only if:

1. **Fields.** Every event maps to the six event fields: `event_id`, `account_id`, `account_known`, `timestamp`, `result`, `source` (an IP address).
2. **Labels.** Each event, or each five-minute window, has a normal or suspicious label that was **not** produced by our own rules. Labelling data with R1–R3 and then scoring R1–R3 on it would be circular.
3. **Licence.** The licence allows use in a university project, and we cite it.
4. **No real personal data.** No real people's identities or addresses.

## Summary

| Dataset | Fields | Labels | Licence | Personal data | Verdict |
|---|---|---|---|---|---|
| **RBA Login Dataset** | Yes | Yes, two columns | CC BY 4.0 | Synthesised, pseudonymous | **Main public dataset** |
| **Splunk attack_data (T1110.003)** | Mostly, check on download | Attack by construction, no normal class | Apache-2.0 | Lab-generated | **Optional**: a realistic spray for a demo fixture |
| **Loghub OpenSSH** | Yes, after parsing | **None** | Research and academic use (exact licence unconfirmed) | Real public IP addresses | **Proposed reference only**: attack rates for the generated priority scenarios, not scored |
| **LANL cyber1** | **No IP addresses**, relative time | Red-team compromises only | CC0 | Real, de-identified | **Not used** unless time allows |

See [What we still generate](#what-we-still-generate) for the two places made-up data is still needed.

## 1. RBA Login Dataset: main public dataset

- **Source.** Zenodo record [6782156](https://zenodo.org/record/6782156), one file `rba-dataset.zip`, 1.1 GB (md5 `cc1b1078b3929650e6c08678caffcc57`).
- **What it is.** Over 33 million login attempts by over 3.3 million users, synthesised from the real login behaviour of a Norwegian single-sign-on service between February 2020 and February 2021. User IDs are random pseudonyms and IP addresses were randomly generated. The authors say the values are artificial and not meant for production use, which is fine for a prototype evaluation.
- **Licence and citation.** CC BY 4.0. Cite: S. Wiefling, P. R. Jørgensen, S. Thunem and L. Lo Iacono, "Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service", *ACM Transactions on Privacy and Security*, 2022, doi:10.1145/3546069.

**Field mapping**

| Event field | From RBA | Note |
|---|---|---|
| `event_id` | Generated (UUID v4) | One per row |
| `account_id` | User ID | A signed 64-bit number stored as text, for example `-4324475583306591935`; well under 64 characters |
| `account_known` | `true` | Every RBA user exists in the service. RBA has no attempts on unknown usernames |
| `timestamp` | Login Timestamp | Text such as `2020-02-03 12:43:30.772`. Drop the milliseconds and add `Z`. The timezone is not stated, so it is treated as UTC throughout |
| `result` | Login Successful | `success` or `failure`. RBA has no `rate_limited` |
| `source` | IP Address | Synthetic addresses. All addresses in the first 2 million rows are valid. Some are in `10.0.0.0/8`, which the authors use for addresses they had to invent |

**Labels.** An event is suspicious if **Is Account Takeover** is true (flagged by the service's incident response team) or **Is Attack IP** is true (the address appears in a known-attacker list). Is Attack IP marks the address, not the intent of each attempt, so it adds label noise. The results report how many suspicious windows come from each label.

### What the RBA file contains

Downloaded on 14 December 2026 to `LoginLens-data/rba/rba-dataset.zip` next to the repository (1,093,700,330 bytes; md5 `cc1b1078b3929650e6c08678caffcc57`, matching Zenodo). The zip holds one CSV, `rba-dataset.csv` (9.05 GB), plus the authors' README, RESULTS and LICENSE.

- **Columns:** `index`, `Login Timestamp`, `User ID`, `Round-Trip Time [ms]`, `IP Address`, `Country`, `Region`, `City`, `ASN`, `User Agent String`, `Browser Name and Version`, `OS Name and Version`, `Device Type`, `Login Successful`, `Is Attack IP`, `Is Account Takeover`.
- **Rows:** 31,269,264, from 2020-02-03 12:43:30 to 2021-02-28 23:59:58. The authors' "over 33 million" is the original data, not this file.
- **Outcomes:** 12,541,442 successful (40.1%) and 18,727,822 failed (59.9%).
- **Labels:** 3,096,977 rows from an attack IP (9.9%); 141 account takeover rows, 77 of them also from an attack IP (76 successful, 1 failed). Label-positive rows (either flag): 3,096,977 + 141 − 77 = **3,097,041**, of which 3,096,900 are attack-IP only.

| Is Attack IP | Is Account Takeover | Failed | Successful |
|---|---|---|---|
| No | No | 16,435,336 | 11,736,887 |
| Yes | No | 2,292,485 | 804,415 |
| No | Yes | 0 | 64 |
| Yes | Yes | 1 | 76 |

**What this means for the evaluation**

- **Failures are normal here.** Across the whole file, 16,435,336 of the 28,172,287 attempts from addresses not on the attack list fail (58%). This figure is for the full archive, not the 12-week block. Thresholds set for an office where employees rarely mistype (R1 at five failures) are likely to fire often on normal RBA activity. This is exactly what tuning on validation data is for, and the false-alert count is a result to report, not a reason to drop the dataset.
- **The positive label is mostly "attack IP".** 3,096,900 of the 3,097,041 label-positive rows are positive only because their address is on a known-attacker list. That marks the address's reputation, not the intent of each attempt, so some label-positive windows will look ordinary, and some label-negative windows may contain abuse no list recognised. Results use **label-positive** and **label-negative**, not "attack" and "normal", and report windows that are attack-IP only, takeover only, both and neither.
- **Account takeovers are too rare to score on their own.** There are 141 takeover rows in 31 million, and 5 in the test fortnight. The number of distinct windows those 5 rows fall in has not been counted yet, and a takeover row can share a window with other rows. They are walked through as examples. R3 is still scored, against the combined label.
- **Time of day means nothing here.** The timezone is unknown and the authors randomised the timestamps a little. The point that the model's three counts cannot see time of day or order is shown with two small handmade examples, not scored.
- **No verified shared office.** RBA has no record of which users belong to an office or share a network, and its addresses were randomly generated. A check of the first 4,000,000 rows (3 February to 29 March 2020) found 161 R2 episodes at the starting threshold (unsuccessful attempts on 4 or more distinct accounts from one address within 10 minutes; a new episode starts after more than 10 minutes without a qualifying failure from that address): 139 with no attack-IP flag on the completing event and 22 with one. In **none** of them did every affected account meet the agreed familiarity criterion, so the priority would have lowered nothing in that period. Later periods have not been measured; the planned check runs the priority over the whole block. That is why the priority experiment uses made-up office scenarios.

**Using it in the evaluation**

The first 12 weeks, split by consecutive dates, chosen before anyone has looked at results. The exact dates are a proposed starting point; once fixed they are not changed after seeing results.

| Part | Dates (UTC, end exclusive) | Rows | Attack-IP rows | Takeovers | Failed |
|---|---|---|---|---|---|
| History (lookups only, never scored) | 3 Feb to 17 Feb 2020 | 1,021,839 | 100,981 | 11 | 534,261 |
| Training (normal windows fit the model) | 17 Feb to 30 Mar 2020 | 3,033,518 | 281,396 | 20 | 1,600,086 |
| Validation (choose cutoff and thresholds) | 30 Mar to 13 Apr 2020 | 1,022,036 | 111,639 | 7 | 585,569 |
| Test (run once) | 13 Apr to 27 Apr 2020 | 1,010,269 | 98,127 | 5 | 561,054 |

The four parts total 6,087,662 attempts.

- **Why by date.** RBA is a continuous log with no scenario identifier, so it cannot be split by whole scenario as the supervisor's method describes. It is split by consecutive dates instead. Each five-minute source window belongs to one period. A rule may use earlier events across the boundary, as it would during monitoring, but a decision is scored only in the period of the event that completed it. Sources and accounts recur across periods, so this measures performance on later activity in the same service. It does not establish performance on unseen users or independent incidents. **The team proceeds with this adaptation and tells the supervisor** ([D-19](decisions.md#d-19-rba-is-the-main-evaluation-dataset), [D-23](decisions.md#d-23-remaining-technical-decisions-settled)).
- **Replay order.** The offline mapping keeps each row's original millisecond timestamp and CSV `index`. Events are sorted by original timestamp, then index, and inserted one at a time before the rules run, so a rule can never see a later event, even within the same second.
- **Event IDs.** Each row gets a UUID v4 from a seeded random generator, so reruns give the same IDs. The RBA `index` and original timestamp are kept in a separate mapping file.

**What the training weeks look like.** Grouping the six training weeks by source and clock-aligned five-minute start (no model fitted; validation and test not examined):

| Training windows | Windows | Single-attempt windows | Share |
|---|---:|---:|---:|
| Label-negative | 2,204,133 | 1,851,793 | 84.01% |
| Label-positive | 207,308 | 161,213 | 77.76% |
| Total | 2,411,441 | 2,013,006 | 83.48% |

The two most common inputs are one success (1, 0, 0) and one failure (1, 1, 1). 114,903 label-positive and 838,265 label-negative training windows have exactly (1, 1, 1), and a fitted Isolation Forest gives all of them the same score. So the three counts can only separate busier windows. Address reputation, which drives most positive labels, is invisible in activity counts. The model would train on the 2,204,133 label-negative windows if no more rows are excluded. This limits what the features can show; it does not predict the test results.
- **Limits.** No office or shared-network meaning, no `rate_limited`, no unknown accounts, a high normal failure rate, address-level labels, and a class mix set by the original service, not by us. RBA comes from a consumer single-sign-on service, not an employee portal.

## 2. Splunk attack_data: suspicious spray examples

- **Source.** [splunk/attack_data](https://github.com/splunk/attack_data), folder `datasets/attack_techniques/T1110.003` (password spraying). The `purplesharp_*` folders are the closest fit, for example `purplesharp_remote_spray`, `purplesharp_invalid_users_ntlm` and `purplesharp_valid_users_kerberos`. Files are stored with Git LFS; download single files, not the whole repository (over 9 GB).
- **What it is.** Windows Security event logs recorded in a lab (attack_range with a fake Active Directory populated by BadBlood), generated by the PurpleSharp tool. `purplesharp_remote_spray` is described as "remote password spraying attack against one host using NTLM".
- **Licence and citation.** Apache-2.0, Splunk Inc. Cite the repository and the folders used.
- **Field mapping (check on download).** Failed and successful logon events become `failure` and `success`, the target user name becomes `account_id`, and the logon's source address becomes `source`. The event IDs, the number of target accounts and whether any normal activity is included were not stated on the pages read.
- **Labels.** Every attempt in a recording is part of the attack, so the whole recording is suspicious. There is no normal class.
- **Use.** Optional: one spray sequence, with its timing kept, can become a realistic demo fixture. It is not used for scoring.

## 3. Loghub OpenSSH: reference only

- **Source.** [Loghub](https://github.com/logpai/loghub) OpenSSH log, `SSH.tar.gz` on Zenodo record 8196385; 655,146 lines over about 28 days from one server, `LabSZ`. A 2,000-line sample is in the Loghub repository.
- **What it is.** A real internet-facing SSH server log: `Invalid user`, `Failed password`, `Too many authentication failures` and a few `Accepted password` lines. Timestamps have no year and no timezone.
- **Why it is not scored.** It has **no labels**. Loghub marks OpenSSH as unlabelled, and labelling it with our own rules would be circular. It also contains **real public IP addresses** and real reverse-DNS names, and Loghub says its logs are not anonymised.
- **Licence and citation.** The Loghub README says the data is freely available for research and academic work; confirm the exact licence file before use. Cite: J. Zhu, S. He, P. He, J. Liu and M. R. Lyu, "Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics", ISSRE 2023.
- **Use.** Proposed as a realism reference only, not yet downloaded or measured: attack rates, how many usernames a source tries, and common usernames, to inform the suspicious office scenarios. It comes from an internet-facing server, not an office, so it cannot show office realism. If used, the sample, extraction method and summary are recorded. If any lines are ever replayed, replace every IP address with a synthetic one first.

## 4. LANL cyber1: not used unless time allows

- **Source.** [LANL Comprehensive Multi-Source Cyber-Security Events](https://csr.lanl.gov/data/cyber1/): `auth.txt.gz` (7.2 GB) and `redteam.txt.gz`. Access needs a short form with an email address and intended use, which the person requesting it fills in.
- **What it is.** 58 days of real, de-identified authentication events from LANL's corporate network: 12,425 users and 17,684 computers, all replaced by IDs such as `U147` and `C625`.
- **Licence and citation.** CC0. Cite: A. D. Kent, "Comprehensive, Multi-Source Cybersecurity Events", Los Alamos National Laboratory, 2015, doi:10.17021/1179829.
- **Why it is not used now.**
  - **No IP addresses.** The source is a computer ID, so every source would have to be replaced with a made-up address.
  - **Relative time.** Time starts at 1 with no date, so a start date would be invented.
  - **Narrow labels.** The red-team file lists compromise events only (successful logons), not failed guessing, so R1 and R2 cases have no labels.
  - **Size.** Over 1.6 billion events across all files.
- **Possible later use.** A stretch check of R3-style cases if the core is finished early.

## What we still generate

Made-up data is used in exactly two places:

1. **The R2 priority experiment.** None of the public datasets has an office whose employees share one address and have signed in from it before, so the priority would never act on them. Generated office scenarios cover familiar typos, a benign new starter, suspicious activity from an unfamiliar or a familiar shared source, mixed histories and unknown accounts. See the Evaluation Plan, section 2.
2. **Fixtures for tests and the demo.** Automated tests need exact cases (exactly five failures, a success in between, tied timestamps, a `rate_limited` attempt, an unknown account), and the demo needs a clear story. These are never scored. Two of them also show what the model cannot see: the same counts at different times of day, and three failures then a success versus the reverse.

Unknown accounts, `rate_limited` attempts and time-of-day effects are not evaluated on RBA. The report lists them as limitations.

## Storage

Keep downloaded datasets **outside the repository**, for example in a sibling folder `LoginLens-data/`. RBA and LANL are far too large for GitHub. The repository's `.gitignore` also excludes `datasets/`, archives and raw logs in case a copy lands inside it. Record each file's source URL, download date and checksum in the evidence archive.

## Status

| Dataset | Downloaded | Field mapping confirmed | Used for |
|---|---|---|---|
| RBA | Yes, 14 December 2026 (checksum matches) | Yes, timezone treated as UTC | Main evaluation data (agreed) |
| Splunk T1110.003 | No | No | Optional demo fixture |
| Loghub OpenSSH | No | n/a | Proposed reference for priority scenarios (not yet used) |
| LANL cyber1 | No | n/a | Not used for now |
