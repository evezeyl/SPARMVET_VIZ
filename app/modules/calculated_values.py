# engine: python-polars (compares the rows of two tables of a figure and writes the source filters of a removal)
"""Whether the values a figure shows followed the audit steps, MEASURED (D-2045; words PROVISIONAL).

The problem: a recipe works out a value over many rows (a mean, a share, a count of a whole country) and the user removes rows at a place after that step. The rows go, the value still counts them,
and the figure looks right. Reading the formulas can say too much or too little. So the app measures: the same removal is done at the START of the lineage (the lines are taken out of the source
tables as read, the recipe is run again, `audit_run.reference_plot`) and the table of the figure is compared with the table the audit steps give. The same recipe on the same data is
deterministic, so a difference comes from the place of the removal and from nothing else, once the cases below are told as "cannot tell".

WHICH LINES ARE TAKEN OUT AT THE START (`source_removal`), for each row step:
- a condition on the id column, or on a column of the metadata (one line per entity): a removal of ENTITIES. Their lines are taken out of every source table the place is built from;
- a condition on a column read from the file of one table, that no step before the place writes, and whose table is the base of every join on the way: the same condition on that table as read;
- any other condition, when every entity that lost a line at the place lost all of them: a removal of entities;
- otherwise it cannot be told. A column drop takes no line, so there is nothing to measure for it (a value worked out from the dropped column is not looked at).
The filters are the first steps of tier 1, so they run after the completion of the ids: an entity that is taken out gets no added line.

"CANNOT TELL" as well when a step keeps only some rows (head, sample, a unique that the removal can change): the other way of the removal would choose other rows, which is not a value that
did not follow. Nothing is said when no step on the way can work a value out over rows.

A NEUTRAL SENTENCE, one for a figure (`sentence`); it blocks nothing and asks nothing, and it names no entity.

Pure: no Shiny, no file. The tables are handed in by the caller.

# @deps
# provides: class:Verdict, class:SourceRemoval, function:source_removal, function:compare_figure, function:figure_columns, function:calculated_columns, function:worked_out_after, function:can_calculate, function:blocking_step, function:sentence
# consumes: app/modules/audit_readers.py (row_by_row, computes_over_rows, AGGREGATING_ACTIONS, KEEPS_SOME_ROWS_ACTIONS), libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/action_names.py, libs/utils/src/utils/entity_words.py (EntityWords), libs/utils/src/utils/t3_translator.py (translate_t3_node)
# consumed_by: app/modules/calculated_run.py, app/handlers/export_handlers.py, app/tests/test_calculated_values.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

import polars as pl

from app.modules.audit_readers import AGGREGATING_ACTIONS, KEEPS_SOME_ROWS_ACTIONS, computes_over_rows, row_by_row
from utils import action_names as A
from utils.entity_words import EntityWords
from utils.recipe_graph import RecipeGraph
from utils.t3_translator import UntranslatableNode, translate_t3_node

FOLLOWED = "followed"          # measured: the figure's table is what the removal done at the start gives
NOT_FOLLOWED = "not_followed"  # measured: it is not
CANNOT_TELL = "cannot_tell"    # not measured: `why` says it in a few words
NOTHING = ""                   # nothing to say: no step on the way can work a value out over rows

# why it cannot be told (PROVISIONAL words; they end the sentence of `sentence`)
NO_ORIGIN = "the removed lines cannot be traced back to the data files"
KEEPS_SOME = "a step of the recipe keeps only some of the rows"
NOT_SAME_ROWS = "doing the removal at the start does not give the same rows"
NOT_RUN = "the recipe could not be run with the removal at the start"
TOO_LONG = "it took too long to measure"

_SOURCES = ("data_schemas", "additional_datasets_schemas", "metadata_schema")
METADATA = "metadata_schema"
_ROW_STEP_TYPES = ("filter_row", "exclusion_row")
# keys of a step or a plot entry that hold text for people, never a column or a formula
_PROSE = frozenset({"ui_label", "description", "why", "comment", "figure_caption", "figure_remarks", "taxonomy", "from", "labs", "title", "subtitle", "name"})


@dataclass(frozen=True)
class Verdict:
    """What was measured for one figure: `state` (above), `columns` (the calculated columns that differ), `why` (CANNOT_TELL), `after` (a value is worked out after the steps, so it is right)."""
    state: str
    columns: Tuple[str, ...] = ()
    why: str = ""
    after: bool = False


@dataclass
class SourceRemoval:
    """`prepend`: {source table: the steps to run first on it}. `why`: not empty when a step cannot be translated (then nothing is measured). `ids`: the removal is one of entities;
    `columns`: the columns the conditions act on."""
    prepend: Dict[str, List[dict]] = field(default_factory=dict)
    why: str = ""
    entities: bool = False
    columns: Set[str] = field(default_factory=set)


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
    if action in (A.CAST, A.FILL_NULL, A.FILL_NAN, A.INTERPOLATE, A.ROUND, A.STR_STRIP_CHARS, A.STR_REPLACE_ALL, A.EXPLODE, A.UNNEST, A.SHIFT):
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


def _lost_ids(before: Any, after: Any, column: str) -> Tuple[Set[str], Set[str]]:
    """(the ids of `before` with no line left in `after`, the ids that stay with fewer lines)."""
    def counts(table: Any) -> Counter:
        frame = table.lazy().select(pl.col(column).cast(pl.String).alias("i")).drop_nulls().group_by("i").len().collect()
        return Counter(dict(zip(frame["i"].to_list(), frame["len"].to_list())))
    first, last = counts(before), counts(after)
    return {i for i in first if i not in last}, {i for i, n in first.items() if i in last and last[i] < n}


def _keep_all_but(column: str, ids: Sequence[str]) -> dict:
    return {"action": A.FILTER, "column": column, "op": "not_in", "value": sorted(ids), "na": "keep"}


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
            gone, _ = _lost_ids(before, _apply(before, conditions), id_column)
            if not entities_of(gone, place):
                return SourceRemoval(why=NO_ORIGIN)
            continue
        table = _origin(raw, graph, place, column)
        if table is not None:
            add(table, [dict(c) for c in conditions])
            continue
        # a value the recipe works out: only when the entities that lost a line lost all of them
        before, after = table_at(place)
        names = before.lazy().collect_schema().names()
        id_column = next((c for c in ids_here.values() if c and c in names), None)
        if id_column is None:
            return SourceRemoval(why=NO_ORIGIN)
        gone, fewer = _lost_ids(before, after, id_column)
        if fewer or not entities_of(gone, place):
            return SourceRemoval(why=NO_ORIGIN)
    return out


def _apply(lazy: Any, conditions: Sequence[dict]) -> Any:
    """The translated conditions on a table, with the engine's own actions (registered on import)."""
    from transformer.data_wrangler import DataWrangler
    return DataWrangler().run(lazy, [dict(c) for c in conditions])


def blocking_step(graph: RecipeGraph, places: Iterable[str], removal: SourceRemoval, id_columns: Sequence[str]) -> str:
    """Why the two ways of the removal may choose other rows (KEEPS_SOME), else "": a sample, a choice by position, or a unique whose groups the removal can cut, on the way to a place a
    row step is written at. A step AFTER the written places gets the same rows in both ways and does not matter."""
    inside = set(removal.columns) if not removal.entities else set(id_columns)
    before = list(dict.fromkeys(n for place in places for n in _path_nodes(graph, place)))
    for step in _steps(graph, before):
        action = step.get("action")
        if action == A.UNIQUE:
            subset = step.get("subset")
            subset = {subset} if isinstance(subset, str) else set(subset or [])
            if subset & inside and (removal.entities or removal.columns <= subset):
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


def calculated_columns(graph: RecipeGraph, plot_node: str) -> Set[str]:
    """The columns the recipe works out over rows on the way to the figure, and those a later formula makes from them."""
    out: Set[str] = set()
    for step in _steps(graph, graph.lineage_back(plot_node)):
        action = step.get("action")
        if action in AGGREGATING_ACTIONS or computes_over_rows(step):
            out |= _writes(step)
        elif action == A.RENAME:
            out |= {new for old, new in (step.get("mapping") or {}).items() if old in out}
        elif action == A.WITH_COLUMNS:
            out |= {name for name, text in (step.get("named_exprs") or {}).items() if any(re.search(rf"col\(\s*['\"]{re.escape(c)}['\"]", str(text)) for c in out)}
    return out


def figure_columns(plot_entry: Any, names: Sequence[str]) -> List[str]:
    """The columns of the figure's table that the plot entry names (aesthetics, facets, filters, params), in the order of the table. All of them when it names none."""
    named = set(_strings(plot_entry if isinstance(plot_entry, Mapping) else {}))
    words = {w for text in named for w in re.split(r"[~+\s,()]+", text)} | named
    return [n for n in names if n in words] or list(names)


def _rows(table: Any, columns: Sequence[str]) -> Any:
    """The rows of the columns, counted: texts for every type that can be one, decimals rounded to 9 figures (the order of a sum changes the last bits)."""
    schema = table.collect_schema()
    wanted = []
    for c in columns:
        dtype = schema[c]
        if dtype.is_float():
            wanted.append(pl.col(c).round_sig_figs(9).cast(pl.String).alias(c))
        elif dtype.is_nested():
            wanted.append(pl.col(c))
        else:
            wanted.append(pl.col(c).cast(pl.String).alias(c))
    return table.select(wanted).group_by(list(columns)).len("_n").collect()


def _more(first: Any, second: Any, columns: Sequence[str]) -> bool:
    """True when `first` holds a row more often than `second`."""
    joined = first.join(second, on=list(columns), how="left", nulls_equal=True, suffix="_b")
    return bool(joined.filter(pl.col("_n_b").is_null() | (pl.col("_n_b") < pl.col("_n"))).height)


def compare_figure(audited: Any, reference: Any, columns: Sequence[str], calculated: Set[str] = frozenset()) -> Verdict:
    """The verdict on one figure: the rows of `columns` of the audited table against those of the reference, the order of the rows left out. A row the audited table holds and the reference does not
    (or holds less often) is a value or a row that still counts what was removed; rows only the reference holds are not told as that."""
    audited, reference = audited.lazy(), reference.lazy()
    held_a, held_r = audited.collect_schema().names(), reference.collect_schema().names()
    shared = [c for c in columns if c in held_a and c in held_r]
    if not shared:
        return Verdict(CANNOT_TELL, why=NOT_SAME_ROWS)
    try:
        a, r = _rows(audited, shared), _rows(reference, shared)
        extra = _more(a, r, shared)
        if not extra:
            return Verdict(CANNOT_TELL, why=NOT_SAME_ROWS) if _more(r, a, shared) else Verdict(FOLLOWED)
        differ = [c for c in shared if c in calculated and _column(a, c) != _column(r, c)]
    except pl.exceptions.PolarsError:
        return Verdict(CANNOT_TELL, why=NOT_RUN)
    return Verdict(NOT_FOLLOWED, columns=tuple(differ))


def _column(rows: Any, column: str) -> Counter:
    out: Counter = Counter()
    for value, number in zip(rows[column].to_list(), rows["_n"].to_list()):
        out[str(value)] += number
    return out


def sentence(verdict: Verdict, entity: EntityWords) -> Optional[str]:
    """The ONE line of a figure about the values the recipe works out (every surface says this one; words PROVISIONAL), or None."""
    if verdict.state == NOT_FOLLOWED:
        which = f" ({', '.join(verdict.columns)})" if verdict.columns else ""
        return f"Calculated values in this figure did not follow your audit steps{which}: they still count what was removed."
    if verdict.state == CANNOT_TELL:
        return f"The app cannot tell whether calculated values in this figure followed your audit steps: {verdict.why}."
    if verdict.state == FOLLOWED and verdict.after:
        return f"The recipe works out values after your audit steps: a count or a share is of the {entity.plural} that are left."
    return None
