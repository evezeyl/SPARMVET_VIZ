"""The deployment that test_shiny_seed_places.py stages has an app folder of its own (W8-SEED-REGRESSION, 2026-12-03).

Why: a session keeps the copy of the template it was made with (W2, D-0958, D-0999). The staged deployment changes the written seed of the recipe, so an app folder shared with earlier runs
(`tmp/UI_TEST/user/`) may already hold a session of the same recipe and data with the seed of an older run, and HOME then runs that copy and shows another seed (seen: `seed 0` where the staged
recipe writes 123). The staged deployment must therefore never point at the shared folder.
"""
from pathlib import Path

import pytest
import yaml

from app.tests.test_shiny_seed_places import BRINGS_ITS_OWN, LOCAL, PIPELINE, REPO, staged_deployment


@pytest.mark.parametrize("deployment", [LOCAL, PIPELINE])
def test_the_staged_deployment_keeps_its_sessions_in_a_folder_of_its_own(deployment, tmp_path):
    staged = staged_deployment(deployment, 'position: "jitter", random_state: 123}', tmp_path)
    locations = yaml.safe_load(Path(staged).read_text())["locations"]
    user_data = Path(locations["user_data"])
    assert user_data.is_absolute() and tmp_path in user_data.parents, user_data
    shared = yaml.safe_load((REPO / deployment).read_text())["locations"]["user_data"]
    assert user_data.resolve() != (REPO / shared).resolve(), "the staged deployment shares the app folder of earlier runs"
    assert Path(locations["data_analysis_recipes"]).parent == tmp_path, "the recipes are the staged copy"


def test_two_staged_deployments_do_not_share_an_app_folder(tmp_path):
    first = staged_deployment(LOCAL, 'position: "jitter", random_state: 1}', tmp_path / "a")
    second = staged_deployment(LOCAL, 'position: "jitter", random_state: 2}', tmp_path / "b")
    folders = [yaml.safe_load(Path(p).read_text())["locations"]["user_data"] for p in (first, second)]
    assert folders[0] != folders[1]


def _problems_of_staged(deployment_file: str) -> list[str]:
    from app.shared.gate import validate_data_analysis_recipe
    recipes = Path(yaml.safe_load(Path(deployment_file).read_text())["locations"]["data_analysis_recipes"])
    return [str(p) for p in validate_data_analysis_recipe(recipes / "1_test_data_ST22_dummy.yaml", name_check=None)]


def test_the_exact_layer_with_no_seed_written_is_refused_with_a_plain_message(tmp_path):
    """D-1603, D-1632: the same exact layer that the browser test used to stage with no seed does not pass the gate, and says what to write."""
    problems = _problems_of_staged(staged_deployment(LOCAL, 'position: "jitter"}', tmp_path))
    seed = [p for p in problems if "random_state is not written" in p]
    assert len(seed) == 1 and "write random_state: 0" in seed[0] and "plot_defaults" in seed[0], problems


def test_the_ways_to_have_a_seed_pass_the_gate(tmp_path):
    """The three staged forms the browser test uses: a number on the layer, the modified jitter that brings its own, a seed in plot_defaults (D-1633)."""
    for name, args in (("layer", (LOCAL, 'position: "jitter", random_state: 123}')),
                       ("modif", (LOCAL, BRINGS_ITS_OWN)),
                       ("defaults", (LOCAL, 'position: "jitter"}'))):
        folder = tmp_path / name
        folder.mkdir()
        problems = _problems_of_staged(staged_deployment(*args, folder, recipe_seed=5 if name == "defaults" else None))
        assert not [p for p in problems if "seed" in p], (name, problems)
