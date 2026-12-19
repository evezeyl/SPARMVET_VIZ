"""A template that changed is never run or drawn before the user answers the notice (Eve, 2026-12-06; D-0954, D-0958, D-0979, D-0999, D-1057, D-1058).

The scene (a scratch recipes folder, never a file of the repository; the owner's two small cgMLST files are read-only and copied to a scratch folder; skipped when absent):
1. the session is made on `cgmlst_hamming` with the two files (group tab "Typing QC");
2. the user chooses another template (ST22);
3. the template file of cgmlst is changed (its group is renamed "Typing Checks");
4. the user chooses cgmlst again.
Expected: coming back loads no data by itself (D-1057); with the same two files again the notice is there, the view shows the session's own copy (tab "Typing QC", never "Typing Checks"); "Keep my copy" goes on with the copy (still no "Typing Checks");
"Start a new session" runs the new template ("Typing Checks") and loads no data by itself (the tables wait, D-1057).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_template_change_browser.py -q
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

ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of a template and opens none by itself; this module clicks the list by hand (example_data_page.py)
RECIPE = "cgmlst_hamming"
OLD, NEW = "Typing QC", "Typing Checks"
HAMMING = "2026-11-27_Streptococcus_uberis_hamming_distance.tsv"
INFO = "2026-11-27_Streptococcus_uberis_additional_information.tsv"


def _main_checkout() -> Path:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    return Path(out.splitlines()[0].split(" ", 1)[1])


SMALL = _main_checkout() / "USER_DIRECTORY" / "demo_data" / "converted" / "small"
pytestmark = pytest.mark.skipif(not (SMALL / HAMMING).is_file() or not (SMALL / INFO).is_file(), reason="the owner's small cgMLST files are not on this machine")


def _tabs(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('#home_groups_nav .nav-link')].map(e => e.textContent.trim())")


def _choose(page: Page, recipe: str) -> None:
    page.locator("#data_analysis_recipe_id").select_option(recipe)
    page.wait_for_timeout(500)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.wait_for_timeout(1500)
    _wait_shiny(page, OPENING_WAIT_MS)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("template_change")
    user, recipes = tmp / "user", tmp / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    (recipes / f"{RECIPE}.data.yaml").unlink()      # these tests are about a template WITHOUT example data (D-1057); the shipped cgMLST template has invented example data since D-1203
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    with a:
        a.user, a.tmp, a.recipes = user, tmp, recipes
        yield a


def _upload(page: Page, app, drawn: bool = True, tab: str = OLD) -> None:
    ups = app.tmp / "ups"
    ups.mkdir(exist_ok=True)
    for n in (HAMMING, INFO):
        shutil.copyfile(SMALL / n, ups / n)
    panel = page.locator("#nav_accordion").get_by_text("Data Import").first
    if page.locator("#data_import_multi_upload").count() == 0 or not page.locator("#data_import_multi_upload").is_visible():
        panel.click()
    page.set_input_files("#data_import_multi_upload", [str(ups / HAMMING), str(ups / INFO)])
    page.wait_for_selector("#data_import_assign_1", timeout=30_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(2):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()
    expect(page.locator("body")).to_contain_text("file(s) imported and kept by the app", timeout=120_000)
    if drawn:
        page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{tab}')", timeout=OPENING_WAIT_MS)
    else:      # the session found on these files runs a template that changed: the notice comes first
        page.wait_for_selector("#home_template_notice", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _session_with(app, label: str) -> str:
    """The id of the session whose own copy of the template holds `ui_label: <label>`."""
    root = app.user / "SPARMVET-VIZ_APP" / "sessions"
    found = [d.name for d in sorted(root.glob("s_*")) if (d / f"{RECIPE}.yaml").is_file() and f"ui_label: {label}" in (d / f"{RECIPE}.yaml").read_text()]
    # the label of the first version also stays in later copies (a plot keeps it): the oldest session holding it is the first version's
    assert found, label
    return found[0]


def _restore(page: Page, sid: str) -> None:
    """D-1062: the same files on a changed template are a NEW session; the older one is brought back with Restore in the session list, and its notice comes first."""
    button = page.locator(f"button[id^='session_restore_'][id*='{sid}']")
    if button.count() == 0 or not button.first.is_visible():
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
    expect(button).to_have_count(1, timeout=30_000)
    button.first.click()
    _wait_shiny(page, 60_000)


def _scene(page: Page, app) -> None:
    _open_app(page, app.url)
    _choose(page, RECIPE)
    _upload(page, app)
    assert OLD in _tabs(page)
    _choose(page, "1_test_data_ST22_dummy")
    f = app.recipes / f"{RECIPE}.yaml"
    text = f.read_text()
    head, sep, tail = text.partition("analysis_groups:")
    assert sep and f"ui_label: {OLD}" in tail
    f.write_text(head + sep + tail.replace(f"ui_label: {OLD}", f"ui_label: {NEW}", 1))
    _choose(page, RECIPE)
    # D-1057: coming back to a template loads no earlier data by itself; its tables wait for the user's data
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    assert page.locator("#home_template_notice").count() == 0, "no session is open: nothing to answer yet"
    assert OLD not in _tabs(page) and NEW not in _tabs(page)
    _upload(page, app, tab=NEW)      # the user chooses the same files: D-1062, the changed template is a NEW session on them (it draws the new template, no notice)
    assert NEW in _tabs(page) and page.locator("#home_template_notice").count() == 0
    _restore(page, _session_with(app, OLD))      # the older session comes back on its own copy: its notice comes first


def _nothing_drawn(page: Page) -> None:
    tabs = _tabs(page)
    assert OLD not in tabs and NEW not in tabs, f"something was drawn before the answer: {tabs}"
    assert page.locator(".shiny-plot-output img, .shiny-image-output img").count() == 0, "a plot was drawn before the answer"


def test_changed_template_notice_first_nothing_drawn_then_keep_runs_the_copy(page: Page, app):
    _scene(page, app)
    expect(page.locator("#home_template_notice")).to_be_visible(timeout=30_000)
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("changed since this session took its copy", timeout=30_000)
    _nothing_drawn(page)
    page.locator("#template_keep").click()
    expect(page.locator("#home_template_notice")).to_have_count(0, timeout=60_000)
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{OLD}')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)
    assert NEW not in _tabs(page) and OLD in _tabs(page), "Keep: the plots and tables are the session's copy, never the changed template"
    assert page.locator(".shiny-output-error").count() == 0
    # through another template and back, with the same files again: the session of the changed template (D-1062) is found, nothing is asked
    _choose(page, "1_test_data_ST22_dummy")
    _choose(page, RECIPE)
    _upload(page, app, tab=NEW)
    assert page.locator("#home_template_notice").count() == 0
    assert NEW in _tabs(page) and OLD not in _tabs(page)


def test_changed_template_start_new_session_runs_the_new_template_without_data(page: Page, app):
    # a second change on a fresh page: the session of the first test was kept against ITS template; change the template once more
    f = app.recipes / f"{RECIPE}.yaml"
    assert f"ui_label: {NEW}" in f.read_text(), "the test before this one stopped before it changed the template: this one has nothing to test"
    f.write_text(f.read_text().replace(f"ui_label: {NEW}", "ui_label: Typing Third", 1))
    _open_app(page, app.url)
    _choose(page, RECIPE)
    _upload(page, app, tab="Typing Third")      # the same two files: D-1062, a new session on the template as it is now (Third)
    assert "Typing Third" in _tabs(page) and page.locator("#home_template_notice").count() == 0
    _restore(page, _session_with(app, NEW))      # the session of the second version comes back on its own copy: its notice comes first
    expect(page.locator("#home_template_notice")).to_be_visible(timeout=30_000)
    _nothing_drawn(page)
    page.locator("#template_new_session").click()
    expect(page.locator("#template_new_session_question")).to_contain_text("It holds no audit step", timeout=15_000)
    expect(page.locator("#template_new_session_data")).to_contain_text("starts with no data")
    page.locator("#session_start_for_new_template").click()
    expect(page.locator("#home_template_notice")).to_have_count(0, timeout=30_000)
    _wait_shiny(page, OPENING_WAIT_MS)
    waiting = page.locator("#home_recipe_waiting_data")
    expect(waiting).to_contain_text("has no data file in this session yet", timeout=60_000)
    _nothing_drawn(page)
    import json
    left = {r.parent.name: json.loads(r.read_text()).get("data_analysis_recipe_id") for r in (app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json")}
    mine = [d for d, rid in left.items() if rid == RECIPE and list((app.user / "SPARMVET-VIZ_APP" / "sessions" / d).glob("data/*"))]
    assert mine, f"the old session stays on disk with its data (option a, Eve 2026-12-06): {left}"
