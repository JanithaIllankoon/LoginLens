"""Reads and writes scenario CSV files: fixtures and generated office scenarios.

The columns are the agreed format (D-23). Only the six event fields may ever be
sent to the API. The rest stays in these files.
"""

import csv
from collections.abc import Iterable
from pathlib import Path

EVENT_FIELDS = ("event_id", "account_id", "account_known", "timestamp", "result",
                "source")
COLUMNS = ("scenario_id", "split", "label", "family", "group_id", "history_only",
           *EVENT_FIELDS)


def read_scenarios(path: Path) -> dict[str, list[dict]]:
    """The rows of each scenario in file order, with true and false as booleans."""
    scenarios: dict[str, list[dict]] = {}
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError(f"{path} doesn't have the agreed columns")
        for row in reader:
            for column in ("history_only", "account_known"):
                row[column] = {"true": True, "false": False}[row[column]]
            scenarios.setdefault(row["scenario_id"], []).append(row)
    return scenarios


def write_scenarios(path: Path, rows: Iterable[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                column: str(value).lower() if isinstance(value, bool) else value
                for column, value in row.items()
            })


def event_fields(row: dict) -> dict:
    """Only the six fields the API accepts, so labels can't be sent by mistake.

    A fixture row also has things like label "suspicious". Those are the answers,
    so the live system must never see them.
    """
    return {field: row[field] for field in EVENT_FIELDS}
