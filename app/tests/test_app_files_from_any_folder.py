"""The app finds the files that belong to it (style sheet, palettes, app features, the development settings) in its own folder, whatever folder it is started from.

# @deps
# consumes: app/src/bootloader.py (app_file, NEEDED_APP_FILES, TOLD_APP_FILES, set_app_features, get_palettes, get_theme_css_path), app/src/ui.py, app/handlers/export_handlers.py (build_export_provenance)
# @end_deps

Why it matters: the files were looked for in the folder the app was started from. Without a palette file there, a figure was drawn in other colours and nobody was told; with another
file of the same name there, that other file was used.

Every start below is made from a folder that holds other files of the same names, so a file taken from the wrong place is seen in the result and not only as a missing file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_app_files_from_any_folder.py -q
"""
import datetime
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import app.src.bootloader as bootloader_module
from app.handlers.export_handlers import build_export_provenance
from app.src.bootloader import Bootloader
from app.tests.subprocess_env import app_env
from viz_gallery.gallery_manager import GalleryManager
from app.tests.test_bootloader_launch import _deployment, clean_launch_env  # noqa: F401  (autouse fixture: clean launch variables, empty home)

REPO = Path(__file__).resolve().parents[2]
SHIPPED_PALETTES = yaml.safe_load((REPO / "config/palettes.yaml").read_text(encoding="utf-8"))["palettes"]
WRONG_COLOUR = "#010203"
WRONG_SHEET = ".wrong-start-folder { color: #010203; }"
OWN_SHEET = ".own-sheet-of-the-deployment { color: #345beb; }"


@pytest.fixture
def elsewhere(tmp_path, monkeypatch):
    """A folder that is not the app's and holds other files under the names of the app's files; the process is moved there."""
    folder = tmp_path / "elsewhere"
    for name, text in {
        "config/ui/theme.css": WRONG_SHEET,
        "config/palettes.yaml": yaml.safe_dump({"palettes": {name: [WRONG_COLOUR] for name in SHIPPED_PALETTES}}),
        "config/app_features/qa.yaml": "flags: {}\n",
        "config/app_features/developer.yaml": "flags: {}\n",
        "testing/deployments/local.yaml": "deployment_type: filesystem\nlocations: {}\n",
    }.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    monkeypatch.chdir(folder)
    return folder


def _without(monkeypatch, tmp_path, *names):
    """The app as if these files of its own were not there."""
    real = bootloader_module.app_file
    monkeypatch.setattr(bootloader_module, "app_file", lambda name: tmp_path / "gone" / name if name in names else real(name))


def _named(tmp_path, monkeypatch, **extra):
    """Start with a deployment file named by the variable, under the `qa` app features."""
    deployment, _ = _deployment(tmp_path, **{"default_app_features": "qa", **extra})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    return Bootloader()


def _page(folder, environment) -> str:
    """Start the real app from `folder`, ask for its page, stop it, and give the page."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = folder / "start.log"
    with open(log, "w", encoding="utf-8") as out:
        process = subprocess.Popen([sys.executable, "-m", "shiny", "run", str(REPO / "app/src/main.py"), "--port", str(port)], cwd=folder, env=environment, stdout=out, stderr=out)
        try:
            limit = time.monotonic() + 120
            while time.monotonic() < limit and process.poll() is None:
                try:
                    return urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10).read().decode("utf-8")
                except (urllib.error.URLError, OSError):
                    time.sleep(0.5)
            pytest.fail(f"the app did not give its page from {folder}:\n{log.read_text(encoding='utf-8')[-3000:]}")
        finally:
            process.terminate()
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


# ---- the real app, started from another folder -------------------------------------------------------------------------------------------------------------------

def _first_rule_of_the_apps_sheet() -> str:
    line = next(l for l in (REPO / "config/ui/theme.css").read_text(encoding="utf-8").splitlines() if l.startswith("#nav_sidebar"))
    return line.strip()


def test_the_shipped_deployment_starts_from_another_folder_and_looks_the_same(elsewhere, tmp_path):
    """No launch variable at all: the app takes its own development settings."""
    (tmp_path / "gallery").mkdir()      # the app writes the index of its gallery: never the tracked one in a test
    page = _page(elsewhere, app_env(SPARMVET_USER_DATA=str(tmp_path / "user"), SPARMVET_GALLERY_DIR=str(tmp_path / "gallery")))
    assert _first_rule_of_the_apps_sheet() in page
    assert "wrong-start-folder" not in page
    assert not (elsewhere / "USER_DIRECTORY").exists()


def test_a_deployment_with_its_own_style_sheet_starts_from_another_folder(elsewhere, tmp_path):
    """The app's sheet is loaded first and the deployment's own after it."""
    sheet = tmp_path / "own.css"
    sheet.write_text(OWN_SHEET, encoding="utf-8")
    deployment, _ = _deployment(tmp_path, default_app_features="qa", branding={"theme_css": str(sheet)})
    page = _page(elsewhere, app_env(SPARMVET_DEPLOYMENT=str(deployment)))
    assert "wrong-start-folder" not in page
    assert 0 < page.index(_first_rule_of_the_apps_sheet()) < page.index("own-sheet-of-the-deployment")


# ---- which file is read --------------------------------------------------------------------------------------------------------------------------------------------

def test_the_colours_of_a_palette_do_not_change_with_the_start_folder(elsewhere, tmp_path, monkeypatch):
    palettes = _named(tmp_path, monkeypatch).get_palettes()
    assert SHIPPED_PALETTES and {name: palettes[name] for name in SHIPPED_PALETTES} == SHIPPED_PALETTES


def test_a_short_name_of_app_features_is_a_file_of_the_app(elsewhere, tmp_path, monkeypatch):
    b = _named(tmp_path, monkeypatch)
    assert b.app_features_path == REPO / "config/app_features/qa.yaml"
    assert b.is_enabled("blueprint_enabled")


def test_the_development_settings_and_their_folders_are_those_of_the_app(elsewhere, tmp_path, monkeypatch):
    monkeypatch.setenv("SPARMVET_USER_DATA", str(tmp_path / "user"))
    monkeypatch.setattr(GalleryManager, "write_index", lambda self, index: pytest.fail("the start rewrote the index of the app's gallery"))
    b = Bootloader()
    assert (b.deployment_path, b.deployment_level) == (REPO / "testing/deployments/local.yaml", 4)
    assert Path(b.get_location("data_analysis_recipes")).resolve() == REPO / "testing/recipes"
    assert Path(b.get_location("gallery")).resolve() == REPO / "assets/gallery_data"


def test_paths_written_by_the_user_keep_their_meaning(elsewhere, tmp_path, monkeypatch):
    """A relative style sheet of a deployment, and a relative path to an app features file, start at the folder the app is started from, as before."""
    (elsewhere / "mine.css").write_text(OWN_SHEET, encoding="utf-8")
    (elsewhere / "mine.yaml").write_text((REPO / "config/app_features/pipeline-static.yaml").read_text(encoding="utf-8").replace("!include ", f"!include {os.path.relpath(REPO / 'config/app_features', elsewhere)}/"), encoding="utf-8")
    b = _named(tmp_path, monkeypatch, branding={"theme_css": "mine.css"}, default_app_features="mine.yaml", recipe="tiny")
    assert b.get_theme_css_path().read_text(encoding="utf-8") == OWN_SHEET
    assert b.app_features_path == elsewhere / "mine.yaml"
    assert b.get_base_css_path() == REPO / "config/ui/theme.css"


# ---- a file that is not there --------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", [name for name, _ in bootloader_module.NEEDED_APP_FILES])
def test_a_missing_file_the_page_needs_stops_the_start_and_is_named(name, tmp_path, monkeypatch, capsys):
    _without(monkeypatch, tmp_path, name)
    with pytest.raises(SystemExit):
        _named(tmp_path, monkeypatch)
    said = capsys.readouterr().err
    assert f"A file of the app is missing: {name}" in said and "Traceback" not in said


@pytest.mark.parametrize("name, without", [(name, without) for name, _, without in bootloader_module.TOLD_APP_FILES])
def test_another_missing_file_is_said_at_the_start(name, without, tmp_path, monkeypatch, capsys):
    _without(monkeypatch, tmp_path, name)
    _named(tmp_path, monkeypatch, users="one")
    said = capsys.readouterr().err
    assert str(tmp_path / "gone" / name) in said and without in said


def test_a_file_of_a_user_space_that_is_off_is_not_asked_for(tmp_path, monkeypatch, capsys):
    flagged = [name for name, flag, *_ in (*bootloader_module.NEEDED_APP_FILES, *bootloader_module.TOLD_APP_FILES) if flag]
    _without(monkeypatch, tmp_path, *flagged)
    b = _named(tmp_path, monkeypatch, default_app_features="pipeline-static", recipe="tiny")
    assert not any(b.is_enabled(flag) for _, flag, *_ in (*bootloader_module.NEEDED_APP_FILES, *bootloader_module.TOLD_APP_FILES) if flag)
    assert "file of the app" not in capsys.readouterr().err


def test_a_complete_app_says_nothing_about_its_files(tmp_path, monkeypatch, capsys):
    _named(tmp_path, monkeypatch, users="one")
    assert "of the app" not in capsys.readouterr().err


def test_a_missing_palette_file_is_said_at_the_start_with_what_it_changes(tmp_path, monkeypatch, capsys):
    _without(monkeypatch, tmp_path, "config/palettes.yaml")
    b = _named(tmp_path, monkeypatch)
    said = capsys.readouterr().err
    assert "palette file of the app is missing" in said and "standard colours" in said
    assert set(b.get_palettes()) == {"sparmvet_brand"}


@pytest.mark.parametrize("text", ["palettes: [", "palettes: [a, b]", "- only\n- a list\n"], ids=["not YAML", "a list of palettes", "a list"])
def test_a_palette_file_that_cannot_be_read_is_said_at_the_start(text, tmp_path, monkeypatch, capsys):
    broken = tmp_path / "gone/config/palettes.yaml"
    broken.parent.mkdir(parents=True)
    broken.write_text(text, encoding="utf-8")
    _without(monkeypatch, tmp_path, "config/palettes.yaml")
    b = _named(tmp_path, monkeypatch)
    said = capsys.readouterr().err
    assert "palette file of the app cannot be read" in said and str(broken) in said
    assert set(b.get_palettes()) == {"sparmvet_brand"}


def test_a_palette_file_that_is_empty_on_purpose_is_not_a_fault(tmp_path, monkeypatch, capsys):
    empty = tmp_path / "gone/config/palettes.yaml"
    empty.parent.mkdir(parents=True)
    empty.write_text("palettes: {}\n", encoding="utf-8")
    _without(monkeypatch, tmp_path, "config/palettes.yaml")
    _named(tmp_path, monkeypatch)
    assert "palette file" not in capsys.readouterr().err


def test_a_style_sheet_of_the_deployment_that_is_not_there_stops_the_start(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        _named(tmp_path, monkeypatch, branding={"theme_css": "nowhere/mine.css"})
    said = capsys.readouterr().err
    assert "nowhere/mine.css" in said and "theme_css" in said and str(Path.cwd() / "nowhere/mine.css") in said


def test_a_missing_script_of_the_page_is_said(capsys):
    from app.src.ui import _versioned
    assert _versioned("/no_such_script.js") == "/no_such_script.js"
    assert "no_such_script.js" in capsys.readouterr().err


# ---- what an export calls the recipe file --------------------------------------------------------------------------------------------------------------------------

def test_the_export_names_the_recipe_file_the_same_from_every_start_folder(elsewhere, tmp_path, monkeypatch):
    monkeypatch.setenv("SPARMVET_USER_DATA", str(tmp_path / "user"))
    (tmp_path / "gallery").mkdir()
    monkeypatch.setenv("SPARMVET_GALLERY_DIR", str(tmp_path / "gallery"))
    names = []
    for folder in (REPO, elsewhere):
        monkeypatch.chdir(folder)
        b = Bootloader()
        recipe = Path(b.get_location("data_analysis_recipes")) / "cgmlst_hamming.yaml"
        view = SimpleNamespace(recipe_file=lambda rid, found=recipe: found, recipe_run=lambda rid: None, get_source_files=lambda rid: {})
        prov = build_export_provenance(now=datetime.datetime(2026, 12, 30, 12, 0, 0), data_analysis_recipe_id="cgmlst_hamming", safe_name="u", app_features="qa", preset="web",
                                       dpi=300, all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha="m" * 64, data_sha="d" * 64, bootloader=b, orchestrator=view)
        names.append(prov["data_analysis_recipe_path"])
    assert names == ["testing/recipes/cgmlst_hamming.yaml"] * 2


# ---- a file of the start folder under a short name of app features ---------------------------------------------------------------------------------------------------

def test_a_file_of_the_start_folder_that_a_short_name_no_longer_means_is_said_in_one_line(elsewhere, tmp_path, monkeypatch, capsys):
    b = _named(tmp_path, monkeypatch)
    lines = [line for line in capsys.readouterr().err.splitlines() if "app features" in line]
    assert len(lines) == 1, lines
    assert str(REPO / "config/app_features/qa.yaml") in lines[0] and str(elsewhere / "config/app_features/qa.yaml") in lines[0] and "not used" in lines[0]
    assert b.app_features_path == REPO / "config/app_features/qa.yaml"


@pytest.mark.parametrize("case", ["no file in the start folder", "the same content", "started in the app folder", "named by its path"])
def test_nothing_is_said_about_app_features_when_nothing_is_passed_over(case, elsewhere, tmp_path, monkeypatch, capsys):
    named = {}
    if case == "no file in the start folder":
        (elsewhere / "config/app_features/qa.yaml").unlink()
    elif case == "the same content":
        (elsewhere / "config/app_features/qa.yaml").write_bytes((REPO / "config/app_features/qa.yaml").read_bytes())
    elif case == "started in the app folder":
        monkeypatch.chdir(REPO)
    else:
        named = {"default_app_features": str(REPO / "config/app_features/qa.yaml")}
    _named(tmp_path, monkeypatch, **named)
    assert "not used" not in capsys.readouterr().err
