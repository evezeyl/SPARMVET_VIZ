"""The forms of a recipe from the specification (`utils.recipe_forms`, `utils.recipe_check.actions_at`; D-1135, D-1140, D-1198).

What each test holds (design of BLUEPRINT round 2, section 2.4):
- every key of every element of `recipe_spec.yaml` has its description (kind, source, help) and a field in the form;
- the actions offered at a place are the ones the checker accepts there, by the checker's own rule, and nothing reads the
  registry's `context` (D-1140 ii);
- a value of every kind is written by the text edit and read back equal (`utils.recipe_edit`);
- the `help` of a parameter is one line of text (the registry checks its own declarations).
These use made-up catalogues; the registries themselves are walked by `app/tests/test_recipe_forms_registries.py`.
"""
import copy

import pytest

from utils import recipe_edit
from utils.recipe_check import Problem, actions_at, check_recipe, spec, step_place_problems
from utils.recipe_forms import choices, form_of, layer_form, place_actions, place_engine, step_form, value_fits
from utils.ui_schema import STEP_KEYS, WIDGETS, schema_declaration_problems

DATA, PLOT = spec()["engines"]["data_engine"][0], spec()["engines"]["plot_engine"][0]
ELEMENTS = [name for name in spec()["elements"] if name != "tiers"]
PLACES = {"schema": ["tier1", "tier2", "tier3"], "join": ["tier1", "tier2", "tier3"]}
# A named T2 or T3 (FROM-KEYWORD-FORMAT) is a place of its own, with its own optional data_engine; the forms API still addresses a place as
# (element, table, tier), so the engine of ONE named place cannot be named there: slice S7 (BLUEPRINT forms) gives the named place its address.


def catalogs(**extra):
    """Three made-up actions: one of tier 1 only (a join), one anywhere, one of the plot engine (a step the data engine does not run)."""
    found = {
        "actions": {"polars_join": {"params": {}},
                    "act_any": {"params": {"col": {"widget": "string", "label": "Column", "required": True, "help": "The column"}},
                                },
                    "act_plot": {"params": {}}},
        "action_engines": {"polars_join": DATA, "act_any": DATA, "act_plot": PLOT},
        "components": {"plotnine_geom_bar"}, "component_engines": {"plotnine_geom_bar": PLOT}, "themes": {"modif_theme_bw"},
        "component_schemas": {"geom_bar": {"params": {"width": {"widget": "number", "label": "Width", "required": False}}}},
    }
    found.update(extra)
    return found


def recipe(tier_engine=None):
    tier1 = {"steps": []}
    if tier_engine:
        tier1["data_engine"] = tier_engine
    return {
        "id": "r", "spec_version": 1, "data_engine": DATA, "plot_engine": PLOT, "info": {"ui_label": "R", "extra_note": "free"},
        "data_schemas": {"A": {"ui_label": "A", "source": {"type": "local_tsv"}, "null_values": [], "strip": True,
                               "input_fields": {"sample_id": {"type": "String"}}, "tier1": tier1,
                               "tier2": {"a_two": {"ui_label": "A two", "steps": [{"action": "act_any", "col": "sample_id"}]}}}},
        "joins": {"J": {"ui_label": "J", "from": ["A"], "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "g", "plots": {"p": {"ui_label": "p", "from": "A", "mapping": {"x": "sample_id"},
                                                                   "layers": [{"name": "plotnine_geom_bar"}]}}}},
    }


# -- the specification describes every key ------------------------------------------------------------------------------

def test_every_spec_key_has_a_form():
    data = spec()
    for element in ELEMENTS:
        body = data["elements"][element]
        keys = body["keys"]
        assert set(keys) == set(body["required"]) | set(body["optional"]), f"{element}: keys and required/optional differ"
        for key, described in keys.items():
            assert described["kind"] in data["key_kinds"], f"{element}.{key}: unknown kind {described['kind']!r}"
            assert isinstance(described["help"], str) and described["help"].strip() and "\n" not in described["help"], f"{element}.{key}: help"
            if "choices_from" in described:
                assert described["choices_from"] in data["choice_sources"], f"{element}.{key}: unknown source"
            if described["kind"] in ("element", "elements", "element_list"):
                assert described["element"] in ELEMENTS, f"{element}.{key}: names no element"
            assert set(described) <= {"kind", "help", "choices_from", "element"}, f"{element}.{key}: {set(described)}"
        form = form_of(element)
        assert [f.key for f in form.fields] == list(keys)
        for item in form.fields:
            value_fits(item.kind, None)   # every kind has its rule (raises otherwise)
            assert item.required == (item.key in body["required"])


def test_every_source_and_kind_is_used_or_resolvable():
    data = spec()
    used_kinds = {d["kind"] for e in ELEMENTS for d in data["elements"][e]["keys"].values()} | {d["kind"] for d in data["step_keys"].values()}
    assert used_kinds == set(data["key_kinds"]), "a kind is described and never used, or used and not described"
    resolvable = set(data["choice_sources"]) - {"place.actions"}
    for source in resolvable:
        assert choices(source, recipe(), catalogs()) is not None, source


def test_step_keys_are_the_keys_a_step_may_carry():
    assert set(spec()["step_keys"]) == set(STEP_KEYS) - {"id"}


# -- the form of an element ---------------------------------------------------------------------------------------------

def test_form_of_holds_values_choices_and_problems():
    raw = recipe()
    problems = [Problem("S05", "E", "data_schemas.A.source.type", "wrong"), Problem("S01", "E", "data_schemas.A", "whole"),
                Problem("FD02", "E", "data_schemas.A.input_fields.sample_id.type", "deep")]
    form = form_of("schema", raw["data_schemas"]["A"], recipe=raw, catalogs=catalogs(), path="data_schemas.A", problems=problems)
    assert form.field("strip").value is True and form.field("strip").present
    assert not form.field("description").present
    assert [p.code for p in form.field("source").problems] == ["S05"]
    assert [p.code for p in form.field("input_fields").problems] == ["FD02"]
    assert [p.code for p in form.problems] == ["S01"]
    plot = form_of("plot", raw["analysis_groups"]["g"]["plots"]["p"], recipe=raw, catalogs=catalogs())
    assert plot.field("from").choices == ("A", "J", "a_two")          # tables, joined tables and named places: one name space (D-1463)
    assert form_of("join", raw["joins"]["J"], recipe=raw).field("from").choices == ("A",)
    assert plot.field("theme").choices == ("modif_theme_bw",)
    assert plot.field("taxonomy").choices[0][0] == spec()["gallery"]["axes"][0]
    assert form_of("field", {"type": "String"}).field("categories").applies_to == ("Enum",)


def test_form_of_free_and_extra_keys():
    raw = recipe()
    info = form_of("info", raw["info"])
    assert info.field("extra_note").kind == "text" and info.extra_keys == ()
    group = form_of("group", {"ui_label": "g", "plots": {}, "label": "old"})
    assert group.extra_keys == ("label",)
    with pytest.raises(ValueError):
        form_of("no_such_element")


def test_facts_win_over_what_is_read():
    raw = recipe()
    form = form_of("plot", {}, recipe=raw, facts={"recipe.places": ["X"]})
    assert form.field("from").choices == ("X",)
    with pytest.raises(ValueError):
        choices("no.such.source")


# -- the actions of a place: the checker's rule -------------------------------------------------------------------------

def test_actions_at_is_the_checkers_rule():
    cat = catalogs()
    assert actions_at("tier1", DATA, cat) == ("polars_join", "act_any")
    assert actions_at("tier2", DATA, cat) == ("act_any",)
    assert actions_at("tier3", DATA, cat) == ("act_any",)
    assert actions_at("tier1", PLOT, cat) == ("act_plot",)
    # a tier-1 list given by the catalogues is honoured, as the checker honours it
    assert actions_at("tier2", DATA, catalogs(tier1_only=frozenset())) == ("polars_join", "act_any")
    with pytest.raises(ValueError):
        actions_at("tier4", DATA, cat)
    with pytest.raises(ValueError):
        actions_at("tier1", DATA, {})


@pytest.mark.parametrize("element,tier", [(e, t) for e, tiers in PLACES.items() for t in tiers])
def test_the_form_offers_what_the_checker_accepts(element, tier):
    """For each action, a step placed at the place is checked; the actions with no problem at the step are the ones `place_actions` offers."""
    cat = catalogs()
    accepted = []
    for name in cat["actions"]:
        raw = recipe()
        holder = {"schema": raw["data_schemas"]["A"], "join": raw["joins"]["J"]}[element]
        step = {"action": name, **({"col": "sample_id"} if name == "act_any" else {})}
        if tier == "tier1":
            holder[tier]["steps"].append(step)
            where = {"schema": "data_schemas.A", "join": "joins.J"}[element] + ".tier1.steps[1]"
        else:
            holder[tier] = {"n": {"ui_label": "N", "steps": [step]}} if tier == "tier2" else {
                "n": {"ui_label": "N", "from": "a_two", "steps": [step]}}
            where = {"schema": "data_schemas.A", "join": "joins.J"}[element] + f".{tier}.n.steps[1]"
        result = check_recipe(raw, "build", catalogs=cat)
        if not [p for p in result.errors if p.path == where or p.path.startswith(where + ".")]:
            accepted.append(name)
    ident = {"schema": "A", "join": "J"}[element]
    assert list(place_actions(recipe(), (element, ident, tier), cat)) == accepted


def test_the_engine_of_the_block_is_read_as_the_checker_reads_it():
    cat = catalogs()
    assert place_engine(recipe(), ("schema", "A", "tier1")) == DATA
    assert place_engine(recipe(tier_engine=PLOT), ("schema", "A", "tier1")) == PLOT
    assert place_actions(recipe(tier_engine=PLOT), ("schema", "A", "tier1"), cat) == ("act_plot",)
    with pytest.raises(ValueError):
        place_engine(recipe(), ("plot", "p", "tier1"))


def test_the_engine_of_a_named_place_is_its_own():
    """A named T2 or T3 is addressed `(named_t2|named_t3, its id, tier2|tier3)` (one name space, D-1463); its `data_engine` wins over the recipe's."""
    cat = catalogs()
    raw = recipe()
    assert place_engine(raw, ("named_t2", "a_two", "tier2")) == DATA
    raw["data_schemas"]["A"]["tier2"]["a_two"]["data_engine"] = PLOT
    assert place_engine(raw, ("named_t2", "a_two", "tier2")) == PLOT
    assert place_actions(raw, ("named_t2", "a_two", "tier2"), cat) == ("act_plot",)
    assert place_engine(raw, ("schema", "A", "tier1")) == DATA                      # the tier 1 of its table is not changed by it


def test_the_actions_of_a_named_place_are_the_checkers_for_its_tier():
    cat = catalogs()
    raw = recipe()
    raw["data_schemas"]["A"]["tier3"] = {"a_three": {"ui_label": "A three", "from": "a_two", "steps": [{"action": "act_any"}]}}
    assert place_actions(raw, ("named_t2", "a_two", "tier2"), cat) == ("act_any",)          # a join is tier 1 only (ST05)
    assert place_actions(raw, ("named_t3", "a_three", "tier3"), cat) == ("act_any",)


def test_a_named_place_that_is_not_there_or_a_wrong_tier_is_told():
    raw = recipe()
    assert place_engine(raw, ("named_t2", "nowhere", "tier2")) == DATA        # not written yet: the engine of the recipe applies
    assert place_engine(raw, ("named_t3", "a_two", "tier3")) == DATA          # a_two is a tier 2 place, not a tier 3 one
    with pytest.raises(ValueError, match="written under tier2"):
        place_engine(raw, ("named_t2", "a_two", "tier3"))
    with pytest.raises(ValueError, match="not a place"):
        place_engine(raw, ("plot", "p", "tier3"))                              # a plot holds no steps (D-1426)


def test_step_place_problems_codes():
    cat = catalogs()
    assert [c for c, _, _ in step_place_problems("polars_join", "tier2", DATA, cat)] == ["ST05"]
    assert [c for c, _, _ in step_place_problems("act_plot", "tier1", DATA, cat)] == ["EN02"]
    assert [c for c, _, _ in step_place_problems("act_any", "tier1", DATA, catalogs(action_engines={}))] == ["EN03"]
    assert step_place_problems("act_any", "tier3", DATA, cat) == []


# -- the forms of a step and of a layer ---------------------------------------------------------------------------------

def test_step_form_reads_the_registry_entry():
    problems = [Problem("ST04", "E", "s.col", "missing")]
    form = step_form("act_any", {"action": "act_any", "zzz": 1}, catalogs=catalogs(), path="s", problems=problems)
    assert [f.key for f in form.fields] == ["action", "comment", "ui_label", "description", "column_descriptions", "col"]
    col = form.field("col")
    assert (col.widget, col.label, col.help, col.required) == ("string", "Column", "The column", True)
    assert [p.code for p in col.problems] == ["ST04"]
    assert form.extra_keys == ("zzz",)
    with pytest.raises(ValueError):
        step_form("nope", catalogs=catalogs())
    bad = catalogs()
    bad["actions"]["act_any"]["params"]["col"]["widget"] = "slider"
    with pytest.raises(ValueError):
        step_form("act_any", catalogs=bad)


def test_layer_form_reads_the_registry_entry():
    form = layer_form("geom_bar", {"name": "plotnine_geom_bar", "params": {"width": 0.5, "nope": 1}}, catalogs=catalogs())
    assert form.field("width").value == 0.5 and form.field("width").widget in WIDGETS
    assert form.extra_keys == ("nope",)
    with pytest.raises(ValueError):
        layer_form("geom_nope", catalogs=catalogs())
    with pytest.raises(ValueError):
        layer_form("geom_bar", catalogs={})


# -- kinds: what a form can show, and the round trip through the text edit ----------------------------------------------

SAMPLES = {"text": "a name", "long_text": "line one\nline two", "bool": False, "whole_number": 7, "choice": "A",
           "text_list": ["NA", "-"], "line_list": ["One, two.", "Three."], "mapping": {"x": "col"}, "element": {"ui_label": "x"}, "elements": {"a": {"type": "String"}},
           "element_list": [{"name": "plotnine_geom_bar"}], "table_list": ["A", "B"],
           "steps": [{"action": "act_any", "col": "x"}], "params": {"width": 0.5}, "taxonomy": {"family": "Ranking"},
           "completion": {"marker": "A_not_in_original_data", "meaning": "m"}, "fixed": 1, "free": ["a", {"b": 1}]}


def test_every_kind_has_a_sample():
    assert set(SAMPLES) == set(spec()["key_kinds"])


@pytest.mark.parametrize("kind", sorted(SAMPLES))
def test_a_form_value_round_trips(kind):
    """A value of each kind, set through the text edit, reads back equal, and still fits its kind."""
    text = "id: r\nholder:\n  value: old   # beside\nother: 1\n"
    edit = recipe_edit.set_value(text, ("holder", "value"), SAMPLES[kind])
    back = recipe_edit.read_text(edit.text)["holder"]["value"]
    assert back == SAMPLES[kind] and type(back) is type(SAMPLES[kind])
    assert value_fits(kind, back)


@pytest.mark.parametrize("kind,wrong", [("text", 3), ("bool", "yes"), ("whole_number", True), ("whole_number", 1.5), ("text_list", "NA"),
                                        ("text_list", [1]), ("mapping", []), ("table_list", [{"dataset_id": "A"}]), ("table_list", "A"),
                                        ("element_list", [1]), ("steps", {}), ("params", [])])
def test_a_value_of_another_form_does_not_fit(kind, wrong):
    assert not value_fits(kind, wrong)
    with pytest.raises(ValueError):
        value_fits("no_such_kind", 1)


# -- the help of a parameter --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("help_,ok", [("One line.", True), ("", False), ("   ", False), ("two\nlines", False), (3, False)])
def test_the_help_of_a_parameter_is_one_line(help_, ok):
    schema = {"params": {"col": {"widget": "string", "label": "Column", "required": True, "help": help_}}}
    assert (schema_declaration_problems(schema) == []) is ok
