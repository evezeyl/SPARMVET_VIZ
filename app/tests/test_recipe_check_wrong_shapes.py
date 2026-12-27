"""The recipe checker reports a value of the wrong SHAPE with a code; it never raises (D-0029, D-0102).

A recipe whose value has the wrong shape (a list where a text is expected, a mapping where a list is expected) is read by the checker as a problem
with the code of the element it sits in. Before this file the checker raised a Python error on some of them (TypeError: unhashable type), and the
gate of the app turned that into one line that said nothing about the recipe. Each test below breaks one place and asserts the code AND that the
check ends; the last test runs a seeded fuzz of shape corruptions of a shipped recipe.

Mutation index (each seen failing): W1 the guard of the ids in `from:` of a join is removed; W2 the guard of `join_steps` (right_ingredient); W3 the guard of
`plot_content` (the `from:` and the theme); W4 the guard of `sum_advices`; W5 the guard of `steps` (action in tier 2); W6 the guard of `check_engine_of`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_check_wrong_shapes.py -q
"""
import copy
import random

import pytest

from app.shared.gate import graph_of as _graph_of
from app.shared.catalogues import checker_catalogs
from utils.recipe_check import check_recipe
from utils.recipe_loader import load_recipe

ROOT = "testing/recipes/"
SHAPES = [[], {}, 7, None, True, [[1]], [{"a": 1}], {"a": [1]}, [None], ["x"]]


@pytest.fixture(scope="module")
def catalogs():
    return checker_catalogs()


@pytest.fixture(scope="module")
def raw():
    return load_recipe(ROOT + "1_test_data_ST22_dummy.yaml")[0]


def check(raw, catalogs, graph=False, profile="build"):
    return check_recipe(raw, profile, catalogs=catalogs, graph=_graph_of(raw) if graph else None)


def broken(raw, path, value):
    """A copy of the recipe with `value` written at `path` (a tuple of keys and positions)."""
    out = copy.deepcopy(raw)
    node = out
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return out


JOIN = ("joins", "ResFinder_with_metadata")
JOIN_STEP = JOIN + ("tier1", "steps", 0)       # the first polars_join step (the metadata)
PLOT = ("analysis_groups", "Group_1", "plots")


def first_plot_path(raw):
    group = next(iter(raw["analysis_groups"]))
    plot = next(iter(raw["analysis_groups"][group]["plots"]))
    return ("analysis_groups", group, "plots", plot)


@pytest.mark.parametrize("shape", [[], {"a": 1}, [[1]], 7])
def test_a_table_of_the_from_of_a_join_that_is_not_text_is_J04(raw, catalogs, shape):
    """MUTATION W1."""
    result = check(broken(raw, JOIN + ("from", 0), shape), catalogs)
    assert "J04" in result.codes()
    assert not result.ok


@pytest.mark.parametrize("shape", [[], {"a": 1}, [[1]], 7])
def test_a_join_step_whose_right_ingredient_is_not_text_is_J05_with_and_without_the_graph(raw, catalogs, shape):
    """MUTATION W2: the key checks compare tables by id and raised on a list."""
    for graph in (False, True):
        result = check(broken(raw, JOIN_STEP + ("right_ingredient",), shape), catalogs, graph)
        assert "J05" in result.codes() and not result.ok


def test_an_earlier_join_step_with_a_wrong_right_ingredient_does_not_stop_the_check_of_the_next(raw, catalogs):
    """The left table of a later join is made of the tables joined before: with one that has no text id, the checks that need it are silent and J05 speaks."""
    mutated = copy.deepcopy(raw)
    steps = mutated["joins"]["ResFinder_with_metadata"]["tier1"]["steps"]
    first = next(i for i, s in enumerate(steps) if isinstance(s, dict) and "right_ingredient" in s)
    steps.insert(first, {**steps[first], "right_ingredient": ["x"]})   # a join step with a wrong id, then the real one
    result = check(mutated, catalogs, True)
    assert "J05" in result.codes() and not result.ok


def test_a_step_whose_action_is_not_text_is_ST01_also_without_catalogs_and_in_tier_2(raw, catalogs):
    """MUTATION W5."""
    schema = ("data_schemas", "ResFinder", "tier1", "steps", 0, "action")
    for catalog in (catalogs, None):
        result = check_recipe(broken(raw, schema, ["polars_filter"]), "build", catalogs=catalog)
        assert "ST01" in result.codes() and not result.ok
    mutated = copy.deepcopy(raw)
    first_named_t2 = next(iter(mutated["joins"]["ResFinder_with_metadata"]["tier2"].values()))
    first_named_t2["steps"] = [{"action": {"a": 1}}]
    assert "ST01" in check(mutated, catalogs).codes()
    result = check(broken(raw, JOIN_STEP + ("action",), ["polars_join"]), catalogs, True)
    assert "ST01" in result.codes()


def test_a_join_step_whose_how_is_not_text_ends_with_a_result_and_is_refused(raw, catalogs):
    """The self-join advice (J12) reads `how` as a dictionary key; the step is refused by the parameter check."""
    for graph in (False, True):
        result = check(broken(raw, JOIN_STEP + ("how",), ["inner"]), catalogs, graph)
        assert not result.ok


def test_a_plot_from_that_is_not_text_is_F03(raw, catalogs):
    """MUTATION W3. (PS02, the old `target_dataset`, is retired: a plot reads its `from:`, D-1425.)"""
    for shape in ([], ["ResFinder_with_metadata"], {"a": 1}, 7):
        result = check(broken(raw, first_plot_path(raw) + ("from",), shape), catalogs)
        assert "F03" in result.codes() and not result.ok


def test_a_theme_that_is_not_text_is_PS05(raw, catalogs):
    """MUTATION W3."""
    for shape in ([], ["theme_light"], {"a": 1}, 7):
        result = check(broken(raw, first_plot_path(raw) + ("theme",), shape), catalogs)
        assert "PS05" in result.codes() and not result.ok


def test_a_block_engine_that_is_not_text_is_T06(raw, catalogs):
    """MUTATION W6: the engine check of a step read the engine as a set element."""
    for shape in ([], ["python-polars"], {"a": 1}):
        result = check(broken(raw, ("data_schemas", "ResFinder", "tier1", "data_engine"), shape), catalogs)
        assert "T06" in result.codes() and not result.ok


NAME_SHAPES = [[["identity"]], [{"a": 1}], ["identity", ["x"]], [5], [None], [True]]
CAST = {"action": "polars_cast", "columns": None, "dtype": "Int32"}
CUM = {"action": "polars_cum_sum", "columns": None}


def put_step(raw, place, step):
    out = copy.deepcopy(raw)
    if place == "table_tier1":
        out["data_schemas"]["ResFinder"]["tier1"]["steps"].insert(0, step)
    elif place == "join_tier1":
        out["joins"]["ResFinder_with_metadata"]["tier1"]["steps"].insert(0, step)
    elif place == "tier2":
        next(iter(out["joins"]["ResFinder_with_metadata"]["tier2"].values()))["steps"].insert(0, step)      # the first named T2 of the table
    elif place == "metadata_tier1":
        out["metadata_schema"]["tier1"]["steps"].insert(0, step)
    else:
        next(iter(out["joins"]["ResFinder_with_metadata"]["tier3"].values()))["steps"].insert(0, step)      # the first named T3 of the table (a plot holds no steps, D-1426)
    return out


@pytest.mark.parametrize("place", ["table_tier1", "join_tier1", "tier2", "tier3", "metadata_tier1"])
@pytest.mark.parametrize("shape", NAME_SHAPES, ids=repr)
@pytest.mark.parametrize("template", [CAST, CUM], ids=["cast", "cum_sum"])
def test_a_cast_or_cumulative_sum_with_columns_that_are_not_text_is_refused(raw, catalogs, template, shape, place):
    """MUTATION W7: the element check of a list of names is removed from `step_problems`."""
    step = dict(template, columns=copy.deepcopy(shape))
    result = check(put_step(raw, place, step), catalogs, graph=place == "join_tier1")
    assert not result.ok
    assert any(p.code == "ST10" and "column name" in p.text() for p in result.problems), result.problems


def _name_list_parameters(catalogs):
    return [(action, name) for action, schema in sorted(catalogs["actions"].items())
            for name, definition in schema.get("params", {}).items()
            if definition.get("widget") == "column_selector" and definition.get("multi")]


def test_every_list_of_names_parameter_of_every_action_refuses_a_non_text_element(catalogs):
    """Every registered action, every parameter declared as a list of column names: the five wrong elements are ST10, a list of text is sound."""
    from utils.ui_schema import step_problems
    found = _name_list_parameters(catalogs)
    assert len(found) >= 40
    for action, name in found:
        schema = catalogs["actions"][action]
        for bad in ([["x"]], [{"a": 1}], [5], [None], [True], ["a", ["b"]]):
            problems = step_problems(action, {"action": action, name: bad}, schema)
            assert any(p.code == "ST10" and p.param == name and "column name" in p.text() for p in problems), (action, name, bad)
        good = step_problems(action, {"action": action, name: ["a", "b"]}, schema)
        assert not [p for p in good if p.param == name], (action, name, good)


@pytest.mark.parametrize("value", [[1, 2], ["a"], [1.5, True]])
def test_the_values_of_a_filter_stay_a_list_of_any_kind(catalogs, value):
    """`value` of modif_filter is not a list of names: numbers and text stay accepted."""
    from utils.ui_schema import step_problems
    step = {"action": "modif_filter", "column": "x", "op": "in", "value": value, "na": "remove"}
    problems = step_problems("modif_filter", step, catalogs["actions"]["modif_filter"])
    assert not [p for p in problems if p.param == "value"], problems


def test_a_plot_from_that_is_not_text_does_not_count_as_a_read_table(raw, catalogs):
    """`plot_table_of` (utils.recipe_tiers) gives no table for a `from:` that is not text."""
    from utils import recipe_tiers
    mutated = copy.deepcopy(raw)
    for group in mutated["analysis_groups"].values():
        for plot in group["plots"].values():
            plot["from"] = ["ResFinder_with_metadata"]
            assert recipe_tiers.plot_table_of(mutated, plot) is None
    assert "F03" in check(mutated, catalogs).codes()


def test_a_seeded_fuzz_of_300_shape_corruptions_never_raises(raw, catalogs):
    """Two or three random places of the recipe get a wrong shape; the checker (with and without the graph, profiles build and run) ends with a result."""
    rng = random.Random(20261119)

    def paths(node, prefix=()):
        yield prefix
        if isinstance(node, dict):
            for key, value in node.items():
                yield from paths(value, prefix + (key,))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                yield from paths(value, prefix + (index,))

    places = [p for p in paths(raw) if p]
    for _ in range(300):
        mutated = copy.deepcopy(raw)
        for _ in range(rng.choice([1, 2, 3])):
            try:
                node = mutated
                place = rng.choice(places)
                for key in place[:-1]:
                    node = node[key]
                node[place[-1]] = copy.deepcopy(rng.choice(SHAPES))
            except (KeyError, IndexError, TypeError):
                pass
        for profile, graph in (("build", False), ("build", True), ("run", True)):
            check_recipe(mutated, profile, catalogs=catalogs, graph=_graph_of(mutated) if graph else None)


@pytest.mark.parametrize("value", [["x"], {"a": 1}, 7, True, []], ids=repr)
def test_a_population_that_is_not_text_is_refused_and_does_not_stop_the_check(raw, catalogs, value):
    result = check(broken(raw, ("entity", "population"), value), catalogs)
    assert any(p.code == "E02" and p.path == "entity.population" and "text" in p.text() for p in result.problems), result.problems


@pytest.mark.parametrize("value", [7, True], ids=repr)
def test_joins_that_are_not_a_mapping_do_not_stop_the_check_of_the_population(raw, catalogs, value):
    mutated = broken(broken(raw, ("entity", "population"), "no_such_table"), ("joins",), value)
    assert any(p.code == "E02" and p.path == "entity.population" for p in check(mutated, catalogs).problems)


JOIN_ACTIONS_WITH_SUFFIX = ("polars_join", "polars_join_asof", "modif_join_where")


@pytest.mark.parametrize("value", [7, True, 1.5], ids=repr)
def test_a_suffix_that_is_not_text_is_refused_at_the_join_step(raw, catalogs, value):
    at = next(i for i, step in enumerate(raw["joins"]["ResFinder_with_metadata"]["tier1"]["steps"]) if step["action"] == "polars_join")
    mutated = broken(raw, JOIN + ("tier1", "steps", at, "suffix"), value)
    found = [p for p in check(mutated, catalogs, graph=True).problems if p.code == "ST10" and "suffix" in p.text()]
    assert found and "steps" in found[0].path and "write text" in found[0].text(), found


def _text_parameters(catalogs):
    return [(action, name, definition) for action, schema in sorted(catalogs["actions"].items())
            for name, definition in schema.get("params", {}).items()
            if definition.get("widget") == "string" and not definition.get("any_scalar")
            or definition.get("widget") == "column_selector" and not definition.get("multi")]


def test_every_text_parameter_of_every_action_refuses_a_number_and_true_or_false(catalogs):
    from utils.ui_schema import step_problems
    found = _text_parameters(catalogs)
    assert {(a, "suffix") for a in JOIN_ACTIONS_WITH_SUFFIX} <= {(a, n) for a, n, _ in found}
    for action, name, _ in found:
        schema = catalogs["actions"][action]
        for bad in (7, True, 1.5):
            problems = step_problems(action, {"action": action, name: bad}, schema)
            assert any(p.code == "ST10" and p.param == name and "text" in p.text() for p in problems), (action, name, bad)
        assert not [p for p in step_problems(action, {"action": action, name: "a"}, schema) if p.param == name], (action, name)


def test_coalesce_of_a_join_takes_true_or_false_and_nothing_else(catalogs):
    from utils.ui_schema import step_problems
    schema = catalogs["actions"]["polars_join"]
    for good in (True, False):
        assert not [p for p in step_problems("polars_join", {"action": "polars_join", "coalesce": good}, schema) if p.param == "coalesce"]
    for bad in (7, "true"):
        assert any(p.code == "ST10" and p.param == "coalesce" for p in step_problems("polars_join", {"action": "polars_join", "coalesce": bad}, schema)), bad


@pytest.mark.parametrize("action, name", [("polars_str_replace_all", "value"), ("step_top_n_other", "other_label")])
@pytest.mark.parametrize("value", [5, True, 1.5, "x"], ids=repr)
def test_a_replacement_value_stays_free_in_type(catalogs, action, name, value):
    from utils.ui_schema import step_problems
    problems = step_problems(action, {"action": action, name: value}, catalogs["actions"][action])
    assert not [p for p in problems if p.param == name], problems


def test_the_form_of_coalesce_offers_true_false_or_nothing_and_writes_a_boolean(catalogs):
    from app.blueprint.form_text import param_control, param_value
    assert catalogs["actions"]["polars_join"]["params"]["coalesce"]["widget"] == "bool"
    control = param_control("bool", False, None)
    assert control.read == "choice" and {"true", "false"} <= set(control.choices)
    assert param_value(control, "bool", False, "true") is True and param_value(control, "bool", False, "false") is False and param_value(control, "bool", False, "") is None


@pytest.mark.parametrize("item, example", [(2022, '"2022"'), (True, '"True"'), (None, '"None"'), (1.5, '"1.5"')])
def test_a_non_text_scalar_in_a_list_of_names_gets_the_quote_hint(catalogs, item, example):
    """A bare 2022, yes or null is not text in YAML: the fix says to write such a column name in quotes, with the item as the example."""
    from utils.ui_schema import step_problems
    action, name = next(_name_list_parameters(catalogs).__iter__())
    problems = step_problems(action, {"action": action, name: [item]}, catalogs["actions"][action])
    texts = [p.text() for p in problems if p.code == "ST10" and p.param == name]
    assert texts and all("in quotes" in t and example in t for t in texts), texts


@pytest.mark.parametrize("item", [["a"], {"a": 1}])
def test_a_nested_list_or_mapping_in_a_list_of_names_has_no_quote_hint(catalogs, item):
    from utils.ui_schema import step_problems
    action, name = next(_name_list_parameters(catalogs).__iter__())
    problems = step_problems(action, {"action": action, name: [item]}, catalogs["actions"][action])
    texts = [p.text() for p in problems if p.code == "ST10" and p.param == name]
    assert texts and not any("quotes" in t for t in texts), texts
