"""An imported export bundle becomes its own session; nothing is written into the templates folder (D-1053, D-0435, D-1058). Browser, developer app features, one process.

What the design expects (stated before the run, D-0561), on the template `cgmlst_hamming` in a scratch COPY of the recipes folder and a fresh user folder:
1. the two small cgMLST files are uploaded (a session), the export is made with the Reproducibility box ticked;
2. the bundle is imported in the Export panel: the message says where the result went (a session of the template, Session Management), it does not say "reload";
3. the templates folder holds exactly the files it held before (no `<id>_imported_<time>.yaml`), and the app folder has no `imports` folder;
4. the session of the import is listed in Session Management and its data is in its own folder (`copy_path`); the exporting session's own template copy stays;
5. a RESTART of the app on the same folders lists the same recipes and the same sessions, and choosing the template lists the session(s) of the import and
   "Continue this session" draws the plots of the session's own copy (the picture is checked, not only the slot).

The cgMLST files are READ from the main checkout's USER_DIRECTORY (standing permit 2026-11-30), copied to a scratch folder, never to git.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') SPARMVET_APP_FEATURES=developer ./.venv/bin/python -m pytest app/tests/test_bundle_import_session_browser.py -q
"""
from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_session_list_browser import (
    DATA, LIST, OLD, RECIPE, SMALL_NAMES, _choose, _registers, _tabs, _upload,
)
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny
from app.tests.listed_data import copy_recipes

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the module drives every question by hand
ANSWERS_THE_SESSION_LIST = True

pytestmark = pytest.mark.skipif(not all((DATA / "small" / n).is_file() for n in SMALL_NAMES),
                                reason="the owner's small cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted)")


def _deployment(tmp: Path, user: Path, recipes: Path) -> Path:
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    return path


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("bundle_import_session")
    user, recipes = tmp / "user", tmp / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    return tmp, user, recipes


def _tree(folder: Path) -> list[str]:
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def _sessions_root(user: Path) -> Path:
    return user / "SPARMVET-VIZ_APP" / "sessions"


def _start(tmp: Path, user: Path, recipes: Path, name: str) -> _App:
    dep = tmp / f"dep_{name}.yaml"
    cfg = yaml.safe_load(_deployment(tmp, user, recipes).read_text())
    dep.write_text(yaml.safe_dump(cfg))
    app = _App(dep, tmp)
    app.env["SPARMVET_APP_FEATURES"] = "developer"
    app.user, app.tmp, app.recipes = user, tmp, recipes
    return app


def test_export_import_makes_a_session_and_survives_a_restart(page: Page, world):
    tmp, user, recipes = world
    user_b = tmp / "user_b"      # the bundle goes to another machine: another user folder (the same bundle in the exporting app is "already a session", see the headless test)
    user_b.mkdir()
    before = _tree(recipes)
    with _start(tmp, user, recipes, "a") as app:
        _open_app(page, app.url)
        _choose(page, RECIPE)
        _upload(page, app, "small", SMALL_NAMES, OLD)
        assert len(_registers(app)) == 1
        page.locator("#nav_accordion").get_by_text("Export").first.click()
        _wait_shiny(page)
        page.locator("#export_user_name").fill("autotest")
        page.locator("#export_include_reproducibility").check(force=True)
        _wait_shiny(page)
        with page.expect_download(timeout=180_000) as info:
            page.locator("#export_bundle_download").click()
        bundle = Path(info.value.path()).read_bytes()
    assert any("data_reproducibility/" in n for n in zipfile.ZipFile(io.BytesIO(bundle)).namelist())
    bundle_file = tmp / "bundle.zip"
    bundle_file.write_bytes(bundle)

    with _start(tmp, user_b, recipes, "b") as app_b:
        _open_app(page, app_b.url)
        page.locator("#nav_accordion").get_by_text("Export").first.click()
        _wait_shiny(page)
        page.set_input_files("#import_bundle_upload", str(bundle_file))
        expect(page.locator("#import_bundle_report")).to_contain_text("Session Management", timeout=120_000)
        report = page.locator("#import_bundle_report").inner_text()
        assert RECIPE in report and "Imported as a session" in report and "eload" not in report and "F5" not in report, report
        assert _tree(recipes) == before, "the import wrote into the templates folder"
        assert _tree(user_b / "SPARMVET-VIZ_APP" / "imports") == [] if (user_b / "SPARMVET-VIZ_APP" / "imports").exists() else True
        app_b.user = user_b
        regs = _registers(app_b)
        assert len(regs) == 1
        assert all(f.get("copy_path") for f in regs[0]["main_data"]["files"].values()), "every data file is in its own session folder"
        # the real order of the demo: the panel is opened for the first time AFTER the import. The header is clicked by its accordion button: the text "Session Management"
        # is also in the message of the import above it, and a click on that text opens nothing (a first version of this test clicked it and saw a blank panel)
        page.locator("#nav_accordion .accordion-button:has-text('Session Management')").first.click()
        expect(page.locator("#session_management_ui")).to_contain_text(RECIPE, timeout=60_000)
        expect(page.locator("#session_management_ui")).to_contain_text("hamming.tsv", timeout=30_000)      # the card of the new session shows its data

    with _start(tmp, user_b, recipes, "b2") as app2:      # restart on the same folders
        _open_app(page, app2.url)
        options = page.evaluate("() => [...document.querySelectorAll('#data_analysis_recipe_id option')].map(o => o.textContent.trim())")
        assert not any("imported" in o for o in options), options
        _choose(page, RECIPE)
        expect(page.locator(LIST)).to_be_visible(timeout=60_000)
        assert page.locator(f"{LIST} .spv-session-list-row").count() == 1
        page.locator(f"{LIST} .spv-session-list-continue").first.click()
        page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        page.wait_for_timeout(3000)
        # the picture itself: a plot output with a real image, not only a registered slot
        assert page.evaluate("() => [...document.querySelectorAll('.shiny-plot-output img, .shiny-image-output img')].some(i => i.naturalWidth > 50)"), "no plot picture drawn"
        assert _tree(recipes) == before
