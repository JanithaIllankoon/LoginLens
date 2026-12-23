# Scenarios and evaluation data

Planned. Only the empty fixture file with the agreed columns exists (`fixtures/fixtures.csv`). Large downloaded datasets are kept outside the repository (see [docs/datasets.md](../docs/datasets.md#storage)).

The data has three parts ([D-19](../docs/decisions.md#d-19-rba-is-the-main-evaluation-dataset)):

1. **RBA evaluation data.** The independent RBA Login Dataset is the main data for comparing the rules with Isolation Forest. A preparation script converts its first 12 weeks to the six event fields plus the label columns and the split by date. Only the script and the split manifest live here; the data stays outside the repository.
2. **Generated priority scenarios.** Office scenarios for the R2 priority experiment, generated once by a script with a recorded seed: familiar typos, a benign new starter, suspicious activity from an unfamiliar or a familiar shared source, mixed histories and unknown accounts. Each scenario stays whole.
3. **Fixtures.** Small handmade cases for automated tests and the demo. Never scored.

Each part has its own manifest, never mixed:

- **RBA date manifest:** the four periods (`history`, `train`, `validation`, `test`) with dates, row counts and the dataset checksum.
- **Priority manifest:** the generated office scenarios, all test-only, with their family, intended label, and whether each episode was intended, triggered or excluded at the frozen R2.
- **Fixtures:** test and demo cases. The earlier demo file (`demo-scenarios.csv` in the audit folder) lacks `family`, `group_id` and `history_only`; when it is migrated, those default to `demo`, the scenario ID and `false`.

Labels, splits and scenario metadata stay in offline files. They are never sent to the API, shown on the dashboard or used as model features. Only fixtures are replayed through the API, and only with the six event fields.
