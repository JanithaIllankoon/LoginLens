"""Turns the first 12 weeks of the RBA Login Dataset into LoginLens events (M1).

The dataset, its labels and the dates below are described in docs/datasets.md.
"""

import ipaddress
import random
import uuid
from collections.abc import Iterable, Iterator
from typing import NamedTuple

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
    """Which part of the 12 weeks a row belongs to, or None if it is outside."""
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
    new_id = random.Random(EVENT_ID_SEED)
    checked_sources = set()
    previous = ("", -1)

    for row in rows:
        index, original, user, source, successful, attack_ip, takeover = (
            row[column] for column in columns)
        position = (original, int(index))
        if position <= previous:
            raise ValueError(f"RBA row {index} is out of time order")
        previous = position

        split = split_for(original)
        if split is None:
            return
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
            mapping=(event_id, original, index),
        )
