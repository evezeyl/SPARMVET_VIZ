"""At Restore and Import a one-plot step that is not restored (a drop the rule of a later use refuses now) tells the steps written at the place it made (FROM-ONEPLOT-TRIAL, F2).

A step "this plot only" makes a place (`audit_for_<plot>`); a step written AT that place cannot be applied without it. The notice named "the other N steps were restored" for such a step, which cannot work:
now it names the steps that depend on the one not restored, says they cannot be applied until they are removed, and does not count them as restored.

Mutation index: MUTATION R1 `split_key_drops` adds no `dependents` (the notice counts them as restored).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_names_dependent_steps.py -q
"""
import pytest

from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import key_drop_notice, make_audit_step, split_key_drops
from app.tests.test_session_import_one_reader import TwoPlots
from app.tests.test_session_part_writer import step
from utils import table_keys
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _world_nodes(tmp_path):
    world = TwoPlots(tmp_path / "w")
    drop = make_audit_step("drop_column", {"column": "group"}, reason="old save", place="T1:C")
    drop["for_plot"] = "p"
    dependent = step("T2:audit_for_p", reason="after the drop", value="A")
    dependent["params"].update({"column": "sample_id", "op": "ne", "value": "zz", "dtype": "Categorical"})
    independent = step("T1:C", reason="own", value="A")
    loaded = table_keys.load_data_analysis_recipe(world.orch.recipe_file("tiny"))
    plans = compose_plan_book(world.orch, "tiny", loaded, build_graph(loaded.raw))
    return loaded.raw, plans, drop, dependent, independent


def test_a_step_written_at_the_place_of_a_refused_step_is_named_and_not_counted_as_restored(tmp_path):
    raw, plans, drop, dependent, independent = _world_nodes(tmp_path)
    kept, refused = split_key_drops([drop, dependent, independent], raw, plans)
    assert [r["id"] for r in refused] == [drop["id"]]
    notice = key_drop_notice(refused, len({n["id"] for n in kept}))
    assert "cannot be applied" in notice and "until" in notice and "remove" in notice.lower(), notice      # the dependent step, told
    assert "The other 1 step(s) were restored" in notice, notice                                                # only the independent one is restored
    assert "sample_id" in notice, notice                                                                       # the dependent step is named as its card names it (its condition)


def test_a_refused_step_with_nothing_written_at_its_place_tells_nothing_more(tmp_path):
    raw, plans, drop, dependent, independent = _world_nodes(tmp_path)
    kept, refused = split_key_drops([drop, independent], raw, plans)
    notice = key_drop_notice(refused, len({n["id"] for n in kept}))
    assert "cannot be applied" not in notice and "The other 1 step(s) were restored" in notice, notice


def test_another_kept_step_for_the_same_plot_still_makes_the_place_so_nothing_is_told(tmp_path):
    raw, plans, drop, dependent, independent = _world_nodes(tmp_path)
    maker = step("T1:C", reason="also for p", value="A")
    maker["for_plot"] = "p"
    kept, refused = split_key_drops([drop, maker, dependent], raw, plans)
    assert [r["id"] for r in refused] == [drop["id"]] and refused[0]["dependents"] == []
    notice = key_drop_notice(refused, len({n["id"] for n in kept}))
    assert "cannot be applied" not in notice and "The other 2 step(s) were restored" in notice, notice


def test_a_step_at_the_node_steps_for_this_plot_is_found_by_the_name_of_the_place():
    from app.modules.session_manager import _written_at_the_place_of
    at_ps = {"id": "x1", "place": "PS:audit_for_p", "node_type": "filter_row", "params": {"column": "g"}, "reason": ""}
    assert [d["id"] for d in _written_at_the_place_of("p", [at_ps])] == ["x1"]
