"""Dummy data from the user's own files: one seeded, headless function and its command (TEST_LAB; D-1352 to D-1355, question 230).

What it does, for any number of files made in ONE run:

- The id column is CHOSEN per file by the user (its name may differ between files; it is never guessed from a name; it need not be unique; it is optional). One real
  id gets ONE fake id in every file (a prefix and digits, `ID0001`, one map over the ids of all the files). A repeated id stays repeated and no new repeat is made.
  A file without an id column is still made, column by column.
- Every other column is picked at random, WITH repetition, from the DISTINCT values of that column in the file (proportions are not kept; the point is that every
  case is there, to write a recipe that handles them). Every distinct value (an empty cell is one of them) appears at least once; the rest is random. When the file
  has fewer lines than a column has distinct values the tool WARNS, naming the column, and only some of them can appear. One column can be set to "invented" (made
  from its type: whole numbers, decimals, dates, otherwise `<header>_001`). Headers are kept exactly as written.
- Linked columns: the user names groups of columns that belong together. A group is picked as ONE unit from the distinct real COMBINATIONS of its columns, and every
  real combination appears at least once (a warning when there are fewer lines than combinations). A group copies a combination of its own columns only, never a
  whole line.
- Before anything is written, `plan` lists every column: which are synthetic ids, which are invented and which hold REAL values (copied as they are: the tool does NOT
  anonymise, D-1354; a column in which every line has its own value, free text for example, is copied whole and the list says so).
- Every file of the run holds the SAME ids (D-1159): when fewer ids than the files hold are asked (`n_ids`, `--ids`) or a file is asked for fewer lines than it has, one
  subset of ids is picked ONCE for the whole run (seeded) and every file draws only from it. An id that a real file does not have stays absent from its dummy file. A file
  whose lines cannot hold every id of the subset once (with the lines that have an empty id) is refused (no id is dropped silently). A file whose ids are each on one line gets, under a
  subset, one line for each id of the subset it has (plus its lines with an empty id): no new repeat. A number of lines asked for it that does not fit is refused with the numbers.
  The record says how many ids were asked and used.
- The ORDER in which the files are given changes the bytes (the numbering of the fake ids and the pick of the subset follow it): the same files in the same order with the same seed give
  the same bytes.
- Each output file has the line count of its input file, unless the user asks for another number of lines for a file (then the same rules hold, and the warning
  is how the user learns that some values cannot appear). The same input and the same seed give the same bytes. The random numbers come from `random.Random(seed)`,
  never from the global state.
- A record file per run (`dummy_data.yaml`: seed, files, the choices, the plan, the warnings; no real value) is written. The id map (real id to fake id) holds REAL
  ids: it is a file of its own (`dummy_id_map.tsv`), written only when asked, and kept by the user with the real data. A later run can reuse it (`--ids-from`), so a
  new file gets the same fake ids (D-1355); ids it does not know get new fake ids.

Not part of it: anonymisation (D-1354), copying whole real lines, demo or stress tests (dropped, D-1757).

Consumed by: `app/handlers/test_lab_handlers.py` (the Synthetic Data panel), the command `python -m test_lab.dummy`.
If deleted: TEST_LAB cannot make dummy data whose files share ids.
"""
# @deps
# provides: function:plan, function:make_dummy, function:output_files, function:read_table, function:zip_bytes, function:format_plan, function:main, class:TableIn, class:Plan, class:Result, class:DummyRefused
# consumes: test_lab.reading (the one reader of TEST_LAB), utils.read_note, pyyaml, standard library
# consumed_by: app/handlers/test_lab_handlers.py, libs/test_lab/tests/test_dummy.py, libs/test_lab/tests/test_dummy_comma_file.py
# doc: .claude/design/spaces/TEST_LAB.md#8, D-1352, D-1353, D-1354, D-1355, D-1159
# @end_deps
from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime as dt
import hashlib
import io
import math
import random
import re
import secrets
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import yaml

from test_lab import reading
from utils.portable_names import fold_key
from utils.read_note import (NAME_THE_SEPARATOR_IN_TEST_LAB, NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE, SeparatorMisread,
                             other_separators_sentence, require_columns)

RECORD_FIRST_LINE = "# NOT a data analysis recipe. Record of one run of the TEST_LAB dummy data tool; read by TEST_LAB only."
RECORD_FORMAT = 1
RECORD_NAME = "dummy_data.yaml"
ID_MAP_NAME = "dummy_id_map.tsv"
ID_MAP_HEADER = ("real_id", "fake_id")
DEFAULT_PREFIX = "ID"
MIN_DIGITS = 4

ID, INVENTED, REAL, LINKED, EMPTY = "id", "invented", "real", "real (linked)", "empty"

_INT = re.compile(r"-?(0|[1-9][0-9]*)")
_DECIMAL = re.compile(r"-?[0-9]+\.[0-9]+")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


class IdMap(dict):
    """The id map read from a file: real id -> fake id, plus `reserved`: fake ids with no real id (the new ids of an earlier run), which a later run must not use again."""
    reserved: frozenset = frozenset()


class DummyRefused(Exception):
    """A request the tool cannot carry out; the message is in plain words and names the file and the column."""


@dataclass(frozen=True)
class TableIn:
    """One file as text cells, with the user's choices for it.

    `id_column` is chosen by the user (never guessed); `invented` are columns set to "invented"; `groups` are groups of columns picked together.
    `lines` is the number of lines to make (None: the line count of the input file, the default).
    `separator` (how the input was read) only serves the sentence that says the copy is written otherwise, `source_sha256` the record (which input the run read)."""
    name: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    id_column: Optional[str] = None
    invented: tuple[str, ...] = ()
    groups: tuple[tuple[str, ...], ...] = ()
    separator: str = "\t"
    source_sha256: Optional[str] = None
    lines: Optional[int] = None

    @property
    def n_out(self) -> int:
        return len(self.rows) if self.lines is None else self.lines


@dataclass(frozen=True)
class ColumnPlan:
    file: str
    column: str
    kind: str                 # ID, INVENTED, REAL, LINKED or EMPTY
    distinct: int             # distinct values (an empty cell counts as one); for LINKED, distinct combinations of the group
    note: str


@dataclass(frozen=True)
class Plan:
    columns: tuple[ColumnPlan, ...]
    warnings: tuple[str, ...]
    notes: tuple[str, ...] = ()       # which files get new ids and which are extended (not warnings: what will happen)
    written_as: tuple[str, ...] = ()  # a sentence for each file whose copy differs in form from the file (not tab-separated, or another ending)

    def real_columns(self) -> tuple[ColumnPlan, ...]:
        """The columns that will hold REAL values of the user's file."""
        return tuple(c for c in self.columns if c.kind in (REAL, LINKED))


@dataclass(frozen=True)
class TableOut:
    name: str                 # the output file name
    source: str               # the input file name
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    new_id_lines: int = 0     # lines at the end that carry NEW fake ids (more lines than the input, or a file extended for the new ids of another file)


@dataclass(frozen=True)
class Layout:
    """What one file will be, as numbers: its line count, its kind of id column and how many new ids it gets. Drawn from the numbers only (no random)."""
    n_out: int                # the lines written (can be more than asked: a file with one line per id is extended for the new ids of another file)
    kind: str                 # "none" (no id column, or no id in it), "unique" (every id on one line), "repeated"
    ids_in: int               # distinct real ids
    empty_in: int             # lines with an empty id cell
    new_ids: int              # new ids this file carries (0 when it keeps the ids it has)
    by_other: bool            # True when the file is extended only because another file got new ids


@dataclass(frozen=True)
class Result:
    tables: tuple[TableOut, ...]
    plan: Plan
    id_map: dict              # real id -> fake id (holds REAL ids: private); the new fake ids have no real id and are not in it
    seed: int
    id_prefix: str
    new_ids: tuple = ()       # the new fake ids (no real id behind them), the same in every file that carries them
    ids_asked: Optional[int] = None   # the number of ids the user asked for (None: not asked)
    ids_used: int = 0                 # the number of ids in the subset that every file draws from (all the real ids when no subset was needed)


def dummy_name(name: str) -> str:
    """The name of the output file of an input file: `<stem>_dummy.tsv`. Every copy the lab writes is tab-separated UTF-8, which HOME reads (item 348 (c), D-1000)."""
    return f"{Path(name).stem}_dummy.tsv"


def _written_as(tables: Sequence[TableIn]) -> tuple[str, ...]:
    """PROVISIONAL words: what is said when the copy is not in the form of the file."""
    out = []
    for t in tables:
        tabbed, named = t.separator == "\t", Path(t.name).suffix == ".tsv"
        if not (tabbed and named):
            out.append(f"{t.name} is written as {dummy_name(t.name)}: a tab-separated UTF-8 file, the form HOME reads.")
    return tuple(out)


# ---------------------------------------------------------------------------
# The plan: what each column will be, and the warnings, before anything is drawn
# ---------------------------------------------------------------------------

def _check(tables: Sequence[TableIn]) -> None:
    seen: set = set()
    copies: dict = {}
    for t in tables:
        other = copies.setdefault(fold_key(dummy_name(t.name)), t.name)
        if other != t.name:
            raise DummyRefused(f"{other} and {t.name} would both be written under one name, {dummy_name(t.name)}. Give the files different names.")
        if t.name in seen:
            raise DummyRefused(f"Two files are named '{t.name}'. Give the files different names: the choices are made per file name.")
        seen.add(t.name)
        if len(set(t.headers)) != len(t.headers):
            dup = next(h for h in t.headers if t.headers.count(h) > 1)
            raise DummyRefused(f"{t.name}: the header '{dup}' is written twice. A column cannot be chosen by name; correct the file first.")
        if t.lines is not None and t.lines < 0:
            raise DummyRefused(f"{t.name}: the number of lines cannot be negative.")
        if t.lines and not t.rows:
            raise DummyRefused(f"{t.name}: {t.lines} lines cannot be made because the file has no line to pick values from.")
        for row in t.rows:
            if len(row) != len(t.headers):
                raise DummyRefused(f"{t.name}: a line has {len(row)} cells but the header has {len(t.headers)}. Correct the file first.")
        roles: dict = {}
        if t.id_column is not None:
            _take(t, roles, t.id_column, "id column")
        for col in t.invented:
            _take(t, roles, col, "invented")
        for g in t.groups:
            if len(g) < 2:
                raise DummyRefused(f"{t.name}: a group of linked columns needs at least two columns (got {len(g)}).")
            for col in g:
                _take(t, roles, col, "linked")


def _take(t: TableIn, roles: dict, col: str, role: str) -> None:
    if col not in t.headers:
        raise DummyRefused(f"{t.name}: there is no column '{col}'.")
    if col in roles:
        raise DummyRefused(f"{t.name}: the column '{col}' is chosen twice ({roles[col]} and {role}). A column has one role.")
    roles[col] = role


def _layout(tables: Sequence[TableIn]) -> dict:
    """The line count and the new ids of every file, from the numbers (D-1353 point 1: ids that were unique stay unique, so more lines mean new ids).

    A file whose ids are all different (one line per id): `n - empty - ids` new ids. A file with REPEATED ids: the lines added bring `ceil(added * ids / lines_with_an_id)`
    new ids (at most one per added line), so the new ids repeat about as the ids of the file do. The new ids are ONE pool shared by every file: a file takes the first ones.
    A file with one line per id that was not made smaller is extended with ALL the new ids of the pool, even when no more lines were asked for it. Fewer lines than the
    input: ids are picked among the real ids, as before."""
    shapes: dict = {}
    want: dict = {}
    for t in tables:
        m, n = len(t.rows), t.n_out
        ids: list = []
        if t.id_column is not None and m:
            i = t.headers.index(t.id_column)
            ids = [r[i] for r in t.rows if r[i] != ""]
        d = len(set(ids))
        kind = "none" if not ids else ("unique" if len(ids) == d else "repeated")
        shapes[t.name] = (m, n, len(ids), d, m - len(ids), kind)
        w = 0
        if n > m and kind == "unique":
            w = n - (m - len(ids)) - d
        elif n > m and kind == "repeated":
            w = min(n - m, math.ceil((n - m) * d / len(ids)))
        want[t.name] = w
    pool = max(want.values(), default=0)
    out: dict = {}
    for t in tables:
        m, n, k, d, e, kind = shapes[t.name]
        if kind == "unique" and n >= m and pool:
            out[t.name] = Layout(d + pool + e, kind, d, e, pool, want[t.name] == 0)
        elif kind == "repeated" and want[t.name]:
            out[t.name] = Layout(n, kind, d, e, want[t.name], False)
        else:
            out[t.name] = Layout(n, kind, d, e, 0, False)
    return out


def _ids_of(t: TableIn) -> list:
    """The non-empty ids of a file (empty when it has no id column)."""
    if t.id_column is None or not t.rows:
        return []
    i = t.headers.index(t.id_column)
    return [r[i] for r in t.rows if r[i] != ""]


def _empty_ids(t: TableIn) -> int:
    """The number of lines of a file whose id cell is empty (they take places in the output like any other line)."""
    if t.id_column is None or not t.rows:
        return 0
    i = t.headers.index(t.id_column)
    return sum(1 for r in t.rows if r[i] == "")


def _empty_room(t: TableIn, kind: str) -> int:
    """The lines of a file that the empty-id lines take: all of them for a file with one line per id (they stay), one for a file with repeated ids (an empty cell is one of the distinct values)."""
    e = _empty_ids(t)
    return e if kind == "unique" else (1 if e else 0)


def _id_subset_size(tables: Sequence[TableIn], lay: dict, n_ids: Optional[int]) -> tuple[int, int]:
    """(all the real ids of the run, the number of ids every file draws from) (D-1159: one subset for ALL files of the run).

    Asked: `n_ids`. Not asked: as many ids as fit the smallest file that was asked for FEWER lines than it has, its lines without the places of its empty-id lines
    (equal or more lines never narrow it). Refuses, in plain words, an impossible number and new ids (more lines) together with a smaller subset."""
    per = {t.name: _ids_of(t) for t in tables}
    total = len(set().union(*per.values())) if per else 0
    if n_ids is not None:
        if n_ids < 1:
            raise DummyRefused(f"--ids {n_ids}: the number of ids must be 1 or more.")
        if n_ids > total:
            raise DummyRefused(f"{n_ids} ids were asked but the files hold {total} different id(s). Ask for {total} or fewer; "
                               f"more lines (--lines) make new ids for a file.")
        k = n_ids
    else:
        asked = [max(1, t.n_out - _empty_room(t, lay[t.name].kind)) for t in tables if t.lines is not None and per[t.name] and 0 < t.n_out < len(t.rows)]
        k = min([total] + asked)
    if k < total and any(L.new_ids for L in lay.values()):
        if n_ids is not None:
            way = f"Use all {total} ids (give --ids {total}, or leave --ids out and ask no file for fewer lines than it has), or ask no file for more lines than it has."
        else:
            way = "Ask no file for fewer lines than it has, or no file for more lines than it has."
        raise DummyRefused(f"{k} of {total} ids are used{' (--ids ' + str(n_ids) + ')' if n_ids is not None else ''}, but a file is asked for more lines than it has (new ids), "
                           f"and one subset of ids cannot serve both. {way}")
    return total, k


@dataclass(frozen=True)
class _Run:
    """What the ids of one run come to: all ids, the size of the subset, the subset itself (None when it is not needed or the seed is not known), the layout with the
    lines every file gets under the subset, and `exact` (False: the lines of a file whose ids differ from the others are an upper bound until the seed is known)."""
    lay: dict
    total: int
    k: int
    subset: Optional[frozenset]
    exact: bool


def parse_seed(text) -> Optional[int]:
    """The seed typed on the screen as a whole number, or None when the text is empty or not a whole number (the plan is then drawn without a seed; Generate says what is wrong)."""
    s = (text or "").strip() if isinstance(text, (str, type(None))) else ""
    if not re.fullmatch(r"-?[0-9]+", s):
        return None
    try:
        return int(s)
    except ValueError:  # more digits than Python converts
        return None


MAX_LINE_TRIES = 5  # how many numbers of lines the refusal text tries; a refusal costs at most this many plans more


def _accepted_lines(tables: Sequence[TableIn], t: TableIn, start: int, n_ids: Optional[int], seed: Optional[int]) -> Optional[int]:
    """The first number of lines for `t`, from `start` downwards (at most MAX_LINE_TRIES numbers), with which the whole run is accepted (the subset changes with the lines asked,
    so the number in a refusal can change). None when none of those is accepted."""
    for cand in range(start, max(start - MAX_LINE_TRIES, 0), -1):
        changed = [dataclasses.replace(x, lines=cand) if x is t else x for x in tables]
        try:
            _resolve(changed, n_ids, seed, suggest=False)
        except DummyRefused:
            continue
        return cand
    return None


def _resolve(tables: Sequence[TableIn], n_ids: Optional[int], seed: Optional[int], suggest: bool = True) -> tuple[_Run, random.Random]:
    """The one place that sizes the id subset, picks it (with `seed`; the generator is returned in its state after the pick) and gives every file its lines.

    A file with one line per id gets as many lines as it has ids of the subset plus its lines with an empty id (no new repeat, D-1353); a number of lines asked for it
    that differs is refused. A file with repeated ids keeps the lines it had or was asked for. A file that cannot hold every id of the subset once, with its empty-id
    places, is refused. Without a seed only what is certain for every pick is refused."""
    _check(tables)
    lay = _layout(tables)
    total, k = _id_subset_size(tables, lay, n_ids)
    rng = random.Random(seed)
    subset: Optional[frozenset] = None
    if k < total and seed is not None:
        subset = frozenset(rng.sample(list(dict.fromkeys(v for t in tables for v in _ids_of(t))), k))
        for t in tables:
            if _ids_of(t) and not subset & set(_ids_of(t)):
                raise DummyRefused(f"{t.name}: none of the {k} ids picked for the run is in this file. Ask for more ids (--ids), or try another seed.")
    out: dict = {}
    for t in tables:
        L = lay[t.name]
        d = L.ids_in
        if not d:
            out[t.name] = L
            continue
        if subset is not None:
            lo = hi = len(subset & set(_ids_of(t)))
        else:
            lo, hi = max(0, k - (total - d)), min(k, d)
        room = _empty_room(t, L.kind)
        if t.lines != 0 and t.n_out < lo + room:
            plus = "" if not room else (f" and its {room} line(s) with an empty id" if L.kind == "unique" else " and a line with an empty id")
            raise DummyRefused(f"{t.name}: {t.n_out} lines cannot hold {lo} ids once{plus}. Ask for fewer ids (--ids) or more lines (--lines) for this file.")
        if k < total and L.kind == "unique" and L.new_ids == 0:
            e = L.empty_in
            if t.lines is not None and t.lines != 0 and t.n_out > hi + e:
                want = f"{hi + e}" if lo == hi else f"{lo + e} to {hi + e}"
                tail = f"Ask for {want} lines for this file, or do not ask a number of lines for it."
                if suggest and n_ids is None and seed is not None:
                    found = _accepted_lines(tables, t, hi + e, n_ids, seed)
                    if found is not None:
                        tail = (f"Ask for {found} lines for this file (the ids of the run are picked again when the lines change; with {found} the run is accepted), "
                                "or do not ask a number of lines for it.") if str(found) != want else f"Ask for {want} lines for this file, or do not ask a number of lines for it."
                    else:
                        tail = (f"Ask for {want} lines for this file, or do not ask a number of lines for it. The ids of the run are picked again when the lines change, "
                                "so this number can change; the sure ways are no number of lines for this file, or a number of ids (--ids).")
                raise DummyRefused(f"{t.name}: {t.n_out} lines were asked, but the ids of the run that are in this file are each on one line there, so it gets {want} lines "
                                   f"(no new repeats). " + tail)
            out[t.name] = dataclasses.replace(L, n_out=hi + e) if t.lines != 0 else L
        else:
            out[t.name] = L
    return _Run(out, total, k, subset, subset is not None or k >= total or all(L.ids_in in (0, total) for L in lay.values())), rng


def plan(tables: Sequence[TableIn], n_ids: Optional[int] = None, seed: Optional[int] = None) -> Plan:
    """List, for every column, what it will be (synthetic id, invented, REAL values, linked REAL values), and the warnings.

    Draws nothing to the files. With the `seed` the plan holds the exact line count of every file; without it, when the real files do not hold the same ids and a subset of ids
    is used, the count of a file with one line per id is an upper bound and the plan says so."""
    run, _ = _resolve(tables, n_ids, seed)
    return _build_plan(tables, run, n_ids)


def _build_plan(tables: Sequence[TableIn], run: _Run, n_ids: Optional[int]) -> Plan:
    lay = run.lay
    total_ids, k_ids = run.total, run.k
    cols: list = []
    warnings: list = []
    notes: list = []
    id_sets = [set(_ids_of(t)) for t in tables if _ids_of(t)]
    if k_ids < total_ids:
        notes.append(f"{k_ids} of the {total_ids} ids are used, the SAME ids in every file (picked at random with the seed "
                     f"{'as you asked' if n_ids is not None else 'as many as fit the smallest file whose lines you asked'}); an id outside the pick is in no dummy file.")
    if len(id_sets) > 1 and set.union(*id_sets) != set.intersection(*id_sets):
        every = len(set.intersection(*id_sets))
        notes.append(f"Your real files do not hold the same ids ({every} in every file, {total_ids - every} in only some): an id that a real file does not have stays "
                     f"absent from its dummy file, as in the real files.")
    for t in tables:
        m = len(t.rows)
        n = lay[t.name].n_out
        L = lay[t.name]
        if L.new_ids:
            if L.by_other:
                notes.append(f"{t.name}: has one line per id, so it is extended by {L.n_out - m} line(s) for the {L.new_ids} new id(s) made in other files "
                             f"(its other columns are filled by the same rules).")
            elif L.kind == "unique":
                notes.append(f"{t.name}: {L.n_out - m} more line(s) than the input: {L.new_ids} new id(s), every id on one line as in the file; "
                             f"the new ids are the same in every file that carries them.")
                if L.n_out > t.n_out:
                    notes.append(f"{t.name}: {t.n_out} lines were asked but {L.n_out} are written, because another file needs more new ids and this file has one line per id.")
            else:
                notes.append(f"{t.name}: {n - m} more line(s) than the input: {L.new_ids} new id(s), repeated over the added lines about as often as the ids of the file; "
                             f"the new ids are the same in every file that carries them.")
        if L.kind == "unique" and not L.new_ids and k_ids < total_ids and n != m and t.lines != 0:
            tail = f" and one for each of its {L.empty_in} line(s) with an empty id" if L.empty_in else ""
            lead = f"{t.name}: {n} line(s) instead of {m}" if run.exact else f"{t.name}: up to {n} line(s) instead of {m} (the exact number is known when the seed is)"
            notes.append(f"{lead}: its ids are each on one line, so it gets one line for each of the {n - L.empty_in} id(s) of the run that are in it{tail}. No id is repeated.")
        if n == 0:
            warnings.append(f"{t.name} has no lines: only its header is written.")
        index = {h: i for i, h in enumerate(t.headers)}
        group_of = {c: g for g in t.groups for c in g}
        done: set = set()
        for h in t.headers:
            if h in done:
                continue
            col = [r[index[h]] for r in t.rows]
            if h == t.id_column:
                ids = [v for v in col if v != ""]
                cols.append(ColumnPlan(t.name, h, ID, len(set(ids)),
                                       "replaced by synthetic ids; a repeated id stays repeated" if L.kind == "repeated"
                                       else "replaced by synthetic ids; ids that are on one line stay on one line"
                                       + (f"; {L.new_ids} new id(s) are added" if L.new_ids else "")))
                if m and not ids:
                    warnings.append(f"{t.name}: the id column '{h}' has no id: nothing is replaced.")
            elif h in t.invented:
                cols.append(ColumnPlan(t.name, h, INVENTED, len(set(col)), "invented from its type; no real value is copied"))
            elif h in group_of:
                g = group_of[h]
                combos = list(dict.fromkeys(tuple(r[index[c]] for c in g) for r in t.rows))
                for c in g:
                    others_c = ", ".join(f"'{x}'" for x in g if x != c)
                    cols.append(ColumnPlan(t.name, c, LINKED, len(combos),
                                           f"real values, picked together with {others_c}; {len(combos)} real combinations, each appears at least once"))
                    done.add(c)
                if n < len(combos):
                    names = ", ".join(f"'{c}'" for c in g)
                    warnings.append(f"{t.name}: the linked columns {names} have {len(combos)} distinct combinations but only {n} lines are made: "
                                    f"only {n} of the combinations can appear.")
            else:
                distinct = list(dict.fromkeys(col))
                if m and distinct == [""]:
                    cols.append(ColumnPlan(t.name, h, EMPTY, 1, "every cell is empty; it stays empty"))
                else:
                    note = "real values, picked at random from its distinct values; every distinct value appears at least once"
                    if n == m and n > 1 and len(distinct) == n:
                        note = "every line has its own value: the real values are copied as they are, only their order changes"
                    cols.append(ColumnPlan(t.name, h, REAL, len(distinct), note))
                    if n < len(distinct):
                        warnings.append(f"{t.name}: the column '{h}' has {len(distinct)} distinct values but only {n} lines are made: "
                                        f"only {n} of them can appear.")
            done.add(h)
    if any(L.new_ids for L in lay.values()):
        notes.append("The new ids have no real id. They are written in the id map (empty real-id cell) only when you keep the id map (--keep-id-map); without it a later run "
                     "cannot know them and may number the same fake ids again.")
    return Plan(tuple(cols), tuple(warnings), tuple(notes), _written_as(tables))


def format_plan(p: Plan, seed: Optional[int] = None) -> str:
    """The plan as plain lines (the command prints them before it writes anything)."""
    out: list = []
    if seed is not None:
        out.append(f"Seed: {seed} (the same files and the same seed give the same files).")
    current = None
    for c in p.columns:
        if c.file != current:
            current = c.file
            out.append(f"File {c.file}:")
        out.append(f"  {c.kind:<14} {c.column}: {c.note} ({c.distinct} distinct)")
    real = p.real_columns()
    if real:
        by_file: dict = {}
        for c in real:
            by_file.setdefault(c.file, []).append(c.column)
        out.append("These columns will hold REAL values of your files, copied as they are (this tool does not anonymise):")
        for f, names in by_file.items():
            out.append(f"  {f}: " + ", ".join(names))
    else:
        out.append("No column will hold a real value.")
    for note in p.written_as:
        out.append(note)
    for note in p.notes:
        out.append(f"NEW IDS: {note}")
    for w in p.warnings:
        out.append(f"WARNING: {w}")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

def _fill(items: list, n: int, rng: random.Random) -> list:
    """`n` picks from the DISTINCT items: each distinct item at least once (as far as the lines allow), the rest at random, with repetition."""
    if n == 0 or not items:
        return []
    distinct = list(dict.fromkeys(items))
    if n <= len(distinct):
        return rng.sample(distinct, n)
    pool = list(distinct)
    rng.shuffle(pool)
    out: list = [None] * n
    for pos, value in zip(rng.sample(range(n), len(pool)), pool):
        out[pos] = value
    return [v if v is not None else rng.choice(distinct) for v in out]


def _invent(header: str, col: list, n: int, rng: random.Random) -> list:
    """`n` cells made from the type of the column (whole numbers, decimals, dates, otherwise `<header>_001`); the share of empty cells is kept, at random places."""
    present = [v for v in col if v != ""]
    out = [""] * n
    if not present or n == 0:
        return out
    k = n - round((len(col) - len(present)) * n / len(col))
    places = rng.sample(range(n), k)
    if all(_INT.fullmatch(v) for v in present):
        nums = [int(v) for v in present]
        vals = [str(rng.randint(min(nums), max(nums))) for _ in range(k)]
    elif all(_DECIMAL.fullmatch(v) for v in present):
        nums = [float(v) for v in present]
        digits = max(len(v.split(".")[1]) for v in present)
        vals = [f"{rng.uniform(min(nums), max(nums)):.{digits}f}" for _ in range(k)]
    elif all(_DATE.fullmatch(v) and _is_date(v) for v in present):
        days = [dt.date.fromisoformat(v).toordinal() for v in present]
        vals = [dt.date.fromordinal(rng.randint(min(days), max(days))).isoformat() for _ in range(k)]
    else:
        m = max(1, len(set(present)))
        width = max(3, len(str(m)))
        vals = [f"{header}_{rng.randint(1, m):0{width}d}" for _ in range(k)]
    for p, v in zip(places, vals):
        out[p] = v
    return out


def _is_date(v: str) -> bool:
    try:
        dt.date.fromisoformat(v)
    except ValueError:
        return False
    return True


def build_id_map(tables: Sequence[TableIn], rng: random.Random, prefix: str, known: Optional[dict] = None, n_extra: int = 0,
                 only: Optional[set] = None) -> tuple[dict, list]:
    """One map over the distinct real ids of ALL the files: one real id, one fake id. Ids of `known` (an earlier run) keep their fake id; the others get new ones.
    `only`: when given, the real ids outside it get no fake id (they are in no file of the run). Returns the map (real ids only) and `n_extra` NEW fake ids that have no real id (more lines than the input); they continue the numbering and collide with nothing."""
    reserved = set(getattr(known, "reserved", ()))
    known = dict(known or {})
    if len(set(known.values())) != len(known):
        raise DummyRefused("The id map of the earlier run gives the same fake id to two real ids. It cannot be reused.")
    ordered: list = []
    for t in tables:
        if t.id_column is None:
            continue
        i = t.headers.index(t.id_column)
        ordered.extend(r[i] for r in t.rows if r[i] != "" and (only is None or r[i] in only))
    new = [r for r in dict.fromkeys(ordered) if r not in known]
    rng.shuffle(new)                                   # the numbering does not reveal the order of the real file
    used = set(known.values()) | reserved               # a fake id of the earlier run, real-mapped or not, is never numbered again
    width = max(MIN_DIGITS, len(str(len(known) + len(reserved) + len(new) + n_extra)))
    counter = 1

    def next_fake() -> str:
        nonlocal counter
        while True:
            candidate = f"{prefix}{counter:0{width}d}"
            counter += 1
            if candidate not in used:
                used.add(candidate)
                return candidate

    out = dict(known)
    for real in new:
        out[real] = next_fake()
    return out, [next_fake() for _ in range(n_extra)]


def _added_lines(ids_per_line: list, e: int, target: int, rng: random.Random) -> list:
    """For a file with repeated ids: `target` added lines spread over `e` new ids (each at least once). Each new id gets a repeat count drawn from the counts of the ids in
    the file; the total is then set to `target` by moving single lines at random. Returns the index (0..e-1) of the new id of every added line, in random order."""
    counts = list(dict.fromkeys(ids_per_line))
    per_id = [ids_per_line.count(i) for i in counts]
    c = [rng.choice(per_id) for _ in range(e)]
    while sum(c) > target:
        c[rng.choice([j for j in range(e) if c[j] > 1])] -= 1
    while sum(c) < target:
        c[rng.randrange(e)] += 1
    lines = [j for j in range(e) for _ in range(c[j])]
    rng.shuffle(lines)
    return lines


def make_dummy(tables: Sequence[TableIn], seed: int, *, id_prefix: str = DEFAULT_PREFIX, id_map: Optional[dict] = None,
               n_ids: Optional[int] = None) -> Result:
    """Make the dummy files of one run. Same tables, same choices and same seed give the same result.

    `n_ids`: the number of ids in the dummy files; ONE subset of that many ids is picked once and every file draws only from it (D-1159)."""
    run, rng = _resolve(tables, n_ids, seed)
    p = _build_plan(tables, run, n_ids)
    lay, subset, k_ids = run.lay, run.subset, run.k
    ids, extra = build_id_map(tables, rng, id_prefix, id_map, max((L.new_ids for L in lay.values()), default=0), only=subset)
    out_tables: list = []
    for t in tables:
        index = {h: i for i, h in enumerate(t.headers)}
        group_of = {c: g for g in t.groups for c in g}
        L = lay[t.name]
        n = L.n_out
        m = len(t.rows)
        drawn: dict = {}
        for h in t.headers:
            if h in drawn:
                continue
            col = [r[index[h]] for r in t.rows]
            if h == t.id_column:
                mapped = [ids[v] if v != "" else "" for v in col] if subset is None else []
                if L.new_ids and L.kind == "unique":
                    drawn[h] = mapped + extra[:L.new_ids]                    # one line per new id, in order: ids that were unique stay unique
                elif L.new_ids:
                    drawn[h] = mapped + [extra[j] for j in _added_lines([v for v in col if v != ""], L.new_ids, n - m, rng)]
                elif subset is not None and L.kind == "unique":
                    # one line per id of the subset that is in this file, and the lines that had an empty id: nothing repeats
                    own = [ids[v] for v in dict.fromkeys(col) if v != "" and v in subset] + [""] * L.empty_in
                    rng.shuffle(own)
                    drawn[h] = own if n else []
                elif subset is not None:
                    drawn[h] = [ids[v] if v != "" else "" for v in _fill([v for v in col if v == "" or v in subset], n, rng)]   # only the ids of the shared subset; room for every id and for "" was checked
                elif n == m:
                    drawn[h] = mapped                                        # each line keeps its own id, so repeats stay as they were
                else:
                    drawn[h] = [ids[v] if v != "" else "" for v in _fill(col, n, rng)]       # fewer lines: picked among the real ids
            elif h in t.invented:
                drawn[h] = _invent(h, col, n, rng)
            elif h in group_of:
                g = group_of[h]
                picks = _fill([tuple(r[index[c]] for c in g) for r in t.rows], n, rng)
                for j, c in enumerate(g):
                    drawn[c] = [pick[j] for pick in picks]
            else:
                drawn[h] = _fill(col, n, rng)
        rows = tuple(zip(*(drawn[h] for h in t.headers))) if n else ()
        out_tables.append(TableOut(dummy_name(t.name), t.name, t.headers, rows, n - m if L.new_ids else 0))
    return Result(tuple(out_tables), p, ids, seed, id_prefix, tuple(extra), n_ids, k_ids)


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------

def table_bytes(headers: Sequence[str], rows: Sequence[Sequence[str]], separator: str) -> bytes:
    """UTF-8, LF line ends, quotes only where a cell needs them."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=separator, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(headers)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def id_map_bytes(id_map: dict, new_ids: Sequence[str] = ()) -> bytes:
    """The id map as a tab-separated file (it holds REAL ids). The new fake ids of the run are rows with an EMPTY real id (no real value is added): a later run
    (`--ids-from`) reads them and never numbers them again. A map without such rows (the earlier format) is still read."""
    rows = list(id_map.items()) + [("", f) for f in new_ids]
    return table_bytes(ID_MAP_HEADER, sorted(rows, key=lambda kv: kv[1]), "\t")


def read_id_map(source) -> tuple[IdMap, str]:
    """Read an id map written by `id_map_bytes` (a path or bytes); returns the map (with `.reserved`, the fake ids that have no real id) and the SHA-256 of the file."""
    raw = source if isinstance(source, bytes) else Path(source).read_bytes()
    text = raw.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter="\t"))
    if not rows or tuple(rows[0]) != ID_MAP_HEADER:
        raise DummyRefused(f"The id map must be a tab-separated file with the header '{ID_MAP_HEADER[0]}<TAB>{ID_MAP_HEADER[1]}'.")
    out = IdMap()
    reserved: set = set()
    for r in rows[1:]:
        if not r:
            continue
        if len(r) == 2 and r[0] == "" and r[1] != "":
            reserved.add(r[1])                      # a new fake id of an earlier run: it has no real id
            continue
        if len(r) != 2 or r[0] == "" or r[1] == "":
            raise DummyRefused("The id map has a line that is not 'real id, fake id'.")
        if r[0] in out:
            raise DummyRefused(f"The id map names the real id '{r[0]}' twice.")
        out[r[0]] = r[1]
    if reserved & set(out.values()):
        raise DummyRefused("The id map names a fake id both for a real id and as a new id. It cannot be reused.")
    out.reserved = frozenset(reserved)
    return out, hashlib.sha256(raw).hexdigest()


def record_bytes(result: Result, tables: Sequence[TableIn], outputs: dict, *, id_map_sha256: Optional[str], ids_from: Optional[dict]) -> bytes:
    """The record of the run: seed, files, choices, plan and warnings. No real value (the id map is a file of its own)."""
    files = []
    for t, o in zip(tables, result.tables):
        files.append({
            "input": t.name,
            "input_sha256": t.source_sha256,
            "output": o.name,
            "output_sha256": hashlib.sha256(outputs[o.name]).hexdigest(),
            "lines_in": len(t.rows),
            "lines": len(o.rows),
            "new_id_lines": o.new_id_lines,
            "id_column": t.id_column,
            "invented": list(t.invented),
            "linked_groups": [list(g) for g in t.groups],
            "columns": [{"column": c.column, "kind": c.kind, "distinct": c.distinct} for c in result.plan.columns if c.file == t.name],
        })
    doc = {
        "format": RECORD_FORMAT,
        "seed": result.seed,
        "id_prefix": result.id_prefix,
        "ids_from": ids_from,
        "id_map_file": ({"name": ID_MAP_NAME, "sha256": id_map_sha256} if id_map_sha256 else None),
        "ids_made": len(result.id_map),
        "ids_asked": result.ids_asked,
        "ids_used": result.ids_used,
        "new_ids": ({"count": len(result.new_ids), "first": result.new_ids[0], "last": result.new_ids[-1]} if result.new_ids else None),
        "files": files,
        "notes": list(result.plan.notes),
        "warnings": list(result.plan.warnings),
    }
    return (RECORD_FIRST_LINE + "\n" + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)).encode("utf-8")


def output_files(result: Result, tables: Sequence[TableIn], *, keep_id_map: bool = False, ids_from: Optional[dict] = None) -> dict:
    """Every file of the run as bytes, by name: the dummy tables, the record, and (only when asked) the id map."""
    out: dict = {}
    for o in result.tables:
        out[o.name] = table_bytes(o.headers, o.rows, "\t")
    map_sha = None
    if keep_id_map:
        mb = id_map_bytes(result.id_map, result.new_ids)
        map_sha = hashlib.sha256(mb).hexdigest()
    out[RECORD_NAME] = record_bytes(result, tables, out, id_map_sha256=map_sha, ids_from=ids_from)
    if keep_id_map:
        out[ID_MAP_NAME] = mb
    return out


def zip_bytes(files: dict) -> bytes:
    """All the files of a run in one zip (for the screen's download). Fixed file dates, so the same files give the same zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


_SEPARATORS = {"tab": "\t", "comma": ",", "semicolon": ";"}
# said after a run, by the command and by the screen (PROVISIONAL words)
REAL_IDS_ELSEWHERE = ("Only the id column you name is replaced: a real id that also stands in another column (unless you set it to invented), in a text or in "
                      "a column name stays, so look at the files before you share them.")


def read_table(path, *, encoding: str = "utf-8", separator: Optional[str] = None, name: Optional[str] = None, id_column: Optional[str] = None,
               invented: Sequence[str] = (), groups: Sequence[Sequence[str]] = (), lines: Optional[int] = None,
               way_out: str = NAME_THE_SEPARATOR_IN_TEST_LAB) -> TableIn:
    """Read a file as text cells with `test_lab.reading.read_text` (the one reader of TEST_LAB; the named encoding is strict). The separator is the one named, else
    a comma for `.csv` and a tab for any other name. Blank lines are not cells and are dropped; a line of another width than the header is refused,
    and so is a file of which the app cannot be sure how it is separated (`utils.read_note.require_columns`, TL-READ-DELIM-1). `name` is the user's file name, said in
    messages; `way_out` is what the caller tells the user to do when the separator is in doubt."""
    path = Path(path)
    sep = separator or ("," if path.suffix.lower() == ".csv" else "\t")
    shown = name or path.name
    try:
        read = reading.read_text(path, encoding, sep, name=name, file=shown)
    except reading.ReadRefused as exc:
        raise DummyRefused(exc.message) from exc
    try:        # before the widths: a wrong separator also gives rows of another width, and the separator is the cause
        require_columns(path, len(read.headers), file_name=shown, separator=sep, way_out=way_out, encoding=encoding)
    except SeparatorMisread as exc:
        raise DummyRefused(str(exc)) from exc
    if read.width_problems:
        line, width = read.width_problems[0]
        raise DummyRefused(f"{shown}: line {line} has {width} cells but the header has {len(read.headers)}. Correct the file at its source."
                           + other_separators_sentence(path, sep, way_out=way_out))
    rows = tuple(r for r in read.rows if r)
    return TableIn(name or path.name, tuple(read.headers), rows, id_column, tuple(invented), tuple(tuple(g) for g in groups), sep,
                   hashlib.sha256(path.read_bytes()).hexdigest(), lines)


# ---------------------------------------------------------------------------
# The command
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="python -m test_lab.dummy",
        description=(
            "Make dummy data from your own files, for examples and for working with an AI without the real files. Any number of files in one run. "
            "The id column of each file is the one YOU name (--id-column): one real id gets the same fake id (ID0001, ...) in every file, so the files can still be "
            "joined; a repeated id stays repeated. Every other column is picked at random, with repetition, from the DISTINCT values of that column in the file "
            "(every distinct value appears at least once; the proportions are not kept; headers are kept exactly). You can set a column to 'invented' (--invent), "
            "and name columns that belong together (--group): they are picked together from the real combinations. THIS IS NOT ANONYMISATION: the values are "
            "your real values, copied as they are; the tool lists the columns that hold real values before it writes. Each output has the line count of its "
            "input unless you ask for another number (--lines), and every file holds the SAME ids (--ids N picks N of them once for the whole run; a file whose ids are each on one line then gets one line per id of the run, no repeats; with fewer ids and more lines in one run the tool refuses: give all the ids, or no more lines): with more lines, ids that were unique stay unique (new fake ids, the same in every file; a file with one line per id is "
            "extended for them automatically) and repeated ids get new ids that repeat about as in the file. The same files, in the same ORDER, with the same choices and --seed give the same output files; another order of the files gives other bytes."
        ),
        epilog=("Example: python -m test_lab.dummy data1.tsv data2.tsv meta.tsv --out-dir out --id-column data1.tsv sample --id-column data2.tsv Sample_ID "
                "--id-column meta.tsv id --group meta.tsv country region --invent meta.tsv notes --seed 7 --keep-id-map"),
    )
    ap.add_argument("files", nargs="+", metavar="FILE", help="the tab-separated (or .csv) files of the run; the choices below name a file by its file name")
    ap.add_argument("--out-dir", required=True, help="the folder where the files are written (created if it does not exist); an existing file is never overwritten "
                                                     "unless --overwrite")
    ap.add_argument("--id-column", nargs=2, action="append", default=[], metavar=("FILE", "COLUMN"),
                    help="the id column of a file; the same real id gets the same fake id in every file; repeat for each file (optional: a file without it is made "
                         "column by column)")
    ap.add_argument("--invent", nargs=2, action="append", default=[], metavar=("FILE", "COLUMN"),
                    help="make this column 'invented' from its type instead of picking real values; repeat for each column")
    ap.add_argument("--group", nargs="+", action="append", default=[], metavar="FILE COLUMN",
                    help="FILE then two or more COLUMNs that belong together: they are picked together from their real combinations; repeat for each group")
    ap.add_argument("--lines", nargs=2, action="append", default=[], metavar=("FILE", "N"),
                    help="make N lines for this file instead of as many as the input has (the default); with more lines the file gets NEW ids (unique ids stay unique; "
                         "other files with one line per id are extended for them, the plan says so); with fewer lines than the run has ids the tool refuses (fewer ids or more lines); with fewer lines than a column has distinct values "
                         "the tool warns and only some of them can appear; repeat for each file")
    ap.add_argument("--ids", type=int, default=None, metavar="N",
                    help="the number of ids in the dummy files: N ids are picked ONCE (with the seed) from the ids of all the files, and EVERY file holds only those ids "
                         "(an id that a real file does not have stays absent from its dummy file). Without it: all the ids, or, when you ask a file for FEWER lines "
                         "than it has (--lines), as many ids as fit the smallest such file. A file whose lines cannot hold every id of the subset once is refused; a file whose ids are each on one line gets one line per id of the subset, so a number of lines for it "
                         "that does not fit is refused")
    ap.add_argument("--seed", type=int, default=None, help="the seed (a whole number); without it a random one is drawn, printed and written in the record")
    ap.add_argument("--id-prefix", default=DEFAULT_PREFIX, help="the text before the digits of a fake id (default %(default)s)")
    ap.add_argument("--ids-from", default=None, metavar="ID_MAP",
                    help="a 'dummy_id_map.tsv' of an earlier run (--keep-id-map): the ids it knows get the same fake id; new ids get new ones")
    ap.add_argument("--keep-id-map", action="store_true",
                    help=f"also write {ID_MAP_NAME} (real id, fake id; the new fake ids of more lines are rows with an empty real id, so a later run (--ids-from) never numbers them "
                         f"again; without it a later run cannot know them). It holds REAL ids: keep it with your real data and do not share it with the dummy files")
    ap.add_argument("--encoding", default="utf-8", help="the encoding of the input files, strict (default %(default)s)")
    ap.add_argument("--separator", choices=sorted(_SEPARATORS), default=None, help="the separator of the input files (default: comma for .csv, tab otherwise)")
    ap.add_argument("--dry-run", action="store_true", help="print the list of columns and the warnings, write nothing")
    ap.add_argument("--overwrite", action="store_true", help="replace the output files if they exist")
    return ap


def _target(name: str, by_name: dict, what: str) -> str:
    if name not in by_name:
        raise DummyRefused(f"{what} names the file '{name}', which is not one of the files of the run ({', '.join(by_name)}).")
    return name


def tables_from_args(args) -> list:
    paths = [Path(f) for f in args.files]
    names = [p.name for p in paths]
    by_name = {n: p for n, p in zip(names, paths)}
    if len(by_name) != len(paths):
        raise DummyRefused("Two files have the same name. The choices are made per file name: give them different names.")
    ids: dict = {}
    for f, col in args.id_column:
        _target(f, by_name, "--id-column")
        if f in ids:
            raise DummyRefused(f"--id-column names '{f}' twice. A file has one id column.")
        ids[f] = col
    inv: dict = {}
    for f, col in args.invent:
        _target(f, by_name, "--invent")
        inv.setdefault(f, []).append(col)
    grp: dict = {}
    for spec in args.group:
        f, cols = spec[0], spec[1:]
        _target(f, by_name, "--group")
        grp.setdefault(f, []).append(cols)
    nlines: dict = {}
    for f, n in args.lines:
        _target(f, by_name, "--lines")
        if f in nlines:
            raise DummyRefused(f"--lines names '{f}' twice.")
        if not n.isdigit():
            raise DummyRefused(f"--lines {f} {n}: the number of lines must be a whole number, zero or more.")
        nlines[f] = int(n)
    sep = _SEPARATORS[args.separator] if args.separator else None
    return [read_table(p, encoding=args.encoding, separator=sep, id_column=ids.get(p.name), invented=inv.get(p.name, ()), groups=grp.get(p.name, ()),
                       lines=nlines.get(p.name), way_out=NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE) for p in paths]


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        tables = tables_from_args(args)
        known, ids_from = None, None
        if args.ids_from:
            known, sha = read_id_map(args.ids_from)
            ids_from = {"name": Path(args.ids_from).name, "sha256": sha}
        seed = args.seed if args.seed is not None else secrets.randbelow(2 ** 31)
        result = make_dummy(tables, seed, id_prefix=args.id_prefix, id_map=known, n_ids=args.ids)
        print(format_plan(result.plan, seed))
        if args.dry_run:
            print("Dry run: nothing was written.")
            return 0
        files = output_files(result, tables, keep_id_map=args.keep_id_map, ids_from=ids_from)
        out_dir = Path(args.out_dir)
        existing = [n for n in files if (out_dir / n).exists()]
        if existing and not args.overwrite:
            raise DummyRefused(f"Nothing was written: {', '.join(existing)} already exist in {out_dir}. Use another --out-dir or --overwrite.")
    except (DummyRefused, reading.ReadRefused, OSError) as exc:
        print(getattr(exc, "message", None) or str(exc), file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out_dir / name).write_bytes(data)
    print("Written in " + str(out_dir) + ": " + ", ".join(files))
    if not args.keep_id_map and any(t.id_column for t in tables):
        print("The id map was not written. To make another file with the same fake ids later, run again with --keep-id-map and give it with --ids-from.")
    print(REAL_IDS_ELSEWHERE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
