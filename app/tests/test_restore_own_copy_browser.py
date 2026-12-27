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
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_session_list_browser import DATA, OLD, OTHER, RECIPE, SMALL_NAMES, _choose, _registers, _upload
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny
from utils.recipe_guide import guide_name


def _deployment(tmp: Path, user: Path, recipes: Path) -> Path:
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    return path


def _tree(folder: Path) -> list[str]:
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def _start(tmp: Path, user: Path, recipes: Path, name: str) -> _App:
    dep = tmp / f"dep_{name}.yaml"
    cfg = yaml.safe_load(_deployment(tmp, user, recipes).read_text())
    dep.write_text(yaml.safe_dump(cfg))
    app = _App(dep, tmp)
    app.env["SPARMVET_APP_FEATURES"] = "developer"
    app.user, app.tmp, app.recipes = user, tmp, recipes
    return app

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True
ANSWERS_THE_SESSION_LIST = True

pytestmark = pytest.mark.skipif(not all((DATA / "small" / n).is_file() for n in SMALL_NAMES),
                                reason="the owner's small cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted)")


def _make_bundle(page: Page, tmp: Path, user_a: Path, recipes: Path) -> Path:
    """An export bundle of the cgMLST recipe made in a deployment that has the template (one app, the owner's small files)."""
    with _start(tmp, user_a, recipes, "a") as app:
        _open_app(page, app.url)
        _choose(page, RECIPE)
        _upload(page, app, "small", SMALL_NAMES, OLD)
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        _wait_shiny(page)
        page.locator("#export_user_name").fill("autotest")
        _wait_shiny(page)
        with page.expect_download(timeout=180_000) as info:
            page.locator("#export_bundle_download").click()
        bundle_file = tmp / "bundle.zip"
        bundle_file.write_bytes(Path(info.value.path()).read_bytes())
    return bundle_file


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
    (recipes_without / guide_name(RECIPE)).unlink()      # the guide too: the one the page shows below can only be the session's own
    assert not list(recipes_without.glob(f"{RECIPE}*"))

    bundle_file = _make_bundle(page, tmp, user_a, recipes)
    guide_line = "deciding that two isolates belong to one outbreak"
    assert guide_line in (recipes / guide_name(RECIPE)).read_text(encoding="utf-8")      # a line of the guide, not of the recipe page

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
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        _wait_shiny(page)
        page.set_input_files("#import_bundle_upload", str(bundle_file))
        expect(page.locator(".shiny-notification")).to_contain_text("press Restore", timeout=120_000)      # ES-3: the one line of the import
        app_c.user = user_c
        assert len(_registers(app_c)) == 1
        page.locator("#nav_accordion .accordion-button:has-text('Session')").first.click()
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
        # the guide is the one the session keeps: this deployment's folder holds none
        page.locator("#btn_recipe_guide").click()
        expect(page.locator("#recipe_guide_panel_ui")).to_contain_text(guide_line, timeout=60_000)
        # the choice of another recipe takes the session-only entry out
        _choose(page, OTHER)
        options = page.evaluate("() => [...document.querySelectorAll('#data_analysis_recipe_id option')].map(o => o.value)")
        assert RECIPE not in options, options
        assert _tree(recipes_without) == before, "the templates folder was written"


def test_restore_of_a_session_of_another_listed_recipe_runs_on_its_own_copy(page: Page, tmp_path_factory):
    """Eve 2026-12-21: the deployment LISTS the recipe of the session and another recipe is open: Restore moves the selector to the session's recipe and runs the session's own copy (no
    refusal, no "template absent" line, the entry is a template, not a session copy)."""
    tmp = tmp_path_factory.mktemp("restore_listed_other")
    user_a, user_c = tmp / "user_a", tmp / "user_c"
    user_a.mkdir()
    user_c.mkdir()
    recipes = tmp / "recipes"
    copy_recipes(REPO / "testing" / "recipes", recipes)
    bundle_file = _make_bundle(page, tmp, user_a, recipes)
    before = _tree(recipes)
    dep_c = _deployment(tmp, user_c, recipes)
    app_c = _App(dep_c, tmp)
    app_c.env["SPARMVET_APP_FEATURES"] = "developer"
    with app_c:
        _open_app(page, app_c.url)
        _choose(page, OTHER)
        options = page.evaluate("() => [...document.querySelectorAll('#data_analysis_recipe_id option')].map(o => o.value)")
        assert RECIPE in options, "the deployment must list the recipe of the session"
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        _wait_shiny(page)
        page.set_input_files("#import_bundle_upload", str(bundle_file))
        expect(page.locator(".shiny-notification")).to_contain_text("press Restore", timeout=120_000)
        app_c.user = user_c
        page.locator("#nav_accordion .accordion-button:has-text('Session')").first.click()
        expect(page.locator("#session_management_ui")).to_contain_text(RECIPE, timeout=60_000)
        restore = page.locator('#session_management_ui [id^="session_restore_"]').first
        restore.scroll_into_view_if_needed()
        restore.click()
        expect(page.locator("#data_analysis_recipe_id")).to_have_value(RECIPE, timeout=60_000)
        label = page.evaluate("() => document.querySelector('#data_analysis_recipe_id option:checked').textContent")
        assert "session copy" not in label, label
        expect(page.locator("#home_recipe_template_absent")).to_have_count(0)
        page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        page.wait_for_timeout(3000)
        assert page.evaluate("() => [...document.querySelectorAll('.shiny-plot-output img, .shiny-image-output img')].some(i => i.naturalWidth > 50)"), "no plot picture drawn"
        assert "belongs to another recipe" not in page.locator("body").inner_text()
        assert _tree(recipes) == before, "the templates folder was written"
