"""Detection engine. Plain Python and sqlite3, no Flask (D-05).

The live app and the offline experiment both call run(event, conn).
"""

from .engine import run
from .models import Finding, LoginEvent

__all__ = ["Finding", "LoginEvent", "run"]
