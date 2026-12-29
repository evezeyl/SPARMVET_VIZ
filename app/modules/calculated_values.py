# engine: python-polars (compares the rows of two tables of a figure and writes the source filters of a removal)
"""Whether the values a figure shows followed the audit steps, MEASURED (D-2045; words PROVISIONAL).

The problem: a recipe works out a value over many rows (a mean, a share, a count of a whole country) and the user removes rows at a place after that step. The rows go, the value still counts them,
and the figure looks right. Reading the formulas can say too much or too little. So the app measures: the same removal is done at the START of the lineage (the lines are taken out of the source
tables as read, the recipe is run again, `audit_run.reference_plot`) and the table of the figure is compared with the table the audit steps give.

The two ways are the same removal only when they take the same lines. A recipe may write a column again, choose rows or add rows before the place, so this is CHECKED and not assumed: at each
place a row step is written at, the two tables hold the same rows, each as often, on the columns that are not worked out over rows. Otherwise the app cannot tell.

WHICH LINES ARE TAKEN OUT AT THE START (`source_removal`), for each row step:
- a condition on the id column, or on a column of the metadata (one line per entity): a removal of ENTITIES. Their lines are taken out of every source table the place is built from;
- a condition on a column read from the file of one table, that no step before the place writes, and whose table is the base of every join on the way: the same condition on that table as read;
- any other condition, when every entity that lost a line at the place lost all of them: a removal of entities;
- otherwise it cannot be told. A column drop takes no line, so there is nothing to measure for it: the figure says that values worked out from the dropped column were not checked.
The filters are the first steps of tier 1, so they run after the completion of the ids: an entity that is taken out gets no added line.

"CANNOT TELL" as well when a step keeps only some rows (head, sample, a unique that the removal can change): the other way of the removal would choose other rows, which is not a value that
did not follow. Nothing is said when no step on the way can work a value out over rows.

DECIMAL NUMBERS are equal when they differ by no more than a different order of adding makes (`_TIGHT`); whole numbers are compared exactly. Values that are not equal and are within the last
digits of the largest value of their column (a difference of two large numbers that cancel) cannot be told.

A NEUTRAL SENTENCE, one for a figure and a fact (`sentence`, `dropped_line`); it blocks nothing and asks nothing, and it names no entity by its id. A value that differs only once an
entity removed at one table is taken out of the others as well may be right (the user may mean its lines of that table only): the sentence says both.
Its number counts only entities the steps on the id column removed, never those another step took out. With one such entity the difference can only be hers or his, and the line says "an entity";
with several the app does not measure which of them the values still count, and the line gives no number.

Pure: no Shiny, no file. The tables are handed in by the caller.

# @deps
# provides: class:Verdict, class:SourceRemoval, function:source_removal, function:compare_figure, function:compare_plot, function:figure_columns, function:calculated_columns, function:worked_out_after, function:can_calculate, function:blocking_step, function:same_rows, function:apply_conditions, function:removed_elsewhere, function:dropped_line, function:sentence
# consumes: app/modules/audit_readers.py (row_by_row, computes_over_rows, AGGREGATING_ACTIONS, KEEPS_SOME_ROWS_ACTIONS), app/shared/engines.py (data_entry), libs/utils/src/utils/engines.py (DataEngineEntry), libs/utils/src/utils/place_names.py (place_name), libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/action_names.py, libs/utils/src/utils/t3_translator.py (translate_t3_node), libs/utils/src/utils/entity_words.py (EntityWords)
# consumed_by: app/modules/calculated_run.py, app/handlers/export_handlers.py, app/tests/test_calculated_values.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

import ast
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

import polars as pl

from app.modules.audit_readers import AGGREGATING_ACTIONS, KEEPS_SOME_ROWS_ACTIONS, computes_over_rows, row_by_row, text_over_rows
from app.shared.engines import data_entry
from utils import action_names as A
from utils.engines import DataEngineEntry
from utils.entity_words import EntityWords
from utils.place_names import place_name
from utils.recipe_graph import RecipeGraph
from utils.t3_translator import UntranslatableNode, translate_t3_node

FOLLOWED = "followed"          # measured: the figure's table is what the removal done at the start gives
NOT_FOLLOWED = "not_followed"  # measured: it is not
CANNOT_TELL = "cannot_tell"    # not measured: `why` says it in a few words
NOTHING = ""                   # nothing to say: no step on the way can work a value out over rows
SEVERAL = -1                   # `Verdict.one_table`: several entities were removed by their id, how many the values still count is not measured

# why it cannot be told (PROVISIONAL words; they end the sentence of `sentence`)
NO_ORIGIN = "the removed lines cannot be traced back to the data files"
KEEPS_SOME = "a step of the recipe keeps only some of the rows"
NOT_SAME_ROWS = "doing the removal at the start does not give the same rows"
NOT_RUN = "the recipe could not be run with the removal at the start"
TOO_LONG = "it took too long to measure"
LAST_DIGITS = "the values differ only in their last digits"
STILL_ELSEWHERE = "an entity removed at one table is still in another table the figure is built from"
NOT_SURE_READ = "the app cannot tell whether the figure reads a column whose values differ"

DROPPED_LINE = "The app did not check values worked out from the columns your audit steps remove."      # PROVISIONAL words

# Decimal numbers, relative to the larger of the two. PROVISIONAL. Adding n numbers in another order moves a result by about n times 1.1e-16 of it: 1e-12 covers some 10 000 numbers in the
# worst case and far more in practice; a Float32 column holds about 7 figures.
_TIGHT = {pl.Float64: 1e-12, pl.Float32: 1e-5}
_JOINS_COLUMNS = frozenset({A.COALESCE, A.ALL_HORIZONTAL, A.ANY_HORIZONTAL, A.MAX_HORIZONTAL, A.MEAN_HORIZONTAL, A.MIN_HORIZONTAL, A.SUM_HORIZONTAL, A.PIVOT})

_SOURCES = ("data_schemas", "additional_datasets_schemas", "metadata_schema")
METADATA = "metadata_schema"
_ROW_STEP_TYPES = ("filter_row", "exclusion_row")
_DATA_KEYS = frozenset({"facets", "cols", "rows"})          # settings of a plot entry that name columns, beside `mapping` and `facet...`
_PLOT_WORDS = frozenset({"stat", "position", "geom"})       # settings whose values are names of plotnine
# keys of a step or a plot entry that hold text for people, never a column or a formula
_PROSE = frozenset({"ui_label", "description", "why", "comment", "figure_caption", "figure_remarks", "taxonomy", "from", "labs", "title", "subtitle", "name"})


@dataclass(frozen=True)
class Verdict:
    """What was measured for one figure: `state` (above), `columns` (the calculated columns that differ), `why` (CANNOT_TELL), `after` (a value is worked out after the steps, so it is right)."""
    state: str
    columns: Tuple[str, ...] = ()
    why: str = ""
    after: bool = False
    one_table: int = 0      # NOT_FOLLOWED only once entities removed at one table are taken out of the others as well: 1 (exactly one entity) or SEVERAL; else 0


@dataclass
class SourceRemoval:
    """`prepend`: {source table: the steps to run first on it}. `why`: not empty when a step cannot be translated (then nothing is measured). `ids`: the removal is one of entities;
    `columns`: the columns the conditions act on."""
    prepend: Dict[str, List[dict]] = field(default_factory=dict)
    why: str = ""
    entities: bool = False
    columns: Set[str] = field(default_factory=set)
    lines: Set[str] = field(default_factory=set)                                # the columns of the conditions that take lines, not whole entities
    named: List[Tuple[Tuple[str, ...], Set[str]]] = field(default_factory=list)  # for each step on an id column: (the source tables it is done on at the start, the ids it removed at its place)


def _schemas(raw: Mapping[str, Any]) -> Dict[str, Mapping[str, Any]]:
    out: Dict[str, Mapping[str, Any]] = {}
    for key in _SOURCES:
        block = raw.get(key) or {}
        if key == METADATA:
            if block:
                out[METADATA] = block
        else:
            out.update(block)
    return out


def _id_column(schema: Mapping[str, Any]) -> Optional[str]:
    return next((name for name, spec in (schema.get("input_fields") or {}).items() if isinstance(spec, Mapping) and spec.get("is_entity_id")), None)


def _path_nodes(graph: RecipeGraph, place: str) -> List[str]:
    return [*graph.lineage_back(place), place]


def _source_tables(raw: Mapping[str, Any], graph: RecipeGraph, place: str) -> List[str]:
    schemas = _schemas(raw)
    found = [n.split(":", 1)[1] for n in _path_nodes(graph, place) if n.startswith("T1:")]
    return [t for t in found if t in schemas]


def _steps(graph: RecipeGraph, nodes: Iterable[str]) -> List[dict]:
    return [s for n in nodes for s in graph.node(n).steps if isinstance(s, dict)]


def _strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, item in value.items():
            if key not in _PROSE:
                yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def _writes(step: Mapping[str, Any]) -> Set[str]:
    """The columns a step gives a value to (a new one or an old one again). Generous: a column named by a step that changes values counts."""
    out: Set[str] = set()
    for key in ("named_exprs", "named_aggs"):
        if isinstance(step.get(key), Mapping):
            out.update(step[key])
    action = step.get("action")
    if action == A.RENAME and isinstance(step.get("mapping"), Mapping):
        out.update(step["mapping"].values())
    if action in (A.RANK, A.CUM_SUM, A.CUM_COUNT, A.STR_EXTRACT, A.STR_SPLIT, A.STR_SPLITN, A.CAST, A.FILL_NULL, A.FILL_NAN, A.INTERPOLATE, A.ROUND, A.STR_STRIP_CHARS, A.STR_REPLACE_ALL, A.EXPLODE, A.UNNEST, A.SHIFT):
        for key in ("columns", "column", "subset"):
            value = step.get(key)
            out.update([value] if isinstance(value, str) else value or [])
        if isinstance(step.get("mapping"), Mapping):
            out.update(step["mapping"])
    for key in ("name", "variable_name", "value_name", "index_name"):
        if isinstance(step.get(key), str) and action != A.JOIN:
            out.add(step[key])
    for text in _strings(step):
        out.update(re.findall(r"\.alias\(\s*['\"]([^'\"]+)['\"]", text))
    return out


def _holders(raw: Mapping[str, Any], graph: RecipeGraph, place: str, column: str) -> List[str]:
    """The source tables on the way to the place whose file holds `column` and whose own tier 1 does not drop it."""
    schemas = _schemas(raw)

    def dropped(table: str) -> bool:
        return any(s.get("action") == A.DROP and column in (s.get("columns") or []) for s in _steps(graph, [f"T1:{table}"]))

    return [t for t in _source_tables(raw, graph, place) if column in (schemas[t].get("input_fields") or {}) and not dropped(t)]


def _origin(raw: Mapping[str, Any], graph: RecipeGraph, place: str, column: str) -> Optional[str]:
    """The one source table whose file holds `column` as the place shows it, or None: none or several hold it, a step on the way writes it, or the table is not the base of a join on the way."""
    holders = _holders(raw, graph, place, column)
    if len(holders) != 1:
        return None
    table = holders[0]
    path = _path_nodes(graph, place)
    if any(column in _writes(step) for step in _steps(graph, path)):
        return None
    start = f"T1:{table}"
    for node in path:
        parents = list(graph.parents(node))
        if len(parents) > 1:
            through = [p for p in parents if p == start or start in graph.lineage_back(p)]
            if through and parents[0] not in through:
                return None
    return table


def _lost_ids(before: Any, after: Any, column: str) -> Optional[Tuple[Set[str], Set[str]]]:
    """(the ids of `before` with no line left in `after`, the ids that stay with fewer lines), or None when a line with an EMPTY id was removed: it belongs to no entity and cannot be traced."""
    def counts(table: Any) -> Counter:
        frame = table.lazy().select(pl.col(column).cast(pl.String).alias("i")).group_by("i").len().collect()
        return Counter(dict(zip(frame["i"].to_list(), frame["len"].to_list())))
    first, last = counts(before), counts(after)
    if first[None] != last[None]:
        return None
    return {i for i in first if i not in last}, {i for i, n in first.items() if i in last and last[i] < n}


def _keep_all_but(column: str, ids: Sequence[str]) -> dict:
    return {"action": A.FILTER, "column": column, "op": "not_in", "value": sorted(ids), "na": "keep"}


def _ids(table: Any, column: str) -> Set[str]:
    return set(table.select(pl.col(column).cast(pl.String)).drop_nulls().unique().collect()[column].to_list())


def source_removal(raw: Mapping[str, Any], graph: RecipeGraph, removals: Sequence[Tuple[dict, str]], table_at: Callable[[str], Tuple[Any, Any]]) -> SourceRemoval:
    """The row steps `removals` ((audit node, place it is written at)) as filters on the source tables. `table_at(node)`: the table of a node without and with the audit steps."""
    schemas = _schemas(raw)
    out = SourceRemoval()

    def add(table: str, steps: List[dict]) -> None:
        out.prepend.setdefault(table, []).extend(steps)

    def entities_of(ids: Set[str], place: str) -> bool:
        tables = [t for t in _source_tables(raw, graph, place) if _id_column(schemas[t])]
        for table in tables:
            add(table, [_keep_all_but(_id_column(schemas[table]), ids)])
        out.entities = True
        return bool(tables)

    for node, place in removals:
        if node.get("node_type") not in _ROW_STEP_TYPES:
            continue
        params = node.get("params") or {}
        column = params.get("column")
        try:
            conditions = translate_t3_node(node)
        except UntranslatableNode:
            return SourceRemoval(why=NO_ORIGIN)
        out.columns.add(column)
        tables = _source_tables(raw, graph, place)
        ids_here = {t: _id_column(schemas[t]) for t in tables}
        holders = _holders(raw, graph, place, column)
        if column in ids_here.values():
            before = table_at(place)[0].lazy()
            if column not in before.collect_schema().names():
                return SourceRemoval(why=NO_ORIGIN)
            holder = next(t for t, c in ids_here.items() if c == column)
            engine = data_entry(raw, schemas[holder], "tier1", where=place_name(raw, f"T1:{holder}"))
            out.named.append((tuple(t for t, c in ids_here.items() if c), _ids(before, column) - _ids(apply_conditions(before, conditions, engine), column)))
            for table, id_column in ids_here.items():
                if id_column:
                    add(table, [{**c, **({"column": id_column} if "column" in c else {}), **({"subset": [id_column]} if "subset" in c else {})} for c in conditions])
            out.entities = True
            continue
        if holders == [METADATA] and not any(column in _writes(s) for s in _steps(graph, _path_nodes(graph, place))):
            # a column of the metadata (one line per entity): the ids of the metadata lines the condition removes
            id_column = _id_column(schemas[METADATA])
            if id_column is None:
                return SourceRemoval(why=NO_ORIGIN)
            before = table_at(f"T1:{METADATA}")[0].lazy()
            engine = data_entry(raw, schemas[METADATA], "tier1", where=place_name(raw, f"T1:{METADATA}"))      # the engine that runs these filters in the build
            lost = _lost_ids(before, apply_conditions(before, conditions, engine), id_column)
            if lost is None or not entities_of(lost[0], place):
                return SourceRemoval(why=NO_ORIGIN)
            continue
        table = _origin(raw, graph, place, column)
        if table is not None:
            add(table, [dict(c) for c in conditions])
            out.lines.add(column)
            continue
        # a value the recipe works out: only when the entities that lost a line lost all of them
        before, after = table_at(place)
        names = before.lazy().collect_schema().names()
        id_column = next((c for c in ids_here.values() if c and c in names), None)
        if id_column is None:
            return SourceRemoval(why=NO_ORIGIN)
        lost = _lost_ids(before, after, id_column)
        if lost is None or lost[1] or not entities_of(lost[0], place):
            return SourceRemoval(why=NO_ORIGIN)
    return out


def removed_elsewhere(raw: Mapping[str, Any], graph: RecipeGraph, removal: SourceRemoval, node: str) -> Optional[Dict[str, List[dict]]]:
    """For the steps that name entities by their id: `removal.prepend` with the entities they removed taken out of EVERY table the figure `node` is built from, also the tables the place of the step
    is not built from. Only those entities: a line with no id stays, and so does an entity that was not at the place of the step. None when that takes out nothing more. A count over such a table
    still holds an entity the user removed, and the figure may show it no longer."""
    schemas = _schemas(raw)
    prepend = {table: list(steps) for table, steps in removal.prepend.items()}
    more = False
    for table in _source_tables(raw, graph, node):
        id_column = _id_column(schemas[table])
        ids = set().union(*(removed for done_on, removed in removal.named if table not in done_on))
        if id_column and ids:
            prepend.setdefault(table, []).append(_keep_all_but(id_column, ids))
            more = True
    return prepend if more else None


def apply_conditions(lazy: Any, conditions: Sequence[dict], engine: DataEngineEntry) -> Any:
    """The translated conditions on a table, run by `engine`: the data engine of the tier whose table they stand for."""
    return engine.wrangler().run(lazy, [dict(c) for c in conditions])


def blocking_step(graph: RecipeGraph, places: Iterable[str], removal: SourceRemoval, id_columns: Sequence[str]) -> str:
    """Why the two ways of the removal may choose other rows (KEEPS_SOME), else "": a sample, a choice by position, or a unique whose groups the removal can cut, on the way to a place a
    row step is written at. A unique keeps whole groups only when its subset holds every column lines are removed by AND, when entities are removed, the id. A step AFTER the written places
    gets the same rows in both ways and does not matter."""
    before = list(dict.fromkeys(n for place in places for n in _path_nodes(graph, place)))
    for step in _steps(graph, before):
        action = step.get("action")
        if action == A.UNIQUE:
            subset = step.get("subset")
            subset = {subset} if isinstance(subset, str) else set(subset or [])
            if subset and removal.lines <= subset and (not removal.entities or subset & set(id_columns)):
                continue
            return KEEPS_SOME
        if action in KEEPS_SOME_ROWS_ACTIONS:
            return KEEPS_SOME
    return ""


def can_calculate(graph: RecipeGraph, plot_node: str) -> bool:
    """True when a step on the way to the figure may work a value out over rows (anything not proved to work row by row): only then can a value not follow."""
    return not all(row_by_row(s) or s.get("action") in KEEPS_SOME_ROWS_ACTIONS for s in _steps(graph, graph.lineage_back(plot_node)))


def worked_out_after(graph: RecipeGraph, plot_node: str, places: Iterable[str]) -> bool:
    """True when an aggregation or a value over rows is worked out on the way to the figure AFTER every place a row step is written at (the steps of those places run before the audit steps)."""
    path = graph.lineage_back(plot_node)
    written = set(places)
    after = [n for n in path if n not in written and written & set(graph.lineage_back(n))]
    return any(s.get("action") in AGGREGATING_ACTIONS or computes_over_rows(s) for s in _steps(graph, after))


def calculated_columns(graph: RecipeGraph, node: str) -> Set[str]:
    """The columns the recipe works out over rows on the way to a figure or a place (its own steps too), and those a later formula makes from them. Formula by formula: a column written by a
    formula that reads one row only is not one."""
    out: Set[str] = set()
    for step in _steps(graph, _path_nodes(graph, node)):
        action = step.get("action")
        if action == A.RENAME:
            out |= {new for old, new in (step.get("mapping") or {}).items() if old in out}
        elif action == A.WITH_COLUMNS and isinstance(step.get("named_exprs"), Mapping):
            for name, text in step["named_exprs"].items():
                if text_over_rows(str(text)) or any(re.search(rf"col\(\s*['\"]{re.escape(c)}['\"]", str(text)) for c in out):
                    out.add(name)
        elif action in AGGREGATING_ACTIONS or computes_over_rows(step):
            out |= _writes(step)
    return out


def _named_in(text: str, column: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(column)}(?!\w)", text) is not None


def _parts(plot_entry: Mapping[str, Any]) -> Tuple[List[str], List[str]]:
    """(the texts of a plot entry that name data: aesthetics, facets and filter columns; the texts of other settings, which may name a column or not). Plot words are in neither: titles,
    legend names, and the values of `stat`, `position` and `geom`."""
    data: List[str] = []
    other: List[str] = []

    def walk(value: Any, key: str, kind: str) -> None:
        if isinstance(value, Mapping):
            if value.get("name") == "plotnine_labs":
                return
            for k, item in value.items():
                k = str(k)
                if k in _PROSE or k in _PLOT_WORDS:
                    continue
                inner = "data" if kind == "data" or k == "mapping" or k in _DATA_KEYS or k.startswith("facet") else ("filters" if k == "filters" else kind)
                walk(item, k, inner)
        elif isinstance(value, (list, tuple)):
            for item in value:
                walk(item, key, kind)
        elif isinstance(value, str):
            if kind == "data" or (kind == "filters" and key == "column"):
                data.append(value)
            elif kind != "filters":
                other.append(value)

    walk(plot_entry, "", "")
    return data, other


def _read(text: str, names: Sequence[str], read: Set[str], maybe: Set[str]) -> bool:
    """Adds to `read` the columns a data text of a figure reads and to `maybe` those it may read; False when it cannot be read. What `after_stat` and `after_scale` name is a result of the
    figure and no column; of `stage` only `start` reads the data."""
    for part in (text,) if text in names else text.split("~"):
        part = part.strip()
        if part in names:
            read.add(part)
            continue
        if part in ("", "."):
            continue
        try:
            todo = [ast.parse(part, mode="eval").body]
        except (SyntaxError, ValueError, RecursionError):
            return False
        while todo:
            node = todo.pop()
            called = node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else ""
            if called in ("after_stat", "after_scale"):
                continue
            if called == "stage":
                for start in [*node.args[:1], *[k.value for k in node.keywords if k.arg == "start"]]:
                    if isinstance(start, ast.Constant) and isinstance(start.value, str):
                        if not _read(start.value, names, read, maybe):
                            return False
                    else:
                        todo.append(start)
                continue
            if isinstance(node, ast.Name) and node.id in names:
                read.add(node.id)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                maybe.update(n for n in names if _named_in(node.value, n))
            todo.extend(ast.iter_child_nodes(node))
    return True


def figure_columns(plot_entry: Any, names: Sequence[str]) -> Tuple[List[str], List[str]]:
    """(the columns of the figure's table that the figure reads, those it may read), each in the order of the table. It reads what an aesthetic, a facet or a filter names, also inside an
    expression. It may read what another setting names. All of them may be read when it names none it surely reads or holds an expression that cannot be read."""
    entry = plot_entry if isinstance(plot_entry, Mapping) else {}
    data, other = _parts(entry)
    read: Set[str] = set()
    maybe = {n for n in names if any(_named_in(t, n) for t in other)}
    readable = True
    for text in data:
        readable = _read(text, names, read, maybe) and readable
    if not readable or not (read or maybe):
        maybe = set(names)
    return [n for n in names if n in read], [n for n in names if n in maybe and n not in read]


def dropped_line(graph: RecipeGraph, drops: Sequence[Tuple[dict, str]], plot_node: str) -> Optional[str]:
    """The line of a figure when the recipe works something out, before the place a column drop is written at, from the column it removes: the app does not check such values."""
    path = set(graph.lineage_back(plot_node))
    for node, place in drops:
        column = (node.get("params") or {}).get("column")
        if not column or place not in path:
            continue
        for step in _steps(graph, _path_nodes(graph, place)):
            action = step.get("action")
            quoted = re.compile(rf"['\"]{re.escape(column)}['\"]")
            formulas = {**(step.get("named_exprs") or {}), **(step.get("named_aggs") or {})} if isinstance(step.get("named_exprs") or step.get("named_aggs"), Mapping) else {}
            if any(name != column and quoted.search(str(text)) for name, text in formulas.items()):
                return DROPPED_LINE
            if (action in AGGREGATING_ACTIONS or action in _JOINS_COLUMNS) and any(_named_in(t, column) for t in _strings(step)):
                return DROPPED_LINE
    return None


def _groups(values: Any, relative: float, floor: float) -> Dict[float, int]:
    """{value: group} for the sorted different values of a decimal column: neighbours within `relative` of the larger one, or within `floor`, share a group."""
    out: Dict[float, int] = {}
    group, last = 0, None
    for value in values:
        if last is not None:
            finite = math.isfinite(value) and math.isfinite(last)
            if not (finite and value - last <= max(relative * max(abs(value), abs(last)), floor)):
                group += 1
        out[value] = group
        last = value
    return out


def _rows(audited: Any, reference: Any, columns: Sequence[str], loose: bool) -> Tuple[Any, Any]:
    """The rows of the columns of both tables, counted. A decimal number is replaced by its group over the values of both (`_groups`; `loose` joins also what is within the last digits of the
    largest value of the column, and leaves out nested columns that hold decimals); texts for every other type that can be one."""
    first, second = audited.select(list(columns)).collect(), reference.select(list(columns)).collect()
    kept: List[str] = []
    wanted_a, wanted_r = [], []
    for c in columns:
        dtype = first[c].dtype
        if dtype.is_float():
            values = pl.concat([first[c].cast(pl.Float64), second[c].cast(pl.Float64)]).drop_nulls().drop_nans().unique().sort().to_list()
            relative = _TIGHT.get(dtype, 1e-12)
            largest = max((abs(v) for v in values if math.isfinite(v)), default=0.0)
            group = _groups(values, relative, relative * max(1.0, largest) if loose else 0.0)
            expr = pl.col(c).cast(pl.Float64).fill_nan(None).replace_strict(list(group), list(group.values()), default=None, return_dtype=pl.Int64).alias(c)
            nan = pl.col(c).is_nan().alias(f"_nan_{c}")
            wanted_a.extend([expr, nan])
            wanted_r.extend([expr, nan])
            kept.extend([c, f"_nan_{c}"])
            continue
        if dtype.is_nested():
            if loose and "Float" in str(dtype):
                continue
            expr = pl.col(c)
        else:
            expr = pl.col(c).cast(pl.String).alias(c)
        wanted_a.append(expr)
        wanted_r.append(expr)
        kept.append(c)
    a, r = first.select(wanted_a), second.select(wanted_r)
    return a.group_by(kept).len("_n"), r.group_by(kept).len("_n")


def _more(first: Any, second: Any) -> bool:
    """True when `first` holds a row more often than `second`."""
    columns = [c for c in first.columns if c != "_n"]
    joined = first.join(second, on=columns, how="left", nulls_equal=True, suffix="_b")
    return bool(joined.filter(pl.col("_n_b").is_null() | (pl.col("_n_b") < pl.col("_n"))).height)


def _equal(audited: Any, reference: Any, columns: Sequence[str], loose: bool = False) -> bool:
    if not columns:
        return audited.select(pl.len()).collect().item() == reference.select(pl.len()).collect().item()
    a, r = _rows(audited, reference, columns, loose)
    return not _more(a, r) and not _more(r, a)


def same_rows(audited: Any, reference: Any, calculated: Set[str]) -> str:
    """"" when the two tables of a place hold the same rows, each as often, on the columns of the audited one that are not worked out over rows; else why it cannot be told."""
    audited, reference = audited.lazy(), reference.lazy()
    held = reference.collect_schema().names()
    columns = [c for c in audited.collect_schema().names() if c not in calculated]
    if any(c not in held for c in columns):
        return NOT_SAME_ROWS
    if _equal(audited, reference, columns):
        return ""
    return LAST_DIGITS if _equal(audited, reference, columns, loose=True) else NOT_SAME_ROWS


def compare_figure(audited: Any, reference: Any, columns: Sequence[str], calculated: Set[str] = frozenset()) -> Verdict:
    """The verdict on one figure: the rows of `columns` of the audited table against those of the reference, the order of the rows left out. It did not follow only when the audited table holds a
    row the reference does not (or holds less often) AND a calculated column differs; every other difference cannot be told."""
    audited, reference = audited.lazy(), reference.lazy()
    held_a, held_r = audited.collect_schema().names(), reference.collect_schema().names()
    shared = [c for c in columns if c in held_a and c in held_r]
    if not shared:
        return Verdict(CANNOT_TELL, why=NOT_SAME_ROWS)
    try:
        if _equal(audited, reference, shared):
            return Verdict(FOLLOWED)
        if _equal(audited, reference, shared, loose=True):
            return Verdict(CANNOT_TELL, why=LAST_DIGITS)
        a, r = _rows(audited, reference, shared, loose=False)
        differ = [c for c in shared if c in calculated and _column(a, c) != _column(r, c)] if _more(a, r) else []
    except pl.exceptions.PolarsError:
        return Verdict(CANNOT_TELL, why=NOT_RUN)
    return Verdict(NOT_FOLLOWED, columns=tuple(differ)) if differ else Verdict(CANNOT_TELL, why=NOT_SAME_ROWS)


def compare_plot(audited: Any, reference: Any, columns: Tuple[Sequence[str], Sequence[str]], calculated: Set[str] = frozenset()) -> Verdict:
    """`compare_figure` for the columns of `figure_columns`: only a column the figure surely reads can say that a value did not follow; a difference in one it may read cannot be told."""
    read, maybe = columns
    if read:
        verdict = compare_figure(audited, reference, read, calculated)
        if verdict.state != FOLLOWED or not maybe:
            return verdict
    verdict = compare_figure(audited, reference, [*read, *maybe], calculated)
    return verdict if verdict.state == FOLLOWED else Verdict(CANNOT_TELL, why=NOT_SURE_READ)


def _column(rows: Any, column: str) -> Counter:
    out: Counter = Counter()
    nan = f"_nan_{column}"
    marks = rows[nan].to_list() if nan in rows.columns else [None] * rows.height
    for value, mark, number in zip(rows[column].to_list(), marks, rows["_n"].to_list()):
        out[(str(value), mark)] += number
    return out


def sentence(verdict: Verdict, words: EntityWords = EntityWords()) -> Optional[str]:
    """The ONE line of a figure about the values the recipe works out (every surface says this one; words PROVISIONAL), or None."""
    if verdict.state == NOT_FOLLOWED and verdict.one_table:
        # true whether the user meant the entity or only its lines of that table
        one = verdict.one_table == 1
        who = f"{'an' if words.noun[:1].lower() in 'aeiou' else 'a'} {words.noun}" if one else f"at least one of the {words.plural}"
        return (f"Calculated values in this figure still count {who} you removed at one table ({', '.join(verdict.columns)}). "
                f"If you removed only {'its' if one else 'their'} lines of that table, this can be right.")
    if verdict.state == NOT_FOLLOWED:
        return f"Calculated values in this figure did not follow your audit steps ({', '.join(verdict.columns)}): they still count what was removed."
    if verdict.state == CANNOT_TELL:
        return f"The app cannot tell whether calculated values in this figure followed your audit steps: {verdict.why}."
    if verdict.state == FOLLOWED and verdict.after:
        return "The values the recipe works out after your audit steps are worked out from what is left."
    return None
