# engine: python-polars (reads a Parquet file and compares all its columns)
"""Lines of a data file that are there more than once, the same in every column (D-0747): found, named, never removed.

What the user needs: unless a step removes it, such a line is counted as often as it is written, and nothing else would say so. EVERY column of the file is compared, also the columns the
recipe does not declare (they are not imported, but two lines that differ only there are not the same line), and the text of the cell as it is written, before
`strip`, `null_values` and the declared types. Two empty cells are equal. The finding is a warning: nothing is removed, changed or refused. A file whose lines
are meant to repeat is not wrong, and the words do not call it wrong.

A tab-separated file is not read once more for this: `ingestion.ingestor.check_row_widths`, which already reads every row, hands each row to `RepeatFinder`. Only when
a row's hash comes back is the file read a second time, to compare those rows exactly and to name their lines. A Parquet file has no such row read: `of_parquet`
compares its columns with Polars (one more read of the file).

# @deps
# provides: class:RepeatedLines, class:RepeatFinder, function:of_parquet
# consumed_by: libs/ingestion/src/ingestion/ingestor.py, app/shared/build.py
# doc: .claude/knowledge/decision_ledger.md (D-0747, D-0751), .claude/design/home_guardrails.md
# @end_deps
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional, Sequence, Tuple

import polars as pl

GROUPS_NAMED = 3      # PROVISIONAL: how many groups of equal lines a message names
NUMBERS_NAMED = 5     # PROVISIONAL: how many line numbers of one group a message names


@dataclass(frozen=True)
class RepeatedLines:
    """`groups`: the first `GROUPS_NAMED` groups of equal lines, each as (its first `NUMBERS_NAMED` numbers, how many lines it has); `group_count` and `line_count`:
    all of them. `unit`: "line" (a line of a text file; the header is line 1) or "row" (a row of a Parquet file; the first is row 1)."""
    groups: Tuple[Tuple[Tuple[int, ...], int], ...]
    group_count: int
    line_count: int
    unit: str = "line"

    @staticmethod
    def of(groups: Iterable[Sequence[int]], unit: str = "line") -> Optional["RepeatedLines"]:
        """From the numbers of every group of equal lines (in the order of their first line); None when there is none."""
        found = [list(numbers) for numbers in groups]
        if not found:
            return None
        named = tuple((tuple(numbers[:NUMBERS_NAMED]), len(numbers)) for numbers in found[:GROUPS_NAMED])
        return RepeatedLines(named, len(found), sum(len(numbers) for numbers in found), unit)

    def words(self, table: str) -> str:
        """The warning for one table (PROVISIONAL words)."""
        parts = []
        for numbers, size in self.groups:
            shown = [str(n) for n in numbers]
            if size > len(numbers):
                listed = ", ".join(shown) + f" and {size - len(numbers)} more"
            else:
                listed = ", ".join(shown[:-1]) + " and " + shown[-1]
            parts.append(f"{self.unit}s {listed}")
        more = self.group_count - len(self.groups)
        if more:
            parts.append(f"and {more} more group(s)")
        return (f"Table '{table}': {self.line_count} {self.unit}s of the file are the same as another {self.unit} in every column, in {self.group_count} group(s) "
                f"({'; '.join(parts)}). The app removes none of them; unless a step of the recipe or an audit step "
                "removes them, each is counted, so counts and sums can be too high. Check them in the file and remove the extra ones, unless they are meant to repeat.")


def _key(row: Sequence[str]) -> int:
    """One number per row, cheap to keep. Two different rows may share it (a field may hold the separator): `RepeatFinder.result` compares their fields."""
    return hash("\x1f".join(row))


class RepeatFinder:
    """The rows of a text file seen one at a time (`add`), keeping one hash per distinct row; `result` compares the rows whose hash came back."""

    def __init__(self) -> None:
        self._seen: set = set()
        self._again: set = set()

    def add(self, row: Sequence[str]) -> None:
        key = _key(row)
        if key in self._seen:
            self._again.add(key)
        else:
            self._seen.add(key)

    def result(self, rows: Callable[[], Iterator[Tuple[int, Sequence[str]]]]) -> Optional[RepeatedLines]:
        """`rows` reads the same rows again, as (line number, fields); it is asked only when a hash came back. Rows are compared field by field, so two rows that
        only share a hash are not reported."""
        if not self._again:
            return None
        groups: dict = {}
        for number, row in rows():
            if _key(row) in self._again:
                groups.setdefault(tuple(row), []).append(number)
        return RepeatedLines.of(numbers for numbers in groups.values() if len(numbers) > 1)


def of_parquet(path: Path) -> Optional[RepeatedLines]:
    """The rows of a Parquet file that are there more than once, all columns compared."""
    lf = pl.scan_parquet(path, glob=False)
    columns = lf.collect_schema().names()
    if not columns:
        return None
    # a hash per row first: comparing all the columns of every row at once takes far more memory than the usual answer (no row comes back) needs
    hashes = lf.select(hashed=pl.struct(columns).hash()).collect(engine="streaming").get_column("hashed")
    again = hashes.filter(hashes.is_duplicated()).unique()
    if again.is_empty():
        return None
    number = "row"
    while number in columns:
        number += "_"
    found = (lf.with_row_index(number, offset=1).filter(pl.struct(columns).hash().is_in(again.implode()))
             .group_by(columns, maintain_order=True).agg(pl.col(number)).filter(pl.col(number).list.len() > 1).select(number).collect())
    return RepeatedLines.of(found.get_column(number).to_list(), unit="row")
