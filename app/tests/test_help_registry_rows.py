"""The help grid: its rows equal what they were before BP-S11b (golden recorded before the change), apart from the new Summary column.

The grid is HOME's too (`help_registry`), so a new summary or help text must not change a description, a category or an example.
"""
import json
from pathlib import Path

from app.modules.help_registry import registry_rows

GOLDEN = Path(__file__).parent / "golden" / "help_registry_rows.json"


def _without_summary(rows):
    return [{key: value for key, value in row.items() if key != "Summary"} for row in rows]


def test_the_rows_equal_the_golden_apart_from_the_summary():
    assert _without_summary(registry_rows()) == json.loads(GOLDEN.read_text())


def test_every_row_has_a_summary_and_no_description_is_missing():
    rows = registry_rows()
    assert rows
    for row in rows:
        assert row["Summary"].strip(), row["Name"]
        assert row["Description"].strip() and row["Description"] != "No description provided.", row["Name"]
