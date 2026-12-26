"""The export report says, under a figure, how many rows of its table the figure does not draw and why (PLOT-ROWS-NOT-DRAWN
S5, D-1508, D-1512), and its Methods say where the recipe told a layer to ignore missing values (D-1509).

The real download generator runs headless as in `test_export_download_path.py`, on the tiny recipe of `test_cache_chain.py`.
"""
import io
import zipfile

import pytest
import yaml

from app.handlers.export_handlers import _build_methods_section, ignored_missing_lines
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _report(tmp_path, monkeypatch, layers: str, data: str | None = None, group_type: str = "Categorical") -> str:
    z = _export(tmp_path, monkeypatch, layers, data, group_type)
    assert not any(n.endswith("_ERROR.txt") for n in z.namelist()), z.namelist()
    return z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode()


def _export(tmp_path, monkeypatch, layers: str, data: str | None = None, group_type: str = "Categorical", values: dict | None = None) -> zipfile.ZipFile:
    """The zip of an export of the tiny recipe whose plot draws `group` against `sample_id` with `layers`."""
    world = World(tmp_path)
    if data:
        world.write_data(data)
        world.write_data_analysis_recipe(group_type=group_type)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    old = "        mapping: {x: group}\n        layers:\n          - name: plotnine_geom_bar\n            params: {}\n"
    assert old in text
    recipe.write_text(text.replace(old, "        mapping: {x: sample_id, y: group}\n        layers:\n" + layers))
    clear_data_analysis_recipe_cache()
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    return zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, extra_values=values))[0]))


POINTS = "          - name: plotnine_geom_point\n            params: {}\n"
# one row lies outside: a number axis (a category left out of the limits of x or y is refused, not counted)
UP_TO_5 = "          - name: plotnine_lims\n            params: {y: [0, 5]}\n"
ONE_HIGH = "sample_id\tgroup\ns1\t1\ns2\t2\ns3\t9\n"


def test_a_figure_that_draws_every_row_has_no_line(tmp_path, monkeypatch):
    report = _report(tmp_path, monkeypatch, POINTS)
    assert "rows not" not in report and "Missing values were ignored" not in report


def test_the_sentence_stands_under_the_figure(tmp_path, monkeypatch):
    report = _report(tmp_path, monkeypatch, POINTS + UP_TO_5, data=ONE_HIGH, group_type="Float64")
    sentence = "1 of 3 rows is not drawn: it is outside the axis limits you set. Check the limits in the recipe."
    assert report.index("![") < report.index(sentence) < report.index("## Data files")


def test_an_empty_value_of_the_data_is_told_as_empty_in_the_data(tmp_path, monkeypatch):
    report = _report(tmp_path, monkeypatch, POINTS, data="sample_id\tgroup\ns1\t1\ns2\t\ns3\t3\n", group_type="Float64")
    assert "1 of 3 rows is not drawn: it has no value in the column group. 1 is empty in the data." in report


def test_na_rm_gives_no_sentence_and_one_line_in_methods_without_any_audit_step(tmp_path, monkeypatch):
    report = _report(tmp_path, monkeypatch, "          - name: plotnine_geom_point\n            params: {na_rm: true}\n",
                     data="sample_id\tgroup\ns1\t1\ns2\t\ns3\t3\n", group_type="Float64")
    assert "not drawn" not in report
    assert "## Methods" in report
    assert "Missing values were ignored on layer 1 (point) of plot *P*, as the recipe says (`na_rm: true`)." in report
    assert "analyst adjustments" not in report


def test_methods_names_each_layer_that_ignores_missing_values():
    plots = [("p", {"ui_label": "P *1*", "layers": [{"name": "plotnine_geom_point"},
                                                    {"name": "plotnine_geom_line", "params": {"na_rm": True}}]})]
    [line] = ignored_missing_lines(plots)
    assert line.startswith("Missing values were ignored on layer 2 (line) of plot *P \\*1\\**")
    lines = _build_methods_section(plots, [], {}, [])
    assert lines == ["## Methods", "", f"- {line}", ""]


@pytest.mark.parametrize("function", ["rnd.rows_not_drawn", "sentences"])
def test_a_failure_of_the_line_keeps_the_picture_and_records_the_reason(tmp_path, monkeypatch, function):
    def broken(*args, **kwargs):
        raise RuntimeError("injected")

    monkeypatch.setattr(f"app.shared.plot_rows_line.{function}", broken)
    z = _export(tmp_path, monkeypatch, POINTS + UP_TO_5, data=ONE_HIGH, group_type="Float64")
    assert not any(n.endswith("_ERROR.txt") for n in z.namelist()), z.namelist()
    assert any(n.endswith("/plots/p.png") for n in z.namelist()), z.namelist()
    report = z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode()
    assert "The app could not count the rows that are not drawn in this plot." in report
    run = yaml.safe_load(z.read(next(n for n in z.namelist() if n.endswith("effective_run.yaml"))))
    assert run["rows_not_counted"] == {"p": "RuntimeError"}
