"""The databases match the data model in docs/architecture.md."""

import re
from pathlib import Path

import pytest

from common import db

ARCHITECTURE = Path(__file__).parent.parent / "docs" / "architecture.md"


def documented_tables(database: str) -> dict[str, set[str]]:
    """Read the table and column names from the document's Data model section."""
    text = ARCHITECTURE.read_text(encoding="utf-8")
    section = re.search(rf"### {database}\n(.*?)(?=\n##|\nIndexes)", text, re.S)[1]
    tables = {}
    for table, columns in re.findall(r"^\| `(\w+)` \| (.*) \|$", section, re.M):
        columns = re.sub(r"\([^)]*\)", "", columns)  # drop notes in brackets
        tables[table] = set(re.findall(r"`(\w+)`", columns))
    return tables


@pytest.mark.parametrize("name", ["portal", "monitor"])
def test_schema_matches_the_documented_data_model(name, request):
    app = request.getfixturevalue(f"{name}_app")
    conn = db.connect(app.config["DATABASE"])
    tables = [row["name"] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")]
    actual = {
        table: {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        for table in tables
    }
    conn.close()

    assert actual == documented_tables(f"{name}.db")
