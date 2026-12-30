"""The limit on the data files an example-data list or a pipeline names, in the app (D-1596; the judge itself: `libs/utils/tests/test_data_folders.py`).

Stated before the run:
- the bootloader builds the allowed folders ONCE from the resolved deployment: the project folder, each existing `locations` folder, and the folder of the pipeline data file, named by
  the deployment key or the variable; no new key;
- HOME's reader (`DataOrchestrator`) is handed them: a listed file outside them waits with the plain line that names it and what the user can do (words PROVISIONAL); inside it is read;
- a recipe or an example-data list cannot widen them;
- sessions, imported bundles and BLUEPRINT sessions read their own copies and still open when the original file lies in no allowed folder;
- every example-data list that ships (except the private one of the maintainer's own recipe, which is not judged here) is accepted by the app's folders.

Mutation index (made once, the named tests failed): A1 `folders_from` leaves out the folder of the pipeline data file -> test_the_pipeline_folder_counts_by_key_and_by_variable and
test_the_pipeline_file_is_judged_by_the_same_folders is unaffected (it hands the folders itself); the judge always True (M1 of `libs/utils/tests/test_data_folders.py`) fails 11 tests there.
Not testable on Linux: a real Windows drive or network path (`libs/utils/tests/test_data_folders.py` judges the texts with PureWindowsPath).
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from app.modules.import_switch import Uploads
from app.modules import example_data_use as edu
from app.modules import pipeline_data as pd
from app.modules.orchestrator import DataOrchestrator
from app.src.bootloader import Bootloader
from app.tests.test_bootloader_launch import _deployment
from utils.example_data import example_data_file_of, read_example_data

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = "app_surveillance"       # the maintainer's own recipe: not read, not judged here


@pytest.fixture
def boot(tmp_path, monkeypatch):
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE", pd.PIPELINE_DATA_ENV):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(ROOT)

    def make(**extra):
        dep, root = _deployment(tmp_path, default_app_features="qa", **extra)
        monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
        return Bootloader(), root
    return make


def _real(folders):
    return {os.path.realpath(f) for f in folders}


def test_the_folders_are_built_once_from_the_deployment_and_name_no_new_key(boot):
    b, root = boot()
    got = _real(b.allowed_data_folders)
    assert os.path.realpath(ROOT) in got                                           # the project folder
    for key in ("data_analysis_recipes", "user_data", "gallery"):                   # each existing `locations` key
        assert os.path.realpath(root / key) in got, key
    assert len(got) == 4                                                           # nothing else: no pipeline file here


def test_the_pipeline_folder_counts_by_key_and_by_variable(boot, tmp_path, monkeypatch):
    handoff = tmp_path / "handoff_place"
    handoff.mkdir()
    b, _ = boot(pipeline_data=str(handoff / "p.yaml"))
    assert os.path.realpath(handoff) in _real(b.allowed_data_folders)
    other = tmp_path / "by_variable"
    other.mkdir()
    monkeypatch.setenv(pd.PIPELINE_DATA_ENV, str(other / "q.yaml"))
    b2 = Bootloader()
    assert os.path.realpath(other) in _real(b2.allowed_data_folders) and os.path.realpath(handoff) not in _real(b2.allowed_data_folders)


def _world(base: Path, listing_path: str):
    (base / "recipes").mkdir(parents=True)
    (base / "recipes" / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    example_data_file_of(base / "recipes" / "tpl.yaml").write_text(f"recipe_id: tpl\ntables:\n  A:\n    path: {listing_path}\n", encoding="utf-8")
    return base / "recipes"


def test_home_reader_waits_with_the_plain_line_for_a_file_outside_and_reads_one_inside(tmp_path):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "a.tsv").write_text("sample_id\tv\n1\t2\n", encoding="utf-8")
    recipes = _world(tmp_path / "w", str(outside / "a.tsv"))
    view = DataOrchestrator(recipes)
    assert view.locate_dataset_file("tpl", "A", {}) is None
    reason = view.no_file_reason("tpl", "A")
    assert str(outside / "a.tsv") in reason and "lies outside the folders this app may read" in reason and "Suggestion:" in reason
    allowed = DataOrchestrator(recipes, allowed_data_folders=(outside,))
    assert allowed.locate_dataset_file("tpl", "A", {}) is not None


def test_the_list_and_the_recipe_cannot_widen_the_folders(tmp_path):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "a.tsv").write_text("x\n", encoding="utf-8")
    recipes = _world(tmp_path / "w", str(outside / "a.tsv"))
    listing = example_data_file_of(recipes / "tpl.yaml")
    listing.write_text(listing.read_text() + f"locations: {{user_data: {outside}}}\nproject_root: {outside}\nallowed_data_folders: [{outside}]\n", encoding="utf-8")
    (recipes / "tpl.yaml").write_text(f"id: tpl\nproject_root: {outside}\nlocations: {{user_data: {outside}}}\n", encoding="utf-8")
    assert DataOrchestrator(recipes).locate_dataset_file("tpl", "A", {}) is None


def test_a_session_copy_is_read_after_the_original_left_the_allowed_folders(tmp_path):
    """A session reads its own copy, never the list: taking the example data copies a file that was allowed; then the original moves out and the session still opens."""
    project = tmp_path / "proj"
    recipes = _world(project, "../data/a.tsv")
    (project / "data").mkdir()
    (project / "data" / "a.tsv").write_text("sample_id\tv\n1\t2\n", encoding="utf-8")
    view = DataOrchestrator(recipes, intake_dir=tmp_path / "intake", allowed_data_folders=(project,))
    taken = edu.take_example_data(view, "tpl")
    assert set(taken.imported) == {"A"} and not taken.not_imported
    shutil.rmtree(project / "data")                                                # the original is gone and the folder is no longer one that holds it
    reopened = DataOrchestrator(recipes, intake_dir=tmp_path / "intake", allowed_data_folders=(tmp_path / "nowhere",))
    reopened.set_session_files("tpl", taken.imported)
    found = reopened.locate_dataset_file("tpl", "A", {})
    assert found is not None and Path(found).is_file()


def test_a_copy_of_a_listed_file_outside_is_not_made(tmp_path):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "a.tsv").write_text("x\n", encoding="utf-8")
    view = DataOrchestrator(_world(tmp_path / "w", str(outside / "a.tsv")), intake_dir=tmp_path / "intake")
    taken = edu.take_example_data(view, "tpl")
    assert not taken.imported and "lies outside" in taken.not_imported["A"]
    assert not (tmp_path / "intake").exists() or not any((tmp_path / "intake").rglob("*.tsv"))


def test_the_pipeline_file_is_judged_by_the_same_folders(tmp_path):
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "a.tsv").write_text("x\n", encoding="utf-8")
    recipes = _world(tmp_path / "w", "unused.tsv")
    pipeline = tmp_path / "handoff" / "p.yaml"
    pipeline.parent.mkdir()
    pipeline.write_text(f"recipe_id: tpl\ntables:\n  A:\n    path: {outside / 'a.tsv'}\n", encoding="utf-8")
    refused = DataOrchestrator(recipes, pipeline_data=pipeline, example_base=tmp_path / "w").pipeline_data_of("tpl")
    assert not refused.entries["A"].usable and "lies outside" in refused.entries["A"].problem
    ok = DataOrchestrator(recipes, pipeline_data=pipeline, example_base=tmp_path / "w", allowed_data_folders=(outside,)).pipeline_data_of("tpl")
    assert ok.entries["A"].usable


def test_every_shipped_example_data_list_is_accepted_by_the_folders_of_the_app(monkeypatch):
    monkeypatch.chdir(ROOT)
    checked = 0
    for folder in ("testing", "app", "assets", "config"):
        for file in sorted((ROOT / folder).rglob("*.data.yaml")):
            if file.name.startswith(PRIVATE) or "node_modules" in file.parts:
                continue
            import yaml
            raw = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
            if not isinstance(raw, dict) or "recipe_id" not in raw:
                continue
            for table, entry in read_example_data(file, str(raw["recipe_id"]), None).entries.items():
                assert "lies outside" not in (entry.problem or ""), (str(file), table, entry.problem)
                checked += 1
    assert checked > 30


def test_the_folder_the_app_is_started_from_is_not_allowed(boot, tmp_path, monkeypatch):
    """Started from the home folder (or any parent), the app still allows only its own folder, the deployment's folders and the pipeline folder (D-1596)."""
    b, root = boot()
    home = tmp_path / "home"
    (home / "mine").mkdir()
    (home / "mine" / "x.tsv").write_text("x\n1\n", encoding="utf-8")
    monkeypatch.chdir(home)      # the app features are found from the folder of the app (`config/app_features`), so the bootloader above was made there; from here on the app runs "from the home folder"
    b2 = b
    got = _real(b2.allowed_data_folders)
    assert os.path.realpath(home) not in got and os.path.realpath(ROOT) in got
    recipes = tmp_path / "recipes_view"
    recipes.mkdir()
    (recipes / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    (recipes / "tpl.data.yaml").write_text(f"recipe_id: tpl\ntables:\n  A:\n    path: {home / 'mine' / 'x.tsv'}\n", encoding="utf-8")
    view = DataOrchestrator(recipes, allowed_data_folders=b2.allowed_data_folders)      # no `example_base` named: the working folder is not an allowed folder either
    assert "lies outside the folders this app may read" in view.no_file_reason("tpl", "A")


def test_the_refusal_names_data_import_only_when_the_app_has_it(tmp_path, monkeypatch):
    recipes = tmp_path / "recipes_view"
    recipes.mkdir()
    (recipes / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    (recipes / "tpl.data.yaml").write_text("recipe_id: tpl\ntables:\n  A:\n    path: /nowhere/at/all/x.tsv\n", encoding="utf-8")
    without = DataOrchestrator(recipes, allowed_data_folders=(recipes,)).no_file_reason("tpl", "A")
    with_import = DataOrchestrator(recipes, allowed_data_folders=(recipes,), uploads=Uploads(True, True)).no_file_reason("tpl", "A")
    assert "ask the person who runs this app to allow its folder" in without and "Data Import" not in without
    assert "load it with Data Import" in with_import and "deployment" not in with_import


def test_the_project_root_as_the_base_of_the_pipeline_paths_widens_no_folder(boot, tmp_path, monkeypatch):
    """D-1048 with D-1596: HOME's orchestrator, as `server.py` makes it, takes the deployment's `project_root` as the base of the pipeline file's paths. That folder is
    allowed already, so the folders are the same with and without the base, and a relative path that climbs out of them is still refused."""
    from app.src.server import new_home_orchestrator
    project = tmp_path / "project"
    project.mkdir()
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "a.tsv").write_text("x\n", encoding="utf-8")
    pipeline = tmp_path / "handoff" / "p.yaml"
    pipeline.parent.mkdir()
    pipeline.write_text("recipe_id: tpl\ntables:\n  A:\n    path: ../elsewhere/a.tsv\n", encoding="utf-8")
    b, root = boot(project_root=str(project), pipeline_data=str(pipeline))
    (root / "data_analysis_recipes" / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    view = new_home_orchestrator(b)
    assert view.example_base == project
    built = _real(b.allowed_data_folders)
    assert os.path.realpath(project) in built and _real(view._allowed()) == built
    entry = view.pipeline_data_of("tpl").entries["A"]
    assert not entry.usable and "lies outside" in entry.problem
