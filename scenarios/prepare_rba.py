"""Turns the first 12 weeks of the RBA Login Dataset into LoginLens events (M1).

The dataset, its labels and the dates below are described in docs/datasets.md.
Run it from the repository folder:

    python -m scenarios.prepare_rba

It reads ../LoginLens-data/rba/rba-dataset.zip and writes two files to
../LoginLens-data/prepared/: the events, and a mapping back to the original rows.
Only the manifest, scenarios/rba-manifest.json, belongs in the repository.

Example, the first RBA row (unused columns left out) and the event it becomes:

    2020-02-03 12:43:30.772, user -4324475583306591935, 10.0.65.171,
        successful False, attack IP False, takeover False
    2020-02-03T12:43:30Z, account -4324475583306591935, 10.0.65.171,
        failure, is_attack_ip false, is_account_takeover false, history
"""

import argparse
import csv
import hashlib
import io
import ipaddress
import json
import random
import uuid
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import NamedTuple

REPOSITORY = Path(__file__).parent.parent
DATA = REPOSITORY.parent / "LoginLens-data"
MANIFEST = REPOSITORY / "scenarios" / "rba-manifest.json"

RBA_CSV = "rba-dataset.csv"
RBA_MD5 = "cc1b1078b3929650e6c08678caffcc57"  # as published on Zenodo

# Works like studying for an exam:
#   history     2 weeks   background for lookups, never scored
#   train       6 weeks   the model learns from this
#   validation  2 weeks   the mock exam, used to choose the limits
#   test        2 weeks   the real exam, scored once at the very end
#
# Split by date, not randomly. A random split would let the model learn from
# logins that happened after the ones it is tested on, like seeing the exam early.
#
# UTC dates. Each part starts at 00:00 on its start date and stops just before
# its end date. Agreed before any results (D-19), so don't change them.
SPLITS = (
    ("history", "2020-02-03", "2020-02-17"),
    ("train", "2020-02-17", "2020-03-30"),
    ("validation", "2020-03-30", "2020-04-13"),
    ("test", "2020-04-13", "2020-04-27"),
)

EVENT_ID_SEED = 42  # the same seed always gives the same event IDs

EVENT_COLUMNS = ("event_id", "account_id", "account_known", "timestamp", "result",
                 "source", "is_attack_ip", "is_account_takeover", "split")
MAPPING_COLUMNS = ("event_id", "original_timestamp", "rba_index")

RBA_COLUMNS = ("index", "Login Timestamp", "User ID", "IP Address",
               "Login Successful", "Is Attack IP", "Is Account Takeover")

_TRUE_FALSE = {"True": "true", "False": "false"}
_RESULT = {"True": "success", "False": "failure"}


class PreparedRow(NamedTuple):
    event: tuple[str, ...]    # in EVENT_COLUMNS order
    mapping: tuple[str, ...]  # in MAPPING_COLUMNS order


def split_for(original_timestamp: str) -> str | None:
    """Which part of the 12 weeks a row belongs to, or None if it is outside.

    2020-02-16 23:59:59.999 is history. One millisecond later is train. Comparing
    the text is enough, because year-month-day text sorts in date order.
    """
    for name, start, end in SPLITS:
        if start <= original_timestamp < end:
            return name
    return None


def prepare_rows(rows: Iterable[list[str]]) -> Iterator[PreparedRow]:
    """Convert RBA rows, header first, and stop at the end of the 12 weeks.

    The rows must already be in time order, because the rules are replayed in
    this order later. A row out of order stops the run instead of being hidden.
    """
    rows = iter(rows)
    header = next(rows)
    columns = [header.index(name) for name in RBA_COLUMNS]
    # looks random, but the same seed gives the same IDs in the same order, so
    # everyone who runs this gets identical files
    new_id = random.Random(EVENT_ID_SEED)
    checked_sources = set()
    previous = ("", -1)

    for row in rows:
        index, original, user, source, successful, attack_ip, takeover = (
            row[column] for column in columns)
        # each row must come after the one before it: later time, or the same
        # millisecond with a higher row number
        position = (original, int(index))
        if position <= previous:
            raise ValueError(f"RBA row {index} is out of time order")
        previous = position

        split = split_for(original)
        if split is None:
            return  # past the 12 weeks. The file is in time order, so we are done
        # check each address only once, because many repeat thousands of times
        if source not in checked_sources:
            ipaddress.ip_address(source)  # raises ValueError if it isn't one
            checked_sources.add(source)

        event_id = str(uuid.UUID(int=new_id.getrandbits(128), version=4))
        yield PreparedRow(
            event=(
                event_id,
                user,
                "true",  # every RBA user exists in the service
                original[:10] + "T" + original[11:19] + "Z",  # whole seconds
                _RESULT[successful],
                source,
                _TRUE_FALSE[attack_ip],
                _TRUE_FALSE[takeover],
                split,
            ),
            # the way back to the original row, with its milliseconds
            mapping=(event_id, original, index),
        )


def check_dataset(path: Path, expected_md5: str) -> None:
    """Stop if the download is incomplete or is a different version.

    An md5 is a fingerprint of the whole file. If one byte differs, it changes.
    """
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "md5").hexdigest()
    if actual != expected_md5:
        raise ValueError(f"{path} has md5 {actual}, expected {expected_md5}")


def write_files(rows: Iterable[PreparedRow], events_path: Path,
                mapping_path: Path) -> dict[str, dict[str, int]]:
    """Write both files and return the counts for each part of the split."""
    counts = {name: dict.fromkeys(
        ("rows", "failed", "attack_ip", "takeover", "label_positive"), 0)
        for name, _, _ in SPLITS}
    seen_ids = set()

    with (events_path.open("w", encoding="utf-8", newline="") as events_file,
          mapping_path.open("w", encoding="utf-8", newline="") as mapping_file):
        events = csv.writer(events_file, lineterminator="\n")
        mapping = csv.writer(mapping_file, lineterminator="\n")
        events.writerow(EVENT_COLUMNS)
        mapping.writerow(MAPPING_COLUMNS)
        for row in rows:
            events.writerow(row.event)
            mapping.writerow(row.mapping)

            event_id, _, _, _, result, _, attack_ip, takeover, split = row.event
            seen_ids.add(event_id)
            part = counts[split]
            part["rows"] += 1
            part["failed"] += result == "failure"
            part["attack_ip"] += attack_ip == "true"
            part["takeover"] += takeover == "true"
            # either label is enough, and a row with both still counts once
            part["label_positive"] += "true" in (attack_ip, takeover)

    if len(seen_ids) != sum(part["rows"] for part in counts.values()):
        raise ValueError("Two rows got the same event ID")
    return counts


def check_both_labels(counts: dict[str, dict[str, int]]) -> None:
    """Stop if validation or test has only one kind of label.

    Example: with no attacks in the test part, "how many attacks did we catch?"
    would be 0 out of 0, which says nothing.
    """
    for name in ("validation", "test"):
        if not 0 < counts[name]["label_positive"] < counts[name]["rows"]:
            raise ValueError(f"The {name} part doesn't have both labels")


def build_manifest(counts: dict[str, dict[str, int]], md5: str,
                   outputs: Iterable[Path]) -> dict:
    """What was prepared, from what, so anyone can check or repeat it."""
    hashes = {}
    for path in outputs:
        with path.open("rb") as file:
            hashes[path.name] = hashlib.file_digest(file, "sha256").hexdigest()
    return {
        "dataset": "RBA Login Dataset (Wiefling et al., 2022, doi:10.1145/3546069)",
        "licence": "CC BY 4.0",
        "dataset_md5": md5,
        "timezone": "not stated by the authors, treated as UTC",
        "event_id_seed": EVENT_ID_SEED,
        "splits": {
            name: {"start": start, "end_exclusive": end, **counts[name]}
            for name, start, end in SPLITS
        },
        "total_rows": sum(part["rows"] for part in counts.values()),
        "sha256": hashes,
    }


def prepare(dataset: Path, output: Path, manifest: Path, md5: str = RBA_MD5) -> dict:
    """The whole job: check the download, convert, count, then save the manifest."""
    check_dataset(dataset, md5)
    output.mkdir(parents=True, exist_ok=True)
    events, mapping = output / "rba-events.csv", output / "rba-mapping.csv"

    # read row by row straight from the zip, so the 9 GB is never all in memory
    with zipfile.ZipFile(dataset).open(RBA_CSV) as file:
        rows = csv.reader(io.TextIOWrapper(file, "utf-8", newline=""))
        counts = write_files(prepare_rows(rows), events, mapping)
    check_both_labels(counts)

    result = build_manifest(counts, md5, (events, mapping))
    manifest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8",
                        newline="\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare the RBA evaluation data.")
    parser.add_argument("--dataset", type=Path, default=DATA / "rba" / "rba-dataset.zip")
    parser.add_argument("--output", type=Path, default=DATA / "prepared")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    options = parser.parse_args()

    result = prepare(options.dataset, options.output, options.manifest)
    for name, part in result["splits"].items():
        print(f"{name:<11}{part['rows']:>10,} rows, {part['label_positive']:,} positive")
    print(f"{'total':<11}{result['total_rows']:>10,} rows")


if __name__ == "__main__":
    main()
