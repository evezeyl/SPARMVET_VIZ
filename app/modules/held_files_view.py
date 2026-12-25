# engine: python-polars (counts the rows of a held file lazily, so that only the first rows are read)
"""The files a session holds for a recipe whose data is not complete yet (demo bug, Eve 2026-12-06; D-0310, D-0842, D-0970, D-0764; pure code, no Shiny).

A recipe with one table that has its file and another that has none is not usable: HOME draws no theater, so no Source choice and no "Path of the data" exist. The file that IS
there must still be seen (Eve: "there is still a file that is a source of data, we should be able to see the file with the hamming distances"). This module reads each held file
as the ingestion reads it (`orchestrator.read_source`: the declared types, before any step) and returns its first rows, or the plain reason it cannot be read. A table with no
file says it is waiting for its file. Nothing is written; the user's own file is never touched. PROVISIONAL words (the builder's).

@deps
provides: function:held_file_blocks
consumes: app/modules/orchestrator.py (read_source, session_files), app/modules/session_data.py (user_file_name)
consumed_by: app/handlers/home_theater.py
@end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

import polars as pl

PREVIEW_ROWS = 8
WAITING_LINE = "Waiting for its file."   # PROVISIONAL words (D-0970)


@dataclass(frozen=True)
class HeldFile:
    """One table of the recipe: its file name as the user knows it (None while it has none), the columns and first rows as read, the rows counted, or the plain reason."""
    table: str
    file_name: Optional[str]
    columns: Sequence[str] = ()
    rows: Sequence[Sequence[str]] = ()
    total_rows: Optional[int] = None
    problem: Optional[str] = None


def held_file_blocks(orchestrator, recipe_id: str, tables: Sequence[str]) -> List[HeldFile]:
    """One `HeldFile` per table of `tables` (the recipe's source tables, in the order given): the files the session holds are read read-only, a table without one is told waiting."""
    from app.modules.session_data import user_file_name
    held = orchestrator.session_files(recipe_id)
    blocks: List[HeldFile] = []
    for table in tables:
        stored = held.get(table)
        if stored is None:
            blocks.append(HeldFile(table, None, problem=WAITING_LINE))
            continue
        name = user_file_name(held, table, stored.path)
        try:
            lf = orchestrator.read_source(recipe_id, table)
            frame = lf.head(PREVIEW_ROWS).collect()
            total = int(lf.select(pl.len()).collect().item())
            blocks.append(HeldFile(table, name, columns=tuple(frame.columns),
                                   rows=tuple(tuple("" if v is None else str(v) for v in row) for row in frame.rows()),
                                   total_rows=total))
        except Exception as exc:      # noqa: BLE001 - the plain reason is the answer; the caller shows it in the file's place
            blocks.append(HeldFile(table, name, problem=str(exc)))
    return blocks
