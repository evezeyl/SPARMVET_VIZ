"""`plot_limits:` of the deployment file: the limits of a plot that depend on the computer (FOR_EVE item 429; key names PROVISIONAL).

# @deps
# consumes: app/modules/plot_limits.py, app/src/bootloader.py (get_plot_limits), app/shared/engines.py, app/shared/build.py (draw_plot), app/handlers/export_handlers.py
# doc: docs/deployment/deployment_guide.qmd
# @end_deps
"""
import io
import re
import zipfile
from pathlib import Path

import pytest
import yaml
from utils.errors import VisualizationError
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from viz_factory.plot_size import KINDS

from app.modules.plot_limits import plot_limits_from
from app.shared.build import draw_plot
from app.shared.engines import PlotEngines
from app.src.bootloader import Bootloader
from app.tests import test_export_download_path as export_path
from app.tests.test_bootloader_launch import _deployment, clean_launch_env  # noqa: F401  (the writer and the fixture of the launch tests)
from app.tests.test_cache_chain import World

REPO = Path(__file__).resolve().parents[2]


# --- the key ----------------------------------------------------------------------------------------------------------------
def test_a_missing_key_keeps_the_default_of_the_library():
    assert plot_limits_from({}) == plot_limits_from({"plot_limits": None}) == plot_limits_from({"plot_limits": {}}) == {}


def test_a_written_number_is_the_limit_of_its_kind():
    assert plot_limits_from({"plot_limits": {"density_rows": 80_000}}) == {"density rows": 80_000}


@pytest.mark.parametrize("value", ["many", "50000", 0, -1, 2.5, True, None])
def test_a_value_that_is_no_whole_number_above_0_is_refused_naming_the_key(value):
    with pytest.raises(ValueError) as caught:
        plot_limits_from({"plot_limits": {"density_rows": value}}, "/x/dep.yaml")
    text = str(caught.value)
    assert "plot_limits.density_rows" in text and "/x/dep.yaml" in text and "whole number above 0" in text and "\n" not in text


@pytest.mark.parametrize("block", [{"density_row": 5}, {"histogram_bins": 5}, [5], 5])
def test_an_unknown_key_or_no_block_is_refused(block):
    with pytest.raises(ValueError, match="density_rows"):
        plot_limits_from({"plot_limits": block})


# --- the start ----------------------------------------------------------------------------------------------------------------
def test_the_app_does_not_start_with_a_wrong_value_and_says_which(tmp_path, monkeypatch, capsys):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", plot_limits={"density_rows": "many"})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    with pytest.raises(SystemExit):
        Bootloader()
    told = capsys.readouterr()
    assert "plot_limits.density_rows" in told.out + told.err and "'many'" in told.out + told.err


def test_the_app_starts_with_a_right_value_and_hands_it_on(tmp_path, monkeypatch):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", plot_limits={"density_rows": 7})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    assert Bootloader().get_plot_limits() == {"density rows": 7}


def test_the_numbers_of_the_template_are_the_defaults_and_every_key_is_in_it():
    template = (REPO / "config/deployment/templates/deployment_template.yaml").read_text()
    keys = [kind.setting for kind in KINDS.values()]
    wanted = re.compile(rf"# (plot_limits:$|  ({'|'.join(keys)}):)")
    block = yaml.safe_load("\n".join(line.removeprefix("# ") for line in template.splitlines() if wanted.match(line)))
    assert block == {"plot_limits": {kind.setting: kind.most for kind in KINDS.values()}}


@pytest.mark.parametrize("name", KINDS)
def test_the_guide_names_every_key_with_its_default(name):
    kind = KINDS[name]
    guide = (REPO / "docs/deployment/deployment_guide.qmd").read_text()
    assert f"| `plot_limits.{kind.setting}` | {kind.most:,} |".replace(",", " ") in guide


@pytest.mark.parametrize("name", KINDS)
def test_every_kind_can_be_set_in_the_deployment_file(name):
    assert plot_limits_from({"plot_limits": {KINDS[name].setting: 7}}) == {name: 7}


# --- the same number everywhere -----------------------------------------------------------------------------------------------
@pytest.fixture
def density_world(tmp_path):
    clear_data_analysis_recipe_cache()
    world = World(tmp_path)
    world.write_data("sample_id\tgroup\n" + "".join(f"s{number}\t{number * 1.5}\n" for number in range(6)))
    world.write_data_analysis_recipe(group_type="Float64")
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("plotnine_geom_bar", "plotnine_geom_density"))
    clear_data_analysis_recipe_cache()
    yield world
    clear_data_analysis_recipe_cache()


def _drawn_or_said(world, engines) -> str:
    """What HOME, the opening and the preview of BLUEPRINT get: they draw with this one function."""
    raw = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").config.raw_config
    table = world.orch.materialize_tier1("tiny", "C", world.anchor, keys=world.orch.compute_data_analysis_recipe_keys("tiny"))
    try:
        draw_plot(engines, raw, "p", table)
    except VisualizationError as error:
        return str(error)
    return "drawn"


@pytest.mark.parametrize("most, refused", [(5, True), (6, False), (None, False)])
def test_home_and_the_export_use_the_number_of_the_deployment_and_say_the_same(density_world, monkeypatch, most, refused):
    limits = plot_limits_from({"plot_limits": {"density_rows": most}} if most else {})
    said = _drawn_or_said(density_world, PlotEngines(plot_limits=limits))
    assert (said != "drawn") == refused and ("has 6 rows" in said and "draws at most 5" in said) == refused

    monkeypatch.setattr(export_path, "PlotEngines", lambda: PlotEngines(plot_limits=limits))
    keys = density_world.orch.compute_data_analysis_recipe_keys("tiny")
    bundle = zipfile.ZipFile(io.BytesIO(export_path._run(export_path._download_function(density_world, keys, [], monkeypatch))[0]))
    names = bundle.namelist()
    assert any(name.endswith("/plots/p_ERROR.txt") for name in names) == refused
    assert any(name.endswith("/plots/p.png") for name in names) != refused
    if refused:
        stub = next(bundle.read(name).decode() for name in names if name.endswith("/plots/p_ERROR.txt"))
        report = next(bundle.read(name).decode() for name in names if name.endswith("report.qmd"))
        assert said in stub and "This plot was not drawn." in report and "draws at most 5" in report


def test_the_app_builds_its_engines_with_the_number_of_the_deployment():
    """One object for HOME, the export, the opening and BLUEPRINT (`server.py`)."""
    source = (REPO / "app/src/server.py").read_text()
    assert source.count("PlotEngines(") == 1 and "plot_limits=bootloader.get_plot_limits()" in source
