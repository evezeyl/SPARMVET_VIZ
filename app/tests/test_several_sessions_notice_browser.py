"""Several sessions on the same uploaded files (item 633, D-1325, D-1339), in a real browser.

On the template `cgmlst_hamming` without its example-data file, with its two invented files:
1. the files are uploaded: session A;
2. after another template and back, "Start a new session with data I choose" and the same files: session B, with the sentence that the earlier session is still in the list;
3. after another template and back the files are uploaded without choosing: no session is opened or made. The list is shown again and a notice says what to do (no advice about the user data folder: it is
   not a disk error). The notice is the result line of the session panel;
4. "Start a new session" there: session C on the files already loaded, and its line replaces the notice;
5. the same state again, then "Continue this session" on one row: the result of the Continue replaces the notice.

MUTATIONS: the old generic suffix on the notice -> 3 fails; the notice (or the new-session line) written with the plain notifier instead of the session one -> 3, 4 or 5 fails.

Run: PYTHONPATH=.:$(ls -d $PWD/libs/*/src | paste -sd:) SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_several_sessions_notice_browser.py -q
"""
from __future__ import annotations

import shutil

import yaml
from playwright.sync_api import Page, expect

from app.shared.notices import result_id
from app.tests.browser_view import clear_notices, notices_said
from app.tests.listed_data import copy_recipes
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True
ANSWERS_THE_SESSION_LIST = True

RECIPE, OTHER = "cgmlst_hamming", "1_test_data_ST22_dummy"
FILES = ("invented_cgmlst_hamming_distance.tsv", "invented_cgmlst_additional_information.tsv")
STILL = "Your earlier session is still in the list"
SEVERAL = "Several sessions of the template"


def _choose(page: Page, recipe: str) -> None:
    page.locator("#data_analysis_recipe_id").select_option(recipe)
    page.wait_for_timeout(1000)
    _wait_shiny(page, OPENING_WAIT_MS)


def _upload(page: Page, folder) -> None:
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    page.set_input_files("#data_import_multi_upload", [str(folder / n) for n in FILES])
    page.wait_for_selector("#data_import_assign_1", timeout=60_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(2):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


def test_the_same_uploads_again_open_no_session_and_say_what_can_be_done(page: Page, tmp_path):
    user, recipes, ups = tmp_path / "user", tmp_path / "recipes", tmp_path / "ups"
    user.mkdir()
    ups.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    (recipes / f"{RECIPE}.data.yaml").unlink()
    for name in FILES:
        shutil.copyfile(REPO / "testing" / "data" / "cgmlst_hamming" / name, ups / name)
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))

    def sessions():
        return sorted(p.parent.name for p in (user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json"))

    with _App(path, tmp_path) as app:
        app.env["SPARMVET_APP_FEATURES"] = "developer"
        _open_app(page, app.url)
        _choose(page, RECIPE)
        _upload(page, ups)      # 1
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        assert len(sessions()) == 1

        _choose(page, OTHER)      # 2
        _choose(page, RECIPE)
        page.locator("#session_list_new").click(timeout=60_000)
        _wait_shiny(page)
        _upload(page, ups)
        expect(page.locator(".shiny-notification").filter(has_text=STILL).first).to_be_visible(timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        assert len(sessions()) == 2

        _choose(page, OTHER)      # 3
        _choose(page, RECIPE)
        expect(page.locator(".spv-session-list-row")).to_have_count(2, timeout=60_000)
        _upload(page, ups)
        line = page.locator("#shiny-notification-" + result_id("session"))      # the result line of the session panel
        expect(page.locator("#home_session_list")).to_contain_text("Several sessions were made on the data now loaded", timeout=OPENING_WAIT_MS)
        expect(line).to_contain_text(SEVERAL, timeout=OPENING_WAIT_MS)
        expect(line).to_contain_text("Continue the one you want")
        expect(line).not_to_contain_text("can be written")
        _wait_shiny(page, OPENING_WAIT_MS)
        assert len(sessions()) == 2, "none is made in silence"

        clear_notices(page)
        page.locator("#session_list_new").click()      # 4
        expect(page.locator("#home_session_list .spv-session-list-row")).to_have_count(0, timeout=OPENING_WAIT_MS)
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        assert notices_said(page, SEVERAL) == []      # read from the record: a passing notice that came is still there
        assert len(sessions()) == 3

        _choose(page, OTHER)      # 5
        _choose(page, RECIPE)
        expect(page.locator(".spv-session-list-row")).to_have_count(3, timeout=60_000)
        _upload(page, ups)
        expect(line).to_contain_text(SEVERAL, timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        clear_notices(page)
        page.locator("#home_session_list .spv-session-list-continue").first.click()
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        assert notices_said(page, SEVERAL) == []      # read from the record: a passing notice that came is still there
        assert len(sessions()) == 3
