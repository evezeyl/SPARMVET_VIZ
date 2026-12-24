"""The answer of the gate of a column drop is compared with what REALLY happens, for every registered action (D-0782 b, D-0927, D-0477, D-0460).

A drop that the app accepts must never fail or change a result without a word that names where. So each case is a small recipe whose last place holds one step, run twice by the engine's own actions: as it is, and with the drop
written at a place above. Then, for every column of every place above:

- ACCEPTED with no note and no step named: the recipe builds, and nothing but the column differs (rows, other columns, other values);
- ACCEPTED with a note: it builds, no row differs, and every column that differs is named in the note (a join no longer needs its suffix);
- ACCEPTED with a later step that holds a formula: anything can happen, because the app does not read what is written inside a formula (D-0356, D-0444); the warning names that step
  (`DropGate.formula_steps`, `key_drop.drop_warning`);
- REFUSED: the build fails, or something else than the column differs. A refusal of a drop that would have changed nothing is in `REFUSED_WITHOUT_HARM`, by name and with its reason; the test fails for a
  new one, and for a reason that no longer holds.

`CASES` is the table: every registered action with only its required parameters, and with every optional parameter that holds a column. A new action, or a new parameter that holds a column, fails
`test_the_cases_cover_*` until it has its case.

The order of the columns is no difference (a column that is written anew moves to the end); the order of the rows is.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drop_is_judged_as_it_runs.py -q

# @deps
# provides: —
# consumes: libs/utils/src/utils/key_drop.py (DropGate), libs/utils/src/utils/step_effects.py, libs/transformer/src/transformer/data_assembler.py, libs/transformer/src/transformer/data_wrangler.py, app/shared/catalogues.py
# consumed_by: —
# doc: .claude/knowledge/decision_ledger.md (D-0460, D-0477, D-0782, D-0927), .claude/design/spaces/HOME.md
# @end_deps
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import polars as pl
import pytest

from app.modules.audit_run import changed_besides
from app.shared.catalogues import action_schemas
from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler
from utils import key_drop, step_effects as fx
from utils.plan_book import Plan, PlanBook
from utils.recipe_factory import minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema
from utils.recipe_graph import build_graph

SCHEMAS = action_schemas()
NOTHING = {"action": "polars_head", "n": 1000}                 # a named place holds at least one step; this one changes nothing
NAN = float("nan")


def s(action: str, **params: Any) -> dict:
    return {"action": action, **params}


# ---------------------------------------------------------------------------------------------------------------- a small world, run by the engine's own actions

@dataclass
class Run:
    frames: Dict[str, pl.DataFrame]          # the table at the end of every place
    plans: Dict[Tuple[str, int], Plan]       # its columns after every step
    error: Optional[str] = None


def run(recipe: dict, tables: Dict[str, pl.DataFrame], with_plans: bool = False) -> Run:
    """Every place of the recipe in order, by the engine's own classes: the steps of a joined table by `DataAssembler`, all others by `DataWrangler`."""
    graph, out = build_graph(recipe), Run({}, {})
    for node_id in graph.nodes():
        node = graph.node(node_id)
        parents = graph.parents(node_id)
        steps = [copy.deepcopy(x) for x in node.steps]
        try:
            for k in range(0 if with_plans else len(steps), len(steps) + 1):
                if not parents:
                    frame = tables[node.name]
                elif len(parents) > 1:
                    of_table = {graph.node(p).name: out.frames[p].lazy() for p in parents}
                    frame = DataAssembler(of_table, recipe_id="r", join_id=node.name).assemble(copy.deepcopy(steps[:k])).collect() if k else out.frames[parents[0]]
                else:
                    frame = DataWrangler().run(out.frames[parents[0]].lazy(), steps[:k]).collect()
                out.plans[(node_id, k)] = Plan.of((name, str(dtype)) for name, dtype in frame.schema.items())
            if node.kind == "P":
                missing = [c for c in graph.plot_columns(node.name) if c not in frame.columns]
                if missing:
                    raise ValueError(f"the plot {node.name} has no column {missing}")
        except Exception as error:  # noqa: BLE001 - the failure is the data
            out.error = f"{node_id}: {str(error).splitlines()[0]}"
            return out
        out.frames[node_id] = frame
    return out


def with_drop(recipe: dict, place: str, column: str) -> dict:
    made = copy.deepcopy(recipe)
    tier, _, name = place.partition(":")
    bodies = {**made["data_schemas"], **made.get("joins", {})}
    holder = bodies[name]["tier1"] if tier == "T1" else next(b[f"tier{tier[1]}"][name] for b in bodies.values() if name in b.get(f"tier{tier[1]}", {}))
    holder["steps"].append(s("polars_drop", columns=[column]))
    return made


@dataclass
class Verdict:
    refusal: Optional[str]
    notes: Tuple[str, ...]
    formulas: Tuple[str, ...]        # the later steps that hold a formula, as the warning names them
    uncertain: bool
    harm: str                # what really happens with the drop: "" when nothing but the column differs
    fails: bool = False      # the recipe does not build with the drop
    rows: bool = False       # other rows
    others: Tuple[str, ...] = ()      # the other columns that are gone, new or hold other values


def differs(before: Run, after: Run, nodes: List[str], dropped: str) -> Tuple[bool, Tuple[str, ...]]:
    """Whether a table of `nodes` has another number of rows, and the columns that are gone, new or (with the same number of rows) hold other values, beside `dropped`."""
    rows, others = False, set()
    for node in nodes if after.error is None else ():
        one, two = before.frames[node], after.frames[node]
        rows = rows or one.height != two.height
        others |= set(one.columns) ^ set(two.columns)
        others |= {c for c in set(one.columns) & set(two.columns) if one.height == two.height and not one[c].equals(two[c])}
    return rows, tuple(sorted(others - {dropped}))


def judge(recipe: dict, tables: Dict[str, pl.DataFrame], places: List[str], suffix: str = "") -> Dict[Tuple[str, str], Verdict]:
    """(place, column) -> the answer of the gate, with the engine's plan of the recipe as HOME gives it, beside what the run says. `suffix`: what a join adds to a column of the second table (T1:B)
    that the first one has too, so `x_right` gone below the join is the dropped column itself."""
    before = run(recipe, tables, with_plans=True)
    assert before.error is None, f"the case itself must build: {before.error}"
    gate = key_drop.DropGate(recipe, PlanBook(before.plans))
    assert gate.error is None, gate.error
    below = {p: gate.graph.below(p) for p in places}
    found = {}
    for place in places:
        for column in before.frames[place].columns:
            after = run(with_drop(recipe, place, column), tables)
            harm = after.error or ""
            for node in below[place] if not harm else ():
                _same, besides = changed_besides(before.frames[node].lazy(), after.frames[node].lazy(), [column] + ([column + suffix] if place == "T1:B" else []))
                harm = harm or (f"{node}: {besides}" if besides else "")
            facts = gate.facts(place, column)
            found[(place, column)] = Verdict(gate.plain_refusal(place, [column]), gate.notes(place, [column]), gate.formula_steps(place, [column]), facts.uncertain, harm, after.error is not None, *differs(before, after, below[place], column))
            long = gate.problem(place, [column]) or gate.later_use_problem(place, [column])
            assert bool(long) == bool(found[(place, column)].refusal), "the long and the short sentence are one decision"
    return found


# ---------------------------------------------------------------------------------------------------------------- the cases: one step on one table

ROWS = pl.DataFrame({
    "id": ["s1", "s2", "s3", "s4", "s5", "s6"], "a": ["x", "x", "y", None, "y", "x"], "b b": ["p,1", "q,2", "p,1", "r,3", "q,2", "p,1"],
    "n": [3, 1, 2, 3, None, 1], "m": [1, 1, 2, 2, 3, 3], "f": [1.0, NAN, 2.5, None, 0.5, 2.0], "day": [datetime(2024, 1, d) for d in (1, 1, 2, 8, 9, 20)],
    "t": [True, False, True, True, False, None], "u": [True, True, False, True, False, False], "l": [["p", "1"], ["q"], ["p", "1"], [], ["q", "2"], ["p"]],
    "cut": [0, 0, 1, 0, 1, 0], "st": [{"p": i, "q": str(i)} for i in range(6)]})
NUMBERS = pl.DataFrame({"id": [1, 2, 3, 4], "n": [3, 1, 2, 3], "f": [1.0, 4.0, 2.5, 0.5]})
PAIRS = pl.DataFrame({"a": ["x", "x", "y"], "b": ["1", "2", "1"], "n": [1, 1, 1]})                           # two rows are equal as soon as `a` or `b` is away
HOLES = pl.DataFrame({"a": ["x", None, "y", "z"], "n": [1, 2, None, 4], "ok": [1, 2, 3, 4]})
NANS = pl.DataFrame({"a": ["x", "y", "z"], "f": [1.0, NAN, 3.0], "g": [NAN, 2.0, 3.0], "n": [1, 2, 3]})
LONG = pl.DataFrame({"id": ["s1", "s1", "s2", "s2"], "site": ["A", "B", "A", "A"], "key": ["one", "two", "one", "two"], "v": [1, 2, 3, 4], "w": [5, 6, 7, 8]})

# name of the case -> (the table, the step). The name starts with the action; after ":" it says which optional parameters it has.
CASES: Dict[str, Tuple[pl.DataFrame, dict]] = {
    "modif_filter": (ROWS, s("modif_filter", column="n", op="ge", value=2, na="remove")),
    "modif_filter: a name with a space": (ROWS, s("modif_filter", column="b b", op="eq", value="p,1", na="keep")),
    "polars_all_horizontal": (ROWS, s("polars_all_horizontal", exprs=["t", "u"], target_column="both")),
    "polars_any_horizontal": (ROWS, s("polars_any_horizontal", exprs=["t", "u"], target_column="one")),
    "polars_bottom_k": (ROWS, s("polars_bottom_k", k=2, by=["f"])),
    "polars_cast": (ROWS, s("polars_cast", columns=["n"], dtype="String")),
    "polars_cast: target_column": (ROWS, s("polars_cast", columns=["n"], dtype="String", target_column="n_text")),
    "polars_cast: target_column is a column": (ROWS, s("polars_cast", columns=["n"], dtype="String", target_column="a")),
    "polars_cast: a pattern": (ROWS, s("polars_cast", columns=["^[nm]$"], dtype="String")),
    "polars_coalesce": (ROWS, s("polars_coalesce", exprs=["a", "b b"], target_column="ab")),
    "polars_count": (ROWS, s("polars_count")),
    "polars_cum_count": (ROWS, s("polars_cum_count", columns=["n"])),
    "polars_cum_count: target_column": (ROWS, s("polars_cum_count", columns=["n"], target_column="k")),
    "polars_cum_sum": (ROWS, s("polars_cum_sum", columns=["n"])),
    "polars_cum_sum: target_column": (ROWS, s("polars_cum_sum", columns=["n"], target_column="m")),
    "polars_describe": (NUMBERS, s("polars_describe")),
    "polars_drop": (ROWS, s("polars_drop", columns=["n"])),
    "polars_drop: one other column": (ROWS.select("id", "n"), s("polars_drop", columns=["n"])),         # the drop of `id` leaves a table with no column, so with no row: the engine says nothing
    "polars_drop_nans": (NANS, s("polars_drop_nans")),
    "polars_drop_nans: subset": (NANS, s("polars_drop_nans", subset=["f"])),
    "polars_drop_nulls": (HOLES, s("polars_drop_nulls")),
    "polars_drop_nulls: subset": (HOLES, s("polars_drop_nulls", subset=["n"])),
    "polars_dt_truncate": (ROWS, s("polars_dt_truncate", columns=["day"], every="1w")),
    "polars_dt_truncate: target_column": (ROWS, s("polars_dt_truncate", columns=["day"], every="1w", target_column="week")),
    "polars_explode": (ROWS, s("polars_explode", columns=["l"])),
    "polars_fill_nan": (ROWS, s("polars_fill_nan", columns=["f"], value=0.0)),
    "polars_fill_nan: target_column": (ROWS, s("polars_fill_nan", columns=["f"], value=0.0, target_column="f0")),
    "polars_fill_null": (ROWS, s("polars_fill_null", columns=["a"], value="n")),                                 # "n" is the text, not the column n
    "polars_fill_null: target_column": (ROWS, s("polars_fill_null", columns=["n"], strategy="forward", target_column="n0")),
    "polars_first": (NUMBERS, s("polars_first")),
    "polars_gather_every": (ROWS, s("polars_gather_every", n=2)),
    "polars_group_by": (ROWS, s("polars_group_by", by=["m"], named_aggs={"k": "pl.len()", "total": "pl.col('n').sum()"}, maintain_order=True)),
    "polars_group_by: an aggregate under the name of a column": (ROWS, s("polars_group_by", by=["m"], named_aggs={"a": "pl.col('b b').first()"}, maintain_order=True)),
    "polars_group_by: every other column": (NUMBERS, s("polars_group_by", by=["id"], named_aggs={"total": "pl.sum_horizontal(pl.all()).sum()"}, maintain_order=True)),
    "polars_group_by_dynamic": (ROWS, s("polars_group_by_dynamic", index_column="day", every="1w", closed="left", named_aggs={"total": "pl.col('m').sum()"})),
    "polars_group_by_dynamic: group_by": (ROWS.sort("a", "day"), s("polars_group_by_dynamic", index_column="day", every="1w", closed="left", group_by=["a"], named_aggs={"k": "pl.len()"})),
    "polars_head": (ROWS, s("polars_head", n=2)),
    "polars_head: one column": (ROWS.select("id"), s("polars_head", n=2)),
    "polars_interpolate": (ROWS, s("polars_interpolate", columns=["n"])),
    "polars_interpolate: target_column": (ROWS, s("polars_interpolate", columns=["n"], target_column="n_all")),
    "polars_last": (NUMBERS, s("polars_last")),
    "polars_limit": (ROWS, s("polars_limit", n=2)),
    "polars_list_join": (ROWS, s("polars_list_join", columns=["l"], separator=";")),
    "polars_list_join: target_column": (ROWS, s("polars_list_join", columns=["l"], separator=";", target_column="joined")),
    "polars_list_slice": (ROWS, s("polars_list_slice", columns=["l"], offset=0, length=1)),
    "polars_list_slice: a column says where, target_column": (ROWS, s("polars_list_slice", columns=["l"], offset="cut", target_column="rest")),
    "polars_max": (NUMBERS, s("polars_max")),
    "polars_max_horizontal": (ROWS, s("polars_max_horizontal", exprs=["n", "m"], target_column="top")),
    "polars_mean": (NUMBERS, s("polars_mean")),
    "polars_mean_horizontal": (ROWS, s("polars_mean_horizontal", exprs=["n", "m"], target_column="mid")),
    "polars_median": (NUMBERS, s("polars_median")),
    "polars_min": (NUMBERS, s("polars_min")),
    "polars_min_horizontal": (ROWS, s("polars_min_horizontal", exprs=["n", "m"], target_column="low")),
    "polars_null_count": (ROWS, s("polars_null_count")),
    "polars_pivot: index": (LONG, s("polars_pivot", on=["key"], index=["id"], aggregate_function="first")),
    "polars_pivot: values": (LONG.drop("w"), s("polars_pivot", on=["key"], values=["v"], aggregate_function="first")),
    "polars_pivot: index and values": (LONG, s("polars_pivot", on=["key"], index=["id"], values=["v"], aggregate_function="first")),
    "polars_quantile": (NUMBERS, s("polars_quantile", quantile=0.5)),
    "polars_rank": (ROWS, s("polars_rank", columns=["n"], method="min")),
    "polars_rank: target_column": (ROWS, s("polars_rank", columns=["n"], method="min", target_column="place")),
    "polars_remove": (ROWS, s("polars_remove", predicates=["pl.col('n') > 2", "pl.col('b b').str.starts_with('q')"])),
    "polars_rename": (ROWS, s("polars_rename", mapping={"a": "a2"})),
    "polars_reverse": (ROWS, s("polars_reverse")),
    "polars_rolling": (ROWS, s("polars_rolling", index_column="day", period="3d", closed="right", named_aggs={"total": "pl.col('m').sum()"})),
    "polars_rolling: group_by": (ROWS.sort("a", "day"), s("polars_rolling", index_column="day", period="3d", closed="right", group_by=["a"], named_aggs={"k": "pl.len()"})),
    "polars_round": (ROWS, s("polars_round", columns=["f"], decimals=0)),
    "polars_round: target_column": (ROWS, s("polars_round", columns=["f"], decimals=0, target_column="f0")),
    "polars_sample": (ROWS, s("polars_sample", n=2, seed=1)),
    "polars_select": (ROWS, s("polars_select", exprs=["id", "b b"])),
    "polars_select: a pattern": (ROWS, s("polars_select", exprs=["id", "^[nm]$"])),
    "polars_shift": (ROWS, s("polars_shift", columns=["n"])),
    "polars_shift: fill_value, target_column": (ROWS, s("polars_shift", columns=["n"], n=1, fill_value=0, target_column="n_before")),
    "polars_slice": (ROWS, s("polars_slice", offset=1)),
    "polars_sort": (ROWS, s("polars_sort", by=["b b", "id"], maintain_order=True)),
    "polars_std": (NUMBERS, s("polars_std")),
    "polars_str_extract": (ROWS, s("polars_str_extract", columns=["b b"], pattern="(\\d)")),
    "polars_str_extract: target_column": (ROWS, s("polars_str_extract", columns=["b b"], pattern="(\\d)", target_column="digit")),
    "polars_str_replace_all": (ROWS, s("polars_str_replace_all", columns=["b b"], pattern="p", value="a")),     # "a" is the text
    "polars_str_replace_all: target_column": (ROWS, s("polars_str_replace_all", columns=["b b"], pattern="p", value="z", target_column="b2")),
    "polars_str_split": (ROWS, s("polars_str_split", columns=["b b"], by=",")),
    "polars_str_split: target_column": (ROWS, s("polars_str_split", columns=["b b"], by=",", target_column="parts")),
    "polars_str_splitn": (ROWS, s("polars_str_splitn", columns=["b b"], by=",", n=2)),
    "polars_str_splitn: target_column": (ROWS, s("polars_str_splitn", columns=["b b"], by=",", n=2, target_column="parts")),
    "polars_str_strip_chars": (ROWS, s("polars_str_strip_chars", columns=["b b"])),
    "polars_str_strip_chars: target_column": (ROWS, s("polars_str_strip_chars", columns=["b b"], characters="p", target_column="b2")),
    "polars_sum": (NUMBERS, s("polars_sum")),
    "polars_sum_horizontal": (ROWS, s("polars_sum_horizontal", exprs=["n", "m"], target_column="total")),
    "polars_tail": (ROWS, s("polars_tail", n=2)),
    "polars_top_k": (ROWS, s("polars_top_k", k=2, by=["f"])),
    "polars_unique": (PAIRS, s("polars_unique", keep="first", maintain_order=True)),
    "polars_unique: subset": (PAIRS, s("polars_unique", subset=["a"], keep="first", maintain_order=True)),
    "polars_unnest": (ROWS, s("polars_unnest")),
    "polars_unnest: columns": (ROWS, s("polars_unnest", columns=["st"])),
    "polars_unpivot": (NUMBERS, s("polars_unpivot")),
    "polars_unpivot: index": (NUMBERS, s("polars_unpivot", index=["id"])),
    "polars_unpivot: on": (NUMBERS, s("polars_unpivot", on=["n"])),
    "polars_unpivot: on and index": (NUMBERS, s("polars_unpivot", on=["n"], index=["id"])),
    "polars_var": (NUMBERS, s("polars_var")),
    "polars_with_columns": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.col('n') + pl.col('m')"})),
    "polars_with_columns: a name with a space": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.col('b b').str.len_chars()"})),
    "polars_with_columns: a list of names": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.sum_horizontal(pl.col(['n', 'm']))"})),
    "polars_with_columns: bare names": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.max_horizontal('n', 'm')"})),
    "polars_with_columns: over": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.len().over('a')"})),
    "polars_with_columns: every column": (NUMBERS, s("polars_with_columns", named_exprs={"z": "pl.sum_horizontal(pl.all())"})),
    "polars_with_columns: all but one": (NUMBERS, s("polars_with_columns", named_exprs={"z": "pl.sum_horizontal(pl.exclude('id'))"})),
    "polars_with_columns: a pattern": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.sum_horizontal(pl.col('^[nm]$'))"})),
    "polars_with_columns: a type": (ROWS, s("polars_with_columns", named_exprs={"z": "pl.sum_horizontal(pl.col(pl.Int64))"})),
    "polars_with_row_index": (ROWS, s("polars_with_row_index", name="row")),
    "step_top_n_other": (ROWS, s("step_top_n_other", column="b b", n=1, other_label="Other", new_column="top")),
    "step_top_n_other: count_distinct": (ROWS, s("step_top_n_other", column="b b", n=1, other_label="Other", new_column="top", count_distinct="m")),
    "step_complete": (ROWS, s("step_complete", columns=["a", "b b"])),
    "step_complete: new_column": (ROWS, s("step_complete", columns=["a", "b b"], new_column="added")),
}
NOT_FOLLOWED = "the app cannot follow the columns through this step yet, so it refuses every drop above it (D-0460); a limit that current_limits.md names"
ANY = "*"                # in a table of exceptions: every column the app says it cannot follow
PER_COLUMN = "the step changes each column it picks on its own, so only this column would be missing; the app refuses every pick by a pattern that holds the column"
BY_DATA = "in this data the column decides nothing (no missing value, no row that differs only here); the app judges the recipe and not the data, and with other data rows would change"
REFUSED_WITHOUT_HARM: Dict[str, Dict[str, str]] = {
    "polars_cast: a pattern": {"n": PER_COLUMN, "m": PER_COLUMN},
    "polars_drop_nulls": {"ok": BY_DATA},
    "polars_group_by_dynamic": {ANY: NOT_FOLLOWED}, "polars_group_by_dynamic: group_by": {ANY: NOT_FOLLOWED}, "polars_rolling": {ANY: NOT_FOLLOWED}, "polars_rolling: group_by": {ANY: NOT_FOLLOWED},
    "polars_pivot: index and values": {ANY: NOT_FOLLOWED}, "polars_select: a pattern": {ANY: NOT_FOLLOWED},
    "polars_unique": {"n": BY_DATA},
    "polars_unpivot: on": {ANY: NOT_FOLLOWED}, "polars_unpivot: on and index": {ANY: NOT_FOLLOWED},
}
ALWAYS_NEEDED = {("polars_with_columns", "named_exprs")}      # the form does not call it required; the recipe check refuses the step without it


def column_params(schema: dict) -> set:
    """The optional parameters of an action's form that hold a column (read or written)."""
    return {p for p, v in schema["params"].items() if not v.get("required") and (v.get("widget") in ("column_selector", "column_or_literal", "mapping") or p in fx.WRITE_PARAMS)}


def one_table(table: pl.DataFrame, step: dict) -> Tuple[dict, Dict[str, pl.DataFrame]]:
    schema = minimal_schema({c: "String" for c in table.columns}, label="T", tier2={"t2": minimal_named_place("T2", "T", [NOTHING], "T2")},
                            tier3={"t3": minimal_named_place("T3", "t2", [step], "T3")})
    return minimal_recipe("r", schemas={"T": schema}, plots={"p": {**minimal_plot("t3", {}), "mapping": {}}}), {"T": table}


def test_the_cases_cover_every_registered_action_with_and_without_every_optional_parameter_that_holds_a_column():
    steps = [step for _, step in CASES.values()] + [case[0] for case in JOIN_CASES.values()]
    assert {x["action"] for x in steps} == set(SCHEMAS), "an action with no case: write one, without and with its optional parameters that hold a column"
    for action, schema in SCHEMAS.items():
        given = [set(x) - {"action"} for x in steps if x["action"] == action]
        for param in column_params(schema):
            assert any(param in g for g in given), f"{action}: no case gives {param}"
            assert (action, param) in ALWAYS_NEEDED or any(param not in g for g in given), f"{action}: no case leaves {param} out"
    for name, (_, step) in CASES.items():
        assert name.split(":")[0] == step["action"], name


@pytest.mark.parametrize("name", list(CASES))
def test_a_drop_above_the_step_is_judged_as_it_runs(name):
    table, step = CASES[name]
    recipe, tables = one_table(table, step)
    check(judge(recipe, tables, ["T1:T", "T2:t2"]), REFUSED_WITHOUT_HARM.get(name, {}))


def check(found: Dict[Tuple[str, str], Verdict], allowed: Dict[str, str]) -> None:
    """The rule of this file. `allowed`: column (or `ANY`) -> why a drop of it is refused although nothing but the column would differ."""
    wrong = [f"SILENT: {column!r} dropped at {place} is accepted with no note and no step named, and {v.harm}" for (place, column), v in found.items() if v.refusal is None and not v.notes and not v.formulas and v.harm]
    wrong += [f"MORE THAN THE NOTE SAYS: {column!r} dropped at {place} is accepted with the note {v.notes}, and {v.harm}" for (place, column), v in found.items()
              if v.refusal is None and v.notes and not v.formulas and (v.fails or v.rows or any(repr(c) not in " ".join(v.notes) for c in v.others))]
    harmless = {at: v for at, v in found.items() if v.refusal is not None and not v.harm}
    used = {at: (at[1] if at[1] in allowed else ANY if ANY in allowed and v.uncertain else None) for at, v in harmless.items()}
    wrong += [f"{column!r} dropped at {place} is refused and nothing but the column would differ (correct the rule, or name it in the table with its reason): {harmless[(place, column)].refusal}"
              for (place, column), by in used.items() if by is None]
    wrong += [f"an exception that is none any more: {column!r}" for column in allowed if column not in used.values()]
    assert not wrong, "\n".join(wrong)


# ---------------------------------------------------------------------------------------------------------------- two tables: the joins, and what reads the joined table

LEFT = pl.DataFrame({"id": ["s1", "s2", "s3"], "k": [1, 2, 4], "x": ["A1", "A2", "A3"], "g": ["g1", "g2", "g3"]})
RIGHT = pl.DataFrame({"id": ["s1", "s2", "s9"], "k": [1, 2, 3], "x": ["B1", "B2", "B3"], "h": ["h1", "h2", "h3"]})
INNER = {"right_ingredient": "B", "on": ["id"], "how": "inner", "maintain_order": "left_right"}
LEFTJ = {**INNER, "how": "left"}


def keep(column: str, value: Any = "nothing") -> dict:
    return s("modif_filter", column=column, op="ne", value=value, na="keep")


# name -> (the join, the steps that read the joined table, the column the plot draws)
JOIN_CASES: Dict[str, Tuple[dict, List[dict], Optional[str]]] = {
    "left": (s("polars_join", **LEFTJ), [NOTHING], None),
    "left: no id in the second table's name": (s("polars_join", **{**LEFTJ, "on": ["id", "k"]}), [NOTHING], "g"),
    "left: a step reads x": (s("polars_join", **LEFTJ), [keep("x")], None),
    "left: a step reads x_right": (s("polars_join", **LEFTJ), [keep("x_right")], None),
    "left: a formula reads x_right": (s("polars_join", **LEFTJ), [s("polars_with_columns", named_exprs={"z": "pl.col('x_right').str.len_chars()"})], None),
    "left: the plot draws x": (s("polars_join", **LEFTJ), [NOTHING], "x"),
    "left: the plot draws x_right": (s("polars_join", **LEFTJ), [NOTHING], "x_right"),
    "left: suffix": (s("polars_join", **LEFTJ, suffix="_B"), [keep("x_B")], None),
    "left: x is made anew after the join": (s("polars_join", **LEFTJ), [s("polars_with_columns", named_exprs={"x": "pl.col('g')"}), keep("x")], None),
    "left: x is made anew from itself after the join": (s("polars_join", **LEFTJ), [s("polars_with_columns", named_exprs={"x": "pl.col('x').str.to_lowercase()"}), keep("x")], None),
    "left: distinct rows after the join": (s("polars_join", **LEFTJ), [s("polars_unique", keep="first", maintain_order=True)], None),
    "inner: left_on, right_on": (s("polars_join", right_ingredient="B", how="inner", maintain_order="left_right", left_on=["k"], right_on=["k"]), [NOTHING], None),
    "left: the key of the second table is called like a column of the first": (s("polars_join", right_ingredient="B", how="left", maintain_order="left_right", left_on=["g"], right_on=["x"]), [NOTHING], None),
    "left: a key of the second table that the first has too, read later": (s("polars_join", right_ingredient="B", how="left", maintain_order="left_right", left_on=["g"], right_on=["x"]), [keep("x")], None),
    "semi": (s("polars_join", **{**INNER, "how": "semi"}), [NOTHING], None),
    "anti": (s("polars_join", **{**INNER, "how": "anti"}), [NOTHING], None),
    "full": (s("polars_join", **{**INNER, "how": "full"}), [NOTHING], None),
    "as-of: on": (s("polars_join_asof", right_ingredient="B", on="k", strategy="backward"), [NOTHING], None),
    "as-of: left_on, right_on, by": (s("polars_join_asof", right_ingredient="B", left_on="k", right_on="k", by=["id"], strategy="backward"), [NOTHING], None),
    "as-of: by_left, by_right": (s("polars_join_asof", right_ingredient="B", on="k", by_left=["id"], by_right=["id"], strategy="backward"), [keep("x_right")], None),
    "as-of: a step reads h": (s("polars_join_asof", right_ingredient="B", on="k", strategy="backward"), [keep("h")], None),
    "where": (s("modif_join_where", right_ingredient="B", predicates=["pl.col('k') >= pl.col('k_right')"]), [NOTHING], None),
    "where: a step reads x": (s("modif_join_where", right_ingredient="B", predicates=["pl.col('k') >= pl.col('k_right')"]), [keep("x")], None),
}
FORMULA_WRITES = "a formula writes this name anew; the app does not read what the formula makes it from, so for the app it is still the dropped column, and a later step names it (D-0353, D-0356)"
JOIN_REFUSED_WITHOUT_HARM: Dict[str, Dict[str, str]] = {
    "left: x is made anew after the join": {"x": FORMULA_WRITES},
    "left: distinct rows after the join": {c: BY_DATA for c in ("id", "k", "x", "g", "h", "k_right", "x_right")},
    "anti": {ANY: NOT_FOLLOWED}, "full": {ANY: NOT_FOLLOWED},
}


def two_tables(join: dict, then: List[dict], draws: Optional[str]) -> Tuple[dict, Dict[str, pl.DataFrame]]:
    tables = {"A": LEFT, "B": RIGHT}
    schemas = {name: minimal_schema({c: "String" for c in frame.columns}, label=name) for name, frame in tables.items()}
    joined = minimal_join(["A", "B"], [join], label="J", tier2={"t2": minimal_named_place("T2", "J", then, "T2")})
    return minimal_recipe("r", schemas=schemas, joins={"J": joined}, plots={"p": {**minimal_plot("t2", {}), "mapping": {"x": draws} if draws else {}}}), tables


@pytest.mark.parametrize("name", list(JOIN_CASES))
def test_a_drop_above_a_join_is_judged_as_it_runs(name):
    recipe, tables = two_tables(*JOIN_CASES[name])
    check(judge(recipe, tables, ["T1:A", "T1:B", "T1:J"], JOIN_CASES[name][0].get("suffix", "_right")), JOIN_REFUSED_WITHOUT_HARM.get(name, {}))


# ---------------------------------------------------------------------------------------------------------------- a formula: accepted, and the warning names the step (D-0356, D-0444, D-0927)

FORMULAS = [name for name, (_, step) in CASES.items() if fx.FORMULA_PARAMS.get(step["action"])]


@pytest.mark.parametrize("name", FORMULAS)
def test_a_drop_that_only_a_formula_may_read_is_accepted_and_the_warning_names_the_step(name):
    """Every column of the table that no argument names: accepted, whether the drop breaks the formula, changes its result or does nothing, and the step is in the warning. A step whose columns the app
    cannot follow (a window over time) stays refused (D-0460)."""
    table, step = CASES[name]
    for (_place, column), v in judge(*one_table(table, step), ["T1:T", "T2:t2"]).items():
        if column in fx.names_read(step) or v.uncertain:
            assert v.refusal, column
            continue
        assert v.refusal is None, f"{column!r}: {v.refusal}"
        assert len(v.formulas) == 1 and step["action"] in v.formulas[0] and v.formulas[0] in key_drop.drop_warning(v.formulas), (column, v.formulas)


def test_the_cases_of_a_formula_hold_a_drop_that_fails_one_that_changes_a_result_without_an_error_and_one_that_does_nothing():
    fails = judge(*one_table(*CASES["polars_with_columns"]), ["T1:T"])
    changes = judge(*one_table(*CASES["polars_with_columns: all but one"]), ["T1:T"])
    assert fails[("T1:T", "n")].fails and not fails[("T1:T", "a")].harm
    assert not changes[("T1:T", "n")].fails and changes[("T1:T", "n")].others == ("z",) and changes[("T1:T", "n")].formulas
