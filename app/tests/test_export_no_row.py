"""A figure whose table has no row says that there is nothing to draw: in the report under the figure and in the picture itself,
which travels alone (items 680 and 681). The figure that has rows is as it was.

The real download generator runs headless, as in `test_export_rows_line.py`.

# @deps
# consumes: app/handlers/export_handlers.py, app/shared/plot_rows_line.py, libs/viz_factory/src/viz_factory/checked_plot.py
# @end_deps
"""
import contextlib
import io
import zipfile

import matplotlib
import matplotlib.pyplot
import pytest
from plotnine import theme

matplotlib.use("Agg")

from app.handlers import export_handlers
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.plot_table_world import KEEP_FROM_2, Tier3World
from app.tests.test_empty_table_draws import _step
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_export_rows_line import POINTS, _export
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.checked_plot import with_sentence_below
from viz_factory.errors import NO_ROW_SENTENCE
from viz_factory.viz_factory import VizFactory
import polars as pl


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


SVG = {"export_plot_format": "svg"}
@pytest.fixture(autouse=True)
def _words_of_the_svg_are_kept(monkeypatch):
    """The provenance written into an SVG drops the comments that hold the words of each text; here the words are read."""
    monkeypatch.setattr(export_handlers, "_embed_svg_provenance", lambda raw, *args, **kwargs: raw)


NO_ROWS = "sample_id\tgroup\n"
TITLE = "          - name: plotnine_labs\n            params: {caption: The caption of the recipe}\n"


def _svg(z) -> str:
    return z.read(next(n for n in z.namelist() if n.endswith(".svg") and "/plots/" in n)).decode()


def _texts(svg: str) -> str:
    """The words of an SVG that matplotlib writes: each text stands as a comment before its outlines."""
    return " ".join(part.split("-->")[0].strip() for part in svg.split("<!--")[1:])


def test_the_report_and_the_picture_of_an_empty_figure_say_that_there_is_nothing_to_draw(tmp_path, monkeypatch):
    z = _export(tmp_path, monkeypatch, POINTS + TITLE, data=NO_ROWS, values=SVG)
    report = z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode()
    assert report.index("![") < report.index(NO_ROW_SENTENCE) < report.index("## Data files")
    assert report.count(NO_ROW_SENTENCE) == 1 and "rows not drawn" not in report
    words = _texts(_svg(z))
    assert "nothing to draw" in words and "The caption of the recipe" in words


def test_a_figure_with_rows_carries_no_sentence(tmp_path, monkeypatch):
    z = _export(tmp_path, monkeypatch, POINTS + TITLE, values=SVG)
    report = z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode()
    assert NO_ROW_SENTENCE not in report
    words = _texts(_svg(z))
    assert "nothing to draw" not in words and "The caption of the recipe" in words


@pytest.mark.parametrize("theme", ["plotnine_theme_void", "plotnine_theme_gray"])
def test_the_sentence_stands_below_the_drawing_and_leaves_the_plot_it_came_from(theme):
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "x"}, "layers": [{"name": "plotnine_geom_point"}, {"name": theme}]}}}
    plot = VizFactory().render(pl.DataFrame({"x": []}, schema={"x": pl.Float64}).lazy(), recipe, "p")
    with_line = with_sentence_below(plot, f"{NO_ROW_SENTENCE} " * 3, 4)
    assert plot.labels.caption is None
    assert with_line.labels.caption.count("\n") >= 2
    buffer = io.StringIO()
    with_line.save(buffer, format="svg", verbose=False, width=4, height=4)
    assert "nothing to draw" in _texts(buffer.getvalue()).replace("  ", " ")


def test_after_an_audit_step_took_every_row_the_picture_names_it_by_column_and_the_report_in_full(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = Tier3World(tmp_path, tier2=(KEEP_FROM_2,))
        clear_data_analysis_recipe_cache()
        view = world.orch.compute_data_analysis_recipe_keys("tiny")
        made = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, extra_values=SVG, **audit_kwargs(world, [_step(9)])))
    z = zipfile.ZipFile(io.BytesIO(made[0]))
    svg = next(z.read(n).decode() for n in z.namelist() if n.endswith("p_plain.svg"))
    words = " ".join(_texts(svg).split())
    assert "nothing to draw" in words and "on the column score" in words, words
    assert "After the audit step \"" not in words and "9" not in words.split("nothing to draw")[1], words
    report = " ".join(z.read(next(n for n in z.namelist() if n.endswith("report.qmd"))).decode().split()).replace("\\", "")
    assert 'After the audit step "' in report and "no row is left" in report


@pytest.mark.parametrize("width", [2, 4, 8])
def test_a_long_name_in_capitals_stays_inside_a_narrow_picture(width):
    name = "PREDICTED_PHENOTYPE_OF_THE_RESISTANCE_GENE_IN_THE_SAMPLE"
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "x"}, "layers": [{"name": "plotnine_geom_point"}, {"name": "plotnine_labs", "params": {"caption": "The caption of the recipe " * 4}}]}}}
    plot = VizFactory().render(pl.DataFrame({"x": []}, schema={"x": pl.Float64}).lazy(), recipe, "p")
    with_line = with_sentence_below(plot, f"{NO_ROW_SENTENCE} After an audit step on the column {name} at T1: {name}, no row is left.", width)
    figure = (with_line + theme(figure_size=(width, 4))).draw()
    renderer = figure.canvas.get_renderer()
    right = max(text.get_window_extent(renderer).x1 for text in figure.texts)
    assert right <= figure.bbox.width, (right, figure.bbox.width)
    assert name in with_line.labels.caption.replace("\n", "")
    matplotlib.pyplot.close(figure)
