"""The folders, the address and the port that an environment variable sets (D-1096, D-1101), the lock of a folder, the removed location `raw_data` (D-1102) and the writable
recipes folder (D-1098). CONTAINER-PATHS-1.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_location_overrides.py -q
Break check (each makes at least one test below fail): in libs/utils/src/utils/location_overrides.py make apply_to_locations ignore the variable; drop the lock check; make an empty
variable count as set; in app/src/bootloader.py drop the call of _apply_location_overrides; in app/modules/renamed_keys.py delete the `raw_data` entry.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

from utils import location_overrides as lo
from app.src.bootloader import Bootloader
from utils.strict_yaml import include_loader

REPO = Path(__file__).resolve().parents[2]
SETTINGS = "settings file /x/sparmvet_settings.yaml"
FILE_LOCATIONS = {"user_data": "my_data/", "data_analysis_recipes": "recipes/", "gallery": "assets/gallery_data/"}


# ---- the pure rules ---------------------------------------------------------------------------------------------------------------------------------------------------

def test_a_variable_wins_over_the_settings_file_and_the_origin_says_so(tmp_path):
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": str(tmp_path / "mine")}, base=tmp_path)
    assert applied.locations["user_data"] == str(tmp_path / "mine")
    assert applied.origins["user_data"] == "environment variable SPARMVET_USER_DATA"
    assert applied.locations["data_analysis_recipes"] == "recipes/" and applied.origins["data_analysis_recipes"] == SETTINGS


def test_each_of_the_three_folders_has_its_own_variable(tmp_path):
    env = {"SPARMVET_USER_DATA": "/u", "SPARMVET_RECIPES_DIR": "/r", "SPARMVET_GALLERY_DIR": "/g"}
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, env, base=tmp_path)
    assert (applied.locations["user_data"], applied.locations["data_analysis_recipes"], applied.locations["gallery"]) == ("/u", "/r", "/g")


def test_an_empty_variable_counts_as_not_set(tmp_path):
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": "  ", "SPARMVET_RECIPES_DIR": ""}, base=tmp_path)
    assert applied.locations == FILE_LOCATIONS
    assert set(applied.origins.values()) == {SETTINGS}


def test_a_relative_path_of_a_variable_is_relative_to_the_folder_the_app_runs_from(tmp_path):
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_RECIPES_DIR": "mine/recipes"}, base=tmp_path)
    assert applied.locations["data_analysis_recipes"] == str(tmp_path / "mine" / "recipes")


def test_home_and_a_variable_in_the_value_are_expanded_and_an_unset_one_is_named(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", "/home/anna")
    monkeypatch.delenv("NOPE_VAR", raising=False)
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": "~/sparmvet"}, base=tmp_path)
    assert applied.locations["user_data"] == "/home/anna/sparmvet"
    with pytest.raises(lo.LocationOverrideError, match="NOPE_VAR"):
        lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": "/data/${NOPE_VAR}/x"}, base=tmp_path)


def test_a_locked_folder_refuses_its_variable_in_plain_words_and_the_others_still_work(tmp_path):
    with pytest.raises(lo.LocationOverrideError) as error:
        lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_GALLERY_DIR": "/g"}, locked=["gallery"], base=tmp_path)
    text = str(error.value)
    assert "SPARMVET_GALLERY_DIR" in text and "locks the folder gallery" in text and "locked_locations" in text and "Unset SPARMVET_GALLERY_DIR" in text
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": "/u"}, locked=["gallery"], base=tmp_path)
    assert applied.locations["user_data"] == "/u"


@pytest.mark.parametrize("key,variable", sorted(lo.LOCATION_VARIABLES.items()))
def test_each_of_the_three_folders_can_be_locked_not_only_the_optional_one(tmp_path, key, variable):
    """D-1118 (refines D-1101): the lock holds on user data, recipes and Gallery alike; the other two stay settable."""
    with pytest.raises(lo.LocationOverrideError, match=f"locks the folder {key}"):
        lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {variable: "/z"}, locked=[key], base=tmp_path)
    others = {k: v for k, v in lo.LOCATION_VARIABLES.items() if k != key}
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {v: f"/{k}" for k, v in others.items()}, locked=[key], base=tmp_path)
    assert applied.locations[key] == FILE_LOCATIONS[key] and all(applied.locations[k] == f"/{k}" for k in others)


def test_a_locked_folder_without_its_variable_is_untouched(tmp_path):
    assert lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {}, locked=["gallery"], base=tmp_path).locations == FILE_LOCATIONS


@pytest.mark.parametrize("value", ["gallery", {"gallery": True}, ["gallery", 3]])
def test_the_lock_must_be_a_list_of_names(value):
    with pytest.raises(lo.LocationOverrideError, match="must be a list"):
        lo.read_locked({"locked_locations": value}, "dep.yaml")


def test_the_lock_names_only_folders_a_variable_can_set():
    with pytest.raises(lo.LocationOverrideError, match="raw_data"):
        lo.read_locked({"locked_locations": ["gallery", "raw_data"]}, "dep.yaml")
    assert lo.read_locked({}, "dep.yaml") == [] and lo.read_locked({"locked_locations": ["gallery"]}, "dep.yaml") == ["gallery"]


def test_host_and_port_an_option_wins_over_the_variable_which_wins_over_the_default():
    env = {"SPARMVET_HOST": "0.0.0.0", "SPARMVET_PORT": "9001"}
    assert lo.resolve_host_port(None, None, {}, "127.0.0.1", 0) == ("127.0.0.1", "default", 0, "default")
    assert lo.resolve_host_port(None, None, env, "127.0.0.1", 0) == ("0.0.0.0", "environment variable SPARMVET_HOST", 9001, "environment variable SPARMVET_PORT")
    host, host_from, port, port_from = lo.resolve_host_port("127.0.0.1", 9100, env, "0.0.0.0", 8000)
    assert (host, port) == ("127.0.0.1", 9100) and "--host" in host_from and "--port" in port_from


def test_port_zero_from_the_variable_is_a_valid_choice_and_a_wrong_port_is_told_plainly():
    assert lo.resolve_host_port(None, None, {"SPARMVET_PORT": "0"}, "h", 8000)[2] == 0
    for bad in ("eighty", "70000", "-1", "8000.5"):
        with pytest.raises(lo.LocationOverrideError, match="SPARMVET_PORT|port"):
            lo.resolve_host_port(None, None, {"SPARMVET_PORT": bad}, "h", 8000)


def test_the_origin_lines_name_every_folder_the_address_and_the_port(tmp_path):
    applied = lo.apply_to_locations(FILE_LOCATIONS, SETTINGS, {"SPARMVET_USER_DATA": "/u"}, base=tmp_path)
    text = "\n".join(lo.origin_lines(applied, "0.0.0.0", "default", 8000, "default"))
    assert "/u   (from the environment variable SPARMVET_USER_DATA)" in text
    assert f"(from the {SETTINGS})" in text and "(from the default)" in text
    assert "The address it listens on" in text and "The port it listens on" in text and "8000" in text


# ---- the bootloader ---------------------------------------------------------------------------------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE", "SPARMVET_PIPELINE_DATA", *lo.LOCATION_VARIABLES.values()):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(REPO)


def _deployment(tmp_path, name="dep.yaml", locations=None, **extra):
    root = tmp_path / "base"
    paths = {}
    for key in ("data_analysis_recipes", "user_data", "gallery"):
        (root / key).mkdir(parents=True, exist_ok=True)
        paths[key] = str(root / key)
    body = {"deployment_type": "filesystem", "default_app_features": "qa", "locations": locations or paths, **extra}
    path = tmp_path / name
    path.write_text(yaml.safe_dump(body))
    return path, paths


def test_the_bootloader_uses_the_folder_of_the_variable_and_says_where_it_came_from(tmp_path, monkeypatch, capsys):
    dep, paths = _deployment(tmp_path)
    mine = tmp_path / "mine"
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.setenv("SPARMVET_USER_DATA", str(mine))
    boot = Bootloader()
    assert boot.get_location("user_data") == mine
    assert boot.get_location("gallery") == Path(paths["gallery"])
    assert boot.location_origins["user_data"] == "environment variable SPARMVET_USER_DATA"
    assert str(dep) in boot.location_origins["gallery"]
    assert (mine / "SPARMVET-VIZ_APP").is_dir(), "the app folder is built in the folder the variable names"
    out = capsys.readouterr().out
    assert f"folder user_data: {mine}   (from the environment variable SPARMVET_USER_DATA)" in out
    assert "(from the settings file" in out


def test_the_existence_check_of_a_required_folder_runs_on_the_final_path(tmp_path, monkeypatch):
    """A recipes folder named by the settings file that does not exist is no problem when the variable names one that does (the check must use the final path)."""
    dep, paths = _deployment(tmp_path, locations={"data_analysis_recipes": str(tmp_path / "missing"), "user_data": str(tmp_path / "u"), "gallery": str(tmp_path / "g")})
    (tmp_path / "g").mkdir()
    real = tmp_path / "real_recipes"
    real.mkdir()
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    with pytest.raises(SystemExit):
        Bootloader()
    monkeypatch.setenv("SPARMVET_RECIPES_DIR", str(real))
    assert Bootloader().get_location("data_analysis_recipes") == real
    monkeypatch.setenv("SPARMVET_RECIPES_DIR", str(tmp_path / "also_missing"))
    with pytest.raises(SystemExit):
        Bootloader()


def test_a_variable_for_a_locked_folder_stops_the_start_with_a_plain_sentence(tmp_path, monkeypatch, capsys):
    dep, _ = _deployment(tmp_path, locked_locations=["gallery"])
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.setenv("SPARMVET_GALLERY_DIR", str(tmp_path))
    with pytest.raises(SystemExit):
        Bootloader()
    err = capsys.readouterr().err
    assert "locks the folder gallery" in err and "SPARMVET_GALLERY_DIR" in err
    monkeypatch.delenv("SPARMVET_GALLERY_DIR")
    assert Bootloader().get_location("gallery")                      # the lock alone changes nothing


def test_the_bootloader_does_not_change_the_cached_deployment_of_an_earlier_start(tmp_path, monkeypatch):
    """The deployment dict is cached by file; a start with the variable must not leave its folder in the next start without it."""
    dep, paths = _deployment(tmp_path)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.setenv("SPARMVET_USER_DATA", str(tmp_path / "first"))
    assert Bootloader().get_location("user_data") == tmp_path / "first"
    monkeypatch.delenv("SPARMVET_USER_DATA")
    assert Bootloader().get_location("user_data") == Path(paths["user_data"])


# ---- raw_data is removed (D-1102) -------------------------------------------------------------------------------------------------------------------------------------

def test_a_settings_file_that_still_names_raw_data_is_refused_with_what_to_do(tmp_path, monkeypatch, capsys):
    dep, paths = _deployment(tmp_path, locations=None)
    body = yaml.safe_load(dep.read_text())
    body["locations"]["raw_data"] = str(tmp_path)
    dep.write_text(yaml.safe_dump(body))
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    with pytest.raises(SystemExit):
        Bootloader()
    err = capsys.readouterr().err
    assert "The location 'raw_data' was removed" in err and "delete this line" in err and "locations.raw_data" in err
    assert "Delete the line 'raw_data'" in err


def test_the_app_starts_without_a_raw_data_location(tmp_path, monkeypatch):
    dep, _ = _deployment(tmp_path)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    assert "raw_data" not in Bootloader().locations


def test_no_shipped_settings_or_deployment_file_names_raw_data():
    files = [*(REPO / "release").glob("*.yaml"), *(REPO / "release" / "examples").glob("*.yaml"), *(REPO / "testing" / "deployments").glob("*.yaml"),
             *(REPO / "config" / "deployment").glob("*/*.yaml")]
    assert files
    # an `!include` is kept as its name, not followed: release/app_features_release.yaml is globbed too, and its includes are written for the folder the build copies it to
    loader = include_loader(lambda held, node: held.construct_scalar(node), yaml.SafeLoader)
    locations = {str(f.relative_to(REPO)): (yaml.load(f.read_text(encoding="utf-8"), Loader=loader) or {}).get("locations") or {} for f in files}
    assert all(isinstance(held, dict) for held in locations.values()), locations      # an included block of folders would not be looked into
    assert [name for name, held in locations.items() if "raw_data" in held] == []


# ---- the recipes folder must be writable (D-1098) ---------------------------------------------------------------------------------------------------------------------

def _import_launch():
    sys.path.insert(0, str(REPO / "release"))
    try:
        import launch
        return launch
    finally:
        sys.path.remove(str(REPO / "release"))


def test_the_start_stops_when_the_recipes_folder_cannot_be_written(tmp_path):
    launch = _import_launch()
    blocker = tmp_path / "recipes_is_a_file"
    blocker.write_text("x")
    problem = launch.check_writable(blocker / "sub", launch.recipes_advice())
    assert problem and "cannot write" in problem and "SPARMVET_RECIPES_DIR" in problem and "data_analysis_recipes" in problem
    assert launch.check_writable(tmp_path / "fine", launch.recipes_advice()) is None
