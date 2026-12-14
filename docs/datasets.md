# Datasets

The supervisor allows a public dataset (for example from Kaggle) or data we create ourselves ([D-17](decisions.md#d-17-test-data-public-datasets-or-our-own)). This page assesses the four public datasets the team prepared against the conditions in D-17, and says how each one would be used.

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
| **Splunk attack_data (T1110.003)** | Mostly, check on download | Attack by construction, no normal class | Apache-2.0 | Lab-generated | **Suspicious spray examples** mixed with generated normal activity, and demo fixtures |
| **Loghub OpenSSH** | Yes, after parsing | **None** | Research and academic use (exact licence unconfirmed) | Real public IP addresses | **Reference only**: realistic attack rates and usernames, not scored |
| **LANL cyber1** | **No IP addresses**, relative time | Red-team compromises only | CC0 | Real, de-identified | **Not used** unless time allows |

Generated data is still needed for the cases none of these contain. See [What we still generate](#what-we-still-generate).

## 1. RBA Login Dataset: main public dataset

- **Source.** Zenodo record [6782156](https://zenodo.org/record/6782156), one file `rba-dataset.zip`, 1.1 GB (md5 `cc1b1078b3929650e6c08678caffcc57`).
- **What it is.** Over 33 million login attempts by over 3.3 million users, synthesised from the real login behaviour of a Norwegian single-sign-on service between February 2020 and February 2021. User IDs are random pseudonyms and IP addresses were randomly generated. The authors say the values are artificial and not meant for production use, which is fine for a prototype evaluation.
- **Licence and citation.** CC BY 4.0. Cite: S. Wiefling, P. R. Jørgensen, S. Thunem and L. Lo Iacono, "Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service", *ACM Transactions on Privacy and Security*, 2022, doi:10.1145/3546069.

**Field mapping**

| Event field | From RBA | Note |
|---|---|---|
| `event_id` | Generated (UUID v4) | One per row |
| `account_id` | User ID | A signed 64-bit number stored as text, for example `-4324475583306591935`; well under 64 characters |
| `account_known` | `true` | Every RBA user exists in the service. RBA has no attempts on unknown usernames, so that case is generated |
| `timestamp` | Login Timestamp | Text such as `2020-02-03 12:43:30.772`. Drop the milliseconds and add `Z`. The timezone is not stated, so it is treated as UTC throughout |
| `result` | Login Successful | `success` or `failure`. RBA has no `rate_limited` |
| `source` | IP Address | Synthetic addresses. All addresses in the first 2 million rows are valid. Some are in `10.0.0.0/8`, which the authors use for addresses they had to invent |

**Labels.** An event is suspicious if **Is Account Takeover** is true (flagged by the service's incident response team) or **Is Attack IP** is true (the address appears in a known-attacker list). Is Attack IP marks the address, not the intent of each attempt, so it adds label noise. The results report how many suspicious windows come from each label.

### What the RBA file contains

Downloaded on 14 December 2026 to `LoginLens-data/rba/rba-dataset.zip` next to the repository (1,093,700,330 bytes; md5 `cc1b1078b3929650e6c08678caffcc57`, matching Zenodo). The zip holds one CSV, `rba-dataset.csv` (9.05 GB), plus the authors' README, RESULTS and LICENSE.

- **Columns:** `index`, `Login Timestamp`, `User ID`, `Round-Trip Time [ms]`, `IP Address`, `Country`, `Region`, `City`, `ASN`, `User Agent String`, `Browser Name and Version`, `OS Name and Version`, `Device Type`, `Login Successful`, `Is Attack IP`, `Is Account Takeover`.
- **Rows:** 31,269,264, from 2020-02-03 12:43:30 to 2021-02-28 23:59:58. The authors' "over 33 million" is the original data, not this file.
- **Outcomes:** 12,541,442 successful (40.1%) and 18,727,822 failed (59.9%).
- **Labels:** 3,096,977 rows from an attack IP (9.9%); 141 account takeovers, 76 of them also from an attack IP.

| Is Attack IP | Is Account Takeover | Failed | Successful |
|---|---|---|---|
| No | No | 16,435,336 | 11,736,887 |
| Yes | No | 2,292,485 | 804,415 |
| No | Yes | 0 | 64 |
| Yes | Yes | 1 | 76 |

**What this means for the evaluation**

- **Failures are normal here.** 58% of attempts from addresses not on the attack list fail. Thresholds set for an office where employees rarely mistype (R1 at five failures) are likely to fire often on normal RBA activity. This is exactly what tuning on validation data is for, and the false-alert count is a result to report, not a reason to drop the dataset.
- **The suspicious label is mostly "attack IP".** 99.99% of suspicious rows are labelled only because their address is on a known-attacker list. That marks the address, not the intent of each attempt, so some "suspicious" windows will look ordinary. The results say how many suspicious windows come from each label.
- **Account takeovers are too rare to score R3.** With 141 takeovers in 31 million rows, a test split may hold only a handful. They are walked through as examples, and R3 is scored mainly on generated scenarios.
- **Time of day means nothing here.** The timezone is unknown and the authors randomised the timestamps a little, so time-of-day checks use generated data only.

**Using it in the evaluation (proposed, team to confirm)**

- **Size.** Use a subset, not all 33 million rows: for example a block of consecutive weeks, chosen before anyone looks at results.
- **Split.** RBA has no scenarios, so it is split by **whole consecutive days**: earlier days for training, then validation, then test. Earlier days are still available for history lookups but are only scored in their own split.
- **Limits.** No office or shared-network meaning, no `rate_limited`, no unknown accounts, and a class mix set by the original service, not by us.

## 2. Splunk attack_data: suspicious spray examples

- **Source.** [splunk/attack_data](https://github.com/splunk/attack_data), folder `datasets/attack_techniques/T1110.003` (password spraying). The `purplesharp_*` folders are the closest fit, for example `purplesharp_remote_spray`, `purplesharp_invalid_users_ntlm` and `purplesharp_valid_users_kerberos`. Files are stored with Git LFS; download single files, not the whole repository (over 9 GB).
- **What it is.** Windows Security event logs recorded in a lab (attack_range with a fake Active Directory populated by BadBlood), generated by the PurpleSharp tool. `purplesharp_remote_spray` is described as "remote password spraying attack against one host using NTLM".
- **Licence and citation.** Apache-2.0, Splunk Inc. Cite the repository and the folders used.
- **Field mapping (check on download).** Failed and successful logon events become `failure` and `success`, the target user name becomes `account_id`, and the logon's source address becomes `source`. The event IDs, the number of target accounts and whether any normal activity is included were not stated on the pages read.
- **Labels.** Every attempt in a recording is part of the attack, so the whole recording is suspicious. There is no normal class.
- **Use.** Insert the spray sequences, with their timing kept, into generated normal activity as suspicious scenarios, and use one as a demo fixture.

## 3. Loghub OpenSSH: reference only

- **Source.** [Loghub](https://github.com/logpai/loghub) OpenSSH log, `SSH.tar.gz` on Zenodo record 8196385; 655,146 lines over about 28 days from one server, `LabSZ`. A 2,000-line sample is in the Loghub repository.
- **What it is.** A real internet-facing SSH server log: `Invalid user`, `Failed password`, `Too many authentication failures` and a few `Accepted password` lines. Timestamps have no year and no timezone.
- **Why it is not scored.** It has **no labels**. Loghub marks OpenSSH as unlabelled, and labelling it with our own rules would be circular. It also contains **real public IP addresses** and real reverse-DNS names, and Loghub says its logs are not anonymised.
- **Licence and citation.** The Loghub README says the data is freely available for research and academic work; confirm the exact licence file before use. Cite: J. Zhu, S. He, P. He, J. Liu and M. R. Lyu, "Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics", ISSRE 2023.
- **Use.** As a realism reference only: real attack rates, how many usernames a source tries, and common usernames, to make generated suspicious scenarios believable. If any lines are ever replayed, replace every IP address with a synthetic one first.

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

None of the public datasets has an office whose employees share one address, or a history that makes them familiar with it. Generated scenarios are still needed for:

- shared-office typos, a benign new starter, and suspicious activity from a familiar or unfamiliar shared source (the R2 priority evaluation);
- attempts on unknown accounts and `rate_limited` attempts;
- the R3 ordering pairs (three failures then a success, and the reverse);
- matched controls at different times of day (the model limitation test);
- the demo fixtures.

## Storage

Keep downloaded datasets **outside the repository**, for example in a sibling folder `LoginLens-data/`. RBA and LANL are far too large for GitHub. The repository's `.gitignore` also excludes `datasets/`, archives and raw logs in case a copy lands inside it. Record each file's source URL, download date and checksum in the evidence archive.

## Status

| Dataset | Downloaded | Field mapping confirmed | Used for |
|---|---|---|---|
| RBA | Yes, 14 December 2026 (checksum matches) | Yes, timezone treated as UTC | Main public dataset (proposed) |
| Splunk T1110.003 | No | No | Suspicious spray examples, demo (proposed) |
| Loghub OpenSSH | No | n/a | Realism reference (proposed) |
| LANL cyber1 | No | n/a | Not used for now (proposed) |
