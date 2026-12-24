"""BP-S12c (D-1144): the app refuses to start when the BLUEPRINT folder is inside HOME's recipe folder; beside it, it starts. Words PROVISIONAL.

MUTATION (made once, the named tests failed): `blueprint_folder_inside_home` returns "" always
-> test_a_user_directory_inside_the_recipe_folder_stops_the_start, test_the_sentence_names_both_folders.
"""
from pathlib import Path

import pytest
import yaml

from app.modules.app_root import app_folder, blueprint_folder_inside_home
from app.src.bootloader import Bootloader
from app.tests.test_bootloader_launch import clean_launch_env, _deployment  # noqa: F401  (the fixture and the writer of launch tests)


def test_the_sentence_names_both_folders(tmp_path):
    recipes = tmp_path / "recipes"
    sentence = blueprint_folder_inside_home(recipes / "mine", recipes)
    assert str((recipes / "mine").resolve() / "SPARMVET-VIZ_APP") in sentence and str(recipes.resolve()) in sentence
    assert sentence.count(".") >= 1 and "\n" not in sentence


def test_a_folder_beside_is_fine_and_so_is_a_parent_of_the_recipe_folder(tmp_path):
    assert blueprint_folder_inside_home(tmp_path / "user", tmp_path / "recipes") == ""
    assert blueprint_folder_inside_home(tmp_path, tmp_path / "recipes") == ""      # same parent, not inside
    assert blueprint_folder_inside_home(tmp_path / "userx", tmp_path / "user") == ""   # a name that only starts the same


def test_a_link_cannot_hide_it(tmp_path):
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    (tmp_path / "alias").symlink_to(recipes)
    assert blueprint_folder_inside_home(tmp_path / "alias", recipes) != ""


def test_a_user_directory_inside_the_recipe_folder_stops_the_start(tmp_path, monkeypatch, capsys):
    dep, root = _deployment(tmp_path, **{"default_app_features": "qa"})
    cfg = yaml.safe_load(dep.read_text())
    cfg["locations"]["user_data"] = str(root / "data_analysis_recipes" / "my_user_data")
    dep.write_text(yaml.safe_dump(cfg))
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    with pytest.raises(SystemExit):
        Bootloader()
    out = capsys.readouterr()
    text = out.out + out.err
    assert "inside HOME's recipe folder" in text
    assert "deployment_guide" not in text, "no page explains this: none is named"
    assert not (root / "data_analysis_recipes" / "my_user_data").exists(), "nothing is made before the refusal"


def test_a_user_directory_beside_the_recipe_folder_starts(tmp_path, monkeypatch):
    dep, root = _deployment(tmp_path, **{"default_app_features": "qa"})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert app_folder(root / "user_data", "blueprint_sessions").is_dir()
    assert b.deployment_path == dep


def test_every_shipped_deployment_passes_the_check():
    repo = Path(__file__).resolve().parents[2]
    files = sorted((repo / "testing" / "deployments").glob("*.yaml")) + sorted((repo / "config" / "deployment").glob("**/*.yaml"))
    checked = 0
    for f in files:
        locs = (yaml.safe_load(f.read_text()) or {}).get("locations") or {}
        if "user_data" in locs and "data_analysis_recipes" in locs:
            checked += 1
            assert blueprint_folder_inside_home((repo / locs["user_data"]), repo / locs["data_analysis_recipes"]) == "", f
    assert checked >= 1
