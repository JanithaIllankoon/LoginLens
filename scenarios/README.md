# Synthetic scenarios

Planned. No files yet.

Labelled login scenarios with fictional accounts, sources and timestamps, generated once by a script with a recorded seed: ordinary sign-ins, shared-network activity and suspicious patterns. The supervisor also allows public datasets (for example from Kaggle) if they can be mapped to the six event fields with labels, their licence allows it and they contain no real personal data ([D-17](../docs/decisions.md#d-17-test-data-public-datasets-or-our-own)). Record each dataset's source, licence and version.

**Datasets in use:** none recorded yet. List the team's prepared datasets here. The case families are listed in the [Evaluation Plan](../docs/LoginLens%20Evaluation%20Plan.docx).

- Complete scenarios, with their earlier history and any near-duplicate variants, are split into training, validation and held-out test sets, so events from one scenario stay together. The test set is used only for final results.
- Labels, split and scenario metadata stay in the offline files. They are never sent to the API, shown on the dashboard or used as model features.
- Demo and debugging fixtures are kept separate from the training, validation and test sets. Only demo fixtures are replayed through the API, and only the six event fields are sent.
