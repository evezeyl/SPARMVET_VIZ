"""The columns a step reads, for EVERY registered action, and the drop gate that follows them (D-0782 b, D-0927: a drop of a column that a later step names is refused).

The names a step reads come from one place, `utils.step_effects.NAMED_READS` (with `NO_NAMED_READS` and `FORMULA_PARAMS`), and the lineage walk reads them through `names_read`.
Two things are proved here:

1. the table is complete (headless, from the registry): every registered action is in `NAMED_READS` or `NO_NAMED_READS`; every parameter of an action's form that holds column names
   (the widget `column_selector`, the `column` of the filter) is in its entry; every parameter that holds a formula or a mapping of formulas is in `FORMULA_PARAMS`; every column parameter that
   may be left out is in `ALL_COLUMNS_WHEN_ABSENT`, or is named here as one whose absence reads nothing; and nothing in the tables names an action that is not registered. A new action, or a new
   column parameter, fails here until the rule knows it, or the action is listed as one that reads no column. What `join_keys.key_columns` and `READINGS` say of the same arguments is held equal.
2. drop and run agree (the engine builds the world, `uncertain_drop_world`): for each action that reads a column by name, a drop of that column before the step is refused by the gate; and
   for a fixed sample of (place, column) of the shipped recipes, a drop the gate accepts builds, or a later step that holds a formula is named in the warning (the app does not read inside a formula:
   D-0356, D-0444, D-0927).

The property test, every action with and without its optional parameters and every column, is `app/tests/test_drop_is_judged_as_it_runs.py`.

# @deps
# provides: —
# consumes: libs/utils/src/utils/step_effects.py, libs/utils/src/utils/key_drop.py (DropGate.formula_steps), libs/utils/src/utils/join_keys.py (key_columns), app/shared/catalogues.py, app/tests/uncertain_drop_world.py
# consumed_by: —
# doc: .claude/knowledge/decision_ledger.md (D-0782, D-0927), .claude/design/spaces/HOME.md
# @end_deps
"""
import pytest

from app.shared.catalogues import action_schemas
from app.tests.uncertain_drop_world import World, step_drop, tsv_frame
from utils import key_drop, step_effects as fx
from utils.audit_copy import AuditCopyError
from utils.join_keys import key_columns
from utils.table_keys import clear_data_analysis_recipe_cache

SCHEMAS = action_schemas()
COLUMN_WIDGETS = ("column_selector",)
FORMULA_WIDGETS = ("mapping",)


def test_every_registered_action_is_in_exactly_one_of_the_two_tables():
    both = set(fx.NAMED_READS) & set(fx.NO_NAMED_READS)
    assert not both, f"in both tables: {sorted(both)}"
    missing = sorted(set(SCHEMAS) - set(fx.NAMED_READS) - set(fx.NO_NAMED_READS))
    assert not missing, f"an action the rule of the drop does not know (add it to NAMED_READS, or to NO_NAMED_READS when it reads no column by name): {missing}"
    stale = sorted((set(fx.NAMED_READS) | set(fx.NO_NAMED_READS) | set(fx.FORMULA_PARAMS)) - set(SCHEMAS))
    assert not stale, f"named in step_effects but not registered: {stale}"


def test_no_table_of_step_effects_names_an_action_that_is_not_registered():
    """step_effects.py is the one place that spells action names as strings (allowed by test_action_names); a renamed or removed action must fail here, in every table."""
    for table in ("READINGS", "ALL_COLUMNS_WHEN_ABSENT", "NAMED_READS", "FORMULA_PARAMS"):
        stale = sorted(set(getattr(fx, table)) - set(SCHEMAS))
        assert not stale, f"{table} names actions that are not registered: {stale}"
    assert not sorted(set(fx.NO_NAMED_READS) - set(SCHEMAS))


def test_every_parameter_that_holds_column_names_is_read():
    for action, schema in SCHEMAS.items():
        holding = {p for p, v in schema["params"].items() if v.get("widget") in COLUMN_WIDGETS}
        if action == "modif_filter":
            holding.add("column")
        if action == "polars_rename":
            holding = {"mapping"}
        read = set(fx.NAMED_READS.get(action, ()))
        assert holding <= read, f"{action}: the parameters {sorted(holding - read)} hold column names and are not read"
        assert read <= set(schema["params"]), f"{action}: NAMED_READS names a parameter the form does not have: {sorted(read - set(schema['params']))}"
        assert bool(read) == (action in fx.NAMED_READS), action


def test_every_parameter_that_holds_a_formula_is_named_as_one():
    for action, schema in SCHEMAS.items():
        formulas = {p for p, v in schema["params"].items() if v.get("widget") in FORMULA_WIDGETS or p == "predicates"} - set(fx.NAMED_READS.get(action, ()))
        assert formulas <= set(fx.FORMULA_PARAMS.get(action, ())), f"{action}: {sorted(formulas - set(fx.FORMULA_PARAMS.get(action, ())))} hold formulas and are not in FORMULA_PARAMS"
    for action, params in fx.FORMULA_PARAMS.items():
        assert set(params) <= set(SCHEMAS[action]["params"]), action


ABSENT_READS_NOTHING = {        # (action, the parameter that may be left out): what its absence means; no column is read by it
    ("polars_join", "on"): "the keys are then left_on and right_on", ("polars_join", "left_on"): "the keys are then `on`", ("polars_join", "right_on"): "the keys are then `on`",
    ("polars_join_asof", "on"): "the key is then left_on and right_on", ("polars_join_asof", "left_on"): "the key is then `on`", ("polars_join_asof", "right_on"): "the key is then `on`",
    ("polars_join_asof", "by"): "no groups", ("polars_join_asof", "by_left"): "no groups", ("polars_join_asof", "by_right"): "no groups",
    ("polars_group_by_dynamic", "group_by"): "no groups", ("polars_rolling", "group_by"): "no groups",
    ("polars_unpivot", "index"): "no column is kept beside the stacked ones", ("step_top_n_other", "count_distinct"): "the rows are counted",
}


def test_every_column_parameter_that_may_be_left_out_says_what_its_absence_reads():
    optional = {(a, p) for a, schema in SCHEMAS.items() for p, v in schema["params"].items() if v.get("widget") in COLUMN_WIDGETS and not v.get("required")}
    reads_all = {(a, p) for a, params in fx.ALL_COLUMNS_WHEN_ABSENT.items() for p in params}
    assert not reads_all & set(ABSENT_READS_NOTHING)
    assert optional == reads_all | set(ABSENT_READS_NOTHING), "a step that reads every column when a parameter is left out changes its result without an error when one is dropped: say which it is"


def test_every_parameter_that_names_a_column_the_step_writes_is_known():
    named = {p for schema in SCHEMAS.values() for p in schema["params"] if p.endswith("_column")}
    assert named - set(fx.WRITE_PARAMS) == {"index_column"}, "a parameter called ..._column is written (WRITE_PARAMS) or read (index_column)"


def test_the_keys_of_a_join_are_the_same_for_the_rule_of_the_keys_and_for_the_rule_of_a_drop():
    for step_ in ({"action": "polars_join", "on": ["a", "b"]}, {"action": "polars_join", True: "a"}, {"action": "polars_join", "left_on": "a", "right_on": ["c"]},
                  {"action": "polars_join_asof", "on": "a", "by": ["b"]}, {"action": "polars_join_asof", "left_on": "a", "right_on": "c", "by_left": ["b"], "by_right": ["d"]}):
        left, right = key_columns(step_)
        assert set(fx.names_read(step_)) == set(left) | set(right), step_


def test_what_the_walk_reads_across_a_step_and_what_the_rule_of_a_drop_reads_are_the_same_arguments():
    no_column = {"right_ingredient", "how", "suffix"}                # of a join: a table, a kind, a text
    for action, params in fx.READINGS.items():
        assert set(params) - no_column == set(fx.NAMED_READS.get(action, ())) | set(fx.FORMULA_PARAMS.get(action, ())), action


def test_names_read_gives_the_names_and_no_pattern_and_the_old_names_of_a_rename():
    assert fx.names_read({"action": "modif_filter", "column": "x", "op": "eq", "value": 1}) == ("x",)
    assert fx.names_read({"action": "polars_select", "exprs": ["a", "pl.col('b')", "^c.*$", "*"]}) == ("a", "pl.col('b')"), "a select takes names only: every text that is no pattern is one"
    assert fx.names_read({"action": "polars_sort", "by": ["b b", "c.d", "e(f)"]}) == ("b b", "c.d", "e(f)")
    assert fx.names_read({"action": "polars_rename", "mapping": {"old": "new"}}) == ("old",)
    assert fx.names_read({"action": "polars_pivot", "on": ["v"], "index": ["i", "j"], "values": ["w"]}) == ("v", "i", "j", "w")
    assert fx.names_read({"action": "polars_with_columns", "named_exprs": {"z": "pl.col('a')"}}) == ()
    assert fx.names_read({"action": "polars_head", "n": 3}) == () and fx.names_read({"action": "nothing"}) == () and fx.names_read(None) == ()


# ---------------------------------------------------------------------------------------------------------------- the engine agrees

PRELUDE = [
    {"action": "polars_with_columns", "named_exprs": {"f": "pl.col('n').cast(pl.Float64)"}},
    {"action": "polars_with_columns", "named_exprs": {"l": "pl.col('a').str.split(',')"}},
    {"action": "polars_with_columns", "named_exprs": {"n2": "pl.col('n') + 1"}},
]
TABLE = tsv_frame(sample_id=["s1", "s2", "s3", "s4"], a=["x,1", "y,2", "z,3", "x,4"], b=["p", "q", "r", "s"], n=[1, 2, 3, 4])


def step(action, **params):
    return {"action": action, **params}


CASES = {   # action: (the column the step names, the step)
    "modif_filter": ("n", step("modif_filter", column="n", op="ge", value=1, na="remove")),
    "polars_sort": ("n", step("polars_sort", by=["n"], maintain_order=True)),
    "polars_unique": ("a", step("polars_unique", subset=["a"], keep="first", maintain_order=True)),
    "polars_drop_nulls": ("a", step("polars_drop_nulls", subset=["a"])),
    "polars_drop_nans": ("f", step("polars_drop_nans", subset=["f"])),
    "polars_fill_null": ("a", step("polars_fill_null", columns=["a"], value="zz")),
    "polars_fill_nan": ("f", step("polars_fill_nan", columns=["f"], value=0.0)),
    "polars_cast": ("n", step("polars_cast", columns=["n"], dtype="String")),
    "polars_rank": ("n", step("polars_rank", columns=["n"], method="min")),
    "polars_shift": ("n", step("polars_shift", columns=["n"], n=1)),
    "polars_round": ("f", step("polars_round", columns=["f"], decimals=1)),
    "polars_cum_sum": ("n", step("polars_cum_sum", columns=["n"])),
    "polars_cum_count": ("n", step("polars_cum_count", columns=["n"])),
    "polars_interpolate": ("f", step("polars_interpolate", columns=["f"])),
    "polars_str_replace_all": ("a", step("polars_str_replace_all", columns=["a"], pattern="x", value="y")),
    "polars_str_strip_chars": ("a", step("polars_str_strip_chars", columns=["a"])),
    "polars_str_extract": ("a", step("polars_str_extract", columns=["a"], pattern="(\\d)", group_index=1)),
    "polars_str_split": ("a", step("polars_str_split", columns=["a"], by=",")),
    "polars_str_splitn": ("a", step("polars_str_splitn", columns=["a"], by=",", n=2, target_column="parts")),
    "polars_group_by": ("a", step("polars_group_by", by=["a"], named_aggs={"k": "pl.len()"}, maintain_order=True)),
    "polars_select": ("a", step("polars_select", exprs=["sample_id", "a"])),
    "polars_rename": ("a", step("polars_rename", mapping={"a": "a_new"})),
    "polars_unpivot": ("n", step("polars_unpivot", on=["n"], index=["sample_id"], variable_name="variable", value_name="value")),
    "polars_top_k": ("n", step("polars_top_k", k=2, by=["n"])),
    "polars_bottom_k": ("n", step("polars_bottom_k", k=2, by=["n"])),
    "polars_coalesce": ("a", step("polars_coalesce", exprs=["a", "b"], target_column="ab")),
    "polars_sum_horizontal": ("n", step("polars_sum_horizontal", exprs=["n", "n2"], target_column="tot")),
    "polars_max_horizontal": ("n", step("polars_max_horizontal", exprs=["n", "n2"], target_column="tot")),
    "polars_min_horizontal": ("n", step("polars_min_horizontal", exprs=["n", "n2"], target_column="tot")),
    "polars_mean_horizontal": ("n", step("polars_mean_horizontal", exprs=["n", "n2"], target_column="tot")),
    "polars_explode": ("l", step("polars_explode", columns=["l"])),
    "polars_list_join": ("l", step("polars_list_join", columns=["l"], separator=";")),
    "polars_list_slice": ("l", step("polars_list_slice", columns=["l"], offset=0, length=1)),
    "step_top_n_other": ("a", step("step_top_n_other", column="a", n=2, other_label="Other", new_column="a_top")),
    "polars_drop": ("n", step("polars_drop", columns=["n"])),
    "step_complete": ("a", step("step_complete", columns=["sample_id", "a"])),
}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def case_world(tmp_path, later):
    plot = {"target_dataset": "T", "mapping": {"x": "sample_id"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    return World(tmp_path, {"T": TABLE}, {"T": {"tier1": list(PRELUDE), "tier2": [later]}}, {}, {"P": plot})


def test_the_sample_covers_the_actions_that_read_a_column_and_can_be_built_here():
    not_sampled = sorted(set(fx.NAMED_READS) - set(CASES))
    assert not_sampled == sorted(["polars_all_horizontal", "polars_any_horizontal", "polars_dt_truncate", "polars_group_by_dynamic", "polars_join", "polars_join_asof", "polars_pivot",
                                  "polars_rolling", "polars_unnest"]), "an action that reads a column and has no case here must be named (needs a boolean, a date, a struct, a second table or a window)"


@pytest.mark.parametrize("action", sorted(CASES))
def test_a_drop_of_the_column_a_later_step_names_is_refused_and_the_engine_agrees(tmp_path, action):
    column, later = CASES[action]
    w = case_world(tmp_path, later)
    assert fx.names_read(later) and column in fx.names_read(later), "the case names the column it drops"
    assert w.original_built().error is None, f"the case itself must build: {w.original_built().error}"
    with pytest.raises(AuditCopyError) as refused:
        w.copy_with("T1:T", step_drop(column))
    said = str(refused.value)   # a step the walk reads gives the sentence of the rule; a step it cannot follow across (unpivot) is refused as one the app cannot YET follow
    assert "A column that a later step or a plot reads cannot be dropped through the audit" in said or said.startswith(f"The app cannot YET follow the column {column!r}"), said
    built = w.drop_built("T1:T", column)
    assert built.error, f"if the drop were written the engine would fail ({action}); it built instead: the case is not a proof"


@pytest.mark.parametrize("action", sorted(CASES))
def test_a_drop_of_a_column_the_step_does_not_name_is_accepted_and_builds(tmp_path, action):
    _, later = CASES[action]
    w = case_world(tmp_path, later)
    other = "b" if "b" not in fx.names_read(later) else "sample_id"
    if other == "sample_id":
        pytest.skip("the step names b")
    try:
        w.copy_with("T1:T", step_drop(other))
    except AuditCopyError as refused:
        assert str(refused).startswith(f"The app cannot YET follow the column {other!r}"), f"{action}: a refusal of a column the step does not name must be the one of a step the walk cannot follow: {refused}"
        return
    assert w.drop_built("T1:T", other).error is None, f"the gate accepts a drop of {other} before {action} and the engine fails"


# ---------------------------------------------------------------------------------------------------------------- the shipped recipes: what the gate accepts, builds

@pytest.mark.parametrize("recipe_id, stride", [("1_test_data_ST22_dummy", 6), ("cgmlst_hamming", 3)])
def test_a_drop_the_gate_accepts_builds_on_the_shipped_recipes_or_the_warning_names_a_step_with_a_formula(tmp_path, recipe_id, stride):
    """A fixed sample (every `stride`-th place and column in sorted order, and every second place of a column that some step names, at most 12) of the shipped recipe: each drop that `add_step` accepts is written as a step of the author and built by the
    engine. It builds, or the gate named a later step that holds a formula (`DropGate.formula_steps`), never otherwise."""
    from app.tests.test_uncertain_drop_engine import shipped
    from app.tests.uncertain_drop_world import author_version, build_all, with_author_step
    from utils.audit_copy import add_step, start_audit
    orch, loaded, graph, plans = shipped(recipe_id)
    candidates = sorted((nid, c) for nid in graph.nodes() if graph.node(nid).kind in ("T1", "T2", "T3") for c in (graph.columns_of(nid) or ()))
    read_by_a_step = {n for nid in graph.nodes() for one in graph.node(nid).steps for n in fx.names_read(one)}
    targeted = [pc for pc in candidates if pc[1] in read_by_a_step][::2][:12]    # the places where a column a step names can be dropped: the case that the rule exists for
    sample = sorted(set(candidates[::stride]) | set(targeted))
    assert len(sample) >= 5, "the sample must hold places"
    accepted, gate = 0, key_drop.DropGate(loaded.raw, plans)
    for index, (place, column) in enumerate(sample):
        audit = start_audit(loaded.raw, "1a2b3c4d")
        try:
            add_step(audit, place, step_drop(column), "because", plans=plans)
        except AuditCopyError:
            continue
        accepted += 1
        built = build_all(orch, recipe_id, author_version(loaded, with_author_step(loaded.raw, place, step_drop(column))), tmp_path / f"b{index}")
        assert built.error is None or gate.formula_steps(place, [column]), f"{place} {column}: the gate accepts the drop, names no step with a formula, and the engine fails: {built.error}"
    assert accepted >= 3, "the sample must hold accepted drops, or it proves nothing"


def test_every_registered_action_says_what_it_does_to_the_column_names():
    """The "used in" list follows a column through the steps (utils.step_effects.flow_of): every action is in exactly one of the three groups, so a new action cannot lose a column silently."""
    groups = (fx.NAMES_KEPT, fx.JOINING, fx.RESHAPING)
    listed = [action for group in groups for action in group]
    assert len(listed) == len(set(listed)), "an action is in two groups"
    assert not sorted(set(SCHEMAS) - set(listed)), "add the action to NAMES_KEPT, JOINING or RESHAPING"
    assert not sorted(set(listed) - set(SCHEMAS)), "named but not registered"
