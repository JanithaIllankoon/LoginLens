# Offline ML experiment

Planned. No code yet.

One standalone Python script (no notebook required) that groups events into five-minute windows per source, trains Isolation Forest on normal training windows, and compares it with rules R1–R3 on the same held-out windows. Features: total attempts, unsuccessful attempts and distinct accounts with unsuccessful attempts.

The data is the independent RBA Login Dataset, split by date ([docs/datasets.md](../docs/datasets.md)). The script reports precision, recall, false alerts, missed detections and a paired table of where the methods agree and disagree. It is not used by the live dashboard and never blocks a sign-in.

The method is defined in the [Evaluation Plan](../docs/LoginLens%20Evaluation%20Plan.docx) and explained step by step in the [Machine Learning Evaluation](../docs/LoginLens%20Machine%20Learning%20Evaluation.docx). Outputs in `ml/output/` are git-ignored and handed over through the evidence archive (see the [README](../README.md#evidence-archive)).

Owner: data and ML lead.
