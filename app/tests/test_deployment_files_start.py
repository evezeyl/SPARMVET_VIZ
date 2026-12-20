"""Every shipped deployment file really starts the Bootloader (BP-S12C-DEPLOY-TEST; D-1144).

The older test (test_blueprint_folder_start_check.py) only calls the pure function on the `locations`
of each shipped file. Here each file is copied into tmp_path (every location and project_root
rewritten under tmp_path, so nothing is written into the repository) and the Bootloader is started.

MUTATION (made once, see the handoff): `blueprint_folder_inside_home` always returns a refusal text
-> test_every_shipped_deployment_file_starts fails for every file.
"""
import shutil
from pathlib import Path

import pytest
import yaml

from app.modules.app_root import app_folder
from app.src.bootloader import Bootloader
from app.tests.test_bootloader_launch import clean_launch_env  # noqa: F401  (autouse fixture: clean launch variables, empty home)

REPO = Path(__file__).resolve().parents[2]


def _shipped_files():
    files = sorted((REPO / "testing" / "deployments").glob("*.yaml")) + sorted((REPO / "config" / "deployment").glob("**/*.yaml"))
    chosen = []
    for f in files:
        locs = (yaml.safe_load(f.read_text()) or {}).get("locations") or {}
        if "user_data" in locs and "data_analysis_recipes" in locs:
            chosen.append(f)
    return chosen


SHIPPED = _shipped_files()


def _root_names(source):
    """The top-level names in the project root that the shipped file's locations point to (names only)."""
    locs = (yaml.safe_load(source.read_text()) or {}).get("locations") or {}
    return {Path(v).parts[0] for v in locs.values() if isinstance(v, str) and v and not Path(v).is_absolute()}


def _present(names):
    """Which of these names exist in the project root now (existence only; contents are never read)."""
    return {n for n in names if (REPO / n).exists()}


def _copy_under(tmp_path, source, user_data_inside_recipes=False):
    """Copy a deployment file into tmp_path with project_root and every location rewritten under tmp_path.

    Returns (copy path, resolved user_data folder). A key in `locations` that is not a plain string
    is a setting this helper does not understand: the caller skips the file.
    """
    cfg = yaml.safe_load(source.read_text()) or {}
    root = tmp_path / "root"
    locs = cfg["locations"]
    new_locs = {}
    for key, value in locs.items():
        if not isinstance(value, str):
            pytest.skip(f"{source.name}: locations.{key} is not a plain path string, not copied (setting not understood)")
        new_locs[key] = str(root / key)
        shipped = REPO / value
        if key == "data_analysis_recipes" and shipped.is_dir():
            shutil.copytree(shipped, root / key)   # the recipes the file names must exist, as they do in the repository
        else:
            (root / key).mkdir(parents=True, exist_ok=True)
    if not (REPO / locs["data_analysis_recipes"]).is_dir() and (cfg.get("default_data_analysis_recipe") or cfg.get("listed_data_analysis_recipes")):
        pytest.skip(f"{source.name}: a template; it names a recipe that is not shipped (placeholder), so the real start refuses it by design")
    if user_data_inside_recipes:
        new_locs["user_data"] = str(root / "data_analysis_recipes" / "my_user_data")
    cfg["locations"] = new_locs
    if "project_root" in cfg:
        cfg["project_root"] = str(root)
    copy = tmp_path / source.name
    copy.write_text(yaml.safe_dump(cfg))
    return copy, Path(new_locs["user_data"])


def test_the_list_of_shipped_files_is_not_empty():
    assert len(SHIPPED) >= 1


@pytest.mark.parametrize("source", SHIPPED, ids=lambda p: p.name)
def test_every_shipped_deployment_file_starts(source, tmp_path, monkeypatch):
    monkeypatch.setenv("SPARMVET_APP_FEATURES", "qa")
    copy, user_data = _copy_under(tmp_path, source)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(copy))
    names = _root_names(source) | {"USER_DIRECTORY"}
    before = _present(names)
    try:
        b = Bootloader()
    except SystemExit as exc:
        pytest.fail(f"{source.name}: the Bootloader refused to start (exit {exc.code})")
    assert b.deployment_path == copy
    assert app_folder(user_data, "blueprint_sessions").is_dir()
    assert _present(names) == before, "the start made a folder in the project root that the deployment file names"


def test_a_copy_with_user_data_inside_the_recipe_folder_is_refused(tmp_path, monkeypatch, capsys):
    """Shows the test can see a refusal: the same copy, with the user folder moved inside the recipe folder."""
    monkeypatch.setenv("SPARMVET_APP_FEATURES", "qa")
    copy, user_data = _copy_under(tmp_path, SHIPPED[0], user_data_inside_recipes=True)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(copy))
    with pytest.raises(SystemExit):
        Bootloader()
    out = capsys.readouterr()
    assert "inside HOME's recipe folder" in out.out + out.err
    assert not user_data.exists(), "nothing is made before the refusal"
