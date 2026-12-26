"""The lines the app says about a figure (items 650, 689; D-1960, D-1965): the audit steps that change it, the rows it does not draw, the warnings of its drawing. HOME, the report
and the notes file say the same words, numbers only, never an id.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_figure_lines.py -q

# @deps
# consumes: app/modules/figure_notes.py (figure_audit_line), app/handlers/home_theater.py, app/handlers/export_handlers.py, app/tests/home_harness.py, app/tests/test_kept_colours_home_export.py
# @end_deps
"""
import io
import re
import zipfile

import polars as pl

import pytest
from shiny import reactive

from app.modules.session_manager import make_audit_step
from app.modules.figure_notes import figure_audit_line
from app.modules.removal_facts import ROWS_AFTER, FigureFacts
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.home_harness import Home
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_kept_colours_home_export import AUDIT, _fresh_cache, home, trial_home, without_group_a, world_of  # noqa: F401
from utils.entity_words import EntityWords
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.viz_factory import VizFactory

WORDS = EntityWords("isolate", "isolates")
Y_COLUMN = "growth_index"


def facts(gone=0, fewer=0, before=20, why=""):
    return [FigureFacts("p", "sample_id", before, before - gone, tuple(f"g{i}" for i in range(gone)), tuple(f"f{i}" for i in range(fewer)), why)]


@pytest.mark.parametrize("given, said", [
    (facts(3, 2), "They removed 3 of 20 isolates; 2 more have fewer rows."),
    (facts(3, 1), "They removed 3 of 20 isolates; 1 more has fewer rows."),
    (facts(3), "They removed 3 of 20 isolates."),
    (facts(0, 2), "They removed none of the 20 isolates; 2 have fewer rows."),
    (facts(), "They removed none of the 20 isolates."),
    (facts(1, before=1), "They removed 1 of 1 isolate."),
])
def test_the_line_names_who_is_gone_and_apart_who_has_fewer_rows(given, said):
    assert figure_audit_line("p", ["filter_row", "drop_column"], 0, given, WORDS) == f"2 audit steps change this figure. {said}"


def test_a_count_that_cannot_be_made_says_why_and_gives_no_number():
    for every, why in ((facts(why=ROWS_AFTER), "a later step can take rows out"), (None, "the count failed inside the app"), ([], "the count failed inside the app")):
        line = figure_audit_line("p", ["exclusion_row"], 0, every, WORDS)
        assert line.startswith("1 audit step changes this figure. The app cannot tell how many isolates it removed: ") and why in line, line
        assert not re.search(r"removed \d|none of", line)


def test_steps_that_remove_no_row_say_so_and_no_step_says_nothing():
    assert figure_audit_line("p", ["drop_column"], 1, None, WORDS) == "2 audit steps change this figure. None of them removes rows."
    assert figure_audit_line("p", ["drop_column"], 0, None, WORDS) == "1 audit step changes this figure. It removes no rows."
    assert figure_audit_line("p", ["filter_row"], 0, facts(1), WORDS) == "1 audit step changes this figure. It removed 1 of 20 isolates."
    assert figure_audit_line("p", [], 0, None, WORDS) is None


def facts_of(h, output):
    with reactive.isolate():
        return str(h.outputs[output]())


def exported(world, monkeypatch, nodes):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    bundle = zipfile.ZipFile(io.BytesIO(yielded[0]))
    names = bundle.namelist()
    return (bundle.read(next(n for n in names if n.endswith("/report.qmd"))).decode(),
            bundle.read(next(n for n in names if n.endswith("/p_table_notes.txt"))).decode())


def test_home_the_report_and_the_notes_file_say_the_same_line_with_numbers_only(tmp_path, monkeypatch):
    h = home(tmp_path / "home", monkeypatch, [without_group_a()])
    h.plot("p_table")
    shown = facts_of(h, "plot_facts_p_table")
    line = re.search(r"1 audit step changes this figure\.[^<]+", shown).group(0)
    # the table of the recipe keeps s1 to s4 (score <= 4); group A is s1 and s2
    assert line == "1 audit step changes this figure. It removed 2 of 4 entities."
    report, notes = exported(world_of(tmp_path / "export"), monkeypatch, [without_group_a()])
    assert line in report.replace("\\", ""), report
    assert f"- {line}" in notes, notes
    assert not re.search(r"\bs[1-5]\b", line)


def test_no_step_no_line_and_a_step_taken_back_leaves_none(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [without_group_a()])
    h.plot("p_table")
    assert "changes this figure" in facts_of(h, "plot_facts_p_table")
    with reactive.isolate():
        h.home_state.set({"audit_pipeline": [], "audit_saves_count": 0})      # the bin
    h.plot("p_table")
    assert "changes this figure" not in facts_of(h, "plot_facts_p_table")


def test_the_original_pane_has_no_audit_line_and_a_trial_has_none_at_all(tmp_path, monkeypatch):
    applied = make_audit_step("filter_row", {"column": "score", "op": "le", "value": 3, "na": "keep"}, reason="low scores", place="T1:T", started_from="subtab_p_table")
    h = trial_home(tmp_path, monkeypatch, [applied])
    h.plot("p_table")
    for output in ("plot_facts_p_table", "plot_facts_p_table_cmp_base"):
        assert "changes this figure" not in facts_of(h, output)


def test_the_original_pane_of_an_audited_figure_has_no_audit_line(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [without_group_a()])
    with reactive.isolate():
        h.outputs["plot_group_p_table_cmp_base"]()
    assert "changes this figure" not in facts_of(h, "plot_facts_p_table_cmp_base")


def test_a_figure_that_cannot_be_drawn_keeps_its_audit_line_under_it(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [without_group_a()])
    h.factory.render.side_effect = ValueError("no such mark")
    with reactive.isolate():
        h.outputs["plot_group_p_table"]()
        h.outputs["plot_group_p_table_cmp_base"]()
    assert "changes this figure" in facts_of(h, "plot_facts_p_table")
    facts_of(h, "plot_facts_p_table_cmp_base")


def test_a_plot_the_open_recipe_no_longer_names_draws_nothing_and_raises_nothing(tmp_path, monkeypatch):
    """The cell of the recipe before is still on the page while the new one opens."""
    h = home(tmp_path, monkeypatch, [])
    for group in h.cfg.raw_config["analysis_groups"].values():
        group["plots"].pop("p_table", None)
    h.cfg.raw_config.get("plots", {}).pop("p_table", None)      # the loader's flat copy
    for pane in ("", "_cmp_base"):
        with reactive.isolate():
            figure = h.outputs[f"plot_group_p_table{pane}"]()
        assert figure is None or not figure.axes
        assert "<li" not in facts_of(h, f"plot_facts_p_table{pane}")


def test_home_says_under_the_figure_the_rows_not_drawn_and_the_groups_left_grey(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [])
    real = VizFactory()

    def draw(lf, recipe_dict, plot_id, **kw):
        recipe_dict["plots"][plot_id]["layers"] = [{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_fill_manual", "params": {"values": ["red"]}},
                                                   {"name": "plotnine_scale_color_manual", "params": {"values": ["red"]}}]
        recipe_dict["plots"][plot_id]["mapping"] = {"x": "group", "y": "gap", "color": "group"}
        return real.render(lf.with_columns(gap=pl.when(pl.col("group") == "A").then(None).otherwise(1.0)), recipe_dict, plot_id, **kw)

    h.factory.render.side_effect = draw
    with reactive.isolate():
        h.outputs["plot_group_p_table"]()
    said = facts_of(h, "plot_facts_p_table")
    assert "not drawn" in said and "no value in the column gap" in said, said
    assert "Shown in grey, because the list of colours is too short" in said, said
    assert "Plot 'p_table'" not in said and "Suggestion" not in said, said


def test_the_gallery_keeps_the_sentence_about_rows_not_drawn_beside_the_picture_key_without_changing_the_key(tmp_path, monkeypatch):
    import shutil
    from pathlib import Path

    from app.modules.gallery_examples import render_example
    from viz_gallery.picture_key import picture_key_parts, picture_status, stored_rows_lines, write_picture_key

    folder = tmp_path / "assets" / "gallery_data" / "point_simple"
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "gallery_data" / "point_simple", folder)
    monkeypatch.chdir(tmp_path)     # the app reads data only inside its project folder
    data = folder / "example_data.tsv"
    rows = data.read_text().splitlines()
    names = rows[0].split("\t")
    first = rows[1].split("\t")
    first[names.index(Y_COLUMN)] = ""
    data.write_text("\n".join([rows[0], "\t".join(first), *rows[2:]]) + "\n")
    said: list = []
    render_example(folder, tmp_path / "work", tmp_path / "p.png", rows_to=said)
    assert len(said) == 1 and "1 of" in said[0] and f"no value in the column {Y_COLUMN}" in said[0], said
    parts = picture_key_parts(folder)
    write_picture_key(folder, parts, said)
    assert stored_rows_lines(folder) == said and picture_status(folder)[0]
    write_picture_key(folder, parts)
    assert stored_rows_lines(folder) == [] and "rows_not_drawn" not in (folder / "preview_plot.picture_key.json").read_text()


@pytest.mark.parametrize("pane, lines", [("", "plot_facts_p_table"), ("_cmp_base", "plot_facts_p_table_cmp_base")])
def test_in_compare_each_picture_is_tied_to_the_lines_of_its_own_pane(tmp_path, monkeypatch, pane, lines):
    h = Home(world_of(tmp_path), monkeypatch, view="T3", mode="audit", flags=(*AUDIT, "comparison_mode_enabled"), subtab="subtab_p_table",
             home_state={"audit_pipeline": [without_group_a()], "audit_saves_count": 0}, inputs={"audit_compare": True})
    with reactive.isolate():
        h.effects["_track_compare_input"]()
        cell = str(h.outputs["plot_cell_p_table"]())
    picture = cell.index(f'id="plot_group_p_table{pane}"')
    tied = cell.rindex("aria-describedby=", 0, picture)
    assert f'aria-describedby="plot_notes_p_table {lines}"' == cell[tied:cell.index('"', tied + 18) + 1], cell


def test_the_report_and_the_notes_file_keep_what_a_reader_must_know_about_grey_groups(tmp_path, monkeypatch):
    world = world_of(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    old = "mapping: {x: group, fill: group}"
    assert old in text
    at = text.index("layers:", text.index(old))
    end = text.index("\n", at)
    indent = text[text.rfind("\n", 0, at) + 1:at]
    recipe.write_text(text[:at] + "layers:\n" + f"{indent}  - {{name: plotnine_geom_bar}}\n" + f"{indent}  - {{name: plotnine_scale_fill_manual, params: {{values: [red]}}}}" + text[end:])
    clear_data_analysis_recipe_cache()
    report, notes = exported(world, monkeypatch, [])
    said = "Grey is also the colour of a missing value."
    for place, held in (("report", report.replace("\\", "")), ("notes", notes)):
        assert "Shown in grey, because the list of colours is too short: 'B'" in held, (place, held)
        assert said in held, (place, held)
        assert "Suggestion" not in held, (place, held)


def test_a_gallery_figure_without_rows_says_that_it_has_none_and_counts_no_rows(tmp_path, monkeypatch):
    import shutil
    from pathlib import Path

    from app.modules.gallery_examples import render_example
    from app.shared.plot_rows_line import no_row_line

    folder = tmp_path / "assets" / "gallery_data" / "point_simple"
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "gallery_data" / "point_simple", folder)
    monkeypatch.chdir(tmp_path)
    data = folder / "example_data.tsv"
    data.write_text(data.read_text().splitlines()[0] + "\n")
    said: list = []
    render_example(folder, tmp_path / "work", tmp_path / "p.png", rows_to=said)
    assert said == [no_row_line().text], said
