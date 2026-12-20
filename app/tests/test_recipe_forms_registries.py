"""The forms of a recipe against the real registries and every shipped recipe (`utils.recipe_forms`; D-1140, D-1198; design of
BLUEPRINT round 2, section 2.4).

- every registered action and plot component has a form: every parameter has a widget of `WIDGETS`, and a `help` is one line;
- the actions offered at each place are exactly the ones the checker accepts there (each action's own `yaml_example`, placed and checked);
- every value of every shipped and retest recipe fits the kind its key is described with, so a form can show it;
- D-1140 (iii): the descriptions of the keys (`keys:`, `key_kinds`, `choice_sources`, `step_keys`) are not read by the checker: without
  them every shipped and retest recipe gets the same check result (codes, places, messages, fixes, coverage). This is the condition of
  no `format_version` bump.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_forms_registries.py -q
"""
import copy

import pytest
import yaml

import transformer.actions  # noqa: F401  (registers the actions)
import viz_factory  # noqa: F401  (registers the plot components)
from app.shared.gate import graph_of as _graph_of
from app.shared.catalogues import checker_catalogs
from app.tests.test_every_recipe_follows_the_spec import GALLERY_RECIPES, RECIPE_FILES, ROOT
from utils import recipe_check
from utils.recipe_check import check_recipe
from utils.recipe_forms import layer_form, place_actions, step_form, value_fits
from utils.recipe_loader import check_recipe_file, load_recipe
from utils.ui_schema import WIDGETS, schema_declaration_problems

CATALOGS = checker_catalogs()
SPEC = recipe_check.spec()
DATA, PLOT = SPEC["engines"]["data_engine"][0], SPEC["engines"]["plot_engine"][0]
# the recipe files that are not in a recipe folder (fixtures of other tests): checked too, so that "every recipe" has no hole
FIXTURES = sorted(p for folder in ("app/tests/equality/recipes", "app/tests/fixtures", "libs/transformer/tests/data")
                  for p in (ROOT / folder).glob("*.yaml") if "data_schemas:" in p.read_text())
ALL_RECIPES = sorted(set(RECIPE_FILES) | set(GALLERY_RECIPES) | set(FIXTURES))


def _base():
    """A small recipe that passes the check, in the form with `from:`: two tables, a join of them, a named T2 and a named T3 of the table A, a named T2 of the join, a plot of the named T3 and a plot of the named T2 of the join."""
    table = lambda col: {"ui_label": col, "description": "d", "source": {"type": "local_tsv"}, "null_values": [], "strip": True,
                         "input_fields": {"sample_id": {"type": "String"}, col: {"type": "Int64"}}, "tier1": {"steps": []}}
    head = {"action": "polars_head", "n": 5}
    return {
        "id": "probe", "spec_version": 1, "data_engine": DATA, "plot_engine": PLOT, "info": {"ui_label": "p", "description": "d", "contact": "c"},
        "data_schemas": {"A": {**table("x"), "tier2": {"a2": {"ui_label": "a2", "from": "A", "steps": [head]}}, "tier3": {"a3": {"ui_label": "a3", "from": "a2", "steps": [head]}}},
                         "B": table("y")},
        "joins": {"J": {"ui_label": "J", "description": "d", "from": ["A", "B"],
                        "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": ["sample_id"], "how": "left",
                                             "maintain_order": "left_right"}]},
                        "tier2": {"j2": {"ui_label": "j2", "from": "J", "steps": [head]}}}},
        "analysis_groups": {"g": {"ui_label": "g", "description": "d", "plots": {
            "pa": {"ui_label": "pa", "description": "d", "from": "a3", "mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar"}]},
            "pj": {"ui_label": "pj", "description": "d", "from": "j2", "mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar"}]}}}},
    }


# a place is (the holder's kind, its id, its tier); the value is the path of the mapping that holds its `steps` (tier 1 holds them under `tier1`, a named place itself)
PLACES = {("schema", "A", "tier1"): ("data_schemas", "A", "tier1"), ("named_t2", "a2", "tier2"): ("data_schemas", "A", "tier2", "a2"),
          ("named_t3", "a3", "tier3"): ("data_schemas", "A", "tier3", "a3"), ("join", "J", "tier1"): ("joins", "J", "tier1"),
          ("named_t2", "j2", "tier2"): ("joins", "J", "tier2", "j2")}


def _example_step(name: str) -> dict:
    """The first step of the action's own `yaml_example`; a join's right table is named as the second ingredient of the base recipe."""
    steps = yaml.safe_load(CATALOGS["actions"][name]["yaml_example"])
    step = next(s for s in steps if isinstance(s, dict) and s.get("action") == name)
    if "right_ingredient" in step:
        step["right_ingredient"] = "B"
    return step


def test_the_base_recipe_passes():
    assert check_recipe(_base(), "build", catalogs=CATALOGS).errors == []


def test_every_registered_action_and_component_has_a_form():
    assert CATALOGS["actions"] and CATALOGS["component_schemas"]
    for name, schema in CATALOGS["actions"].items():
        assert schema_declaration_problems(schema) == [], name
        form = step_form(name, catalogs=CATALOGS)
        assert all(f.widget in WIDGETS for f in form.fields if f.kind == "param"), name
    for name, schema in CATALOGS["component_schemas"].items():
        assert schema_declaration_problems(schema) == [], name
        form = layer_form(name, catalogs=CATALOGS)
        assert all(f.widget in WIDGETS for f in form.fields), name
    assert set(CATALOGS["component_schemas"]) == set(CATALOGS["components"])


# The place whose content (the columns a step reads) is the same as the place's: the tier 1 of its table (a named place reads, through the named places before it, the table it is written in).
REFERENCE = {("schema", "A", "tier1"): ("schema", "A", "tier1"), ("named_t2", "a2", "tier2"): ("schema", "A", "tier1"),
             ("named_t3", "a3", "tier3"): ("schema", "A", "tier1"), ("join", "J", "tier1"): ("join", "J", "tier1"),
             ("named_t2", "j2", "tier2"): ("join", "J", "tier1")}


def _errors_at(name: str, place) -> set:
    """The errors the checker reports at the step of `name` placed at `place` (without the path: compared across places)."""
    raw = _base()
    holder = raw
    for part in PLACES[place]:
        holder = holder[part]
    holder["steps"].append(_example_step(name))
    where = ".".join(PLACES[place]) + f".steps[{len(holder['steps'])}]"
    return {(p.code, p.message) for p in check_recipe(raw, "build", catalogs=CATALOGS).errors if p.path == where or p.path.startswith(where + ".")}


@pytest.mark.parametrize("place", sorted(PLACES), ids=lambda p: f"{p[0]}.{p[1]}.{p[2]}")
def test_the_form_offers_what_the_checker_accepts(place):
    """Each action's own example is placed at the place and checked. An example may not fit the small recipe (a column it names is not
    there): that error is the same at tier 1 of the same table and says nothing about the place. So an action is refused at a place when the
    checker reports there an error it does not report at tier 1 of the same table; at tier 1 itself every registered action is accepted
    (tier 1 runs every action). The offer must be exactly the accepted ones. It would fail if the offer were read from the registry's
    `context` (design F3: 19 actions accepted in tier 1 have no t1 there; no action lists t3)."""
    accepted = [name for name in CATALOGS["actions"] if _errors_at(name, place) <= _errors_at(name, REFERENCE[place])]
    offered = list(place_actions(_base(), place, CATALOGS))
    assert offered == accepted
    assert offered, "nothing is offered at the place: the test would prove nothing"
    if place[2] != "tier1":
        assert len(offered) < len(CATALOGS["actions"]), "every action is offered outside tier 1: the join actions are tier 1 only (ST05)"


def _values(element: str, mapping, path: str):
    """(path, kind, value) of every key of an element present in a recipe, walking nested elements as the specification describes them."""
    body = SPEC["elements"][element]
    if not isinstance(mapping, dict):
        return
    for key, value in mapping.items():
        described = body["keys"].get(key)
        if described is None:
            continue   # a free key (info) or a key the checker refuses: not the form's to show
        yield f"{path}.{key}", described["kind"], value
        kind, child = described["kind"], described.get("element")
        if kind == "element":
            yield from _values(child, value, f"{path}.{key}")
        elif kind == "elements" and isinstance(value, dict):
            for ident, item in value.items():
                yield from _values(child, item, f"{path}.{key}.{ident}")
        elif kind == "element_list" and isinstance(value, list):
            for index, item in enumerate(value, start=1):
                yield from _values(child, item, f"{path}.{key}[{index}]")


@pytest.mark.parametrize("path", ALL_RECIPES, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_shipped_value_fits_its_kind(path):
    raw, _ = load_recipe(path)
    found = list(_values("top", raw, ""))
    assert found
    wrong = [(where, kind, value) for where, kind, value in found if not value_fits(kind, value)]
    assert wrong == [], f"values a form of that kind cannot show: {wrong}"


def _undescribed_spec():
    data = copy.deepcopy(SPEC)
    for name in ("key_kinds", "choice_sources", "step_keys"):
        data.pop(name)
    for name, body in data["elements"].items():
        if name != "tiers":
            body.pop("keys")
    return data


def _results(path):
    raw, _ = load_recipe(path)
    found = []
    for profile, gate in (("run", True), ("build", False), ("gallery", False)):
        result = check_recipe_file(path, profile, catalogs=CATALOGS, graph=_graph_of(raw), home_gate=gate)
        found.append(([(p.code, p.severity, p.path, p.message, p.fix) for p in result.problems], sorted(result.coverage)))
    return found


def test_the_descriptions_of_the_keys_change_no_check_result(monkeypatch):
    """D-1140 (iii): the same check result on every shipped and retest recipe with and without the descriptions."""
    with_descriptions = {path: _results(path) for path in ALL_RECIPES}
    assert any(problems for result in with_descriptions.values() for problems, _ in result), "no recipe gives any problem: nothing is compared"
    monkeypatch.setattr(recipe_check, "spec", _undescribed_spec)
    without = {path: _results(path) for path in ALL_RECIPES}
    assert without == with_descriptions
