"""The complete run of a draft before its export for HOME (items 668 to 670 and 696): what HOME's opening found, as a short list with the place of each failure.
No Shiny imports. Words PROVISIONAL.

A recipe is exported for HOME only when EVERY table has example data and every table is built and every figure drawn. Not a failure: an advice, a warning (a plot with
very many rows), a figure of a table with no row. A fault of the machine or of the app is said as that and is not a fault of the recipe.

# @deps
# provides: class:RunLine, class:RunReport, function:report_of
# consumes: app/shared/opening_build.py (OpeningResult)
# consumed_by: app/blueprint/screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md (6.2)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Tuple

from app.shared.opening_build import OpeningFailure, OpeningResult

NO_DATA_DO = "Add a data file for each (invented data is enough; Test Lab makes it from a real file)."
NOT_TRIED = "The tables and figures were not tried"


@dataclass(frozen=True)
class RunLine:
    """One line of the list. `key`: the tree key that opens the place (with its step), "" when the line has no place."""
    text: str
    key: str = ""


@dataclass(frozen=True)
class RunReport:
    complete: bool                          # every table built and every figure drawn: the recipe may be exported for HOME
    summary: str
    lines: Tuple[RunLine, ...] = ()
    stopped: bool = False                   # the machine or the app, not the recipe: another try may give another answer
    refused: bool = False                   # HOME's gate refuses the recipe: the export says it in HOME's words


def refused_report(text: str) -> RunReport:
    return RunReport(False, f"{NOT_TRIED}: {text}", refused=True)


def no_data_report(tables: Sequence[RunLine]) -> RunReport:
    n = len(tables)
    return RunReport(False, f"{NOT_TRIED}: {n} {'table has' if n == 1 else 'tables have'} no example data. {NO_DATA_DO}", tuple(tables))


def unread_data_report(files: Sequence[RunLine]) -> RunReport:
    return RunReport(False, f"{NOT_TRIED}: the example data cannot be read. This is about the data file, not about the recipe.", tuple(files))


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def report_of(found: OpeningResult, key_of: Callable[[OpeningFailure], str]) -> RunReport:
    """The report of an opening that was run. `key_of` gives the tree key of a failure's place."""
    if found.stopped:
        return RunReport(False, f"The run could not be finished, so nothing is known about the rest. {found.stopped}",
                         tuple(RunLine(f.text, key_of(f)) for f in found.failures), stopped=True)
    built = found.tables_total - len(found.tables_not_built)
    drawn = found.plots_total - len(found.plots_not_drawn)
    parts = [f"{_count(built, 'table', 'tables')} built", f"{_count(drawn, 'figure', 'figures')} drawn"]
    if found.empty_figures:
        parts[-1] += f" ({_count(len(found.empty_figures), 'of them is', 'of them are')} of a table with no row)"
    failed_tables = sum(1 for f in found.failures if f.kind == "table")
    failed_plots = sum(1 for f in found.failures if f.kind == "plot")
    if failed_tables:
        parts.append(f"{_count(failed_tables, 'table', 'tables')} failed")
    if failed_plots:
        parts.append(f"{_count(failed_plots, 'figure', 'figures')} failed")
    lines = [RunLine(f.text, key_of(f)) for f in found.failures]
    said = {f.text for f in found.failures}
    lines += [RunLine(text) for text in (*found.problems, *found.warnings) if not any(text in one for one in said)]
    complete = found.ok and not found.tables_not_built and not found.plots_not_drawn
    return RunReport(complete, ", ".join(parts) + ".", tuple(lines))


__all__ = ["NO_DATA_DO", "RunLine", "RunReport", "no_data_report", "refused_report", "report_of", "unread_data_report"]
