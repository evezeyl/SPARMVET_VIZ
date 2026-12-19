"""The load gate accepts a recipe whose plot has tier-3 steps, judges those steps, and still refuses a step list in a place the engine does not read.

In the `from:` form the steps of a table's second and third level are written in NAMED places (`tier2`, `tier3` of the table, D-1452); a plot holds no steps
(D-1426). `engine_load_problems` reads each named place as the build reads it (`app.shared.build`: the place's engine and steps only), counts its steps once
as written and once as read, and refuses a step list in a place the engine does not read ("the check read 16 of the 17 steps written here").

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_gate_accepts_tier3.py -q

# @deps
# consumes: app/modules/data_analysis_recipe_validator.py (engine_load_problems, validate_data_analysis_recipe), app/src/bootloader.py (Bootloader._gate_one), libs/utils/src/utils/recipe_tiers.py (named_places)
# doc: .claude/rules/rules_data_analysis_recipe_structure.md#11, .claude/knowledge/decision_ledger.md (D-0306, D-0029, D-0063)
# @end_deps
"""
import copy

from app.shared.gate import engine_load_problems, validate_data_analysis_recipe
from app.src.bootloader import Bootloader
from utils.recipe_factory import minimal_plot, minimal_recipe, write_recipe

KEEP = {"action": "modif_filter", "column": "value", "op": "ge", "value": 1, "na": "remove"}


def recipe(tier3):
    """A table with a named T2 (`prepared`) and, when steps are given, a named T3 (`p_steps`) that the plot `p` reads; without steps the plot reads the table."""
    raw = minimal_recipe("r", plots={"p": minimal_plot("table", {"x": "sample_id"})})
    plot = raw["analysis_groups"]["main"]["plots"]["p"]
    del plot["target_dataset"]
    plot["from"] = "table"
    if tier3 is not None:
        body = raw["data_schemas"]["table"]
        body["tier2"] = {"prepared": {"ui_label": "Prepared", "from": "table", "steps": [copy.deepcopy(KEEP)]}}
        body["tier3"] = {"p_steps": {"ui_label": "Plot steps", "from": "prepared", "steps": tier3}}
        plot["from"] = "p_steps"
    return raw


def gate(tmp_path, raw):
    path = write_recipe(tmp_path / "r.yaml", raw)
    gate = Bootloader.__new__(Bootloader)
    gate.get_location = lambda key: str(tmp_path)
    gate.get_contact = lambda: None
    gate.data_lookup = None
    return path, gate._gate_one(str(path))[0]


def test_a_named_t3_with_steps_passes_the_validator_and_the_gate(tmp_path):
    path, gate_problems = gate(tmp_path, recipe([KEEP, {"action": "polars_drop", "columns": ["sample_id"]}]))
    assert validate_data_analysis_recipe(path, name_check=None) == []
    assert not [p for p in gate_problems if "steps written" in str(p)], gate_problems


def test_the_steps_of_the_named_places_count_as_read(tmp_path):
    """Pins the named-place branch of engine_load_problems: the 3 steps of the named T2 and T3 are written and read, so there is no "steps written" problem."""
    path = write_recipe(tmp_path / "r.yaml", recipe([KEEP, {"action": "polars_drop", "columns": ["sample_id"]}]))
    assert engine_load_problems(path, name_check=None) == []


def test_a_table_without_named_places_still_passes(tmp_path):
    path, _ = gate(tmp_path, recipe(None))
    assert validate_data_analysis_recipe(path, name_check=None) == []


def test_a_step_with_an_unknown_action_in_a_named_t3_is_refused_by_the_gate_with_the_checkers_message(tmp_path):
    path, gate_problems = gate(tmp_path, recipe([{"action": "no_such_action_xyz"}]))
    text = " ".join(str(p) for p in gate_problems)
    assert gate_problems, "the gate accepted a recipe whose named T3 step names an unknown action"
    assert "no_such_action_xyz" in text and "steps written" not in text
    assert "tier3" in text


def test_a_step_list_in_a_place_the_engine_does_not_read_is_still_refused_by_the_count(tmp_path):
    raw = recipe([KEEP])
    # a step list under a plot key the engine does not read: written, never read
    raw["analysis_groups"]["main"]["plots"]["p"]["extra"] = {"steps": [copy.deepcopy(KEEP)]}
    path = write_recipe(tmp_path / "r.yaml", raw)
    problems = engine_load_problems(path, name_check=None)
    assert any("steps written" in p.problem for p in problems), problems


def test_a_tier3_written_as_a_bare_list_is_refused(tmp_path):
    raw = recipe(None)
    raw["data_schemas"]["table"]["tier3"] = [copy.deepcopy(KEEP)]  # the old form: a list, not named places
    path = write_recipe(tmp_path / "r.yaml", raw)
    assert validate_data_analysis_recipe(path, name_check=None), "a tier3 written as a bare list was accepted"
