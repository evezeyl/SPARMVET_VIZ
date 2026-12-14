"""D-1252: Restore of a session whose template is not in the deployment runs the session on its own copy and says so. Browser, developer app features, one process.

Stated before the run (D-0561), on the template `cgmlst_hamming` and a scratch user folder:
1. an export bundle (every bundle is whole, D-1315) made in a deployment that has the template is imported in a deployment whose recipes folder does NOT have it;
2. Restore of the imported session does not refuse: the selector holds the recipe (labelled as a session copy), the line above the theater says the template itself is
   not in this deployment, and the plots of the session's own copy are drawn;
3. choosing another recipe takes the entry out of the selector (there is no template to import it from again);
4. the templates folder is not written.

Run: PYTHONPATH=.:$(ls -d $PWD/libs/*/src | paste -sd:) SPARMVET_APP_FEATURES=developer ../../../.venv/bin/python -m pytest app/tests/test_restore_own_copy_browser.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.listed_data import copy_recipes
from app.tests.test_bundle_import_session_browser import _deployment, _start, _tree
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_session_list_browser import DATA, OLD, OTHER, RECIPE, SMALL_NAMES, _choose, _registers, _upload
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True
ANSWERS_THE_SESSION_LIST = True

pytestmark = pytest.mark.skipif(not all((DATA / "small" / n).is_file() for n in SMALL_NAMES),
                                reason="the owner's small cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted)")


@pytest.mark.skip(reason="ES-3: the importer that reads the session part replaces bundle_importer; this import walk is rewritten with it (EXPORT-AS-SESSION)")
def test_restore_of_a_session_with_no_template_here_runs_on_its_own_copy(page: Page, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("restore_own_copy")
    user_a, user_c = tmp / "user_a", tmp / "user_c"
    user_a.mkdir()
    user_c.mkdir()
    recipes, recipes_without = tmp / "recipes", tmp / "recipes_without"
    copy_recipes(REPO / "testing" / "recipes", recipes)
    copy_recipes(REPO / "testing" / "recipes", recipes_without)
    (recipes_without / f"{RECIPE}.yaml").unlink()
    for folder in (recipes_without / RECIPE,):
        if folder.is_dir():
            shutil.rmtree(folder)
    for extra in recipes_without.glob(f"{RECIPE}.*"):
        extra.unlink()
    assert not list(recipes_without.glob(f"{RECIPE}*"))

    with _start(tmp, user_a, recipes, "a") as app:
        _open_app(page, app.url)
        _choose(page, RECIPE)
        _upload(page, app, "small", SMALL_NAMES, OLD)
        page.locator("#nav_accordion").get_by_text("Export").first.click()
        _wait_shiny(page)
        page.locator("#export_user_name").fill("autotest")
        _wait_shiny(page)
        with page.expect_download(timeout=180_000) as info:
            page.locator("#export_bundle_download").click()
        bundle_file = tmp / "bundle.zip"
        bundle_file.write_bytes(Path(info.value.path()).read_bytes())

    before = _tree(recipes_without)
    dep_c = tmp / "dep_c_listed.yaml"
    cfg = yaml.safe_load(_deployment(tmp, user_c, recipes_without).read_text())
    cfg["listed_data_analysis_recipes"] = [r for r in cfg.get("listed_data_analysis_recipes", []) if r != RECIPE]      # the deployment does not list the template either
    dep_c.write_text(yaml.safe_dump(cfg))
    app_c = _App(dep_c, tmp)
    app_c.env["SPARMVET_APP_FEATURES"] = "developer"
    with app_c:
        _open_app(page, app_c.url)
        options = page.evaluate("() => [...document.querySelectorAll('#data_analysis_recipe_id option')].map(o => o.textContent.trim())")
        assert RECIPE not in options, options
        page.locator("#nav_accordion").get_by_text("Export").first.click()
        _wait_shiny(page)
        page.set_input_files("#import_bundle_upload", str(bundle_file))
        expect(page.locator("#import_bundle_report")).to_contain_text("Session Management", timeout=120_000)
        app_c.user = user_c
        assert len(_registers(app_c)) == 1
        page.locator("#nav_accordion .accordion-button:has-text('Session Management')").first.click()
        expect(page.locator("#session_management_ui")).to_contain_text(RECIPE, timeout=60_000)
        restore = page.locator('#session_management_ui [id^="session_restore_"]').first
        restore.scroll_into_view_if_needed()
        restore.click()
        # the selector holds the recipe, labelled as a session copy, and the line above the theater says the template is not here
        expect(page.locator("#data_analysis_recipe_id")).to_have_value(RECIPE, timeout=60_000)
        label = page.evaluate("() => document.querySelector('#data_analysis_recipe_id option:checked').textContent")
        assert "session copy" in label, label
        expect(page.locator("#home_recipe_template_absent")).to_contain_text("not in this deployment", timeout=60_000)
        page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        page.wait_for_timeout(3000)
        assert page.evaluate("() => [...document.querySelectorAll('.shiny-plot-output img, .shiny-image-output img')].some(i => i.naturalWidth > 50)"), "no plot picture drawn"
        # the choice of another recipe takes the session-only entry out
        _choose(page, OTHER)
        options = page.evaluate("() => [...document.querySelectorAll('#data_analysis_recipe_id option')].map(o => o.value)")
        assert RECIPE not in options, options
        assert _tree(recipes_without) == before, "the templates folder was written"
