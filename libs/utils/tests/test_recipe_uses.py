"""The "used in" list of a column (utils.recipe_uses): formulas, renames, joins, what cannot be followed, and an independent count over every shipped recipe and Gallery example.

# @deps
# provides: —
# consumes: libs/utils/src/utils/recipe_uses.py, libs/utils/src/utils/recipe_loader.py
# consumed_by: —
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import copy
import glob
import re
from pathlib import Path

import lineage_fixtures as F
import pytest

from utils import recipe_tiers
from utils.recipe_loader import load_recipe
from utils.recipe_uses import ALL, FIGURE, FORMULA, KEY, NAME, MADE, RecipeUses, WRITTEN, formula_refs

ROOT = Path(__file__).resolve().parents[3]

# the whole-table summaries come from the action registry in the app (tested there); here two of them stand for the kind
WHOLE = ("polars_sum", "polars_max")


def _uses(raw):
    return RecipeUses(raw, WHOLE)


def _recipe(t1, *, other=None, joins=None, plots=None):
    fields = lambda *names: {n: {"type": "String"} for n in names}
    data = {"main": {"input_fields": fields("sample", "gene", "identity"), "tier1": {"steps": t1}}}
    if other:
        data["ref"] = {"input_fields": fields("name", "gene", "kind"), "tier1": {"steps": other}}
    raw = {"data_schemas": data}
    if joins:
        raw["joins"] = joins
    if plots:
        raw["analysis_groups"] = {"g": {"ui_label": "G", "plots": plots}}
    return raw


def _at(uses, node, name):
    return uses.column(node, name)


def test_a_column_read_inside_a_formula_is_listed_and_marked():
    raw = _recipe([{"action": "polars_with_columns", "named_exprs": {"ok": "pl.col('identity') >= 90"}}])
    found = _at(_uses(raw), "DS:main", "identity")
    assert [(u.node, u.step, u.how, u.makes) for u in found.uses] == [("T1:main", 1, FORMULA, ("ok",))]
    assert not found.cannot_follow


def test_formula_refs_tells_values_from_columns():
    certain, _, everything, _ = formula_refs("pl.when(pl.col('gene') == 'identity').then(pl.col.sample).otherwise(pl.lit('kind'))")
    assert certain == {"gene", "sample"} and not everything
    assert formula_refs("pl.all().first()")[2]


def test_a_column_is_followed_through_a_rename_into_a_figure():
    raw = _recipe([{"action": "polars_rename", "mapping": {"gene": "locus"}}],
                  plots={"p": {"ui_label": "P", "from": "main", "mapping": {"x": "locus"}, "layers": [{"name": "plotnine_geom_bar"}]}})
    found = _at(_uses(raw), "DS:main", "gene")
    assert [(u.node, u.how, u.name) for u in found.uses] == [("T1:main", NAME, "gene"), ("P:p", FIGURE, "locus")]


def test_a_same_named_column_of_another_table_is_another_column_until_a_join_key_ties_them():
    other = [{"action": "polars_sort", "by": ["gene"]}]
    mine = [{"action": "polars_sort", "by": ["sample"]}]
    assert not _at(_uses(_recipe(mine, other=other)), "DS:main", "gene").uses
    joins = {"j": {"from": ["main", "ref"], "tier1": {"steps": [
        {"action": "polars_join", "right_ingredient": "ref", "left_on": ["gene"], "right_on": ["name"], "how": "left"}]}}}
    found = _at(_uses(_recipe([], other=[{"action": "polars_sort", "by": ["name"]}], joins=joins)), "DS:main", "gene")
    assert {(u.node, u.how, u.name) for u in found.uses} == {("T1:ref", NAME, "name"), ("T1:j", KEY, "gene"), ("T1:j", KEY, "name")}


def test_a_step_that_reads_and_writes_a_column_is_one_line_and_an_overwrite_is_listed():
    raw = _recipe([{"action": "polars_with_columns", "named_exprs": {"gene": "pl.col('gene').str.strip_chars()"}},
                   {"action": "polars_with_columns", "named_exprs": {"identity": "pl.lit('x')"}}])
    uses = _uses(raw)
    assert [(u.step, u.how) for u in _at(uses, "DS:main", "gene").uses] == [(1, FORMULA)]
    assert [(u.step, u.how) for u in _at(uses, "DS:main", "identity").uses] == [(2, WRITTEN)]


def test_a_step_that_takes_every_column_lists_every_column():
    raw = _recipe([{"action": "polars_unique", "keep": "first", "maintain_order": True}])
    assert [u.how for u in _at(_uses(raw), "DS:main", "gene").uses] == [ALL]


def test_what_cannot_be_followed_is_said():
    raw = _recipe([{"action": "polars_pivot", "on": "gene", "values": "identity", "index": ["sample"], "aggregate_function": "first"}])
    found = _at(_uses(raw), "DS:main", "sample")
    assert found.cannot_follow and "pivot" in found.cannot_follow[0]


def test_a_recipe_that_cannot_be_read_as_places_lists_nothing_and_says_so():
    uses = _uses({"data_schemas": {"a": {"tier2": {"x": {"from": "nowhere", "steps": []}}}}})
    assert uses.problem and uses.column("DS:a", "x").cannot_follow == (uses.problem,)


# ------------------------------------------------------------------ the independent count
def _files():
    found = []
    for pattern in ("testing/recipes/*.yaml", "testing/recipes/retest/*.yaml", "assets/gallery_data/*/data_analysis_recipe.yaml"):
        found += [f for f in glob.glob(str(ROOT / pattern)) if not f.endswith(".data.yaml")]
    return sorted(found)


# Keys and values that are not a column READ: arguments that are values or new names. (The old name of a rename is read; the new one is not.)
_NOT_A_READ = {"action", "comment", "right_ingredient", "how", "op", "na", "dtype", "keep", "maintain_order", "suffix", "new_column", "target_column", "other_label", "name", "strategy",
               "variable_name", "value_name", "value"}


def _strings(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            if path.endswith(".mapping"):
                yield str(key)
            elif key not in _NOT_A_READ:
                yield from _strings(item, f"{path}.{key}")
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, path)
    elif isinstance(value, str):
        yield value


def _names_in(step, names):
    """By text alone: an argument that is a column name, and every quoted text inside a formula that is one."""
    found = set()
    for text in _strings(step):
        if text in names:
            found.add(text)
        elif "pl." in text:
            found |= {m.group(2) for m in re.finditer(r"""(['"])((?:(?!\1).)*)\1""", text) if m.group(2) in names}
    return found


def test_there_are_recipes_to_count():
    assert len(_files()) > 30


@pytest.mark.parametrize("path", _files(), ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_every_use_counted_by_text_is_in_the_list(path):
    """Slow and independent: walk the text of every step for column names, and every one must be listed at that place and step (or the list says what it cannot follow)."""
    raw, _ = load_recipe(path, include_root=ROOT)
    if raw is None or not raw.get("data_schemas"):
        pytest.skip("not a recipe")
    uses = _uses(raw)
    assert not uses.problem, uses.problem
    names = {str(n) for body in recipe_tiers.schema_bodies(raw).values() for n in (body.get("input_fields") or {})}
    names |= {c for node in uses.graph.nodes() for c in uses.columns_at(node)}
    listed, unsure = set(), set()
    for name in names:
        for node in uses.graph.nodes():
            found = uses.column(node, name)
            listed |= {(u.node, u.step, u.name) for u in found.uses}
            if found.cannot_follow and not found.by_name:
                unsure.add(name)
    missing = []
    for node_id in uses.graph.nodes():
        node = uses.graph.node(node_id)
        for number, step in enumerate(node.steps, start=1):
            for name in _names_in(step, names):
                if (node_id, number, name) not in listed and name not in unsure:
                    missing.append((node_id, number, step.get("action"), name))
    assert not missing, missing


@pytest.mark.parametrize("formula", ["pl.col(pl.Float64).round(1)", "pl.col(pl.String, pl.Boolean)", "pl.first()", "pl.last()", "pl.nth(2)", "pl.col(dtype)"])
def test_a_formula_that_takes_columns_without_naming_them_lists_every_column(formula):
    assert formula_refs(formula)[2] is True


@pytest.mark.parametrize("formula", ["pl.col('gene')", "pl.first('gene')", "pl.col(['gene', 'sample'])", "pl.col(name='gene')", "pl.lit(3)"])
def test_a_formula_that_names_its_columns_does_not_take_every_column(formula):
    assert formula_refs(formula)[2] is False


def test_a_summary_of_the_whole_table_takes_every_column():
    for action in WHOLE:
        uses = _uses(_recipe([{"action": action}]))
        for name in ("gene", "sample"):
            assert [(u.how, u.action) for u in _at(uses, "DS:main", name).uses] == [(ALL, action)], (action, name)


def test_the_step_that_makes_a_column_is_said_apart_and_not_counted_as_a_use():
    uses = _uses(_recipe([{"action": "polars_with_columns", "named_exprs": {"made": "pl.col('gene')"}}, {"action": "polars_sort", "by": ["made"]}]))
    found = _at(uses, "DS:main", "made")
    assert [(u.how, u.step) for u in found.made] == [(MADE, 1)]
    assert [u.step for u in found.uses] == [2]


def test_an_action_that_is_not_one_name_gives_no_crash_and_is_said():
    uses = _uses(_recipe([{"action": ["polars_sort"], "by": ["gene"]}]))
    assert any("no action name" in note for note in _at(uses, "DS:main", "gene").cannot_follow)


def test_a_join_step_knows_the_columns_of_the_table_of_data_it_brings_in():
    raw = F.recipe({"A": F.schema(["id", "a"]), "B": F.schema(["id"])}, {"J": F.join(["A", "B"], [F.join_step("B")])})
    known = RecipeUses(raw, ()).step_facts("T1:J")[0]
    assert known.joined is not None and known.joined.names == ("id",) and known.joined.complete


def test_after_an_unpivot_the_list_says_where_the_values_of_a_column_went():
    fields = {n: {"original_name": n, "type": "Int64"} for n in ("id", "a", "b")}
    steps = [{"action": "polars_unpivot", "on": ["a"], "index": ["id"]}, {"action": "polars_reverse"}]
    uses = RecipeUses({"data_schemas": {"A": {"input_fields": fields, "tier1": {"steps": steps}}}}, ())
    note = "At step 1 of A its values go into the column value: see the uses of value."
    assert note in uses.column("DS:A", "a").cannot_follow
    for other in ("id", "b"):                                                                          # kept, and left out: neither is stacked
        assert note not in uses.column("DS:A", other).cannot_follow


@pytest.mark.parametrize("step", [
    {"action": "polars_remove", "predicates": ["pl.all_horizontal(pl.all().is_null())"]},
    {"action": "polars_with_columns", "named_exprs": {"x": "pl.sum_horizontal(pl.all())"}},
    {"action": "polars_sum"},
    {"action": "polars_with_columns", "named_exprs": {"x": "pl.all() * 2"}},
])
def test_a_step_that_takes_every_column_is_one_record_whatever_the_number_of_columns(step):
    def held(columns):
        raw = {"data_schemas": {"t": {"input_fields": {f"c{i}": {"type": "Float64"} for i in range(columns)}, "tier1": {"steps": [dict(step)] * 3}}}}
        uses = RecipeUses(raw, WHOLE)
        found = uses.column("T1:t", "c1")
        assert [(u.step, u.how) for u in found.uses] == [(1, ALL), (2, ALL), (3, ALL)] or found.cannot_follow
        return len(uses._uses), len(uses._whole), len(uses._notes), len(uses._whole_notes)

    assert held(5) == held(200)


def test_a_step_that_names_a_column_and_takes_every_column_stays_one_line():
    raw = _recipe([{"action": "polars_with_columns", "named_exprs": {"a": "pl.col('gene')", "b": "pl.concat_str(pl.all())"}}])
    found = _at(_uses(raw), "DS:main", "gene").uses
    assert [(u.how, u.makes) for u in found] == [(FORMULA, ("a", "b"))]


# A recipe as written may hold a value of the wrong kind anywhere; the recipe check says so in words, so the walk must end.
WRONG = [True, 7, "x", None, [[1]], [{"a": 1}], {"a": [1]}, [True]]

_UNPIVOT = {"action": "polars_unpivot", "index": "sample", "on": ["gene"]}
_PIVOT = {"action": "polars_pivot", "on": "gene", "index": "sample", "values": "identity"}
_ASOF = {"action": "polars_join_asof", "right_ingredient": "ref", "left_on": "sample", "right_on": "name", "by": "gene"}
_FIGURE = {"from": "main", "mapping": {"x": "gene"}, "facet_by": "gene", "filters": [{"column": "gene"}], "labels": {"gene": "Gene"},
           "layers": [{"name": "plotnine_facet_wrap", "params": {"facets": "gene", "mapping": {"y": "identity"}}}]}


@pytest.mark.parametrize("value", WRONG, ids=repr)
@pytest.mark.parametrize("key", ["index", "on", "variable_name", "value_name"])
def test_a_wrong_kind_in_an_unpivot_or_a_pivot_does_not_stop_the_walk(key, value):
    for step in (_UNPIVOT, _PIVOT):
        uses = _uses(_recipe([dict(step, **{key: value})]))
        uses.column("T1:main", "gene")


def _asof_join(step):
    joins = {"j": {"from": ["main", "ref"], "tier1": {"steps": [step]}}}
    return _recipe([], other=[{"action": "polars_head", "n": 5}], joins=joins)


@pytest.mark.parametrize("value", WRONG, ids=repr)
@pytest.mark.parametrize("key", ["by", "how", "suffix", "coalesce", "left_on", "right_on", "right_ingredient", "predicates"])
def test_a_wrong_kind_in_a_join_step_does_not_stop_the_walk(key, value):
    _uses(_asof_join(dict(_ASOF, **{key: value}))).column("T1:j", "gene")


def test_the_join_of_the_wrong_kind_tests_is_walked_when_it_is_sound():
    """Without this, the tests above could pass because the join is never walked."""
    assert "T1:j" in [u.node for u in _uses(_asof_join(_ASOF)).column("T1:main", "sample").uses]


@pytest.mark.parametrize("value", WRONG, ids=repr)
@pytest.mark.parametrize("path", [("mapping",), ("facet_by",), ("filters",), ("labels",), ("layers",), ("layers", 0, "name"), ("layers", 0, "params"),
                                  ("layers", 0, "params", "mapping"), ("layers", 0, "params", "facets")], ids=str)
def test_a_wrong_kind_in_a_figure_does_not_stop_the_walk(path, value):
    plot = copy.deepcopy(_FIGURE)
    node = plot
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    _uses(_recipe([], plots={"p": plot})).column("T1:main", "gene")


def test_the_figure_of_the_wrong_kind_tests_is_read_when_it_is_sound():
    """Without this, the tests above could pass because the figure is never walked."""
    assert [u.node for u in _uses(_recipe([], plots={"p": _FIGURE})).column("T1:main", "identity").uses] == ["P:p"]


@pytest.mark.parametrize("value", WRONG, ids=repr)
def test_a_suffix_of_the_wrong_kind_does_not_stop_a_join_of_two_tables_that_share_a_column_name(value):
    step = {"action": "polars_join", "right_ingredient": "ref", "left_on": "sample", "right_on": "name", "suffix": value}
    _uses(_asof_join(step)).column("T1:j", "gene")
