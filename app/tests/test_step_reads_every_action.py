"""The columns a step reads, for EVERY registered action, and the drop gate that follows them (D-0782 b, D-0927: a drop of a column that a later step names is refused).

The names a step reads come from one place, `utils.step_effects.NAMED_READS` (with `NO_NAMED_READS` and `FORMULA_PARAMS`), and the lineage walk reads them through `names_read`.
Two things are proved here:

1. the table is complete (headless, from the registry): every registered action is in `NAMED_READS` or `NO_NAMED_READS`; every parameter of an action's form that holds column names
   (the widget `column_selector`, the `column` of the filter) is in its entry; every parameter that holds a formula or a mapping of formulas is in `FORMULA_PARAMS`; and nothing in the
   tables names an action that is not registered. A new action, or a new column parameter, fails here until the rule knows it, or the action is listed as one that reads no column.
2. drop and run agree (the engine builds the world, `uncertain_drop_world`): for each action that reads a column by name, a drop of that column before the step is refused by the gate; and
   for a fixed sample of (place, column) of the shipped recipes, a drop the gate accepts builds, and a drop the gate refuses is told with a reason (the run is the net for a formula,
   the one limit that is named: `FORMULA_PARAMS`).
"""
import pytest

from app.shared.catalogues import action_schemas
from app.tests.uncertain_drop_world import World, step_drop, tsv_frame
from utils import step_effects as fx
from utils.audit_copy import AuditCopyError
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


def test_names_read_gives_plain_names_only_and_the_old_names_of_a_rename():
    assert fx.names_read({"action": "modif_filter", "column": "x", "op": "eq", "value": 1}) == ("x",)
    assert fx.names_read({"action": "polars_select", "exprs": ["a", "pl.col('b')", "^c.*$", "*"]}) == ("a",)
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

def formula_texts(raw) -> str:
    """Every text in the arguments that hold formulas (`FORMULA_PARAMS`) of every step of the recipe: the one place where a column may be named and the gate does not read it (D-0356)."""
    from utils.recipe_graph import build_graph
    graph = build_graph(raw)
    found = []
    for nid in graph.nodes():
        for one in graph.node(nid).steps:
            if isinstance(one, dict):
                for param in fx.FORMULA_PARAMS.get(one.get("action"), ()):
                    found.append(repr(one.get(param)))
    return "\n".join(found)


@pytest.mark.parametrize("recipe_id, stride", [("1_test_data_ST22_dummy", 6), ("cgmlst_hamming", 3)])
def test_a_drop_the_gate_accepts_builds_on_the_shipped_recipes_unless_a_formula_reads_the_column(tmp_path, recipe_id, stride):
    """A fixed sample (every `stride`-th place and column in sorted order, and every second place of a column that some step names, at most 12) of the shipped recipe: each drop that `add_step` accepts is written as a step of the author and built by the
    engine. It builds, or the column is named inside a formula of a step (the one limit, `FORMULA_PARAMS`), never otherwise."""
    from app.tests.test_uncertain_drop_engine import shipped
    from app.tests.uncertain_drop_world import author_version, build_all, with_author_step
    from utils.audit_copy import add_step, start_audit
    orch, loaded, graph, plans = shipped(recipe_id)
    candidates = sorted((nid, c) for nid in graph.nodes() if graph.node(nid).kind in ("T1", "T2", "T3") for c in (graph.columns_of(nid) or ()))
    read_by_a_step = {n for nid in graph.nodes() for one in graph.node(nid).steps for n in fx.names_read(one)}
    targeted = [pc for pc in candidates if pc[1] in read_by_a_step][::2][:12]    # the places where a column a step names can be dropped: the case that the rule exists for
    sample = sorted(set(candidates[::stride]) | set(targeted))
    assert len(sample) >= 5, "the sample must hold places"
    formulas = formula_texts(loaded.raw)
    accepted = 0
    for index, (place, column) in enumerate(sample):
        audit = start_audit(loaded.raw, "1a2b3c4d")
        try:
            add_step(audit, place, step_drop(column), "because", plans=plans)
        except AuditCopyError:
            continue
        accepted += 1
        built = build_all(orch, recipe_id, author_version(loaded, with_author_step(loaded.raw, place, step_drop(column))), tmp_path / f"b{index}")
        assert built.error is None or column in formulas, f"{place} {column}: the gate accepts the drop, the engine fails, and no formula names the column: {built.error}"
    assert accepted >= 3, "the sample must hold accepted drops, or it proves nothing"
