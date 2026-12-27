"""BLUEPRINT is told how the names of a legend pair with the data; HOME is not (items 610, 675).

The draft is the small messy recipe of the BLUEPRINT tests with a label layer: its plot shows the groups A and C, the recipe names `a` (almost a value) and
`Z` (no value).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_name_advice.py -q

# @deps
# consumes: app/blueprint/preview_service.py, app/blueprint/screen_model.py, app/shared/build.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import matplotlib.pyplot as plt

from app.blueprint.preview_service import Drawn, PreviewFailed, PreviewService
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.app_root import FOLDERS
from app.shared.build import draw_plot
from app.tests.blueprint_recipe_fixture import CLEAN, recipe_text
from app.tests.test_blueprint_preview_service import _fresh_cache, quiet, session_of  # noqa: F401 - the fixture is used by name
from utils.example_data import example_data_text

BARE = "          - name: plotnine_geom_bar\n            params: {}\n"
NAMED = BARE + "          - name: plotnine_scale_x_discrete\n            params: {labels: {a: Alpha, Z: Zed}}\n"


def draft(tmp_path, layers: str = NAMED):
    session = session_of(tmp_path, CLEAN)
    text = session.recipe_file.read_text(encoding="utf-8")
    assert BARE in text
    session.recipe_file.write_text(text.replace(BARE, layers), encoding="utf-8")
    return session


def test_the_preview_gives_the_full_comparison_and_the_near_miss_apart(tmp_path):
    drawn = quiet(PreviewService(draft(tmp_path)).draw, "p")
    assert isinstance(drawn, Drawn), drawn
    assert len(drawn.warnings) == 1 and "the recipe gives a label for 'a' but the data writes 'A'" in drawn.warnings[0]
    [advice] = drawn.name_advices
    assert advice.layer == "layer 2 (plotnine_scale_x_discrete)"
    assert "'a' (the data writes 'A'), 'Z'" in advice.text and "written as they are: 'A', 'C'" in advice.text
    plt.close(drawn.figure)


def test_the_warnings_home_reads_never_hold_the_comparison(tmp_path):
    """HOME and the export ask `draw_plot` for warnings only: the comparison is another list, which they never ask for."""
    session = draft(tmp_path, BARE + "          - name: plotnine_scale_x_discrete\n            params: {labels: {A: Alpha, Z: Zed}}\n")
    service = PreviewService(session)
    drawn = quiet(service.draw, "p")
    assert drawn.warnings == () and len(drawn.name_advices) == 1
    plt.close(drawn.figure)
    loaded, keys = service._state()
    table, _ = service._tier(loaded, keys, "c_final", 3).full()
    warnings: list = []
    plt.close(quiet(draw_plot, service.plot_engines, loaded.raw, "p", table, warnings_to=warnings))
    assert warnings == []


def test_without_data_the_screen_knows_that_names_were_not_compared(tmp_path):
    session = draft(tmp_path)
    session.example_data_file.write_text(example_data_text("messy", {"T": "data/T.tsv"}))      # no file for the metadata
    model = ScreenModel(session, BlueprintSettings(tmp_path / "app" / FOLDERS["blueprint"]))
    assert isinstance(quiet(model.draw, "p"), PreviewFailed)
    assert model.gives_names("p") is True


def test_a_plot_without_names_has_nothing_to_compare(tmp_path):
    model = ScreenModel(draft(tmp_path, BARE), BlueprintSettings(tmp_path / "app" / FOLDERS["blueprint"]))
    assert model.gives_names("p") is False
