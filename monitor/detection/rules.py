"""Rules R1 to R3, as defined in docs/detection-rules.md.

To build here: D2. Each rule is check(event, conn) -> Finding | None. Add it to
RULES, then turn it on in config.ENABLED_RULES.
"""

import sqlite3
from collections.abc import Callable

from .models import Finding, LoginEvent

Rule = Callable[[LoginEvent, sqlite3.Connection], Finding | None]

RULES: dict[str, Rule] = {}
