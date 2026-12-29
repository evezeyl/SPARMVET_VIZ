"""Choosing a template lists its sessions and opens none by itself (Eve, 2026-12-06; D-1058, D-1057, D-1059, D-1062). Browser, developer app features, one process.

What the design expects (stated before the run, D-0561), on the template `cgmlst_hamming` (no example data) in a scratch recipes folder and a fresh user folder:
1. no session yet: choosing it lists nothing; the tables wait (as before);
2. the two small files are uploaded: session A; choosing the template again (after another template) lists A with its data file names, its metadata version, its audit steps and "Continue
   this session"; nothing is loaded (no tab, no plot) and no session is made by the choice;
3. "Continue this session" shows A's plots and the notice that A's data is loaded;
4. "Start a new session with data I choose": the list goes, the tables wait, the Data Import panel opens; the two large files make session B (two sessions on disk);
5. after another template and back the list shows A and B; "Continue" on B loads B's data (the large files' names), not A's;
6. a template edited since A was made: A is marked "made on an older version of this template: continuing runs its own copy", B (made on the edited template) is not; Continue on A
   shows A's own copy (the old group name) and the notice of the changed template comes first.

The owner's cgMLST files are READ from the main checkout's USER_DIRECTORY (standing permit 2026-11-30), copied to a scratch folder, never to git; the test is skipped when absent.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_list_browser.py -q
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny
from app.tests.listed_data import copy_recipes

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the module drives every question by hand
ANSWERS_THE_SESSION_LIST = True

RECIPE = "cgmlst_hamming"
OTHER = "1_test_data_ST22_dummy"
OLD, NEW = "Typing QC", "Typing Checks"
LIST = "#home_session_list"
SMALL_NAMES = ("2026-11-27_Streptococcus_uberis_hamming_distance.tsv", "2026-11-27_Streptococcus_uberis_additional_information.tsv")
LARGE_NAMES = ("2026-11-27_Streptococcus_dysgalactiae_hamming_distance.tsv", "2026-11-27_Streptococcus_dysgalactiae_additional_information.tsv")


def _main_checkout() -> Path:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    return Path(out.splitlines()[0].split(" ", 1)[1])


DATA = _main_checkout() / "USER_DIRECTORY" / "demo_data" / "converted"
pytestmark = pytest.mark.skipif(not all((DATA / d / n).is_file() for d, names in (("small", SMALL_NAMES), ("large", LARGE_NAMES)) for n in names),
                                reason="the owner's small and large cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted)")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("session_list")
    user, recipes = tmp / "user", tmp / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    (recipes / f"{RECIPE}.data.yaml").unlink()      # these tests are about a template WITHOUT example data (D-1057); the shipped cgMLST template has invented example data since D-1203
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.user, a.tmp, a.recipes = user, tmp, recipes
        yield a


def _tabs(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('#home_groups_nav .nav-link')].map(e => e.textContent.trim())")


def _choose(page: Page, recipe: str) -> None:
    page.locator("#data_analysis_recipe_id").select_option(recipe)
    page.wait_for_timeout(500)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.wait_for_timeout(1500)
    _wait_shiny(page, OPENING_WAIT_MS)


def _registers(app):
    from app.modules import session_register as sr
    root = app.user / "SPARMVET-VIZ_APP" / "sessions"
    return [sr.read_register(p) for p in sorted(root.glob("s_*")) if (p / sr.REGISTER_FILE).is_file()] if root.is_dir() else []


def _upload(page: Page, app, folder: str, names, tab: str) -> None:
    ups = app.tmp / f"ups_{folder}"
    ups.mkdir(exist_ok=True)
    for n in names:
        shutil.copyfile(DATA / folder / n, ups / n)
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
    page.set_input_files("#data_import_multi_upload", [str(ups / n) for n in names])
    page.wait_for_selector("#data_import_assign_1", timeout=30_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(2):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{tab}')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _nothing_loaded(page: Page) -> None:
    assert _tabs(page) == [] and page.locator(".shiny-plot-output img, .shiny-image-output img").count() == 0, "something was loaded by the choice"


def _row(page: Page, text: str):
    return page.locator(f"{LIST} .spv-session-list-row").filter(has_text=text)


def test_the_list_never_opens_a_session_by_itself(page: Page, app):
    _open_app(page, app.url)
    _choose(page, RECIPE)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    assert page.locator(LIST).count() == 0, "1: no session, no list"

    _upload(page, app, "small", SMALL_NAMES, OLD)      # session A
    assert len(_registers(app)) == 1
    _choose(page, OTHER)
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    assert page.locator(f"{LIST} .spv-session-list-row").count() == 1
    text = page.locator(LIST).inner_text()
    for n in SMALL_NAMES:
        assert n in text, text
    assert "etadata" in text and "Audit steps: 0" in text and "Continue this session" in text and "older version" not in text
    _nothing_loaded(page)
    assert len(_registers(app)) == 1, "the choice made no session"

    page.locator(f"{LIST} .spv-session-list-continue").first.click()      # 3
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    expect(page.locator(LIST)).to_be_hidden(timeout=60_000)
    expect(page.locator("body")).to_contain_text("The data of this session is loaded")

    _choose(page, OTHER)      # 4
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    _nothing_loaded(page)
    page.locator("#session_list_new").click()
    expect(page.locator(LIST)).to_have_count(0, timeout=30_000)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    expect(page.locator(".accordion-item[data-value='Data Import'] .accordion-collapse.show")).to_have_count(1, timeout=15_000)
    _upload(page, app, "large", LARGE_NAMES, OLD)      # session B
    regs = _registers(app)
    assert len(regs) == 2, regs
    names = [sorted(r["original_name"] for r in (reg["main_data"]["files"]).values()) for reg in regs]
    assert any(any("uberis" in n for n in ns) for ns in names) and any(any("dysgalactiae" in n for n in ns) for ns in names), names


def test_both_sessions_are_listed_and_the_one_chosen_loads_its_own_data(page: Page, app):
    _choose(page, OTHER)      # 5
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    assert page.locator(f"{LIST} .spv-session-list-row").count() == 2
    _nothing_loaded(page)
    page.locator(f"{LIST} .spv-session-list-row").filter(has_text="dysgalactiae").locator(".spv-session-list-continue").click()
    # the line lives 8 s and is shown when the data is loaded, before the opening of the recipe ends: look for it first, never after the opening wait (on a loaded machine it was gone by then)
    expect(page.locator(".shiny-notification").filter(has_text="The data of this session is loaded").filter(has_text="dysgalactiae").first).to_be_visible(timeout=OPENING_WAIT_MS)
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    assert page.locator(".shiny-notification").filter(has_text="uberis").count() == 0, "B's data, not A's"


def test_a_session_made_on_an_older_template_is_marked(page: Page, app):
    f = app.recipes / f"{RECIPE}.yaml"
    head, sep, tail = f.read_text().partition("analysis_groups:")
    assert sep and f"ui_label: {OLD}" in tail
    f.write_text(head + sep + tail.replace(f"ui_label: {OLD}", f"ui_label: {NEW}", 1))      # the template changes; A and B stay on their copies
    _choose(page, OTHER)
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    assert page.locator(f"{LIST} .spv-session-list-row").count() == 2
    older = page.locator(f"{LIST} .spv-session-list-row").filter(has_text="made on an older version of this template: continuing runs its own copy")
    assert older.count() == 2, "both sessions were made before the edit"
    _nothing_loaded(page)
    # a session made on the edited template is not marked: new data on the new template (D-1062)
    page.locator("#session_list_new").click()
    expect(page.locator(LIST)).to_have_count(0, timeout=30_000)
    _upload(page, app, "small", SMALL_NAMES, NEW)      # the same small files on the changed template: a NEW session (D-1062), it draws the new template
    assert len(_registers(app)) == 3
    _choose(page, OTHER)
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    rows = page.locator(f"{LIST} .spv-session-list-row")
    assert rows.count() == 3
    assert page.locator(f"{LIST} .spv-session-list-row").filter(has_text="older version").count() == 2, "only the two older sessions are marked"
    older.first.locator(".spv-session-list-continue").click()
    expect(page.locator("#home_template_notice")).to_be_visible(timeout=OPENING_WAIT_MS)      # the changed-template notice comes first
    _wait_shiny(page, OPENING_WAIT_MS)
    assert _tabs(page) == [], "nothing is built or drawn until the user chooses in the notice"
    page.locator("#home_template_notice button").filter(has_text="Keep my copy").click()
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
    assert NEW not in _tabs(page), "the session runs its own copy, never the changed template"
