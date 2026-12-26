"""PS04: the recipe check refuses a zoom that would show another part of an axis than its numbers say (FOR_EVE item 573); PS07 says nothing beside it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_zoom.py -q
"""
from utils.recipe_check import check_recipe
from test_recipe_check import valid

COORD = {"name": "plotnine_coord_trans", "params": {"y": "log10", "ylim": [2, 20]}}


def found(raw):
    return [(p.code, p.severity, p.path) for p in check_recipe(raw).problems if p.code in ("PS04", "PS07")]


def test_a_refused_zoom_of_a_plot_is_an_error_and_has_no_advice():
    raw = valid()
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append(COORD)
    ((code, severity, path),) = found(raw)
    assert (code, severity) == ("PS04", "E") and path.endswith("layers[2].params.ylim")


def test_the_coordinate_of_plot_defaults_and_the_scale_of_the_plot_are_read_together():
    raw = valid()
    raw["plot_defaults"] = {"layers": [{"name": "plotnine_coord_trans", "params": {"ylim": [2, 20]}}]}
    assert [c for c, _, _ in found(raw)] == ["PS07"]
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": "plotnine_scale_y_log10"})
    assert found(raw) == [("PS04", "E", "plot_defaults.layers[1].params.ylim")]


def test_a_zoom_on_a_plain_axis_keeps_its_advice():
    raw = valid()
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": "plotnine_coord_cartesian", "params": {"ylim": [2, 20]}})
    assert [(c, s) for c, s, _ in found(raw)] == [("PS07", "A")]


def test_a_free_end_on_a_reversed_axis_says_how_the_app_reads_it():
    raw = valid()
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": "plotnine_scale_y_reverse", "params": {"limits": [2, None]}})
    (problem,) = [p for p in check_recipe(raw).problems if p.code == "PS07"]
    assert "plotnine alone reads the free end the other way" in problem.message
