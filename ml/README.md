# Offline ML experiment

Planned. No code yet. The input is ready: `python -m scenarios.prepare_rba` writes `LoginLens-data/prepared/rba-events.csv` ([details](../scenarios/README.md)), so the next task is M3, windows and features. Don't score the `test` part until the freeze. It is used once. Install its packages with `python -m pip install -r ml/requirements.txt`, and run scripts from the repository folder so they can import `monitor.detection`.

One standalone Python script (no notebook required) that groups events into five-minute windows per source, trains Isolation Forest on normal training windows, and compares it with rules R1–R3 on the same held-out windows. Features: total attempts, unsuccessful attempts and distinct accounts with unsuccessful attempts.

The data is the independent RBA Login Dataset, split by date ([docs/datasets.md](../docs/datasets.md)). The script reports precision, recall, false alerts, missed detections and a paired table of where the methods agree and disagree. It is not used by the live dashboard and never blocks a sign-in.

The method is defined in the [Evaluation Plan](../docs/LoginLens%20Evaluation%20Plan.docx) and explained step by step in the [Machine Learning Evaluation](../docs/LoginLens%20Machine%20Learning%20Evaluation.docx). Outputs in `ml/output/` are git-ignored and handed over through the evidence archive ([D-23](../docs/decisions.md#d-23-remaining-technical-decisions-settled)).

Owner: data and ML lead.
